package daemonport

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"regexp"

	"github.com/containerd/containerd/v2/core/containers"
	"github.com/containerd/containerd/v2/core/sandbox"
	"github.com/containerd/containerd/v2/pkg/namespaces"
	"github.com/containerd/typeurl/v2"
	"gpu-platform-runtime-native/crihook"
)

// OriginalContainerReceipt is identity ONLY, from ORIGINAL stores before
// NewBundle. It never approves OCI labels, enrolls a CID or grants GPU/fence.
type OriginalContainerReceipt struct {
	Namespace       string `json:"namespace"`
	ContainerID     string `json:"container_id"`
	SandboxID       string `json:"sandbox_id"`
	Kind            string `json:"kind"`
	Runtime         string `json:"runtime"`
	PodNamespace    string `json:"pod_namespace"`
	PodName         string `json:"pod_name"`
	PodUID          string `json:"pod_uid"`
	ContainerName   string `json:"container_name"`
	ContainerSHA256 string `json:"container_record_sha256"`
	SandboxSHA256   string `json:"sandbox_record_sha256"`
}

type originalContainerKey struct{}
type originalContainerState struct {
	containers containers.Store
	sandboxes  sandbox.Store
	scope      Scope
	receipt    OriginalContainerReceipt
}

var podUIDPattern = regexp.MustCompile(`^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$`)
var podNamePattern = regexp.MustCompile(`^[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?$`)

func anyIdentity(value typeurl.Any) interface{} {
	if value == nil {
		return nil
	}
	h := sha256.Sum256(value.GetValue())
	return map[string]interface{}{"type": value.GetTypeUrl(), "sha256": hex.EncodeToString(h[:])}
}
func extensionsIdentity(values map[string]typeurl.Any) map[string]interface{} {
	result := make(map[string]interface{}, len(values))
	for name, value := range values {
		result[name] = anyIdentity(value)
	}
	return result
}
func identitySHA(value interface{}) (string, error) {
	raw, err := json.Marshal(value)
	if err != nil || len(raw) > 524288 {
		return "", Rejected
	}
	h := sha256.Sum256(raw)
	return hex.EncodeToString(h[:]), nil
}

func (s *originalContainerState) read(ctx context.Context) (OriginalContainerReceipt, error) {
	var r OriginalContainerReceipt
	if ctx == nil || ctx.Err() != nil || s == nil || s.containers == nil || s.sandboxes == nil {
		return r, Rejected
	}
	ctx = namespaces.WithNamespace(ctx, s.scope.Namespace) // ORIGINAL retained namespace, never incoming selection.
	c, err := s.containers.Get(ctx, s.scope.ID)
	if err != nil || c.ID != s.scope.ID || c.Runtime.Name != crihook.OriginalRuntime || c.Labels["io.cri-containerd.kind"] != "container" || !containerPattern.MatchString(c.SandboxID) {
		return r, Rejected
	}
	b, err := s.sandboxes.Get(ctx, c.SandboxID)
	if err != nil || b.ID != c.SandboxID {
		return r, Rejected
	}
	cm, sm := c.Extensions["io.cri-containerd.container.metadata"], b.Extensions["io.cri-containerd.sandbox.metadata"]
	if cm == nil || sm == nil || cm.GetTypeUrl() != "github.com/containerd/cri/pkg/store/container/Metadata" || sm.GetTypeUrl() != "github.com/containerd/cri/pkg/store/sandbox/Metadata" || len(cm.GetValue()) > 524288 || len(sm.GetValue()) > 524288 {
		return r, Rejected
	}
	var container struct {
		Version  string
		Metadata struct {
			ID, SandboxID string
			Config        struct{ Metadata struct{ Name string } }
		}
	}
	var pod struct {
		Version  string
		Metadata struct {
			ID     string
			Config struct {
				Metadata struct{ Name, Namespace, Uid string }
			}
		}
	}
	if json.Unmarshal(cm.GetValue(), &container) != nil || json.Unmarshal(sm.GetValue(), &pod) != nil || container.Version != "v1" || pod.Version != "v1" || container.Metadata.ID != c.ID || container.Metadata.SandboxID != c.SandboxID || pod.Metadata.ID != b.ID || container.Metadata.Config.Metadata.Name != "engine" {
		return r, Rejected
	}
	p := pod.Metadata.Config.Metadata
	if !podNamePattern.MatchString(p.Name) || !podNamePattern.MatchString(p.Namespace) || !podUIDPattern.MatchString(p.Uid) {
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
	return OriginalContainerReceipt{s.scope.Namespace, c.ID, b.ID, "container", c.Runtime.Name, p.Namespace, p.Name, p.Uid, "engine", csha, bsha}, nil
}

// WithOriginalContainer reads the existing installation-owned stores. The
// original TaskManager supplies its own stores, not a request-selected reader.
func WithOriginalContainer(ctx context.Context, cs containers.Store, ss sandbox.Store, scope Scope) (context.Context, error) {
	if ctx == nil || !namespacePattern.MatchString(scope.Namespace) || !containerPattern.MatchString(scope.ID) {
		return nil, Rejected
	}
	s := &originalContainerState{containers: cs, sandboxes: ss, scope: scope}
	r, err := s.read(ctx)
	if err != nil {
		return nil, Rejected
	}
	s.receipt = r
	return context.WithValue(ctx, originalContainerKey{}, s), nil
}

func ReadOriginalContainer(ctx context.Context) (OriginalContainerReceipt, error) {
	if ctx == nil {
		return OriginalContainerReceipt{}, Rejected
	}
	s, ok := ctx.Value(originalContainerKey{}).(*originalContainerState)
	if !ok || s == nil {
		return OriginalContainerReceipt{}, Rejected
	}
	r, err := s.read(ctx)
	if err != nil || r != s.receipt {
		return OriginalContainerReceipt{}, Rejected
	}
	return r, nil
}

func (r OriginalContainerReceipt) record() map[string]interface{} {
	return map[string]interface{}{"namespace": r.Namespace, "container_id": r.ContainerID, "sandbox_id": r.SandboxID, "kind": r.Kind, "runtime": r.Runtime, "pod_namespace": r.PodNamespace, "pod_name": r.PodName, "pod_uid": r.PodUID, "container_name": r.ContainerName, "container_record_sha256": r.ContainerSHA256, "sandbox_record_sha256": r.SandboxSHA256}
}
