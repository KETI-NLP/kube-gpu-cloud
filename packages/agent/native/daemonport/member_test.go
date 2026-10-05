package daemonport

import (
	"context"
	"encoding/json"
	"strings"
	"testing"

	"github.com/containerd/containerd/v2/core/containers"
	"github.com/containerd/containerd/v2/core/sandbox"
	"github.com/containerd/typeurl/v2"
	"google.golang.org/protobuf/types/known/anypb"
	"gpu-platform-runtime-native/crihook"
)

type containerStoreFixture struct {
	containers.Store
	value containers.Container
	err   error
}

func (f *containerStoreFixture) Get(context.Context, string) (containers.Container, error) {
	return f.value, f.err
}

type sandboxStoreFixture struct {
	sandbox.Store
	value sandbox.Sandbox
	err   error
}

func (f *sandboxStoreFixture) Get(context.Context, string) (sandbox.Sandbox, error) {
	return f.value, f.err
}
func metadataAny(kind string, value interface{}) typeurl.Any {
	raw, _ := json.Marshal(value)
	return &anypb.Any{TypeUrl: "github.com/containerd/cri/pkg/store/" + kind + "/Metadata", Value: raw}
}
func memberContextFixture(t *testing.T) (context.Context, *containerStoreFixture, *sandboxStoreFixture) {
	t.Helper()
	id, sb := scope().ID, strings.Repeat("b", 64)
	cs := &containerStoreFixture{value: containers.Container{ID: id, SandboxID: sb, Runtime: containers.RuntimeInfo{Name: crihook.OriginalRuntime}, Labels: map[string]string{"io.cri-containerd.kind": "container"}, Extensions: map[string]typeurl.Any{"io.cri-containerd.container.metadata": metadataAny("container", map[string]interface{}{"Version": "v1", "Metadata": map[string]interface{}{"ID": id, "SandboxID": sb, "Config": map[string]interface{}{"metadata": map[string]interface{}{"name": "engine"}}}})}}}
	ss := &sandboxStoreFixture{value: sandbox.Sandbox{ID: sb, Extensions: map[string]typeurl.Any{"io.cri-containerd.sandbox.metadata": metadataAny("sandbox", map[string]interface{}{"Version": "v1", "Metadata": map[string]interface{}{"ID": sb, "Config": map[string]interface{}{"metadata": map[string]interface{}{"name": "original-pod", "namespace": "scope", "uid": "11111111-1111-4111-8111-111111111111"}}}})}}}
	ctx, err := WithOriginalContainer(context.Background(), cs, ss, scope())
	if err != nil {
		t.Fatal("original store capture")
	}
	return ctx, cs, ss
}
func TestOriginalContainerStoreReceiptAndCopiesAreIdentityOnly(t *testing.T) {
	ctx, _, _ := memberContextFixture(t)
	r, err := ReadOriginalContainer(ctx)
	if err != nil || r.ContainerID != scope().ID || r.Kind != "container" || r.PodName != "original-pod" || r.ContainerName != "engine" {
		t.Fatal("original identity lost")
	}
	copy := r.record()
	copy["pod_uid"] = "foreign"
	r2, err := ReadOriginalContainer(ctx)
	if err != nil || r != r2 {
		t.Fatal("mutable receipt aliases original")
	}
	if _, err := ReadOriginalContainer(context.Background()); err != Rejected {
		t.Fatal("incoming record used without original stores")
	}
}
func TestOriginalContainerMetadataChangesOrAbsenceNeverRebase(t *testing.T) {
	for _, bad := range []string{"container-id", "sandbox-id", "runtime", "kind", "image", "spec", "label", "container-extension", "sandbox-extension", "pod", "container-404", "sandbox-404"} {
		t.Run(bad, func(t *testing.T) {
			ctx, cs, ss := memberContextFixture(t)
			switch bad {
			case "container-id":
				cs.value.ID = strings.Repeat("c", 64)
			case "sandbox-id":
				cs.value.SandboxID = strings.Repeat("c", 64)
			case "runtime":
				cs.value.Runtime.Name = "io.containerd.runc.v2"
			case "kind":
				cs.value.Labels["io.cri-containerd.kind"] = "sandbox"
			case "image":
				cs.value.Image = "changed"
			case "spec":
				cs.value.Spec = &anypb.Any{TypeUrl: "fixture", Value: []byte("changed")}
			case "label":
				cs.value.Labels["new"] = "changed"
			case "container-extension":
				delete(cs.value.Extensions, "io.cri-containerd.container.metadata")
			case "sandbox-extension":
				delete(ss.value.Extensions, "io.cri-containerd.sandbox.metadata")
			case "pod":
				ss.value.Extensions["io.cri-containerd.sandbox.metadata"].(*anypb.Any).Value = []byte(`{"Version":"v1","Metadata":{"ID":"foreign"}}`)
			case "container-404":
				cs.err = Rejected
			case "sandbox-404":
				ss.err = Rejected
			}
			if _, err := ReadOriginalContainer(ctx); err != Rejected {
				t.Fatal("changed original store adopted")
			}
		})
	}
}
func TestLocalOriginalStoreChangesDuringBeginConsumeSessionWithoutReplay(t *testing.T) {
	ctx, cs, _ := memberContextFixture(t)
	f := &connectionFixture{options: fresh().policy.Options, hook: func() { cs.value.Image = "changed during metadata reply" }}
	s := &localSession{connection: f, scope: scope(), originalContext: ctx}
	if s.initialize(context.Background()) != Rejected || !s.lost || len(f.queries) != 1 {
		t.Fatal("I/O mutation adopted")
	}
	f.hook = nil
	if s.Current(context.Background()) != Rejected || len(f.queries) != 1 {
		t.Fatal("uncertain begin replayed")
	}
}
