package crihook

import (
	"context"
	"errors"
	"strings"
	"sync"
	"sync/atomic"
	"testing"

	"github.com/containerd/containerd/api/runtime/task/v3"
	"github.com/containerd/containerd/api/types"
	"github.com/containerd/containerd/api/types/runc/options"
	"github.com/containerd/containerd/v2/core/mount"
	"github.com/containerd/containerd/v2/core/runtime"
	"github.com/containerd/typeurl/v2"
	"google.golang.org/protobuf/proto"
	"google.golang.org/protobuf/types/known/anypb"
)

func originalInputs(t *testing.T) (runtime.CreateOpts, OriginalCreatePolicy) {
	t.Helper()
	installed := &options.Options{BinaryName: "/installed/original-cri", Root: "/run/containerd/runc", NoNewKeyring: true, NoPivotRoot: true, IoUid: 1000, IoGid: 1000}
	encoded, err := typeurl.MarshalAny(installed)
	if err != nil {
		t.Fatal(err)
	}
	return runtime.CreateOpts{
		Runtime:        OriginalRuntime,
		RuntimeOptions: encoded,
		Rootfs: []mount.Mount{
			{Type: "overlay", Source: "overlay", Target: "", Options: []string{"workdir=/original/work", "upperdir=/original/upper", "lowerdir=/original/lower"}},
			{Type: "bind", Source: "/original/second", Target: "/second", Options: []string{"rbind", "ro"}},
		},
		IO: runtime.IO{Stdin: "/original/in", Stdout: "/original/out", Stderr: "/original/error"},
	}, OriginalCreatePolicy{Role: GPUApplication, Options: proto.Clone(installed).(*options.Options)}
}

func compileOriginal(t *testing.T) *OriginalCreate {
	t.Helper()
	input, policy := originalInputs(t)
	value, err := CompileOriginalCreate(fixed, input, policy)
	if err != nil {
		t.Fatal(err)
	}
	return value
}

func TestOriginalCreateMatchesUpstreamCompleteGeneratedRequest(t *testing.T) {
	input, policy := originalInputs(t)
	value, err := CompileOriginalCreate(fixed, input, policy)
	if err != nil {
		t.Fatal(err)
	}
	// Independent expected message includes EVERY upstream request field. OCI
	// Spec/group/API metadata are not serialized by upstream shimTask.Create.
	expected := &task.CreateTaskRequest{
		ID: fixed.ID, Bundle: fixed.Bundle,
		Rootfs: []*types.Mount{
			{Type: "overlay", Source: "overlay", Options: []string{"workdir=/original/work", "upperdir=/original/upper", "lowerdir=/original/lower"}},
			{Type: "bind", Source: "/original/second", Target: "/second", Options: []string{"rbind", "ro"}},
		},
		Stdin: "/original/in", Stdout: "/original/out", Stderr: "/original/error",
		Options: typeurl.MarshalProto(input.RuntimeOptions),
	}
	decoded := new(task.CreateTaskRequest)
	if proto.Unmarshal(value.Wire(), decoded) != nil || !proto.Equal(decoded, expected) || !proto.Equal(value.Request(), expected) {
		t.Fatal("original rootfs/stdio/options changed or lost")
	}
	wire, _ := (proto.MarshalOptions{Deterministic: true}).Marshal(expected)
	if string(value.Wire()) != string(wire) || decoded.ParentCheckpoint != "" {
		t.Fatal("non-upstream protobuf construction")
	}
}

func TestOriginalTaskOptionsExactFallbackAndNoDefaultAdoption(t *testing.T) {
	for _, name := range []string{"nil-task", "nil-value-task", "typed-nil-task", "task-wins", "empty-value-no-fallback", "wrong-type-no-fallback", "wrong-binary-no-fallback", "nil-both", "broken-any"} {
		t.Run(name, func(t *testing.T) {
			input, policy := originalInputs(t)
			success := true
			switch name {
			case "nil-value-task":
				input.TaskOptions = &anypb.Any{TypeUrl: "invalid-but-nil-value"}
			case "typed-nil-task":
				input.TaskOptions = (*anypb.Any)(nil)
			case "task-wins":
				input.TaskOptions = input.RuntimeOptions
				input.RuntimeOptions, _ = anypb.New(&options.Options{BinaryName: "/wrong/binary", Root: "/wrong/root"})
			case "empty-value-no-fallback":
				input.TaskOptions = &anypb.Any{TypeUrl: "containerd.runc.v1.Options", Value: []byte{}}
				success = false
			case "wrong-type-no-fallback":
				input.TaskOptions = &anypb.Any{TypeUrl: "foreign", Value: []byte{1}}
				success = false
			case "wrong-binary-no-fallback":
				input.TaskOptions, _ = anypb.New(&options.Options{BinaryName: "/usr/bin/runc", Root: policy.Options.Root})
				success = false
			case "nil-both":
				input.RuntimeOptions = nil
				success = false
			case "broken-any":
				input.TaskOptions = panickingAny{}
				success = false
			}
			value, err := CompileOriginalCreate(fixed, input, policy)
			if success && (err != nil || value == nil) || !success && (err != rejected || value != nil) {
				t.Fatal("TaskOptions fallback diverged from upstream or adopted default runc")
			}
		})
	}
}

type panickingAny struct{}

func (panickingAny) GetTypeUrl() string { panic("private") }
func (panickingAny) GetValue() []byte   { panic("private") }

func TestOriginalCreateRejectsUnsupportedOrUnapprovedInputs(t *testing.T) {
	for _, name := range []string{"role-missing", "sandbox", "cpu", "policy-missing", "wrong-runtime", "empty-runtime", "restore-without-checkpoint", "checkpoint", "tty", "cid", "bundle", "binary", "root", "keyring", "pivot", "io-uid", "io-gid", "systemd", "nul-binary", "nul-root", "oversize"} {
		t.Run(name, func(t *testing.T) {
			input, policy := originalInputs(t)
			target := fixed
			switch name {
			case "role-missing":
				policy.Role = ""
			case "sandbox":
				policy.Role = "sandbox"
			case "cpu":
				policy.Role = "cpu-application"
			case "policy-missing":
				policy.Options = nil
			case "wrong-runtime":
				input.Runtime = "io.containerd.runc.v2"
			case "empty-runtime":
				input.Runtime = ""
			case "restore-without-checkpoint":
				input.RestoreFromPath = true
			case "checkpoint":
				input.Checkpoint = "/original/checkpoint"
			case "tty":
				input.IO.Terminal = true
			case "cid":
				target.ID = "foreign"
			case "bundle":
				target.Bundle = "/foreign"
			case "oversize":
				input.IO.Stdout = strings.Repeat("x", 32768)
			default:
				changed := proto.Clone(policy.Options).(*options.Options)
				switch name {
				case "binary":
					changed.BinaryName = "/usr/bin/runc"
				case "root":
					changed.Root = "/foreign"
				case "keyring":
					changed.NoNewKeyring = !changed.NoNewKeyring
				case "pivot":
					changed.NoPivotRoot = !changed.NoPivotRoot
				case "io-uid":
					changed.IoUid++
				case "io-gid":
					changed.IoGid++
				case "systemd":
					changed.SystemdCgroup = true
					policy.Options.SystemdCgroup = true
				case "nul-binary":
					changed.BinaryName += "\x00"
					policy.Options.BinaryName = changed.BinaryName
				case "nul-root":
					changed.Root += "\x00"
					policy.Options.Root = changed.Root
				}
				input.RuntimeOptions, _ = anypb.New(changed)
			}
			if value, err := CompileOriginalCreate(target, input, policy); err != rejected || value != nil {
				t.Fatal("unapproved/sandbox/unsupported compilation admitted")
			}
		})
	}
}

func TestOriginalCreateRetainsUnknownAndEveryIndependentOption(t *testing.T) {
	input, policy := originalInputs(t)
	// No lossy dictionary reconstruction of the official Options or its Any.
	policy.Options.ShimCgroup = "/original/shim"
	policy.Options.ProtoReflect().SetUnknown([]byte{0xA0, 0x06, 0x01})
	encoded, _ := anypb.New(policy.Options)
	encoded.ProtoReflect().SetUnknown([]byte{0xA0, 0x06, 0x02})
	input.RuntimeOptions = encoded
	value, err := CompileOriginalCreate(fixed, input, policy)
	if err != nil || !proto.Equal(value.Request().Options, encoded) {
		t.Fatal("original option extensions lost", err)
	}
	changed := proto.Clone(policy.Options).(*options.Options)
	changed.ProtoReflect().SetUnknown(nil)
	input.RuntimeOptions, _ = anypb.New(changed)
	if _, err := CompileOriginalCreate(fixed, input, policy); err != rejected {
		t.Fatal("independent approved options silently changed")
	}
}

func TestOriginalCreateDeepSnapshotAndConcurrentCopyIsolation(t *testing.T) {
	input, policy := originalInputs(t)
	value, err := CompileOriginalCreate(fixed, input, policy)
	if err != nil {
		t.Fatal(err)
	}
	before := value.Wire()
	input.Rootfs[0].Options[0] = "changed"
	input.Rootfs[0].Source = "changed"
	input.RuntimeOptions.GetValue()[0] ^= 0xFF
	policy.Options.BinaryName = "/changed"
	var wg sync.WaitGroup
	for i := 0; i < 32; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			copy := value.Request()
			copy.Rootfs[0].Options[0] = "changed-copy"
			copy.Options.Value[0] ^= 0xFF
			wire := value.Wire()
			wire[0] ^= 0xFF
		}()
	}
	wg.Wait()
	if string(value.Wire()) != string(before) {
		t.Fatal("original snapshot rebased")
	}
	var absent *OriginalCreate
	if absent.Request() != nil || absent.Wire() != nil || new(OriginalCreate).Request() != nil {
		t.Fatal("empty snapshot became a request")
	}
}

func TestCompiledOriginalUsesSameNativeGroupLatchAndUncertainty(t *testing.T) {
	for _, uncertain := range []bool{false, true} {
		t.Run(map[bool]string{false: "success", true: "native-error"}[uncertain], func(t *testing.T) {
			compiled := compileOriginal(t)
			var prepares, effects, lookups atomic.Int32
			hook, err := NewNative(compiled.Request(), func(context.Context, Target) (Scope, error) { prepares.Add(1); return &held{}, nil })
			if err != nil {
				t.Fatal(err)
			}
			group, _ := NewGroup(func(context.Context, string) (*Hook, error) { lookups.Add(1); return hook, nil }, 2)
			request := compiled.Request()
			// First incoming changed request cannot replace original daemon inputs.
			wrong := compiled.Request()
			wrong.Rootfs[0].Options[0] = "changed-incoming"
			method := func(_ context.Context, decode func(interface{}) error) (interface{}, error) {
				effects.Add(1)
				actual := new(task.CreateTaskRequest)
				if decode(actual) != nil || !proto.Equal(request, actual) {
					t.Error("complete native payload changed")
				}
				if uncertain {
					return nil, errors.New("fixture native result lost")
				}
				return &task.CreateTaskResponse{Pid: 123}, nil
			}
			if _, err := group.UnaryServerInterceptor()(context.Background(), nativeUnmarshal(wrong), info, method); err != rejected || prepares.Load() != 0 {
				t.Fatal("incoming adoption")
			}
			var wg sync.WaitGroup
			for i := 0; i < 32; i++ {
				wg.Add(1)
				go func() {
					defer wg.Done()
					group.UnaryServerInterceptor()(context.Background(), nativeUnmarshal(request), info, method)
				}()
			}
			wg.Wait()
			// Original manager retains this group/hook across service consumers;
			// rebuilding a producer snapshot cannot reset the group's same latch.
			hook, _ = NewNative(compileOriginal(t).Request(), func(context.Context, Target) (Scope, error) { prepares.Add(1); return &held{}, nil })
			if _, err := group.UnaryServerInterceptor()(context.Background(), nativeUnmarshal(request), info, method); err != rejected || prepares.Load() != 1 || effects.Load() != 1 || lookups.Load() != 1 {
				t.Fatal("original native effect repeated/rebased")
			}
		})
	}
}
