package ociproducer

import (
	"context"
	"strings"

	containerd "github.com/containerd/containerd/v2/client"
	imagespec "github.com/opencontainers/image-spec/specs-go/v1"
	"gpu-platform-runtime-native/crihook"
)

const originalImageProfile = "gpu-platform-original-sandbox-image/v1"

func originalImageIdentity(image imagespec.Image, target imagespec.Descriptor, configDigest string) (map[string]interface{}, error) {
	validDigest := func(s string) bool {
		return strings.HasPrefix(s, "sha256:") && containerPattern.MatchString(strings.TrimPrefix(s, "sha256:"))
	}
	if !validDigest(target.Digest.String()) || !validDigest(configDigest) || target.Size <= 0 || target.Size > 1048576 {
		return nil, rejected
	}
	switch target.MediaType {
	case imagespec.MediaTypeImageManifest, imagespec.MediaTypeImageIndex, "application/vnd.docker.distribution.manifest.v2+json", "application/vnd.docker.distribution.manifest.list.v2+json":
	default:
		return nil, rejected
	}
	if image.OS != "linux" || (image.Architecture != "amd64" && image.Architecture != "arm64") {
		return nil, rejected
	}
	return map[string]interface{}{"profile": originalImageProfile, "architecture": image.Architecture, "target_digest": target.Digest.String(), "config_digest": configDigest}, nil
}

// ORIGINAL image store descriptor + CRI config ImageID, not a task annotation.
// The existing offline archive/rootfs checks still run after caller auth/mount.
// A metadata match is not content-store immutability/native/OS/fence authority.
func FetchOriginalSandboxFromImageStore(ctx context.Context, root, cid, podUID string, policy crihook.OriginalCreatePolicy, store OriginalSandboxPreparationStore, image imagespec.Image, networkNamespace string, target imagespec.Descriptor, configDigest string) (containerd.NewContainerOpts, error) {
	identity, err := originalImageIdentity(image, target, configDigest)
	if err != nil {
		return nil, rejected
	}
	return fetchOriginalSandboxFromStore(ctx, root, cid, podUID, policy, store, image, networkNamespace, identity)
}
