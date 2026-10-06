// Package ociproducer preserves approved original OCI bytes for the CRI producer.
// Separate from the small control/shim binary's original locked dependencies.
package ociproducer

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"regexp"

	"github.com/containerd/containerd/api/types/runc/options"
	containerd "github.com/containerd/containerd/v2/client"
	"github.com/containerd/containerd/v2/core/containers"
	"github.com/containerd/containerd/v2/pkg/namespaces"
	"github.com/containerd/typeurl/v2"
	"github.com/opencontainers/runtime-spec/specs-go"
	"google.golang.org/protobuf/proto"
	"google.golang.org/protobuf/types/known/anypb"
	"gpu-platform-runtime-native/crihook"
)

var rejected = errors.New("RuntimeOriginalSandboxSpecRejected")
var containerPattern = regexp.MustCompile(`^[a-f0-9]{64}$`)

// OriginalSandboxSpec transports the independently approved Python producer's
// exact OCI bytes into the ORIGINAL container store, BEFORE receipt/Task.Create.
// Unlike WithSpec it does not re-encode through Go's omitempty struct fields.
// It replaces the producer input, NOT an existing store/bundle/incoming config.
// This is serialization glue only: the existing lease, central, accepted store
// receipt, image, native and absolute OS guards STILL provide all authority.
// No I/O, RPC, enrollment, journal, key, allocation, fence or accounting here.
func OriginalSandboxSpec(namespace, containerID string, raw []byte, expectedSHA string, policy crihook.OriginalCreatePolicy) (containerd.NewContainerOpts, error) {
	if namespace != "k8s.io" || !containerPattern.MatchString(containerID) || policy.Role != crihook.CPUSandbox || crihook.ValidateOriginalPolicy(policy) != nil || len(raw) == 0 || len(raw) > 1048576 || !json.Valid(raw) {
		return nil, rejected
	}
	hash := sha256.Sum256(raw)
	if expectedSHA != hex.EncodeToString(hash[:]) {
		return nil, rejected
	}
	url, err := typeurl.TypeURL(&specs.Spec{}) // Registered by the original client.
	if err != nil {
		return nil, rejected
	}
	snapshot := append([]byte(nil), raw...)
	installed := proto.Clone(policy.Options).(*options.Options)
	return func(ctx context.Context, _ *containerd.Client, c *containers.Container) (err error) {
		defer func() {
			if recover() != nil {
				err = rejected
			} // Broken Any never reaches a native default.
		}()
		if ctx == nil {
			return rejected
		}
		ns, err := namespaces.NamespaceRequired(ctx)
		if ctx.Err() != nil || err != nil || ns != namespace || c == nil || c.ID != containerID || c.Spec != nil || c.SandboxID != "" || c.Runtime.Name != crihook.OriginalRuntime || c.Labels["io.cri-containerd.kind"] != "sandbox" {
			return rejected
		}
		decoded := new(options.Options)
		if c.Runtime.Options == nil || len(c.Runtime.Options.GetValue()) > 32768 || typeurl.UnmarshalTo(c.Runtime.Options, decoded) != nil || !proto.Equal(decoded, installed) {
			return rejected
		}
		c.Spec = &anypb.Any{TypeUrl: url, Value: append([]byte(nil), snapshot...)}
		return nil
	}, nil
}
