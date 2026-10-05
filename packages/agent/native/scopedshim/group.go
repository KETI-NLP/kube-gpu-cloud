package scopedshim

import (
	"context"

	"github.com/containerd/containerd/v2/pkg/shim"
	"github.com/containerd/containerd/v2/plugins"
	"github.com/containerd/plugin"
	"gpu-platform-runtime-native/crihook"
)

// GroupFactory initializes the original creator's CID-only resolver, not a
// first-target snapshot. It must not call Connect before original Task startup.
// Each member is separately enrolled under the original creator lease BEFORE
// its native request. Ordinary sandbox/app grouping is retained by the manager.
// Actual grouped lookup/control must use the retained original group origin;
// another Connect under the shared creation lease can deadlock with Create.
type GroupFactory func(*plugin.InitContext) (*crihook.Group, error)

var _ shim.TTRPCServerUnaryOptioner = (*crihook.Group)(nil)

func groupRegistration(factory GroupFactory) (*plugin.Registration, error) {
	if factory == nil {
		return nil, rejected
	}
	return &plugin.Registration{
		Type: plugins.TTRPCPlugin, ID: ID,
		Requires: []plugin.Type{plugins.InternalPlugin}, // original shutdown owns client cleanup
		InitFn: func(ic *plugin.InitContext) (result interface{}, err error) {
			defer func() {
				if recover() != nil {
					result, err = nil, rejected
				}
			}()
			if ic == nil || ic.Context == nil || ic.Context.Err() != nil {
				return nil, rejected
			}
			group, err := factory(ic)
			if err != nil || group == nil || ic.Context.Err() != nil {
				return nil, rejected
			}
			return group, nil
		},
	}, nil
}

func RegisterGroup(factory GroupFactory) error {
	r, err := groupRegistration(factory)
	if err != nil {
		return err
	}
	return registerOriginal(r)
}

// RunGroup retains upstream original Start/Stop/Info/bootstrap and Task service.
// Startup factory does not require a service Connect or adopt the first request.
func RunGroup(ctx context.Context, manager shim.Manager, factory GroupFactory) error {
	if ctx == nil || ctx.Err() != nil || manager == nil {
		return rejected
	}
	if err := RegisterGroup(factory); err != nil {
		return err
	}
	shim.Run(ctx, manager)
	return nil
}
