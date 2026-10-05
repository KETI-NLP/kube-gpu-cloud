package daemonport

import (
	"context"
	"path/filepath"
	"strings"

	"github.com/containerd/containerd/v2/core/runtime"
)

// OriginalShim is the ORIGINAL ShimInstance returned by ShimManager.Start.
// No incoming Task/Create, PID discovery or allocation/fence claim is an input.
type OriginalShim interface {
	ID() string
	Namespace() string
	Bundle() string
	Endpoint() (string, int)
}

type OriginalEndpointReceipt struct {
	Namespace   string `json:"namespace"`
	ContainerID string `json:"container_id"`
	Bundle      string `json:"bundle"`
	Address     string `json:"address"`
	Version     int    `json:"version"`
}

type endpointKey struct{}

func (r OriginalEndpointReceipt) record() map[string]interface{} {
	// Maps preserve the existing recursively sorted canonical JSON contract.
	return map[string]interface{}{"namespace": r.Namespace, "container_id": r.ContainerID, "bundle": r.Bundle, "address": r.Address, "version": r.Version}
}

// PrepareOriginal preserves the actual manager's endpoint provenance after
// startup/features and before native Create. Only metadata travels; the Python
// member still needs its independent boot/ELF/namespaces/current/creator lease.
func (p *Pending) PrepareOriginal(ctx context.Context, bundle string, opts runtime.CreateOpts, shim OriginalShim) (err error) {
	defer func() {
		if recover() != nil {
			err = Rejected
		}
	}()
	if p == nil || ctx == nil || ctx.Err() != nil {
		return Rejected
	}
	receipt, err := originalReceipt(p.scope, bundle, shim)
	if err != nil {
		return Rejected
	}
	if p.Prepare(context.WithValue(ctx, endpointKey{}, receipt), bundle, opts) != nil {
		return Rejected
	}
	after, err := originalReceipt(p.scope, bundle, shim)
	if err != nil || after != receipt || ctx.Err() != nil {
		return Rejected // Published preparation is retained, never recaptured.
	}
	return nil
}

func originalReceipt(scope Scope, bundle string, shim OriginalShim) (OriginalEndpointReceipt, error) {
	if shim == nil || shim.ID() != scope.ID || shim.Namespace() != scope.Namespace || shim.Bundle() != bundle {
		return OriginalEndpointReceipt{}, Rejected
	}
	address, version := shim.Endpoint()
	if version != 3 || !strings.HasPrefix(address, "ttrpc+unix://") {
		return OriginalEndpointReceipt{}, Rejected // No downgrade or search.
	}
	path := strings.TrimPrefix(address, "ttrpc+unix://")
	if path == "/" || !filepath.IsAbs(path) || filepath.Clean(path) != path || strings.ContainsRune(path, 0) || len(path) > 107 {
		return OriginalEndpointReceipt{}, Rejected
	}
	return OriginalEndpointReceipt{scope.Namespace, scope.ID, bundle, "unix://" + path, version}, nil
}

// ReadOriginalEndpoint returns only a snapshot already supplied by the original
// manager's PrepareOriginal. It neither captures a process nor grants authority.
func ReadOriginalEndpoint(ctx context.Context) (OriginalEndpointReceipt, error) {
	if ctx == nil {
		return OriginalEndpointReceipt{}, Rejected
	}
	r, ok := ctx.Value(endpointKey{}).(OriginalEndpointReceipt)
	if !ok {
		return OriginalEndpointReceipt{}, Rejected
	}
	return r, nil
}
