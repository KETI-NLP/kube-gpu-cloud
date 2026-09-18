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
