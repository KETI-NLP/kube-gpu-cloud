package main

// Actual local seqpacket only. These TEST frames are not effect permission.
import (
	"bytes"
	"context"
	"encoding/binary"
	"os"
	"strconv"
	"sync/atomic"
	"testing"
	"time"

	"golang.org/x/sys/unix"
	"google.golang.org/grpc"
	"google.golang.org/grpc/metadata"
)

func TestRoutedUnaryViewWithholdsBodyHeadersTrailersAndOriginalDeadline(t *testing.T) {
	base := &primaryTestStream{ctx: context.Background()}
	ctx, cancel := context.WithTimeout(base.Context(), time.Second)
	defer cancel()
	s := &unaryView{preparedRequest: preparedRequest{ServerStream: base, raw: []byte("TEST-original")}, ctx: ctx}
	if s.SetHeader(metadata.Pairs("x-test", "first")) != nil || s.SendHeader(metadata.Pairs("x-test", "second")) != nil {
		t.Fatal("header")
	}
	s.SetTrailer(metadata.Pairs("x-test-trailer", "original"))
	raw := []byte("TEST-native-body")
	if s.SendMsg(&raw) != nil {
		t.Fatal("body")
	}
	raw[0] = 'X'
	if base.received || string(s.response) != "TEST-native-body" || len(s.header.Get("x-test")) != 2 || len(s.trailer.Get("x-test-trailer")) != 1 {
		t.Fatal("exposed/aliased")
	}
	if _, ok := s.Context().Deadline(); !ok {
		t.Fatal("no deadline")
	}
	for _, failure := range []string{"duplicate", "type", "nil", "oversize"} {
		t.Run(failure, func(t *testing.T) {
			view := &unaryView{}
			var value interface{} = &raw
			switch failure {
			case "duplicate":
				view.sent = true
			case "type":
				value = raw
			case "nil":
				value = (*[]byte)(nil)
			case "oversize":
				large := make([]byte, primaryMaximum+1)
				value = &large
			}
			if view.SendMsg(value) == nil {
				t.Fatal("accepted")
			}
		})
	}
}

func routedPair(t *testing.T) [2]int {
	t.Helper()
	fds, err := unix.Socketpair(unix.AF_UNIX, unix.SOCK_SEQPACKET|unix.SOCK_CLOEXEC, 0)
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { unix.Close(fds[0]); unix.Close(fds[1]) })
	return fds
}

func TestRoutedCommonUnarySurfaceDoesNotOpenLongEventsOrEffects(t *testing.T) {
	if len(commonMethods) != 9 || commonMethods["/runtime.v1.RuntimeService/GetContainerEvents"] || commonMethods["/runtime.v1.ImageService/PullImage"] {
		t.Fatal("surface")
	}
	for method := range commonMethods {
		t.Run(method, func(t *testing.T) {
			streaming, ok := primaryMethod(method)
			if !ok || streaming {
				t.Fatal("not frozen unary")
			}
		})
	}
}

func TestRoutedPreviousSinglePhaseProtocolRejectedBeforeReturningRequest(t *testing.T) {
	fds := routedPair(t)
	nonce := []byte("TEST-correlation")
	raw, err := packet(nonce, 7, 0, 0, nil)
	if err != nil {
		t.Fatal(err)
	}
	copy(raw[:8], []byte("GPCRID02"))
	if _, err := unix.SendmsgN(fds[0], raw, nil, nil, 0); err != nil {
		t.Fatal(err)
	}
	if _, _, err := packetReceive(fds[1], nonce, time.Now().Add(time.Second), primaryMaximum); err == nil {
		t.Fatal("adopted old phase")
	}
}

func TestRoutedPacketsBoundariesOriginalBytesAndSortedFrozenMethods(t *testing.T) {
	if !bytes.Equal([]byte("GPCRID04"), packetMagic) || len(routedMethods) != 35 {
		t.Fatal("surface")
	}
	if len(allPrimaryMethods()) != len(routedMethods) {
		t.Fatal("surface")
	}
	for i, method := range allPrimaryMethods() {
		if routedMethods[i] != method {
			t.Fatal("index")
		}
	}
	for _, size := range []int{0, 1, packetChunk, packetChunk + 1, primaryMaximum} {
		t.Run(strconv.Itoa(size), func(t *testing.T) {
			fds := routedPair(t)
			nonce, raw := []byte("TEST-correlation"), bytes.Repeat([]byte("x"), size)
			deadline := time.Now().Add(5 * time.Second)
			done := make(chan error, 1)
			go func() { done <- packetSend(fds[0], nonce, 5, raw, deadline) }()
			code, got, err := packetReceive(fds[1], nonce, deadline, primaryMaximum)
			if err != nil || code != 5 || !bytes.Equal(got, raw) || <-done != nil {
				t.Fatal("roundtrip", err)
			}
		})
	}
}

func TestRoutedPacketsRejectMixedHeadersOrRightsWithoutAdopting(t *testing.T) {
	for _, change := range []string{"magic", "nonce", "code", "total", "offset", "short", "rights"} {
		t.Run(change, func(t *testing.T) {
			fds := routedPair(t)
			nonce := []byte("TEST-correlation")
			first, _ := packet(nonce, 0, packetChunk+1, 0, bytes.Repeat([]byte("x"), packetChunk))
			last, _ := packet(nonce, 0, packetChunk+1, packetChunk, []byte("x"))
			switch change {
			case "magic":
				last[0] ^= 1
			case "nonce":
				last[8] ^= 1
			case "code":
				last[24] ^= 1
			case "total":
				binary.BigEndian.PutUint32(last[25:29], packetChunk+2)
			case "offset":
				binary.BigEndian.PutUint32(last[29:33], 0)
			case "short":
				last = last[:len(last)-1]
			}
			if _, err := unix.SendmsgN(fds[0], first, nil, nil, 0); err != nil {
				t.Fatal(err)
			}
			var rights []byte
			before, _ := os.ReadDir("/proc/self/fd")
			if change == "rights" {
				rights = unix.UnixRights(fds[0])
			}
			if _, err := unix.SendmsgN(fds[0], last, rights, nil, 0); err != nil {
				t.Fatal(err)
			}
			if _, _, err := packetReceive(fds[1], nonce, time.Now().Add(time.Second), maximum); err == nil {
				t.Fatal("accepted")
			}
			after, _ := os.ReadDir("/proc/self/fd")
			if len(before) != len(after) {
				t.Fatal("received rights leaked")
			}
			if _, err := unix.FcntlInt(uintptr(fds[0]), unix.F_GETFD, 0); err != nil {
				t.Fatal("borrowed fd closed")
			}
		})
	}
}

func TestRoutedPrimaryRequiresOriginalOwnerTransportBeforeNativeIO(t *testing.T) {
	var effects atomic.Int32
	f := primaryTestFixture(t, func(_ interface{}, s grpc.ServerStream) error {
		var raw []byte
		if err := s.RecvMsg(&raw); err != nil {
			return err
		}
		effects.Add(1)
		return s.SendMsg(&raw)
	})
	var pipe [2]int
	if err := unix.Pipe2(pipe[:], unix.O_CLOEXEC); err != nil {
		t.Fatal(err)
	}
	defer unix.Close(pipe[0])
	defer unix.Close(pipe[1])
	stream := &primaryTestStream{ctx: context.Background()}
	if f.relay.forwardRetained(stream, "/runtime.v1.RuntimeService/Version", pipe[0]) == nil || stream.received || effects.Load() != 0 {
		t.Fatal("owner bypass")
	}
	if err := f.relay.forward(&primaryTestStream{ctx: context.Background()}, "/runtime.v1.RuntimeService/Version"); err != nil {
		t.Fatal(err)
	}
	if effects.Load() != 1 {
		t.Fatal("control missing")
	}
}

func TestRoutedPacketsPartialLossDeadlineAndOversizeDoNotReplay(t *testing.T) {
	fds := routedPair(t)
	nonce := []byte("TEST-correlation")
	first, _ := packet(nonce, 0, packetChunk+1, 0, bytes.Repeat([]byte("x"), packetChunk))
	unix.SendmsgN(fds[0], first, nil, nil, 0)
	unix.Shutdown(fds[0], unix.SHUT_WR)
	if _, _, err := packetReceive(fds[1], nonce, time.Now().Add(time.Second), maximum); err == nil {
		t.Fatal("prefix")
	}
	if _, _, err := packetReceive(fds[1], nonce, time.Now().Add(-time.Second), maximum); err == nil {
		t.Fatal("deadline")
	}
	if _, err := packet(nonce, 0, primaryMaximum+1, 0, bytes.Repeat([]byte("x"), packetChunk)); err == nil {
		t.Fatal("size")
	}
}
