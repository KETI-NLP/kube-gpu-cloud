package main

// Whole original CRI transport, NOT an implicit default route. The retained
// caller must select the original primary domain before invoking forward.
// Nothing here classifies member IDs, discovers/adopts a runtime, or creates
// source/current/fence/accounting authority. Not wired to node startup yet.
import (
	"context"
	"errors"
	"io"
	"net"
	"os"
	"strings"
	"sync"

	"golang.org/x/sys/unix"
	"google.golang.org/grpc"
	"google.golang.org/grpc/codes"
	"google.golang.org/grpc/credentials/insecure"
	"google.golang.org/grpc/metadata"
	"google.golang.org/grpc/status"
	"gpu-platform-runtime-native/creatorport"
)

// Same 16 MiB per-message default as the pinned original containerd. Separate
// from the existing 32 KiB scoped approval wire; never relax that approval.
const primaryMaximum = 16 << 20

// Exact frozen CRI v1 service surface, not arbitrary containerd/debug RPCs.
var primaryMethods = map[string]bool{
	"Version": false, "RunPodSandbox": false, "StopPodSandbox": false,
	"RemovePodSandbox": false, "PodSandboxStatus": false, "ListPodSandbox": false,
	"CreateContainer": false, "StartContainer": false, "StopContainer": false,
	"RemoveContainer": false, "ListContainers": false, "ContainerStatus": false,
	"UpdateContainerResources": false, "ReopenContainerLog": false,
	"ExecSync": false, "Exec": false, "Attach": false, "PortForward": false,
	"ContainerStats": false, "ListContainerStats": false, "PodSandboxStats": false,
	"ListPodSandboxStats": false, "UpdateRuntimeConfig": false, "Status": false,
	"CheckpointContainer": false, "GetContainerEvents": true,
	"ListMetricDescriptors": false, "ListPodSandboxMetrics": false,
	"RuntimeConfig": false, "UpdatePodSandboxResources": false,
}
var primaryImageMethods = map[string]bool{
	"ListImages": false, "ImageStatus": false, "PullImage": false,
	"RemoveImage": false, "ImageFsInfo": false,
}

func primaryMethod(method string) (bool, bool) {
	for prefix, methods := range map[string]map[string]bool{
		"/runtime.v1.RuntimeService/": primaryMethods,
		"/runtime.v1.ImageService/":   primaryImageMethods,
	} {
		if strings.HasPrefix(method, prefix) {
			streaming, ok := methods[strings.TrimPrefix(method, prefix)]
			return streaming, ok
		}
	}
	return false, false
}

type primaryCodec struct{}

func (primaryCodec) Name() string { return "proto" }
func (primaryCodec) Marshal(v interface{}) ([]byte, error) {
	p, ok := v.(*[]byte)
	if !ok || p == nil || len(*p) > primaryMaximum {
		return nil, errors.New("RuntimeOriginalPrimaryWireRejected")
	}
	return append([]byte(nil), (*p)...), nil
}
func (primaryCodec) Unmarshal(raw []byte, v interface{}) error {
	p, ok := v.(*[]byte)
	if !ok || p == nil || len(raw) > primaryMaximum {
		return errors.New("RuntimeOriginalPrimaryWireRejected")
	}
	*p = append([]byte(nil), raw...)
	return nil
}

type originalPrimaryRelay struct {
	conn        net.Conn
	credentials *creatorport.Credentials
	client      *grpc.ClientConn
	closeOnce   sync.Once
}

// Both inputs are original held installation FDs, not socket path/PID input.
// Own CLOEXEC duplicates only. No reconnect or fallback after original loss.
func newOriginalPrimaryRelay(socketFD, peerPIDFD int) (result *originalPrimaryRelay, err error) {
	if socketFD <= 2 || peerPIDFD <= 2 || socketFD == peerPIDFD {
		return nil, unavailable
	}
	domain, e := unix.GetsockoptInt(socketFD, unix.SOL_SOCKET, unix.SO_DOMAIN)
	kind, k := unix.GetsockoptInt(socketFD, unix.SOL_SOCKET, unix.SO_TYPE)
	accepting, a := unix.GetsockoptInt(socketFD, unix.SOL_SOCKET, unix.SO_ACCEPTCONN)
	flags, f := unix.FcntlInt(uintptr(socketFD), unix.F_GETFL, 0)
	// FileConn requires O_NONBLOCK. Reject rather than changing the borrowed
	// original's shared open-file-description flags, even during construction.
	if e != nil || k != nil || a != nil || f != nil || domain != unix.AF_UNIX || kind != unix.SOCK_STREAM || accepting != 0 || flags&unix.O_NONBLOCK == 0 {
		return nil, unavailable
	}
	credentials, e := creatorport.FromInherited(peerPIDFD)
	if e != nil {
		return nil, unavailable
	}
	p := &originalPrimaryRelay{credentials: credentials}
	defer func() {
		if err != nil {
			p.close()
		}
	}()
	owned, e := unix.FcntlInt(uintptr(socketFD), unix.F_DUPFD_CLOEXEC, 3)
	if e != nil {
		return nil, unavailable
	}
	file := os.NewFile(uintptr(owned), "original-primary-connection")
	raw, e := net.FileConn(file)
	file.Close()
	if e != nil {
		return nil, unavailable
	}
	p.conn = raw
	guarded, e := credentials.ClientConnection(raw)
	if e != nil {
		return nil, unavailable
	}
	p.conn = guarded
	var mu sync.Mutex
	used := false
	p.client, e = grpc.NewClient("passthrough:///original-primary-held-fd",
		grpc.WithTransportCredentials(insecure.NewCredentials()), grpc.WithNoProxy(),
		grpc.WithDisableServiceConfig(), grpc.WithDisableRetry(),
		grpc.WithContextDialer(func(ctx context.Context, _ string) (net.Conn, error) {
			mu.Lock()
			defer mu.Unlock()
			if used || ctx.Err() != nil || p.current() != nil {
				return nil, unavailable
			}
			used = true // Never reopen a path, repeat a handshake or replace custody.
			return p.conn, nil
		}),
		grpc.WithDefaultCallOptions(grpc.ForceCodec(primaryCodec{}),
			grpc.MaxCallRecvMsgSize(primaryMaximum), grpc.MaxCallSendMsgSize(primaryMaximum),
			grpc.MaxRetryRPCBufferSize(0)))
	if e != nil {
		return nil, unavailable
	}
	return p, nil
}

func (p *originalPrimaryRelay) current() error {
	if p == nil || p.conn == nil || p.credentials == nil {
		return unavailable
	}
	if _, err := p.credentials.ClientConnection(p.conn); err != nil {
		return unavailable
	}
	return nil
}

func (p *originalPrimaryRelay) close() {
	if p == nil {
		return
	}
	p.closeOnce.Do(func() {
		if p.client != nil {
			p.client.Close()
		}
		if p.conn != nil {
			p.conn.Close()
		}
		if p.credentials != nil {
			p.credentials.Close()
		}
	})
}

func primaryMetadata(in metadata.MD) metadata.MD {
	out := in.Copy()
	for key := range out {
		if strings.HasPrefix(key, ":") || strings.HasPrefix(key, "grpc-") || key == "content-type" || key == "user-agent" {
			delete(out, key) // HTTP/2 transport regenerates its own reserved fields.
		}
	}
	return out
}

func (p *originalPrimaryRelay) forward(stream grpc.ServerStream, method string) error {
	return p.forwardRetained(stream, method, -1)
}

func (p *originalPrimaryRelay) forwardRetained(stream grpc.ServerStream, method string, parentFD int) error {
	current := func() error {
		if parentFD >= 0 && (!live(parentFD) || stream.Context().Err() != nil || creatorport.Current(stream.Context()) != nil) {
			return unavailable
		}
		return p.current() // Same original daemon custody; parent is transport only.
	}
	streaming, ok := primaryMethod(method)
	if !ok {
		return status.Error(codes.Unimplemented, "RuntimeOriginalPrimaryMethodRejected")
	}
	if current() != nil || stream.Context().Err() != nil {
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
		return status.Error(codes.InvalidArgument, "RuntimeOriginalPrimaryUnaryRequestRequired")
	}
	in, _ := metadata.FromIncomingContext(stream.Context())
	ctx, cancel := context.WithCancel(metadata.NewOutgoingContext(stream.Context(), primaryMetadata(in)))
	defer cancel()
	if current() != nil {
		return unavailable
	}
	native, err := p.client.NewStream(ctx, &grpc.StreamDesc{ServerStreams: streaming}, method)
	if err != nil {
		return err
	}
	// In pinned grpc v1.78.0 WithDisableRetry alone still permits transparent
	// retries. Context commits this ORIGINAL attempt before any request bytes,
	// even for an empty protobuf message; no native dispatch is ever replayed.
	_ = native.Context()
	if current() != nil {
		return unavailable
	}
	if err = native.SendMsg(&raw); err != nil {
		return err
	}
	if err = native.CloseSend(); err != nil {
		return err
	}
	headers, err := native.Header()
	if err != nil {
		stream.SetTrailer(native.Trailer())
		return err
	}
	if current() != nil {
		return unavailable
	}
	if err = stream.SendHeader(headers); err != nil {
		return err
	}
	for count := 0; ; count++ {
		var response []byte
		err = native.RecvMsg(&response)
		if err != nil {
			stream.SetTrailer(native.Trailer())
			if current() != nil {
				return unavailable
			}
			if err == io.EOF {
				if count == 0 && !streaming {
					return status.Error(codes.Internal, "RuntimeOriginalPrimaryResponseRequired")
				}
				return nil
			}
			return err // Preserve original code/details, never infer physical state.
		}
		if current() != nil {
			return unavailable
		}
		if !streaming && count != 0 {
			return status.Error(codes.Internal, "RuntimeOriginalPrimaryUnaryResponseRequired")
		}
		if err = stream.SendMsg(&response); err != nil {
			return err // Client loss never reissues the original effect.
		}
	}
}
