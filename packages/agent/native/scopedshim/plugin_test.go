package scopedshim

import (
	"context"
	"errors"
	"github.com/containerd/containerd/api/runtime/task/v3"
	"github.com/containerd/containerd/api/types/runc/options"
	"google.golang.org/protobuf/types/known/anypb"
	"reflect"
	"strings"
	"testing"

	"github.com/containerd/containerd/v2/pkg/shim"
	"github.com/containerd/containerd/v2/plugins"
	"github.com/containerd/plugin"
	"github.com/containerd/plugin/registry"
	"gpu-platform-runtime-native/crihook"
)

func TestOriginalTaskRegistrationIsNotReplaced(t *testing.T) {
	var original plugin.Registration
	for _, r := range registry.Graph(func(*plugin.Registration) bool { return false }) {
		if r.Type == plugins.TTRPCPlugin && r.ID == "task" {
			original = r
		}
	}
	if original.InitFn == nil {
		t.Fatal("upstream Task plugin not linked")
	}
	if err := Register(func(ic *plugin.InitContext) (*task.CreateTaskRequest, crihook.Prepare, error) {
		return nil, nil, errors.New("no original owner")
	}); err != nil {
		t.Fatal(err)
	}
	if err := Register(func(ic *plugin.InitContext) (*task.CreateTaskRequest, crihook.Prepare, error) {
		return nil, nil, nil
	}); err == nil {
		t.Fatal("duplicate plugin replaced")
	}
	for _, r := range registry.Graph(func(*plugin.Registration) bool { return false }) {
		if r.Type == plugins.TTRPCPlugin && r.ID == "task" &&
			(reflect.ValueOf(r.InitFn).Pointer() != reflect.ValueOf(original.InitFn).Pointer() || !reflect.DeepEqual(r.Requires, original.Requires)) {
			t.Fatal("original Task replaced")
		}
	}
}

func TestMandatoryOriginalOwnerAtPluginInitialization(t *testing.T) {
	for _, name := range []string{"nil-factory", "error", "panic", "nil-prepare", "wrong-target", "cancelled", "good"} {
		t.Run(name, func(t *testing.T) {
			factory := Factory(func(ic *plugin.InitContext) (*task.CreateTaskRequest, crihook.Prepare, error) {
				if name == "error" {
					return nil, nil, errors.New("private provider failure")
				}
				if name == "panic" {
					panic("private provider failure")
				}
				id := strings.Repeat("a", 64)
				opts, _ := anypb.New(&options.Options{BinaryName: "/installed/original-cri", Root: "/run/containerd/runc"})
				target := &task.CreateTaskRequest{ID: id, Bundle: "/original/" + id, Options: opts}
				if name == "wrong-target" {
					target.Bundle = "/different"
				}
				prepare := crihook.Prepare(func(context.Context, crihook.Target) (crihook.Scope, error) {
					return nil, errors.New("no allocation provider")
				})
				if name == "nil-prepare" {
					prepare = nil
				}
				return target, prepare, nil
			})
			if name == "nil-factory" {
				factory = nil
			}
			r, err := registration(factory)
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
			instance, err := r.InitFn(ic)
			if name == "good" {
				if _, ok := instance.(shim.TTRPCServerUnaryOptioner); err != nil || !ok {
					t.Fatal("actual shim interface mismatch")
				}
			} else if err != rejected || instance != nil {
				t.Fatal("unavailable owner admitted")
			}
		})
	}
}
