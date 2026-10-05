package daemonport

import (
	"context"
	"errors"
	"strings"
	"sync"
	"testing"

	"github.com/containerd/containerd/api/types/runc/options"
	"github.com/containerd/containerd/v2/core/mount"
	"github.com/containerd/containerd/v2/core/runtime"
	"github.com/containerd/typeurl/v2"
	"gpu-platform-runtime-native/crihook"
)

// Explicit source/current/publication fixture, NOT actual authority/allocator.
type fixture struct {
	policy                        crihook.OriginalCreatePolicy
	bad                           string
	currents, publishes, finishes int
	scope                         Scope
	compiled                      *crihook.OriginalCreate
	observed                      error
	hook                          func()
}

func fresh() *fixture {
	return &fixture{policy: crihook.OriginalCreatePolicy{Role: crihook.GPUApplication,
		Options: &options.Options{BinaryName: "/usr/bin/gpu-platform-runtime-cri", Root: "/run/gp-fixture"}}, hook: func() {}}
}
func (f *fixture) Begin(_ context.Context, scope Scope) (Session, error) {
	if f.bad == "begin-panic" {
		panic("private")
	}
	f.scope = scope
	if f.bad == "begin" {
		return f, errors.New("private")
	}
	return f, nil
}
func (f *fixture) Current(context.Context) error {
	f.currents++
	if f.bad == "current-panic" {
		panic("private")
	}
	if f.bad == "current" {
		return errors.New("private")
	}
	return nil
}
func (f *fixture) Policy() (crihook.OriginalCreatePolicy, error) {
	if f.bad == "policy-panic" {
		panic("private")
	}
	if f.bad == "policy" {
		return f.policy, errors.New("private")
	}
	return f.policy, nil
}
func (f *fixture) Publish(_ context.Context, c *crihook.OriginalCreate) error {
	f.publishes++
	f.compiled = c
	f.hook()
	if f.bad == "publish-panic" {
		panic("private")
	}
	if f.bad == "publish" {
		return errors.New("private")
	}
	return nil
}
func (f *fixture) Finish(ctx context.Context, outcome error) error {
	f.finishes++
	f.observed = outcome
	if ctx.Err() != nil {
		panic("canceled metadata cleanup")
	}
	if f.bad == "finish-panic" {
		panic("private")
	}
	if f.bad == "finish" {
		return errors.New("private")
	}
	return nil
}
func scope() Scope { return Scope{Namespace: "k8s.io", ID: strings.Repeat("a", 64)} }
func finalized(f *fixture) runtime.CreateOpts {
	o, err := typeurl.MarshalAny(f.policy.Options)
	if err != nil {
		panic(err)
	}
	return runtime.CreateOpts{Runtime: crihook.OriginalRuntime, TaskOptions: o,
		Rootfs: []mount.Mount{{Type: "bind", Source: "/original/System", Options: []string{"ro"}}},
		IO:     runtime.IO{Stdout: "original-stdout", Stderr: "original-stderr"}}
}
func start(t *testing.T, f *fixture) *Pending {
	t.Helper()
	p, err := Begin(context.Background(), f, scope())
	if err != nil {
		t.Fatal(err)
	}
	return p
}

func TestOriginalSourcePublishesCompleteCompiledBytesOnce(t *testing.T) {
	f := fresh()
	p := start(t, f)
	opts := finalized(f)
	bundle := "/run/original/" + scope().ID
	if err := p.Prepare(context.Background(), bundle, opts); err != nil {
		t.Fatal(err)
	}
	request := f.compiled.Request()
	if f.scope != scope() || request.Bundle != bundle || request.Rootfs[0].Source != "/original/System" || request.Stdout != "original-stdout" || request.Stderr != "original-stderr" {
		t.Fatal("original input lost")
	}
	if p.Prepare(context.Background(), bundle, opts) != Rejected || f.publishes != 1 {
		t.Fatal("same preparation retried")
	}
	if p.Finish(context.Background(), nil) != nil || f.finishes != 1 || f.observed != nil {
		t.Fatal("original finish lost")
	}
	if p.Finish(context.Background(), nil) != Rejected || f.finishes != 1 {
		t.Fatal("finish replayed")
	}
}

func TestBeginRejectsMissingOrInvalidOriginalInputs(t *testing.T) {
	for _, bad := range []string{"nil-source", "nil-context", "canceled", "namespace", "cid", "begin", "begin-panic", "current", "current-panic", "policy", "policy-panic", "role", "options"} {
		t.Run(bad, func(t *testing.T) {
			f := fresh()
			s := Source(f)
			ctx := context.Background()
			ref := scope()
			switch bad {
			case "nil-source":
				s = nil
			case "nil-context":
				ctx = nil
			case "canceled":
				var cancel context.CancelFunc
				ctx, cancel = context.WithCancel(ctx)
				cancel()
			case "namespace":
				ref.Namespace = "../k8s.io"
			case "cid":
				ref.ID = "untrusted"
			case "role":
				f.policy.Role = "sandbox"
			case "options":
				f.policy.Options = nil
			default:
				f.bad = bad
			}
			p, err := Begin(ctx, s, ref)
			if p != nil || err != Rejected || f.publishes != 0 {
				t.Fatal("unsafe original source accepted")
			}
			if f.finishes > 1 {
				t.Fatal("cleanup repeated")
			}
		})
	}
}

func TestPrepareLossIsLatchedAndRetainsPublication(t *testing.T) {
	for _, bad := range []string{"nil-context", "canceled", "current", "current-panic", "publish", "publish-panic", "runtime", "restore", "options", "bundle", "IO-revocation", "IO-mount", "IO-options"} {
		t.Run(bad, func(t *testing.T) {
			f := fresh()
			p := start(t, f)
			opts := finalized(f)
			ctx := context.Background()
			bundle := "/run/original/" + scope().ID
			switch bad {
			case "nil-context":
				ctx = nil
			case "canceled":
				var cancel context.CancelFunc
				ctx, cancel = context.WithCancel(ctx)
				cancel()
			case "runtime":
				opts.Runtime = "io.containerd.runc.v2"
			case "restore":
				opts.RestoreFromPath = true
			case "options":
				opts.TaskOptions, _ = typeurl.MarshalAny(&options.Options{BinaryName: f.policy.Options.BinaryName, Root: "/changed"})
			case "bundle":
				bundle = "/run/not-original"
			case "IO-revocation":
				f.hook = func() { f.bad = "current" }
			case "IO-mount":
				f.hook = func() { opts.Rootfs[0].Options[0] = "rw" }
			case "IO-options":
				f.hook = func() { opts.TaskOptions.GetValue()[0] ^= 1 }
			default:
				f.bad = bad
			}
			if p.Prepare(ctx, bundle, opts) != Rejected {
				t.Fatal("loss preserved preparation")
			}
			f.bad = ""
			before := f.publishes
			// Invalid context never started I/O; all actual attempted paths latch.
			if bad != "nil-context" && bad != "canceled" && p.Prepare(context.Background(), bundle, opts) != Rejected {
				t.Fatal("lost publication retried")
			}
			if f.publishes != before {
				t.Fatal("original metadata overwritten")
			}
			if p.Finish(context.Background(), Rejected) != nil || f.finishes != 1 || f.observed != Rejected {
				t.Fatal("lost outcome or cleanup")
			}
		})
	}
}

func TestPolicySnapshotAndCopiesCannotRebaseOriginalPublication(t *testing.T) {
	f := fresh()
	opts := finalized(f)
	p := start(t, f)
	f.policy.Options.Root = "/not-original-policy"
	if p.Prepare(context.Background(), "/run/original/"+scope().ID, opts) != nil {
		t.Fatal("policy pointer was not frozen")
	}
	request := f.compiled.Request()
	request.Rootfs[0].Source = "/changed-copy"
	if f.compiled.Request().Rootfs[0].Source != "/original/System" {
		t.Fatal("compiled original mutated")
	}
	if p.Finish(context.Background(), Rejected) != nil {
		t.Fatal("cleanup rejected")
	}
}

func TestFinishDrainsAfterCancellationRevocationAndCannotClaimUnpreparedSuccess(t *testing.T) {
	for _, bad := range []string{"canceled", "current", "unprepared", "finish", "finish-panic"} {
		t.Run(bad, func(t *testing.T) {
			f := fresh()
			p := start(t, f)
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			if bad != "unprepared" && p.Prepare(ctx, "/run/original/"+scope().ID, finalized(f)) != nil {
				t.Fatal("prepare")
			}
			if bad == "canceled" {
				cancel()
			} else {
				f.bad = bad
			}
			err := p.Finish(ctx, nil)
			wantReject := bad == "unprepared" || bad == "finish" || bad == "finish-panic"
			if (err == Rejected) != wantReject || f.finishes != 1 {
				t.Fatal("drain result changed")
			}
		})
	}
}

func TestThirtyTwoCompetingPreparationsPublishOnlyOnce(t *testing.T) {
	f := fresh()
	p := start(t, f)
	opts := finalized(f)
	var wg sync.WaitGroup
	var mu sync.Mutex
	success := 0
	for range 32 {
		wg.Add(1)
		go func() {
			defer wg.Done()
			err := p.Prepare(context.Background(), "/run/original/"+scope().ID, opts)
			mu.Lock()
			defer mu.Unlock()
			if err == nil {
				success++
			} else if err != Rejected {
				t.Error("private error leaked")
			}
		}()
	}
	wg.Wait()
	if success != 1 || f.publishes != 1 {
		t.Fatal("preparation was duplicated")
	}
	if p.Finish(context.Background(), Rejected) != nil {
		t.Fatal("finish")
	}
}
