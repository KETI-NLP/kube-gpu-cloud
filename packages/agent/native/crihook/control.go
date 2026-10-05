package crihook

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"net"
	"sync"
	"time"

	"golang.org/x/sys/unix"
)

const ControlProfile = "gpu-platform-runtime-cri-precreate-control/v1"
const controlLimit = 4096

// OriginalControl takes exclusive ownership of an ORIGINAL manager-connected
// Unix seqpacket connection. It never dials/discovers/listens, enrolls a target,
// writes a receipt, or reconnects after uncertainty. Current MUST recheck the
// installation-held original peer/endpoint incarnation, not UID/PID discovery.
// ACKs describe lifetime only; BinaryName still uses the existing kernel caller,
// original factory/journal and central permission/allocation path.
type OriginalControl struct {
	connection      *net.UnixConn
	target          Target
	current         func() error
	mutex           sync.Mutex
	sequence        int
	attempt, closed bool
}

func NewOriginalControl(connection *net.UnixConn, target Target, current func() error) (*OriginalControl, error) {
	if connection == nil || current == nil {
		return nil, rejected
	}
	if _, err := New(target, NativeDecode, func(context.Context, Target) (Scope, error) { return nil, rejected }); err != nil {
		return nil, rejected
	}
	raw, err := connection.SyscallConn()
	if err != nil {
		return nil, rejected
	}
	typeOK := false
	err = raw.Control(func(fd uintptr) {
		kind, e := unix.GetsockoptInt(int(fd), unix.SOL_SOCKET, unix.SO_TYPE)
		typeOK = e == nil && kind == unix.SOCK_SEQPACKET
	})
	if err != nil || !typeOK || current() != nil {
		return nil, rejected
	}
	return &OriginalControl{connection: connection, target: target, current: current}, nil
}

func canonical(value interface{}) ([]byte, error) {
	var out bytes.Buffer
	encoder := json.NewEncoder(&out)
	encoder.SetEscapeHTML(false)
	if err := encoder.Encode(value); err != nil {
		return nil, rejected
	}
	return bytes.TrimSuffix(out.Bytes(), []byte{'\n'}), nil
}

func (c *OriginalControl) exchange(ctx context.Context, operation, state string) error {
	if ctx == nil || ctx.Err() != nil || c.closed || c.current == nil || c.connection == nil {
		return rejected
	}
	if c.current() != nil {
		return rejected
	}
	deadline := time.Now().Add(5 * time.Second)
	if supplied, ok := ctx.Deadline(); ok && supplied.Before(deadline) {
		deadline = supplied
	}
	if c.connection.SetDeadline(deadline) != nil {
		return rejected
	}
	query := map[string]interface{}{"profile": ControlProfile, "sequence": c.sequence, "operation": operation, "container_id": c.target.ID, "bundle": c.target.Bundle}
	raw, err := canonical(query)
	if err != nil || len(raw) > controlLimit {
		return rejected
	}
	n, err := c.connection.Write(raw)
	if err != nil || n != len(raw) {
		return rejected
	}
	sequence := c.sequence
	c.sequence++ // Never repeat a sent sequence after lost ACK.
	buffer, ancillary := make([]byte, controlLimit+1), make([]byte, unix.CmsgSpace(16*4))
	rawConn, rawErr := c.connection.SyscallConn()
	if rawErr != nil {
		return rejected
	}
	var oob, flags int
	rawErr = rawConn.Read(func(fd uintptr) bool {
		n, oob, flags, _, err = unix.Recvmsg(int(fd), buffer, ancillary, unix.MSG_CMSG_CLOEXEC)
		return err != unix.EAGAIN && err != unix.EWOULDBLOCK
	})
	if oob > 0 {
		messages, parseErr := unix.ParseSocketControlMessage(ancillary[:oob])
		if parseErr == nil {
			for _, message := range messages {
				fds, e := unix.ParseUnixRights(&message)
				if e == nil {
					for _, fd := range fds {
						unix.Close(fd)
					}
				}
			}
		}
	}
	if rawErr != nil || err != nil || n == 0 || n > controlLimit || oob != 0 || flags&(unix.MSG_TRUNC|unix.MSG_CTRUNC) != 0 {
		return rejected
	}
	var response map[string]interface{}
	if json.Unmarshal(buffer[:n], &response) != nil {
		return rejected
	}
	encoded, err := canonical(response)
	if err != nil || !bytes.Equal(encoded, buffer[:n]) || len(response) != 5 {
		return rejected
	}
	hash := sha256.Sum256(raw)
	if response["profile"] != ControlProfile || response["sequence"] != float64(sequence) || response["operation"] != operation || response["state"] != state || response["request_sha256"] != hex.EncodeToString(hash[:]) {
		return rejected
	}
	if ctx.Err() != nil || c.current() != nil {
		return rejected
	}
	return nil
}

func (c *OriginalControl) Prepare(ctx context.Context, target Target) (Scope, error) {
	c.mutex.Lock()
	defer c.mutex.Unlock()
	if c.closed || c.attempt || target != c.target {
		return nil, rejected
	}
	c.attempt = true
	if err := c.exchange(ctx, "prepare", "prepared"); err != nil {
		return c, rejected
	}
	return c, nil
}

func (c *OriginalControl) Check(ctx context.Context) error {
	c.mutex.Lock()
	defer c.mutex.Unlock()
	if !c.attempt || c.sequence < 1 || c.sequence > 2 {
		return rejected
	}
	return c.exchange(ctx, "check", "checked")
}

func (c *OriginalControl) Close() error {
	c.mutex.Lock()
	defer c.mutex.Unlock()
	if c.closed {
		return nil
	}
	defer func() { c.closed = true; c.connection.Close() }()
	if !c.attempt || c.sequence < 2 {
		return rejected
	}
	// Cleanup is allowed after the caller context expired. One bounded exchange,
	// no retry/cancellation/Unknown release. Python drains the original owner.
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	return c.exchange(ctx, "finish", "finished")
}
