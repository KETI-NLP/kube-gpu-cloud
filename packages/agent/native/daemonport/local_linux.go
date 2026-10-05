package daemonport

import (
	"context"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"path/filepath"
	"strings"
	"sync"

	"github.com/containerd/containerd/api/types/runc/options"
	"google.golang.org/protobuf/proto"
	"gpu-platform-runtime-native/crihook"
	"gpu-platform-runtime-native/installed"
)

const SupplyProfile = "gpu-platform-runtime-original-daemon-supply/v3"
const SupplyRoot = "/var/lib/gpu-platform/runtime-custody/daemon-supply"

// LocalSource is installed explicitly on the original TaskManager. The SAME
// pinned native record transport reaches its original Python member/owner.
// It never registers an incoming member or supplies allocation/fence authority.
type LocalSource struct{ root string }

func NewLocalSource(root string) (*LocalSource, error) {
	if root == "/" || !filepath.IsAbs(root) || filepath.Clean(root) != root || strings.ContainsRune(root, 0) {
		return nil, Rejected
	}
	return &LocalSource{root: root}, nil // no discovery, bind or enrollment
}

type localSession struct {
	mutex           sync.Mutex
	connection      supplyConnection
	scope           Scope
	policy          crihook.OriginalCreatePolicy
	originalContext context.Context
	sequence        uint64
	lost, closed    bool
}

type supplyConnection interface {
	Bundle() string
	Exchange(context.Context, map[string]interface{}, int) (map[string]interface{}, error)
	Close()
}

func (s *localSession) exchange(ctx context.Context, operation string, extra map[string]interface{}) (map[string]interface{}, error) {
	if s.closed || s.lost || ctx == nil || ctx.Err() != nil {
		return nil, Rejected
	}
	query := map[string]interface{}{"profile": SupplyProfile, "sequence": s.sequence, "operation": operation, "namespace": s.scope.Namespace, "container_id": s.scope.ID}
	for k, v := range extra {
		query[k] = v
	}
	s.sequence++
	raw, err := json.Marshal(query)
	if err != nil {
		s.lost = true
		return nil, Rejected
	}
	hash := sha256.Sum256(raw)
	reply, err := s.connection.Exchange(ctx, query, 65536)
	if err != nil || reply["profile"] != SupplyProfile || reply["request_sha256"] != hex.EncodeToString(hash[:]) || reply["state"] != operation {
		s.lost = true
		return nil, Rejected
	}
	want := 3
	if operation == "begin" {
		want = 5
	}
	if len(reply) != want {
		s.lost = true
		return nil, Rejected
	}
	return reply, nil
}

func (s *LocalSource) Begin(ctx context.Context, scope Scope) (Session, error) {
	if s == nil || ctx == nil || ctx.Err() != nil || !namespacePattern.MatchString(scope.Namespace) || !containerPattern.MatchString(scope.ID) {
		return nil, Rejected
	}
	r, err := readOriginalMember(ctx)
	if err != nil || r.namespace != scope.Namespace || r.id != scope.ID {
		return nil, Rejected
	}
	present, err := installed.RecordPresent(s.root, scope.Namespace, scope.ID)
	if err != nil {
		return nil, Rejected
	}
	expectedRecord := ""
	if !present {
		expectedRecord, err = s.enroll(ctx, r)
		if err != nil {
			return nil, Rejected
		}
	}
	conn, err := installed.OpenPinned(ctx, s.root, scope.Namespace, scope.ID)
	if err != nil {
		return nil, Rejected
	}
	if expectedRecord != "" && conn.RecordSHA256() != expectedRecord {
		conn.Close()
		return nil, Rejected
	}
	member := &localSession{connection: conn, scope: scope, originalContext: ctx}
	failed := true
	defer func() {
		if failed {
			conn.Close()
		}
	}()
	if member.initialize(ctx) != nil {
		return nil, Rejected
	}
	failed = false
	return member, nil
}

const EnrollmentProfile = "gpu-platform-runtime-daemon-enrollment/v1"

func (s *LocalSource) enroll(ctx context.Context, r originalMember) (string, error) {
	conn, err := installed.OpenEnrollmentPinned(ctx, filepath.Join(s.root, "enrollment"), r.namespace, r.podUID)
	if err != nil {
		return "", Rejected
	}
	defer conn.Close()
	query := map[string]interface{}{"profile": EnrollmentProfile, "operation": "enroll", "namespace": r.namespace, "container_id": r.id, "original_container": r.record}
	raw, err := json.Marshal(query)
	if err != nil {
		return "", Rejected
	}
	if current, e := readOriginalMember(ctx); e != nil || !sameOriginalMember(current, r) {
		return "", Rejected
	}
	reply, err := conn.Exchange(ctx, query, 65536)
	if current, e := readOriginalMember(ctx); e != nil || !sameOriginalMember(current, r) {
		return "", Rejected
	}
	h := sha256.Sum256(raw)
	if err != nil || len(reply) != 7 || reply["profile"] != EnrollmentProfile || reply["request_sha256"] != hex.EncodeToString(h[:]) || reply["state"] != "enrolled" || reply["namespace"] != r.namespace || reply["container_id"] != r.id {
		return "", Rejected
	}
	for _, key := range []string{"source_record_sha256", "target_sha256"} {
		value, ok := reply[key].(string)
		if !ok || !containerPattern.MatchString(value) {
			return "", Rejected
		}
	}
	// ACK routes ONLY the same normal Source/Session. It is not permission.
	return reply["source_record_sha256"].(string), nil
}

func (member *localSession) initialize(ctx context.Context) error {
	r, err := readOriginalMember(member.originalContext)
	if err != nil || r.namespace != member.scope.Namespace || r.id != member.scope.ID {
		return Rejected
	}
	reply, err := member.exchange(ctx, "begin", map[string]interface{}{"original_container": r.record})
	if _, currentErr := readOriginalMember(member.originalContext); currentErr != nil {
		member.lost = true
		return Rejected
	}
	if err != nil || reply["role"] != r.role {
		return Rejected
	}
	encoded, ok := reply["options"].(string)
	if !ok || len(encoded) > 43692 {
		return Rejected
	}
	raw, err := base64.StdEncoding.Strict().DecodeString(encoded)
	if err != nil || len(raw) == 0 || len(raw) > 32768 || base64.StdEncoding.EncodeToString(raw) != encoded {
		return Rejected
	}
	opts := new(options.Options)
	if proto.Unmarshal(raw, opts) != nil {
		return Rejected
	}
	member.policy = crihook.OriginalCreatePolicy{Role: r.role, Options: opts}
	if crihook.ValidateOriginalPolicy(member.policy) != nil {
		return Rejected
	}
	return nil
}

func (s *localSession) Current(ctx context.Context) error {
	s.mutex.Lock()
	defer s.mutex.Unlock()
	if s.closed || s.lost || ctx == nil || ctx.Err() != nil {
		return Rejected
	}
	if r, err := readOriginalMember(s.originalContext); err != nil || r.role != s.policy.Role {
		s.lost = true
		return Rejected
	}
	_, err := s.exchange(ctx, "current", nil)
	if r, e := readOriginalMember(s.originalContext); e != nil || r.role != s.policy.Role {
		s.lost = true
		return Rejected
	}
	return err
}

func (s *localSession) Policy() (crihook.OriginalCreatePolicy, error) {
	s.mutex.Lock()
	defer s.mutex.Unlock()
	if s.closed || s.lost || s.policy.Options == nil {
		return crihook.OriginalCreatePolicy{}, Rejected
	}
	return crihook.OriginalCreatePolicy{Role: s.policy.Role, Options: proto.Clone(s.policy.Options).(*options.Options)}, nil
}

func (s *localSession) Publish(ctx context.Context, compiled *crihook.OriginalCreate) error {
	s.mutex.Lock()
	defer s.mutex.Unlock()
	if s.closed || s.lost || ctx == nil || ctx.Err() != nil {
		return Rejected
	}
	if r, err := readOriginalMember(s.originalContext); err != nil || r.role != s.policy.Role {
		s.lost = true
		return Rejected
	}
	if compiled == nil || compiled.Role() != s.policy.Role {
		return Rejected
	}
	r := compiled.Request()
	if r.ID != s.scope.ID || r.Bundle != s.connection.Bundle() {
		return Rejected
	}
	receipt, err := ReadOriginalEndpoint(ctx)
	if err != nil || receipt.Namespace != s.scope.Namespace || receipt.ContainerID != r.ID || receipt.Bundle != r.Bundle {
		return Rejected
	}
	_, err = s.exchange(ctx, "publish", map[string]interface{}{"approved_create": base64.StdEncoding.EncodeToString(compiled.Wire()), "original_endpoint": receipt.record()})
	if r, e := readOriginalMember(s.originalContext); e != nil || r.role != s.policy.Role {
		s.lost = true
		return Rejected
	}
	return err
}

func (s *localSession) Finish(ctx context.Context, outcome error) error {
	s.mutex.Lock()
	defer s.mutex.Unlock()
	if s.closed {
		return Rejected
	}
	defer s.connection.Close()
	// Lost transport is NEVER reconnected/replayed to manufacture an ACK.
	_, err := s.exchange(ctx, "finish", map[string]interface{}{"failed": outcome != nil})
	s.closed = true
	return err
}
