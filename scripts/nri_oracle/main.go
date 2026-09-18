// Development-only fake NRI runtime. Never used by the Python product or a node.
package main

import (
	"context"
	"encoding/json"
	"fmt"
	"net"
	"os"
	"strings"
	"time"

	"github.com/containerd/nri/pkg/api"
	"github.com/containerd/nri/pkg/net/multiplex"
	"github.com/containerd/ttrpc"
)

type runtimeService struct{ registered chan bool }

func (r *runtimeService) RegisterPlugin(ctx context.Context, req *api.RegisterPluginRequest) (*api.Empty, error) {
	if req.PluginName != "gpu-platform-observer" || req.PluginIdx != "90" {
		return nil, fmt.Errorf("wrong registration")
	}
	r.registered <- true
	return &api.Empty{}, nil
}
func (r *runtimeService) UpdateContainers(context.Context, *api.UpdateContainersRequest) (*api.UpdateContainersResponse, error) {
	return nil, fmt.Errorf("mutations forbidden")
}
func must(err error) {
	if err != nil {
		panic(err)
	}
}
func main() {
	if len(os.Args) != 3 {
		panic("usage: nri-oracle SOCKET POD_UID")
	}
	listener, err := net.Listen("unix", os.Args[1])
	must(err)
	defer listener.Close()
	must(os.Chmod(os.Args[1], 0600))
	conn, err := listener.Accept()
	must(err)
	mux := multiplex.Multiplex(conn)
	defer mux.Close()
	runtimeListener, err := mux.Listen(multiplex.RuntimeServiceConn)
	must(err)
	server, err := ttrpc.NewServer()
	must(err)
	runtime := &runtimeService{registered: make(chan bool, 1)}
	api.RegisterRuntimeService(server, runtime)
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	go server.Serve(ctx, runtimeListener)
	pluginConn, err := mux.Open(multiplex.PluginServiceConn)
	must(err)
	client := api.NewPluginClient(ttrpc.NewClient(pluginConn))
	select {
	case <-runtime.registered:
	case <-ctx.Done():
		panic("registration timeout")
	}
	cfg, err := client.Configure(ctx, &api.ConfigureRequest{RuntimeName: "containerd", RuntimeVersion: "2.2.3-k3s1", Config: "secret-config", RequestTimeout: 2000})
	must(err)
	expected := int32((1 << 3) | (1 << 4) | (1 << 5) | (1 << 6) | (1 << 9) | (1 << 10))
	if cfg.Events != expected {
		panic("event mask mismatch")
	}
	pod := &api.PodSandbox{Id: strings.Repeat("a", 64), Uid: os.Args[2], Name: "rank-0", Namespace: "fixture-ns", RuntimeHandler: "nvidia", Annotations: map[string]string{"secret": "never-store"}}
	container := &api.Container{Id: strings.Repeat("b", 64), PodSandboxId: pod.Id, Name: "worker", State: api.ContainerState_CONTAINER_CREATED, Args: []string{"secret-arg"}, Env: []string{"TOKEN=secret-env"}}
	sync, err := client.Synchronize(ctx, &api.SynchronizeRequest{Containers: []*api.Container{container}, More: true})
	must(err)
	if !sync.More || len(sync.Update) != 0 {
		panic("chunk response mismatch")
	}
	sync, err = client.Synchronize(ctx, &api.SynchronizeRequest{Pods: []*api.PodSandbox{pod}})
	must(err)
	if sync.More || len(sync.Update) != 0 {
		panic("sync response mismatch")
	}
	create, err := client.CreateContainer(ctx, &api.CreateContainerRequest{Pod: pod, Container: container})
	must(err)
	if create.Adjust != nil || len(create.Update) != 0 || len(create.Evict) != 0 {
		panic("unexpected mutation")
	}
	for _, event := range []api.Event{api.Event_POST_CREATE_CONTAINER, api.Event_START_CONTAINER, api.Event_POST_START_CONTAINER} {
		_, err = client.StateChange(ctx, &api.StateChangeEvent{Event: event, Pod: pod, Container: container})
		must(err)
	}
	stop, err := client.StopContainer(ctx, &api.StopContainerRequest{Pod: pod, Container: container})
	must(err)
	if len(stop.Update) != 0 {
		panic("unexpected stop mutation")
	}
	_, err = client.StateChange(ctx, &api.StateChangeEvent{Event: api.Event_REMOVE_CONTAINER, Pod: pod, Container: container})
	must(err)
	_, err = client.Shutdown(ctx, &api.Empty{})
	must(err)
	must(json.NewEncoder(os.Stdout).Encode(map[string]any{"nri": "v0.11.0", "ttrpc": "v1.2.7", "callbacks": 10, "mutation_responses": 0, "status": "passed"}))
}
