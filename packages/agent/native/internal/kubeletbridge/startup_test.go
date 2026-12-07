package main

import (
	"context"
	"io"
	"net"
	"os"
	"path/filepath"
	"sort"
	"sync/atomic"
	"testing"
	"time"

	"golang.org/x/sys/unix"
	"google.golang.org/grpc"
	"google.golang.org/grpc/backoff"
	"google.golang.org/grpc/connectivity"
	"google.golang.org/grpc/credentials/insecure"
	"gpu-platform-runtime-native/creatorport"
)

func TestStartupConnectionSurvivesTheHandshakeLimitAndKeepsVersionOnOriginalWire(t *testing.T) {
	path := filepath.Join(t.TempDir(), "cri.sock")
	listener, err := net.ListenUnix("unix", &net.UnixAddr{Name: path, Net: "unix"})
	if err != nil {
		t.Fatal(err)
	}
	defer listener.Close()
	listener.SetDeadline(time.Now().Add(5 * time.Second))
	defer listener.SetDeadline(time.Time{})
	pidfd, err := unix.PidfdOpen(os.Getpid(), 0)
	if err != nil {
		t.Fatal(err)
	}
	defer unix.Close(pidfd)
	creds, err := creatorport.FromInherited(pidfd)
	if err != nil {
		t.Fatal(err)
	}
	defer creds.Close()
	locked, err := creds.Listener(listener)
	if err != nil {
		t.Fatal(err)
	}
	var dials atomic.Int32
	client, err := grpc.NewClient("passthrough:///original-cri",
		grpc.WithTransportCredentials(insecure.NewCredentials()),
		grpc.WithConnectParams(grpc.ConnectParams{
			Backoff:           backoff.Config{BaseDelay: 100 * time.Millisecond, Multiplier: 1, MaxDelay: 100 * time.Millisecond},
			MinConnectTimeout: 150 * time.Millisecond,
		}),
		grpc.WithDisableRetry(),
		grpc.WithContextDialer(func(ctx context.Context, _ string) (net.Conn, error) {
			dials.Add(1)
			return (&net.Dialer{}).DialContext(ctx, "unix", path)
		}),
	)
	if err != nil {
		t.Fatal(err)
	}
	defer client.Close()
	client.Connect()
	accepted, err := listener.AcceptUnix()
	if err != nil {
		t.Fatal(err)
	}
	defer accepted.Close()
	listener.SetDeadline(time.Time{})
	// Same empty HTTP/2 SETTINGS preface as the Python installer. Leave all
	// client bytes unconsumed until the actual gRPC handler takes this fd.
	if _, err := accepted.Write([]byte{0, 0, 0, 4, 0, 0, 0, 0, 0}); err != nil {
		t.Fatal(err)
	}
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	for state := client.GetState(); state != connectivity.Ready; state = client.GetState() {
		if !client.WaitForStateChange(ctx, state) {
			t.Fatal("client never completed its transport handshake")
		}
	}
	const method = "/runtime.v1.RuntimeService/Version"
	var primaryCalls atomic.Int32
	primary := primaryTestFixture(t, func(_ interface{}, stream grpc.ServerStream) error {
		name, _ := grpc.MethodFromServerStream(stream)
		var request, extra []byte
		if name != method || stream.RecvMsg(&request) != nil || string(request) != "version-request" || stream.RecvMsg(&extra) != io.EOF {
			return unavailable
		}
		primaryCalls.Add(1)
		reply := []byte("version-response")
		return stream.SendMsg(&reply)
	})
	result := make(chan error, 1)
	var response []byte
	go func() {
		request := []byte("version-request")
		result <- client.Invoke(ctx, method, &request, &response, grpc.ForceCodec(rawCodec{}))
	}()
	select {
	case err := <-result:
		t.Fatalf("completed before the CRI handler took the connection: %v", err)
	case <-time.After(300 * time.Millisecond):
	}
	raw, err := accepted.SyscallConn()
	if err != nil {
		t.Fatal(err)
	}
	fd := -1
	if err := raw.Control(func(f uintptr) { fd, _ = unix.FcntlInt(f, unix.F_DUPFD_CLOEXEC, 3) }); err != nil || fd < 0 {
		t.Fatal("duplicate the original socket", err)
	}
	queued, err := retainStartupConnection(fd, locked, creds)
	if err != nil {
		t.Fatal(err)
	}
	defer queued.Close()
	owner := routedPair(t)
	ownerResult := make(chan error, 1)
	go func() {
		deadline := time.Now().Add(3 * time.Second)
		buf := make([]byte, packetHeader+packetChunk)
		if err := packetTimeout(owner[1], unix.SO_RCVTIMEO, deadline); err != nil {
			ownerResult <- err
			return
		}
		n, _, flags, _, err := unix.Recvmsg(owner[1], buf, nil, 0)
		operation := byte(sort.SearchStrings(routedMethods, method) + 1)
		if err != nil || flags != 0 || n != packetHeader+len("version-request") || buf[24] != operation || string(buf[packetHeader:n]) != "version-request" {
			ownerResult <- unavailable
			return
		}
		ownerResult <- packetSend(owner[1], buf[8:24], routePrimary, nil, deadline)
	}()
	router := &routedBridge{bridge: &bridge{fd: owner[0], parentFD: pidfd}, primary: primary.relay}
	server := grpc.NewServer(grpc.Creds(creds), grpc.StreamInterceptor(creatorport.Stream),
		grpc.ForceServerCodec(primaryCodec{}), grpc.UnknownServiceHandler(router.handle))
	go server.Serve(queued)
	defer server.Stop()
	if err := <-ownerResult; err != nil {
		t.Fatalf("Version was not classified by the original owner: %v", err)
	}
	if err := <-result; err != nil || string(response) != "version-response" || dials.Load() != 1 || primaryCalls.Load() != 1 {
		t.Fatalf("original pending Version failed or redialled: %v", err)
	}
}
