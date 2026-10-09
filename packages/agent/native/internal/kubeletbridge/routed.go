package main

// Whole-request selection by the SAME retained Python owner. This only carries
// bytes/route/refusal; primary IO still uses original fd/pidfd custody, and
// scoped IO still uses original Python dispatch. No default/fallback/journal.
import (
	"bytes"
	"context"
	"crypto/rand"
	"encoding/binary"
	"io"
	"sort"
	"time"

	"golang.org/x/sys/unix"
	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/metadata"
	"google.golang.org/grpc/status"
	"gpu-platform-runtime-native/creatorport"
)

const packetHeader = 33
const packetChunk = 16384
const routePrimary = 5
const routeMerge = 6
const routePrimaryReply = 7
const routePrimaryAbort = 8
const routeComposed = 9

var packetMagic = []byte("GPCRID05")
var commonMethods = map[string]bool{
	"/runtime.v1.RuntimeService/ListPodSandbox":        true,
	"/runtime.v1.RuntimeService/ListContainers":        true,
	"/runtime.v1.RuntimeService/Status":                true,
	"/runtime.v1.RuntimeService/ListContainerStats":    true,
	"/runtime.v1.RuntimeService/ListPodSandboxStats":   true,
	"/runtime.v1.RuntimeService/ListMetricDescriptors": true,
	"/runtime.v1.RuntimeService/ListPodSandboxMetrics": true,
	"/runtime.v1.ImageService/ListImages":              true,
	"/runtime.v1.ImageService/ImageStatus":             true,
}
var routedMethods = func() []string {
	var result []string
	for name := range primaryMethods {
		result = append(result, "/runtime.v1.RuntimeService/"+name)
	}
	for name := range primaryImageMethods {
		result = append(result, "/runtime.v1.ImageService/"+name)
	}
	sort.Strings(result)
	return result
}()

func packet(nonce []byte, code byte, total, offset int, raw []byte) ([]byte, error) {
	want := min(packetChunk, total-offset)
	if len(nonce) != 16 || offset < 0 || total < offset || total > primaryMaximum || (total != 0 && offset == total) || len(raw) != want {
		return nil, unavailable
	}
	result := make([]byte, packetHeader, packetHeader+len(raw))
	copy(result, packetMagic)
	copy(result[8:24], nonce)
	result[24] = code
	binary.BigEndian.PutUint32(result[25:29], uint32(total))
	binary.BigEndian.PutUint32(result[29:33], uint32(offset))
	return append(result, raw...), nil
}

func packetTimeout(fd, option int, deadline time.Time) error {
	remaining := time.Until(deadline)
	if remaining <= 0 {
		return unavailable
	}
	timeout := unix.NsecToTimeval(remaining.Nanoseconds())
	return unix.SetsockoptTimeval(fd, unix.SOL_SOCKET, option, &timeout)
}

func packetSend(fd int, nonce []byte, code byte, raw []byte, deadline time.Time) error {
	if len(raw) > primaryMaximum {
		return unavailable
	}
	for offset := 0; offset < max(1, len(raw)); offset += packetChunk {
		p, err := packet(nonce, code, len(raw), offset, raw[offset:min(offset+packetChunk, len(raw))])
		if err != nil || packetTimeout(fd, unix.SO_SNDTIMEO, deadline) != nil {
			return unavailable
		}
		n, err := unix.SendmsgN(fd, p, nil, nil, 0)
		if err != nil || n != len(p) {
			return unavailable // No resend of an uncertain fragment.
		}
	}
	return nil
}

func packetReceive(fd int, nonce []byte, deadline time.Time, limit int) (byte, []byte, error) {
	var result []byte
	var total uint32
	var code byte
	for {
		raw := make([]byte, packetHeader+packetChunk+1)
		oob := make([]byte, 128)
		var n, count, flags int
		var err error
		for attempt := 0; attempt < 8; attempt++ {
			if packetTimeout(fd, unix.SO_RCVTIMEO, deadline) != nil {
				return 0, nil, unavailable
			}
			n, count, flags, _, err = unix.Recvmsg(fd, raw, oob, unix.MSG_CMSG_CLOEXEC)
			if err != unix.EINTR || n > 0 || count > 0 {
				break // Interrupted observation alone never resends a request.
			}
		}
		if count > 0 {
			messages, _ := unix.ParseSocketControlMessage(oob[:count])
			for _, m := range messages {
				if m.Header.Level == unix.SOL_SOCKET && m.Header.Type == unix.SCM_RIGHTS {
					fds, _ := unix.ParseUnixRights(&m)
					for _, received := range fds {
						unix.Close(received)
					}
				}
			}
		}
		if err != nil || count != 0 || flags&(unix.MSG_TRUNC|unix.MSG_CTRUNC) != 0 || n < packetHeader || n > packetHeader+packetChunk || !bytes.Equal(raw[:8], packetMagic) || !bytes.Equal(raw[8:24], nonce) {
			return 0, nil, unavailable
		}
		size := binary.BigEndian.Uint32(raw[25:29])
		offset := binary.BigEndian.Uint32(raw[29:33])
		if size > uint32(limit) || offset != uint32(len(result)) || offset > size || (size > 0 && offset == size) || n-packetHeader != min(packetChunk, int(size-offset)) {
			return 0, nil, unavailable
		}
		if offset == 0 {
			total, code = size, raw[24]
		}
		if total != size || code != raw[24] {
			return 0, nil, unavailable
		}
		result = append(result, raw[packetHeader:n]...)
		if len(result) == int(total) {
			return code, result, nil
		}
	}
}

type routedBridge struct {
	*bridge
	primary *originalPrimaryRelay
}

func (b *routedBridge) exchange(stream grpc.ServerStream, operation byte, raw []byte) (byte, []byte, error) {
	b.mu.Lock()
	defer b.mu.Unlock()
	if operation == 0 || int(operation) > len(routedMethods) || b.lost || stream.Context().Err() != nil || creatorport.Current(stream.Context()) != nil || !live(b.parentFD) {
		return 0, nil, unavailable
	}
	nonce := make([]byte, 16)
	if _, err := rand.Read(nonce); err != nil {
		return 0, nil, unavailable
	}
	deadline := time.Now().Add(70 * time.Second)
	if packetSend(b.fd, nonce, operation, raw, deadline) != nil {
		b.lost = true
		return 0, nil, unavailable
	}
	code, reply, err := packetReceive(b.fd, nonce, deadline, maximum)
	if err == nil && code == routeEventOpen && routedMethods[int(operation)-1] == eventMethod && bytes.Equal(reply, nonce) {
		return code, reply, nil
	}
	if err != nil || code > routeMerge || (code != 0 && len(reply) != 0) {
		b.lost = true
		return 0, nil, unavailable
	}
	if code == routeMerge {
		method := routedMethods[int(operation)-1]
		if !commonMethods[method] {
			b.lost = true
			return 0, nil, unavailable
		}
		ctx, cancel := context.WithDeadline(stream.Context(), deadline)
		defer cancel()
		captured := &unaryView{preparedRequest: preparedRequest{ServerStream: stream, raw: raw}, ctx: ctx}
		nativeErr := b.primary.forwardRetained(captured, method, b.parentFD)
		phase := byte(routePrimaryReply)
		if nativeErr != nil {
			phase = routePrimaryAbort
			captured.response = nil // No partial view is ever forwarded.
		}
		if packetSend(b.fd, nonce, phase, captured.response, deadline) != nil {
			b.lost = true
			return 0, nil, unavailable
		}
		code, reply, err = packetReceive(b.fd, nonce, deadline, primaryMaximum)
		if err != nil || (code != routeComposed && (code < 1 || code > 4 || len(reply) != 0)) || (nativeErr != nil && code != 1) {
			b.lost = true
			return 0, nil, unavailable
		}
		if stream.Context().Err() != nil || creatorport.Current(stream.Context()) != nil || !live(b.parentFD) {
			return 0, nil, unavailable
		}
		if nativeErr != nil || code == routeComposed {
			if len(captured.header) != 0 {
				if err := stream.SendHeader(captured.header); err != nil {
					return 0, nil, err
				}
			}
			stream.SetTrailer(captured.trailer)
		}
		if nativeErr != nil {
			return 0, nil, nativeErr
		}
	}
	if stream.Context().Err() != nil || creatorport.Current(stream.Context()) != nil || !live(b.parentFD) {
		return 0, nil, unavailable // Completed reply is not permission to redispatch.
	}
	return code, reply, nil
}

// Buffer one ordinary unary reply until the SAME owner verifies and composes
// the original scoped result. Never expose a successful primary-only prefix.
type unaryView struct {
	preparedRequest
	ctx             context.Context
	header, trailer metadata.MD
	response        []byte
	sent            bool
}

func (s *unaryView) Context() context.Context { return s.ctx }
func (s *unaryView) SetHeader(md metadata.MD) error {
	s.header = metadata.Join(s.header, md)
	return nil
}
func (s *unaryView) SendHeader(md metadata.MD) error { return s.SetHeader(md) }
func (s *unaryView) SetTrailer(md metadata.MD)       { s.trailer = metadata.Join(s.trailer, md) }
func (s *unaryView) SendMsg(value interface{}) error {
	raw, ok := value.(*[]byte)
	if !ok || raw == nil || s.sent || len(*raw) > primaryMaximum {
		return unavailable
	}
	s.sent = true
	s.response = append([]byte(nil), (*raw)...)
	return nil
}

// Original raw already consumed once for classification; reuse the original
// whole-primary implementation/metadata/retry guards, never reread the client.
type preparedRequest struct {
	grpc.ServerStream
	raw  []byte
	read bool
}

func (s *preparedRequest) RecvMsg(value interface{}) error {
	if s.read {
		return io.EOF
	}
	dst, ok := value.(*[]byte)
	if !ok || dst == nil {
		return unavailable
	}
	s.read = true
	*dst = s.raw
	return nil
}

func (b *routedBridge) handle(_ interface{}, stream grpc.ServerStream) error {
	method, ok := grpc.MethodFromServerStream(stream)
	index := sort.SearchStrings(routedMethods, method)
	if !ok || index == len(routedMethods) || routedMethods[index] != method {
		return status.Error(codes.Unimplemented, "RuntimeOriginalPrimaryMethodRejected")
	}
	if creatorport.Current(stream.Context()) != nil || !live(b.parentFD) {
		return unavailable
	}
	var raw, extra []byte
	if err := stream.RecvMsg(&raw); err != nil {
		return err
	}
	if len(raw) > primaryMaximum {
		return status.Error(codes.ResourceExhausted, "RuntimeOriginalPrimaryWireRejected")
	}
	if err := stream.RecvMsg(&extra); err != io.EOF {
		if err != nil {
			return err
		}
		return outcomeError(2)
	}
	code, response, err := b.exchange(stream, byte(index+1), raw)
	if err != nil {
		return err
	}
	switch code {
	case routeEventOpen:
		return b.events(stream, response)
	case routePrimary:
		return b.primary.forwardRetained(&preparedRequest{ServerStream: stream, raw: raw}, method, b.parentFD)
	case 0, routeComposed:
		return stream.SendMsg(&response)
	default:
		return outcomeError(code)
	}
}
