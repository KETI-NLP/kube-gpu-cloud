# Kubernetes CRI v1 wire schema

Unmodified `k8s.io/cri-api` v0.34.1 `pkg/apis/runtime/v1/api.proto`, also the dependency
of the pinned containerd v2.2.3 source. SHA-256:
`a1ac3e1b238569cee4f5e65cbd826c6fe316fe4721d1d45a8b6c1fbe435de7aa`.
[Upstream](https://github.com/kubernetes/cri-api/blob/v0.34.1/pkg/apis/runtime/v1/api.proto).
The retained Apache-2.0 [license](../LICENSE) applies.

`api.pb` is the locked grpcio-tools 1.84.0/protobuf 7.35.1 FileDescriptorSet.
Reproduce/check with `python scripts/runtime_cri_proto.py [--check]`.
The product loads it in a private pool, never the global descriptor registry.
The original Run/Create/Start wire and scoped runtime/container/sandbox/image
read and Owned Stop/Remove wire use this descriptor. Reads restrict original IDs/images before IO
and validate complete responses; CRI readiness/state/absence is not native GPU,
fence, physical-return or settlement proof. The schema is not a runtime installer
or an arbitrary RPC/authority provider. Owned cleanup reuses the original signed
nodes, current central permissions and native journals; a CRI ACK is not release.
