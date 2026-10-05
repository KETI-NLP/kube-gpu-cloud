package daemonport

import (
	"bytes"
	"context"
	"encoding/json"

	"github.com/containerd/containerd/v2/core/containers"
	"github.com/containerd/containerd/v2/core/sandbox"
	"github.com/containerd/containerd/v2/pkg/namespaces"
	"gpu-platform-runtime-native/crihook"
)

// OriginalSandboxReceipt describes the ORIGINAL pause container and sandbox
// store, not a GPU application, native policy or positive execution authority.
// No fabricated engine name, parent SandboxID or allocation is needed.
type OriginalSandboxReceipt struct {
	Namespace       string `json:"namespace"`
	ContainerID     string `json:"container_id"`
	Kind            string `json:"kind"`
	Runtime         string `json:"runtime"`
	PodNamespace    string `json:"pod_namespace"`
	PodName         string `json:"pod_name"`
	PodUID          string `json:"pod_uid"`
	ContainerSHA256 string `json:"container_record_sha256"`
	SandboxSHA256   string `json:"sandbox_record_sha256"`
}

type originalSandboxKey struct{}
type originalSandboxState struct {
	containers containers.Store
	sandboxes  sandbox.Store
	scope      Scope
	receipt    OriginalSandboxReceipt
}

type originalPodMetadata struct {
	Version  string
	Metadata struct {
		ID     string
		Config json.RawMessage
	}
}

func podConfig(raw json.RawMessage) (map[string]interface{}, error) {
	var result map[string]interface{}
	decoder := json.NewDecoder(bytes.NewReader(raw))
	decoder.UseNumber() // Preserve exact CRI int64 resources, never round to float64.
	if decoder.Decode(&result) != nil || result == nil {
		return nil, Rejected
	}
	return result, nil
}

func (s *originalSandboxState) read(ctx context.Context) (OriginalSandboxReceipt, error) {
	var r OriginalSandboxReceipt
	if ctx == nil || ctx.Err() != nil || s == nil || s.containers == nil || s.sandboxes == nil {
		return r, Rejected
	}
	ctx = namespaces.WithNamespace(ctx, s.scope.Namespace)
	c, err := s.containers.Get(ctx, s.scope.ID)
	if err != nil || c.ID != s.scope.ID || c.SandboxID != "" || c.Runtime.Name != crihook.OriginalRuntime || c.Labels["io.cri-containerd.kind"] != "sandbox" {
		return r, Rejected
	}
	b, err := s.sandboxes.Get(ctx, s.scope.ID)
	if err != nil || b.ID != c.ID {
		return r, Rejected
	}
	cm, sm := c.Extensions["io.cri-containerd.sandbox.metadata"], b.Extensions["io.cri-containerd.sandbox.metadata"]
	if cm == nil || sm == nil || cm.GetTypeUrl() != "github.com/containerd/cri/pkg/store/sandbox/Metadata" || sm.GetTypeUrl() != cm.GetTypeUrl() || len(cm.GetValue()) > 524288 || len(sm.GetValue()) > 524288 {
		return r, Rejected
	}
	var container, pod originalPodMetadata
	if json.Unmarshal(cm.GetValue(), &container) != nil || json.Unmarshal(sm.GetValue(), &pod) != nil || container.Version != "v1" || pod.Version != "v1" || container.Metadata.ID != c.ID || pod.Metadata.ID != b.ID {
		return r, Rejected
	}
	// ProcessLabel/NetNSPath can differ across the original controller stages.
	// Pod CONFIG (not only labels/UID) must nevertheless match both stores.
	cc, err := podConfig(container.Metadata.Config)
	if err != nil {
		return r, Rejected
	}
	pc, err := podConfig(pod.Metadata.Config)
	if err != nil {
		return r, Rejected
	}
	ch, err := identitySHA(cc)
	if err != nil {
		return r, Rejected
	}
	ph, err := identitySHA(pc)
	if err != nil || ch != ph {
		return r, Rejected
	}
	var config struct {
		Metadata struct{ Name, Namespace, Uid string }
	}
	if json.Unmarshal(pod.Metadata.Config, &config) != nil || !podNamePattern.MatchString(config.Metadata.Name) || !podNamePattern.MatchString(config.Metadata.Namespace) || !podUIDPattern.MatchString(config.Metadata.Uid) {
		return r, Rejected
	}
	csha, err := identitySHA(map[string]interface{}{"id": c.ID, "sandbox_id": c.SandboxID, "runtime": c.Runtime.Name, "runtime_options": anyIdentity(c.Runtime.Options), "spec": anyIdentity(c.Spec), "labels": c.Labels, "image": c.Image, "snapshot_key": c.SnapshotKey, "snapshotter": c.Snapshotter, "created_at": c.CreatedAt, "updated_at": c.UpdatedAt, "extensions": extensionsIdentity(c.Extensions)})
	if err != nil {
		return r, Rejected
	}
	bsha, err := identitySHA(map[string]interface{}{"id": b.ID, "runtime": b.Runtime.Name, "runtime_options": anyIdentity(b.Runtime.Options), "spec": anyIdentity(b.Spec), "labels": b.Labels, "sandboxer": b.Sandboxer, "created_at": b.CreatedAt, "updated_at": b.UpdatedAt, "extensions": extensionsIdentity(b.Extensions)})
	if err != nil {
		return r, Rejected
	}
	p := config.Metadata
	return OriginalSandboxReceipt{s.scope.Namespace, c.ID, "sandbox", c.Runtime.Name, p.Namespace, p.Name, p.Uid, csha, bsha}, nil
}

// Explicitly independent from WithOriginalContainer and its GPU-only Source.
// The original TaskManager's role selector can pass this independent receipt
// into the same LocalSource. It never enrolls it as a GPU container/grant.
func WithOriginalSandbox(ctx context.Context, cs containers.Store, ss sandbox.Store, scope Scope) (context.Context, error) {
	if ctx == nil || scope.Namespace != "k8s.io" || !containerPattern.MatchString(scope.ID) {
		return nil, Rejected
	}
	s := &originalSandboxState{containers: cs, sandboxes: ss, scope: scope}
	r, err := s.read(ctx)
	if err != nil {
		return nil, Rejected
	}
	s.receipt = r
	return context.WithValue(ctx, originalSandboxKey{}, s), nil
}

func ReadOriginalSandbox(ctx context.Context) (OriginalSandboxReceipt, error) {
	if ctx == nil {
		return OriginalSandboxReceipt{}, Rejected
	}
	s, ok := ctx.Value(originalSandboxKey{}).(*originalSandboxState)
	if !ok || s == nil {
		return OriginalSandboxReceipt{}, Rejected
	}
	r, err := s.read(ctx)
	if err != nil || r != s.receipt {
		return OriginalSandboxReceipt{}, Rejected
	}
	return r, nil
}

func (r OriginalSandboxReceipt) record() map[string]interface{} {
	return map[string]interface{}{"namespace": r.Namespace, "container_id": r.ContainerID, "kind": r.Kind, "runtime": r.Runtime, "pod_namespace": r.PodNamespace, "pod_name": r.PodName, "pod_uid": r.PodUID, "container_record_sha256": r.ContainerSHA256, "sandbox_record_sha256": r.SandboxSHA256}
}
