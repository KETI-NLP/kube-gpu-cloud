package installed

import (
	"context"
	"fmt"
	"io"
	"net"
	"os"
	"strconv"
	"strings"
	"sync"
	"time"

	"golang.org/x/sys/unix"
	"gpu-platform-runtime-native/crihook"
)

type heldPeer struct {
	mutex  sync.Mutex
	fd     int
	record *retainedRecord
}

func (p *heldPeer) close() {
	p.mutex.Lock()
	defer p.mutex.Unlock()
	if p.fd >= 0 {
		unix.Close(p.fd)
		p.fd = -1
	}
}

func bounded(path string, limit int64) ([]byte, error) {
	f, err := os.Open(path)
	if err != nil {
		return nil, rejected
	}
	defer f.Close()
	raw, err := io.ReadAll(io.LimitReader(f, limit+1))
	if err != nil || len(raw) == 0 || int64(len(raw)) > limit {
		return nil, rejected
	}
	return raw, nil
}

// pollPIDFDReadiness only observes a held descriptor; it never establishes
// peer identity, reconnects, or grants execution/physical-release authority.
// Retry only the side-effect-free zero-timeout syscall after EINTR, at most
// three attempts. Persistent interruption and every other result remain errors
// or readiness for the caller's unchanged fail-closed current checks.
func pollPIDFDReadiness(fds []unix.PollFd, poll func([]unix.PollFd, int) (int, error)) (int, error) {
	ready, err := poll(fds, 0)
	for attempt := 1; err == unix.EINTR && attempt < 3; attempt++ {
		ready, err = poll(fds, 0)
	}
	return ready, err
}

func (p *heldPeer) kernelCurrent() error {
	if p.fd < 0 {
		return rejected
	}
	ready, err := pollPIDFDReadiness([]unix.PollFd{{Fd: int32(p.fd), Events: unix.POLLIN}}, unix.Poll)
	if err != nil || ready != 0 {
		return rejected
	}
	raw, err := bounded(fmt.Sprintf("/proc/self/fdinfo/%d", p.fd), 4096)
	if err != nil {
		return rejected
	}
	found := false
	for _, line := range strings.Split(string(raw), "\n") {
		if strings.HasPrefix(line, "Pid:") {
			value, e := strconv.Atoi(strings.TrimSpace(strings.TrimPrefix(line, "Pid:")))
			found = e == nil && value == p.record.PeerPID
		}
	}
	if !found {
		return rejected
	}
	return nil
}

func ticks(pid int) (uint64, error) {
	raw, err := bounded(fmt.Sprintf("/proc/%d/stat", pid), 8192)
	if err != nil {
		return 0, rejected
	}
	end := strings.LastIndex(string(raw), ") ")
	if end < 0 {
		return 0, rejected
	}
	fields := strings.Fields(string(raw[end+2:]))
	if len(fields) < 20 || strings.ContainsAny(fields[0], "ZX") {
		return 0, rejected
	}
	value, err := strconv.ParseUint(fields[19], 10, 64)
	if err != nil {
		return 0, rejected
	}
	return value, nil
}

func (p *heldPeer) current() error {
	p.mutex.Lock()
	defer p.mutex.Unlock()
	r := p.record
	if p.kernelCurrent() != nil || r.current() != nil {
		return rejected
	}
	boot, err := bounded("/proc/sys/kernel/random/boot_id", 64)
	if err != nil || strings.TrimSpace(string(boot)) != r.PeerBootID {
		return rejected
	}
	start, err := ticks(r.PeerPID)
	if err != nil || start != r.PeerStartTicks {
		return rejected
	}
	status, err := bounded(fmt.Sprintf("/proc/%d/status", r.PeerPID), 65536)
	if err != nil {
		return rejected
	}
	matched := 0
	for _, line := range strings.Split(string(status), "\n") {
		fields := strings.Fields(line)
		if len(fields) == 0 {
			continue
		}
		if fields[0] == "Uid:" || fields[0] == "Gid:" {
			if len(fields) != 5 {
				return rejected
			}
			expected := os.Geteuid()
			if fields[0] == "Gid:" {
				expected = os.Getegid()
			}
			for _, f := range fields[1:] {
				value, e := strconv.Atoi(f)
				if e != nil || value != expected {
					return rejected
				}
			}
			matched++
		}
	}
	if matched != 2 {
		return rejected
	}
	for i, name := range []string{"mnt", "pid", "user"} {
		var s unix.Stat_t
		if unix.Stat(fmt.Sprintf("/proc/%d/ns/%s", r.PeerPID, name), &s) != nil || pin(&s) != r.PeerNamespaces[i] {
			return rejected
		}
	}
	// /proc/PID/exe is the intentional kernel magic link; the held pidfd guards
	// its incarnation. Other installation paths NEVER follow symlinks.
	f, err := os.Open(fmt.Sprintf("/proc/%d/exe", r.PeerPID))
	if err != nil {
		return rejected
	}
	defer f.Close()
	var before, after unix.Stat_t
	if unix.Fstat(int(f.Fd()), &before) != nil || before.Mode&unix.S_IFMT != unix.S_IFREG || before.Nlink != 1 || before.Size <= 0 || before.Size > 64<<20 || before.Mode&06022 != 0 || before.Mode&0111 == 0 || (before.Uid != 0 && int(before.Uid) != os.Geteuid()) {
		return rejected
	}
	raw, err := io.ReadAll(io.LimitReader(f, (64<<20)+1))
	if err != nil || int64(len(raw)) != before.Size || len(raw) < 4 || string(raw[:4]) != "\x7fELF" || digest(raw) != r.PeerExecutableSHA256 || unix.Fstat(int(f.Fd()), &after) != nil || identity(&before) != identity(&after) {
		return rejected
	}
	end, err := ticks(r.PeerPID)
	if err != nil || end != start || p.kernelCurrent() != nil || r.current() != nil {
		return rejected
	}
	return nil
}

type member struct {
	owner *crihook.OriginalControl
	peer  *heldPeer
}

// Client owns connections/pidfds only. Close on original shim shutdown stops
// control admission; it NEVER releases an allocation, Unknown, Credit or slot.
type Client struct {
	root, namespace string
	mutex           sync.Mutex
	closed          bool
	members         []member
}

func New(root, namespace string) (*Client, error) {
	if !absolute(root) || !namespacePattern.MatchString(namespace) {
		return nil, rejected
	}
	return &Client{root: root, namespace: namespace}, nil // NO startup Connect/discovery.
}

func (c *Client) Close() error {
	c.mutex.Lock()
	defer c.mutex.Unlock()
	c.closed = true
	for _, m := range c.members {
		m.owner.Close()
		m.peer.close()
	}
	c.members = nil
	return nil
}

func connect(ctx context.Context, r *retainedRecord) (*net.UnixConn, *heldPeer, error) {
	if r.current() != nil {
		return nil, nil, rejected
	}
	ctx, cancel := context.WithTimeout(ctx, 5*time.Second)
	defer cancel()
	d := net.Dialer{}
	channel, err := d.DialContext(ctx, "unixpacket", r.Endpoint)
	if err != nil {
		return nil, nil, rejected
	}
	conn, ok := channel.(*net.UnixConn)
	if !ok {
		channel.Close()
		return nil, nil, rejected
	}
	failed := true
	p := &heldPeer{fd: -1, record: r}
	defer func() {
		if failed {
			conn.Close()
			p.close()
		}
	}()
	sys, err := conn.SyscallConn()
	if err != nil {
		return nil, nil, rejected
	}
	var check error
	err = sys.Control(func(fd uintptr) {
		cred, e := unix.GetsockoptUcred(int(fd), unix.SOL_SOCKET, unix.SO_PEERCRED)
		if e != nil || int(cred.Pid) != r.PeerPID || int(cred.Uid) != os.Geteuid() || int(cred.Gid) != os.Getegid() {
			check = rejected
			return
		}
		// No pidfd_open(number), UID-only proof, or unsupported-kernel fallback.
		p.fd, e = unix.GetsockoptInt(int(fd), unix.SOL_SOCKET, 77) // SO_PEERPIDFD
		if e != nil || p.fd < 0 {
			check = rejected
			return
		}
		unix.CloseOnExec(p.fd)
	})
	if err != nil || check != nil || p.current() != nil {
		return nil, nil, rejected
	}
	failed = false
	return conn, p, nil
}

func (c *Client) Resolve(ctx context.Context, id string) (*crihook.Hook, error) {
	if c == nil || ctx == nil || ctx.Err() != nil {
		return nil, rejected
	}
	c.mutex.Lock()
	closed := c.closed
	c.mutex.Unlock()
	if closed {
		return nil, rejected
	}
	r, err := load(c.root, c.namespace, id)
	if err != nil {
		return nil, rejected
	}
	conn, p, err := connect(ctx, r)
	if err != nil {
		return nil, rejected
	}
	hook, owner, err := crihook.LoadOriginalLaunch(ctx, conn, crihook.Target{ID: id, Bundle: r.Bundle}, p.current)
	if err != nil {
		p.close()
		return nil, rejected
	}
	c.mutex.Lock()
	defer c.mutex.Unlock()
	if c.closed || ctx.Err() != nil {
		owner.Close()
		p.close()
		return nil, rejected
	}
	c.members = append(c.members, member{owner, p})
	return hook, nil
}
