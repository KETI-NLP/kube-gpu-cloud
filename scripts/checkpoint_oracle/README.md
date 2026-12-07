# Development-only checkpoint reference

This small program imports **unmodified** Kubernetes `v1.35.5` checkpoint types,
`MarshalCheckpoint`, `VerifyChecksum`, and apimachinery `dump.ForHash`.
Versions and module hashes are pinned in `go.mod` / `go.sum`. It runs only on the
development host/CI; the platform implementation remains Python and has no Go
runtime, binary, or additional Python dependency.

With Go 1.25.0 installed in a development-only location:

```bash
cd scripts/checkpoint_oracle
go build -mod=readonly -o /tmp/gpu-platform-checkpoint-oracle .
cd ../..
.venv/bin/python scripts/checkpoint_vectors.py --oracle /tmp/gpu-platform-checkpoint-oracle --check
```

The committed vectors are synthetic: null/empty maps and slices, numeric NUMA
ordering, multiple NUMA associations, all byte values, nil/empty allocation
responses, multiple entries/resources and stable randomized payloads. Do not
replace them with real node checkpoint content: AllocResp can contain workload
configuration. Never log the oracle's full output for a real checkpoint.

References:
- https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/kubelet/cm/devicemanager/checkpoint/checkpoint.go
- https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/kubelet/checkpointmanager/checksum/checksum.go
- https://github.com/kubernetes/apimachinery/blob/v0.35.5/pkg/util/dump/dump.go

The FNV checksum detects corruption; it does not authenticate the kubelet,
establish freshness, prove allocation boundaries, or authorize accounting.

## Legacy GPU reassignment

Use a clean Kubernetes v1.35.5 source tree on the development host. Copy
`testdata/reuse_test.go` to `pkg/kubelet/cm/devicemanager/gpu_platform_reuse_test.go`
in that tree and run:

```sh
go test -mod=vendor -run '^TestGPUPlatformLegacyReassignment$' ./pkg/kubelet/cm/devicemanager
```

The test runs the upstream device manager against an in-process device-plugin
endpoint. It checks duplicate allocation, contention, cleanup, the on-disk
checkpoint after cleanup, and the subsequent transfer of the same device ID.

For observed workloads, supply two checkpoint observer exports and a private
JSON file with `original` and `successor` entries. Each entry contains its
independently retained `binding`, `public_key`, and journal `head`. Use the
binding registered for each workload's group and execution context.

```sh
gpu-platform-node-observer verify-reassignment --original original.json --successor successor.json --pins pins.json
```

The output identifies the two signed samples that show the same GPU assigned to
different running Pods. The sample windows leave the exact allocator transition
time unresolved.
