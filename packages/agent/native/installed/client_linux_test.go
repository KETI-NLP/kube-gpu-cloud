package installed

import (
	"bufio"
	"context"
	"encoding/base64"
	"encoding/json"
	"io"
	"net"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/containerd/containerd/api/runtime/task/v3"
	"github.com/containerd/containerd/api/types/runc/options"
	"golang.org/x/sys/unix"
	"google.golang.org/protobuf/proto"
	"google.golang.org/protobuf/types/known/anypb"
	"gpu-platform-runtime-native/crihook"
)

const testID = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"

func TestMain(m *testing.M) {
	// go test's temporary executable inherits the host umask (here 0775).
	// Fix only THIS disposable fixture ELF; never weaken production file policy.
	exe, err := os.Executable()
	if err != nil || os.Chmod(exe, 0755) != nil {
		os.Exit(2)
	}
	os.Exit(m.Run())
}

func canonicalRecord(t *testing.T, r Record) []byte {
	t.Helper()
	raw, e := json.Marshal(r)
	if e != nil {
		t.Fatal(e)
	}
	var object map[string]interface{}
	d := json.NewDecoder(strings.NewReader(string(raw)))
	d.UseNumber()
	if d.Decode(&object) != nil {
		t.Fatal("record")
	}
	raw, e = json.Marshal(object)
	if e != nil {
		t.Fatal(e)
	}
	return raw
}

type fixture struct {
	root, path string
	r          Record
	listener   *net.UnixListener
}

func setup(t *testing.T) fixture {
	t.Helper()
	root := t.TempDir()
	if os.Chmod(root, 0700) != nil {
		t.Fatal("root")
	}
	dir := filepath.Join(root, "k8s.io")
	if os.Mkdir(dir, 0700) != nil {
		t.Fatal("namespace")
	}
	endpoint := filepath.Join(root, "owner.sock")
	listener, e := net.ListenUnix("unixpacket", &net.UnixAddr{Name: endpoint, Net: "unixpacket"})
	if e != nil {
		t.Fatal(e)
	}
	t.Cleanup(func() { listener.Close() })
	os.Chmod(endpoint, 0600)
	var parent, socket unix.Stat_t
	unix.Stat(root, &parent)
	unix.Lstat(endpoint, &socket)
	start, e := ticks(os.Getpid())
	if e != nil {
		t.Fatal(e)
	}
	boot, e := bounded("/proc/sys/kernel/random/boot_id", 64)
	if e != nil {
		t.Fatal(e)
	}
	exe, e := bounded("/proc/self/exe", 64<<20)
	if e != nil {
		t.Fatal(e)
	}
	r := Record{Profile: Profile, Namespace: "k8s.io", ContainerID: testID, Bundle: "/original/" + testID, Endpoint: endpoint, Parent: pin(&parent), Socket: SocketPin{pin(&socket), socket.Ctim.Nano()}, PeerPID: os.Getpid(), PeerStartTicks: start, PeerBootID: strings.TrimSpace(string(boot)), PeerExecutableSHA256: digest(exe)}
	for i, name := range []string{"mnt", "pid", "user"} {
		var s unix.Stat_t
		if unix.Stat("/proc/self/ns/"+name, &s) != nil {
			t.Fatal("ns")
		}
		r.PeerNamespaces[i] = pin(&s)
	}
	path := filepath.Join(dir, testID+".json")
	if os.WriteFile(path, canonicalRecord(t, r), 0600) != nil {
		t.Fatal("record")
	}
	return fixture{root, path, r, listener}
}

func TestRecordClosedCanonicalRoutingAndPins(t *testing.T) {
	for _, name := range []string{"valid", "missing", "extra", "duplicate", "whitespace", "null", "namespace", "cid", "bundle", "endpoint", "default-parent", "pid", "ticks", "boot", "elf", "ns", "short-ns", "extra-ns", "missing-pin-field", "file-mode", "hardlink", "symlink", "directory-mode", "socket-mode", "file-replaced", "parent-replaced", "socket-replaced"} {
		t.Run(name, func(t *testing.T) {
			f := setup(t)
			r := f.r
			raw := canonicalRecord(t, r)
			switch name {
			case "missing":
				raw = []byte(`{}`)
			case "extra":
				raw = append([]byte(`{"approve":true,`), raw[1:]...)
			case "duplicate":
				raw = append([]byte(`{"profile":"other",`), raw[1:]...)
			case "whitespace":
				raw = append(raw, '\n')
			case "null":
				raw = []byte(strings.Replace(string(raw), `"peer_pid":`+strings.TrimSpace(strings.Split(strings.Split(string(raw), `"peer_pid":`)[1], ",")[0]), `"peer_pid":null`, 1))
			case "namespace":
				r.Namespace = "other"
				raw = canonicalRecord(t, r)
			case "cid":
				r.ContainerID = strings.Repeat("b", 64)
				raw = canonicalRecord(t, r)
			case "bundle":
				r.Bundle = "/tmp/other"
				raw = canonicalRecord(t, r)
			case "endpoint":
				r.Endpoint = "relative"
				raw = canonicalRecord(t, r)
			case "default-parent":
				r.Parent = Pin{}
				raw = canonicalRecord(t, r)
			case "pid":
				r.PeerPID = 0
				raw = canonicalRecord(t, r)
			case "ticks":
				r.PeerStartTicks = 0
				raw = canonicalRecord(t, r)
			case "boot":
				r.PeerBootID = "other"
				raw = canonicalRecord(t, r)
			case "elf":
				r.PeerExecutableSHA256 = "default"
				raw = canonicalRecord(t, r)
			case "ns":
				r.PeerNamespaces[0] = Pin{}
				raw = canonicalRecord(t, r)
			case "short-ns", "extra-ns", "missing-pin-field":
				var object map[string]interface{}
				d := json.NewDecoder(strings.NewReader(string(raw)))
				d.UseNumber()
				d.Decode(&object)
				if name == "missing-pin-field" {
					delete(object["parent"].(map[string]interface{}), "owner")
				} else {
					ns := object["peer_namespaces"].([]interface{})
					if name == "short-ns" {
						object["peer_namespaces"] = ns[:2]
					} else {
						object["peer_namespaces"] = append(ns, ns[0])
					}
				}
				raw, _ = json.Marshal(object)
			}
			os.WriteFile(f.path, raw, 0600)
			switch name {
			case "file-mode":
				os.Chmod(f.path, 0644)
			case "hardlink":
				os.Link(f.path, f.path+".link")
			case "symlink":
				os.Rename(f.path, f.path+".original")
				os.Symlink(f.path+".original", f.path)
			case "directory-mode":
				os.Chmod(filepath.Dir(f.path), 0755)
			case "socket-mode":
				os.Chmod(f.r.Endpoint, 0666)
			}
			loaded, e := load(f.root, "k8s.io", testID)
			if name == "valid" {
				if e != nil || loaded.current() != nil {
					t.Fatal("valid record", e)
				}
				return
			}
			if strings.HasSuffix(name, "replaced") {
				if e != nil {
					t.Fatal(e)
				}
				switch name {
				case "file-replaced":
					os.Rename(f.path, f.path+".old")
					os.WriteFile(f.path, raw, 0600)
				case "parent-replaced":
					os.Rename(f.root, f.root+".old")
					t.Cleanup(func() { os.Rename(f.root+".old", f.root) })
					os.Mkdir(f.root, 0700)
				case "socket-replaced":
					f.listener.Close()
					replacement, err := net.ListenUnix("unixpacket", &net.UnixAddr{Name: f.r.Endpoint, Net: "unixpacket"})
					if err != nil {
						t.Fatal(err)
					}
					defer replacement.Close()
					os.Chmod(f.r.Endpoint, 0600)
				}
				if loaded.current() == nil {
					t.Fatal("rebased replaced installation")
				}
				return
			}
			if e == nil && loaded.current() == nil {
				t.Fatal("accepted invalid record")
			}
		})
	}
}

func TestHeldKernelPeerCurrentAndClose(t *testing.T) {
	for _, name := range []string{"valid", "wrong-pid", "wrong-start", "wrong-boot", "wrong-elf", "wrong-ns", "record-changed", "closed"} {
		t.Run(name, func(t *testing.T) {
			f := setup(t)
			r := f.r
			switch name {
			case "wrong-pid":
				r.PeerPID++
			case "wrong-start":
				r.PeerStartTicks++
			case "wrong-boot":
				r.PeerBootID = strings.Repeat("0", 36)
			case "wrong-elf":
				r.PeerExecutableSHA256 = strings.Repeat("0", 64)
			case "wrong-ns":
				r.PeerNamespaces[0].Inode++
			}
			os.WriteFile(f.path, canonicalRecord(t, r), 0600)
			loaded, e := load(f.root, "k8s.io", testID)
			if e != nil {
				t.Fatal(e)
			}
			conn, p, e := connect(context.Background(), loaded)
			if strings.HasPrefix(name, "wrong") {
				if e == nil {
					conn.Close()
					p.close()
					t.Fatal("foreign incarnation")
				}
				return
			}
			if e != nil {
				t.Fatal("kernel peer", e)
			}
			defer conn.Close()
			defer p.close()
			if p.current() != nil {
				t.Fatal("current")
			}
			fd := p.fd
			if name == "record-changed" {
				os.WriteFile(f.path, canonicalRecord(t, r), 0600)
				if p.current() == nil {
					t.Fatal("record rewrite adopted")
				}
			}
			if name == "closed" {
				p.close()
				p.close()
				if p.current() == nil {
					t.Fatal("closed peer adopted")
				}
				var s unix.Stat_t
				if unix.Fstat(fd, &s) == nil {
					t.Fatal("pidfd leaked")
				}
			}
		})
	}
}

func TestClientCIDOnlyOriginalRequestAndShutdown(t *testing.T) {
	f := setup(t)
	client, e := New(f.root, "k8s.io")
	if e != nil {
		t.Fatal(e)
	}
	defer client.Close()
	o, _ := anypb.New(&options.Options{BinaryName: "/original/scoped-runc", Root: "/original/state"})
	approved := &task.CreateTaskRequest{ID: testID, Bundle: f.r.Bundle, Options: o}
	wire, _ := proto.Marshal(approved)
	done := make(chan struct{})
	accepted := make(chan *net.UnixConn, 1)
	go func() {
		defer close(done)
		conn, e := f.listener.AcceptUnix()
		if e != nil {
			return
		}
		defer conn.Close()
		accepted <- conn
		buf := make([]byte, 4096)
		n, e := conn.Read(buf)
		if e != nil {
			return
		}
		var query map[string]interface{}
		json.Unmarshal(buf[:n], &query)
		if len(query) != 2 || query["container_id"] != testID || query["profile"] != crihook.LaunchProfile {
			t.Error("incoming request became approval")
		}
		raw, _ := json.Marshal(map[string]interface{}{"profile": crihook.LaunchProfile, "container_id": testID, "request_sha256": digest(buf[:n]), "approved_create": base64.StdEncoding.EncodeToString(wire), "origin": "retained-group"})
		conn.Write(raw)
		conn.Read(buf) // no prepare/native effect in this metadata test
	}()
	hook, e := client.Resolve(context.Background(), testID)
	if e != nil || hook == nil {
		t.Fatal("original request", e)
	}
	<-accepted
	if len(client.members) != 1 {
		t.Fatal("owner not retained")
	}
	fd := client.members[0].peer.fd
	client.Close()
	client.Close()
	select {
	case <-done:
	case <-time.After(time.Second):
		t.Fatal("connection leaked")
	}
	var s unix.Stat_t
	if unix.Fstat(fd, &s) == nil {
		t.Fatal("peer leaked")
	}
	if _, e = client.Resolve(context.Background(), testID); e == nil {
		t.Fatal("closed client reconnected")
	}
}

func TestNoStartupDiscoveryUnknownRoutingOrReopen(t *testing.T) {
	f := setup(t)
	c, e := New(f.root, "k8s.io")
	if e != nil || len(c.members) != 0 {
		t.Fatal("startup adoption")
	}
	defer c.Close()
	for _, id := range []string{"../other", strings.Repeat("b", 64), ""} {
		if _, e := c.Resolve(context.Background(), id); e == nil {
			t.Fatal("unknown enrolled")
		}
	}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if _, e := c.Resolve(ctx, testID); e == nil {
		t.Fatal("cancelled connected")
	}
	if _, e := New(f.root, "../namespace"); e == nil {
		t.Fatal("namespace traversal")
	}
	var group sync.WaitGroup
	for range 32 {
		group.Add(1)
		go func() { defer group.Done(); c.Close() }()
	}
	group.Wait()
}

func TestKernelPeerProbe(t *testing.T) {
	f := setup(t)
	r, e := load(f.root, "k8s.io", testID)
	if e != nil {
		t.Fatal("load")
	}
	conn, e := net.DialUnix("unixpacket", nil, &net.UnixAddr{Name: r.Endpoint, Net: "unixpacket"})
	if e != nil {
		t.Fatal("dial")
	}
	defer conn.Close()
	p := &heldPeer{fd: -1, record: r}
	defer p.close()
	sys, _ := conn.SyscallConn()
	sys.Control(func(fd uintptr) {
		cred, e := unix.GetsockoptUcred(int(fd), unix.SOL_SOCKET, unix.SO_PEERCRED)
		if e != nil || int(cred.Pid) != os.Getpid() {
			t.Error("credentials")
		}
		p.fd, e = unix.GetsockoptInt(int(fd), unix.SOL_SOCKET, 77)
		if e != nil {
			t.Error("kernel peer pidfd", e)
		}
	})
	if p.kernelCurrent() != nil {
		t.Fatal("pidfd current")
	}
	if r.current() != nil {
		t.Fatal("endpoint current")
	}
	for i, name := range []string{"mnt", "pid", "user"} {
		var s unix.Stat_t
		unix.Stat("/proc/self/ns/"+name, &s)
		if pin(&s) != r.PeerNamespaces[i] {
			t.Fatal("namespace current")
		}
	}
	fexe, e := os.Open("/proc/self/exe")
	if e != nil {
		t.Fatal("exe")
	}
	defer fexe.Close()
	var s unix.Stat_t
	unix.Fstat(int(fexe.Fd()), &s)
	if s.Mode&unix.S_IFMT != unix.S_IFREG || s.Nlink != 1 || s.Size <= 0 || s.Size > 64<<20 || s.Mode&06022 != 0 || s.Mode&0111 == 0 {
		t.Fatalf("ELF fixture file policy: regular=%t links=%d bytes=%d mode=%o", s.Mode&unix.S_IFMT == unix.S_IFREG, s.Nlink, s.Size, s.Mode&07777)
	}
	if p.current() != nil {
		t.Fatal("full current")
	}
}

func TestOriginalPeerChild(t *testing.T) {
	if os.Getenv("GPU_PLATFORM_INSTALLED_TEST_CHILD") != "1" {
		return
	}
	// Development test helper only, never linked into the production entrypoint.
	root := os.Getenv("GPU_PLATFORM_INSTALLED_TEST_ROOT")
	endpoint := filepath.Join(root, "child.sock")
	l, e := net.ListenUnix("unixpacket", &net.UnixAddr{Name: endpoint, Net: "unixpacket"})
	if e != nil {
		t.Fatal(e)
	}
	defer l.Close()
	os.Chmod(endpoint, 0600)
	var parent, socket unix.Stat_t
	unix.Stat(root, &parent)
	unix.Lstat(endpoint, &socket)
	start, e := ticks(os.Getpid())
	if e != nil {
		t.Fatal(e)
	}
	boot, _ := bounded("/proc/sys/kernel/random/boot_id", 64)
	exe, _ := bounded("/proc/self/exe", 64<<20)
	r := Record{Profile: Profile, Namespace: "k8s.io", ContainerID: testID, Bundle: "/original/" + testID, Endpoint: endpoint, Parent: pin(&parent), Socket: SocketPin{pin(&socket), socket.Ctim.Nano()}, PeerPID: os.Getpid(), PeerStartTicks: start, PeerBootID: strings.TrimSpace(string(boot)), PeerExecutableSHA256: digest(exe)}
	for i, name := range []string{"mnt", "pid", "user"} {
		var s unix.Stat_t
		unix.Stat("/proc/self/ns/"+name, &s)
		r.PeerNamespaces[i] = pin(&s)
	}
	if os.WriteFile(filepath.Join(root, "k8s.io", testID+".json"), canonicalRecord(t, r), 0600) != nil {
		t.Fatal("record")
	}
	os.Stdout.WriteString("ready\n")
	io.Copy(io.Discard, os.Stdin)
}

func TestExitedOriginalPeerCannotBeReplacedOrReopened(t *testing.T) {
	root := t.TempDir()
	os.Chmod(root, 0700)
	os.Mkdir(filepath.Join(root, "k8s.io"), 0700)
	exe, _ := os.Executable()
	child := exec.Command(exe, "-test.run=^TestOriginalPeerChild$")
	child.Env = append(os.Environ(), "GPU_PLATFORM_INSTALLED_TEST_CHILD=1", "GPU_PLATFORM_INSTALLED_TEST_ROOT="+root)
	input, _ := child.StdinPipe()
	output, _ := child.StdoutPipe()
	if child.Start() != nil {
		t.Fatal("child")
	}
	defer func() { input.Close(); child.Process.Kill(); child.Wait() }()
	ready, _ := bufio.NewReader(output).ReadString('\n')
	if ready != "ready\n" {
		t.Fatal("child ready")
	}
	r, e := load(root, "k8s.io", testID)
	if e != nil {
		t.Fatal(e)
	}
	conn, p, e := connect(context.Background(), r)
	if e != nil {
		t.Fatal("original child peer", e)
	}
	defer conn.Close()
	defer p.close()
	if p.current() != nil {
		t.Fatal("live original")
	}
	input.Close()
	if child.Wait() != nil {
		t.Fatal("child exit")
	}
	if p.current() == nil {
		t.Fatal("exited peer accepted")
	}
	// Same CID/record and a new listener are not original custody.
	l, e := net.ListenUnix("unixpacket", &net.UnixAddr{Name: r.Endpoint, Net: "unixpacket"})
	if e != nil {
		t.Fatal(e)
	}
	defer l.Close()
	os.Chmod(r.Endpoint, 0600)
	if p.current() == nil || r.current() == nil {
		t.Fatal("replacement adopted")
	}
}
