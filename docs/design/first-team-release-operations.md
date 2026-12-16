# Verified First-Team Operations Matrix & Runbooks

> **English** · [한국어 (운영 가이드)](../ko/operator-deployment.md)

This document records the verified hardware/software support matrix, standard operator runbooks (onboarding, DRA settlement, baseline recovery, PostgreSQL backup/restore), researcher CLI flows, and known operational boundaries for live multi-architecture Kubernetes clusters. All normal operations execute strictly via **Kubernetes APIs and Helm** with zero host SSH, `sudo`, or node reboots.

---

## 1. Verified Support Matrix

### 1.1 Reference Multi-Architecture Cluster Topology
| Role | Node | Architecture | GPU / Runtime | Notes |
|---|---|---|---|---|
| Control Plane | `workstation2` | `linux/amd64` | CPU-only | Hosts API, Workers, PostgreSQL 16, OIDC, Serving Gateway |
| GPU Worker 1 | `workstation1` | `linux/amd64` | NVIDIA TITAN RTX (1 GPU), `RuntimeClass: nvidia` | NVIDIA DRA driver `gp-dra-meter-amd64` |
| GPU Worker 2 | `spark-6bd6` | `linux/arm64` | NVIDIA GB10 (1 GPU), `RuntimeClass: nvidia` | NVIDIA DRA driver `gp-dra-meter-arm64` |
| Remote Multi-Cluster Fleet | `blackwell6000` (registered via kubeconfig) | `linux/amd64` | NVIDIA RTX PRO 6000 Blackwell (multi-GPU) | Managed remotely via encrypted kubeconfig + X.509 cert expiry monitoring |

### 1.2 Verified Platform Stack
- **Kubernetes**: v1.35 (RKE2 / Canal CNI)
- **Multi-Node Inference**: LeaderWorkerSet (LWS) + `gp-runtime-controller` + `gp-dra-meter`
- **Multi-Node Training**: Kubeflow `PyTorchJob`, Volcano `VolcanoJob` (`Queue`, gang scheduling), and Kubernetes native `IndexedJob`
- **GPU Allocation & Metering**: Kubernetes Dynamic Resource Allocation (`resource.k8s.io/v1` `ResourceClaim`) + NVIDIA GPU Operator `v26.3.2` + Container Toolkit `v1.19.1` + DCGM Exporter `4.5.3–4.8.2`
- **Storage**: Longhorn / RWX CSI (`VolumeSnapshot` + Zero-SSH Volume File Browser + Resumable Chunked Uploads)
- **Database**: PostgreSQL 16 (`postgres:16-alpine`), core schema migrations `001`–`068` (68 applied) + `platform_ext.kv_records`

### 1.3 Live Control Plane Production Baseline (`v4.36.0`)
| Component | Namespace | Verified Reference |
|---|---|---|
| Control API / Workers (`v4.36.0` polished, 76th CAS rollout) | `gpu-platform-pilot-release-v0829-r2` | `127.0.0.1:31547/gpu-platform/pilot-runtime@sha256:f462a22a9a00ac8ac265893d7bcecddce1bc86b3a7f074b0d2f780ad9ce93ee7` (`platform_ext.kv_records` PostgreSQL persistence active; Autonomous Reconciler ticking every 60s) |
| PostgreSQL 16 | `gpu-platform-pilot-release-v0829-r2` | `docker.io/library/postgres:16-alpine` (`sha256:fff3594bf464bea0f502788874403882d8bbbe618b3250f8649e7e42fd118020`) |
| DRA Lifecycle Plugin (`amd64` / `arm64`) | `gpu-operator` | `127.0.0.1:31547/gpu-platform/dra-lifecycle` (pinned multi-arch digests) |

### 1.4 Concurrency, Observability & Scale Verification
- **80-GPU Scale Benchmark (10 nodes × 8 GPUs)**: 16 concurrent threads submitting 100 jobs achieved `reserved=80/80`, `queued=20` (`QuotaUnavailable`), `5xx=0`, `wall=1.02s`, `p50=150.6ms`, `p95=249.3ms` (`tests/test_platform_v2_usability_and_scale.py`).
- **Prometheus `/metrics` & W3C Tracing**: 5s TTL query cache (`GPU_PLATFORM_METRICS_CACHE_TTL_S`), optional Bearer token (`GPU_PLATFORM_METRICS_TOKEN`), W3C `traceparent` / `X-Trace-Id` correlation, async OTLP/HTTP export (`OTEL_EXPORTER_OTLP_ENDPOINT`), and optional Redis-backed distributed rate limiting.
- **Enterprise Helm Bundle (`deploy/gpu-platform/`)**: Includes `PrometheusRule`, Grafana dashboard `ConfigMap`, retired PVC cleanup `CronJob`, CNPG 3-node HA + WAL PITR + PgBouncer, `cert-manager` TLS rotation, and CI Sigstore Cosign + CycloneDX SBOM + SLSA provenance.

---

## 2. Operator Standard Runbooks

### 2.0 Cluster Onboarding (`gpuctl cluster preflight` / `bootstrap`)
Onboard any Kubernetes cluster (RKE2, K3s, kubeadm, EKS, GKE, AKS) using only its kubeconfig:

```bash
# 1) Read-only preflight check and auto-generated Helm values
gpuctl cluster preflight --kubeconfig /path/to/kubeconfig --write-values cluster-values.json

# 2) Dry-run install (zero cluster changes)
gpuctl cluster bootstrap --kubeconfig /path/to/kubeconfig \
  --namespace gpu-platform \
  --image-repository ghcr.io/your-org/gpu-platform-runtime \
  --image-digest sha256:<digest> \
  --image-pull-secret regcred

# 3) Live installation with idempotent secret creation & 68 DB migrations
gpuctl cluster bootstrap --kubeconfig /path/to/kubeconfig \
  --namespace gpu-platform \
  --init-secrets --release-manifest /path/to/release.json \
  --apply
```

### 2.1 Admission Gate & Helm Pre-Checks
- Run `scripts/verify_meter_workload_gate.py` before opening reservations to verify via `SubjectAccessReview` that node service accounts have zero unauthorized `pods`/`jobs` create permissions and that `ValidatingAdmissionPolicy` (`failurePolicy: Fail`, `parameterNotFoundAction: Deny`) rejects out-of-scope requests.
- `scripts/package_central_recovery_chart.py` splits recovery runtime modules and review bundles into separate immutable ConfigMaps to stay well below Kubernetes' 1 MiB ConfigMap limit.

### 2.2 Multi-Node Inference DRA Return & Settlement
1. On inference termination, `ResourceClaim` transitions to `ApiAbsent` and each node's DRA driver emits signed `Prepared -> Unprepared` events.
2. Node writers record immutable return receipts (`gp-dra-return-<claimUID>`).
3. Final metered usage (`sequence: 2`) is posted idempotently (replays return `AlreadyReported` pre-settlement or `412 RevisionMismatch` post-settlement).
4. Submit DRA attestation and approve independently:
   ```bash
   gpu-platform serving settlement-attest-dra \
     --deployment-id <deployment-id> \
     --settlement-id <settlement-id> \
     --evidence-file <dra-evidence.json>
   ```
5. Group transitions to `Settled`, `release_verified=true`, and `CreditHold` releases cleanly with zero double-charging.

### 2.3 Post-Run Baseline Checklist
- Verify `gp-runtime-controller` is idle and temporary `gp-meter-*` / `gp-observe-*` resources are cleaned up.
- Run `scripts/cleanup_retired_serving_pvcs.py` (default dry-run; `--apply` deletes only retired, unmounted PVCs with zero active LeaderWorkerSets).

### 2.4 Incident & Worker Recovery
- Deleting or restarting `gpu-platform-worker` is completely safe: the idempotent state machine and append-only ledger constraints prevent duplicate charges.
- Unsettled `Unknown` incident holds remain protected until formal disposition through `serving-readmission-review` — never mutate `control.credit_holds` via ad-hoc SQL.

### 2.5 PostgreSQL Online Backup & Isolated Restore Drill
```bash
# Online consistent snapshot (RPO = 0 delta at snapshot time)
kubectl -n gpu-platform-pilot-release-v0829-r2 exec postgres-0 -c postgres -- \
  sh -c 'pg_dump -U "${POSTGRES_USER:-postgres}" -d gpu_platform_pilot -Fc' > pilot-backup.dump
sha256sum pilot-backup.dump
```
Verified isolated restore drill: backup `1.553s` (`6,426,477` bytes), restore RTO `4.070s`, 100% row-count parity across all 68 schema tables (`control.ledger`, `control.credit_postings`, `control.credit_holds`, `control.reservations`, `control.audit`).

---

## 3. Researcher Official CLI Flows

```bash
# 1) Identity, balance, quota & usage
gpu-platform whoami
gpu-platform credit balance --project-id <project-id>
gpu-platform quota show --project-id <project-id> --pool-id <pool-id>

# 2) Distributed training lifecycle
gpu-platform user-workload submit ...
gpu-platform user-workload start --submission-id <id>
gpu-platform user-workload progress --submission-id <id>
gpu-platform user-workload cancel --submission-id <id>

# 3) Short-lived AccessLease for logs (zero SSH)
gpu-platform cluster access request --project-id <project-id> --profile workload-observer --ttl-seconds 300 --reason "inspect training stall"
gpu-platform cluster access logs --lease-id <lease-id> ...
gpu-platform cluster access revoke --lease-id <lease-id> --reason "done"
```

---

## 4. Known Operational Boundaries

1. **Historical Pilot Incident Holds**: Previously recorded pilot incident holds remain preserved in `Unknown` state by audit policy until explicit disposition; physical GPU reservations are released so new workloads are unaffected.
2. **Longhorn Disk Hygiene**: On capacity-constrained local nodes, schedule `scripts/cleanup_retired_serving_pvcs.py` (or enable `maintenance.retiredPvcCleanup.enabled` in Helm) to reclaim retired archive/prep PVCs.
3. **WebSocket Dependency in Custom Base Images**: Fresh builds from `deploy/prod/Dockerfile.prod` include `websockets>=13,<16` for native interactive workspace terminals; legacy offline base images should be rebuilt to enable bidirectional WS tunneling.
