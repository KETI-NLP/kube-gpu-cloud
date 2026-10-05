package crihook

import (
	"context"
	"errors"
	"net"
	"path/filepath"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"github.com/containerd/ttrpc"
	"google.golang.org/protobuf/types/known/emptypb"
)

var fixed = Target{strings.Repeat("a", 64), "/original/" + strings.Repeat("a", 64)}
var noop = func(interface{}) error { return nil }
var info = &ttrpc.UnaryServerInfo{FullMethod: CreateMethod}

type held struct {
	checks, closes atomic.Int32
	check          func(int32) error
	close          func() error
}

func (s *held) Check(context.Context) error {
	n := s.checks.Add(1)
	if s.check != nil {
		return s.check(n)
	}
	return nil
}
func (s *held) Close() error {
	s.closes.Add(1)
	if s.close != nil {
		return s.close()
	}
	return nil
}
func hook(t *testing.T, decode Decode, prepare Prepare) *Hook {
	t.Helper()
	h, err := New(fixed, decode, prepare)
	if err != nil {
		t.Fatal(err)
	}
	return h
}
func decoded(ttrpc.Unmarshaler) (Target, error) { return fixed, nil }

func TestClosedInstallerInputs(t *testing.T) {
	for name, target := range map[string]Target{
		"empty": {}, "uppercase": {strings.Repeat("A", 64), fixed.Bundle},
		"short":          {strings.Repeat("a", 63), fixed.Bundle},
		"relative":       {fixed.ID, "relative/" + fixed.ID},
		"different-leaf": {fixed.ID, "/original/wrong"},
		"alias":          {fixed.ID, "/original/../original/" + fixed.ID},
		"nul":            {fixed.ID, "/original/\x00/" + fixed.ID},
	} {
		t.Run(name, func(t *testing.T) {
			if _, err := New(target, decoded, func(context.Context, Target) (Scope, error) { return &held{}, nil }); err != rejected {
				t.Fatal(err)
			}
		})
	}
	if _, err := New(fixed, nil, func(context.Context, Target) (Scope, error) { return nil, nil }); err != rejected {
		t.Fatal(err)
	}
	if _, err := New(fixed, decoded, nil); err != rejected {
		t.Fatal(err)
	}
}

func TestFailuresNeverFallBackOrRepeatUncertainGenesis(t *testing.T) {
	for _, name := range []string{"prepare", "partial-prepare", "nil", "typed-nil", "before", "after", "native", "close", "prepare-panic", "check-panic", "native-panic", "close-panic", "cancel-before", "cancel-after"} {
		t.Run(name, func(t *testing.T) {
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			s := &held{}
			prepareCount, nativeCount := 0, 0
			private := errors.New("private hook error")
			s.check = func(n int32) error {
				if name == "check-panic" {
					panic(private)
				}
				if (name == "before" && n == 1) || (name == "after" && n == 2) {
					return private
				}
				return nil
			}
			s.close = func() error {
				if name == "close-panic" {
					panic(private)
				}
				if name == "close" {
					return private
				}
				return nil
			}
			h := hook(t, decoded, func(context.Context, Target) (Scope, error) {
				prepareCount++
				switch name {
				case "prepare":
					return nil, private
				case "partial-prepare":
					return s, private
				case "nil":
					return nil, nil
				case "typed-nil":
					var absent *held
					return absent, nil
				case "prepare-panic":
					panic(private)
				case "cancel-before":
					cancel()
				}
				return s, nil
			})
			method := func(context.Context, func(interface{}) error) (interface{}, error) {
				nativeCount++
				if name == "native-panic" {
					panic(private)
				}
				if name == "native" {
					return nil, private
				}
				if name == "cancel-after" {
					cancel()
				}
				return &emptypb.Empty{}, nil
			}
			result, err := h.UnaryServerInterceptor()(ctx, noop, info, method)
			if result != nil || err == nil || (name != "native" && err != rejected) {
				t.Fatalf("result=%v error=%v", result, err)
			}
			_, again := h.UnaryServerInterceptor()(context.Background(), noop, info, method)
			if again != rejected || prepareCount != 1 || nativeCount > 1 {
				t.Fatal("uncertain genesis repeated")
			}
			absent := name == "prepare" || name == "nil" || name == "typed-nil" || name == "prepare-panic"
			if (!absent && s.closes.Load() != 1) || (absent && s.closes.Load() != 0) {
				t.Fatal("incorrect scope close count")
			}
		})
	}
}

func TestWrongRouteDoesNotConsumeAttempt(t *testing.T) {
	route := Target{strings.Repeat("b", 64), fixed.Bundle}
	s := &held{}
	h := hook(t, func(ttrpc.Unmarshaler) (Target, error) { return route, nil }, func(context.Context, Target) (Scope, error) { return s, nil })
	method := func(context.Context, func(interface{}) error) (interface{}, error) { return &emptypb.Empty{}, nil }
	if _, err := h.UnaryServerInterceptor()(context.Background(), noop, info, method); err != rejected {
		t.Fatal(err)
	}
	route = fixed
	if _, err := h.UnaryServerInterceptor()(context.Background(), noop, info, method); err != nil {
		t.Fatal(err)
	}
	if s.checks.Load() != 2 || s.closes.Load() != 1 {
		t.Fatal("original scope not used")
	}
}

func TestConcurrentFirstCreateExactlyOnce(t *testing.T) {
	var prepares, natives atomic.Int32
	h := hook(t, decoded, func(context.Context, Target) (Scope, error) { prepares.Add(1); return &held{}, nil })
	method := func(context.Context, func(interface{}) error) (interface{}, error) {
		natives.Add(1)
		return &emptypb.Empty{}, nil
	}
	var success atomic.Int32
	var wg sync.WaitGroup
	for i := 0; i < 32; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			if _, err := h.UnaryServerInterceptor()(context.Background(), noop, info, method); err == nil {
				success.Add(1)
			}
		}()
	}
	wg.Wait()
	if prepares.Load() != 1 || natives.Load() != 1 || success.Load() != 1 {
		t.Fatal("more than one original Create")
	}
}

func TestConnectBeforeCreateNativeMapMutexOverRealTTRPC(t *testing.T) {
	// Real transport/interceptor ordering; native task, decoder, original
	// provider are FIXTURES. Empty protobuf is not the production Create schema.
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	listener, err := net.Listen("unix", filepath.Join(t.TempDir(), "shim.sock"))
	if err != nil {
		t.Fatal(err)
	}
	defer listener.Close()
	ready := make(chan *ttrpc.Client, 1)
	var nativeMutex sync.Mutex
	var connected atomic.Int32
	s := &held{}
	h := hook(t, decoded, func(ctx context.Context, target Target) (Scope, error) {
		if target != fixed {
			return nil, rejected
		}
		// This must run before the native method takes its map mutex.
		client := <-ready // Explicit publication, not a shared pointer race.
		if err := client.Call(ctx, "containerd.task.v3.Task", "Connect", &emptypb.Empty{}, &emptypb.Empty{}); err != nil {
			return nil, err
		}
		return s, nil
	})
	server, err := ttrpc.NewServer(ttrpc.WithUnaryServerInterceptor(h.UnaryServerInterceptor()))
	if err != nil {
		t.Fatal(err)
	}
	defer server.Close()
	server.Register("containerd.task.v3.Task", map[string]ttrpc.Method{
		"Connect": func(context.Context, func(interface{}) error) (interface{}, error) {
			nativeMutex.Lock()
			defer nativeMutex.Unlock()
			connected.Add(1)
			return &emptypb.Empty{}, nil
		},
		"Create": func(context.Context, func(interface{}) error) (interface{}, error) {
			nativeMutex.Lock()
			defer nativeMutex.Unlock()
			if connected.Load() != 1 {
				return nil, rejected
			}
			return &emptypb.Empty{}, nil
		},
	})
	done := make(chan error, 1)
	go func() { done <- server.Serve(ctx, listener) }()
	connection, err := net.Dial("unix", listener.Addr().String())
	if err != nil {
		t.Fatal(err)
	}
	client := ttrpc.NewClient(connection)
	ready <- client
	defer client.Close()
	if err := client.Call(ctx, "containerd.task.v3.Task", "Create", &emptypb.Empty{}, &emptypb.Empty{}); err != nil {
		t.Fatal(err)
	}
	if connected.Load() != 1 || s.checks.Load() != 2 || s.closes.Load() != 1 {
		t.Fatal("pre-Create ordering/scope incorrect")
	}
	server.Close()
	select {
	case <-done:
	case <-ctx.Done():
		t.Fatal("server did not drain")
	}
}

func TestOriginalMethodContextPayloadAndCleanupAreUnchanged(t *testing.T) {
	for _, name := range []string{CreateMethod, "/containerd.task.v3.Task/Connect", "/containerd.task.v3.Task/Delete", "/another.Service/Create"} {
		t.Run(name, func(t *testing.T) {
			prepared := 0
			result := &emptypb.Empty{}
			h := hook(t, decoded, func(context.Context, Target) (Scope, error) { prepared++; return &held{}, nil })
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			payload := new(int)
			unmarshal := func(value interface{}) error {
				if value != payload {
					return rejected
				}
				*payload = 37
				return nil
			}
			method := func(received context.Context, decode func(interface{}) error) (interface{}, error) {
				if received != ctx {
					return nil, rejected
				}
				if err := decode(payload); err != nil {
					return nil, err
				}
				return result, nil
			}
			got, err := h.UnaryServerInterceptor()(ctx, unmarshal, &ttrpc.UnaryServerInfo{FullMethod: name}, method)
			if err != nil || got != result || *payload != 37 {
				t.Fatal("original native data changed")
			}
			if (name == CreateMethod && prepared != 1) || (name != CreateMethod && prepared != 0) {
				t.Fatal("wrong lifecycle intercepted")
			}
		})
	}
}

func TestInvalidInvocationHasNoProviderOrNativeEffect(t *testing.T) {
	for _, name := range []string{"nil-hook", "zero-hook", "nil-info", "nil-unmarshal", "nil-method", "nil-context", "cancelled", "decode-error", "decode-panic"} {
		t.Run(name, func(t *testing.T) {
			effects := 0
			decode := decoded
			if name == "decode-error" {
				decode = func(ttrpc.Unmarshaler) (Target, error) { return fixed, errors.New("private decode error") }
			}
			if name == "decode-panic" {
				decode = func(ttrpc.Unmarshaler) (Target, error) { panic("private decode panic") }
			}
			h := hook(t, decode, func(context.Context, Target) (Scope, error) { effects++; return &held{}, nil })
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			var currentContext context.Context = ctx
			currentInfo := info
			var unmarshal ttrpc.Unmarshaler = noop
			var method ttrpc.Method = func(context.Context, func(interface{}) error) (interface{}, error) {
				effects++
				return &emptypb.Empty{}, nil
			}
			switch name {
			case "nil-hook":
				h = nil
			case "zero-hook":
				h = &Hook{}
			case "nil-info":
				currentInfo = nil
			case "nil-unmarshal":
				unmarshal = nil
			case "nil-method":
				method = nil
			case "nil-context":
				currentContext = nil
			case "cancelled":
				cancel()
			}
			if _, err := h.UnaryServerInterceptor()(currentContext, unmarshal, currentInfo, method); err != rejected || effects != 0 {
				t.Fatal("invalid invocation had effects")
			}
		})
	}
}
