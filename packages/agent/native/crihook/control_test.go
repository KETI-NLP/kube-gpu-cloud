package crihook

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"net"
	"os"
	"sync"
	"testing"

	"golang.org/x/sys/unix"
)

func pair(t *testing.T) (*net.UnixConn, *net.UnixConn) {
	t.Helper()
	fds, err := unix.Socketpair(unix.AF_UNIX, unix.SOCK_SEQPACKET|unix.SOCK_CLOEXEC, 0)
	if err != nil {
		t.Fatal(err)
	}
	values := []*net.UnixConn{}
	for _, fd := range fds {
		f := os.NewFile(uintptr(fd), "original-fixture-channel")
		conn, err := net.FileConn(f)
		f.Close()
		if err != nil {
			t.Fatal(err)
		}
		values = append(values, conn.(*net.UnixConn))
	}
	t.Cleanup(func() {
		for _, c := range values {
			c.Close()
		}
	})
	return values[0], values[1]
}

func TestOriginalControlSameConnectionChecksAndFinish(t *testing.T) {
	a, b := pair(t)
	var wg sync.WaitGroup
	wg.Add(1)
	go func() {
		defer wg.Done()
		for seq := 0; seq < 4; seq++ {
			buffer := make([]byte, 4096)
			n, err := b.Read(buffer)
			if err != nil {
				t.Error(err)
				return
			}
			var query map[string]interface{}
			if json.Unmarshal(buffer[:n], &query) != nil {
				t.Error("bad query")
				return
			}
			op := query["operation"]
			state := "checked"
			if seq == 0 {
				state = "prepared"
			}
			if seq == 3 {
				state = "finished"
			}
			hash := sha256.Sum256(buffer[:n])
			response, _ := canonical(map[string]interface{}{"profile": ControlProfile, "sequence": seq, "operation": op, "request_sha256": hex.EncodeToString(hash[:]), "state": state})
			b.Write(response)
		}
	}()
	current := 0
	owner, err := NewOriginalControl(a, fixed, func() error { current++; return nil })
	if err != nil {
		t.Fatal(err)
	}
	s, err := owner.Prepare(context.Background(), fixed)
	if err != nil {
		t.Fatal(err)
	}
	if s.Check(context.Background()) != nil || s.Check(context.Background()) != nil || s.Close() != nil || s.Close() != nil {
		t.Fatal("original lifetime failed")
	}
	if _, err := owner.Prepare(context.Background(), fixed); err != rejected {
		t.Fatal("connection rediscovered/replayed")
	}
	wg.Wait()
	if current < 9 {
		t.Fatal("current not rechecked around I/O")
	}
}

func TestControlMalformedLostRevokedAndRightsNeverNativeFallback(t *testing.T) {
	for _, name := range []string{"json", "duplicate", "extra", "sequence", "profile", "digest", "state", "oversize", "eof", "rights", "revoked"} {
		t.Run(name, func(t *testing.T) {
			a, b := pair(t)
			revoked := false
			var mutex sync.Mutex
			done := make(chan struct{})
			go func() {
				defer close(done)
				buffer := make([]byte, 4096)
				n, err := b.Read(buffer)
				if err != nil {
					return
				}
				if name == "eof" {
					b.Close()
					return
				}
				hash := sha256.Sum256(buffer[:n])
				response := map[string]interface{}{"profile": ControlProfile, "sequence": 0, "operation": "prepare", "request_sha256": hex.EncodeToString(hash[:]), "state": "prepared"}
				switch name {
				case "extra":
					response["extra"] = true
				case "sequence":
					response["sequence"] = 1
				case "profile":
					response["profile"] = "other"
				case "digest":
					response["request_sha256"] = "wrong"
				case "state":
					response["state"] = "finished"
				case "revoked":
					mutex.Lock()
					revoked = true
					mutex.Unlock()
				}
				raw, _ := canonical(response)
				if name == "json" {
					raw = []byte("{")
				}
				if name == "duplicate" {
					raw = append([]byte(`{"profile":"other",`), raw[1:]...)
				}
				if name == "oversize" {
					raw = make([]byte, 4097)
				}
				if name == "rights" {
					file, err := os.Open(os.DevNull)
					if err != nil {
						return
					}
					defer file.Close()
					b.WriteMsgUnix(raw, unix.UnixRights(int(file.Fd())), nil)
				} else {
					b.Write(raw)
				}
			}()
			owner, err := NewOriginalControl(a, fixed, func() error {
				mutex.Lock()
				defer mutex.Unlock()
				if revoked {
					return rejected
				}
				return nil
			})
			if err != nil {
				t.Fatal(err)
			}
			_, err = owner.Prepare(context.Background(), fixed)
			if err != rejected {
				t.Fatal("bad ACK accepted")
			}
			if _, err := owner.Prepare(context.Background(), fixed); err != rejected {
				t.Fatal("uncertainty retried")
			}
			owner.Close()
			<-done
		})
	}
}
