package ociproducer

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"path/filepath"
	"reflect"
	"runtime"
	"strings"

	containerd "github.com/containerd/containerd/v2/client"
	imagespec "github.com/opencontainers/image-spec/specs-go/v1"
	"github.com/opencontainers/runtime-spec/specs-go"
	"gpu-platform-runtime-native/crihook"
	"gpu-platform-runtime-native/installed"
)

// FetchInstalledOriginalSandboxSpec connects the actual original CRI producer
// to its independently installed CPU declaration BEFORE store/snapshot effects.
// Expected member is from the held installer record, NOT a user annotation or
// incoming spec/reply. Original ensured image/CNI must match approved program/
// namespace bytes. It does not enroll a source, generate a CID, rewrite OCI or
// grant native/OS/fence/current rights. The same final image/central/native/OS
// factories and sole-creator installation remain mandatory.
func FetchInstalledOriginalSandboxSpec(ctx context.Context, root, cid, podUID string, policy crihook.OriginalCreatePolicy, image imagespec.Image, networkNamespace string) (containerd.NewContainerOpts, error) {
	return fetchInstalledOriginalSandboxSpec(ctx, root, cid, podUID, policy, image, networkNamespace, nil, nil, nil, nil, nil)
}

func fetchInstalledOriginalSandboxSpec(ctx context.Context, root, cid, podUID string, policy crihook.OriginalCreatePolicy, image imagespec.Image, networkNamespace string, network, imageIdentity, user map[string]interface{}, processUser *specs.User, current func() error) (containerd.NewContainerOpts, error) {
	if ctx == nil || ctx.Err() != nil || root == "/" || !filepath.IsAbs(root) || filepath.Clean(root) != root || !containerPattern.MatchString(cid) || !podPattern.MatchString(podUID) || policy.Role != crihook.CPUSandbox || crihook.ValidateOriginalPolicy(policy) != nil || !validOriginalProgram(image, networkNamespace) || (user == nil && !validOriginalInputs(image, networkNamespace)) {
		return nil, rejected
	}
	args := append(append([]string{}, image.Config.Entrypoint...), image.Config.Cmd...)
	env := append([]string{}, image.Config.Env...)
	cwd := image.Config.WorkingDir
	if cwd == "" {
		cwd = "/"
	}
	conn, err := installed.OpenEnrollmentPinned(ctx, filepath.Join(root, "enrollment"), "k8s.io", podUID)
	if err != nil {
		return nil, rejected
	}
	defer conn.Close()
	member, err := conn.SandboxMemberReference()
	if err != nil {
		return nil, rejected
	}
	if current != nil && current() != nil {
		return nil, rejected
	}
	raw, err := fetchOriginalSandboxBytesWithUser(ctx, conn, cid, podUID, member, network, imageIdentity, user)
	if err != nil {
		return nil, rejected
	}
	if matchOriginalInputs(raw, args, env, cwd, networkNamespace) != nil || matchOriginalUser(raw, processUser) != nil {
		return nil, rejected
	}
	if current != nil && current() != nil {
		return nil, rejected
	}
	hash := sha256.Sum256(raw)
	return OriginalSandboxSpec("k8s.io", cid, raw, hex.EncodeToString(hash[:]), policy)
}

func validOriginalInputs(image imagespec.Image, network string) bool {
	return validOriginalProgram(image, network) && (image.Config.User == "" || image.Config.User == "0" || image.Config.User == "0:0")
}

func validOriginalProgram(image imagespec.Image, network string) bool {
	args := append(append([]string{}, image.Config.Entrypoint...), image.Config.Cmd...)
	if image.OS != "linux" || image.Architecture != runtime.GOARCH || (image.Architecture != "amd64" && image.Architecture != "arm64") || !filepath.IsAbs(network) || filepath.Clean(network) != network || network == "/" || len(network) > 4096 || strings.ContainsRune(network, 0) || len(args) == 0 || len(args) > 16 || !strings.HasPrefix(args[0], "/") || len(image.Config.Env) > 32 {
		return false
	}
	for _, arg := range args {
		if arg == "" || strings.ContainsRune(arg, 0) {
			return false
		}
	}
	seen := map[string]bool{}
	for _, e := range image.Config.Env {
		key, _, ok := strings.Cut(e, "=")
		if !ok || seen[key] || strings.ContainsRune(e, 0) {
			return false
		}
		seen[key] = true
	}
	return (image.Config.WorkingDir == "" || strings.HasPrefix(image.Config.WorkingDir, "/")) && !strings.ContainsRune(image.Config.WorkingDir, 0)
}

func matchOriginalInputs(raw []byte, args, env []string, cwd, network string) error {
	var spec specs.Spec
	if json.Unmarshal(raw, &spec) != nil || spec.Process == nil || spec.Linux == nil || !reflect.DeepEqual(spec.Process.Args, args) || !reflect.DeepEqual(spec.Process.Env, env) || spec.Process.Cwd != cwd {
		return rejected
	}
	netCount := 0
	for _, ns := range spec.Linux.Namespaces {
		if ns.Type == specs.NetworkNamespace {
			netCount++
			if ns.Path != network {
				return rejected
			}
		}
	}
	if netCount != 1 {
		return rejected
	}
	return nil
}
