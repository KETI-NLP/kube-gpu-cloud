// Run in Kubernetes v1.35.5 pkg/kubelet/cm/devicemanager with its test endpoint.
package devicemanager

import (
	"os"
	"path/filepath"
	"testing"

	"github.com/stretchr/testify/require"
	v1 "k8s.io/api/core/v1"
	"k8s.io/apimachinery/pkg/api/resource"
	pluginapi "k8s.io/kubelet/pkg/apis/deviceplugin/v1beta1"
	"k8s.io/kubernetes/pkg/kubelet/cm/devicemanager/checkpoint"
)

func TestGPUPlatformLegacyReassignment(t *testing.T) {
	const gpu = "GPU-01234567-1234-5678-abcd-0123456789ab"
	const name = "nvidia.com/gpu"
	dir := t.TempDir()
	pods := activePodsStub{}
	m, err := getTestManager(dir, pods.getActivePods, []TestResource{{
		resourceName: name, devs: checkpoint.DevicesPerNUMA{0: {gpu}},
	}})
	require.NoError(t, err)
	allocations := 0
	m.endpoints[name] = endpointInfo{e: &MockEndpoint{allocateFunc: func(ids []string) (*pluginapi.AllocateResponse, error) {
		require.Equal(t, []string{gpu}, ids)
		allocations++
		return &pluginapi.AllocateResponse{ContainerResponses: []*pluginapi.ContainerAllocateResponse{
			{Envs: map[string]string{"NVIDIA_VISIBLE_DEVICES": gpu}},
		}}, nil
	}}}
	first := makePod(v1.ResourceList{name: resource.MustParse("1")})
	next := makePod(v1.ResourceList{name: resource.MustParse("1")})
	for _, pod := range []*v1.Pod{first, next} {
		pod.Spec.Containers[0].Name = "engine"
	}
	pods.updateActivePods([]*v1.Pod{first, next})
	allocate := func(pod *v1.Pod) error { return m.Allocate(pod, &pod.Spec.Containers[0]) }
	require.NoError(t, allocate(first))
	require.NoError(t, allocate(first))
	require.Error(t, allocate(next))
	require.Equal(t, 1, allocations)
	readCheckpoint := func() []byte {
		wire, err := os.ReadFile(filepath.Join(dir, kubeletDeviceManagerCheckpoint))
		require.NoError(t, err)
		return wire
	}
	prior := readCheckpoint()
	require.Contains(t, string(prior), string(first.UID))
	pods.updateActivePods([]*v1.Pod{next})
	m.UpdateAllocatedDevices()
	require.False(t, m.allocatedDevices[name].Has(gpu))
	require.Equal(t, prior, readCheckpoint())
	require.NoError(t, allocate(next))
	require.True(t, m.allocatedDevices[name].Has(gpu))
	current := readCheckpoint()
	require.Contains(t, string(current), string(next.UID))
	require.NotContains(t, string(current), string(first.UID))
	require.Equal(t, 2, allocations)
}
