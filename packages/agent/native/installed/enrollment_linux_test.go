package installed

import (
	"context"
	"encoding/json"
	"os"
	"path/filepath"
	"testing"
)

const enrollmentPod = "11111111-1111-4111-8111-111111111111"

func TestEnrollmentRecordIsPodRoutingNotCIDOrBundleAndRetainsSamePeer(t *testing.T) {
	f := setup(t)
	r := f.r
	r.Profile, r.PodUID, r.ContainerID, r.Bundle = EnrollmentRecordProfile, enrollmentPod, "", ""
	path := filepath.Join(f.root, "k8s.io", enrollmentPod+".json")
	raw := canonicalRecord(t, r)
	var object map[string]interface{}
	json.Unmarshal(raw, &object)
	if len(object) != 11 || object["container_id"] != nil || object["bundle"] != nil {
		t.Fatal("fake CID/bundle appeared in Pod routing")
	}
	if os.WriteFile(path, raw, 0600) != nil {
		t.Fatal("fixture record")
	}
	conn, err := OpenEnrollmentPinned(context.Background(), f.root, "k8s.io", enrollmentPod)
	if err != nil || conn.Bundle() != "" || conn.RecordSHA256() != digest(raw) {
		t.Fatal("original held peer or raw digest lost")
	}
	defer conn.Close()
	server, err := f.listener.AcceptUnix()
	if err != nil {
		t.Fatal("original peer accept")
	}
	defer server.Close()
	if _, err := OpenPinned(context.Background(), f.root, "k8s.io", enrollmentPod); err == nil {
		t.Fatal("enrollment record used as an execution member")
	}
	if _, err := OpenEnrollmentPinned(context.Background(), f.root, "k8s.io", testID); err == nil {
		t.Fatal("CID record used as Pod declaration")
	}
}

func TestClosedEnrollmentRecordNeverAdoptsCIDBundleOrUnknownFields(t *testing.T) {
	for _, bad := range []string{"CID", "bundle", "pod", "extra", "missing", "profile", "null", "duplicate", "noncanonical"} {
		t.Run(bad, func(t *testing.T) {
			f := setup(t)
			r := f.r
			r.Profile, r.PodUID, r.ContainerID, r.Bundle = EnrollmentRecordProfile, enrollmentPod, "", ""
			var object map[string]interface{}
			json.Unmarshal(canonicalRecord(t, r), &object)
			switch bad {
			case "CID":
				object["container_id"] = testID
			case "bundle":
				object["bundle"] = f.r.Bundle
			case "pod":
				object["pod_uid"] = "22222222-2222-4222-8222-222222222222"
			case "extra":
				object["allocation_current"] = true
			case "missing":
				delete(object, "peer_boot_id")
			case "profile":
				object["profile"] = Profile
			case "null":
				object["pod_uid"] = nil
			}
			raw, _ := json.Marshal(object)
			if bad == "duplicate" {
				raw = append([]byte(`{"pod_uid":"foreign",`), raw[1:]...)
			}
			if bad == "noncanonical" {
				raw = append(raw, '\n')
			}
			path := filepath.Join(f.root, "k8s.io", enrollmentPod+".json")
			if os.WriteFile(path, raw, 0600) != nil {
				t.Fatal("fixture record")
			}
			if _, err := OpenEnrollmentPinned(context.Background(), f.root, "k8s.io", enrollmentPod); err == nil {
				t.Fatal("invalid declaration accepted")
			}
		})
	}
}

func TestPresentUnsafeOrStaleCIDRecordNeverBecomesEnrollmentAbsence(t *testing.T) {
	for _, state := range []string{"valid", "missing", "empty", "symlink", "directory", "namespace-public"} {
		t.Run(state, func(t *testing.T) {
			f := setup(t)
			if state != "valid" && state != "namespace-public" {
				if os.Remove(f.path) != nil {
					t.Fatal("fixture unlink")
				}
			}
			switch state {
			case "empty":
				os.WriteFile(f.path, nil, 0600)
			case "symlink":
				os.Symlink(filepath.Join(f.root, "retained"), f.path)
			case "directory":
				os.Mkdir(f.path, 0700)
			case "namespace-public":
				os.Chmod(filepath.Dir(f.path), 0755)
			}
			present, err := RecordPresent(f.root, "k8s.io", testID)
			if state == "namespace-public" {
				if err == nil {
					t.Fatal("public directory treated as missing")
				}
				return
			}
			if err != nil || present != (state != "missing") {
				t.Fatal("unsafe/stale existing record permitted enrollment fallback")
			}
		})
	}
}
