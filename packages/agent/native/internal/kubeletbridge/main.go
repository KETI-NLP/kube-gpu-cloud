// An inherited-listener CRI ingress. Python retains the original execution.
// No enrollment, runtime factory, source, journal, native effect, or accounting.
package main

import (
	"bytes"
	"crypto/rand"
	"errors"
	"fmt"
	"io"
	"net"
	"os"
	"strconv"
	"sync"
	"time"

	"golang.org/x/sys/unix"
	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/encoding"
	"google.golang.org/grpc/status"
	"gpu-platform-runtime-native/creatorport"
)

const maximum = 32768
const header = 25

var magic = []byte("GPCRI1\x00\x00")
var unavailable = status.Error(codes.Unavailable, "RuntimeKubeletOutcomeUnavailable")

// These are sanitized refusal meanings from the retained original owner, NOT
// native outcomes or permission to free/retry/rebuild anything. Legacy 0/1 stay.
func outcomeError(outcome byte) error {
	switch outcome {
	case 0:
		return nil
	case 2:
		return status.Error(codes.InvalidArgument, "RuntimeKubeletRequestRejected")
	case 3:
		return status.Error(codes.FailedPrecondition, "RuntimeKubeletOriginalPreconditionRequired")
	case 4:
		return status.Error(codes.PermissionDenied, "RuntimeKubeletOwnedPermissionDenied")
	default:
		return unavailable
	}
}

func live(fd int) bool {
	for attempt := 0; attempt < 8; attempt++ {
		ready, err := unix.Poll([]unix.PollFd{{Fd: int32(fd), Events: unix.POLLIN}}, 0)
		if err == unix.EINTR {
			continue
		}
		return err == nil && ready == 0 && unix.PidfdSendSignal(fd, 0, nil, 0) == nil
	}
	return false
}

// Preserve the actual CRI protobuf bytes. Python validates complete approved
// requests, not just hashes or a partial image/member field projection.
type rawCodec struct{}

func (rawCodec) Name() string { return "proto" }
func (rawCodec) Marshal(v interface{}) ([]byte, error) {
	p, ok := v.(*[]byte)
	if !ok || p == nil || len(*p) > maximum {
		return nil, errors.New("RuntimeKubeletWireRejected")
	}
	return append([]byte(nil), (*p)...), nil
}
func (rawCodec) Unmarshal(raw []byte, v interface{}) error {
	p, ok := v.(*[]byte)
	if !ok || p == nil || len(raw) > maximum {
		return errors.New("RuntimeKubeletWireRejected")
	}
	*p = append([]byte(nil), raw...)
	return nil
}

type bridge struct {
	mu           sync.Mutex
	fd, parentFD int
	lost         bool
}

// EINTR before a seqpacket is received consumed no reply. Continue observing
// the SAME pending nonce/FD, never re-send the dispatched request. The original
// absolute observation deadline and an eight-attempt limit both stay bounded.
func observeReply(fd int, reply, oob []byte, recv func(int, []byte, []byte, int) (int, int, int, unix.Sockaddr, error)) (int, int, int, error) {
	deadline := time.Now().Add(70 * time.Second)
	for attempt := 0; attempt < 8; attempt++ {
		remaining := time.Until(deadline)
		if remaining <= 0 {
			return 0, 0, 0, unix.EAGAIN
		}
		timeout := unix.NsecToTimeval(remaining.Nanoseconds())
		if err := unix.SetsockoptTimeval(fd, unix.SOL_SOCKET, unix.SO_RCVTIMEO, &timeout); err != nil {
			return 0, 0, 0, err
		}
		n, count, flags, _, err := recv(fd, reply, oob, unix.MSG_CMSG_CLOEXEC)
		if err == unix.EINTR && n <= 0 && count == 0 {
			continue
		}
		return n, count, flags, err
	}
	return 0, 0, 0, unix.EINTR
}

func (b *bridge) handle(_ interface{}, stream grpc.ServerStream) error {
	method, ok := grpc.MethodFromServerStream(stream)
	var operation byte
	switch method {
	case "/runtime.v1.RuntimeService/RunPodSandbox":
		operation = 1
	case "/runtime.v1.RuntimeService/CreateContainer":
		operation = 2
	case "/runtime.v1.RuntimeService/StartContainer":
		operation = 3
	case "/runtime.v1.RuntimeService/Version":
		operation = 4
	case "/runtime.v1.RuntimeService/Status":
		operation = 5
	case "/runtime.v1.RuntimeService/PodSandboxStatus":
		operation = 6
	case "/runtime.v1.RuntimeService/ListPodSandbox":
		operation = 7
	case "/runtime.v1.RuntimeService/ContainerStatus":
		operation = 8
	case "/runtime.v1.RuntimeService/ListContainers":
		operation = 9
	case "/runtime.v1.ImageService/ImageStatus":
		operation = 10
	case "/runtime.v1.ImageService/ListImages":
		operation = 11
	case "/runtime.v1.RuntimeService/StopContainer":
		operation = 12
	case "/runtime.v1.RuntimeService/RemoveContainer":
		operation = 13
	case "/runtime.v1.RuntimeService/StopPodSandbox":
		operation = 14
	case "/runtime.v1.RuntimeService/RemovePodSandbox":
		operation = 15
	default:
		return status.Error(codes.Unimplemented, "RuntimeKubeletMethodUnavailable")
	}
	if !ok || creatorport.Current(stream.Context()) != nil {
		return unavailable
	}
	var raw, extra []byte
	if stream.RecvMsg(&raw) != nil {
		return unavailable
	}
	if err := stream.RecvMsg(&extra); err != io.EOF {
		if err == nil && stream.Context().Err() == nil && creatorport.Current(stream.Context()) == nil && live(b.parentFD) {
			return outcomeError(2) // Confirmed extra unary message; no Python dispatch.
		}
		return unavailable // A transport error is not a validated malformed request.
	}
	b.mu.Lock()
	defer b.mu.Unlock()
	if b.lost || stream.Context().Err() != nil || creatorport.Current(stream.Context()) != nil || !live(b.parentFD) {
		return unavailable
	}
	nonce := make([]byte, 16)
	if _, err := rand.Read(nonce); err != nil {
		return unavailable
	}
	request := append(append(append([]byte(nil), magic...), nonce...), operation)
	request = append(request, raw...)
	n, err := unix.SendmsgN(b.fd, request, nil, nil, 0)
	if err != nil || n != len(request) {
		b.lost = true // Unknown dispatch, not permission to retry/restart/free.
		return unavailable
	}
	reply := make([]byte, maximum+header+1)
	oob := make([]byte, 128)
	n, count, flags, err := observeReply(b.fd, reply, oob, unix.Recvmsg)
	if count > 0 {
		messages, _ := unix.ParseSocketControlMessage(oob[:count])
		for _, m := range messages {
			if m.Header.Level == unix.SOL_SOCKET && m.Header.Type == unix.SCM_RIGHTS {
				fds, _ := unix.ParseUnixRights(&m)
				for _, fd := range fds {
					unix.Close(fd)
				}
			}
		}
	}
	if err != nil || count != 0 || flags&(unix.MSG_TRUNC|unix.MSG_CTRUNC) != 0 || n < header || n > maximum+header || !bytes.Equal(reply[:8], magic) || !bytes.Equal(reply[8:24], nonce) || reply[24] > 4 || (reply[24] != 0 && n != header) {
		b.lost = true
		return unavailable
	}
	if stream.Context().Err() != nil || creatorport.Current(stream.Context()) != nil || !live(b.parentFD) {
		return unavailable
	}
	if err := outcomeError(reply[24]); err != nil {
		return err
	}
	response := reply[header:n]
	return stream.SendMsg(&response) // Client response loss never repeats dispatch.
}

func inherited(raw string) (int, error) {
	fd, err := strconv.Atoi(raw)
	if err != nil || strconv.Itoa(fd) != raw || fd <= 2 || int64(fd) > 1<<31-1 {
		return 0, errors.New("RuntimeKubeletInheritedFDRejected")
	}
	return fd, nil
}

// A connection already accepted by the installing host before gRPC was ready.
// Normal creator credentials are still checked at the transport boundary.
type startupListener struct {
	net.Listener
	mu    sync.Mutex
	first net.Conn
}

func (l *startupListener) take() net.Conn {
	l.mu.Lock()
	defer l.mu.Unlock()
	first := l.first
	l.first = nil
	return first
}

func (l *startupListener) Accept() (net.Conn, error) {
	if first := l.take(); first != nil {
		return first, nil
	}
	return l.Listener.Accept()
}

func (l *startupListener) Close() error {
	if first := l.take(); first != nil {
		first.Close()
	}
	return l.Listener.Close()
}

func retainStartupConnection(fd int, listener net.Listener, credentials *creatorport.Credentials) (net.Listener, error) {
	file := os.NewFile(uintptr(fd), "original-kubelet-startup-connection")
	defer file.Close()
	flags, err := unix.FcntlInt(uintptr(fd), unix.F_GETFL, 0)
	if err != nil || flags&unix.O_NONBLOCK == 0 {
		return nil, unavailable
	}
	conn, err := net.FileConn(file)
	if err != nil {
		return nil, unavailable
	}
	if conn.LocalAddr().Network() != "unix" || conn.LocalAddr().String() != listener.Addr().String() {
		conn.Close()
		return nil, unavailable
	}
	held, _, err := credentials.ServerHandshake(conn)
	if err != nil {
		return nil, unavailable
	}
	return &startupListener{Listener: listener, first: held}, nil
}

func run() error {
	whole := (len(os.Args) == 7 || len(os.Args) == 8) && os.Args[4] == "--whole-original"
	if len(os.Args) != 4 && !whole {
		return unavailable
	}
	fds := make([]int, 3)
	for i, raw := range os.Args[1:4] {
		fd, err := inherited(raw)
		if err != nil {
			return unavailable
		}
		fds[i] = fd
		for j := 0; j < i; j++ {
			if fds[j] == fd {
				return unavailable
			}
		}
	}
	// The installer passes the ORIGINAL kubelet pidfd before any client arrives.
	// Reuse the immutable exact-process credentials, not UID-root enrollment.
	credentials, err := creatorport.FromInherited(fds[0])
	if err != nil {
		return unavailable
	}
	defer credentials.Close()
	unix.Close(fds[0])
	fd := fds[1]
	domain, err := unix.GetsockoptInt(fd, unix.SOL_SOCKET, unix.SO_DOMAIN)
	if err != nil || domain != unix.AF_UNIX {
		return unavailable
	}
	kind, err := unix.GetsockoptInt(fd, unix.SOL_SOCKET, unix.SO_TYPE)
	if err != nil || kind != unix.SOCK_SEQPACKET {
		return unavailable
	}
	peer, err := unix.GetsockoptUcred(fd, unix.SOL_SOCKET, unix.SO_PEERCRED)
	if err != nil || int(peer.Pid) != os.Getppid() || peer.Uid != uint32(os.Geteuid()) || peer.Gid != uint32(os.Getegid()) {
		return unavailable
	}
	parentFD, err := unix.GetsockoptInt(fd, unix.SOL_SOCKET, 77)
	if err != nil || !live(parentFD) {
		return unavailable
	}
	defer unix.Close(parentFD)
	defer unix.Close(fd)
	// This bounds transport observation only, never the native execution deadline.
	timeout := unix.NsecToTimeval(70 * 1e9)
	if unix.SetsockoptTimeval(fd, unix.SOL_SOCKET, unix.SO_RCVTIMEO, &timeout) != nil || unix.SetsockoptTimeval(fd, unix.SOL_SOCKET, unix.SO_SNDTIMEO, &timeout) != nil {
		return unavailable
	}
	file := os.NewFile(uintptr(fds[2]), "original-kubelet-listener")
	listener, err := net.FileListener(file)
	file.Close()
	if err != nil {
		return unavailable
	}
	defer listener.Close()
	guarded, err := credentials.Listener(listener)
	if err != nil {
		return unavailable
	}
	b := &bridge{fd: fd, parentFD: parentFD}
	handler, codec, bound := grpc.StreamHandler(b.handle), encoding.Codec(rawCodec{}), maximum
	marker := "original-kubelet-ingress-started"
	if whole {
		inputs := make([]int, len(os.Args)-5)
		for i, raw := range os.Args[5:] {
			parsed, e := inherited(raw)
			if e != nil {
				return unavailable
			}
			for _, previous := range append(fds, inputs[:i]...) {
				if previous == parsed {
					return unavailable
				}
			}
			inputs[i] = parsed
		}
		primary, e := newOriginalPrimaryRelay(inputs[0], inputs[1])
		if e != nil {
			return unavailable
		}
		defer primary.close()
		// Inherited copies are this child only. The caller's originals survive.
		defer unix.Close(inputs[0])
		defer unix.Close(inputs[1])
		if len(inputs) == 3 {
			guarded, e = retainStartupConnection(inputs[2], guarded, credentials)
			if e != nil {
				return unavailable
			}
			defer guarded.Close()
		}
		router := &routedBridge{bridge: b, primary: primary}
		handler, codec, bound = router.handle, primaryCodec{}, primaryMaximum
		marker = "original-kubelet-whole-ingress-started"
	}
	server := grpc.NewServer(grpc.Creds(credentials), grpc.StreamInterceptor(creatorport.Stream), grpc.ForceServerCodec(codec), grpc.UnknownServiceHandler(handler), grpc.MaxRecvMsgSize(bound), grpc.MaxSendMsgSize(bound), grpc.MaxHeaderListSize(8192), grpc.MaxConcurrentStreams(16))
	defer server.Stop()
	if _, err = fmt.Fprintln(os.Stdout, marker); err != nil {
		return unavailable
	}
	return server.Serve(guarded)
}

func main() {
	if run() != nil {
		os.Exit(2)
	} // No inherited inputs, peers, raw or secrets printed.
}
