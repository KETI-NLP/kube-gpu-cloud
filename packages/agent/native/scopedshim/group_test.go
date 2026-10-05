package scopedshim

import (
	"context"
	"testing"

	"github.com/containerd/containerd/v2/pkg/shim"
	"github.com/containerd/containerd/v2/plugins"
	"github.com/containerd/plugin"
	"gpu-platform-runtime-native/crihook"
)

func TestGroupedPluginStartupBeforeOriginalTaskConnect(t *testing.T) {
	lookups := 0
	r, err := groupRegistration(func(ic *plugin.InitContext) (*crihook.Group, error) {
		return crihook.NewGroup(func(context.Context, string) (*crihook.Hook, error) { lookups++; return nil, nil }, 2)
	})
	if err != nil {
		t.Fatal(err)
	}
	if len(r.Requires) != 1 || r.Requires[0] != plugins.InternalPlugin {
		t.Fatal("original shutdown initialization not ordered")
	}
	instance, err := r.InitFn(plugin.NewContext(context.Background(), plugin.NewPluginSet(), nil))
	if err != nil || lookups != 0 {
		t.Fatal("unstarted Task queried during plugin startup")
	}
	if _, ok := instance.(shim.TTRPCServerUnaryOptioner); !ok {
		t.Fatal("original native interface mismatch")
	}
}

func TestGroupedPluginMandatoryFactory(t *testing.T) {
	for _, name := range []string{"nil-factory", "nil-group", "error", "panic", "nil-context", "cancelled"} {
		t.Run(name, func(t *testing.T) {
			factory := GroupFactory(func(*plugin.InitContext) (*crihook.Group, error) {
				if name == "panic" {
					panic("private")
				}
				if name == "error" {
					return nil, rejected
				}
				return nil, nil
			})
			if name == "nil-factory" {
				factory = nil
			}
			r, err := groupRegistration(factory)
			if name == "nil-factory" {
				if err != rejected {
					t.Fatal(err)
				}
				return
			}
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			if name == "cancelled" {
				cancel()
			}
			ic := plugin.NewContext(ctx, plugin.NewPluginSet(), nil)
			if name == "nil-context" {
				ic = nil
			}
			instance, err := r.InitFn(ic)
			if err != rejected || instance != nil {
				t.Fatal("unavailable creator admitted")
			}
		})
	}
}
