package main

// Real local Unix/HTTP2/pidfd IO. Servers and domain selection are TEST ports,
// not node kubelet, containerd, native GPU, allocation/fence or settlement.
import (
	"bytes"
	"context"
	"fmt"
	"io"
	"net"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"sort"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"golang.org/x/net/http2"
	"golang.org/x/sys/unix"
	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/grpc/metadata"
	"google.golang.org/grpc/status"
	"google.golang.org/protobuf/types/known/wrapperspb"
)

type primaryFixture struct {
	relay  *originalPrimaryRelay
	client *grpc.ClientConn
	server *grpc.Server
	raw    *net.UnixConn
	file   *os.File
	pidfd  int
}

func primaryOriginalFile(raw *net.UnixConn) (*os.File, error) {
	control, err := raw.SyscallConn()
	if err != nil {
		return nil, err
	}
	fd := -1
	var duplicateError error
	if err = control.Control(func(sock uintptr) { fd, duplicateError = unix.FcntlInt(sock, unix.F_DUPFD_CLOEXEC, 3) }); err != nil {
		return nil, err
	}
	if duplicateError != nil {
		return nil, duplicateError
	}
	return os.NewFile(uintptr(fd), "TEST-original-primary-nonblocking"), nil
}

func primaryTestFixture(t *testing.T, handler grpc.StreamHandler) *primaryFixture {
	t.Helper()
	root := t.TempDir()
	path := filepath.Join(root, "n.sock")
	l, err := net.Listen("unix", path)
	if err != nil {
		t.Fatal(err)
	}
	server := grpc.NewServer(grpc.ForceServerCodec(primaryCodec{}), grpc.UnknownServiceHandler(handler), grpc.MaxRecvMsgSize(primaryMaximum), grpc.MaxSendMsgSize(primaryMaximum))
	go server.Serve(l)
	raw, err := net.DialUnix("unix", nil, &net.UnixAddr{Name: path, Net: "unix"})
	if err != nil {
		t.Fatal(err)
	}
	file, err := primaryOriginalFile(raw)
	if err != nil {
		t.Fatal(err)
	}
	pidfd, err := unix.PidfdOpen(os.Getpid(), 0) // Independently held TEST original.
	if err != nil {
		t.Fatal(err)
	}
	relay, err := newOriginalPrimaryRelay(int(file.Fd()), pidfd)
	if err != nil {
		t.Fatal(err)
	}
	flags, err := unix.FcntlInt(file.Fd(), unix.F_GETFL, 0)
	if err != nil || flags&unix.O_NONBLOCK == 0 {
		t.Fatal("borrowed flags changed", err)
	}
	proxyPath := filepath.Join(root, "p.sock")
	lp, err := net.Listen("unix", proxyPath)
	if err != nil {
		t.Fatal(err)
	}
	proxy := grpc.NewServer(grpc.ForceServerCodec(primaryCodec{}), grpc.MaxRecvMsgSize(primaryMaximum), grpc.MaxSendMsgSize(primaryMaximum), grpc.UnknownServiceHandler(func(_ interface{}, s grpc.ServerStream) error {
		method, _ := grpc.MethodFromServerStream(s)
		return relay.forward(s, method) // Explicit TEST primary-domain selection.
	}))
	go proxy.Serve(lp)
	client, err := grpc.NewClient("unix:"+proxyPath, grpc.WithTransportCredentials(insecure.NewCredentials()), grpc.WithDisableRetry(), grpc.WithNoProxy(), grpc.WithDefaultCallOptions(grpc.ForceCodec(primaryCodec{}), grpc.MaxCallRecvMsgSize(primaryMaximum), grpc.MaxCallSendMsgSize(primaryMaximum)))
	if err != nil {
		t.Fatal(err)
	}
	f := &primaryFixture{relay, client, server, raw, file, pidfd}
	t.Cleanup(func() {
		client.Close()
		proxy.Stop()
		lp.Close()
		relay.close()
		file.Close()
		raw.Close()
		// The product deliberately preserves these borrowed originals. THIS
		// fixture owns them: close before waiting for an idle server handshake.
		server.Stop()
		l.Close()
		unix.Close(pidfd)
	})
	return f
}

func allPrimaryMethods() []string {
	var methods []string
	for name := range primaryMethods {
		methods = append(methods, "/runtime.v1.RuntimeService/"+name)
	}
	for name := range primaryImageMethods {
		methods = append(methods, "/runtime.v1.ImageService/"+name)
	}
	sort.Strings(methods)
	return methods
}

func TestPrimarySurfaceEqualsEveryFrozenCRIMethod(t *testing.T) {
	raw, err := os.ReadFile("../../../../evidence/src/gpu_platform_evidence/proto/cri/api.proto")
	if err != nil {
		t.Fatal(err)
	}
	service := ""
	var expected []string
	for _, line := range strings.Split(string(raw), "\n") {
		if m := regexp.MustCompile(`^service (\w+) \{`).FindStringSubmatch(line); m != nil {
			service = m[1]
		}
		if m := regexp.MustCompile(`^\s+rpc (\w+)\(`).FindStringSubmatch(line); m != nil {
			method := "/runtime.v1." + service + "/" + m[1]
			expected = append(expected, method)
			streaming, ok := primaryMethod(method)
			if !ok || streaming != strings.Contains(line, "returns (stream ") {
				t.Fatal("wrong descriptor", method)
			}
		}
	}
	sort.Strings(expected)
	if len(expected) != 35 || fmt.Sprint(expected) != fmt.Sprint(allPrimaryMethods()) {
		t.Fatal("whole frozen surface missing")
	}
}

func TestPrimaryWholeSurfaceRawHeadersTrailersAndLargeMessages(t *testing.T) {
	var effects atomic.Int32
	f := primaryTestFixture(t, func(_ interface{}, s grpc.ServerStream) error {
		var raw []byte
		if err := s.RecvMsg(&raw); err != nil {
			return err
		}
		effects.Add(1)
		md, _ := metadata.FromIncomingContext(s.Context())
		if fmt.Sprint(md.Get("x-test-bin")) != fmt.Sprint([]string{"\x00\xff"}) {
			return status.Error(codes.Internal, "TEST metadata lost")
		}
		s.SendHeader(metadata.Pairs("x-original", "header"))
		s.SetTrailer(metadata.Pairs("x-original-tail-bin", "\x00\xff"))
		method, _ := grpc.MethodFromServerStream(s)
		streaming, _ := primaryMethod(method)
		count := 1
		if streaming {
			count = 3
		}
		for i := 0; i < count; i++ {
			if err := s.SendMsg(&raw); err != nil {
				return err
			}
		}
		return nil
	})
	for _, method := range allPrimaryMethods() {
		t.Run(method, func(t *testing.T) {
			ctx, cancel := context.WithTimeout(metadata.NewOutgoingContext(context.Background(), metadata.Pairs("x-test-bin", "\x00\xff")), 5*time.Second)
			defer cancel()
			streaming, _ := primaryMethod(method)
			s, err := f.client.NewStream(ctx, &grpc.StreamDesc{ServerStreams: streaming}, method)
			if err != nil {
				t.Fatal(err)
			}
			raw := bytes.Repeat([]byte{0xff, 0, 1, 0x80}, 20000) // > scoped 32 KiB; opaque TEST original bytes.
			if streaming {
				raw = []byte{}
			}
			if err = s.SendMsg(&raw); err != nil {
				t.Fatal(err)
			}
			if err = s.CloseSend(); err != nil {
				t.Fatal(err)
			}
			count := 1
			if streaming {
				count = 3
			}
			for i := 0; i < count; i++ {
				var response []byte
				if err = s.RecvMsg(&response); err != nil || !bytes.Equal(response, raw) {
					t.Fatal("raw changed", err)
				}
			}
			var extra []byte
			if err = s.RecvMsg(&extra); err != io.EOF {
				t.Fatal(err)
			}
			head, _ := s.Header()
			if fmt.Sprint(head.Get("x-original")) != "[header]" || fmt.Sprint(s.Trailer().Get("x-original-tail-bin")) != fmt.Sprint([]string{"\x00\xff"}) {
				t.Fatal("native metadata lost")
			}
		})
	}
	if effects.Load() != 35 {
		t.Fatal("dispatch repeated", effects.Load())
	}
}

func TestPrimaryNativeRefusalPreservedWithoutRetry(t *testing.T) {
	for _, code := range []codes.Code{codes.Unknown, codes.InvalidArgument, codes.PermissionDenied, codes.FailedPrecondition, codes.NotFound, codes.Unavailable} {
		t.Run(code.String(), func(t *testing.T) {
			var effects atomic.Int32
			f := primaryTestFixture(t, func(_ interface{}, s grpc.ServerStream) error {
				var raw []byte
				s.RecvMsg(&raw)
				effects.Add(1)
				s.SetTrailer(metadata.Pairs("x-original", "refused"))
				refusal, err := status.New(code, "TEST original outcome").WithDetails(wrapperspb.String("TEST original detail"))
				if err != nil {
					return err
				}
				return refusal.Err()
			})
			ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
			defer cancel()
			raw := []byte{}
			var response []byte
			var trailer metadata.MD
			err := f.client.Invoke(ctx, "/runtime.v1.RuntimeService/StartContainer", &raw, &response, grpc.Trailer(&trailer))
			if status.Code(err) != code || status.Convert(err).Message() != "TEST original outcome" || effects.Load() != 1 || fmt.Sprint(trailer.Get("x-original")) != "[refused]" {
				t.Fatal("changed original refusal or retry", err, effects.Load(), trailer)
			}
			if details := status.Convert(err).Details(); len(details) != 1 || details[0].(*wrapperspb.StringValue).Value != "TEST original detail" {
				t.Fatal("native status details lost", details)
			}
		})
	}
}

type primaryTestStream struct {
	ctx      context.Context
	received bool
}

func (s *primaryTestStream) Context() context.Context { return s.ctx }
func (s *primaryTestStream) RecvMsg(v interface{}) error {
	if s.received {
		return io.EOF
	}
	s.received = true
	*v.(*[]byte) = []byte{}
	return nil
}
func (*primaryTestStream) SendMsg(interface{}) error    { return nil }
func (*primaryTestStream) SetHeader(metadata.MD) error  { return nil }
func (*primaryTestStream) SendHeader(metadata.MD) error { return nil }
func (*primaryTestStream) SetTrailer(metadata.MD)       {}

func TestPrimaryRefusedHTTP2StreamNeverTransparentlyReplaysEmptyRequest(t *testing.T) {
	path := filepath.Join(t.TempDir(), "original.sock")
	l, err := net.Listen("unix", path)
	if err != nil {
		t.Fatal(err)
	}
	defer l.Close()
	var headers, effects atomic.Int32
	done := make(chan struct{})
	go func() {
		defer close(done)
		conn, e := l.Accept()
		if e != nil {
			return
		}
		defer conn.Close()
		preface := make([]byte, len(http2.ClientPreface))
		if _, e = io.ReadFull(conn, preface); e != nil || string(preface) != http2.ClientPreface {
			return
		}
		framer := http2.NewFramer(conn, conn)
		if framer.WriteSettings() != nil {
			return
		}
		for {
			frame, e := framer.ReadFrame()
			if e != nil {
				return
			}
			switch f := frame.(type) {
			case *http2.SettingsFrame:
				if !f.IsAck() {
					if framer.WriteSettingsAck() != nil {
						return
					}
				}
			case *http2.HeadersFrame:
				headers.Add(1)
			case *http2.DataFrame:
				effects.Add(1)
				if framer.WriteRSTStream(f.StreamID, http2.ErrCodeRefusedStream) != nil {
					return
				}
			}
		}
	}()
	raw, err := net.DialUnix("unix", nil, &net.UnixAddr{Name: path, Net: "unix"})
	if err != nil {
		t.Fatal(err)
	}
	defer raw.Close()
	file, err := primaryOriginalFile(raw)
	if err != nil {
		t.Fatal(err)
	}
	defer file.Close()
	pidfd, err := unix.PidfdOpen(os.Getpid(), 0)
	if err != nil {
		t.Fatal(err)
	}
	defer unix.Close(pidfd)
	p, err := newOriginalPrimaryRelay(int(file.Fd()), pidfd)
	if err != nil {
		t.Fatal(err)
	}
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	err = p.forward(&primaryTestStream{ctx: ctx}, "/runtime.v1.RuntimeService/StartContainer")
	if status.Code(err) != codes.Unavailable || effects.Load() != 1 || headers.Load() != 1 {
		t.Error("transparent native replay", err, effects.Load(), headers.Load())
	}
	p.close()
	file.Close()
	raw.Close()
	select {
	case <-done:
	case <-time.After(time.Second):
		t.Fatal("original TEST observation not drained")
	}
}

func TestPrimaryRejectsUnknownOrExtraUnaryBeforeNativeEffect(t *testing.T) {
	var effects atomic.Int32
	f := primaryTestFixture(t, func(_ interface{}, s grpc.ServerStream) error { effects.Add(1); return nil })
	for _, method := range []string{"/containerd.services.tasks.v1.Tasks/Create", "/runtime.v1.RuntimeService/Foreign", "/runtime.v1.ImageService/GetContainerEvents"} {
		ctx, cancel := context.WithTimeout(context.Background(), time.Second)
		raw := []byte{}
		var response []byte
		err := f.client.Invoke(ctx, method, &raw, &response)
		cancel()
		if status.Code(err) != codes.Unimplemented {
			t.Fatal(err)
		}
	}
	ctx, cancel := context.WithTimeout(context.Background(), time.Second)
	defer cancel()
	s, err := f.client.NewStream(ctx, &grpc.StreamDesc{ClientStreams: true}, "/runtime.v1.RuntimeService/RunPodSandbox")
	if err != nil {
		t.Fatal(err)
	}
	raw := []byte{1}
	s.SendMsg(&raw)
	s.SendMsg(&raw)
	s.CloseSend()
	var response []byte
	if err = s.RecvMsg(&response); status.Code(err) != codes.InvalidArgument || effects.Load() != 0 {
		t.Fatal("malformed request effected native", err, effects.Load())
	}
}

func TestPrimaryConcurrentCallsNotSerializedOrRepeated(t *testing.T) {
	var effects atomic.Int32
	gate := make(chan struct{})
	entered := make(chan struct{}, 32)
	f := primaryTestFixture(t, func(_ interface{}, s grpc.ServerStream) error {
		var raw []byte
		if err := s.RecvMsg(&raw); err != nil {
			return err
		}
		effects.Add(1)
		entered <- struct{}{}
		select {
		case <-gate:
		case <-s.Context().Done():
			return s.Context().Err()
		}
		return s.SendMsg(&raw)
	})
	var wg sync.WaitGroup
	for i := 0; i < 32; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
			defer cancel()
			raw := []byte{1}
			var response []byte
			if err := f.client.Invoke(ctx, "/runtime.v1.RuntimeService/Version", &raw, &response); err != nil {
				t.Error(err)
			}
		}()
	}
	for i := 0; i < 32; i++ {
		select {
		case <-entered:
		case <-time.After(4 * time.Second):
			close(gate)
			wg.Wait()
			t.Fatal("primary serialized")
		}
	}
	close(gate)
	wg.Wait()
	if effects.Load() != 32 {
		t.Fatal("effect repeated")
	}
}

func TestPrimaryCancelledAfterEffectNeverReissues(t *testing.T) {
	var effects atomic.Int32
	entered := make(chan struct{})
	finished := make(chan struct{})
	f := primaryTestFixture(t, func(_ interface{}, s grpc.ServerStream) error {
		var raw []byte
		s.RecvMsg(&raw)
		effects.Add(1)
		close(entered)
		<-s.Context().Done()
		close(finished)
		return s.Context().Err()
	})
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	done := make(chan error, 1)
	go func() {
		raw := []byte{}
		var response []byte
		done <- f.client.Invoke(ctx, "/runtime.v1.RuntimeService/RunPodSandbox", &raw, &response)
	}()
	select {
	case <-entered:
	case <-ctx.Done():
		t.Fatal("effect not observed")
	}
	cancel()
	if err := <-done; status.Code(err) != codes.Canceled {
		t.Fatal(err)
	}
	select {
	case <-finished:
	case <-time.After(time.Second):
		t.Fatal("native stream not cancelled")
	}
	if effects.Load() != 1 {
		t.Fatal("lost response repeated native effect")
	}
}

func TestPrimaryOriginalTransportLossAndCloseNeverReplaceBorrowedFDs(t *testing.T) {
	var effects atomic.Int32
	f := primaryTestFixture(t, func(_ interface{}, s grpc.ServerStream) error {
		var raw []byte
		s.RecvMsg(&raw)
		effects.Add(1)
		return s.SendMsg(&raw)
	})
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Second)
	defer cancel()
	raw := []byte{}
	var response []byte
	if err := f.client.Invoke(ctx, "/runtime.v1.RuntimeService/Version", &raw, &response); err != nil {
		t.Fatal(err)
	}
	f.server.Stop()
	ctx2, cancel2 := context.WithTimeout(context.Background(), 500*time.Millisecond)
	defer cancel2()
	if err := f.client.Invoke(ctx2, "/runtime.v1.RuntimeService/StartContainer", &raw, &response); err == nil {
		t.Fatal("reconnected lost original")
	}
	f.relay.close()
	f.relay.close()
	if effects.Load() != 1 || unix.PidfdSendSignal(f.pidfd, 0, nil, 0) != nil {
		t.Fatal("original effect replayed or pidfd closed")
	}
	if _, err := unix.GetsockoptInt(int(f.file.Fd()), unix.SOL_SOCKET, unix.SO_TYPE); err != nil {
		t.Fatal("borrowed socket closed", err)
	}
	if f.relay.current() == nil {
		t.Fatal("closed relay still current")
	}
}

func TestPrimaryRejectsWrongOriginalPeerAndSocketKinds(t *testing.T) {
	f := primaryTestFixture(t, func(_ interface{}, s grpc.ServerStream) error { return nil })
	child := exec.Command("/bin/sleep", "10")
	if err := child.Start(); err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { child.Process.Kill(); child.Wait() })
	other, err := unix.PidfdOpen(child.Process.Pid, 0)
	if err != nil {
		t.Fatal(err)
	}
	defer unix.Close(other)
	p, err := newOriginalPrimaryRelay(int(f.file.Fd()), other)
	if p != nil || err == nil {
		t.Fatal("wrong peer adopted")
	}
	sockets, err := unix.Socketpair(unix.AF_UNIX, unix.SOCK_SEQPACKET|unix.SOCK_CLOEXEC, 0)
	if err != nil {
		t.Fatal(err)
	}
	defer unix.Close(sockets[0])
	defer unix.Close(sockets[1])
	for _, pair := range [][2]int{{sockets[0], f.pidfd}, {int(f.file.Fd()), int(f.file.Fd())}, {0, f.pidfd}, {int(f.file.Fd()), other}} {
		if p, err := newOriginalPrimaryRelay(pair[0], pair[1]); p != nil || err == nil {
			t.Fatal("invalid inherited custody accepted")
		}
	}
	child.Process.Kill()
	child.Wait()
	if p, err := newOriginalPrimaryRelay(int(f.file.Fd()), other); p != nil || err == nil {
		t.Fatal("dead original adopted")
	}
	blocking, err := unix.Socketpair(unix.AF_UNIX, unix.SOCK_STREAM|unix.SOCK_CLOEXEC, 0)
	if err != nil {
		t.Fatal(err)
	}
	defer unix.Close(blocking[0])
	defer unix.Close(blocking[1])
	before, err := unix.FcntlInt(uintptr(blocking[0]), unix.F_GETFL, 0)
	if err != nil {
		t.Fatal(err)
	}
	if p, err := newOriginalPrimaryRelay(blocking[0], f.pidfd); p != nil || err == nil {
		t.Fatal("blocking original changed/adopted")
	}
	after, err := unix.FcntlInt(uintptr(blocking[0]), unix.F_GETFL, 0)
	if err != nil || after != before {
		t.Fatal("borrowed flags changed on refusal")
	}
}

func TestPrimaryCodecBoundaryAndDetachedBytes(t *testing.T) {
	codec := primaryCodec{}
	raw := []byte{1, 2}
	copy, err := codec.Marshal(&raw)
	if err != nil {
		t.Fatal(err)
	}
	copy[0] = 9
	if raw[0] != 1 {
		t.Fatal("shared raw")
	}
	var decoded []byte
	if err = codec.Unmarshal(raw, &decoded); err != nil {
		t.Fatal(err)
	}
	decoded[0] = 9
	if raw[0] != 1 {
		t.Fatal("shared decoded")
	}
	for _, size := range []int{primaryMaximum, primaryMaximum + 1} {
		raw := make([]byte, size)
		_, err := codec.Marshal(&raw)
		if (err == nil) != (size == primaryMaximum) {
			t.Fatal("wrong bound")
		}
	}
	if _, err = codec.Marshal(new(int)); err == nil {
		t.Fatal("wrong codec type")
	}
	if err = codec.Unmarshal(make([]byte, primaryMaximum+1), &decoded); err == nil {
		t.Fatal("oversize decoded")
	}
}
