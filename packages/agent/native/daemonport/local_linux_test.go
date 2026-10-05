package daemonport

import (
	"context"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"errors"
	"strings"
	"testing"

	"github.com/containerd/containerd/api/types/runc/options"
	"google.golang.org/protobuf/proto"
	"gpu-platform-runtime-native/crihook"
)

// Explicit metadata transport fixture. Production NewLocalSource ALWAYS opens
// the existing installed pinned connection; no fake connector is exported.
type connectionFixture struct {
	bad     string
	queries []map[string]interface{}
	closed  int
	options *options.Options
	role    string
	hook    func()
}

func (f *connectionFixture) Bundle() string { return "/run/original/" + scope().ID }
func (f *connectionFixture) Close()         { f.closed++ }
func (f *connectionFixture) Exchange(_ context.Context, q map[string]interface{}, _ int) (map[string]interface{}, error) {
	f.queries = append(f.queries, q)
	if f.hook != nil {
		f.hook()
	}
	if f.bad == "loss" {
		return nil, errors.New("private")
	}
	raw, _ := json.Marshal(q)
	hash := sha256.Sum256(raw)
	r := map[string]interface{}{"profile": SupplyProfile, "request_sha256": hex.EncodeToString(hash[:]), "state": q["operation"]}
	if q["operation"] == "begin" {
		r["role"] = f.role
		if f.role == "" {
			r["role"] = crihook.GPUApplication
		}
		wire, _ := proto.Marshal(f.options)
		r["options"] = base64.StdEncoding.EncodeToString(wire)
	}
	switch f.bad {
	case "profile":
		r["profile"] = "foreign"
	case "hash":
		r["request_sha256"] = "foreign"
	case "state":
		r["state"] = "foreign"
	case "extra":
		r["authority"] = true
	case "role":
		r["role"] = "sandbox"
	case "options-type":
		r["options"] = 1
	case "options-empty":
		r["options"] = ""
	case "options-base64":
		r["options"] = "AB=="
	case "options-wire":
		r["options"] = base64.StdEncoding.EncodeToString([]byte{8, 128})
	case "options-large":
		r["options"] = base64.StdEncoding.EncodeToString(make([]byte, 32769))
	}
	return r, nil
}
func localFixture(t *testing.T) (*localSession, *connectionFixture) {
	t.Helper()
	f := &connectionFixture{options: fresh().policy.Options}
	ctx, _, _ := memberContextFixture(t)
	s := &localSession{connection: f, scope: scope(), originalContext: ctx}
	if s.initialize(context.Background()) != nil {
		t.Fatal("initialize")
	}
	return s, f
}
func TestLocalOriginalSessionCompleteSequenceAndOwnedDrain(t *testing.T) {
	s, f := localFixture(t)
	policy, _ := s.Policy()
	policy.Options.Root = "/not-original"
	policy, _ = s.Policy()
	if policy.Options.Root != f.options.Root {
		t.Fatal("mutable policy copy")
	}
	if s.Current(context.Background()) != nil {
		t.Fatal("current")
	}
	compiled, err := crihook.CompileOriginalCreate(crihook.Target{ID: scope().ID, Bundle: f.Bundle()}, finalized(fresh()), fresh().policy)
	receipt := OriginalEndpointReceipt{scope().Namespace, scope().ID, f.Bundle(), "unix:///run/original/shim", 3}
	ctx := context.WithValue(context.Background(), endpointKey{}, receipt)
	if err != nil || s.Publish(ctx, compiled) != nil {
		t.Fatal("publication")
	}
	wire, _ := base64.StdEncoding.DecodeString(f.queries[2]["approved_create"].(string))
	if string(wire) != string(compiled.Wire()) {
		t.Fatal("complete original wire lost")
	}
	endpoint := f.queries[2]["original_endpoint"].(map[string]interface{})
	if endpoint["container_id"] != receipt.ContainerID || endpoint["address"] != receipt.Address {
		t.Fatal("original endpoint provenance lost")
	}
	if s.Finish(context.Background(), errors.New("native uncertain")) != nil || f.closed != 1 || f.queries[3]["failed"] != true {
		t.Fatal("metadata finish")
	}
	for i, q := range f.queries {
		if q["sequence"] != uint64(i) {
			t.Fatal("sequence lost")
		}
	}
	if s.Current(context.Background()) != Rejected || s.Finish(context.Background(), nil) != Rejected || f.closed != 1 {
		t.Fatal("closed replay")
	}
}

type shimFixture struct {
	ns, id, bundle, address string
	version                 int
}

func (f shimFixture) ID() string              { return f.id }
func (f shimFixture) Namespace() string       { return f.ns }
func (f shimFixture) Bundle() string          { return f.bundle }
func (f shimFixture) Endpoint() (string, int) { return f.address, f.version }

func TestOriginalEndpointReceiptRequiresActualOriginalShimScopeAndVersion(t *testing.T) {
	for _, bad := range []string{"valid", "id", "namespace", "bundle", "version", "grpc", "vsock", "relative", "broad", "unclean", "oversize", "nil"} {
		t.Run(bad, func(t *testing.T) {
			f := fresh()
			p, err := Begin(context.Background(), f, scope())
			if err != nil {
				t.Fatal(err)
			}
			bundle := "/run/original/" + scope().ID
			shim := shimFixture{scope().Namespace, scope().ID, bundle, "ttrpc+unix:///run/original/shim", 3}
			switch bad {
			case "id":
				shim.id = strings.Repeat("b", 64)
			case "namespace":
				shim.ns = "foreign"
			case "bundle":
				shim.bundle = "/foreign/" + scope().ID
			case "version":
				shim.version = 2
			case "grpc":
				shim.address = "grpc+unix:///run/original/shim"
			case "vsock":
				shim.address = "ttrpc+vsock://1:2"
			case "relative":
				shim.address = "ttrpc+unix://relative"
			case "broad":
				shim.address = "ttrpc+unix:///"
			case "unclean":
				shim.address = "ttrpc+unix:///run/../shim"
			case "oversize":
				shim.address = "ttrpc+unix:///" + strings.Repeat("a", 108)
			}
			var original OriginalShim = shim
			if bad == "nil" {
				original = nil
			}
			err = p.PrepareOriginal(context.Background(), bundle, finalized(f), original)
			if (err == nil) != (bad == "valid") {
				t.Fatal("invalid original receipt accepted")
			}
			if (f.publishes == 1) != (bad == "valid") {
				t.Fatal("invalid receipt published")
			}
		})
	}
}

func TestLocalOriginalPublicationWithoutManagerEndpointNeverSendsPacket(t *testing.T) {
	s, f := localFixture(t)
	compiled, _ := crihook.CompileOriginalCreate(crihook.Target{ID: scope().ID, Bundle: f.Bundle()}, finalized(fresh()), fresh().policy)
	if s.Publish(context.Background(), compiled) != Rejected || len(f.queries) != 1 {
		t.Fatal("no original manager receipt accepted")
	}
}

func TestOriginalEndpointIsRecheckedAcrossPublicationWithoutReplay(t *testing.T) {
	for _, changed := range []string{"id", "namespace", "bundle", "address", "version"} {
		t.Run(changed, func(t *testing.T) {
			f := fresh()
			p := start(t, f)
			bundle := "/run/original/" + scope().ID
			shim := &shimFixture{scope().Namespace, scope().ID, bundle, "ttrpc+unix:///run/original/shim", 3}
			f.hook = func() {
				switch changed {
				case "id":
					shim.id = strings.Repeat("b", 64)
				case "namespace":
					shim.ns = "foreign"
				case "bundle":
					shim.bundle = "/foreign/" + scope().ID
				case "address":
					shim.address = "ttrpc+unix:///another"
				case "version":
					shim.version = 2
				}
			}
			if p.PrepareOriginal(context.Background(), bundle, finalized(f), shim) != Rejected || f.publishes != 1 {
				t.Fatal("original endpoint was carried stale across publication")
			}
			if p.Prepare(context.Background(), bundle, finalized(f)) != Rejected || f.publishes != 1 {
				t.Fatal("uncertain publication replayed")
			}
			if p.Finish(context.Background(), Rejected) != nil || f.observed == nil {
				t.Fatal("metadata drain outcome changed")
			}
		})
	}
}
func TestLocalOriginalMalformedIndependentPolicyAndReplies(t *testing.T) {
	for _, bad := range []string{"loss", "profile", "hash", "state", "extra", "role", "options-type", "options-empty", "options-base64", "options-wire", "options-large"} {
		t.Run(bad, func(t *testing.T) {
			f := &connectionFixture{bad: bad, options: fresh().policy.Options}
			ctx, _, _ := memberContextFixture(t)
			s := &localSession{connection: f, scope: scope(), originalContext: ctx}
			if s.initialize(context.Background()) != Rejected {
				t.Fatal("invalid policy/transport accepted")
			}
		})
	}
}
func TestLocalOriginalTransportLossNeverReplaysAndClosesOwnedConnection(t *testing.T) {
	s, f := localFixture(t)
	f.bad = "loss"
	if s.Current(context.Background()) != Rejected {
		t.Fatal("loss accepted")
	}
	f.bad = ""
	if s.Current(context.Background()) != Rejected || s.Finish(context.Background(), nil) != Rejected || len(f.queries) != 2 || f.closed != 1 {
		t.Fatal("lost exchange replayed")
	}
}
func TestLocalOriginalRejectsForeignBundleBeforePublication(t *testing.T) {
	s, f := localFixture(t)
	compiled, _ := crihook.CompileOriginalCreate(crihook.Target{ID: scope().ID, Bundle: "/foreign/" + scope().ID}, finalized(fresh()), fresh().policy)
	if s.Publish(context.Background(), compiled) != Rejected || s.Publish(context.Background(), nil) != Rejected || len(f.queries) != 1 {
		t.Fatal("foreign bundle published")
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if s.Current(ctx) != Rejected || s.Current(nil) != Rejected || len(f.queries) != 1 {
		t.Fatal("invalid context started I/O")
	}
	if source, err := NewLocalSource(""); source != nil || err != Rejected {
		t.Fatal("missing install root accepted")
	}
}

func TestLocalOriginalMissingOrUnsafeIndependentSettingsRejectedBeforePreparation(t *testing.T) {
	for _, bad := range []string{"binary-missing", "binary-relative", "root-missing", "root-relative", "root-broad", "systemd"} {
		t.Run(bad, func(t *testing.T) {
			f := &connectionFixture{options: fresh().policy.Options}
			switch bad {
			case "binary-missing":
				f.options.BinaryName = ""
			case "binary-relative":
				f.options.BinaryName = "runc"
			case "root-missing":
				f.options.Root = ""
			case "root-relative":
				f.options.Root = "runtime"
			case "root-broad":
				f.options.Root = "/"
			case "systemd":
				f.options.SystemdCgroup = true
			}
			ctx, _, _ := memberContextFixture(t)
			s := &localSession{connection: f, scope: scope(), originalContext: ctx}
			if s.initialize(context.Background()) != Rejected || len(f.queries) != 1 {
				t.Fatal("unsafe original settings accepted")
			}
		})
	}
}
