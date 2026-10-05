package crihook

import (
	"github.com/containerd/containerd/api/runtime/task/v3"
	"github.com/containerd/containerd/api/types/runc/options"
	"github.com/containerd/ttrpc"
	"google.golang.org/protobuf/proto"
	"path/filepath"
	"strings"
)

// NativeDecode uses the SAME upstream generated message as the native task
// service. It reads routing only; the original unmarshaler remains unchanged.
// No partial rootfs/options/stdio re-encoding or OCI preparation happens here.
func NativeDecode(unmarshal ttrpc.Unmarshaler) (Target, error) {
	if unmarshal == nil {
		return Target{}, rejected
	}
	request := new(task.CreateTaskRequest)
	if err := unmarshal(request); err != nil {
		return Target{}, rejected
	}
	return Target{ID: request.GetID(), Bundle: request.GetBundle()}, nil
}

// NewNative requires the complete ORIGINAL manager-approved native request.
// Routing alone cannot guard BinaryName/rootfs/options: otherwise the native
// service could execute default runc BEFORE the first Python factory is reached.
// This snapshot is NOT derived/adopted from the first client request. The
// installed creator supplies it under its original lease; Current still checks
// OCI/image/mounts/central permission. No new allocation grant is manufactured.
func NewNative(approved *task.CreateTaskRequest, prepare Prepare) (*Hook, error) {
	if validateNativeRequest(approved) != nil {
		return nil, rejected
	}
	snapshot := proto.Clone(approved).(*task.CreateTaskRequest)
	decode := func(unmarshal ttrpc.Unmarshaler) (Target, error) {
		request := new(task.CreateTaskRequest)
		if unmarshal == nil || unmarshal(request) != nil || !proto.Equal(request, snapshot) {
			return Target{}, rejected
		}
		return Target{ID: request.ID, Bundle: request.Bundle}, nil
	}
	hook, err := New(Target{ID: snapshot.ID, Bundle: snapshot.Bundle}, decode, prepare)
	if err == nil {
		hook.nativeApproved = true
	}
	return hook, err
}

// Same native profile at the original compiler and receiving hook. Program,
// image and current permission stay in the original Python handoff/factory.
func validateNativeRequest(approved *task.CreateTaskRequest) error {
	if approved == nil || approved.Options == nil || approved.Terminal || approved.Checkpoint != "" || approved.ParentCheckpoint != "" {
		return rejected
	}
	value := new(options.Options)
	if approved.Options.UnmarshalTo(value) != nil || value.SystemdCgroup ||
		!filepath.IsAbs(value.BinaryName) || filepath.Clean(value.BinaryName) != value.BinaryName || strings.ContainsRune(value.BinaryName, 0) ||
		!filepath.IsAbs(value.Root) || value.Root == "/" || filepath.Clean(value.Root) != value.Root || strings.ContainsRune(value.Root, 0) {
		return rejected
	}
	return nil
}
