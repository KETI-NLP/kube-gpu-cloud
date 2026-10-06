package ociproducer

import (
	"runtime"
	"testing"

	imagespec "github.com/opencontainers/image-spec/specs-go/v1"
)

func originalImage() imagespec.Image {
	return imagespec.Image{Platform: imagespec.Platform{Architecture: runtime.GOARCH, OS: "linux"}, Config: imagespec.ImageConfig{Entrypoint: []string{"/pause"}}}
}

func TestOriginalEnsuredImageAndCNINeverApproveIncomingSpec(t *testing.T) {
	for _, bad := range []string{"valid", "OS", "architecture", "user", "command", "environment", "duplicate", "cwd", "network", "network-relative", "network-traversal"} {
		t.Run(bad, func(t *testing.T) {
			image, network := originalImage(), "/run/netns/original"
			switch bad {
			case "OS":
				image.OS = "foreign"
			case "architecture":
				image.Architecture = "foreign"
			case "user":
				image.Config.User = "10001"
			case "command":
				image.Config.Entrypoint = nil
			case "environment":
				image.Config.Env = []string{"NO_EQUAL"}
			case "duplicate":
				image.Config.Env = []string{"A=1", "A=2"}
			case "cwd":
				image.Config.WorkingDir = "relative"
			case "network":
				network = "/"
			case "network-relative":
				network = "relative"
			case "network-traversal":
				network = "/run/netns/../original"
			}
			if validOriginalInputs(image, network) != (bad == "valid") {
				t.Fatal("original image/CNI validation")
			}
		})
	}
}

func TestApprovedOriginalBytesMustMatchActualEnsuredProgramAndCNI(t *testing.T) {
	raw := []byte(`{"process":{"args":["/pause"],"env":[],"cwd":"/"},"linux":{"namespaces":[{"type":"network","path":"/run/netns/original"}]}}`)
	for _, bad := range []string{"valid", "args", "env", "cwd", "network", "missing", "duplicate"} {
		t.Run(bad, func(t *testing.T) {
			args, env, cwd, network := []string{"/pause"}, []string{}, "/", "/run/netns/original"
			value := raw
			switch bad {
			case "args":
				args = []string{"/foreign"}
			case "env":
				env = []string{"A=1"}
			case "cwd":
				cwd = "/foreign"
			case "network":
				network = "/run/netns/foreign"
			case "missing":
				value = []byte(`{"process":{"args":["/pause"],"env":[],"cwd":"/"},"linux":{"namespaces":[]}}`)
			case "duplicate":
				value = []byte(`{"process":{"args":["/pause"],"env":[],"cwd":"/"},"linux":{"namespaces":[{"type":"network","path":"/run/netns/original"},{"type":"network","path":"/run/netns/original"}]}}`)
			}
			if (matchOriginalInputs(value, args, env, cwd, network) == nil) != (bad == "valid") {
				t.Fatal("incoming/foreign program adopted")
			}
		})
	}
}
