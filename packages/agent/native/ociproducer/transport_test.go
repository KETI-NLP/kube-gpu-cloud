package ociproducer

import (
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"strings"
	"testing"

	"github.com/containerd/containerd/api/types/runc/options"
	"gpu-platform-runtime-native/crihook"
)

func TestOriginalSandboxReplyClosedBindingAndBoundedEncoding(t *testing.T) {
	for _, bad := range []string{"valid", "profile", "request", "state", "namespace", "CID", "member", "extra", "missing", "encoding", "noncanonical", "oversize", "hash", "hash-type", "raw-type", "json"} {
		t.Run(bad, func(t *testing.T) {
			cid, member, request := strings.Repeat("a", 64), strings.Repeat("b", 64), strings.Repeat("c", 64)
			raw := []byte(`{"ociVersion":"1.0.2"}`)
			h := sha256.Sum256(raw)
			reply := map[string]interface{}{"profile": enrollmentProfile, "request_sha256": request, "state": "original-oci", "namespace": "k8s.io", "container_id": cid, "member_sha256": member, "spec_sha256": hex.EncodeToString(h[:]), "original_oci": base64.StdEncoding.EncodeToString(raw)}
			switch bad {
			case "profile":
				reply["profile"] = "foreign"
			case "request":
				reply["request_sha256"] = member
			case "state":
				reply["state"] = "enrolled"
			case "namespace":
				reply["namespace"] = "default"
			case "CID":
				reply["container_id"] = member
			case "member":
				reply["member_sha256"] = cid
			case "extra":
				reply["extra"] = true
			case "missing":
				delete(reply, "spec_sha256")
			case "encoding":
				reply["original_oci"] = "!"
			case "noncanonical":
				reply["original_oci"] = reply["original_oci"].(string) + "\n"
			case "oversize":
				reply["original_oci"] = base64.StdEncoding.EncodeToString([]byte(strings.Repeat(" ", 32769)))
			case "hash":
				reply["spec_sha256"] = cid
			case "hash-type":
				reply["spec_sha256"] = 1
			case "raw-type":
				reply["original_oci"] = 1
			case "json":
				reply["original_oci"] = base64.StdEncoding.EncodeToString([]byte("{"))
			}
			policy := crihook.OriginalCreatePolicy{Role: crihook.CPUSandbox, Options: &options.Options{BinaryName: "/usr/bin/gpu-platform-runtime-cri", Root: "/run/gp-fixture"}}
			opt, err := originalSandboxReply(reply, request, cid, member, policy)
			if bad == "valid" {
				if err != nil || opt == nil {
					t.Fatal("same approved bytes rejected")
				}
			} else if err == nil || opt != nil {
				t.Fatal("foreign reply accepted")
			}
		})
	}
}
