package crihook

import (
	"context"
	"fmt"
	"sync"
	"sync/atomic"
	"testing"

	"github.com/containerd/containerd/api/runtime/task/v3"
	"github.com/containerd/ttrpc"
	"google.golang.org/protobuf/proto"
)

func nativeUnmarshal(r *task.CreateTaskRequest) ttrpc.Unmarshaler {
	raw, _ := proto.Marshal(r)
	return func(v interface{}) error { return proto.Unmarshal(raw, v.(proto.Message)) }
}

func TestGroupInitializesBeforeMembersAndKeepsOriginalTask(t *testing.T) {
	registered := map[string]*Hook{}
	lookups, effects := 0, 0
	g, err := NewGroup(func(ctx context.Context, id string) (*Hook, error) { lookups++; return registered[id], nil }, 2)
	if err != nil || lookups != 0 {
		t.Fatal("startup queried unstarted original Task")
	}
	pass := func(context.Context, func(interface{}) error) (interface{}, error) { effects++; return "original", nil }
	lifecycle := &ttrpc.UnaryServerInfo{FullMethod: "/containerd.task.v3.Task/Connect"}
	result, err := g.UnaryServerInterceptor()(context.Background(), nativeUnmarshal(approvedRequest(t)), lifecycle, pass)
	if result != "original" || err != nil || lookups != 0 || effects != 1 {
		t.Fatal("original Task Connect replaced")
	}
	first := approvedRequest(t)
	if _, err := g.UnaryServerInterceptor()(context.Background(), nativeUnmarshal(first), info, pass); err != rejected || effects != 1 {
		t.Fatal("first incoming CID enrolled itself")
	}
	// Only ORIGINAL creator registration, independent of incoming request.
	registered[first.ID], _ = NewNative(first, func(context.Context, Target) (Scope, error) { return &held{}, nil })
	second := proto.Clone(first).(*task.CreateTaskRequest)
	second.ID = fmt.Sprintf("%064x", 2)
	second.Bundle = "/original/" + second.ID
	registered[second.ID], _ = NewNative(second, func(context.Context, Target) (Scope, error) { return &held{}, nil })
	for _, request := range []*task.CreateTaskRequest{first, second} {
		if _, err := g.UnaryServerInterceptor()(context.Background(), nativeUnmarshal(request), info, pass); err != nil {
			t.Fatal(err)
		}
		if _, err := g.UnaryServerInterceptor()(context.Background(), nativeUnmarshal(request), info, pass); err != rejected {
			t.Fatal("member replay allowed")
		}
	}
	if effects != 3 || len(g.members) != 2 {
		t.Fatal("sandbox/app lost original lifetime")
	}
}

func TestGroupRejectsGenericRebasedUnavailableAndOverflow(t *testing.T) {
	for _, name := range []string{"nil", "error", "panic", "generic-routing", "other-target", "rebase", "overflow", "changed-options"} {
		t.Run(name, func(t *testing.T) {
			r := approvedRequest(t)
			h, _ := NewNative(r, func(context.Context, Target) (Scope, error) { return &held{}, nil })
			g, _ := NewGroup(func(context.Context, string) (*Hook, error) {
				if name == "error" {
					return nil, rejected
				}
				if name == "panic" {
					panic("private")
				}
				return h, nil
			}, 1)
			effects := 0
			pass := func(context.Context, func(interface{}) error) (interface{}, error) { effects++; return nil, nil }
			switch name {
			case "nil":
				h = nil
			case "generic-routing":
				h, _ = New(fixed, NativeDecode, func(context.Context, Target) (Scope, error) { effects++; return &held{}, nil })
			case "other-target":
				h.target.ID = fmt.Sprintf("%064x", 99)
			case "changed-options":
				r.Options = nil
			case "rebase", "overflow":
				if _, err := g.UnaryServerInterceptor()(context.Background(), nativeUnmarshal(r), info, pass); err != nil {
					t.Fatal(err)
				}
				if name == "overflow" {
					r.ID = fmt.Sprintf("%064x", 2)
					r.Bundle = "/original/" + r.ID
				}
				h, _ = NewNative(r, func(context.Context, Target) (Scope, error) { return &held{}, nil })
				effects = 0
			}
			if _, err := g.UnaryServerInterceptor()(context.Background(), nativeUnmarshal(r), info, pass); err != rejected || effects != 0 {
				t.Fatal("unapproved/rebased native member reached")
			}
		})
	}
}

func TestGroupSameCIDRaceNativeOnceAndIndependentMembers(t *testing.T) {
	r := approvedRequest(t)
	var effects atomic.Int32
	var lookups atomic.Int32
	h, _ := NewNative(r, func(context.Context, Target) (Scope, error) { return &held{}, nil })
	g, _ := NewGroup(func(context.Context, string) (*Hook, error) { lookups.Add(1); return h, nil }, 2)
	var wg sync.WaitGroup
	for i := 0; i < 32; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			g.UnaryServerInterceptor()(context.Background(), nativeUnmarshal(r), info, func(context.Context, func(interface{}) error) (interface{}, error) { effects.Add(1); return nil, nil })
		}()
	}
	wg.Wait()
	if effects.Load() != 1 || lookups.Load() != 1 {
		t.Fatal("same original CID native repeated")
	}
}

func TestGroupMandatoryResolverAndFixedLimit(t *testing.T) {
	resolve := OriginalResolve(func(context.Context, string) (*Hook, error) { return nil, rejected })
	for _, limit := range []int{-1, 0, 257} {
		if _, err := NewGroup(resolve, limit); err != rejected {
			t.Fatal("invalid original limit")
		}
	}
	if _, err := NewGroup(nil, 1); err != rejected {
		t.Fatal("missing original resolver")
	}
}
