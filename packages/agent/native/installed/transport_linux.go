package installed

import (
	"context"
	"encoding/hex"
	"net"
	"sync"

	"gpu-platform-runtime-native/crihook"
)

// PinnedConnection reuses the SAME installation record, SO_PEERPIDFD and
// incarnation/ELF/namespace checks as native launch. No dialing fallback or
// first-request enrollment. Callers own ONLY this connection/held pidfd.
type PinnedConnection struct {
	mutex      sync.Mutex
	connection *net.UnixConn
	peer       *heldPeer
	bundle     string
	closed     bool
}

func OpenPinned(ctx context.Context, root, namespace, id string) (*PinnedConnection, error) {
	if ctx == nil || ctx.Err() != nil {
		return nil, rejected
	}
	r, err := load(root, namespace, id)
	if err != nil {
		return nil, rejected
	}
	return openPinnedRecord(ctx, r)
}

// OpenEnrollmentPinned uses a DIFFERENT closed Pod UID routing record, with
// the SAME held kernel/record transport checks. No fake CID/bundle or grant.
func OpenEnrollmentPinned(ctx context.Context, root, namespace, podUID string) (*PinnedConnection, error) {
	if ctx == nil || ctx.Err() != nil {
		return nil, rejected
	}
	r, err := loadScope(root, namespace, podUID, true)
	if err != nil {
		return nil, rejected
	}
	return openPinnedRecord(ctx, r)
}

func openPinnedRecord(ctx context.Context, r *retainedRecord) (*PinnedConnection, error) {
	conn, peer, err := connect(ctx, r)
	if err != nil {
		return nil, rejected
	}
	return &PinnedConnection{connection: conn, peer: peer, bundle: r.Bundle}, nil
}

func (p *PinnedConnection) Bundle() string {
	if p == nil {
		return ""
	}
	return p.bundle // routing only, immutable after installation load
}

func (p *PinnedConnection) RecordSHA256() string {
	if p == nil || p.peer == nil || p.peer.record == nil {
		return ""
	}
	return hex.EncodeToString(p.peer.record.hash[:])
}

// SandboxMemberReference is independent installer metadata from the SAME
// held/current record, never an incoming OCI/annotation or reply approval.
// It grants no native/OS/allocation rights; the original source gates remain.
func (p *PinnedConnection) SandboxMemberReference() (string, error) {
	if p == nil {
		return "", rejected
	}
	p.mutex.Lock()
	defer p.mutex.Unlock()
	if p.closed || p.peer == nil || p.peer.record == nil || p.peer.current() != nil || p.peer.record.Profile != SandboxProducerRecordProfile || !cidPattern.MatchString(p.peer.record.MemberSHA256) {
		return "", rejected
	}
	return p.peer.record.MemberSHA256, nil
}

func (p *PinnedConnection) Exchange(ctx context.Context, query map[string]interface{}, limit int) (map[string]interface{}, error) {
	if p == nil {
		return nil, rejected
	}
	p.mutex.Lock()
	defer p.mutex.Unlock()
	if p.closed {
		return nil, rejected
	}
	return crihook.ExchangeOriginal(ctx, p.connection, query, limit, p.peer.current)
}

func (p *PinnedConnection) Close() {
	if p == nil {
		return
	}
	p.mutex.Lock()
	defer p.mutex.Unlock()
	if !p.closed {
		p.closed = true
		p.connection.Close()
		p.peer.close()
	}
}
