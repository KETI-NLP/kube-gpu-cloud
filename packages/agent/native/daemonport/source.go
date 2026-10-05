// Package daemonport connects ORIGINAL daemon preparation to the existing
// compiler/launch owner. It is not an allocator, fence, journal or accountant.
package daemonport

import (
	"bytes"
	"context"
	"errors"
	"regexp"
	"sync"

	"github.com/containerd/containerd/api/types/runc/options"
	"github.com/containerd/containerd/v2/core/runtime"
	"google.golang.org/protobuf/proto"
	"gpu-platform-runtime-native/crihook"
)

var Rejected = errors.New("RuntimeOriginalDaemonSupplyRejected")
var namespacePattern = regexp.MustCompile(`^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}$`)
var containerPattern = regexp.MustCompile(`^[a-f0-9]{64}$`)

// Scope is routing only. An installation-enrolled Source resolves ORIGINAL
// independent inputs; daemon/client OCI, options or labels cannot enroll them.
type Scope struct {
	Namespace string
	ID        string
}

type Source interface {
	Begin(context.Context, Scope) (Session, error)
}

// Session belongs to the existing sole creator/current/lease/launch owner.
// Publish supplies compiler bytes to THAT owner before original Task.Create.
// It must release thread-owned preparation leases before native RPC/worker wait.
// Finish drains source-owned preparation resources ONLY: the Task RPC result is
// NOT allocation/fence/physical return, and cannot settle Unknown/Credit/slots.
type Session interface {
	Current(context.Context) error
	Policy() (crihook.OriginalCreatePolicy, error)
	Publish(context.Context, *crihook.OriginalCreate) error
	Finish(context.Context, error) error
}

// Pending pins metadata and one preparation attempt; this mutex is NOT a native
// effect/fence lease. Those remain on the existing handler/journal/provider.
type Pending struct {
	mutex            sync.Mutex
	scope            Scope
	session          Session
	policy           crihook.OriginalCreatePolicy
	attempted, ready bool
	closed           bool
	originalContext  context.Context
}

func Begin(ctx context.Context, source Source, scope Scope) (pending *Pending, err error) {
	var session Session
	defer func() {
		if recover() != nil {
			pending, err = nil, Rejected
		}
		if err != nil && session != nil {
			// Failure cleanup is not conditional on current launch permission.
			finish(session, context.WithoutCancel(ctx), Rejected)
		}
	}()
	if ctx == nil || ctx.Err() != nil || source == nil || !namespacePattern.MatchString(scope.Namespace) || !containerPattern.MatchString(scope.ID) {
		return nil, Rejected
	}
	session, err = source.Begin(ctx, scope)
	if err != nil || session == nil || session.Current(ctx) != nil || ctx.Err() != nil {
		return nil, Rejected
	}
	policy, err := session.Policy()
	if err != nil || crihook.ValidateOriginalPolicy(policy) != nil {
		return nil, Rejected // CPU requires its explicit separate role/provider.
	}
	policy.Options = proto.Clone(policy.Options).(*options.Options)
	if session.Current(ctx) != nil || ctx.Err() != nil {
		return nil, Rejected
	}
	var originalContext context.Context
	if ctx.Value(originalContainerKey{}) != nil || ctx.Value(originalSandboxKey{}) != nil {
		if r, err := readOriginalMember(ctx); err != nil || r.role != policy.Role || r.namespace != scope.Namespace || r.id != scope.ID {
			return nil, Rejected
		}
		originalContext = ctx
	}
	return &Pending{scope: scope, session: session, policy: policy, originalContext: originalContext}, nil
}

func (p *Pending) Prepare(ctx context.Context, bundle string, finalized runtime.CreateOpts) (err error) {
	if p == nil {
		return Rejected
	}
	p.mutex.Lock()
	defer p.mutex.Unlock()
	defer func() {
		if recover() != nil {
			err = Rejected
		}
	}()
	if p.closed || p.attempted || ctx == nil || ctx.Err() != nil {
		return Rejected
	}
	p.attempted = true // Publication loss/uncertainty NEVER re-enrolls this attempt.
	if p.originalCurrent() != nil || p.session.Current(ctx) != nil {
		return Rejected
	}
	target := crihook.Target{ID: p.scope.ID, Bundle: bundle}
	compiled, err := crihook.CompileOriginalCreate(target, finalized, p.policy)
	if err != nil || ctx.Err() != nil || p.originalCurrent() != nil || p.session.Current(ctx) != nil {
		return Rejected
	}
	if p.session.Publish(ctx, compiled) != nil || ctx.Err() != nil || p.originalCurrent() != nil || p.session.Current(ctx) != nil {
		return Rejected
	}
	// Do not carry aliased daemon mount/options bytes across publication I/O.
	// The original shim's complete NewNative equality remains the final guard.
	after, err := crihook.CompileOriginalCreate(target, finalized, p.policy)
	if err != nil || !bytes.Equal(compiled.Wire(), after.Wire()) {
		return Rejected
	}
	p.ready = true
	return nil
}

func (p *Pending) originalCurrent() error {
	if p.originalContext == nil {
		return nil
	} // Standalone independent-source tests, NOT production LocalSource.
	_, err := readOriginalMember(p.originalContext)
	return err
}

func finish(session Session, ctx context.Context, outcome error) (err error) {
	defer func() {
		if recover() != nil {
			err = Rejected
		}
	}()
	if session.Finish(ctx, outcome) != nil {
		return Rejected
	}
	return nil
}

func (p *Pending) Finish(ctx context.Context, outcome error) error {
	if p == nil || ctx == nil {
		return Rejected
	}
	p.mutex.Lock()
	defer p.mutex.Unlock()
	if p.closed {
		return Rejected
	}
	p.closed = true
	invalid := outcome == nil && !p.ready
	if invalid {
		outcome = Rejected
	}
	// Always permit metadata drain after revocation/cancellation. No forced
	// native cancellation, new source, original data deletion or accounting.
	err := finish(p.session, context.WithoutCancel(ctx), outcome)
	if invalid || err != nil {
		return Rejected
	}
	return nil
}
