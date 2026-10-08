package creatorport

import (
	"bufio"
	"context"
	"io"
	"net"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"sync"
	"testing"
	"time"

	"golang.org/x/sys/unix"
	"google.golang.org/grpc"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/grpc/health"
	healthpb "google.golang.org/grpc/health/grpc_health_v1"
)

// These exercise actual Linux pidfd/Unix peer syscalls as the local TEST user.
// No allocation, Root/native, OS deadline, cluster or settlement authority.
func own(t *testing.T) (*Credentials, int) {
	t.Helper()
	fd, err := unix.PidfdOpen(os.Getpid(), 0)
	if err != nil {
		t.Fatal(err)
	}
	c, err := FromInherited(fd)
	if err != nil {
		unix.Close(fd)
		t.Fatal(err)
	}
	t.Cleanup(func() { c.Close(); unix.Close(fd) })
	return c, fd
}

func TestPollObservationSignalInterruptionSameDescriptorBounded(t *testing.T) {
	for _, tc := range []struct {
		name              string
		interrupts, ready int
		err               error
		accept            bool
	}{
		{"uninterrupted", 0, 0, nil, true},
		{"one-signal", 1, 0, nil, true},
		{"seven-signals", 7, 0, nil, true},
		{"persistent-signals", 8, 0, nil, false},
		{"signal-then-dead", 1, 1, nil, false},
		{"signal-then-bad-fd", 1, 0, unix.EBADF, false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			calls := 0
			err := pollLive(123, func(fds []unix.PollFd, timeout int) (int, error) {
				calls++
				if len(fds) != 1 || fds[0].Fd != 123 || fds[0].Events != unix.POLLIN || timeout != 0 {
					t.Fatal("changed descriptor/observation")
				}
				if calls <= tc.interrupts {
					return 0, unix.EINTR
				}
				return tc.ready, tc.err
			})
			if (err == nil) != tc.accept || calls > 8 || calls != min(tc.interrupts+1, 8) {
				t.Fatal("wrong observation result/bound", err, calls)
			}
		})
	}
}

func listenerFor(t *testing.T) (*net.UnixListener, string) {
	t.Helper()
	path := filepath.Join(t.TempDir(), "original.sock")
	l, err := net.ListenUnix("unix", &net.UnixAddr{Name: path, Net: "unix"})
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { l.Close() })
	return l, path
}

func TestInheritedOwnershipAndClone(t *testing.T) {
	c, fd := own(t)
	if c.fd == fd {
		t.Fatal("borrowed original descriptor")
	}
	flags, err := unix.FcntlInt(uintptr(c.fd), unix.F_GETFD, 0)
	if err != nil || flags&unix.FD_CLOEXEC == 0 {
		t.Fatal("not CLOEXEC", err)
	}
	clone := c.Clone().(*Credentials)
	if clone != c || c.current() != nil {
		t.Fatal("recaptured custody")
	}
	if c.Close() != nil || c.Close() != nil || clone.current() != Rejected {
		t.Fatal("close/clone")
	}
	if _, err := livePID(fd); err != nil {
		t.Fatal("closed borrowed descriptor")
	}
}

func TestInvalidInheritedFD(t *testing.T) {
	r, w, err := os.Pipe()
	if err != nil {
		t.Fatal(err)
	}
	defer r.Close()
	defer w.Close()
	for _, fd := range []int{-1, 0, 1, 2, 1 << 31, int(r.Fd())} {
		c, err := FromInherited(fd)
		if c != nil || err != Rejected {
			t.Fatalf("accepted %d", fd)
		}
	}
	if _, err := w.Write([]byte("p")); err != nil {
		t.Fatal("closed foreign pipe")
	}
	var p [1]byte
	if _, err := r.Read(p[:]); err != nil {
		t.Fatal(err)
	}
}

func TestClosedEnvironmentGrammar(t *testing.T) {
	_, fd := own(t)
	for _, raw := range []string{"", "1", "0" + strconv.Itoa(fd), "+" + strconv.Itoa(fd), " " + strconv.Itoa(fd), "2147483648", "secret-not-printed"} {
		t.Setenv(Environment, raw)
		if c, err := FromEnvironment(); c != nil || err != Rejected {
			t.Fatal("accepted malformed launch input")
		}
	}
	t.Setenv(Environment, strconv.Itoa(fd))
	c, err := FromEnvironment()
	if err != nil {
		t.Fatal(err)
	}
	c.Close()
}

func TestOriginalPeerHandshakeAndRepeatedRPC(t *testing.T) {
	c, _ := own(t)
	l, path := listenerFor(t)
	guarded, err := c.Listener(l)
	if err != nil {
		t.Fatal(err)
	}
	server := grpc.NewServer(grpc.Creds(c), grpc.ChainUnaryInterceptor(Unary), grpc.ChainStreamInterceptor(Stream))
	healthpb.RegisterHealthServer(server, health.NewServer())
	done := make(chan error, 1)
	go func() { done <- server.Serve(guarded) }()
	defer func() { server.Stop(); <-done }()
	conn, err := grpc.NewClient("unix://"+path, grpc.WithTransportCredentials(insecure.NewCredentials()))
	if err != nil {
		t.Fatal(err)
	}
	defer conn.Close()
	client := healthpb.NewHealthClient(conn)
	watchCtx, watchCancel := context.WithTimeout(context.Background(), 3*time.Second)
	watch, err := client.Watch(watchCtx, &healthpb.HealthCheckRequest{})
	if err != nil {
		watchCancel()
		t.Fatal(err)
	}
	if _, err := watch.Recv(); err != nil {
		watchCancel()
		t.Fatal(err)
	}
	watchCancel()
	for i := 0; i < 8; i++ {
		ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
		_, err := client.Check(ctx, &healthpb.HealthCheckRequest{})
		cancel()
		if err != nil {
			t.Fatal(err)
		}
	}
	// Clone/closed custody may not make a buffered live transport current again.
	c.Close()
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()
	if _, err := client.Check(ctx, &healthpb.HealthCheckRequest{}); err == nil {
		t.Fatal("RPC after custody close")
	}
}

func TestSameUIDForeignProcessRejectedWithoutListenerLoss(t *testing.T) {
	c, _ := own(t)
	l, path := listenerFor(t)
	guarded, err := c.Listener(l)
	if err != nil {
		t.Fatal(err)
	}
	result := make(chan net.Conn, 1)
	go func() { conn, _ := guarded.Accept(); result <- conn }()
	child := exec.Command(os.Args[0], "-test.run=^TestPeerHelper$")
	child.Env = append(os.Environ(), "CREATOR_TEST_MODE=foreign", "CREATOR_TEST_SOCKET="+path)
	if raw, err := child.CombinedOutput(); err != nil {
		t.Fatalf("foreign helper: %s %v", raw, err)
	}
	conn, err := net.DialUnix("unix", nil, &net.UnixAddr{Name: path, Net: "unix"})
	if err != nil {
		t.Fatal(err)
	}
	defer conn.Close()
	select {
	case accepted := <-result:
		if accepted == nil {
			t.Fatal("foreign attempt terminated listener")
		}
		defer accepted.Close()
		held, ok := accepted.(*connection)
		if !ok {
			t.Fatal("unheld connection")
		}
		if pid, err := livePID(held.fd); err != nil || pid != os.Getpid() || held.current() != nil {
			t.Fatal("foreign connection substituted for original", err)
		}
	case <-time.After(3 * time.Second):
		t.Fatal("original peer blocked")
	}
}

func TestCreatorExitRetainsOriginalPidfdAndCannotRecapture(t *testing.T) {
	l, path := listenerFor(t)
	child := exec.Command(os.Args[0], "-test.run=^TestPeerHelper$")
	child.Env = append(os.Environ(), "CREATOR_TEST_MODE=original", "CREATOR_TEST_SOCKET="+path)
	stdin, err := child.StdinPipe()
	if err != nil {
		t.Fatal(err)
	}
	if err := child.Start(); err != nil {
		t.Fatal(err)
	}
	defer func() { stdin.Close(); child.Process.Kill(); child.Wait() }()
	fd, err := unix.PidfdOpen(child.Process.Pid, 0)
	if err != nil {
		t.Fatal(err)
	}
	defer unix.Close(fd)
	c, err := FromInherited(fd)
	if err != nil {
		t.Fatal(err)
	}
	defer c.Close()
	raw, err := l.Accept()
	if err != nil {
		t.Fatal(err)
	}
	conn, info, err := c.ServerHandshake(raw)
	if err != nil {
		t.Fatal(err)
	}
	defer conn.Close()
	var p [1]byte
	if _, err := io.ReadFull(conn, p[:]); err != nil || p[0] != 'x' {
		t.Fatal(err)
	}
	if info.AuthType() != "original-creator-pidfd" {
		t.Fatal("auth")
	}
	stdin.Close()
	if err := child.Wait(); err != nil {
		t.Fatal(err)
	}
	if c.current() != Rejected || info.(*auth).conn.current() != Rejected {
		t.Fatal("dead creator remains current")
	}
	if fresh, err := FromInherited(fd); fresh != nil || err != Rejected {
		t.Fatal("adopted dead original")
	}
	if _, err := conn.Write([]byte("no")); err != Rejected {
		t.Fatal("write after original exit", err)
	}
	if _, err := unix.FcntlInt(uintptr(fd), unix.F_GETFD, 0); err != nil {
		t.Fatal("borrowed original closed")
	}
}

func TestNonUnixAndUnauthenticatedDenied(t *testing.T) {
	c, _ := own(t)
	a, b := net.Pipe()
	defer b.Close()
	if conn, info, err := c.ServerHandshake(a); conn != nil || info != nil || err != Rejected {
		t.Fatal("non-unix")
	}
	for _, ctx := range []context.Context{nil, context.Background()} {
		if Current(ctx) != Rejected {
			t.Fatal("untrusted context")
		}
	}
	called := false
	_, err := Unary(context.Background(), nil, nil, func(context.Context, interface{}) (interface{}, error) { called = true; return nil, nil })
	if err != Rejected || called {
		t.Fatal("untrusted request reached handler")
	}
	if _, _, err := c.ClientHandshake(context.Background(), "", b); err != Rejected {
		t.Fatal("client fallback")
	}
	if c.OverrideServerName("other") != Rejected {
		t.Fatal("override")
	}
	tcp, err := net.Listen("tcp", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	defer tcp.Close()
	if guarded, err := c.Listener(tcp); guarded != nil || err != Rejected {
		t.Fatal("TCP")
	}
}

func TestRepeatedCustodyOwnFDsDoNotLeak(t *testing.T) {
	before, err := os.ReadDir("/proc/self/fd")
	if err != nil {
		t.Fatal(err)
	}
	for i := 0; i < 64; i++ {
		fd, err := unix.PidfdOpen(os.Getpid(), 0)
		if err != nil {
			t.Fatal(err)
		}
		c, err := FromInherited(fd)
		if err != nil {
			t.Fatal(err)
		}
		c.Close()
		unix.Close(fd)
	}
	after, err := os.ReadDir("/proc/self/fd")
	if err != nil || len(after) != len(before) {
		t.Fatal("descriptor leak", len(before), len(after), err)
	}
}

func TestConcurrentCurrentCloseCannotReuseFD(t *testing.T) {
	c, _ := own(t)
	var wg sync.WaitGroup
	for i := 0; i < 32; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for j := 0; j < 16; j++ {
				c.current()
			}
			c.Close()
		}()
	}
	wg.Wait()
	if c.current() != Rejected {
		t.Fatal("closed original current")
	}
}

type unauthenticatedStream struct{ grpc.ServerStream }

func (unauthenticatedStream) Context() context.Context { return context.Background() }

func TestUnauthenticatedStreamNeverCallsHandler(t *testing.T) {
	called := false
	err := Stream(nil, unauthenticatedStream{}, nil, func(interface{}, grpc.ServerStream) error { called = true; return nil })
	if err != Rejected || called {
		t.Fatal("unauthenticated stream reached handler")
	}
}

func TestConcurrentPeerClosePreservesCreatorFD(t *testing.T) {
	c, originalFD := own(t)
	l, path := listenerFor(t)
	result := make(chan net.Conn, 1)
	go func() { raw, _ := l.Accept(); result <- raw }()
	client, err := net.DialUnix("unix", nil, &net.UnixAddr{Name: path, Net: "unix"})
	if err != nil {
		t.Fatal(err)
	}
	defer client.Close()
	raw := <-result
	conn, _, err := c.ServerHandshake(raw)
	if err != nil {
		t.Fatal(err)
	}
	defer conn.Close()
	held := conn.(*connection)
	var wg sync.WaitGroup
	for i := 0; i < 32; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			for j := 0; j < 16; j++ {
				held.current()
			}
			held.Close()
		}()
	}
	wg.Wait()
	if held.current() != Rejected || c.current() != nil {
		t.Fatal("closed peer or foreign custody changed")
	}
	if _, err := livePID(originalFD); err != nil {
		t.Fatal("original creator FD lost", err)
	}
}

func TestPeerHelper(t *testing.T) {
	mode := os.Getenv("CREATOR_TEST_MODE")
	if mode == "" {
		return
	}
	conn, err := net.DialUnix("unix", nil, &net.UnixAddr{Name: os.Getenv("CREATOR_TEST_SOCKET"), Net: "unix"})
	if err != nil {
		t.Fatal(err)
	}
	defer conn.Close()
	if mode == "foreign" {
		conn.SetReadDeadline(time.Now().Add(3 * time.Second))
		var p [1]byte
		if _, err := conn.Read(p[:]); err == nil {
			t.Fatal("foreign process accepted")
		}
		return
	}
	if mode != "original" {
		t.Fatal("unknown test helper mode")
	}
	if _, err := conn.Write([]byte("x")); err != nil {
		t.Fatal(err)
	}
	bufio.NewReader(os.Stdin).ReadByte() // original child exits only when TEST owner releases pipe
}
