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
