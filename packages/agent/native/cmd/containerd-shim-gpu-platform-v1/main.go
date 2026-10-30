//go:build linux

package main

import (
	"context"
	"os"

	"github.com/containerd/containerd/v2/cmd/containerd-shim-runc-v2/manager"
	"github.com/containerd/containerd/v2/pkg/namespaces"
	"github.com/containerd/containerd/v2/pkg/shutdown"
	"github.com/containerd/containerd/v2/plugins"
	"github.com/containerd/plugin"
	"gpu-platform-runtime-native/crihook"
	"gpu-platform-runtime-native/imagecache"
	"gpu-platform-runtime-native/installed"
	"gpu-platform-runtime-native/scopedshim"
)

func original(ic *plugin.InitContext) (*crihook.Group, error) {
	namespace, err := namespaces.NamespaceRequired(ic.Context)
	if err != nil {
		return nil, err
	}
	service, err := ic.GetByID(plugins.InternalPlugin, "shutdown")
	if err != nil {
		return nil, err
	}
	client, err := installed.New(installed.Root, namespace)
	if err != nil {
		return nil, err
	}
	sd, ok := service.(shutdown.Service)
	if !ok {
		client.Close()
		return nil, context.Canceled
	}
	sd.RegisterCallback(func(context.Context) error { return client.Close() })
	return crihook.NewGroup(client.Resolve, 256)
}

func main() {
	if len(os.Args) == 2 && os.Args[1] == "--gpu-platform-image-store-inventory" {
		os.Exit(imagecache.MainInventory())
	}
	// Explicit installer-only offline mode. No running-daemon discovery or
	// native task dispatch; inherited private FDs and full Python image checks.
	if len(os.Args) == 2 && (os.Args[1] == "--gpu-platform-image-cache" || os.Args[1] == "--gpu-platform-image-cache-check") {
		os.Exit(imagecache.Main(os.Args[1] == "--gpu-platform-image-cache-check"))
	}
	// Upstream original grouping/bootstrap/Task service remain unchanged. No
	// runtime default, env provider, user-supplied root or first-request enrollment.
	if err := scopedshim.RunGroup(context.Background(), manager.NewShimManager("io.containerd.gpu-platform.v1"), original); err != nil {
		os.Exit(1)
	}
}
