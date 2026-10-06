// TEST-only original producer driver. It never contacts a real daemon/native.
package main

import (
	"bufio"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"os"

	"github.com/containerd/containerd/api/types/runc/options"
	containerd "github.com/containerd/containerd/v2/client"
	"github.com/containerd/containerd/v2/core/containers"
	"github.com/containerd/containerd/v2/core/sandbox"
	"github.com/containerd/containerd/v2/pkg/namespaces"
	"github.com/containerd/typeurl/v2"
	imagespec "github.com/opencontainers/image-spec/specs-go/v1"
	"gpu-platform-runtime-native/crihook"
	"gpu-platform-runtime-native/ociproducer"
)

// TEST data only: this is not a daemon, installed store or native authority.
type fixtureStore struct{ value sandbox.Sandbox }

func (s fixtureStore) Get(context.Context, string) (sandbox.Sandbox, error) { return s.value, nil }

func main() {
	out := json.NewEncoder(os.Stdout)
	out.Encode(map[string]interface{}{"ready": true})
	scanner := bufio.NewScanner(os.Stdin)
	for scanner.Scan() {
		var q map[string]string
		if json.Unmarshal(scanner.Bytes(), &q) != nil {
			out.Encode(map[string]interface{}{"rejected": true})
			continue
		}
		ctx := namespaces.WithNamespace(context.Background(), "k8s.io")
		policy := crihook.OriginalCreatePolicy{Role: crihook.CPUSandbox, Options: &options.Options{BinaryName: "/usr/bin/gpu-platform-runtime-cri", Root: "/run/gp-fixture"}}
		var opt containerd.NewContainerOpts
		var err error
		if q["installed"] == "true" {
			var image imagespec.Image
			if json.Unmarshal([]byte(q["image"]), &image) != nil {
				out.Encode(map[string]interface{}{"rejected": true})
				continue
			}
			if q["original_store"] == "true" {
				encoded, _ := typeurl.MarshalAny(policy.Options)
				value := sandbox.Sandbox{ID: q["cid"], Runtime: sandbox.RuntimeOpts{Name: crihook.OriginalRuntime, Options: encoded}, Sandboxer: "podsandbox", Extensions: map[string]typeurl.Any{"io.cri-containerd.sandbox.metadata": fixtureAny{q["metadata"]}}}
				if q["original_image"] == "true" {
					var target imagespec.Descriptor
					if json.Unmarshal([]byte(q["image_target"]), &target) != nil {
						out.Encode(map[string]interface{}{"rejected": true})
						continue
					}
					opt, err = ociproducer.FetchOriginalSandboxFromImageStore(ctx, q["root"], q["cid"], q["pod_uid"], policy, fixtureStore{value}, image, q["network"], target, q["config_digest"])
				} else {
					opt, err = ociproducer.FetchOriginalSandboxFromStore(ctx, q["root"], q["cid"], q["pod_uid"], policy, fixtureStore{value}, image, q["network"])
				}
			} else {
				opt, err = ociproducer.FetchInstalledOriginalSandboxSpec(ctx, q["root"], q["cid"], q["pod_uid"], policy, image, q["network"])
			}
		} else {
			opt, err = ociproducer.FetchOriginalSandboxSpec(ctx, q["root"], q["cid"], q["pod_uid"], q["member_sha256"], policy)
		}
		if err != nil {
			out.Encode(map[string]interface{}{"rejected": true})
			continue
		}
		encoded, _ := typeurl.MarshalAny(policy.Options)
		c := containers.Container{ID: q["cid"], Runtime: containers.RuntimeInfo{Name: crihook.OriginalRuntime, Options: encoded}, Labels: map[string]string{"io.cri-containerd.kind": "sandbox"}}
		if opt(ctx, nil, &c) != nil {
			out.Encode(map[string]interface{}{"rejected": true})
			continue
		}
		h := sha256.Sum256(c.Spec.GetValue())
		out.Encode(map[string]interface{}{"rejected": false, "spec_sha256": hex.EncodeToString(h[:])})
	}
}

type fixtureAny struct{ raw string }

func (a fixtureAny) GetTypeUrl() string {
	return "github.com/containerd/cri/pkg/store/sandbox/Metadata"
}
func (a fixtureAny) GetValue() []byte { return []byte(a.raw) }
