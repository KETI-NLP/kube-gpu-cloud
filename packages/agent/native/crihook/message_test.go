package crihook

// Local seqpacket/clock fixtures ONLY. No native/OS/GPU or source authority.
import (
	"context"
	"sync/atomic"
	"testing"
	"time"
)

func TestOriginalMetadataDeadlineKeepsCallerAndFiniteUpperBound(t *testing.T) {
	now := time.Unix(1000, 0)
	for _, value := range []struct {
		name   string
		budget time.Duration
		want   time.Duration
	}{
		{"background", 0, time.Minute},
		{"short", time.Second, time.Second},
		{"long", 2 * time.Minute, time.Minute},
		{"expired", -time.Second, -time.Second},
	} {
		t.Run(value.name, func(t *testing.T) {
			ctx := context.Background()
			if value.budget != 0 {
				var cancel context.CancelFunc
				ctx, cancel = context.WithDeadline(ctx, now.Add(value.budget))
				defer cancel()
			}
			if actual := originalMetadataDeadline(ctx, now); actual != now.Add(value.want) {
				t.Fatalf("deadline differs: %v", actual)
			}
		})
	}
}

func TestOriginalMetadataCanCompleteAfterOldFiveSecondIOBudget(t *testing.T) {
	a, b := pair(t)
	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Second)
	defer cancel()
	done := make(chan error, 1)
	go func() {
		buffer := make([]byte, 4096)
		_, err := b.Read(buffer)
		if err == nil {
			time.Sleep(5100 * time.Millisecond) // TEST latency, never execution/release TTL.
			_, err = b.Write([]byte(`{"state":"metadata"}`))
		}
		done <- err
	}()
	var checks atomic.Int32
	response, err := ExchangeOriginal(ctx, a, map[string]interface{}{"operation": "metadata"}, 4096, func() error { checks.Add(1); return nil })
	if err != nil || response["state"] != "metadata" || checks.Load() != 2 {
		t.Fatalf("bounded metadata failed: %v checks=%d", err, checks.Load())
	}
	if err := <-done; err != nil {
		t.Fatal(err)
	}
}

func TestOriginalMetadataCallerCancellationInterruptsIO(t *testing.T) {
	a, b := pair(t)
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	done := make(chan struct{})
	go func() {
		defer close(done)
		defer cancel()
		b.SetReadDeadline(time.Now().Add(5 * time.Second))
		buffer := make([]byte, 4096)
		if _, err := b.Read(buffer); err == nil {
			cancel()
		}
	}()
	started := time.Now()
	if _, err := ExchangeOriginal(ctx, a, map[string]interface{}{"operation": "metadata"}, 4096, func() error { return nil }); err != rejected {
		t.Fatal("canceled exchange accepted")
	}
	if time.Since(started) > 5*time.Second {
		t.Fatal("caller cancellation did not interrupt IO")
	}
	<-done
}

func TestOriginalMetadataLateReplyCannotOverrideCallerExpiry(t *testing.T) {
	a, b := pair(t)
	ctx, cancel := context.WithTimeout(context.Background(), 50*time.Millisecond)
	defer cancel()
	done := make(chan struct{})
	go func() {
		defer close(done)
		b.SetReadDeadline(time.Now().Add(time.Second))
		buffer := make([]byte, 4096)
		if _, err := b.Read(buffer); err == nil {
			time.Sleep(100 * time.Millisecond)
			b.Write([]byte(`{"state":"metadata"}`))
		}
	}()
	if _, err := ExchangeOriginal(ctx, a, map[string]interface{}{"operation": "metadata"}, 4096, func() error { return nil }); err != rejected {
		t.Fatal("expired caller accepted")
	}
	<-done
}

func TestOriginalMetadataPostReplyCurrentRemainsMandatory(t *testing.T) {
	a, b := pair(t)
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
	defer cancel()
	var revoked atomic.Bool
	done := make(chan struct{})
	go func() {
		defer close(done)
		b.SetReadDeadline(time.Now().Add(5 * time.Second))
		buffer := make([]byte, 4096)
		if _, err := b.Read(buffer); err == nil {
			revoked.Store(true)
			b.Write([]byte(`{"state":"metadata"}`))
		}
	}()
	if _, err := ExchangeOriginal(ctx, a, map[string]interface{}{"operation": "metadata"}, 4096, func() error {
		if revoked.Load() {
			return rejected
		}
		return nil
	}); err != rejected {
		t.Fatal("withdrawn current accepted")
	}
	<-done
}

func TestOriginalMetadataCanceledBeforeIONeverCallsCurrent(t *testing.T) {
	a, _ := pair(t)
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	calls := 0
	if _, err := ExchangeOriginal(ctx, a, map[string]interface{}{"operation": "metadata"}, 4096, func() error { calls++; return nil }); err != rejected || calls != 0 {
		t.Fatal("already canceled frame performed metadata work")
	}
}
