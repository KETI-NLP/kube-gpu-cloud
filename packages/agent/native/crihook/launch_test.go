package crihook

import (
	"context"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"github.com/containerd/containerd/api/runtime/task/v3"
	"os"
	"testing"

	"golang.org/x/sys/unix"
	"google.golang.org/protobuf/proto"
)

func TestOriginalLaunchFullRequestHandoffBeforePrepare(t *testing.T) {
	a, b := pair(t)
	approved := approvedRequest(t)
	wire, _ := proto.Marshal(approved)
	done := make(chan struct{})
	go func() {
		defer close(done)
		buffer := make([]byte, 4096)
		n, _ := b.Read(buffer)
		var query map[string]interface{}
		json.Unmarshal(buffer[:n], &query)
		if len(query) != 2 || query["profile"] != LaunchProfile || query["container_id"] != fixed.ID {
			t.Error("incoming request became approval input")
		}
		hash := sha256.Sum256(buffer[:n])
		raw, _ := canonical(map[string]interface{}{"profile": LaunchProfile, "container_id": fixed.ID, "request_sha256": hex.EncodeToString(hash[:]), "approved_create": base64.StdEncoding.EncodeToString(wire), "origin": "retained-group"})
		b.Write(raw)
	}()
	h, owner, err := LoadOriginalLaunch(context.Background(), a, fixed, func() error { return nil })
	if err != nil || h == nil || !h.nativeApproved || owner.attempt {
		t.Fatal("original snapshot did not precede preparation", err)
	}
	changed := proto.Clone(approved).(*task.CreateTaskRequest)
	changed.Options = nil
	effects := 0
	if _, err := h.UnaryServerInterceptor()(context.Background(), nativeUnmarshal(changed), info, func(context.Context, func(interface{}) error) (interface{}, error) { effects++; return nil, nil }); err != rejected || effects != 0 || owner.attempt {
		t.Fatal("unapproved first request reached original owner/native")
	}
	owner.Close()
	<-done
}

func TestOriginalLaunchMalformedForeignRightsAndRevocation(t *testing.T) {
	for _, name := range []string{"json", "extra", "duplicate", "profile", "cid", "digest", "origin", "base64", "wire", "foreign-request", "default-binary", "oversize", "rights", "eof", "revoked"} {
		t.Run(name, func(t *testing.T) {
			a, b := pair(t)
			r := approvedRequest(t)
			if name == "foreign-request" {
				r.Bundle = "/foreign"
			}
			if name == "default-binary" {
				r.Options = nil
			}
			wire, _ := proto.Marshal(r)
			if name == "wire" {
				wire = []byte{0x08, 0x80}
			}
			current := true
			done := make(chan struct{})
			go func() {
				defer close(done)
				buffer := make([]byte, 4096)
				n, _ := b.Read(buffer)
				if name == "eof" {
					b.Close()
					return
				}
				hash := sha256.Sum256(buffer[:n])
				v := map[string]interface{}{"profile": LaunchProfile, "container_id": fixed.ID, "request_sha256": hex.EncodeToString(hash[:]), "approved_create": base64.StdEncoding.EncodeToString(wire), "origin": "retained-group"}
				switch name {
				case "extra":
					v["adopt"] = true
				case "profile":
					v["profile"] = "other"
				case "cid":
					v["container_id"] = "other"
				case "digest":
					v["request_sha256"] = "other"
				case "origin":
					delete(v, "origin") // No older/default Connect fallback.
				case "base64":
					v["approved_create"] = "invalid!"
				}
				raw, _ := canonical(v)
				if name == "json" {
					raw = []byte("{")
				}
				if name == "duplicate" {
					raw = append([]byte(`{"profile":"other",`), raw[1:]...)
				}
				if name == "oversize" {
					raw = make([]byte, launchLimit+1)
				}
				if name == "rights" {
					f, _ := os.Open(os.DevNull)
					defer f.Close()
					b.WriteMsgUnix(raw, unix.UnixRights(int(f.Fd())), nil)
				} else {
					b.Write(raw)
				}
			}()
			checks := 0
			h, owner, err := LoadOriginalLaunch(context.Background(), a, fixed, func() error {
				checks++
				if name == "revoked" && checks >= 3 {
					current = false
				}
				if !current {
					return rejected
				}
				return nil
			})
			if err != rejected || h != nil || owner != nil {
				t.Fatal("foreign launch accepted")
			}
			<-done
		})
	}
}
