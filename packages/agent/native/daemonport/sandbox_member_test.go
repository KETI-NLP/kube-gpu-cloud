package daemonport

import (
	"context"
	"encoding/json"
	"strings"
	"sync"
	"testing"

	"github.com/containerd/typeurl/v2"
	"google.golang.org/protobuf/types/known/anypb"
)

func sandboxContextFixture(t *testing.T) (context.Context, *containerStoreFixture, *sandboxStoreFixture) {
	t.Helper()
	_, cs, ss := memberContextFixture(t)
	ss.value.ID = scope().ID
	meta := metadataAny("sandbox", map[string]interface{}{"Version": "v1", "Metadata": map[string]interface{}{"ID": scope().ID, "Config": map[string]interface{}{"metadata": map[string]interface{}{"name": "original-pod", "namespace": "scope", "uid": "11111111-1111-4111-8111-111111111111"}}}})
	cs.value.SandboxID = ""
	cs.value.Labels["io.cri-containerd.kind"] = "sandbox"
	cs.value.Extensions = map[string]typeurl.Any{"io.cri-containerd.sandbox.metadata": meta}
	ss.value.Extensions = map[string]typeurl.Any{"io.cri-containerd.sandbox.metadata": &anypb.Any{TypeUrl: meta.GetTypeUrl(), Value: append([]byte(nil), meta.GetValue()...)}}
	ctx, err := WithOriginalSandbox(context.Background(), cs, ss, scope())
	if err != nil {
		t.Fatal("original pause store capture")
	}
	return ctx, cs, ss
}

func TestOriginalSandboxReceiptUsesOwnCIDWithoutFakeEngineOrAllocation(t *testing.T) {
	ctx, _, _ := sandboxContextFixture(t)
	r, err := ReadOriginalSandbox(ctx)
	if err != nil || r.ContainerID != scope().ID || r.Kind != "sandbox" || r.PodName != "original-pod" {
		t.Fatal("pause identity lost")
	}
	raw, _ := json.Marshal(r)
	var record map[string]interface{}
	json.Unmarshal(raw, &record)
	if len(record) != 9 || record["container_name"] != nil || record["allocation_id"] != nil || record["sandbox_id"] != nil {
		t.Fatal("pause acquired synthetic GPU/parent fields")
	}
	if _, err := ReadOriginalContainer(ctx); err != Rejected {
		t.Fatal("pause entered GPU receipt")
	}
	if _, err := ReadOriginalSandbox(context.Background()); err != Rejected {
		t.Fatal("caller bypassed original store")
	}
	var wg sync.WaitGroup
	for range 32 {
		wg.Add(1)
		go func() {
			defer wg.Done()
			got, err := ReadOriginalSandbox(ctx)
			if err != nil || got != r {
				t.Error("concurrent original receipt changed")
			}
		}()
	}
	wg.Wait()
}

func TestOriginalSandboxLossOrMutationNeverRebases(t *testing.T) {
	for _, bad := range []string{"cid", "parent", "kind", "runtime", "image", "spec", "options", "snapshot", "container-404", "sandbox-404", "store-id", "container-extension", "sandbox-extension", "config", "version"} {
		t.Run(bad, func(t *testing.T) {
			ctx, cs, ss := sandboxContextFixture(t)
			switch bad {
			case "cid":
				cs.value.ID = strings.Repeat("f", 64)
			case "parent":
				cs.value.SandboxID = strings.Repeat("f", 64)
			case "kind":
				cs.value.Labels["io.cri-containerd.kind"] = "container"
			case "runtime":
				cs.value.Runtime.Name = "io.containerd.runc.v2"
			case "image":
				cs.value.Image = "changed"
			case "spec":
				cs.value.Spec = metadataAny("fixture", "changed")
			case "options":
				cs.value.Runtime.Options = metadataAny("fixture", "changed")
			case "snapshot":
				cs.value.SnapshotKey = "changed"
			case "container-404":
				cs.err = Rejected
			case "sandbox-404":
				ss.err = Rejected
			case "store-id":
				ss.value.ID = strings.Repeat("f", 64)
			case "container-extension":
				delete(cs.value.Extensions, "io.cri-containerd.sandbox.metadata")
			case "sandbox-extension":
				delete(ss.value.Extensions, "io.cri-containerd.sandbox.metadata")
			case "config", "version":
				version := "v1"
				if bad == "version" {
					version = "v2"
				}
				ss.value.Extensions["io.cri-containerd.sandbox.metadata"] = metadataAny("sandbox", map[string]interface{}{"Version": version, "Metadata": map[string]interface{}{"ID": scope().ID, "Config": map[string]interface{}{"metadata": map[string]interface{}{"name": "foreign", "namespace": "scope", "uid": "11111111-1111-4111-8111-111111111111"}}}})
			}
			if _, err := ReadOriginalSandbox(ctx); err != Rejected {
				t.Fatal("changed/lost pause store became authority")
			}
			if _, err := WithOriginalSandbox(context.Background(), cs, ss, scope()); err != Rejected && bad != "image" && bad != "spec" && bad != "options" && bad != "snapshot" {
				t.Fatal("invalid initial pause store adopted")
			}
		})
	}
}

func TestOriginalSandboxPodConfigNeverRoundsInt64Resources(t *testing.T) {
	a, err := podConfig(json.RawMessage(`{"memory":9007199254740992}`))
	if err != nil {
		t.Fatal("valid original int64 config")
	}
	b, err := podConfig(json.RawMessage(`{"memory":9007199254740993}`))
	if err != nil {
		t.Fatal("valid changed int64 config")
	}
	x, _ := identitySHA(a)
	y, _ := identitySHA(b)
	if x == y {
		t.Fatal("distinct original CRI resources rounded together")
	}
}
