package main

// Two retained read feeds. Only each bounded IPC turn takes the existing mutex;
// native receive/backpressure never blocks concurrent original unary Stop.
import (
	"bytes"
	"context"
	"crypto/rand"
	"reflect"
	"time"

	"google.golang.org/grpc"
	"google.golang.org/grpc/metadata"
	"gpu-platform-runtime-native/creatorport"
)

const eventMethod = "/runtime.v1.RuntimeService/GetContainerEvents"
const routeEventOpen = 10
const routeEventPending = 11
const routeEventReply = 12
const routeEventInput = 13
const eventOperation = 255
const eventPoll = 0
const eventPrimary = 1
const eventClose = 2

func eventResponse(action, code byte, reply, original []byte) bool {
	if action > eventClose {
		return false
	}
	if code >= 1 && code <= 4 {
		return len(reply) == 0 // Fresh original refusal, never a successful prefix.
	}
	switch action {
	case eventPrimary:
		return code == routeEventReply && len(original) > 0 && bytes.Equal(reply, original)
	case eventPoll:
		return (code == routeEventPending && len(reply) == 0) || (code == routeEventReply && len(reply) > 0)
	case eventClose:
		return code == routeEventPending && len(reply) == 0
	}
	return false
}

type eventItem struct {
	raw             []byte
	header, trailer metadata.MD
	err             error
	terminal        bool
}

type eventView struct {
	preparedRequest
	ctx             context.Context
	items           chan eventItem
	header, trailer metadata.MD
}

func (s *eventView) Context() context.Context { return s.ctx }
func (s *eventView) SetHeader(md metadata.MD) error {
	s.header = metadata.Join(s.header, primaryMetadata(md))
	return nil
}
func (s *eventView) SendHeader(md metadata.MD) error { return s.SetHeader(md) }
func (s *eventView) SetTrailer(md metadata.MD)       { s.trailer = metadata.Join(s.trailer, md.Copy()) }
func (s *eventView) put(item eventItem) error {
	select {
	case s.items <- item:
		return nil
	case <-s.ctx.Done():
		return s.ctx.Err()
	}
}
func (s *eventView) SendMsg(value interface{}) error {
	raw, ok := value.(*[]byte)
	if !ok || raw == nil || len(*raw) > primaryMaximum {
		return unavailable
	}
	return s.put(eventItem{raw: append([]byte(nil), (*raw)...), header: s.header.Copy()})
}

func (b *routedBridge) eventExchange(stream grpc.ServerStream, session []byte, action byte, raw []byte) (byte, []byte, error) {
	b.mu.Lock()
	defer b.mu.Unlock()
	if len(session) != 16 || action > eventClose || (action != eventPrimary && len(raw) != 0) || len(raw) > primaryMaximum || b.lost || stream.Context().Err() != nil || creatorport.Current(stream.Context()) != nil || !live(b.parentFD) {
		return 0, nil, unavailable
	}
	nonce := make([]byte, 16)
	if _, err := rand.Read(nonce); err != nil {
		return 0, nil, unavailable
	}
	body := append(append([]byte(nil), session...), action)
	deadline := time.Now().Add(70 * time.Second)
	if action == eventClose {
		deadline = time.Now().Add(2 * time.Second)
	}
	if packetSend(b.fd, nonce, eventOperation, body, deadline) != nil {
		b.lost = true
		return 0, nil, unavailable
	}
	code, reply, err := packetReceive(b.fd, nonce, deadline, primaryMaximum)
	if action == eventPrimary && err == nil && !(code == routeEventInput && len(reply) == 0) && !(code >= 1 && code <= 4 && len(reply) == 0) {
		b.lost = true // No unsolicited reply before original input was sent.
		return 0, nil, unavailable
	}
	if action == eventPrimary && err == nil && code == routeEventInput && len(reply) == 0 {
		if packetSend(b.fd, nonce, routeEventInput, raw, deadline) != nil {
			b.lost = true
			return 0, nil, unavailable
		}
		code, reply, err = packetReceive(b.fd, nonce, deadline, primaryMaximum)
	}
	if err != nil || !eventResponse(action, code, reply, raw) {
		b.lost = true
		return 0, nil, unavailable
	}
	if stream.Context().Err() != nil || creatorport.Current(stream.Context()) != nil || !live(b.parentFD) {
		return 0, nil, unavailable
	}
	return code, reply, nil
}

func (b *routedBridge) events(stream grpc.ServerStream, session []byte) error {
	ctx, cancel := context.WithCancel(stream.Context())
	defer cancel()
	// Explicit close of this read feed also runs after client cancellation;
	// original caller/parent/daemon custody still applies, never a new grant.
	defer func() {
		cleanup, cancelCleanup := context.WithTimeout(context.WithoutCancel(stream.Context()), 2*time.Second)
		defer cancelCleanup()
		b.eventExchange(&eventView{preparedRequest: preparedRequest{ServerStream: stream}, ctx: cleanup}, session, eventClose, nil)
	}()
	view := &eventView{preparedRequest: preparedRequest{ServerStream: stream}, ctx: ctx, items: make(chan eventItem, 1)}
	go func() {
		err := b.primary.forwardRetained(view, eventMethod, b.parentFD)
		view.put(eventItem{terminal: true, err: err, header: view.header.Copy(), trailer: view.trailer.Copy()})
	}()
	ticker := time.NewTicker(250 * time.Millisecond)
	defer ticker.Stop()
	headerSent := false
	var publishedHeader metadata.MD
	publish := func(action byte, raw []byte, head metadata.MD) error {
		code, reply, err := b.eventExchange(stream, session, action, raw)
		if err != nil {
			return err
		}
		if code == routeEventReply {
			if headerSent && len(head) != 0 && !reflect.DeepEqual(head, publishedHeader) {
				return unavailable // Cannot silently discard late nonempty application headers.
			}
			if !headerSent {
				if len(head) != 0 {
					if err = stream.SendHeader(head); err != nil {
						return err
					}
				}
				headerSent = true
				publishedHeader = head.Copy()
			}
			return stream.SendMsg(&reply)
		}
		if code != routeEventPending {
			return outcomeError(code)
		}
		return nil
	}
	for {
		var head metadata.MD
		select {
		case <-ctx.Done():
			return ctx.Err()
		case item := <-view.items:
			head = item.header
			if item.terminal {
				stream.SetTrailer(item.trailer)
				if item.err != nil {
					return item.err
				}
				return unavailable // One feed EOF is not a complete two-feed view.
			}
			if err := publish(eventPrimary, item.raw, head); err != nil {
				return err
			}
		case <-ticker.C:
		}
		if err := publish(eventPoll, nil, head); err != nil {
			return err
		}
	}
}
