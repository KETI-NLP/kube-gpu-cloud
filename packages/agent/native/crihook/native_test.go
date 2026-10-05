package crihook

import (
	"context"
	"testing"

	"github.com/containerd/containerd/api/runtime/task/v3"
	"github.com/containerd/containerd/api/types"
	"github.com/containerd/containerd/api/types/runc/options"
	"google.golang.org/protobuf/proto"
	"google.golang.org/protobuf/types/known/anypb"
)

func TestGeneratedNativeRoutingPreservesCompletePayload(t *testing.T) {
	request := &task.CreateTaskRequest{ID: fixed.ID, Bundle: fixed.Bundle, Rootfs: []*types.Mount{{Type: "overlay", Source: "fixture", Options: []string{"ro", "lowerdir=/fixture"}}}, Stdin: "/fixture/in", Stdout: "/fixture/out", Stderr: "/fixture/error", Options: &anypb.Any{TypeUrl: "fixture-options", Value: []byte{1, 2, 3}}}
	raw, err := proto.Marshal(request)
	if err != nil {
		t.Fatal(err)
	}
	raw = append(raw, 0xA0, 0x06, 0x01) // Valid unknown extension is NOT re-encoded/lost.
	expected := new(task.CreateTaskRequest)
	if err := proto.Unmarshal(raw, expected); err != nil {
		t.Fatal(err)
	}
	unmarshal := func(value interface{}) error { return proto.Unmarshal(raw, value.(proto.Message)) }
	h := hook(t, NativeDecode, func(context.Context, Target) (Scope, error) { return &held{}, nil })
	result, err := h.UnaryServerInterceptor()(context.Background(), unmarshal, info, func(ctx context.Context, decode func(interface{}) error) (interface{}, error) {
		r := new(task.CreateTaskRequest)
		if err := decode(r); err != nil {
			return nil, err
		}
		if !proto.Equal(expected, r) {
			t.Fatal("native payload changed")
		}
		return &task.CreateTaskResponse{Pid: 123}, nil
	})
	if err != nil || result.(*task.CreateTaskResponse).Pid != 123 {
		t.Fatal(err)
	}
}

func approvedRequest(t *testing.T) *task.CreateTaskRequest {
	t.Helper()
	opts, err := anypb.New(&options.Options{BinaryName: "/installed/original-cri", Root: "/run/containerd/runc"})
	if err != nil {
		t.Fatal(err)
	}
	return &task.CreateTaskRequest{ID: fixed.ID, Bundle: fixed.Bundle, Options: opts, Rootfs: []*types.Mount{{Type: "overlay", Source: "original", Options: []string{"ro"}}}, Stdin: "/original/in", Stdout: "/original/out", Stderr: "/original/error"}
}

func TestNativeCompleteApprovalRejectsBypassBeforeOriginalOwner(t *testing.T) {
	for _, name := range []string{"cid", "bundle", "default-options", "binary", "root", "systemd", "tty", "checkpoint", "parent-checkpoint", "mount", "stdin", "stdout", "stderr", "unknown"} {
		t.Run(name, func(t *testing.T) {
			approved := approvedRequest(t)
			request := proto.Clone(approved).(*task.CreateTaskRequest)
			switch name {
			case "cid":
				request.ID = "foreign"
			case "bundle":
				request.Bundle = "/foreign"
			case "default-options":
				request.Options = nil
			case "binary", "root", "systemd":
				opts := new(options.Options)
				request.Options.UnmarshalTo(opts)
				if name == "binary" {
					opts.BinaryName = "/usr/bin/runc"
				}
				if name == "root" {
					opts.Root = "/foreign"
				}
				if name == "systemd" {
					opts.SystemdCgroup = true
				}
				request.Options, _ = anypb.New(opts)
			case "tty":
				request.Terminal = true
			case "checkpoint":
				request.Checkpoint = "/foreign"
			case "parent-checkpoint":
				request.ParentCheckpoint = "/foreign"
			case "mount":
				request.Rootfs[0].Source = "/foreign"
			case "stdin":
				request.Stdin = "/foreign"
			case "stdout":
				request.Stdout = "/foreign"
			case "stderr":
				request.Stderr = "/foreign"
			case "unknown":
				request.ProtoReflect().SetUnknown([]byte{0xA0, 0x06, 0x01})
			}
			effects := 0
			h, err := NewNative(approved, func(context.Context, Target) (Scope, error) { effects++; return &held{}, nil })
			if err != nil {
				t.Fatal(err)
			}
			raw, _ := proto.Marshal(request)
			_, err = h.UnaryServerInterceptor()(context.Background(), func(value interface{}) error { return proto.Unmarshal(raw, value.(proto.Message)) }, info, func(context.Context, func(interface{}) error) (interface{}, error) { effects++; return nil, nil })
			if err != rejected || effects != 0 {
				t.Fatal("unapproved native effects/owner reached")
			}
		})
	}
}

func TestNativeApprovalSnapshotCannotBeRebased(t *testing.T) {
	approved := approvedRequest(t)
	original := proto.Clone(approved).(*task.CreateTaskRequest)
	h, err := NewNative(approved, func(context.Context, Target) (Scope, error) { return &held{}, nil })
	if err != nil {
		t.Fatal(err)
	}
	approved.Rootfs[0].Source = "changed-manager-object"
	raw, _ := proto.Marshal(original)
	_, err = h.UnaryServerInterceptor()(context.Background(), func(value interface{}) error { return proto.Unmarshal(raw, value.(proto.Message)) }, info, func(context.Context, func(interface{}) error) (interface{}, error) {
		return &task.CreateTaskResponse{}, nil
	})
	if err != nil {
		t.Fatal("snapshot adopted mutable caller/manager object", err)
	}
}

func TestUnsafeOriginalNativeConfigurationRejectsStartup(t *testing.T) {
	for _, name := range []string{"nil", "no-options", "foreign-options", "default-binary", "relative-binary", "nul-binary", "default-root", "relative-root", "nul-root", "systemd", "tty", "checkpoint"} {
		t.Run(name, func(t *testing.T) {
			r := approvedRequest(t)
			opts := new(options.Options)
			r.Options.UnmarshalTo(opts)
			switch name {
			case "nil":
				r = nil
			case "no-options":
				r.Options = nil
			case "foreign-options":
				r.Options = &anypb.Any{TypeUrl: "foreign"}
			case "default-binary":
				opts.BinaryName = ""
			case "relative-binary":
				opts.BinaryName = "runc"
			case "nul-binary":
				opts.BinaryName += "\x00"
			case "default-root":
				opts.Root = ""
			case "relative-root":
				opts.Root = "relative"
			case "nul-root":
				opts.Root += "\x00"
			case "systemd":
				opts.SystemdCgroup = true
			case "tty":
				r.Terminal = true
			case "checkpoint":
				r.Checkpoint = "/restore"
			}
			if name != "nil" && name != "no-options" && name != "foreign-options" {
				r.Options, _ = anypb.New(opts)
			}
			if _, err := NewNative(r, func(context.Context, Target) (Scope, error) { return &held{}, nil }); err != rejected {
				t.Fatal("unsafe native configuration admitted")
			}
		})
	}
}

func TestGeneratedNativeDecodeMalformedAndWrongRoute(t *testing.T) {
	for _, raw := range [][]byte{{0x08, 0x80}, {0x0a, 0xff}, {0x00}, {}} {
		t.Run(string([]byte{byte(len(raw) + 65)}), func(t *testing.T) {
			effects := 0
			h := hook(t, NativeDecode, func(context.Context, Target) (Scope, error) { effects++; return &held{}, nil })
			_, err := h.UnaryServerInterceptor()(context.Background(), func(value interface{}) error { return proto.Unmarshal(raw, value.(proto.Message)) }, info, func(context.Context, func(interface{}) error) (interface{}, error) { effects++; return nil, nil })
			if err != rejected || effects != 0 {
				t.Fatal("malformed route reached owner/native")
			}
		})
	}
}
