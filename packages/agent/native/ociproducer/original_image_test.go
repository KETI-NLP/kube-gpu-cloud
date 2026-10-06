package ociproducer

import (
	digest "github.com/opencontainers/go-digest"
	imagespec "github.com/opencontainers/image-spec/specs-go/v1"
	"strings"
	"testing"
)

func TestOriginalImageDigestIsConfigIDNotManifestOrAnnotation(t *testing.T) {
	for _, bad := range []string{"valid", "target", "config", "algorithm", "media", "size", "large", "OS", "architecture"} {
		t.Run(bad, func(t *testing.T) {
			image := originalImage()
			target := imagespec.Descriptor{Digest: digest.Digest("sha256:" + strings.Repeat("a", 64)), MediaType: imagespec.MediaTypeImageIndex, Size: 100}
			config := "sha256:" + strings.Repeat("b", 64)
			switch bad {
			case "target":
				target.Digest = "foreign"
			case "config":
				config = "foreign"
			case "algorithm":
				config = "sha512:" + strings.Repeat("b", 128)
			case "media":
				target.MediaType = "foreign"
			case "size":
				target.Size = 0
			case "large":
				target.Size = 1048577
			case "OS":
				image.OS = "foreign"
			case "architecture":
				image.Architecture = "foreign"
			}
			got, err := originalImageIdentity(image, target, config)
			if (err == nil) != (bad == "valid") {
				t.Fatal("foreign original image identity")
			}
			if err == nil && (len(got) != 4 || got["config_digest"] == got["target_digest"] || got["profile"] != originalImageProfile) {
				t.Fatal("config and root digest confused")
			}
		})
	}
}
