package ociproducer_test

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"

	"github.com/containerd/containerd/api/types/runc/options"
	containerd "github.com/containerd/containerd/v2/client"
	"github.com/containerd/containerd/v2/core/containers"
	v2 "github.com/containerd/containerd/v2/core/runtime/v2"
	"github.com/containerd/containerd/v2/core/sandbox"
	"github.com/containerd/containerd/v2/pkg/namespaces"
	"github.com/containerd/typeurl/v2"
	"github.com/opencontainers/runtime-spec/specs-go"
	"google.golang.org/protobuf/types/known/anypb"
	"gpu-platform-runtime-native/crihook"
	"gpu-platform-runtime-native/daemonport"
	"gpu-platform-runtime-native/ociproducer"
)

type Scope = daemonport.Scope
type OriginalSandboxReceipt = daemonport.OriginalSandboxReceipt

var Rejected = daemonport.Rejected
var WithOriginalSandbox = daemonport.WithOriginalSandbox
var ReadOriginalSandbox = daemonport.ReadOriginalSandbox

func scope() Scope { return Scope{Namespace: "k8s.io", ID: strings.Repeat("a", 64)} }

type containerStoreFixture struct {
	containers.Store
	value containers.Container
}

func (f *containerStoreFixture) Get(context.Context, string) (containers.Container, error) {
	return f.value, nil
}

type sandboxStoreFixture struct {
	sandbox.Store
	value sandbox.Sandbox
}

func (f *sandboxStoreFixture) Get(context.Context, string) (sandbox.Sandbox, error) {
	return f.value, nil
}
func metadataAny(kind string, value interface{}) typeurl.Any {
	raw, _ := json.Marshal(value)
	return &anypb.Any{TypeUrl: "github.com/containerd/cri/pkg/store/" + kind + "/Metadata", Value: raw}
}
func sandboxContextFixture(t *testing.T) (context.Context, *containerStoreFixture, *sandboxStoreFixture) {
	t.Helper()
	meta := metadataAny("sandbox", map[string]interface{}{"Version": "v1", "Metadata": map[string]interface{}{"ID": scope().ID, "Config": map[string]interface{}{"metadata": map[string]interface{}{"name": "original-pod", "namespace": "scope", "uid": "11111111-1111-4111-8111-111111111111"}}}})
	cs := &containerStoreFixture{value: containers.Container{ID: scope().ID, Runtime: containers.RuntimeInfo{Name: crihook.OriginalRuntime}, Labels: map[string]string{"io.cri-containerd.kind": "sandbox"}, Extensions: map[string]typeurl.Any{"io.cri-containerd.sandbox.metadata": meta}}}
	ss := &sandboxStoreFixture{value: sandbox.Sandbox{ID: scope().ID, Extensions: map[string]typeurl.Any{"io.cri-containerd.sandbox.metadata": meta}}}
	return context.Background(), cs, ss
}
func fresh() *struct{ policy crihook.OriginalCreatePolicy } {
	return &struct{ policy crihook.OriginalCreatePolicy }{policy: crihook.OriginalCreatePolicy{Role: crihook.CPUSandbox, Options: &options.Options{BinaryName: "/usr/bin/gpu-platform-runtime-cri", Root: "/run/gp-fixture"}}}
}

// TEST shorthand for existing scope fixtures. Production inputs stay explicit.
func OriginalSandboxSpec(scope Scope, raw []byte, hash string, policy crihook.OriginalCreatePolicy) (containerd.NewContainerOpts, error) {
	opt, err := ociproducer.OriginalSandboxSpec(scope.Namespace, scope.ID, raw, hash, policy)
	if err != nil {
		return nil, Rejected
	}
	return func(ctx context.Context, client *containerd.Client, c *containers.Container) error {
		if opt(ctx, client, c) != nil {
			return Rejected
		}
		return nil
	}, nil
}

func specSHA(raw []byte) string {
	hash := sha256.Sum256(raw)
	return hex.EncodeToString(hash[:])
}

func originalSpecFixture(t *testing.T) (context.Context, *containerStoreFixture, *sandboxStoreFixture, crihook.OriginalCreatePolicy) {
	t.Helper()
	_, cs, ss := sandboxContextFixture(t) // TEST stores/metadata, not authority.
	f := fresh()
	f.policy.Role = crihook.CPUSandbox
	encoded, err := typeurl.MarshalAny(f.policy.Options)
	if err != nil {
		t.Fatal(err)
	}
	cs.value.Runtime.Options = encoded
	return namespaces.WithNamespace(context.Background(), scope().Namespace), cs, ss, f.policy
}

func TestOriginalSandboxSpecStoreReceiptAndUpstreamBundlePreserveExactBytes(t *testing.T) {
	ctx, cs, ss, policy := originalSpecFixture(t)
	raw := []byte(`{"linux":{"devices":[],"namespaces":[],"resources":{}},"mounts":[],"ociVersion":"1.0.2","process":{"args":["/pause"],"user":{"uid":0,"gid":0}},"root":{"path":"rootfs","readonly":true}}`)
	if path := os.Getenv("GPU_PLATFORM_ORIGINAL_SANDBOX_OCI_FIXTURE"); path != "" {
		var err error
		raw, err = os.ReadFile(path) // Explicit TEST output from real Python renderer.
		if err != nil {
			t.Fatal(err)
		}
		var spec specs.Spec
		if json.Unmarshal(raw, &spec) != nil || spec.Linux == nil || !strings.HasPrefix(spec.Linux.CgroupsPath, "/system.slice/gp-sandbox-original-") || !strings.HasSuffix(spec.Linux.CgroupsPath, "/pause-"+scope().ID) {
			t.Fatal("not the original Python bounded fixture")
		}
		metadata, err := os.ReadFile(os.Getenv("GPU_PLATFORM_ORIGINAL_SANDBOX_METADATA_FIXTURE"))
		var r OriginalSandboxReceipt
		if err != nil || json.Unmarshal(metadata, &r) != nil {
			t.Fatal("missing original TEST Pod metadata")
		}
		meta := metadataAny("sandbox", map[string]interface{}{"Version": "v1", "Metadata": map[string]interface{}{"ID": scope().ID, "Config": map[string]interface{}{"metadata": map[string]interface{}{"name": r.PodName, "namespace": r.PodNamespace, "uid": r.PodUID}}}})
		cs.value.Extensions["io.cri-containerd.sandbox.metadata"] = meta
		ss.value.Extensions["io.cri-containerd.sandbox.metadata"] = meta
	}
	original := append([]byte(nil), raw...)
	opt, err := OriginalSandboxSpec(scope(), raw, specSHA(raw), policy)
	if err != nil {
		t.Fatal(err)
	}
	raw[0] = '!' // No alias to the creator's original buffer.
	if opt(ctx, nil, &cs.value) != nil || !bytes.Equal(cs.value.Spec.GetValue(), original) || !typeurl.Is(cs.value.Spec, &specs.Spec{}) {
		t.Fatal("original store encoding changed")
	}
	ss.value.Spec = cs.value.Spec
	accepted, err := WithOriginalSandbox(ctx, cs, ss, scope())
	if err != nil {
		t.Fatal(err)
	}
	receipt, err := ReadOriginalSandbox(accepted)
	if err != nil {
		t.Fatal(err)
	}
	directory := t.TempDir()
	bundle, err := v2.NewBundle(ctx, filepath.Join(directory, "root"), filepath.Join(directory, "state"), scope().ID, cs.value.Spec)
	if err != nil {
		t.Fatal(err)
	}
	config, err := os.ReadFile(filepath.Join(bundle.Path, "config.json"))
	if err != nil || !bytes.Equal(config, original) {
		t.Fatal("original upstream bundle did not retain canonical bytes")
	}
	if got, err := ReadOriginalSandbox(accepted); err != nil || got != receipt {
		t.Fatal("bundle creation changed accepted store identity")
	}
	if path := os.Getenv("GPU_PLATFORM_ORIGINAL_SANDBOX_RECEIPT_FIXTURE"); path != "" {
		output, _ := json.Marshal(receipt)
		if os.WriteFile(path, output, 0600) != nil {
			t.Fatal("could not return original TEST-store receipt")
		}
	}
	cs.value.Spec.GetValue()[0] = '!'
	if _, err := ReadOriginalSandbox(accepted); err != Rejected {
		t.Fatal("accepted original spec mutation was rebased")
	}
}

func TestOriginalSandboxSpecRefusesInvalidOriginalInput(t *testing.T) {
	for _, bad := range []string{"namespace", "CID", "empty", "oversize", "json", "hash", "hash-case", "role", "options"} {
		t.Run(bad, func(t *testing.T) {
			_, _, _, policy := originalSpecFixture(t)
			target, raw := scope(), []byte(`{"ociVersion":"1.0.2"}`)
			hash := specSHA(raw)
			switch bad {
			case "namespace":
				target.Namespace = "default"
			case "CID":
				target.ID = "unknown"
			case "empty":
				raw = nil
			case "oversize":
				raw = bytes.Repeat([]byte(" "), 1048577)
			case "json":
				raw = []byte("{")
			case "hash":
				hash = strings.Repeat("0", 64)
			case "hash-case":
				hash = strings.ToUpper(hash)
			case "role":
				policy.Role = crihook.GPUApplication
			case "options":
				policy.Options = nil
			}
			if opt, err := OriginalSandboxSpec(target, raw, hash, policy); err != Rejected || opt != nil {
				t.Fatal("invalid original serialization input accepted")
			}
		})
	}
}

func TestOriginalSandboxSpecNeverRewritesOrAdoptsForeignContainer(t *testing.T) {
	for _, bad := range []string{"nil-context", "cancel", "namespace", "nil-container", "CID", "spec", "parent", "kind", "runtime", "options", "nil-options", "typed-nil-options", "oversized-options"} {
		t.Run(bad, func(t *testing.T) {
			ctx, cs, _, policy := originalSpecFixture(t)
			raw := []byte(`{"ociVersion":"1.0.2"}`)
			opt, err := OriginalSandboxSpec(scope(), raw, specSHA(raw), policy)
			if err != nil {
				t.Fatal(err)
			}
			container := &cs.value
			switch bad {
			case "nil-context":
				ctx = nil
			case "cancel":
				var cancel context.CancelFunc
				ctx, cancel = context.WithCancel(ctx)
				cancel()
			case "namespace":
				ctx = namespaces.WithNamespace(ctx, "default")
			case "nil-container":
				container = nil
			case "CID":
				container.ID = strings.Repeat("b", 64)
			case "spec":
				container.Spec = metadataAny("fixture", "existing")
			case "parent":
				container.SandboxID = strings.Repeat("b", 64)
			case "kind":
				container.Labels["io.cri-containerd.kind"] = "container"
			case "runtime":
				container.Runtime.Name = "io.containerd.runc.v2"
			case "options":
				container.Runtime.Options, _ = typeurl.MarshalAny(&options.Options{BinaryName: "/foreign"})
			case "nil-options":
				container.Runtime.Options = nil
			case "typed-nil-options":
				var value *anypb.Any
				container.Runtime.Options = value
			case "oversized-options":
				container.Runtime.Options = &anypb.Any{Value: bytes.Repeat([]byte("x"), 32769)}
			}
			before := cs.value.Spec
			if opt(ctx, nil, container) != Rejected || cs.value.Spec != before {
				t.Fatal("incoming/foreign/pre-existing spec adopted or changed")
			}
		})
	}
}

func TestOriginalSandboxSpecSnapshotConcurrentIndependentInputs(t *testing.T) {
	ctx, cs, _, policy := originalSpecFixture(t)
	raw := []byte(`{"ociVersion":"1.0.2"}`)
	opt, err := OriginalSandboxSpec(scope(), raw, specSHA(raw), policy)
	if err != nil {
		t.Fatal(err)
	}
	policy.Options.BinaryName = "/mutated-after-snapshot"
	var wg sync.WaitGroup
	for range 32 {
		wg.Add(1)
		go func() {
			defer wg.Done()
			copy := cs.value
			if opt(ctx, nil, &copy) != nil {
				t.Error("immutable original snapshot changed")
			}
			if opt(ctx, nil, &copy) != Rejected {
				t.Error("existing spec rewritten")
			}
		}()
	}
	wg.Wait()
	if cs.value.Spec != nil {
		t.Fatal("original input aliased independent output")
	}
}
