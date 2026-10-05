package crihook

import (
	"context"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"net"

	"github.com/containerd/containerd/api/runtime/task/v3"
	"google.golang.org/protobuf/proto"
)

const LaunchProfile = "gpu-platform-runtime-cri-original-launch/v1"
const launchLimit = 65536

// LoadOriginalLaunch takes the ORIGINAL installer-connected connection. No
// dialing, new listener, registration, request adoption or positive provider.
// The Python original creator separately enrolled complete approved protobuf
// bytes before this CID-only lookup. Current is the same mandatory original
// held-peer/endpoint check. Metadata response is NOT allocation/fence authority.
// Connection ownership transfers even on failure; no reconnect after loss.
func LoadOriginalLaunch(ctx context.Context, connection *net.UnixConn, target Target, current func() error) (*Hook, *OriginalControl, error) {
	owner, err := NewOriginalControl(connection, target, current)
	if err != nil {
		if connection != nil {
			connection.Close()
		}
		return nil, nil, rejected
	}
	failed := true
	defer func() {
		if failed {
			connection.Close()
		}
	}()
	if ctx == nil || ctx.Err() != nil || current() != nil {
		return nil, nil, rejected
	}
	if err := setControlDeadline(connection, ctx); err != nil {
		return nil, nil, rejected
	}
	query := map[string]interface{}{"profile": LaunchProfile, "container_id": target.ID}
	raw, err := canonical(query)
	if err != nil {
		return nil, nil, rejected
	}
	n, err := connection.Write(raw)
	if err != nil || n != len(raw) {
		return nil, nil, rejected
	}
	response, err := receiveCanonical(connection, launchLimit)
	if err != nil || len(response) != 5 || response["origin"] != "retained-group" {
		return nil, nil, rejected
	}
	hash := sha256.Sum256(raw)
	if response["profile"] != LaunchProfile || response["container_id"] != target.ID || response["request_sha256"] != hex.EncodeToString(hash[:]) {
		return nil, nil, rejected
	}
	encoded, ok := response["approved_create"].(string)
	if !ok || len(encoded) > 43692 {
		return nil, nil, rejected
	}
	wire, err := base64.StdEncoding.Strict().DecodeString(encoded)
	if err != nil || len(wire) == 0 || len(wire) > 32768 || base64.StdEncoding.EncodeToString(wire) != encoded {
		return nil, nil, rejected
	}
	approved := new(task.CreateTaskRequest)
	if proto.Unmarshal(wire, approved) != nil || approved.ID != target.ID || approved.Bundle != target.Bundle {
		return nil, nil, rejected
	}
	hook, err := NewNative(approved, owner.Prepare)
	if err != nil || ctx.Err() != nil || current() != nil {
		return nil, nil, rejected
	}
	failed = false
	return hook, owner, nil
}
