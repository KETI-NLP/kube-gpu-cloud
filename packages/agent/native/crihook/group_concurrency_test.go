package crihook

import (
	"context"
	"fmt"
	"sync/atomic"
	"testing"

	"github.com/containerd/containerd/api/runtime/task/v3"
	"google.golang.org/protobuf/proto"
)

func TestGroupBlockedLookupDoesNotBlockOtherCIDOrCancelOriginal(t *testing.T) {
	a := approvedRequest(t)
	b := proto.Clone(a).(*task.CreateTaskRequest)
	b.ID = fmt.Sprintf("%064x", 2)
	b.Bundle = "/original/" + b.ID
	ha, _ := NewNative(a, func(context.Context, Target) (Scope, error) { return &held{}, nil })
	hb, _ := NewNative(b, func(context.Context, Target) (Scope, error) { return &held{}, nil })
	entered, resume := make(chan struct{}), make(chan struct{})
	var calls atomic.Int32
	g, _ := NewGroup(func(ctx context.Context, id string) (*Hook, error) {
		if id == a.ID {
			calls.Add(1)
			close(entered)
			<-resume
			return ha, nil
		}
		return hb, nil
	}, 2)
	finished := make(chan error, 1)
	pass := func(context.Context, func(interface{}) error) (interface{}, error) { return nil, nil }
	go func() {
		_, err := g.UnaryServerInterceptor()(context.Background(), nativeUnmarshal(a), info, pass)
		finished <- err
	}()
	<-entered
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, err := g.original(ctx, a.ID); err != rejected {
		t.Fatal("cancelled waiter admitted")
	}
	if _, err := g.UnaryServerInterceptor()(context.Background(), nativeUnmarshal(b), info, pass); err != nil {
		t.Fatal("other CID blocked or rejected", err)
	}
	close(resume)
	if err := <-finished; err != nil || calls.Load() != 1 {
		t.Fatal("waiter cancelled/replayed original lookup", err)
	}
}

func TestGroupOriginalNativeUncertaintyNeverRebasesToNewHook(t *testing.T) {
	r := approvedRequest(t)
	h, _ := NewNative(r, func(context.Context, Target) (Scope, error) { return &held{}, nil })
	calls, effects := 0, 0
	g, _ := NewGroup(func(context.Context, string) (*Hook, error) { calls++; return h, nil }, 1)
	pass := func(context.Context, func(interface{}) error) (interface{}, error) { effects++; return nil, rejected }
	if _, err := g.UnaryServerInterceptor()(context.Background(), nativeUnmarshal(r), info, pass); err != rejected {
		t.Fatal(err)
	}
	h, _ = NewNative(r, func(context.Context, Target) (Scope, error) { return &held{}, nil }) // Creator replacement is NOT adopted.
	if _, err := g.UnaryServerInterceptor()(context.Background(), nativeUnmarshal(r), info, pass); err != rejected || calls != 1 || effects != 1 {
		t.Fatal("uncertain member rebased/repeated")
	}
}
