package ociproducer

import (
	"context"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"path/filepath"
	"regexp"

	containerd "github.com/containerd/containerd/v2/client"
	"gpu-platform-runtime-native/crihook"
	"gpu-platform-runtime-native/installed"
)

const enrollmentProfile = "gpu-platform-runtime-daemon-enrollment/v1"

var podPattern = regexp.MustCompile(`^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$`)

// FetchOriginalSandboxSpec is called by the ORIGINAL dedicated CRI producer
// after its CID/CNI assignment and BEFORE NewContainer/WithSpec/Task.Create.
// root, Pod UID, member hash and native policy are independent installation/
// original Pod inputs, NEVER selected from an incoming spec or Task request.
// It reuses the same pinned enrollment record/kernel-peer transport. No new
// listener/key/journal, discovery, native effect, default or retry fallback.
// The caller must retain the original sole-creator lease and central gates;
// this metadata reply is not an allocation/fence/native/OS permission.
func FetchOriginalSandboxSpec(ctx context.Context, root, containerID, podUID, memberSHA string, policy crihook.OriginalCreatePolicy) (containerd.NewContainerOpts, error) {
	if ctx == nil || ctx.Err() != nil || root == "/" || !filepath.IsAbs(root) || filepath.Clean(root) != root || !containerPattern.MatchString(containerID) || !podPattern.MatchString(podUID) || !containerPattern.MatchString(memberSHA) || policy.Role != crihook.CPUSandbox || crihook.ValidateOriginalPolicy(policy) != nil {
		return nil, rejected
	}
	conn, err := installed.OpenEnrollmentPinned(ctx, filepath.Join(root, "enrollment"), "k8s.io", podUID)
	if err != nil {
		return nil, rejected
	}
	defer conn.Close()
	return fetchOriginalSandboxSpec(ctx, conn, containerID, podUID, memberSHA, policy)
}

func fetchOriginalSandboxSpec(ctx context.Context, conn *installed.PinnedConnection, containerID, podUID, memberSHA string, policy crihook.OriginalCreatePolicy) (containerd.NewContainerOpts, error) {
	raw, err := fetchOriginalSandboxBytes(ctx, conn, containerID, podUID, memberSHA)
	if err != nil {
		return nil, rejected
	}
	hash := sha256.Sum256(raw)
	return OriginalSandboxSpec("k8s.io", containerID, raw, hex.EncodeToString(hash[:]), policy)
}

func fetchOriginalSandboxBytes(ctx context.Context, conn *installed.PinnedConnection, containerID, podUID, memberSHA string) ([]byte, error) {
	return fetchOriginalSandboxBytesWithNetwork(ctx, conn, containerID, podUID, memberSHA, nil)
}

func fetchOriginalSandboxBytesWithNetwork(ctx context.Context, conn *installed.PinnedConnection, containerID, podUID, memberSHA string, network map[string]interface{}) ([]byte, error) {
	return fetchOriginalSandboxBytesWithImage(ctx, conn, containerID, podUID, memberSHA, network, nil)
}

func fetchOriginalSandboxBytesWithImage(ctx context.Context, conn *installed.PinnedConnection, containerID, podUID, memberSHA string, network, image map[string]interface{}) ([]byte, error) {
	return fetchOriginalSandboxBytesWithUser(ctx, conn, containerID, podUID, memberSHA, network, image, nil)
}

func fetchOriginalSandboxBytesWithUser(ctx context.Context, conn *installed.PinnedConnection, containerID, podUID, memberSHA string, network, image, user map[string]interface{}) ([]byte, error) {
	query := map[string]interface{}{"profile": enrollmentProfile, "operation": "original-oci", "namespace": "k8s.io", "container_id": containerID, "pod_uid": podUID}
	if network != nil {
		query["original_network"] = network
	}
	if image != nil {
		query["original_image"] = image
	}
	if user != nil {
		query["original_user"] = user
	}
	raw, err := json.Marshal(query)
	if err != nil {
		return nil, rejected
	}
	hash := sha256.Sum256(raw)
	reply, err := conn.Exchange(ctx, query, 65536)
	if err != nil || ctx.Err() != nil {
		return nil, rejected
	}
	return originalSandboxReplyBytes(reply, hex.EncodeToString(hash[:]), containerID, memberSHA)
}

func originalSandboxReply(reply map[string]interface{}, requestSHA, containerID, memberSHA string, policy crihook.OriginalCreatePolicy) (containerd.NewContainerOpts, error) {
	raw, err := originalSandboxReplyBytes(reply, requestSHA, containerID, memberSHA)
	if err != nil {
		return nil, rejected
	}
	hash := sha256.Sum256(raw)
	return OriginalSandboxSpec("k8s.io", containerID, raw, hex.EncodeToString(hash[:]), policy)
}

func originalSandboxReplyBytes(reply map[string]interface{}, requestSHA, containerID, memberSHA string) ([]byte, error) {
	if len(reply) != 8 || reply["profile"] != enrollmentProfile || reply["request_sha256"] != requestSHA || reply["state"] != "original-oci" || reply["namespace"] != "k8s.io" || reply["container_id"] != containerID || reply["member_sha256"] != memberSHA {
		return nil, rejected
	}
	encoded, ok := reply["original_oci"].(string)
	if !ok || len(encoded) > 43692 {
		return nil, rejected
	}
	spec, err := base64.StdEncoding.Strict().DecodeString(encoded)
	if err != nil || len(spec) == 0 || len(spec) > 32768 || base64.StdEncoding.EncodeToString(spec) != encoded {
		return nil, rejected
	}
	expected, ok := reply["spec_sha256"].(string)
	if !ok {
		return nil, rejected
	}
	hash := sha256.Sum256(spec)
	if expected != hex.EncodeToString(hash[:]) || !json.Valid(spec) {
		return nil, rejected
	}
	return spec, nil
}
