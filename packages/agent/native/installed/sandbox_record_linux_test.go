package installed

import (
	"context"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestSandboxProducerRecordPinsMemberReferenceAndNeverBecomesNativeGrant(t *testing.T) {
	f := setup(t)
	r := f.r
	r.Profile, r.PodUID, r.ContainerID, r.Bundle, r.MemberSHA256 = SandboxProducerRecordProfile, enrollmentPod, "", "", strings.Repeat("a", 64)
	path := filepath.Join(f.root, "k8s.io", enrollmentPod+".json")
	if os.WriteFile(path, canonicalRecord(t, r), 0600) != nil {
		t.Fatal("fixture record")
	}
	conn, err := OpenEnrollmentPinned(context.Background(), f.root, "k8s.io", enrollmentPod)
	if err != nil {
		t.Fatal(err)
	}
	defer conn.Close()
	server, err := f.listener.AcceptUnix()
	if err != nil {
		t.Fatal(err)
	}
	defer server.Close()
	if member, err := conn.SandboxMemberReference(); err != nil || member != r.MemberSHA256 {
		t.Fatal("installed reference not held")
	}
	if _, err := OpenPinned(context.Background(), f.root, "k8s.io", enrollmentPod); err == nil {
		t.Fatal("routing reference became native route")
	}
	r.MemberSHA256 = strings.Repeat("b", 64)
	if os.WriteFile(path, canonicalRecord(t, r), 0600) != nil {
		t.Fatal("fixture replacement")
	}
	if _, err := conn.SandboxMemberReference(); err == nil {
		t.Fatal("reference mutation rebased")
	}
}

func TestSandboxProducerRecordRejectsMissingUnknownOrNoncanonicalReference(t *testing.T) {
	for _, bad := range []string{"empty", "case", "null", "missing", "legacy", "extra", "native"} {
		t.Run(bad, func(t *testing.T) {
			f := setup(t)
			r := f.r
			r.Profile, r.PodUID, r.ContainerID, r.Bundle, r.MemberSHA256 = SandboxProducerRecordProfile, enrollmentPod, "", "", strings.Repeat("a", 64)
			var object map[string]interface{}
			json.Unmarshal(canonicalRecord(t, r), &object)
			switch bad {
			case "empty":
				object["member_sha256"] = ""
			case "case":
				object["member_sha256"] = strings.Repeat("A", 64)
			case "null":
				object["member_sha256"] = nil
			case "missing":
				delete(object, "member_sha256")
			case "legacy":
				object["profile"] = EnrollmentRecordProfile
			case "extra":
				object["allocation_grant"] = true
			case "native":
				object["profile"] = Profile
			}
			raw, _ := json.Marshal(object)
			path := filepath.Join(f.root, "k8s.io", enrollmentPod+".json")
			os.WriteFile(path, raw, 0600)
			if _, err := OpenEnrollmentPinned(context.Background(), f.root, "k8s.io", enrollmentPod); err == nil {
				t.Fatal("invalid installed reference accepted")
			}
		})
	}
}
