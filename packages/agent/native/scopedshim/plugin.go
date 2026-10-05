// Package scopedshim registers the pre-Create interceptor alongside the
// ORIGINAL upstream Task service. The installed original manager supplies the
// owner/control factory: this package never creates an allocation provider.
package scopedshim

import (
	"context"
	"errors"
	"sync"

	"github.com/containerd/containerd/api/runtime/task/v3"
	_ "github.com/containerd/containerd/v2/cmd/containerd-shim-runc-v2/task/plugin"
	"github.com/containerd/containerd/v2/pkg/shim"
	"github.com/containerd/containerd/v2/plugins"
	"github.com/containerd/plugin"
	"github.com/containerd/plugin/registry"
	"gpu-platform-runtime-native/crihook"
)

const ID = "gpu-platform-precreate"

var rejected = errors.New("RuntimeCRIPluginRejected")
var registrationLock sync.Mutex // Registration exclusion only, NOT authority.

// Factory receives the ORIGINAL shim plugin initialization context. CID/bundle,
// endpoint, control connection and current owner MUST come from the installed
// manager handoff, not a first request or discovery. A nil/unavailable owner
// rejects startup. No default runtime/owner fallback is supplied.
type Factory func(*plugin.InitContext) (*task.CreateTaskRequest, crihook.Prepare, error)

var _ shim.TTRPCServerUnaryOptioner = (*crihook.Hook)(nil)

func registration(factory Factory) (*plugin.Registration, error) {
	if factory == nil {
		return nil, rejected
	}
	return &plugin.Registration{
		Type: plugins.TTRPCPlugin,
		ID:   ID,
		InitFn: func(ic *plugin.InitContext) (result interface{}, err error) {
			defer func() {
				if recover() != nil {
					result, err = nil, rejected
				}
			}()
			if ic == nil || ic.Context == nil || ic.Context.Err() != nil {
				return nil, rejected
			}
			approved, prepare, err := factory(ic)
			if err != nil || ic.Context.Err() != nil {
				return nil, rejected
			}
			hook, err := crihook.NewNative(approved, prepare)
			if err != nil {
				return nil, rejected
			}
			return hook, nil
		},
	}, nil
}

// Register is called by the original installed shim entrypoint before shim.Run.
// It does not replace/register the native Task service or mutate its registry
// entries. Existing duplicate registration is rejected rather than overwritten.
func Register(factory Factory) error {
	r, err := registration(factory)
	if err != nil {
		return err
	}
	return registerOriginal(r)
}

func registerOriginal(r *plugin.Registration) error {
	registrationLock.Lock()
	defer registrationLock.Unlock()
	for _, existing := range registry.Graph(func(*plugin.Registration) bool { return false }) {
		if existing.Type == r.Type && existing.ID == r.ID {
			return rejected
		}
	}
	registry.Register(r)
	return nil
}

// Run delegates the ORIGINAL manager and linked upstream Task service.
// No manager Start/Stop bootstrap/endpoint/container implementation is forked.
func Run(ctx context.Context, manager shim.Manager, factory Factory) error {
	if ctx == nil || ctx.Err() != nil || manager == nil {
		return rejected
	}
	if err := Register(factory); err != nil {
		return err
	}
	shim.Run(ctx, manager)
	return nil
}
