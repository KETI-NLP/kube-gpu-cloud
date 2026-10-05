// Package crihook is minimal native ABI glue for the original Python owner.
// It is not a shim replacement, allocation issuer, journal, or lease provider.
package crihook

import (
	"context"
	"errors"
	"path/filepath"
	"reflect"
	"regexp"
	"strings"
	"sync/atomic"

	"github.com/containerd/ttrpc"
)

const CreateMethod = "/containerd.task.v3.Task/Create"

var rejected = errors.New("RuntimeCRIPreCreateRejected")
var containerID = regexp.MustCompile(`^[0-9a-f]{64}$`)

// Target is supplied by the original installer, never adopted from a request.
type Target struct{ ID, Bundle string }

// Decode reads ONLY native routing fields using the SAME generated native
// CreateTaskRequest schema. No OCI preparation or grant may occur in Decode.
// The original unmarshaler is forwarded unchanged to the original task method;
// rootfs, options, stdio and unknown fields are not rewritten by this adapter.
type Decode func(ttrpc.Unmarshaler) (Target, error)

// Scope retains the original pre-Create origin while the Python owner serves
// BinaryName. Prepare must release any thread-owned creation lock BEFORE it
// returns: the same worker/factory reacquires that ORIGINAL lease. Check uses
// original current/pidfd/endpoint pins, never Connect inside upstream Create.
// Close drains native work and closes admission handles ONLY, never cancellation,
// claim removal, allocation return, or accounting. A partial journal survives.
type Scope interface {
	Check(context.Context) error
	Close() error
}

type Prepare func(context.Context, Target) (Scope, error)

// Hook implements containerd's TTRPCServerUnaryOptioner structural interface.
// Production registration must inject the original owner/decoder. There is NO
// global auto-registration, environment/default provider, or native fallback.
type Hook struct {
	target         Target
	decode         Decode
	prepare        Prepare
	attempt        atomic.Bool
	nativeApproved bool // Only NewNative can set this complete-original-request guard.
}

func validTarget(target Target) bool {
	return containerID.MatchString(target.ID) && filepath.IsAbs(target.Bundle) &&
		filepath.Clean(target.Bundle) == target.Bundle && filepath.Base(target.Bundle) == target.ID &&
		!strings.ContainsRune(target.Bundle, 0)
}

func New(target Target, decode Decode, prepare Prepare) (*Hook, error) {
	if !validTarget(target) || decode == nil || prepare == nil {
		return nil, rejected
	}
	return &Hook{target: target, decode: decode, prepare: prepare}, nil
}

// UnaryServerInterceptor runs BEFORE the upstream method/container map mutex.
// Connect/lifecycle remain on that SAME native service. This is not permission
// enforcement for other methods: the original BinaryName authorizer/journal is.
func (h *Hook) UnaryServerInterceptor() ttrpc.UnaryServerInterceptor {
	return func(ctx context.Context, unmarshal ttrpc.Unmarshaler, info *ttrpc.UnaryServerInfo, method ttrpc.Method) (result interface{}, err error) {
		defer func() {
			if recover() != nil {
				result, err = nil, rejected // Preserve uncertainty; never native fallback.
			}
		}()
		if h == nil || h.decode == nil || h.prepare == nil || ctx == nil || info == nil || method == nil || unmarshal == nil {
			return nil, rejected
		}
		if info.FullMethod != CreateMethod {
			return method(ctx, unmarshal)
		}
		if ctx.Err() != nil {
			return nil, rejected
		}
		target, decodeErr := h.decode(unmarshal)
		if decodeErr != nil || target != h.target || ctx.Err() != nil {
			return nil, rejected
		}
		// Transport-local exclusion/uncertainty latch, NOT authority. Never reset
		// after Prepare, even when native effects/results are uncertain. Retry
		// and warm restoration belong to the ORIGINAL journal/manager path.
		if !h.attempt.CompareAndSwap(false, true) {
			return nil, rejected
		}
		scope, prepareErr := h.prepare(ctx, h.target)
		if scope != nil {
			value := reflect.ValueOf(scope)
			switch value.Kind() {
			case reflect.Chan, reflect.Func, reflect.Interface, reflect.Map, reflect.Pointer, reflect.Slice:
				if value.IsNil() {
					scope = nil
				}
			}
		}
		if scope != nil {
			defer func() {
				if closeErr := scope.Close(); closeErr != nil {
					result, err = nil, rejected
				}
			}()
		}
		if prepareErr != nil || scope == nil || ctx.Err() != nil || scope.Check(ctx) != nil {
			return nil, rejected
		}
		result, err = method(ctx, unmarshal) // Same native method/payload, exactly once.
		if err != nil {
			return result, err // Original native error semantics, no success upgrade.
		}
		if ctx.Err() != nil || scope.Check(ctx) != nil {
			return nil, rejected // Effects may exist; DO NOT roll back or free Unknown.
		}
		return result, nil
	}
}
