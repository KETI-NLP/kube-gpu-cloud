package daemonport

// Real pinned kernel IPC and immutable records. The peer is a METADATA fixture,
// not the installed Python CPU owner or native permission/deadline provider.
import (
	"context"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"net"
	"os"
	"path/filepath"
	"strconv"
	"strings"
	"testing"
	"time"

	"golang.org/x/sys/unix"
	"google.golang.org/protobuf/proto"
	"gpu-platform-runtime-native/crihook"
	"gpu-platform-runtime-native/installed"
)

func TestMain(m *testing.M) {
	// Only this disposable go-test ELF: the host umask otherwise makes it
	// group-writable. Keep the production pinned executable policy unchanged.
	exe, err := os.Executable()
	if err != nil || os.Chmod(exe, 0755) != nil {
		os.Exit(2)
	}
	os.Exit(m.Run())
}

func kernelPauseRecord(t *testing.T) (string, string, installed.Record, *net.UnixListener, []byte) {
	t.Helper()
	root := t.TempDir()
	if os.Chmod(root, 0700) != nil || os.Mkdir(filepath.Join(root, "k8s.io"), 0700) != nil {
		t.Fatal("private directory")
	}
	endpoint := filepath.Join(root, "owner.sock")
	listener, err := net.ListenUnix("unixpacket", &net.UnixAddr{Name: endpoint, Net: "unixpacket"})
	if err != nil {
		t.Fatal(err)
	}
	t.Cleanup(func() { listener.Close() })
	os.Chmod(endpoint, 0600)
	pin := func(s *unix.Stat_t) installed.Pin {
		return installed.Pin{Device: s.Dev, Inode: s.Ino, Owner: s.Uid, Group: s.Gid, Mode: s.Mode}
	}
	var parent, socket unix.Stat_t
	if unix.Stat(root, &parent) != nil || unix.Lstat(endpoint, &socket) != nil {
		t.Fatal("pins")
	}
	boot, _ := os.ReadFile("/proc/sys/kernel/random/boot_id")
	exe, _ := os.ReadFile("/proc/self/exe")
	status, _ := os.ReadFile("/proc/self/stat")
	fields := strings.Fields(string(status)[strings.LastIndex(string(status), ")")+2:])
	ticks, err := strconv.ParseUint(fields[19], 10, 64)
	if err != nil {
		t.Fatal(err)
	}
	h := sha256.Sum256(exe)
	r := installed.Record{Profile: installed.Profile, Namespace: scope().Namespace, ContainerID: scope().ID, Bundle: filepath.Join(root, "bundle", scope().ID), Endpoint: endpoint, Parent: pin(&parent), Socket: installed.SocketPin{Pin: pin(&socket), ChangedNS: socket.Ctim.Nano()}, PeerPID: os.Getpid(), PeerStartTicks: ticks, PeerBootID: strings.TrimSpace(string(boot)), PeerExecutableSHA256: hex.EncodeToString(h[:])}
	for i, name := range []string{"mnt", "pid", "user"} {
		var s unix.Stat_t
		if unix.Stat("/proc/self/ns/"+name, &s) != nil {
			t.Fatal("namespace")
		}
		r.PeerNamespaces[i] = pin(&s)
	}
	raw, err := json.Marshal(r)
	if err != nil {
		t.Fatal(err)
	}
	var record map[string]interface{}
	decoder := json.NewDecoder(strings.NewReader(string(raw)))
	decoder.UseNumber()
	if decoder.Decode(&record) != nil {
		t.Fatal("record")
	}
	raw, err = json.Marshal(record)
	if err != nil {
		t.Fatal(err)
	}
	path := filepath.Join(root, "k8s.io", scope().ID+".json")
	if os.WriteFile(path, raw, 0600) != nil {
		t.Fatal("record write")
	}
	return root, path, r, listener, raw
}

func TestPauseLocalSourceRealPinnedKernelTransportWholeWireAndLoss(t *testing.T) {
	for _, loss := range []string{"success", "GPU-reply", "record-replaced", "begin-EOF", "publish-EOF"} {
		t.Run(loss, func(t *testing.T) {
			root, path, record, listener, original := kernelPauseRecord(t)
			done := make(chan error, 1)
			go func() {
				channel, err := listener.AcceptUnix()
				if err != nil {
					done <- err
					return
				}
				defer channel.Close()
				channel.SetDeadline(time.Now().Add(5 * time.Second))
				for sequence := 0; ; sequence++ {
					buffer := make([]byte, 65536)
					n, err := channel.Read(buffer)
					if err != nil {
						done <- nil
						return
					}
					var query map[string]interface{}
					if json.Unmarshal(buffer[:n], &query) != nil {
						done <- Rejected
						return
					}
					operation := query["operation"]
					if query["profile"] != SupplyProfile || query["namespace"] != scope().Namespace || query["container_id"] != scope().ID || query["sequence"] != float64(sequence) {
						done <- Rejected
						return
					}
					if sequence == 0 && (operation != "begin" || len(query["original_container"].(map[string]interface{})) != 9 || query["original_container"].(map[string]interface{})["kind"] != "sandbox") {
						done <- Rejected
						return
					}
					if (loss == "begin-EOF" && operation == "begin") || (loss == "publish-EOF" && operation == "publish") {
						done <- nil
						return
					}
					h := sha256.Sum256(buffer[:n])
					reply := map[string]interface{}{"profile": SupplyProfile, "request_sha256": hex.EncodeToString(h[:]), "state": operation}
					if operation == "begin" {
						wire, _ := proto.Marshal(fresh().policy.Options)
						role := crihook.CPUSandbox
						if loss == "GPU-reply" {
							role = crihook.GPUApplication
						}
						reply["role"] = role
						reply["options"] = base64.StdEncoding.EncodeToString(wire)
						if loss == "record-replaced" {
							if os.WriteFile(path, original, 0600) != nil {
								done <- Rejected
								return
							}
						}
					}
					if operation == "publish" {
						policy := fresh().policy
						policy.Role = crihook.CPUSandbox
						approved, err := crihook.CompileOriginalCreate(crihook.Target{ID: scope().ID, Bundle: record.Bundle}, finalized(fresh()), policy)
						if err != nil || query["approved_create"] != base64.StdEncoding.EncodeToString(approved.Wire()) {
							done <- Rejected
							return
						}
					}
					raw, _ := json.Marshal(reply)
					if _, err := channel.Write(raw); err != nil {
						done <- nil
						return
					}
					if operation == "finish" {
						done <- nil
						return
					}
				}
			}()
			ctx, _, _ := sandboxContextFixture(t)
			source, err := NewLocalSource(root)
			if err != nil {
				t.Fatal(err)
			}
			pending, err := Begin(ctx, source, scope())
			if loss == "GPU-reply" || loss == "record-replaced" || loss == "begin-EOF" {
				if err != Rejected || pending != nil {
					t.Fatal("invalid original source admitted")
				}
			} else {
				if err != nil {
					t.Fatal(err)
				}
				endpoint := OriginalEndpointReceipt{scope().Namespace, scope().ID, record.Bundle, "unix:///run/original/shim", 3}
				frame := context.WithValue(ctx, endpointKey{}, endpoint)
				err = pending.Prepare(frame, record.Bundle, finalized(fresh()))
				if loss == "publish-EOF" {
					if err != Rejected || pending.Prepare(frame, record.Bundle, finalized(fresh())) != Rejected {
						t.Fatal("lost publication retried")
					}
					pending.Finish(ctx, Rejected)
				} else if err != nil || pending.Finish(ctx, nil) != nil {
					t.Fatal("whole original wire or drain lost")
				}
			}
			select {
			case err := <-done:
				if err != nil {
					t.Fatal(err)
				}
			case <-time.After(5 * time.Second):
				t.Fatal("metadata fixture did not drain")
			}
			if loss != "record-replaced" {
				after, _ := os.ReadFile(path)
				if string(after) != string(original) {
					t.Fatal("original record overwritten")
				}
			}
		})
	}
}
