package ociproducer

import (
	"context"
	"encoding/json"
	"errors"
	"reflect"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/containerd/containerd/api/types/runc/options"
	"github.com/containerd/containerd/v2/core/sandbox"
	"github.com/containerd/containerd/v2/pkg/namespaces"
	"github.com/containerd/typeurl/v2"
	"gpu-platform-runtime-native/crihook"
)

type networkAny struct {
	url string
	raw []byte
}

func (a networkAny) GetTypeUrl() string { return a.url }
func (a networkAny) GetValue() []byte   { return a.raw }

type networkStore struct {
	value sandbox.Sandbox
	err   error
}

func (s *networkStore) Get(context.Context, string) (sandbox.Sandbox, error) { return s.value, s.err }

func networkState(t *testing.T) (*originalNetworkState, context.Context) {
	t.Helper()
	cid, pod, network := strings.Repeat("a", 64), "11111111-1111-4111-8111-111111111111", "/run/gp/netns/original"
	p := crihook.OriginalCreatePolicy{Role: crihook.CPUSandbox, Options: &options.Options{BinaryName: "/usr/bin/gpu-platform-runtime-cri", Root: "/run/gp-fixture"}}
	o, err := typeurl.MarshalAny(p.Options)
	if err != nil {
		t.Fatal(err)
	}
	raw, _ := json.Marshal(map[string]interface{}{"Version": "v1", "Metadata": map[string]interface{}{"ID": cid, "NetNSPath": network, "Config": map[string]interface{}{"metadata": map[string]interface{}{"name": "cpu-test", "namespace": "pilot", "uid": pod}}}})
	b := sandbox.Sandbox{ID: cid, Runtime: sandbox.RuntimeOpts{Name: crihook.OriginalRuntime, Options: o}, Sandboxer: "podsandbox", Extensions: map[string]typeurl.Any{"io.cri-containerd.sandbox.metadata": networkAny{"github.com/containerd/cri/pkg/store/sandbox/Metadata", raw}}}
	return &originalNetworkState{store: &networkStore{value: b}, cid: cid, podUID: pod, network: network, policy: p}, namespaces.WithNamespace(context.Background(), "k8s.io")
}

func TestOriginalCNIReadsOnlyOriginalPrestoreSandboxIdentity(t *testing.T) {
	for _, bad := range []string{"valid", "context", "namespace", "404", "cid", "runtime", "options", "sandboxer", "spec", "metadata", "type", "version", "path", "UID", "name"} {
		t.Run(bad, func(t *testing.T) {
			s, ctx := networkState(t)
			store := s.store.(*networkStore)
			switch bad {
			case "context":
				ctx = nil
			case "namespace":
				ctx = namespaces.WithNamespace(context.Background(), "foreign")
			case "404":
				store.err = errors.New("missing")
			case "cid":
				store.value.ID = strings.Repeat("b", 64)
			case "runtime":
				store.value.Runtime.Name = "io.containerd.runc.v2"
			case "options":
				store.value.Runtime.Options = nil
			case "sandboxer":
				store.value.Sandboxer = "foreign"
			case "spec":
				store.value.Spec = networkAny{"foreign", []byte("{}")}
			case "metadata":
				delete(store.value.Extensions, "io.cri-containerd.sandbox.metadata")
			default:
				a := store.value.Extensions["io.cri-containerd.sandbox.metadata"].(networkAny)
				switch bad {
				case "type":
					a.url = "foreign"
				case "version":
					a.raw = []byte(strings.Replace(string(a.raw), "v1", "v0", 1))
				case "path":
					s.network = "/run/gp/netns/foreign"
				case "UID":
					s.podUID = "22222222-2222-4222-8222-222222222222"
				case "name":
					a.raw = []byte(strings.Replace(string(a.raw), "cpu-test", "../foreign", 1))
				}
				store.value.Extensions["io.cri-containerd.sandbox.metadata"] = a
			}
			got, err := s.read(ctx)
			if (err == nil) != (bad == "valid") {
				t.Fatal("foreign or unavailable original metadata adopted")
			}
			if err == nil && (len(got) != 9 || got["profile"] != originalNetworkProfile || got["network_namespace"] != s.network) {
				t.Fatal("closed original metadata identity")
			}
		})
	}
}

func TestOriginalCNIMetadataHashPinsStoreDriftAndConcurrentReplay(t *testing.T) {
	s, ctx := networkState(t)
	first, err := s.read(ctx)
	if err != nil {
		t.Fatal(err)
	}
	var wg sync.WaitGroup
	for i := 0; i < 32; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			next, err := s.read(ctx)
			if err != nil || !reflect.DeepEqual(first, next) {
				t.Error("metadata replay drift")
			}
		}()
	}
	wg.Wait()
	store := s.store.(*networkStore)
	store.value.Labels = map[string]string{"changed": "true"}
	next, err := s.read(ctx)
	if err != nil || reflect.DeepEqual(first, next) {
		t.Fatal("label drift not pinned")
	}
	store.value.Labels = nil
	store.value.UpdatedAt = time.Unix(1, 0)
	next, err = s.read(ctx)
	if err != nil || reflect.DeepEqual(first, next) {
		t.Fatal("incarnation drift not pinned")
	}
}
