// Development-only protocol/kernel oracle. NEVER an installed allocation issuer.
package main

import (
	"bufio"
	"context"
	"encoding/base64"
	"encoding/json"
	"errors"
	"net"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"sync"
	"sync/atomic"

	"github.com/containerd/containerd/api/runtime/task/v3"
	"github.com/containerd/containerd/api/types/runc/options"
	"github.com/containerd/containerd/v2/core/containers"
	"github.com/containerd/containerd/v2/core/mount"
	"github.com/containerd/containerd/v2/core/runtime"
	"github.com/containerd/containerd/v2/core/sandbox"
	"github.com/containerd/ttrpc"
	"github.com/containerd/typeurl/v2"
	"golang.org/x/sys/unix"
	"google.golang.org/protobuf/proto"
	"google.golang.org/protobuf/types/known/anypb"
	"gpu-platform-runtime-native/crihook"
	"gpu-platform-runtime-native/daemonport"
	"gpu-platform-runtime-native/installed"
)

type taskFixture struct {
	task.TTRPCTaskService
	calls atomic.Int32
}

type containerStoreFixture struct {
	containers.Store
	value containers.Container
}

func (f containerStoreFixture) Get(context.Context, string) (containers.Container, error) {
	return f.value, nil
}

type sandboxStoreFixture struct {
	sandbox.Store
	value sandbox.Sandbox
}

func (f sandboxStoreFixture) Get(context.Context, string) (sandbox.Sandbox, error) {
	return f.value, nil
}
func originalMemberFixture(namespace, id, podNamespace, podName, podUID string) (context.Context, error) {
	sb := "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
	cm, _ := json.Marshal(map[string]interface{}{"Version": "v1", "Metadata": map[string]interface{}{"ID": id, "SandboxID": sb, "Config": map[string]interface{}{"metadata": map[string]interface{}{"name": "engine"}}}})
	sm, _ := json.Marshal(map[string]interface{}{"Version": "v1", "Metadata": map[string]interface{}{"ID": sb, "Config": map[string]interface{}{"metadata": map[string]interface{}{"name": podName, "namespace": podNamespace, "uid": podUID}}}})
	cs := containerStoreFixture{value: containers.Container{ID: id, SandboxID: sb, Runtime: containers.RuntimeInfo{Name: crihook.OriginalRuntime}, Labels: map[string]string{"io.cri-containerd.kind": "container"}, Extensions: map[string]typeurl.Any{"io.cri-containerd.container.metadata": &anypb.Any{TypeUrl: "github.com/containerd/cri/pkg/store/container/Metadata", Value: cm}}}}
	ss := sandboxStoreFixture{value: sandbox.Sandbox{ID: sb, Extensions: map[string]typeurl.Any{"io.cri-containerd.sandbox.metadata": &anypb.Any{TypeUrl: "github.com/containerd/cri/pkg/store/sandbox/Metadata", Value: sm}}}}
	return daemonport.WithOriginalContainer(context.Background(), cs, ss, daemonport.Scope{Namespace: namespace, ID: id})
}

// Original pause store fixture for the SAME LocalSource, not GPU or native rights.
func originalSandboxFixture(namespace, id, podNamespace, podName, podUID string) (context.Context, error) {
	sm, _ := json.Marshal(map[string]interface{}{"Version": "v1", "Metadata": map[string]interface{}{"ID": id, "Config": map[string]interface{}{"metadata": map[string]interface{}{"name": podName, "namespace": podNamespace, "uid": podUID}}}})
	cs := containerStoreFixture{value: containers.Container{ID: id, Runtime: containers.RuntimeInfo{Name: crihook.OriginalRuntime}, Labels: map[string]string{"io.cri-containerd.kind": "sandbox"}, Extensions: map[string]typeurl.Any{"io.cri-containerd.sandbox.metadata": &anypb.Any{TypeUrl: "github.com/containerd/cri/pkg/store/sandbox/Metadata", Value: sm}}}}
	ss := sandboxStoreFixture{value: sandbox.Sandbox{ID: id, Extensions: map[string]typeurl.Any{"io.cri-containerd.sandbox.metadata": &anypb.Any{TypeUrl: "github.com/containerd/cri/pkg/store/sandbox/Metadata", Value: sm}}}}
	return daemonport.WithOriginalMember(context.Background(), cs, ss, daemonport.Scope{Namespace: namespace, ID: id}, "")
}

// Explicit original-manager fixture, not a production receipt discovery path.
type originalShimFixture struct{ id, bundle, address string }

func (f originalShimFixture) ID() string              { return f.id }
func (f originalShimFixture) Namespace() string       { return "k8s.io" }
func (f originalShimFixture) Bundle() string          { return f.bundle }
func (f originalShimFixture) Endpoint() (string, int) { return "ttrpc+" + f.address, 3 }

func (s *taskFixture) Connect(context.Context, *task.ConnectRequest) (*task.ConnectResponse, error) {
	s.calls.Add(1)
	return &task.ConnectResponse{ShimPid: uint32(os.Getpid())}, nil
}
func (s *taskFixture) Create(context.Context, *task.CreateTaskRequest) (*task.CreateTaskResponse, error) {
	return nil, errors.New("fixture has no native/GPU authority")
}

// Original fixture daemon inputs, prepared independently of any incoming
// native request. The PRODUCT compiler supplies the complete wire; the fixture
// policy/creator/rootfs remain synthetic and never provide GPU authority.
func originalCreate(target crihook.Target) *crihook.OriginalCreate {
	policy := &options.Options{BinaryName: "/original/approved-binary", Root: "/original/runc-root"}
	opts, _ := anypb.New(policy)
	value, err := crihook.CompileOriginalCreate(target, runtime.CreateOpts{
		Runtime: crihook.OriginalRuntime, RuntimeOptions: opts,
		Rootfs: []mount.Mount{{Type: "bind", Source: "/original/rootfs", Options: []string{"ro", "rbind"}}},
		IO:     runtime.IO{Stdin: "/original/in", Stdout: "/original/out", Stderr: "/original/error"},
	}, crihook.OriginalCreatePolicy{Role: crihook.GPUApplication, Options: policy})
	if err != nil {
		panic("original fixture preparation failed")
	}
	return value
}
func main() {
	if len(os.Args) != 4 {
		panic("fixture requires inherited listener/CID/bundle")
	}
	fd, err := strconv.Atoi(os.Args[1])
	if err != nil {
		panic(err)
	}
	file := os.NewFile(uintptr(fd), "fixture-task-listener")
	listener, err := net.FileListener(file)
	file.Close()
	if err != nil {
		panic(err)
	}
	defer listener.Close()
	server, err := ttrpc.NewServer()
	if err != nil {
		panic(err)
	}
	defer server.Close()
	service := &taskFixture{}
	task.RegisterTTRPCTaskService(server, service)
	go server.Serve(context.Background(), listener)
	target := crihook.Target{ID: os.Args[2], Bundle: os.Args[3]}
	var mutex sync.Mutex
	state := "idle"
	var gate chan struct{}
	var work sync.WaitGroup
	var children []*exec.Cmd
	var supply *daemonport.Pending
	set := func(value string) { mutex.Lock(); state = value; mutex.Unlock() }
	json.NewEncoder(os.Stdout).Encode(map[string]interface{}{"ready": true})
	scanner := bufio.NewScanner(os.Stdin)
	scanner.Buffer(make([]byte, 4096), 65536)
	for scanner.Scan() {
		var command struct {
			Operation    string   `json:"operation"`
			Path         string   `json:"path"`
			Code         string   `json:"code"`
			Args         []string `json:"args"`
			Root         string   `json:"root"`
			Namespace    string   `json:"namespace"`
			PodNamespace string   `json:"pod_namespace"`
			PodName      string   `json:"pod_name"`
			PodUID       string   `json:"pod_uid"`
		}
		if json.Unmarshal(scanner.Bytes(), &command) != nil {
			break
		}
		result := map[string]interface{}{}
		switch command.Operation {
		case "spawn":
			args := append([]string{"-I", "-c", command.Code}, command.Args...)
			child := exec.Command("/usr/bin/python3", args...)
			if child.Start() != nil {
				result["error"] = true
			} else {
				children = append(children, child)
				result["child"] = child.Process.Pid
			}
		case "approved":
			result["approved_create"] = base64.StdEncoding.EncodeToString(originalCreate(target).Wire())
			policy := new(options.Options)
			originalCreate(target).Request().Options.UnmarshalTo(policy)
			raw, _ := proto.Marshal(policy)
			result["options"] = base64.StdEncoding.EncodeToString(raw)
		case "supply-begin", "supply-sandbox-begin":
			original, err := daemonport.NewLocalSource(command.Root)
			if err == nil {
				var pending *daemonport.Pending
				var ctx context.Context
				ctx, err = originalMemberFixture(command.Namespace, target.ID, command.PodNamespace, command.PodName, command.PodUID)
				if command.Operation == "supply-sandbox-begin" {
					ctx, err = originalSandboxFixture(command.Namespace, target.ID, command.PodNamespace, command.PodName, command.PodUID)
				}
				if err == nil {
					pending, err = daemonport.Begin(ctx, original, daemonport.Scope{Namespace: command.Namespace, ID: target.ID})
				}
				if err == nil {
					supply = pending
				}
			}
			result["rejected"] = err != nil
		case "supply-publish":
			approved := originalCreate(target).Request()
			var originalEndpoint struct {
				Address string `json:"address"`
			}
			bootstrap, bootstrapErr := os.ReadFile(filepath.Join(target.Bundle, "bootstrap.json"))
			if bootstrapErr != nil || json.Unmarshal(bootstrap, &originalEndpoint) != nil {
				result["rejected"] = true
				break
			}
			mounts := make([]mount.Mount, 0, len(approved.Rootfs))
			for _, m := range approved.Rootfs {
				mounts = append(mounts, mount.Mount{Type: m.Type, Source: m.Source, Target: m.Target, Options: m.Options})
			}
			result["rejected"] = supply == nil || supply.PrepareOriginal(context.Background(), target.Bundle, runtime.CreateOpts{
				Runtime: crihook.OriginalRuntime, TaskOptions: approved.Options, Rootfs: mounts,
				IO: runtime.IO{Stdin: approved.Stdin, Stdout: approved.Stdout, Stderr: approved.Stderr, Terminal: approved.Terminal},
			}, originalShimFixture{target.ID, target.Bundle, originalEndpoint.Address}) != nil
		case "supply-finish":
			result["rejected"] = supply == nil || supply.Finish(context.Background(), errors.New("fixture no actual native/GPU acceptance")) != nil
		case "control", "launch-control", "installed-control":
			mutex.Lock()
			allowed := state == "idle"
			if allowed {
				gate = make(chan struct{})
				state = "starting"
			}
			mutex.Unlock()
			if !allowed {
				result["error"] = true
				break
			}
			work.Add(1)
			go func(path string, finish <-chan struct{}, launch bool, root, namespace string) {
				defer work.Done()
				if root != "" {
					client, err := installed.New(root, namespace)
					if err != nil {
						set("error")
						return
					}
					defer client.Close()
					hook, err := client.Resolve(context.Background(), target.ID)
					if err != nil {
						set("error")
						return
					}
					approved := originalCreate(target).Request()
					denied := errors.New("fixture has no native/GPU authority")
					unmarshal := func(value interface{}) error {
						request, ok := value.(*task.CreateTaskRequest)
						if !ok {
							return denied
						}
						proto.Merge(request, approved)
						return nil
					}
					_, err = hook.UnaryServerInterceptor()(context.Background(), unmarshal, &ttrpc.UnaryServerInfo{FullMethod: crihook.CreateMethod}, func(context.Context, func(interface{}) error) (interface{}, error) {
						set("prepared")
						<-finish
						return nil, denied
					})
					if errors.Is(err, denied) {
						set("finished-denied")
					} else {
						set("error")
					}
					return
				}
				connection, err := net.DialUnix("unixpacket", nil, &net.UnixAddr{Name: path, Net: "unixpacket"})
				if err != nil {
					set("error")
					return
				}
				defer connection.Close()
				parent := os.Getppid()
				current := func() error {
					if os.Getppid() != parent {
						return errors.New("original fixture parent unavailable")
					}
					raw, err := connection.SyscallConn()
					if err != nil {
						return err
					}
					valid := false
					err = raw.Control(func(fd uintptr) {
						cred, e := unix.GetsockoptUcred(int(fd), unix.SOL_SOCKET, unix.SO_PEERCRED)
						valid = e == nil && int(cred.Pid) == parent && int(cred.Uid) == os.Getuid() && int(cred.Gid) == os.Getgid()
					})
					if err != nil || !valid {
						return errors.New("original fixture owner mismatch")
					}
					return nil
				}
				var owner *crihook.OriginalControl
				if launch {
					_, owner, err = crihook.LoadOriginalLaunch(context.Background(), connection, target, current)
				} else {
					owner, err = crihook.NewOriginalControl(connection, target, current)
				}
				if err != nil {
					set("error")
					return
				}
				scope, err := owner.Prepare(context.Background(), target)
				if err != nil {
					if scope != nil {
						scope.Close()
					}
					set("error")
					return
				}
				if scope.Check(context.Background()) != nil {
					scope.Close()
					set("error")
					return
				}
				set("prepared")
				<-finish
				if scope.Check(context.Background()) != nil {
					scope.Close()
					set("error")
					return
				}
				if scope.Close() != nil {
					set("error")
					return
				}
				set("finished")
			}(command.Path, gate, command.Operation == "launch-control", command.Root, command.Namespace)
		case "finish":
			mutex.Lock()
			if gate != nil {
				close(gate)
				gate = nil
			}
			mutex.Unlock()
		case "status":
			mutex.Lock()
			result["state"] = state
			mutex.Unlock()
			result["calls"] = service.calls.Load()
		case "stop":
			mutex.Lock()
			if gate != nil {
				close(gate)
				gate = nil
			}
			mutex.Unlock()
			for _, child := range children {
				child.Process.Kill()
				child.Wait()
			} // Exact disposable TEST children only.
			work.Wait()
			return
		default:
			result["error"] = true
		}
		json.NewEncoder(os.Stdout).Encode(result)
	}
}
