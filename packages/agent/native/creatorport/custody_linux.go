// Package creatorport pins a private daemon's ingress to an independently
// inherited ORIGINAL creator pidfd. It grants no member/native/fence authority.
package creatorport

import (
	"context"
	"errors"
	"fmt"
	"io"
	"net"
	"os"
	"strconv"
	"strings"
	"sync"

	"golang.org/x/sys/unix"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials"
	"google.golang.org/grpc/peer"
)

var Rejected = errors.New("RuntimeOriginalCreatorRejected")

const Environment = "GPU_PLATFORM_ORIGINAL_CREATOR_PIDFD"

// Credentials owns only a CLOEXEC duplicate, never the installer's original FD.
// The environment is trusted launch input, not RPC input or an enrollment key.
type Credentials struct {
	mu       sync.Mutex
	fd, pid  int
	uid, gid uint32
}

func FromEnvironment() (*Credentials, error) {
	raw := os.Getenv(Environment)
	fd, err := strconv.Atoi(raw)
	if err != nil || strconv.Itoa(fd) != raw {
		return nil, Rejected
	}
	return FromInherited(fd)
}

func FromInherited(fd int) (*Credentials, error) {
	if fd <= 2 || int64(fd) > 1<<31-1 {
		return nil, Rejected
	}
	owned, err := unix.FcntlInt(uintptr(fd), unix.F_DUPFD_CLOEXEC, 3)
	if err != nil {
		return nil, Rejected
	}
	pid, err := livePID(owned)
	if err != nil {
		unix.Close(owned)
		return nil, Rejected
	}
	return &Credentials{fd: owned, pid: pid, uid: uint32(os.Geteuid()), gid: uint32(os.Getegid())}, nil
}

// A signal (including Go's SIGURG preemption) interrupts Linux ppoll even
// with a zero timeout. Retry ONLY this side-effect-free observation, on the
// SAME descriptor. Never retry native requests or interpret interruption as
// process death. Persistent interruption still fails closed, bounded at eight.
func pollLive(fd int, poll func([]unix.PollFd, int) (int, error)) error {
	for attempt := 0; attempt < 8; attempt++ {
		ready, err := poll([]unix.PollFd{{Fd: int32(fd), Events: unix.POLLIN}}, 0)
		if err == unix.EINTR {
			continue
		}
		if err != nil || ready != 0 {
			return Rejected
		}
		return nil
	}
	return Rejected
}

func livePID(fd int) (int, error) {
	if fd < 0 {
		return 0, Rejected
	}
	if pollLive(fd, unix.Poll) != nil {
		return 0, Rejected
	}
	f, err := os.Open(fmt.Sprintf("/proc/self/fdinfo/%d", fd))
	if err != nil {
		return 0, Rejected
	}
	raw, err := io.ReadAll(io.LimitReader(f, 4097))
	f.Close()
	if err != nil || len(raw) == 0 || len(raw) > 4096 {
		return 0, Rejected
	}
	pid, count := 0, 0
	for _, line := range strings.Split(string(raw), "\n") {
		if strings.HasPrefix(line, "Pid:") {
			count++
			pid, err = strconv.Atoi(strings.TrimSpace(strings.TrimPrefix(line, "Pid:")))
			if err != nil {
				return 0, Rejected
			}
		}
	}
	if count != 1 || pid <= 0 {
		return 0, Rejected
	}
	// Signal 0 checks typed/live pidfd access; it sends no signal to the creator.
	if unix.PidfdSendSignal(fd, 0, nil, 0) != nil {
		return 0, Rejected
	}
	return pid, nil
}

func (c *Credentials) current() error {
	if c == nil {
		return Rejected
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	pid, err := livePID(c.fd)
	if err != nil || pid != c.pid {
		return Rejected
	}
	return nil
}

func (c *Credentials) Close() error {
	if c == nil {
		return nil
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	if c.fd < 0 {
		return nil
	}
	fd := c.fd
	c.fd = -1
	return unix.Close(fd)
}

type connection struct {
	net.Conn
	owner *Credentials
	mu    sync.Mutex
	fd    int
}

func (c *connection) current() error {
	c.mu.Lock()
	defer c.mu.Unlock()
	if c.owner.current() != nil {
		return Rejected
	}
	pid, err := livePID(c.fd)
	if err != nil || pid != c.owner.pid {
		return Rejected
	}
	return nil
}

func (c *connection) Read(p []byte) (int, error) {
	if c.current() != nil {
		return 0, Rejected
	}
	n, err := c.Conn.Read(p)
	if c.current() != nil {
		return 0, Rejected
	}
	return n, err
}
func (c *connection) Write(p []byte) (int, error) {
	if c.current() != nil {
		return 0, Rejected
	}
	return c.Conn.Write(p)
}
func (c *connection) Close() error {
	c.mu.Lock()
	if c.fd >= 0 {
		unix.Close(c.fd)
		c.fd = -1
	}
	c.mu.Unlock()
	return c.Conn.Close()
}

func (c *Credentials) pin(raw net.Conn) (*connection, error) {
	if held, ok := raw.(*connection); ok {
		if held.owner != c || held.current() != nil {
			return nil, Rejected
		}
		return held, nil
	}
	u, ok := raw.(*net.UnixConn)
	if !ok || c.current() != nil {
		return nil, Rejected
	}
	sys, err := u.SyscallConn()
	if err != nil {
		return nil, Rejected
	}
	fd := -1
	err = sys.Control(func(sock uintptr) {
		cred, e := unix.GetsockoptUcred(int(sock), unix.SOL_SOCKET, unix.SO_PEERCRED)
		if e != nil || int(cred.Pid) != c.pid || cred.Uid != c.uid || cred.Gid != c.gid {
			return
		}
		fd, e = unix.GetsockoptInt(int(sock), unix.SOL_SOCKET, 77) // SO_PEERPIDFD, no numeric reopen fallback
		if e != nil {
			fd = -1
			return
		}
		unix.CloseOnExec(fd)
	})
	if err != nil || fd < 0 {
		if fd >= 0 {
			unix.Close(fd)
		}
		return nil, Rejected
	}
	conn := &connection{Conn: raw, owner: c, fd: fd}
	if conn.current() != nil {
		unix.Close(fd)
		return nil, Rejected
	}
	return conn, nil
}

type auth struct{ conn *connection }

func (*auth) AuthType() string { return "original-creator-pidfd" }

func (c *Credentials) ServerHandshake(raw net.Conn) (net.Conn, credentials.AuthInfo, error) {
	conn, err := c.pin(raw)
	if err != nil {
		raw.Close()
		return nil, nil, Rejected
	}
	return conn, &auth{conn}, nil
}

// ClientConnection guards an ALREADY connected original Unix socket against
// the SAME independently inherited process. It never dials, discovers or
// grants application/native authority. The caller owns raw, including on error.
// Rechecking an existing held connection neither duplicates nor recaptures it.
func (c *Credentials) ClientConnection(raw net.Conn) (net.Conn, error) {
	return c.pin(raw)
}

func (*Credentials) ClientHandshake(context.Context, string, net.Conn) (net.Conn, credentials.AuthInfo, error) {
	return nil, nil, Rejected
}
func (*Credentials) Info() credentials.ProtocolInfo {
	return credentials.ProtocolInfo{SecurityProtocol: "original-creator-pidfd"}
}
func (c *Credentials) Clone() credentials.TransportCredentials { return c } // same custody, no recapture
func (*Credentials) OverrideServerName(string) error           { return Rejected }

func Current(ctx context.Context) error {
	if ctx == nil {
		return Rejected
	}
	p, ok := peer.FromContext(ctx)
	if !ok {
		return Rejected
	}
	a, ok := p.AuthInfo.(*auth)
	if !ok || a == nil || a.conn == nil {
		return Rejected
	}
	return a.conn.current()
}

func Unary(ctx context.Context, req interface{}, _ *grpc.UnaryServerInfo, next grpc.UnaryHandler) (interface{}, error) {
	if Current(ctx) != nil {
		return nil, Rejected
	}
	return next(ctx, req)
}
func Stream(srv interface{}, stream grpc.ServerStream, _ *grpc.StreamServerInfo, next grpc.StreamHandler) error {
	if Current(stream.Context()) != nil {
		return Rejected
	}
	return next(srv, stream)
}

type listener struct {
	net.Listener
	owner *Credentials
}

func (l *listener) Accept() (net.Conn, error) {
	for {
		if l.owner.current() != nil {
			return nil, Rejected
		}
		raw, err := l.Listener.Accept()
		if err != nil {
			return nil, err
		}
		conn, err := l.owner.pin(raw)
		if err == nil {
			return conn, nil
		}
		raw.Close() // foreign peers do not terminate the original listener
	}
}
func (c *Credentials) Listener(raw net.Listener) (net.Listener, error) {
	if _, ok := raw.(*net.UnixListener); !ok || c.current() != nil {
		return nil, Rejected
	}
	return &listener{raw, c}, nil
}
