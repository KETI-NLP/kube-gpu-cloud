// Development-only regression against pinned, unmodified NRI adaptation.
// No containerd, node socket, native execution, allocation or accounting.
package main

import (
	"context"
	"errors"
	"path/filepath"
	"testing"
	"time"

	"github.com/containerd/nri/pkg/adaptation"
	"github.com/containerd/nri/pkg/adaptation/builtin"
	"github.com/containerd/nri/pkg/api"
	"github.com/containerd/nri/pkg/plugin"
	validator "github.com/containerd/nri/plugins/default-validator"
	"github.com/containerd/ttrpc"
)

func TestPinnedNriControlIsNotFailClosed(t *testing.T) {
	// Cases intentionally assert the unsafe upstream behavior. Passing these
	// tests is evidence AGAINST using this observer as the sole launch fence.
	adaptation.SetPluginRequestTimeout(30 * time.Millisecond)
	t.Cleanup(func() { adaptation.SetPluginRequestTimeout(adaptation.DefaultPluginRequestTimeout) })
	for _, c := range []struct {
		name       string
		event      string
		fault      string
		registered bool
		validated  bool
		wantReject bool
	}{
		{"absent_without_validator", "create", "", false, false, false},
		{"absent_with_validator", "create", "", false, true, true},
		{"create_timeout_even_with_validator", "create", "timeout", true, true, false},
		{"create_closed_even_with_validator", "create", "closed", true, true, false},
		{"create_explicit_denial", "create", "denied", true, true, true},
		{"start_timeout_after_validated_create", "start", "timeout", true, true, false},
		{"start_closed_after_validated_create", "start", "closed", true, true, false},
		{"start_explicit_denial", "start", "denied", true, true, true},
	} {
		t.Run(c.name, func(t *testing.T) {
			calls := 0
			failure := func(ctx context.Context) error {
				calls++
				switch c.fault {
				case "timeout":
					<-ctx.Done()
					return ctx.Err()
				case "closed":
					return ttrpc.ErrClosed
				default:
					return errors.New("original provider denied launch")
				}
			}
			root := t.TempDir()
			opts := []adaptation.Option{
				adaptation.WithDisabledExternalConnections(),
				adaptation.WithPluginPath(filepath.Join(root, "absent-plugins")),
				adaptation.WithPluginConfigPath(filepath.Join(root, "absent-config")),
			}
			if c.validated {
				opts = append(opts, adaptation.WithDefaultValidator(&validator.DefaultValidatorConfig{Enable: true}))
			}
			if c.registered {
				h := builtin.BuiltinHandlers{}
				h.CreateContainer = func(ctx context.Context, req *api.CreateContainerRequest) (*api.CreateContainerResponse, error) {
					if c.event == "create" {
						return nil, failure(ctx)
					}
					return &api.CreateContainerResponse{}, nil
				}
				h.StartContainer = func(ctx context.Context, req *api.StartContainerRequest) error { return failure(ctx) }
				opts = append(opts, adaptation.WithBuiltinPlugins(&builtin.BuiltinPlugin{Base: "gpu-platform-scoped", Index: "91", Handlers: h}))
			}
			runtime, err := adaptation.New("local-upstream-oracle", "not-a-node-runtime",
				func(ctx context.Context, cb adaptation.SyncCB) error { _, err := cb(ctx, nil, nil); return err },
				func(context.Context, []*api.ContainerUpdate) ([]*api.ContainerUpdate, error) { return nil, nil }, opts...)
			if err != nil {
				t.Fatal(err)
			}
			if err = runtime.Start(); err != nil {
				t.Fatal(err)
			}
			t.Cleanup(func() { runtime.Stop() })
			pod := &api.PodSandbox{Annotations: map[string]string{plugin.RequiredPluginsAnnotation: "[gpu-platform-scoped]"}}
			ctr := &api.Container{Id: "original", Name: "engine"}
			if c.event == "create" {
				_, err = runtime.CreateContainer(context.Background(), &api.CreateContainerRequest{Pod: pod, Container: ctr})
			} else {
				_, err = runtime.CreateContainer(context.Background(), &api.CreateContainerRequest{Pod: pod, Container: ctr})
				if err != nil {
					t.Fatal("setup Create rejected", err)
				}
				err = runtime.StartContainer(context.Background(), &api.StateChangeEvent{Pod: pod, Container: ctr})
			}
			if (err != nil) != c.wantReject {
				t.Fatalf("rejected=%v, want %v", err != nil, c.wantReject)
			}
			if c.registered && calls != 1 {
				t.Fatalf("callback calls=%d", calls)
			}
			if c.registered && c.fault != "denied" {
				// After removal even a fresh Start is accepted without contacting
				// this plugin. Never interpret this as successful native execution.
				if err = runtime.StartContainer(context.Background(), &api.StateChangeEvent{Pod: pod, Container: ctr}); err != nil {
					t.Fatal(err)
				}
				if calls != 1 {
					t.Fatal("closed plugin unexpectedly retained")
				}
			}
		})
	}
}
