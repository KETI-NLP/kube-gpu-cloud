# Multi-Node Distributed Training & DCGM XID Self-Healing

> **Language**: **English** · [한국어 (Korean)](../ko/distributed-training.md)

Scale multi-node LLM pretraining and fine-tuning across Kubernetes GPU clusters with automated NCCL tuning, elastic failover, and hardware-fault self-healing.

---

## 1. Multi-Node Distributed Training Orchestrator

Endpoint: `POST /api/v1/distributed/jobs` (UI: **Scheduler & Calendar → Multi-Node Distributed Training Orchestrator**, MCP: `gpu_launch_distributed_job`).

### Supported Backends & Frameworks

| Backend | Kubernetes Resource | Best For |
|---|---|---|
| `pytorchjob` | `kubeflow.org/v1` `PyTorchJob` | Kubeflow Training Operator with elastic `minReplicas`/`maxReplicas` |
| `volcano` | `batch.volcano.sh/v1alpha1` `Job` | Gang-scheduled all-or-nothing multi-node runs (`minAvailable: nnodes`) |
| `indexed_job` | Native `batch/v1` `Job` (`completionMode: Indexed`) | Works on **any Kubernetes cluster without extra CRDs** (automatic fallback if CRD returns `404`) |

Supported launcher frameworks: `torchrun_fsdp` (PyTorch DDP/FSDP), `deepspeed_zero3`, `megatron_3d`, and `grpo_rlhf`.

### Example Request

```bash
curl -X POST http://localhost:8000/api/v1/distributed/jobs \
  -H "Authorization: Bearer $GPU_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "llama3-70b-fsdp",
    "backend": "pytorchjob",
    "framework": "torchrun_fsdp",
    "nnodes": 2,
    "gpus_per_node": 4,
    "interconnect": "infiniband",
    "checkpoint_pvc": "team-checkpoints",
    "entrypoint": "train.py --epochs 3",
    "dry_run": false
  }'
```

Key automatic optimizations:
- **Fabric-aware NCCL env vars**: Sets `NCCL_IB_DISABLE=0` for `infiniband`/`roce` and `1` for `ethernet`, plus `TORCH_NCCL_ASYNC_ERROR_HANDLING=1` and `/dev/shm` (`16Gi` memory-backed `emptyDir`).
- **Headless Rendezvous Service**: Automatically creates `<k8s_name>-headless` on port `29500` for `c10d` rendezvous.
- **Checkpoint Continuity**: When `checkpoint_pvc` is attached, appends `--resume_from_checkpoint=/checkpoints/latest`.

### Elastic Node Failover

When a node fails mid-training, trigger failover (`POST /api/v1/distributed/jobs/{job_id}/failover`):

```json
{
  "failed_node": "gpu-node-02",
  "reason": "DCGM XID 79 GPU Fallen Off Bus"
}
```

The orchestrator increments `restart_generation`, appends `gpu-node-02` to `exclude_nodes`, injects a `NotIn` `nodeAffinity` rule into the regenerated manifest, and transitions the job to `ElasticResuming`.

---

## 2. DCGM XID Hardware Self-Healing Pipeline

Endpoint: `POST /api/v1/ops/xid-events`, `GET /api/v1/ops/xid-events` (UI: **Alerts & Ops → DCGM XID Hardware Self-Healing**, MCP: `gpu_report_xid_event`).

| Severity | NVIDIA XID Codes | Autonomous Action (`auto_heal: true`) |
|---|---|---|
| **Fatal** | `48` (DBE ECC), `63`/`64` (Row Remap), `74` (NVLink), `79` (Off-Bus), `94`/`95` (ECC) | 1. Cordon & `safe_drain` faulty node (`spec.unschedulable=true`)<br>2. Checkpoint-evacuate running jobs & auto-finalize open equipment logs<br>3. Re-queue affected jobs onto healthy nodes (`exclude_nodes=[faulty_node]`)<br>4. Dispatch critical alert to Slack / Discord / Signed Webhooks |
| **Degraded** | `13`, `31` (MMU Fault), `43`, `45`, `62` | Logged & surfaced on Alerts & Ops for investigation |
| **Info** | Other XID codes | Recorded in audit feed |
