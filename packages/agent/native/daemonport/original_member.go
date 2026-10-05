package daemonport

import (
	"context"

	"github.com/containerd/containerd/v2/core/containers"
	"github.com/containerd/containerd/v2/core/sandbox"
	"github.com/containerd/containerd/v2/pkg/namespaces"
	"gpu-platform-runtime-native/crihook"
)

// WithOriginalMember selects ONLY the original daemon store's role. Empty
// SandboxID, labels in CreateOpts or an incoming request cannot enroll a pause.
// Both independent readers keep their original immutable store/Pod receipts.
func WithOriginalMember(ctx context.Context, cs containers.Store, ss sandbox.Store, scope Scope, parent string) (context.Context, error) {
	if ctx == nil || ctx.Err() != nil || cs == nil || ss == nil || scope.Namespace != "k8s.io" || !containerPattern.MatchString(scope.ID) || ctx.Value(originalContainerKey{}) != nil || ctx.Value(originalSandboxKey{}) != nil {
		return nil, Rejected
	}
	c, err := cs.Get(namespaces.WithNamespace(ctx, scope.Namespace), scope.ID)
	if err != nil || c.ID != scope.ID || c.Runtime.Name != crihook.OriginalRuntime {
		return nil, Rejected
	}
	switch c.Labels["io.cri-containerd.kind"] {
	case "container":
		if c.SandboxID != parent || !containerPattern.MatchString(parent) {
			return nil, Rejected
		}
		return WithOriginalContainer(ctx, cs, ss, scope)
	case "sandbox":
		if parent != "" || c.SandboxID != "" {
			return nil, Rejected
		}
		return WithOriginalSandbox(ctx, cs, ss, scope)
	default:
		return nil, Rejected
	}
}

type originalMember struct {
	namespace, id, podUID, role string
	record                      map[string]interface{}
}

func readOriginalMember(ctx context.Context) (originalMember, error) {
	if ctx == nil {
		return originalMember{}, Rejected
	}
	app, pause := ctx.Value(originalContainerKey{}) != nil, ctx.Value(originalSandboxKey{}) != nil
	if app == pause {
		return originalMember{}, Rejected
	} // no missing/ambiguous/fallback role
	if pause {
		r, err := ReadOriginalSandbox(ctx)
		if err != nil {
			return originalMember{}, Rejected
		}
		return originalMember{r.Namespace, r.ContainerID, r.PodUID, crihook.CPUSandbox, r.record()}, nil
	}
	r, err := ReadOriginalContainer(ctx)
	if err != nil {
		return originalMember{}, Rejected
	}
	return originalMember{r.Namespace, r.ContainerID, r.PodUID, crihook.GPUApplication, r.record()}, nil
}

func sameOriginalMember(a, b originalMember) bool {
	ah, ae := identitySHA(a.record)
	bh, be := identitySHA(b.record)
	return ae == nil && be == nil && a.role == b.role && a.namespace == b.namespace && a.id == b.id && a.podUID == b.podUID && ah == bh
}
