package crihook

// Owned seqpacket/context/FD fixtures only. No native/GPU or source authority.
import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"net"
	"os"
	"testing"
	"time"

	"golang.org/x/sys/unix"
)

type replyObservation struct {
	bytes int
	err   error
}

func replyOnce(connection *net.UnixConn, control bool) <-chan replyObservation {
	done := make(chan replyObservation, 1)
	go func() {
		connection.SetDeadline(time.Now().Add(5 * time.Second)) // TEST observation cap only.
		buffer := make([]byte, 4096)
		n, err := connection.Read(buffer)
		if err != nil || n == 0 {
			done <- replyObservation{n, err}
			return
		}
		response := map[string]interface{}{"state": "metadata"}
		if control {
			var query map[string]interface{}
			if err = json.Unmarshal(buffer[:n], &query); err != nil {
				done <- replyObservation{n, err}
				return
			}
			hash := sha256.Sum256(buffer[:n])
			response = map[string]interface{}{
				"profile": ControlProfile, "sequence": query["sequence"],
				"operation": query["operation"], "state": "prepared",
				"request_sha256": hex.EncodeToString(hash[:]),
			}
		}
		raw, err := canonical(response)
		if err == nil {
			_, err = connection.Write(raw)
		}
		done <- replyObservation{n, err}
	}()
	return done
}

func TestOriginalMetadataCancellationDuringPostReplyCurrentIsRejected(t *testing.T) {
	a, b := pair(t)
	done := replyOnce(b, false)
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	checks := 0
	response, err := ExchangeOriginal(ctx, a, map[string]interface{}{"operation": "metadata"}, 4096, func() error {
		checks++
		if checks == 2 {
			cancel() // Deterministic change DURING the original post-reply check.
		}
		return nil
	})
	observation := <-done
	if observation.err != nil || observation.bytes == 0 || checks != 2 {
		t.Fatalf("original exchange was not exercised: %#v checks=%d", observation, checks)
	}
	if err != rejected || response != nil || ctx.Err() != context.Canceled {
		t.Fatal("cancellation during post-reply current accepted")
	}
}

func TestOriginalControlCancellationDuringPostReplyCurrentIsConsumed(t *testing.T) {
	a, b := pair(t)
	done := replyOnce(b, true)
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	checks := 0
	owner, err := NewOriginalControl(a, fixed, func() error {
		checks++
		if checks == 3 { // Constructor, pre-send, then post-reply.
			cancel()
		}
		return nil
	})
	if err != nil {
		t.Fatal(err)
	}
	_, err = owner.Prepare(ctx, fixed)
	observation := <-done
	if observation.err != nil || observation.bytes == 0 || checks != 3 {
		t.Fatalf("original control was not exercised: %#v checks=%d", observation, checks)
	}
	if err != rejected || !owner.attempt || owner.sequence != 1 {
		t.Fatal("cancellation during control current accepted or sent sequence forgotten")
	}
	if _, err := owner.Prepare(context.Background(), fixed); err != rejected {
		t.Fatal("uncertain original Prepare was replayed")
	}
	if err := owner.Close(); err != rejected {
		t.Fatal("unprepared scope claimed a completed Finish")
	}
}

func TestOriginalControlCancellationDuringPreSendCurrentSendsNoQuery(t *testing.T) {
	a, b := pair(t)
	done := replyOnce(b, true)
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	checks := 0
	owner, err := NewOriginalControl(a, fixed, func() error {
		checks++
		if checks == 2 { // Original pre-send check, not constructor enrollment.
			cancel()
		}
		return nil
	})
	if err != nil {
		t.Fatal(err)
	}
	_, prepareErr := owner.Prepare(ctx, fixed)
	closeErr := owner.Close() // Closes ONLY this original transport, unblocks peer EOF.
	observation := <-done
	if prepareErr != rejected || closeErr != rejected || checks != 2 || !owner.attempt {
		t.Fatal("pre-send cancellation changed original consumed admission")
	}
	if observation.bytes != 0 || owner.sequence != 0 {
		t.Fatal("query sent after current check canceled caller")
	}
	if _, err := owner.Prepare(context.Background(), fixed); err != rejected {
		t.Fatal("canceled original scope was rediscovered")
	}
}

func rejectReceivedRightsWithoutLeak(t *testing.T, count int) {
	t.Helper()
	a, b := pair(t)
	file, err := os.Open(os.DevNull)
	if err != nil {
		t.Fatal(err)
	}
	defer file.Close()
	fds := make([]int, count)
	for i := range fds {
		fds[i] = int(file.Fd())
	}
	before, err := os.ReadDir("/proc/self/fd")
	if err != nil {
		t.Fatal(err)
	}
	if _, _, err := b.WriteMsgUnix([]byte(`{"state":"metadata"}`), unix.UnixRights(fds...), nil); err != nil {
		t.Fatal(err)
	}
	if response, err := receiveCanonical(a, 4096); err != rejected || response != nil {
		t.Fatal("unexpected or truncated rights accepted")
	}
	after, err := os.ReadDir("/proc/self/fd")
	if err != nil || len(before) != len(after) {
		t.Fatal("received rights leaked after rejection")
	}
}

func TestOriginalMetadataUnexpectedRightsCloseAllReceivedFDs(t *testing.T) {
	rejectReceivedRightsWithoutLeak(t, 1)
}

func TestOriginalMetadataTruncatedRightsCloseAllReceivedFDs(t *testing.T) {
	rejectReceivedRightsWithoutLeak(t, 32)
}
