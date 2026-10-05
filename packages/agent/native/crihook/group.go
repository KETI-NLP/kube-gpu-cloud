package crihook

import (
	"context"
	"sync"

	"github.com/containerd/ttrpc"
)

// OriginalResolve looks up an ORIGINAL creator-enrolled member, never approves
// or derives a target from this request. It receives ONLY CID routing, not the
// incoming options/rootfs/stdio. The creator retains that member's same NewNative
// hook/control/bootstrap for its lifetime, including uncertain effects/recovery.
type OriginalResolve func(context.Context, string) (*Hook, error)

// Group handles the original upstream manager's sandbox/app shared shim. Plugin
// initialization precedes Create/Connect readiness, so resolution is deferred
// until BEFORE Task.Create's native mutex. This map only pins original hook
// identity, not authority or membership; unknown members are never enrolled.
type Group struct {
	resolve OriginalResolve
	mutex   sync.Mutex
	members map[string]*originalMember
	limit   int
}

type originalMember struct {
	ready chan struct{}
	hook  *Hook
	err   error
}

func NewGroup(resolve OriginalResolve, limit int) (*Group, error) {
	if resolve == nil || limit < 1 || limit > 256 {
		return nil, rejected
	}
	return &Group{resolve: resolve, members: make(map[string]*originalMember), limit: limit}, nil
}

func (g *Group) original(ctx context.Context, id string) (hook *Hook, err error) {
	g.mutex.Lock()
	entry, exists := g.members[id]
	if !exists {
		if len(g.members) >= g.limit {
			g.mutex.Unlock()
			return nil, rejected
		}
		entry = &originalMember{ready: make(chan struct{})}
		g.members[id] = entry
	}
	g.mutex.Unlock()
	if exists {
		select {
		case <-ctx.Done():
			return nil, rejected // Does not cancel original resolution/effects.
		case <-entry.ready:
			return entry.hook, entry.err
		}
	}
	// ONE original lookup/connection for concurrent requests. Never hold the
	// group mutex across creator/Connect I/O or original native execution.
	defer func() {
		if recover() != nil {
			hook, err = nil, rejected
		}
		g.mutex.Lock()
		entry.hook, entry.err = hook, err
		if err != nil {
			delete(g.members, id)
		} // Rejected metadata is not enrollment/Unknown.
		close(entry.ready)
		g.mutex.Unlock()
	}()
	hook, err = g.resolve(ctx, id)
	if err != nil || hook == nil || !hook.nativeApproved || hook.target.ID != id || ctx.Err() != nil {
		return nil, rejected
	}
	return hook, nil
}

func (g *Group) UnaryServerInterceptor() ttrpc.UnaryServerInterceptor {
	return func(ctx context.Context, unmarshal ttrpc.Unmarshaler, info *ttrpc.UnaryServerInfo, method ttrpc.Method) (result interface{}, err error) {
		defer func() {
			if recover() != nil {
				result, err = nil, rejected
			}
		}()
		if g == nil || g.resolve == nil || ctx == nil || ctx.Err() != nil || unmarshal == nil || info == nil || method == nil {
			return nil, rejected
		}
		if info.FullMethod != CreateMethod {
			return method(ctx, unmarshal) // Same original Task lifecycle/Connect.
		}
		route, err := NativeDecode(unmarshal)
		if err != nil || !containerID.MatchString(route.ID) {
			return nil, rejected
		}
		hook, err := g.original(ctx, route.ID)
		if err != nil || hook == nil || !hook.nativeApproved || hook.target != route || ctx.Err() != nil {
			return nil, rejected
		}
		return hook.UnaryServerInterceptor()(ctx, unmarshal, info, method)
	}
}
