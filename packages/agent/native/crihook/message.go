package crihook

import (
	"bytes"
	"context"
	"encoding/json"
	"net"
	"time"

	"golang.org/x/sys/unix"
)

func setControlDeadline(connection *net.UnixConn, ctx context.Context) error {
	deadline := time.Now().Add(5 * time.Second)
	if supplied, ok := ctx.Deadline(); ok && supplied.Before(deadline) {
		deadline = supplied
	}
	return connection.SetDeadline(deadline)
}

// Original source/OCI metadata can include several independent kernel/current
// and central checks. Its IO budget is not the native control/launch budget,
// an execution deadline or a lease extension. Caller cancellation still aborts
// the exchange; without a shorter caller deadline it is bounded by one minute.
func originalMetadataDeadline(ctx context.Context, now time.Time) time.Time {
	deadline := now.Add(time.Minute)
	if supplied, ok := ctx.Deadline(); ok && supplied.Before(deadline) {
		deadline = supplied
	}
	return deadline
}

// ExchangeOriginal is a single bounded metadata exchange on an ORIGINAL
// installer-connected peer. Current brackets I/O. No reconnect, grant, native
// cancellation or accounting. Owner MUST serialize exchanges on the connection.
func ExchangeOriginal(ctx context.Context, connection *net.UnixConn, query map[string]interface{}, limit int, current func() error) (map[string]interface{}, error) {
	if ctx == nil || ctx.Err() != nil || connection == nil || current == nil || limit <= 0 || limit > 65536 || current() != nil || ctx.Err() != nil {
		return nil, rejected
	}
	raw, err := canonical(query)
	if err != nil || len(raw) == 0 || len(raw) > limit || connection.SetDeadline(originalMetadataDeadline(ctx, time.Now())) != nil {
		return nil, rejected
	}
	stop := context.AfterFunc(ctx, func() { connection.SetDeadline(time.Now()) })
	defer stop()
	if n, err := connection.Write(raw); err != nil || n != len(raw) {
		return nil, rejected
	}
	response, err := receiveCanonical(connection, limit)
	if err != nil || ctx.Err() != nil || current() != nil || ctx.Err() != nil {
		return nil, rejected
	}
	return response, nil
}

// One bounded canonical record; all received rights closed with CLOEXEC even
// on truncation/rejection. Shared by original launch and control, not authority.
func receiveCanonical(connection *net.UnixConn, limit int) (map[string]interface{}, error) {
	buffer, ancillary := make([]byte, limit+1), make([]byte, unix.CmsgSpace(16*4))
	rawConn, err := connection.SyscallConn()
	if err != nil {
		return nil, rejected
	}
	var n, oob, flags int
	var receiveErr error
	err = rawConn.Read(func(fd uintptr) bool {
		n, oob, flags, _, receiveErr = unix.Recvmsg(int(fd), buffer, ancillary, unix.MSG_CMSG_CLOEXEC)
		return receiveErr != unix.EAGAIN && receiveErr != unix.EWOULDBLOCK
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
	if err != nil || receiveErr != nil || n == 0 || n > limit || oob != 0 || flags&(unix.MSG_TRUNC|unix.MSG_CTRUNC) != 0 {
		return nil, rejected
	}
	var response map[string]interface{}
	if json.Unmarshal(buffer[:n], &response) != nil {
		return nil, rejected
	}
	encoded, err := canonical(response)
	if err != nil || !bytes.Equal(encoded, buffer[:n]) {
		return nil, rejected
	}
	return response, nil
}
