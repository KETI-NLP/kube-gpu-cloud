package main

import (
	"context"
	"testing"
	"time"

	"github.com/containerd/containerd/v2/pkg/namespaces"
	"github.com/containerd/containerd/v2/pkg/shutdown"
	"github.com/containerd/containerd/v2/plugins"
	"github.com/containerd/plugin"
)

func TestOriginalFactoryRequiresNamespaceAndOriginalShutdown(t *testing.T) {
	for _, name := range []string{"namespace-missing", "shutdown-missing", "shutdown-wrong", "valid"} {
		t.Run(name, func(t *testing.T) {
			ctx := context.Background()
			if name != "namespace-missing" {
				ctx = namespaces.WithNamespace(ctx, "k8s.io")
			}
			set := plugin.NewPluginSet()
			ic := plugin.NewContext(ctx, set, nil)
			_, sd := shutdown.WithShutdown(context.Background())
			if name != "shutdown-missing" {
				r := plugin.Registration{Type: plugins.InternalPlugin, ID: "shutdown", InitFn: func(*plugin.InitContext) (interface{}, error) {
					if name == "shutdown-wrong" {
						return "not-original", nil
					}
					return sd, nil
				}}
				if set.Add(r.Init(ic)) != nil {
					t.Fatal("fixture registration")
				}
			}
			group, err := original(ic)
			if name != "valid" {
				if err == nil || group != nil {
					t.Fatal("uninstalled creator admitted")
				}
				return
			}
			if err != nil || group == nil {
				t.Fatal("original startup", err)
			}
			// No record/Connect is needed until Task.Create. Shutdown invokes only
			// client connection cleanup, not native allocation/release effects.
			sd.Shutdown()
			select {
			case <-sd.Done():
			case <-time.After(time.Second):
				t.Fatal("original cleanup blocked")
			}
		})
	}
}
