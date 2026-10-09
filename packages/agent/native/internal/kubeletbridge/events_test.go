package main

// Actual local queues/cancellation. Metadata never grants native effects.
import (
	"bytes"
	"context"
	"testing"
	"time"

	"google.golang.org/grpc/metadata"
)

func TestEventViewOriginalBytesMetadataAndBoundedBackpressure(t *testing.T) {
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	view := &eventView{ctx: ctx, items: make(chan eventItem, 1)}
	view.SendHeader(metadata.Pairs("x-test", "original", "content-type", "application/grpc"))
	raw := []byte("TEST-first-event")
	if view.SendMsg(&raw) != nil {
		t.Fatal("send")
	}
	raw[0] = 'X'
	item := <-view.items
	if !bytes.Equal(item.raw, []byte("TEST-first-event")) || len(item.header.Get("x-test")) != 1 || len(item.header.Get("content-type")) != 0 {
		t.Fatal("aliased or metadata")
	}
	view.SendMsg(&raw)
	done := make(chan error, 1)
	go func() { done <- view.SendMsg(&raw) }()
	select {
	case <-done:
		t.Fatal("unbounded/lost queue")
	case <-time.After(10 * time.Millisecond):
	}
	cancel()
	select {
	case err := <-done:
		if err == nil {
			t.Fatal("cancel ignored")
		}
	case <-time.After(time.Second):
		t.Fatal("reader stuck")
	}
}

func TestEventViewBadBodyCannotEnterNativePublicationQueue(t *testing.T) {
	for _, bad := range []string{"type", "nil", "oversize"} {
		t.Run(bad, func(t *testing.T) {
			view := &eventView{ctx: context.Background(), items: make(chan eventItem, 1)}
			var value interface{} = "TEST"
			if bad == "nil" {
				value = (*[]byte)(nil)
			}
			if bad == "oversize" {
				raw := make([]byte, primaryMaximum+1)
				value = &raw
			}
			if view.SendMsg(value) == nil || len(view.items) != 0 {
				t.Fatal("bad raw adopted")
			}
		})
	}
}

func TestEventResponsePhaseAndOriginalPrimaryBodyCannotBeSubstituted(t *testing.T) {
	raw := []byte("TEST-first-native")
	for _, test := range []struct {
		name         string
		action, code byte
		reply        []byte
		good         bool
	}{
		{"primary-original", eventPrimary, routeEventReply, raw, true},
		{"primary-swapped", eventPrimary, routeEventReply, []byte("TEST-other"), false},
		{"primary-pending", eventPrimary, routeEventPending, nil, false},
		{"primary-input-after-input", eventPrimary, routeEventInput, nil, false},
		{"poll-pending", eventPoll, routeEventPending, nil, true},
		{"poll-event", eventPoll, routeEventReply, raw, true},
		{"poll-empty-event", eventPoll, routeEventReply, nil, false},
		{"close-ack", eventClose, routeEventPending, nil, true},
		{"close-event", eventClose, routeEventReply, raw, false},
		{"refusal", eventPrimary, 4, nil, true},
		{"refusal-prefix", eventPrimary, 4, raw, false},
		{"unknown-action", 255, 4, nil, false},
	} {
		t.Run(test.name, func(t *testing.T) {
			if eventResponse(test.action, test.code, test.reply, raw) != test.good {
				t.Fatal("phase/raw substituted")
			}
		})
	}
}
