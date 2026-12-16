# Intelligent Scheduler (APEX v5) & Hybrid IAM Guide (`v4.36.0`)

> **English** · [한국어](../ko/iam-and-scheduler.md)

**Kube GPU Cloud `v4.36.0`** pairs a benchmark-proven **Core 4 + APEX v5 heterogeneous GPU/CPU scheduler** and Slurm-style partitions with a **Hybrid IAM engine** (7 preset roles + team guardrails + multi-cluster scoping + AWS-style policy boundaries).

---

## 1. Hybrid IAM Model (Preset Roles + Team Guardrails + Policy Boundaries)

### 7 Built-In Preset Roles (10-Second Setup)
Query or bind roles via `gpuctl iam roles`, `GET /api/v1/iam/roles`, or the **Users & Access** modal in the Web UI, where admins also configure per-cluster permissions and team spending/GPU guardrails.

| Preset Role | Target Persona | Core Capabilities | Built-In Guardrail |
|---|---|---|---|
| `platform_admin` | Infrastructure Operator | Cluster registration, policy, partitions, node maintenance, hard multi-tenancy, global quotas | Audit ledger tamper/deletion strictly `Deny` |
| `org_admin` | Lab Director / VP | Team quotas, large/emergency approvals, Research Grants, FinOps chargeback | **4-Eyes (`require_not_owner`)**: cannot self-approve own jobs |
| `team_lead` | Team Lead / PI | `high` priority, monthly expedite passes, team API keys, equipment log review | Preemption scoped to `borrowed_and_own_team` only |
| `researcher` | ML Researcher | `normal`/`spot` jobs, workspaces, distributed training, checkpoints, equipment logs | `spot_only` preemption; cancel/clone limited to own workloads |
| `inference_app` | Production AI App | `/v1/chat/completions`, `/v1/embeddings`, `/v1/batches` only | No scheduler or workspace access |
| `ai_agent_mcp` | Claude / Gemini / Cursor MCP | Allowed subset of 82 MCP tools (inspect, allocate, simulate, log equipment) | Explicit `Deny` on preemption, approvals, node drain, policy mutation |
| `auditor_finops` | Security / Finance Auditor | Read-only SIEM hash-chain, SOC2 bundles, Grant & monthly chargeback exports | All mutating and execution actions blocked |

### AWS-Style Custom Policies & Permission Boundaries
Evaluation precedence is strictly **`Explicit Deny > Explicit Allow > Default Deny`**. Binding a `permission_boundary_policy_id` or Team Guardrail (allowed cluster IDs, allowed GPU SKUs, max concurrent GPUs, monthly budget hard cap) enforces a hard ceiling that no role grant can exceed.

```bash
# List preset roles
gpuctl iam roles

# Dry-run permission evaluation
gpuctl iam eval --principal user:alice --action jobs:submit --resource gp:org/keti:queue/train-shared
```

---

## 2. Core 4 + APEX v5 Scheduling Algorithms

Following extensive heterogeneous GPU + CPU cluster benchmarks (`v4.23`–`v4.26`), Kube GPU Cloud streamlined its scheduler to **4 high-efficiency core policies**, with **`apex_v5` enabled by default**.

| Algorithm | Best For | How It Works |
|---|---|---|
| **`apex_v5`** *(Default)* | Heterogeneous multi-cluster fleets (H100, RTX PRO 6000, GB10, TITAN + CPU mix) | Jointly optimizes estimated runtime (SRPT/LAS), SKU speedup affinity (automatically routes jobs with low speedup loss to lower-tier GPUs, preserving flagship GPUs), fair-share decay, anti-starvation aging, and mixed CPU/GPU packing |
| **`easy_backfill`** | Large gang-scheduled distributed training + small interactive jobs | Immediately backfills short jobs onto idle GPUs whenever they do not delay the head-of-line gang job's reserved start time |
| **`fair_share_decay`** | Multi-team long-term fairness (Slurm style) | Applies exponential half-life decay to historical GPU consumption so under-served teams gain priority |
| **`drf`** | Mixed GPU, CPU, and RAM workloads | Dominant Resource Fairness ensures multi-dimensional equity between CPU-heavy and GPU-heavy tenants |

> Legacy clients requesting historical policy names (`fifo`, `priority`, `sjf_fast_lane`, `tiresias_las`, `deadline_edf`, `heterogeneity_affinity`, `multifactor`) are mapped safely to their nearest core policy for backward compatibility.

### What-If Simulation & Partitions
```bash
# Inspect Slurm-style partitions (debug-fast, train-shared, h100-vip, spot-backfill)
gpuctl scheduler partitions

# Non-destructive What-If comparison against the live queue
gpuctl scheduler simulate --total-gpus 8 --free-gpus 4

# Switch active scheduling policy and placement strategy
gpuctl scheduler policy --algorithm apex_v5 --placement bin_pack
```

---

## 3. Scoped Preemption & 4-Eyes Approval

- **Scoped Preemption Order**: Under `preemption_scope: "borrowed_and_own_team"`, preemption strictly evicts ① **`spot`** → ② **borrowed capacity from other teams** → ③ **requester's own team `normal`** jobs, protecting other teams' guaranteed allocations. Only checkpoint-safe jobs are preempted, and owners receive automatic resume notifications via `preemption_notifications`.
- **4-Eyes Anti-Self-Approval**: With `require_four_eyes_approval: true`, a submitter attempting to approve their own request is rejected with `403 SelfApprovalForbidden` (emergency override requires `force_admin: true` and writes an immutable audit event).
- **Unified Approval Inbox**: Admins review large-GPU jobs, expedite requests, and grant budget changes in one place under **Admin Ops → Unified Approval Inbox** in `/ui`.
