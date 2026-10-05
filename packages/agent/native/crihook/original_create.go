package crihook

import (
	"github.com/containerd/containerd/api/runtime/task/v3"
	"github.com/containerd/containerd/api/types"
	"github.com/containerd/containerd/api/types/runc/options"
	"github.com/containerd/containerd/v2/core/runtime"
	"github.com/containerd/typeurl/v2"
	"google.golang.org/protobuf/proto"
	"google.golang.org/protobuf/types/known/anypb"
)

const OriginalRuntime = "io.containerd.gpu-platform.v1"
const GPUApplication = "gpu-application"
const CPUSandbox = "cpu-sandbox"

// OriginalCreatePolicy is installation/creator input, NEVER derived from an
// incoming Task/Create. Options are independently supplied for the same original
// CRINativeOptions/BinaryName. An explicit Role prevents silently enrolling a
// pause/sandbox in the GPU application's allocation or permission scope. The
// separate CPU role still requires its independent installer/provider; it does
// not change native request bytes or grant image/OCI/current/deadline rights.
// This is a serialization constraint, NOT allocation/fence/current authority.
type OriginalCreatePolicy struct {
	Role    string
	Options *options.Options
}

// ValidateOriginalPolicy checks independently supplied settings BEFORE any
// bundle/shim preparation. It reuses the SAME native settings profile and is
// not an incoming request approval or an allocation/current authority.
func ValidateOriginalPolicy(policy OriginalCreatePolicy) error {
	if (policy.Role != GPUApplication && policy.Role != CPUSandbox) || policy.Options == nil || proto.Size(policy.Options) > 32768 {
		return rejected
	}
	value, err := anypb.New(policy.Options)
	if err != nil {
		return rejected
	}
	return validateNativeRequest(&task.CreateTaskRequest{Options: value})
}

// OriginalCreate is an immutable compiled snapshot of ORIGINAL daemon inputs.
// The sole creator compiles under its existing lease, AFTER mount activation
// yields actual System mounts and BEFORE sending Task/Create. OCI/program/image/
// storage/CNI/stdio custody and central approval remain in the existing handoff/
// factory. No I/O, RPC, bind, enrollment, journal, allocation or native call.
// An incoming CreateTaskRequest is deliberately NOT an input to this API.
type OriginalCreate struct {
	request *task.CreateTaskRequest
	wire    []byte
	role    string
}

// CompileOriginalCreate mirrors containerd v2.2.3 shimTask.Create's complete
// construction using official CreateOpts and generated protobuf. TaskOptions
// wins, falling back to RuntimeOptions ONLY when nil or GetValue()==nil; an
// empty-but-non-nil value is NOT a fallback. Original mounts, options, stdio and
// unknown protobuf fields are preserved. Restore is rejected even if its
// checkpoint string is empty. Spec is NOT the bundle/program/image approval.
func CompileOriginalCreate(target Target, finalized runtime.CreateOpts, policy OriginalCreatePolicy) (result *OriginalCreate, err error) {
	defer func() {
		if recover() != nil {
			result, err = nil, rejected // Broken Any must never select default runc.
		}
	}()
	if !validTarget(target) || ValidateOriginalPolicy(policy) != nil || finalized.Runtime != OriginalRuntime || finalized.RestoreFromPath {
		return nil, rejected
	}
	opts := finalized.TaskOptions
	if opts == nil || opts.GetValue() == nil {
		opts = finalized.RuntimeOptions
	}
	request := &task.CreateTaskRequest{
		ID: target.ID, Bundle: target.Bundle,
		Stdin: finalized.IO.Stdin, Stdout: finalized.IO.Stdout, Stderr: finalized.IO.Stderr,
		Terminal: finalized.IO.Terminal, Checkpoint: finalized.Checkpoint,
		Options: typeurl.MarshalProto(opts),
	}
	for _, mount := range finalized.Rootfs {
		request.Rootfs = append(request.Rootfs, &types.Mount{
			Type: mount.Type, Source: mount.Source, Target: mount.Target, Options: mount.Options,
		})
	}
	if size := proto.Size(request); size == 0 || size > 32768 {
		return nil, rejected // Bound before options decoding or deep cloning.
	}
	if validateNativeRequest(request) != nil {
		return nil, rejected
	}
	decoded := new(options.Options)
	if request.Options.UnmarshalTo(decoded) != nil || !proto.Equal(decoded, policy.Options) {
		return nil, rejected // Never adopt/default incoming runtime settings.
	}
	// Mount options and typeurl.Any may alias original opts. Freeze every nested
	// value so subsequent manager mutation cannot rebase the retained snapshot.
	snapshot := proto.Clone(request).(*task.CreateTaskRequest)
	wire, err := (proto.MarshalOptions{Deterministic: true}).Marshal(snapshot)
	if err != nil {
		return nil, rejected
	}
	return &OriginalCreate{request: snapshot, wire: wire, role: policy.Role}, nil
}

// Role is retained independently from protobuf request fields. It is not a
// grant and never changes the complete original native wire or OCI.
func (o *OriginalCreate) Role() string {
	if o == nil {
		return ""
	}
	return o.role
}

// Request returns a complete COPY for existing NewNative; Wire returns bytes
// for Python OriginalLaunch. Neither grants authority/currentness or permits
// replay. Retain ONE NewNative hook/control per member, including uncertainty;
// never rebuild a hook from this snapshot for retry or recovery.
func (o *OriginalCreate) Request() *task.CreateTaskRequest {
	if o == nil || o.request == nil {
		return nil
	}
	return proto.Clone(o.request).(*task.CreateTaskRequest)
}

func (o *OriginalCreate) Wire() []byte {
	if o == nil {
		return nil
	}
	return append([]byte(nil), o.wire...)
}
