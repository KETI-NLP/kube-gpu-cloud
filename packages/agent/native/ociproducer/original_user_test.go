package ociproducer

import (
	"encoding/json"
	"github.com/opencontainers/runtime-spec/specs-go"
	"reflect"
	"testing"
)

func TestOriginalNumericUserFromOriginalPodNotIncomingOCI(t *testing.T) {
	for _, bad := range []string{"valid", "fallback", "named-override", "legacy", "negative", "large", "bool", "partial", "named-fallback", "UID-only", "leading-zero", "duplicate", "group-negative", "group-large"} {
		t.Run(bad, func(t *testing.T) {
			image := "65535:65535"
			body := `{"run_as_user":{"value":10001},"run_as_group":{"value":10001},"supplemental_groups":[10001]}`
			good := true
			switch bad {
			case "fallback":
				body = `{}`
			case "named-override":
				image = "unused-name"
			case "legacy":
				image = "0:0"
				body = `{}`
			case "negative":
				body = `{"run_as_user":{"value":-1},"run_as_group":{"value":10001}}`
				good = false
			case "large":
				body = `{"run_as_user":{"value":2147483648},"run_as_group":{"value":10001}}`
				good = false
			case "bool":
				body = `{"run_as_user":{"value":true},"run_as_group":{"value":10001}}`
				good = false
			case "partial":
				body = `{"run_as_user":{"value":10001}}`
				good = false
			case "named-fallback":
				image = "name"
				body = `{}`
				good = false
			case "UID-only":
				image = "65535"
				body = `{}`
				good = false
			case "leading-zero":
				image = "01:2"
				body = `{}`
				good = false
			case "duplicate":
				body = `{"supplemental_groups":[1,1]}`
				good = false
			case "group-negative":
				body = `{"supplemental_groups":[-1]}`
				good = false
			case "group-large":
				body = `{"supplemental_groups":[2147483648]}`
				good = false
			}
			frame, user, err := originalUserIdentity(image, []byte(body))
			if (err == nil) != good {
				t.Fatal("original numeric policy validation")
			}
			if bad == "legacy" && (frame != nil || user != nil) {
				t.Fatal("legacy bytes changed")
			}
			if bad == "valid" && (!reflect.DeepEqual(user, &specs.User{UID: 10001, GID: 10001, AdditionalGids: []uint32{10001}}) || len(frame) != 5) {
				t.Fatal("wrong original numeric user")
			}
		})
	}
}

func TestOriginalNumericUserMatchesExactOriginalProcess(t *testing.T) {
	expected := &specs.User{UID: 10001, GID: 10001, AdditionalGids: []uint32{10001}}
	for _, bad := range []string{"valid", "UID", "GID", "groups", "username", "umask"} {
		t.Run(bad, func(t *testing.T) {
			user := *expected
			switch bad {
			case "UID":
				user.UID = 0
			case "GID":
				user.GID = 0
			case "groups":
				user.AdditionalGids = []uint32{0}
			case "username":
				user.Username = "name"
			case "umask":
				v := uint32(0)
				user.Umask = &v
			}
			raw, _ := json.Marshal(specs.Spec{Process: &specs.Process{User: user}})
			if (matchOriginalUser(raw, expected) == nil) != (bad == "valid") {
				t.Fatal("adopted foreign process user")
			}
		})
	}
}
