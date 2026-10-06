package ociproducer

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"path/filepath"
	"reflect"
	"regexp"

	"github.com/containerd/containerd/api/types/runc/options"
	containerd "github.com/containerd/containerd/v2/client"
	"github.com/containerd/containerd/v2/core/sandbox"
	"github.com/containerd/containerd/v2/pkg/namespaces"
	"github.com/containerd/typeurl/v2"
	imagespec "github.com/opencontainers/image-spec/specs-go/v1"
	"github.com/opencontainers/runtime-spec/specs-go"
	"google.golang.org/protobuf/proto"
	"gpu-platform-runtime-native/crihook"
)

const originalNetworkProfile = "gpu-platform-original-sandbox-network/v1"

var originalPodName = regexp.MustCompile(`^[a-z0-9]([a-z0-9.-]{0,251}[a-z0-9])?$`)

// OriginalSandboxPreparationStore is the ORIGINAL controller's SandboxStore,
// never a task-selected store/annotation or a positive authority callback.
type OriginalSandboxPreparationStore interface {
	Get(context.Context, string) (sandbox.Sandbox, error)
}

type originalNetworkState struct {
	store                OriginalSandboxPreparationStore
	cid, podUID, network string
	policy               crihook.OriginalCreatePolicy
	receipt              map[string]interface{}
	image                *imagespec.Image
	user                 map[string]interface{}
	processUser          *specs.User
}

func originalAnyIdentity(a typeurl.Any) interface{} {
	if a == nil {
		return nil
	}
	h := sha256.Sum256(a.GetValue())
	return map[string]interface{}{"type": a.GetTypeUrl(), "sha256": hex.EncodeToString(h[:])}
}

func (s *originalNetworkState) read(ctx context.Context) (map[string]interface{}, error) {
	if ctx == nil || ctx.Err() != nil || s == nil || s.store == nil || !containerPattern.MatchString(s.cid) || !podPattern.MatchString(s.podUID) {
		return nil, rejected
	}
	ns, err := namespaces.NamespaceRequired(ctx)
	if err != nil || ns != "k8s.io" {
		return nil, rejected
	}
	b, err := s.store.Get(ctx, s.cid)
	if err != nil || b.ID != s.cid || b.Runtime.Name != crihook.OriginalRuntime || b.Sandboxer != "podsandbox" || b.Spec != nil {
		return nil, rejected
	}
	runtimeOpts := new(options.Options)
	if b.Runtime.Options == nil || len(b.Runtime.Options.GetValue()) > 32768 || typeurl.UnmarshalTo(b.Runtime.Options, runtimeOpts) != nil || !proto.Equal(runtimeOpts, s.policy.Options) {
		return nil, rejected
	}
	m := b.Extensions["io.cri-containerd.sandbox.metadata"]
	if m == nil || m.GetTypeUrl() != "github.com/containerd/cri/pkg/store/sandbox/Metadata" || len(m.GetValue()) > 524288 {
		return nil, rejected
	}
	var pod struct {
		Version  string
		Metadata struct {
			ID, NetNSPath string
			Config        struct {
				Metadata struct{ Name, Namespace, Uid string }
				Linux    struct {
					SecurityContext json.RawMessage `json:"security_context"`
				} `json:"linux"`
			}
		}
	}
	if json.Unmarshal(m.GetValue(), &pod) != nil || pod.Version != "v1" || pod.Metadata.ID != s.cid || pod.Metadata.NetNSPath != s.network || !filepath.IsAbs(s.network) || filepath.Clean(s.network) != s.network {
		return nil, rejected
	}
	p := pod.Metadata.Config.Metadata
	if p.Uid != s.podUID || !originalPodName.MatchString(p.Name) || !originalPodName.MatchString(p.Namespace) {
		return nil, rejected
	}
	if s.image != nil {
		s.user, s.processUser, err = originalUserIdentity(s.image.Config.User, pod.Metadata.Config.Linux.SecurityContext)
		if err != nil {
			return nil, rejected
		}
	}
	extensions := map[string]interface{}{}
	for k, v := range b.Extensions {
		extensions[k] = originalAnyIdentity(v)
	}
	raw, err := json.Marshal(map[string]interface{}{"id": b.ID, "runtime": b.Runtime.Name, "runtime_options": originalAnyIdentity(b.Runtime.Options), "spec": originalAnyIdentity(b.Spec), "labels": b.Labels, "sandboxer": b.Sandboxer, "created_at": b.CreatedAt, "updated_at": b.UpdatedAt, "extensions": extensions})
	if err != nil || len(raw) > 524288 {
		return nil, rejected
	}
	h := sha256.Sum256(raw)
	return map[string]interface{}{"profile": originalNetworkProfile, "namespace": "k8s.io", "container_id": s.cid, "runtime": b.Runtime.Name, "pod_namespace": p.Namespace, "pod_name": p.Name, "pod_uid": p.Uid, "network_namespace": s.network, "sandbox_record_sha256": hex.EncodeToString(h[:])}, nil
}

// FetchOriginalSandboxFromStore captures and rechecks the actual original CNI
// metadata around the SAME pinned enrollment. No store write, CNI creation,
// source/key/journal/native grant or fallback. Final image/native/OS/current
// authorities and same accepted post-store receipt are still mandatory.
func FetchOriginalSandboxFromStore(ctx context.Context, root, cid, podUID string, policy crihook.OriginalCreatePolicy, store OriginalSandboxPreparationStore, image imagespec.Image, networkNamespace string) (containerd.NewContainerOpts, error) {
	return fetchOriginalSandboxFromStore(ctx, root, cid, podUID, policy, store, image, networkNamespace, nil)
}

func fetchOriginalSandboxFromStore(ctx context.Context, root, cid, podUID string, policy crihook.OriginalCreatePolicy, store OriginalSandboxPreparationStore, image imagespec.Image, networkNamespace string, imageIdentity map[string]interface{}) (containerd.NewContainerOpts, error) {
	if policy.Role != crihook.CPUSandbox || crihook.ValidateOriginalPolicy(policy) != nil || !validOriginalProgram(image, networkNamespace) || (imageIdentity == nil && !validOriginalInputs(image, networkNamespace)) {
		return nil, rejected
	}
	state := &originalNetworkState{store: store, cid: cid, podUID: podUID, network: networkNamespace, policy: policy}
	if imageIdentity != nil {
		state.image = &image
	}
	receipt, err := state.read(ctx)
	if err != nil {
		return nil, rejected
	}
	state.receipt = receipt
	user, processUser := state.user, state.processUser
	current := func() error {
		next, err := state.read(ctx)
		if err != nil || !reflect.DeepEqual(next, state.receipt) || !reflect.DeepEqual(state.user, user) || !reflect.DeepEqual(state.processUser, processUser) {
			return rejected
		}
		return nil
	}
	return fetchInstalledOriginalSandboxSpec(ctx, root, cid, podUID, policy, image, networkNamespace, receipt, imageIdentity, user, processUser, current)
}
