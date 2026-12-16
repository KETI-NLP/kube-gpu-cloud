"""v4.8.0 Server-Native Streamable HTTP MCP Endpoint (`POST /mcp`, `GET /mcp/info`).

Allows any MCP-compatible AI Agent (Claude Desktop, Cursor, Antigravity, Windsurf, Gemini CLI,
Claude Code, or custom agents) to connect directly using ONLY:
  1) Remote MCP URL: `https://<host>/mcp`
  2) User's personal Scoped API Key: `Authorization: Bearer gp_sk_...`

Every tool call executes in-process via ASGI forwarding the caller's exact Bearer token so
all RBAC roles, scoped API keys, multi-tenant isolation, IAM policies, and audit trails are
strictly enforced without requiring any local CLI installation.
"""

from __future__ import annotations

import json
import urllib.parse
from typing import Any

import httpx
from fastapi import Header, Request
from fastapi.responses import JSONResponse, Response

from gpu_platform.application.org_teams import authenticate_actor_or_api_key

MCP_PROTOCOL_VERSION = "2025-03-26"
MCP_SERVER_VERSION = "4.36.0"

MCP_AGENT_INSTRUCTIONS = (
    "You are connected to Kube GPU Cloud, an enterprise Kubernetes GPU platform. "
    "Recommended autonomous compute workflow:\n"
    "1) Discovery: Call `gpu_list_clusters` and `gpu_cluster_topology` to see real GPU models "
    "(e.g., NVIDIA-GB10, NVIDIA-TITAN-RTX, H100), free GPUs, VRAM, and interconnect (NVLink vs 1G LAN). "
    "Call `gpu_cluster_storage` before large training/dataset jobs to verify schedulable disk space and avoid DiskPressure nodes.\n"
    "2) Optimal Sizing & Allocation: Call `gpu_smart_match_gpu` (dry-run) to inspect top candidate nodes "
    "with physics-computed VRAM/TFLOPS/storage requirements, then call `gpu_smart_allocate_gpu` to atomically claim the optimal GPU.\n"
    "3) Execution & Monitoring: Submit queued workloads via `gpu_submit_scheduler_job`, deploy models via `gpu_deploy_hf_model`, "
    "inspect service placement via `gpu_cluster_services`, and debug pods Zero-SSH via `gpu_get_pod_logs`.\n"
    "4) Cleanup: Always release claimed GPUs with `gpu_release_gpu_allocation` once finished, or check `gpu_idle_gpu_radar` for wasted GPUs."
)

# ---------------------------------------------------------------------------
# Unified Agent-Ready MCP Tool Catalog (56 tools: 8 core v4.8 + 48 platform tools)
# ---------------------------------------------------------------------------

MCP_TOOLS: list[dict[str, Any]] = [
    # --- Core Discovery, Storage, Logs, Smart Allocation & Scheduling (v4.8.0) ---
    {
        "name": "gpu_list_clusters",
        "description": (
            "[Step 1 — Discovery] List all Kubernetes GPU clusters registered in Kube GPU Cloud "
            "(both the automatic local in-cluster Kubernetes and any external kubeconfig clusters), "
            "including connection health, Kubernetes version, node count, and GPU count. "
            "Call this first to understand what clusters are available."
        ),
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "gpu_cluster_topology",
        "description": (
            "[Step 1 — Discovery] Inspect real-time cluster hardware topology: every node's CPU/RAM, "
            "observed network link (Ethernet speed vs active InfiniBand RDMA), exact GPU SKUs, VRAM, "
            "SM utilization, temperature, power draw, MIG slices, and free GPU count. "
            "Optionally pass `cluster_id` (from `gpu_list_clusters`) to inspect a registered external kubeconfig cluster."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "cluster_id": {
                    "type": "string",
                    "description": "Optional registered cluster_id (blank = primary local cluster)",
                },
            },
        },
    },
    {
        "name": "gpu_cluster_services",
        "description": (
            "[Observability] Discover where cluster platform services (Container Registry, Longhorn Storage, "
            "PostgreSQL, Prometheus/DCGM Monitoring, DRA/Volcano GPU Schedulers, and user AI workloads) "
            "are running on which physical nodes, along with pod names and service ports. "
            "Optionally pass `cluster_id` for a registered kubeconfig cluster."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "cluster_id": {"type": "string", "description": "Optional registered cluster_id"},
            },
        },
    },
    {
        "name": "gpu_cluster_storage",
        "description": (
            "[Step 1 — Storage Check] Inspect real per-node physical disk capacity (Longhorn/local storage), "
            "schedulable free GiB, active DiskPressure flags, namespace PVC usage, and Released/Orphan PVs. "
            "Always call this before requesting large datasets, checkpoints, or >50 GiB storage jobs."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "cluster_id": {"type": "string", "description": "Optional registered cluster_id"},
            },
        },
    },
    {
        "name": "gpu_get_pod_logs",
        "description": (
            "[Zero-SSH Debugging] Fetch read-only tail logs from any Kubernetes pod without SSH access. "
            "Use pod names discovered via `gpu_cluster_services` to diagnose crashes, OOMs, or startup status. "
            "Pass optional `cluster_id` to read logs from a registered external kubeconfig cluster."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "namespace": {
                    "type": "string",
                    "description": "Kubernetes namespace (e.g., 'default', 'gpu-operator')",
                },
                "pod_name": {"type": "string", "description": "Exact pod name"},
                "tail_lines": {
                    "type": "integer",
                    "default": 120,
                    "description": "Number of trailing log lines (1-1000)",
                },
                "container": {
                    "type": "string",
                    "description": "Optional container name for multi-container pods",
                },
                "previous": {
                    "type": "boolean",
                    "default": False,
                    "description": "If true, fetch logs from previous terminated container",
                },
                "cluster_id": {"type": "string", "description": "Optional registered cluster_id"},
            },
            "required": ["namespace", "pod_name"],
        },
    },
    {
        "name": "gpu_smart_match_gpu",
        "description": (
            "[Step 2 — Dry-Run Sizing] Calculate exact VRAM, TFLOPS, HBM bandwidth, and storage GiB requirements "
            "for a workload (or explicit resource request) and rank live cluster GPU candidates WITHOUT allocating yet. "
            "Respects NVLink/PCIe/Ethernet topology and excludes unhealthy or DiskPressure nodes. "
            "Call `gpu_smart_allocate_gpu` next to claim the recommended GPU."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "cluster_id": {
                    "type": "string",
                    "default": "auto",
                    "description": "Target cluster ID or 'auto' to rank across all permitted healthy clusters.",
                },
                "workload_type": {
                    "type": "string",
                    "default": "inference",
                    "description": "training | finetuning_lora | inference | embedding | batch_vision",
                },
                "model_params_b": {
                    "type": "number",
                    "description": "Model size in billions of parameters (e.g., 7, 14, 32, 70)",
                },
                "precision": {
                    "type": "string",
                    "default": "bf16",
                    "description": "bf16 | fp16 | fp8 | int4 | fp32",
                },
                "required_vram_gib": {
                    "type": "number",
                    "description": "Optional explicit VRAM requirement in GiB",
                },
                "required_storage_gib": {
                    "type": "number",
                    "description": "Optional explicit disk/dataset/checkpoint storage in GiB",
                },
                "required_gpus": {
                    "type": "integer",
                    "description": "Optional explicit minimum GPU count (hard floor)",
                },
                "estimated_minutes": {
                    "type": "number",
                    "description": "Optional expected runtime in minutes (used by apex_throughput_flow to weigh time saved vs flagship opportunity cost)",
                },
                "expected_sm_util_pct": {
                    "type": "number",
                    "description": "Optional expected GPU SM utilization % (e.g. 25 for embedding/IO-bound, 88 for LLM training; used by APEX v3 Amdahl right-sizing & MPS co-location)",
                },
                "max_acceptable_slowdown_pct": {
                    "type": "number",
                    "default": 25.0,
                    "description": "Max slowdown % tolerated when downshifting low-util IO jobs under apex_throughput_flow",
                },
                "objective": {
                    "type": "string",
                    "default": "apex_throughput_flow",
                    "description": "apex_throughput_flow (default, SOTA optimal) | max_performance | min_cost | min_fragmentation (aliases: apex, sota, max_perf, green, pack_mig)",
                },
            },
        },
    },
    {
        "name": "gpu_smart_allocate_gpu",
        "description": (
            "[Step 2 — Reserve & Claim GPU] Atomically match AND reserve the most suitable GPU(s) on the cluster "
            "inventory (subject to your Guardrail max_gpus_per_job, max_concurrent_gpus, allowed_skus & budget). "
            "Note: by default (`auto_submit=false`) this reserves the GPU slot logically; set `auto_submit=true` "
            "(or follow up with `gpu_submit_scheduler_job` / `gpu_deploy_hf_model`) to launch execution. "
            "Always release via `gpu_release_gpu_allocation` when done."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "workload_name": {
                    "type": "string",
                    "default": "agent-job",
                    "description": "Human-readable workload label",
                },
                "cluster_id": {
                    "type": "string",
                    "default": "auto",
                    "description": "Target cluster ID or 'auto' to pick the optimal permitted healthy cluster (subject to per-cluster RBAC).",
                },
                "workload_type": {
                    "type": "string",
                    "default": "inference",
                    "description": "training | finetuning_lora | inference | embedding | batch_vision",
                },
                "model_params_b": {
                    "type": "number",
                    "description": "Model size in billions of parameters",
                },
                "precision": {"type": "string", "default": "bf16"},
                "required_vram_gib": {"type": "number"},
                "required_storage_gib": {"type": "number"},
                "required_gpus": {
                    "type": "integer",
                    "description": "Optional explicit minimum GPU count (hard floor)",
                },
                "estimated_minutes": {
                    "type": "number",
                    "description": "Optional expected runtime in minutes (used by apex_throughput_flow to weigh time saved vs flagship opportunity cost)",
                },
                "expected_sm_util_pct": {
                    "type": "number",
                    "description": "Optional expected GPU SM utilization % (e.g. 25 for embedding/IO-bound, 88 for LLM training; used by APEX v3 Amdahl right-sizing & MPS co-location)",
                },
                "max_acceptable_slowdown_pct": {
                    "type": "number",
                    "default": 25.0,
                    "description": "Max slowdown % tolerated when downshifting low-util IO jobs under apex_throughput_flow",
                },
                "objective": {
                    "type": "string",
                    "default": "apex_throughput_flow",
                    "description": "apex_throughput_flow (default, SOTA optimal) | max_performance | min_cost | min_fragmentation (aliases: apex, sota, max_perf, green, pack_mig)",
                },
                "auto_submit": {
                    "type": "boolean",
                    "default": False,
                    "description": "If true, also submit a quick-run job on the claimed GPU",
                },
                "required_node_tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional custom node tags required on the target server (e.g. ['dgx-bench', 'itube-tracked'])",
                },
                "equipment_log": {
                    "type": "object",
                    "description": "Equipment usage log fields required if target node has require_equipment_log=true (call gpu_list_equipment_log_templates to inspect schema & dropdown options)",
                },
            },
        },
    },
    {
        "name": "gpu_release_gpu_allocation",
        "description": (
            "[Step 4 — Cleanup] Atomically release a previously allocated Smart GPU claim by its `allocation_id`, "
            "returning the GPU capacity back to the cluster pool immediately."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "allocation_id": {
                    "type": "string",
                    "description": "The allocation.id returned by gpu_smart_allocate_gpu",
                },
            },
            "required": ["allocation_id"],
        },
    },
    {
        "name": "gpu_submit_scheduler_job",
        "description": (
            "[Step 3 — Enqueue Job] Submit a prioritized GPU (`gpus >= 1`) or CPU-only (`gpus = 0`, ETL/data-prep/eval) "
            "job to the APEX v4 Mixed CPU+GPU scheduler queue (supports CPU-only node routing, reclaimable GPU-node "
            "spillover with DataLoader anti-throttling, priority tiers, partition routing, and 4-eyes approval gates)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Job name"},
                "cluster_id": {
                    "type": "string",
                    "description": "Optional target cluster ID (defaults to tenant default cluster). Subject to per-cluster RBAC.",
                },
                "gpus": {
                    "type": "integer",
                    "default": 1,
                    "description": "Number of GPUs (>= 1 for GPU job, 0 for CPU-only job with anti-stranding co-scheduling)",
                },
                "cpus": {
                    "type": "integer",
                    "default": 4,
                    "description": "Requested host CPU cores",
                },
                "memory_gib": {
                    "type": "number",
                    "default": 32.0,
                    "description": "Requested host RAM in GiB",
                },
                "storage_gib": {
                    "type": "number",
                    "default": 0.0,
                    "description": "Optional Tier-1 ephemeral scratch NVMe storage (GiB) reserved on the host node",
                },
                "volume_mounts": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional Tier-2/3 persistent volumes to mount (e.g. ['team-datasets:/data:ro', 'my-ckpt:/ckpt:rw'])",
                },
                "image": {
                    "type": "string",
                    "description": "Optional container image URI (validated against dynamic tenant registered registries; auto-attaches imagePullSecrets)",
                },
                "gpu_sku": {
                    "type": "string",
                    "default": "NVIDIA-GB10",
                    "description": "Preferred GPU SKU (auto-set to CPU-ONLY when gpus=0)",
                },
                "priority_tier": {
                    "type": "string",
                    "default": "normal",
                    "description": "emergency | high | normal | spot (aliases: urgent -> high, preemptible -> spot)",
                },
                "git_repo": {
                    "type": "string",
                    "description": "Optional Git repository URL to auto-clone via initContainer into /workspace",
                },
                "git_branch": {
                    "type": "string",
                    "default": "main",
                    "description": "Git branch to checkout when git_repo is set",
                },
                "mount_shared_cache": {
                    "type": "boolean",
                    "default": True,
                    "description": "Mount shared pip/HuggingFace cache volume at /root/.cache",
                },
                "grant_code": {
                    "type": "string",
                    "description": "Optional Research Grant / Project code (과제번호, e.g. IITP-2026-001) for grant reporting",
                },
                "estimated_minutes": {"type": "number", "default": 60},
                "expected_sm_util_pct": {
                    "type": "number",
                    "description": "Optional expected GPU SM utilization % for APEX v4 scheduling & MPS co-location",
                },
                "max_acceptable_slowdown_pct": {
                    "type": "number",
                    "default": 25.0,
                    "description": "Max acceptable slowdown % on lower-tier GPU",
                },
                "team_id": {"type": "string", "default": "default"},
                "required_node_tags": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional custom node tags to pin execution to tagged servers (e.g. ['benchmark', 'v100-lab'])",
                },
                "target_node": {
                    "type": "string",
                    "description": "Optional explicit node name hint",
                },
                "equipment_log": {
                    "type": "object",
                    "description": "Required when target node/equipment requires an equipment usage log (장비일지); auto-finalizes end_date & usage_hours on job completion",
                },
            },
            "required": ["name"],
        },
    },
    # --- Full Platform MCP Tools (48 tools synced with stdio MCP) ---
    {
        "name": "gpu_cluster_status",
        "description": "Get live GPU cluster health, platform version, SLO, and Fair-Share borrowable GPU capacity.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "gpu_cluster_monitor_overview",
        "description": "Get live cluster monitoring summary: ready nodes, total/allocated/free GPUs, average SM%, VRAM, temperature, power draw, and active alerts.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "gpu_idle_gpu_radar",
        "description": "Detect allocated-but-idle zombie GPUs wasting budget (SM% below threshold) with estimated hourly microcredit waste.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "sm_threshold_pct": {"type": "number", "default": 5.0},
                "min_idle_minutes": {"type": "number", "default": 30.0},
            },
        },
    },
    {
        "name": "gpu_cluster_alerts",
        "description": "List active or resolved cluster alerts (NodeNotReady, DiskPressure, XID, ECC, ThermalWarning, IdleGpuWaste).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "status": {"type": "string", "description": "Active | Acknowledged | Resolved"}
            },
        },
    },
    {
        "name": "gpu_ask_copilot",
        "description": "Ask the air-gapped natural-language GPU Copilot in Korean or English to inspect zombies, estimate cost, plan parallelism, or allocate GPUs.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Natural-language question in KO or EN"}
            },
            "required": ["query"],
        },
    },
    {
        "name": "gpu_smart_submit_advisor",
        "description": "Compare Fastest vs Off-Peak (-30%) vs Spot (-40%) job submission cost, wait time, and carbon footprint.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "gpu_sku": {"type": "string", "default": "NVIDIA-GB10"},
                "gpus": {"type": "integer", "default": 1},
                "duration_hours": {"type": "number", "default": 4.0},
                "team_id": {"type": "string", "default": "default"},
            },
        },
    },
    {
        "name": "gpu_find_calendar_slots",
        "description": "Scan upcoming GPU reservation calendar and recommend conflict-free earliest and cheapest off-peak (-30%) time windows.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "gpu_sku": {"type": "string", "default": "NVIDIA-GB10"},
                "gpu_count": {"type": "integer", "default": 1},
                "duration_hours": {"type": "integer", "default": 4},
                "lookahead_days": {"type": "integer", "default": 3},
                "auto_book": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "gpu_calendar_book",
        "description": "Reserve dedicated GPUs in advance on the sweep-line conflict-checked GPU calendar.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "gpu_count": {"type": "integer", "default": 1},
                "gpu_sku": {"type": "string", "default": "NVIDIA-GB10"},
                "start_at": {"type": "string", "description": "ISO-8601 UTC start timestamp"},
                "end_at": {"type": "string", "description": "ISO-8601 UTC end timestamp"},
            },
            "required": ["title", "gpu_count", "start_at", "end_at"],
        },
    },
    {
        "name": "gpu_deploy_hf_model",
        "description": "1-Click Hugging Face model deploy: auto-calculates VRAM, FP8/AWQ quantization, and TP degree, and registers the model in the OpenAI /v1 gateway.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model_ref": {
                    "type": "string",
                    "description": "e.g. hf://Qwen/Qwen2.5-14B-Instruct",
                },
                "gpu_sku": {"type": "string", "default": "NVIDIA-GB10"},
                "max_context_len": {"type": "integer", "default": 8192},
            },
            "required": ["model_ref"],
        },
    },
    {
        "name": "gpu_diagnose_failure",
        "description": "Automatically diagnose failed training/inference jobs (CUDA OOM, NVIDIA XID, NCCL timeout, NaN loss, HF auth) and return concrete fix commands.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "job_id": {"type": "string"},
                "exit_code": {"type": "integer", "default": 1},
                "log_lines": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["job_id", "log_lines"],
        },
    },
    {
        "name": "gpu_plan_3d_parallel",
        "description": "Compute optimal 3D parallelism (TP × PP × DP + ZeRO stage), VRAM breakdown, and estimated MFU for distributed LLM training.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model_params_b": {"type": "number"},
                "nodes": {"type": "integer", "default": 1},
                "gpus_per_node": {"type": "integer", "default": 1},
                "gpu_sku": {"type": "string", "default": "NVIDIA-GB10"},
            },
            "required": ["model_params_b"],
        },
    },
    {
        "name": "gpu_plan_grpo",
        "description": "Plan GRPO / PPO-RLHF multi-role (actor, rollout, reference, reward) GPU colocation layout.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "model_params_b": {"type": "number"},
                "nodes": {"type": "integer", "default": 2},
                "gpu_sku": {"type": "string", "default": "NVIDIA-H100-80GB"},
            },
            "required": ["model_params_b"],
        },
    },
    {
        "name": "gpu_scheduler_simulate",
        "description": "Run a non-destructive What-If simulation comparing the 4 core scheduling algorithms (apex_throughput_flow, drf, deadline_edf, fifo) across live or custom cluster_nodes.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "cluster_id": {
                    "type": "string",
                    "description": "Optional cluster ID to auto-populate live nodes",
                },
                "cluster_nodes": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Optional list of {node, total_gpus} (defaults to live cluster fleet)",
                },
                "cluster_gpus": {
                    "type": "integer",
                    "description": "Optional shorthand total GPUs for synthetic simulation",
                },
                "algorithms": {"type": "array", "items": {"type": "string"}},
            },
        },
    },
    {
        "name": "gpu_queue_explain",
        "description": "Explain why a scheduler job is at its current queue position with score breakdown and ETA.",
        "inputSchema": {
            "type": "object",
            "properties": {"job_id": {"type": "string"}},
            "required": ["job_id"],
        },
    },
    {
        "name": "gpu_iam_evaluate",
        "description": "Dry-run evaluate Hybrid IAM policies (Explicit Deny > Allow > Default Deny) for a principal and action.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "principals": {"type": "array", "items": {"type": "string"}},
                "action": {"type": "string"},
                "resource": {"type": "string", "default": "*"},
            },
            "required": ["principals", "action"],
        },
    },
    {
        "name": "gpu_blueprints_preview",
        "description": "Preview curated workload blueprints and estimate Peak vs Off-Peak vs Spot microcredit costs.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "blueprint_id": {"type": "string"},
                "duration_hours": {"type": "number", "default": 2.0},
            },
        },
    },
    {
        "name": "gpu_pack_serving_models",
        "description": "Bin-pack multiple inference models (LLM, embedding, reranker, audio) onto minimal GPUs to save up to 75% GPU cost.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "gpu_sku": {"type": "string", "default": "NVIDIA-GB10"},
                "models": {"type": "array", "items": {"type": "object"}},
            },
            "required": ["models"],
        },
    },
    {
        "name": "gpu_deploy_app",
        "description": "Host an internal Gradio/Streamlit/FastAPI AI demo app with automatic Scale-to-Zero on idle.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "framework": {"type": "string", "default": "gradio"},
                "gpu_count": {"type": "integer", "default": 1},
                "scale_to_zero_idle_min": {"type": "integer", "default": 15},
            },
            "required": ["name"],
        },
    },
    {
        "name": "gpu_workspace_connect_profile",
        "description": "Generate Zero-SSH IDE connect profile (VS Code Remote, Cursor, .devcontainer, kubectl port-forward) for a GPU workspace.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workspace_id": {"type": "string"},
                "ide": {"type": "string", "default": "vscode"},
                "local_port": {"type": "integer", "default": 8888},
            },
            "required": ["workspace_id"],
        },
    },
    {
        "name": "gpu_checkpoint_catalog",
        "description": "List saved training checkpoints in the catalog with size, metric score, and retention status.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "gpu_migrate_slurm",
        "description": "Convert a Slurm #SBATCH batch script into a Kube GPU Cloud Volcano/QuickRun workload spec.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "script_text": {"type": "string"},
                "auto_submit": {"type": "boolean", "default": False},
            },
            "required": ["script_text"],
        },
    },
    {
        "name": "gpu_reap_idle_gpus",
        "description": "Run Idle-GPU Auto-Reaper policy (defaults to safe dry_run=true) to identify or reclaim zombie GPU allocations.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "dry_run": {"type": "boolean", "default": True},
                "force": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "gpu_carbon_estimate",
        "description": "Generate carbon-aware FinOps report (kWh and kgCO2e) across GPU workloads.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "gpu_capacity_roi",
        "description": "Calculate 3-year Buy-On-Prem vs Cloud-Burst break-even ROI for a target GPU fleet.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "gpu_sku": {"type": "string", "default": "NVIDIA-H100-80GB"},
                "gpu_count": {"type": "integer", "default": 8},
                "expected_utilization_pct": {"type": "number", "default": 75.0},
            },
        },
    },
    {
        "name": "gpu_generate_invoice",
        "description": "Generate an official SHA-256 signed cost-center monthly GPU invoice.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "team_id": {"type": "string"},
                "cost_center": {"type": "string", "default": "CC-AI"},
                "line_items": {"type": "array", "items": {"type": "object"}},
            },
            "required": ["team_id"],
        },
    },
    {
        "name": "gpu_k8s_apply_manifest",
        "description": "Apply a Kubernetes manifest via the Zero-SSH in-cluster actuator (defaults to safe dry_run=true; requires ops:admin).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "manifest": {"type": "object"},
                "dry_run": {"type": "boolean", "default": True},
            },
            "required": ["manifest"],
        },
    },
    {
        "name": "gpu_storage_gc",
        "description": "Inspect platform_ext PostgreSQL storage stats and optionally prune expired records (dry_run=true default).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "dry_run": {"type": "boolean", "default": True},
                "retention_days": {"type": "integer", "default": 30},
            },
        },
    },
    {
        "name": "gpu_list_volumes",
        "description": "List 3-tier managed persistent volumes (K8s PVCs, adopted PVCs, S3/MinIO buckets, NFS exports) and tenant storage quota usage.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "cluster_id": {
                    "type": "string",
                    "description": "Optional cluster filter (returns cluster volumes + multi-cluster S3/NFS volumes)",
                },
            },
        },
    },
    {
        "name": "gpu_create_volume",
        "description": (
            "Create a managed Kubernetes PVC (`tier=pvc_managed`), adopt an existing cluster PVC (`tier=pvc_existing`), "
            "or register a multi-cluster S3/MinIO/GCS (`tier=object_s3`) or NFS (`tier=nfs`) datasource. "
            "Set `provision_k8s=true` to provision/verify live on the target cluster."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Volume name (2-63 chars [a-z0-9_-])"},
                "tier": {
                    "type": "string",
                    "default": "pvc_managed",
                    "description": "pvc_managed | pvc_existing | object_s3 | nfs",
                },
                "cluster_id": {
                    "type": "string",
                    "description": "Target registered cluster ID (defaults to default cluster, or 'all' for object_s3/nfs)",
                },
                "namespace": {"type": "string", "default": "default"},
                "size_gib": {"type": "integer", "default": 100},
                "access_mode": {
                    "type": "string",
                    "default": "RWX",
                    "description": "RWX | RWO | ROX",
                },
                "storage_class": {"type": "string", "default": "longhorn"},
                "mount_path": {"type": "string", "default": "/mnt/shared"},
                "existing_pvc_name": {
                    "type": "string",
                    "description": "Required when tier=pvc_existing",
                },
                "bucket_uri": {
                    "type": "string",
                    "description": "Required when tier=object_s3 (e.g. s3://my-bucket/datasets)",
                },
                "endpoint_url": {"type": "string", "description": "Optional S3/MinIO endpoint URL"},
                "secret_name": {
                    "type": "string",
                    "description": "Optional Secrets Vault credential name for S3/GCS",
                },
                "nfs_server": {"type": "string", "description": "Required when tier=nfs"},
                "nfs_path": {
                    "type": "string",
                    "description": "Required when tier=nfs (absolute path)",
                },
                "ttl_days": {
                    "type": "integer",
                    "description": "Optional auto-expiration TTL in days (auto-cleaned by background GC when not mounted by active jobs)",
                },
                "provision_k8s": {
                    "type": "boolean",
                    "default": False,
                    "description": "If true, immediately create/verify live K8s PVC on target cluster",
                },
            },
            "required": ["name"],
        },
    },
    {
        "name": "gpu_delete_volume",
        "description": "Delete a registered volume from catalog (owner/admin RBAC + in-use active-job delete guard; optionally delete its managed K8s PVC when delete_k8s_pvc=true; adopted existing PVCs are never deleted).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "volume_id": {"type": "string", "description": "Volume ID to delete"},
                "delete_k8s_pvc": {"type": "boolean", "default": False},
                "force": {
                    "type": "boolean",
                    "default": False,
                    "description": "Admin-only bypass for in-use active job guard",
                },
            },
            "required": ["volume_id"],
        },
    },
    {
        "name": "gpu_resize_volume",
        "description": "Online-expand a persistent volume's size in GiB (validates owner/admin RBAC + user/team persistent storage quotas; patches live K8s PVC when patch_k8s=true).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "volume_id": {"type": "string", "description": "Volume ID to expand"},
                "new_size_gib": {
                    "type": "integer",
                    "description": "Target expanded size in GiB (must be > current size)",
                },
                "patch_k8s": {
                    "type": "boolean",
                    "default": True,
                    "description": "If true, PATCH the live Kubernetes PVC spec.resources.requests.storage",
                },
            },
            "required": ["volume_id", "new_size_gib"],
        },
    },
    {
        "name": "gpu_gc_expired_volumes",
        "description": "Garbage-collect TTL-expired persistent volumes safely (defaults to dry_run=true; always skips volumes currently mounted by active jobs; requires ops:admin).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "dry_run": {"type": "boolean", "default": True},
                "delete_k8s_pvc": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "gpu_job_k8s_manifest",
        "description": "Synthesize (or dry-run/launch via Kubernetes batch/v1 Job API) the full executable Kubernetes Job manifest for a scheduled job — combining GPU/CPU/RAM, Tier-1 ephemeral-storage, Tier-2/3 PVC/NFS/S3 volume mounts & initContainers, container image, and imagePullSecrets.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "job_id": {"type": "string", "description": "Scheduler job ID"},
                "namespace": {"type": "string", "default": "default"},
                "launch": {
                    "type": "boolean",
                    "default": False,
                    "description": "If true, invoke POST /launch-k8s instead of GET /k8s-manifest",
                },
                "dry_run": {
                    "type": "boolean",
                    "default": True,
                    "description": "When launch=true, defaults to dry_run=true (safe preview)",
                },
                "gpu_allocation_mode": {
                    "type": "string",
                    "default": "auto",
                    "description": "auto (auto-detects DRA v1 vs legacy nvidia.com/gpu) | dra | device_plugin",
                },
                "dra_device_class": {
                    "type": "string",
                    "default": "gpu.nvidia.com",
                    "description": "Kubernetes DRA v1 DeviceClass name (e.g. gpu.nvidia.com or mig.nvidia.com)",
                },
                "command": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Optional container entrypoint command override",
                },
            },
            "required": ["job_id"],
        },
    },
    {
        "name": "gpu_snapshot_volume",
        "description": "Create a CSI VolumeSnapshot (snapshot.storage.k8s.io/v1) for a managed/adopted PVC volume (owner/admin RBAC).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "volume_id": {"type": "string"},
                "label": {"type": "string"},
                "snapshot_class": {
                    "type": "string",
                    "description": "Optional VolumeSnapshotClass name (e.g. longhorn-snapclass)",
                },
                "create_k8s_snapshot": {
                    "type": "boolean",
                    "default": False,
                    "description": "If true, submit live CSI VolumeSnapshot to the cluster",
                },
            },
            "required": ["volume_id"],
        },
    },
    {
        "name": "gpu_restore_volume_snapshot",
        "description": "Restore a CSI VolumeSnapshot into a new managed PVC volume with spec.dataSource (enforces user & team persistent storage quotas).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "volume_id": {"type": "string", "description": "Source volume ID"},
                "snapshot_id": {"type": "string", "description": "Snapshot ID to restore from"},
                "new_name": {"type": "string", "description": "Name for the newly restored volume"},
                "size_gib": {
                    "type": "integer",
                    "description": "Optional target size (>= snapshot size)",
                },
                "provision_k8s": {"type": "boolean", "default": False},
            },
            "required": ["volume_id", "snapshot_id", "new_name"],
        },
    },
    {
        "name": "gpu_sync_volume_s3_secret",
        "description": "Push an object_s3 volume's encrypted Secrets Vault credentials into a target cluster Kubernetes Opaque Secret matching envFrom.secretRef.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "volume_id": {"type": "string"},
                "cluster_id": {"type": "string", "description": "Target registered cluster ID"},
                "namespace": {"type": "string", "default": "default"},
                "dry_run": {"type": "boolean", "default": False},
            },
            "required": ["volume_id"],
        },
    },
    {
        "name": "gpu_sync_k8s_job_status",
        "description": "Poll a launched Kubernetes batch/v1 Job status and auto-complete/fail the scheduler job to release RWO volume locks and ephemeral storage.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "job_id": {"type": "string"},
            },
            "required": ["job_id"],
        },
    },
    {
        "name": "gpu_my_usage_summary",
        "description": "Inspect your personal (or team/all for admins) GPU-hours, CPU core-hours, RAM GiB-hours, storage usage, monthly budget remaining, guardrail limits, daily usage series, and active notifications.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "days": {
                    "type": "integer",
                    "default": 14,
                    "description": "Lookback window in days (1-90)",
                },
                "scope": {
                    "type": "string",
                    "default": "me",
                    "description": "me | team | all (admin only)",
                },
                "cluster_id": {"type": "string", "description": "Optional cluster filter"},
            },
        },
    },
    {
        "name": "gpu_list_registries",
        "description": "List registered container registries (AWS ECR, GCP Artifact Registry, Docker Hub, GHCR, NVIDIA NGC, Harbor, In-Cluster OCI) and dynamic allowed image prefixes.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "cluster_id": {"type": "string", "description": "Optional cluster filter"},
            },
        },
    },
    {
        "name": "gpu_register_registry",
        "description": (
            "Register an existing external/cloud container image registry (aws_ecr | gcp_gar | dockerhub | ghcr | ngc | harbor | custom_oci) "
            "with encrypted credentials at rest and automatic dynamic image policy integration (requires ops:admin)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Registry name (e.g. prod-ecr, gcp-ml-gar, corp-harbor)",
                },
                "provider": {
                    "type": "string",
                    "description": "aws_ecr | gcp_gar | dockerhub | ghcr | ngc | harbor | custom_oci",
                },
                "endpoint": {
                    "type": "string",
                    "description": "Registry host (optional for dockerhub/ghcr/ngc/aws_ecr with account+region/gcp_gar with location)",
                },
                "repository_prefix": {
                    "type": "string",
                    "description": "Optional repository namespace prefix",
                },
                "username": {"type": "string"},
                "password": {"type": "string"},
                "token": {"type": "string"},
                "aws_account_id": {"type": "string"},
                "aws_region": {"type": "string", "default": "ap-northeast-2"},
                "aws_access_key_id": {"type": "string"},
                "aws_secret_access_key": {"type": "string"},
                "gcp_location": {"type": "string", "default": "asia-northeast3"},
                "service_account_json": {"type": "string"},
                "test_connection": {"type": "boolean", "default": False},
            },
            "required": ["name", "provider"],
        },
    },
    {
        "name": "gpu_provision_in_cluster_registry",
        "description": (
            "One-click provision (or generate K8s manifests for) an In-Cluster OCI Registry (registry2 or zot) "
            "with PVC storage, Service (NodePort/ClusterIP), and optional Pull-Through Cache upstream mirror (requires ops:admin)."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "default": "local-oci"},
                "cluster_id": {"type": "string", "description": "Target registered cluster ID"},
                "namespace": {"type": "string", "default": "gpu-platform-registry"},
                "engine": {
                    "type": "string",
                    "default": "registry2",
                    "description": "registry2 | zot",
                },
                "storage_class": {"type": "string", "default": "longhorn"},
                "size_gib": {"type": "integer", "default": 200},
                "service_type": {
                    "type": "string",
                    "default": "NodePort",
                    "description": "NodePort | ClusterIP",
                },
                "node_port": {"type": "integer", "default": 31550},
                "pull_through_upstream": {
                    "type": "string",
                    "description": "Optional upstream URL (e.g. https://registry-1.docker.io) for Pull-Through Cache",
                },
                "provision_k8s": {"type": "boolean", "default": False},
            },
            "required": ["name"],
        },
    },
    {
        "name": "gpu_sync_registry_pull_secret",
        "description": "Generate and upsert a Kubernetes `kubernetes.io/dockerconfigjson` imagePullSecret onto a registered cluster & namespace (auto-refreshes AWS ECR tokens; requires ops:admin).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "registry_id": {"type": "string"},
                "cluster_id": {"type": "string"},
                "namespace": {"type": "string", "default": "default"},
            },
            "required": ["registry_id", "cluster_id"],
        },
    },
    {
        "name": "gpu_diagnose_bottleneck",
        "description": "Diagnose GPU training bottlenecks (DataLoader I/O vs NCCL vs VRAM saturation) from utilization telemetry.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "sm_util_pct": {"type": "number"},
                "hbm_util_pct": {"type": "number"},
                "pcie_rx_gbps": {"type": "number", "default": 12.0},
            },
            "required": ["sm_util_pct", "hbm_util_pct"],
        },
    },
    {
        "name": "gpu_defrag_plan",
        "description": "Analyze cluster GPU fragmentation and recommend minimal migrations to free contiguous multi-GPU nodes.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "gpu_eval_tool_guardrail",
        "description": "Test AI Agent tool-call security guardrails (Allow / Deny / HITL) before executing sensitive actions.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "tool_name": {"type": "string"},
                "arguments": {"type": "object"},
            },
            "required": ["tool_name"],
        },
    },
    {
        "name": "gpu_run_model_eval",
        "description": "Run an A/B evaluation harness comparing two candidate LLM models on accuracy, JSON validity, and microcredit cost.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "default": "agent-ab-eval"},
                "candidates": {"type": "array", "items": {"type": "object"}},
                "cases": {"type": "array", "items": {"type": "object"}},
            },
            "required": ["candidates", "cases"],
        },
    },
    {
        "name": "gpu_bootstrap_team",
        "description": "1-Click provision a new team (Org/Team, budget cap, shared volume, scoped API key, welcome kit; requires ops:admin).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "team_name": {"type": "string"},
                "monthly_budget_microcredits": {"type": "integer", "default": 250000},
                "volume_size_gib": {"type": "integer", "default": 100},
            },
            "required": ["team_name"],
        },
    },
    {
        "name": "gpu_launch_workspace",
        "description": (
            "One-click launch (or preview manifest for) a live interactive GPU workspace "
            "(jupyterlab | vscode | tensorboard) with auto DRA v1 / legacy GPU allocation and optional Longhorn PVC mount."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Optional workspace name"},
                "preset": {
                    "type": "string",
                    "default": "jupyterlab",
                    "description": "jupyterlab | vscode | tensorboard",
                },
                "gpus": {"type": "integer", "default": 1, "minimum": 0, "maximum": 8},
                "cpus": {"type": "integer", "default": 4},
                "ram_gib": {"type": "integer", "default": 16},
                "idle_timeout_minutes": {"type": "integer", "default": 30},
                "cluster_id": {"type": "string"},
                "volume_name": {
                    "type": "string",
                    "description": "Optional managed PVC volume name to mount",
                },
                "git_repo": {
                    "type": "string",
                    "description": "Optional Git repo URL auto-cloned via initContainer into /workspace",
                },
                "git_branch": {"type": "string", "default": "main"},
                "mount_shared_cache": {"type": "boolean", "default": True},
                "grant_code": {
                    "type": "string",
                    "description": "Optional Research Grant / Project code (과제번호)",
                },
                "dry_run": {"type": "boolean", "default": True},
            },
        },
    },
    {
        "name": "gpu_job_training_metrics",
        "description": (
            "Fetch or ingest training metrics (step, loss, eval_loss, lr, accuracy) for a job with automatic log parsing "
            "and NaN / >3x loss spike divergence detection."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "job_id": {"type": "string"},
                "points": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "Optional structured points to ingest",
                },
                "log_text": {
                    "type": "string",
                    "description": "Optional raw training stdout/stderr to auto-parse loss metrics",
                },
            },
            "required": ["job_id"],
        },
    },
    {
        "name": "gpu_estimate_job_cost",
        "description": "Pre-submit cost, monthly budget impact %, and estimated queue wait-time calculator for a GPU/CPU job.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "gpus": {"type": "integer", "default": 1},
                "gpu_sku": {"type": "string", "default": "NVIDIA-H100-80GB"},
                "estimated_minutes": {"type": "integer", "default": 60},
                "priority_tier": {
                    "type": "string",
                    "default": "normal",
                    "description": "normal | urgent | preemptible | emergency",
                },
                "cluster_id": {"type": "string"},
            },
        },
    },
    {
        "name": "gpu_list_node_tags",
        "description": "List per-node custom tags, equipment metadata (장비명/장비번호/장비구분), and whether each server requires an equipment usage log (장비일지) and which template.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "cluster_id": {"type": "string", "description": "Optional cluster ID filter"},
            },
        },
    },
    {
        "name": "gpu_set_node_tags",
        "description": "Configure custom tags (e.g. ['benchmark', 'blackwell-lab']), equipment metadata, and equipment log policy (require_equipment_log + log_template_id) for a cluster node (requires ops:admin).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "cluster_id": {"type": "string"},
                "node_name": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}},
                "equipment_name": {"type": "string"},
                "equipment_number": {"type": "string"},
                "equipment_type": {"type": "string", "description": "주장비 | 부장비"},
                "require_equipment_log": {"type": "boolean"},
                "log_template_id": {
                    "type": "string",
                    "description": "tpl-itube-v1 | tpl-basic-lab | custom template ID",
                },
                "sync_k8s_labels": {"type": "boolean", "default": False},
            },
            "required": ["cluster_id", "node_name"],
        },
    },
    {
        "name": "gpu_list_equipment_log_templates",
        "description": "List available equipment usage log templates (including official 22-column i-Tube `tpl-itube-v1` and `tpl-basic-lab`) with exact field keys, required flags, and combo-box dropdown options.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "gpu_list_equipment_logs",
        "description": "List submitted or in-progress equipment usage logs (장비일지) filtered by cluster, node, template, or status.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "cluster_id": {"type": "string"},
                "node_name": {"type": "string"},
                "template_id": {"type": "string"},
                "status": {"type": "string", "description": "InProgress | Completed"},
                "scope": {"type": "string", "default": "me", "description": "me | all (admin)"},
            },
        },
    },
    {
        "name": "gpu_submit_equipment_log",
        "description": "Submit a validated equipment usage log entry (장비일지) using the selected template (e.g. `tpl-itube-v1`).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "template_id": {"type": "string", "default": "tpl-itube-v1"},
                "cluster_id": {"type": "string"},
                "node_name": {"type": "string"},
                "job_id": {"type": "string"},
                "status": {
                    "type": "string",
                    "default": "Completed",
                    "description": "InProgress | Completed",
                },
                "values": {
                    "type": "object",
                    "description": "Template field values (e.g. usage_purpose, usage_type, disclosure, detail_content, start_date, end_date, usage_hours)",
                },
            },
            "required": ["values"],
        },
    },
    {
        "name": "gpu_finalize_equipment_log",
        "description": "Finalize an InProgress equipment usage log after job/experiment completion, auto-calculating end_date & usage_hours and optionally adding remarks/results.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "log_id": {"type": "string"},
                "values": {
                    "type": "object",
                    "description": "Optional field updates (e.g. remarks, usage_hours, end_date, detail_content)",
                },
            },
            "required": ["log_id"],
        },
    },
    {
        "name": "gpu_equipment_log_defaults",
        "description": "Get or save your personal Equipment Log Default Profile (affiliation, user_name, default usage_purpose, default grant_code) so future job/workspace submissions auto-fill required i-Tube equipment logs without repetitive typing.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "default": "get", "description": "get | save"},
                "default_template_id": {"type": "string"},
                "default_grant_code": {"type": "string"},
                "values": {
                    "type": "object",
                    "description": "Default equipment log field values to persist",
                },
            },
        },
    },
    {
        "name": "gpu_compare_training_runs",
        "description": "Overlay and compare training loss / eval_loss / accuracy curves across 2 to 8 jobs simultaneously.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "job_ids": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of job IDs to compare",
                },
                "metric": {
                    "type": "string",
                    "default": "loss",
                    "description": "loss | eval_loss | lr | accuracy",
                },
            },
            "required": ["job_ids"],
        },
    },
    {
        "name": "gpu_volume_files",
        "description": "Zero-SSH file browser for managed PVC volumes: list, read, upload, or delete scripts/configs directly.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "volume_id": {"type": "string"},
                "action": {
                    "type": "string",
                    "default": "list",
                    "description": "list | read | upload | delete",
                },
                "path": {
                    "type": "string",
                    "description": "Relative path inside volume (e.g. configs/train.yaml)",
                },
                "content": {
                    "type": "string",
                    "description": "UTF-8 file content for upload action",
                },
            },
            "required": ["volume_id"],
        },
    },
    {
        "name": "gpu_list_grants",
        "description": "List registered Research Grants / Projects (과제) with budget, GPU-hour quota, and funding agency.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "gpu_grant_report",
        "description": "Generate an aggregated Research Grant compliance report (GPU-hrs, CPU-hrs, spend, jobs, workspaces, and linked i-Tube equipment logs) for a grant_code.",
        "inputSchema": {
            "type": "object",
            "properties": {"grant_code": {"type": "string"}},
            "required": ["grant_code"],
        },
    },
    {
        "name": "gpu_admin_inbox",
        "description": "View or decide items in the Unified Admin Approval Inbox (4-Eyes PendingApproval jobs, quota boost requests, and credit top-up requests). Requires admin role.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "default": "list", "description": "list | decide"},
                "kind": {"type": "string", "description": "job | quota | topup (for decide)"},
                "item_id": {"type": "string", "description": "Item ID (for decide)"},
                "decision": {"type": "string", "description": "approve | reject (for decide)"},
                "note": {"type": "string"},
            },
        },
    },
    {
        "name": "gpu_node_maintenance",
        "description": "Put a cluster node into maintenance: cordon (block new scheduling), safe_drain (cordon + checkpoint-evacuate running jobs + finalize equipment logs), or uncordon. Requires admin role.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "cluster_id": {"type": "string"},
                "node_name": {"type": "string"},
                "action": {"type": "string", "description": "cordon | safe_drain | uncordon"},
                "reason": {"type": "string"},
            },
            "required": ["cluster_id", "node_name", "action"],
        },
    },
    {
        "name": "gpu_cluster_cert_expiry",
        "description": "Inspect X.509 client certificate expiry dates across all registered Kubernetes cluster kubeconfigs (alerts on D-30 warn / D-7 critical / expired). Requires admin role.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "gpu_zombie_reaper_run",
        "description": "Run the 2-Stage Zombie GPU Auto-Reaper (Stage 1 idle warn -> Stage 2 auto-checkpoint + reclaim GPU + finalize equipment log; honors keep-alive exempt tag). Requires admin role.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "dry_run": {"type": "boolean", "default": True},
                "idle_observations": {"type": "array", "items": {"type": "object"}},
            },
        },
    },
    {
        "name": "gpu_reconciler_status",
        "description": "Inspect the Autonomous Background Reconciler daemon status, interval config, and recent hands-free control-loop ticks.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "gpu_reconciler_tick",
        "description": "Trigger an immediate Autonomous Reconciler tick (zombie reaper + volume TTL GC + cert expiry check + K8s job sync + outbound alerts). Requires admin role.",
        "inputSchema": {
            "type": "object",
            "properties": {"dry_run": {"type": "boolean", "default": True}},
        },
    },
    {
        "name": "gpu_alert_channels",
        "description": "List or register outbound Slack / Discord / Webhook alert channels with HMAC-SHA256 signing. Requires admin role.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "default": "list", "description": "list | create"},
                "name": {"type": "string"},
                "channel_type": {
                    "type": "string",
                    "default": "slack",
                    "description": "slack | discord | webhook",
                },
                "webhook_url": {"type": "string"},
                "events": {"type": "array", "items": {"type": "string"}},
            },
        },
    },
    {
        "name": "gpu_launch_distributed_job",
        "description": "Generate or launch a Multi-Node Distributed Training job (Kubeflow PyTorchJob, VolcanoJob, or native K8s IndexedJob) with torchrun/DeepSpeed, NCCL IB/Ethernet tuning, and Elastic Fault Tolerance.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "backend": {
                    "type": "string",
                    "default": "pytorchjob",
                    "description": "pytorchjob | volcano | indexed_job",
                },
                "framework": {
                    "type": "string",
                    "default": "torchrun_fsdp",
                    "description": "torchrun_fsdp | deepspeed_zero3 | megatron_3d | grpo_rlhf",
                },
                "nnodes": {"type": "integer", "default": 2},
                "gpus_per_node": {"type": "integer", "default": 4},
                "interconnect": {
                    "type": "string",
                    "default": "ethernet",
                    "description": "ethernet | infiniband | roce",
                },
                "entrypoint": {"type": "string", "default": "train.py"},
                "checkpoint_pvc": {"type": "string"},
                "dry_run": {"type": "boolean", "default": True},
            },
            "required": ["name"],
        },
    },
    {
        "name": "gpu_report_xid_event",
        "description": "Report a DCGM GPU XID hardware fault (e.g. XID 48 DBE, XID 74 NVLink, XID 79 Off-Bus); fatal XIDs automatically cordon & safe-drain the node, re-queue affected jobs onto healthy nodes, and send critical alerts. Requires admin role.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "cluster_id": {"type": "string", "default": "in-cluster-local"},
                "node_name": {"type": "string"},
                "gpu_index": {"type": "integer", "default": 0},
                "xid_code": {"type": "integer"},
                "auto_heal": {"type": "boolean", "default": True},
            },
            "required": ["node_name", "xid_code"],
        },
    },
    {
        "name": "gpu_volume_presigned_url",
        "description": "Generate an AWS SigV4 presigned PUT/GET URL for large dataset/checkpoint uploads on S3/MinIO volumes plus a Zero-SSH K8s PVC Transfer Gateway Pod manifest.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "volume_id": {"type": "string"},
                "path": {"type": "string"},
                "method": {"type": "string", "default": "PUT"},
            },
            "required": ["volume_id", "path"],
        },
    },
    {
        "name": "gpu_provision_team_isolation",
        "description": "Generate (or live-apply) a 4-object Hard Multi-Tenancy K8s Bundle for a team: Namespace (Pod Security Standards) + cross-tenant deny NetworkPolicy + ResourceQuota + LimitRange. Requires admin role.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "team_id": {"type": "string"},
                "max_gpus": {"type": "integer", "default": 8},
                "max_cpu_cores": {"type": "integer", "default": 64},
                "max_storage_gib": {"type": "integer", "default": 2000},
                "pod_security_level": {"type": "string", "default": "baseline"},
                "apply_live": {"type": "boolean", "default": False},
            },
            "required": ["team_id"],
        },
    },
    {
        "name": "gpu_backup_export",
        "description": "Export a SHA-256 signed logical DR backup snapshot of tenant governance, teams, grants, node tags, and equipment log state (secrets redacted). Requires admin role.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


async def _dispatch_tool_in_process(
    app,
    authorization: str,
    name: str,
    args: dict[str, Any],
) -> tuple[Any, bool]:
    """Execute an MCP tool call in-process against the FastAPI ASGI app with caller's Bearer token."""
    headers = {"Authorization": authorization, "Accept": "application/json"}
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://in-process") as client:

        async def _req(
            method: str, path: str, json_body: dict[str, Any] | None = None
        ) -> tuple[Any, bool]:
            r = await client.request(method, path, headers=headers, json=json_body)
            try:
                data = r.json()
            except Exception:
                data = {"text": r.text, "status_code": r.status_code}
            return data, r.status_code >= 400

        if name == "gpu_list_clusters":
            return await _req("GET", "/api/v1/clusters")
        if name == "gpu_cluster_topology":
            qs = (
                f"?cluster_id={urllib.parse.quote(str(args['cluster_id']))}"
                if args.get("cluster_id")
                else ""
            )
            return await _req("GET", f"/api/v1/cluster-monitor/topology{qs}")
        if name == "gpu_cluster_services":
            qs = (
                f"?cluster_id={urllib.parse.quote(str(args['cluster_id']))}"
                if args.get("cluster_id")
                else ""
            )
            return await _req("GET", f"/api/v1/cluster-monitor/services{qs}")
        if name == "gpu_cluster_storage":
            qs = (
                f"?cluster_id={urllib.parse.quote(str(args['cluster_id']))}"
                if args.get("cluster_id")
                else ""
            )
            return await _req("GET", f"/api/v1/cluster-monitor/storage{qs}")
        if name == "gpu_get_pod_logs":
            ns = urllib.parse.quote(str(args["namespace"]), safe="")
            pod = urllib.parse.quote(str(args["pod_name"]), safe="")
            qs = urllib.parse.urlencode(
                {
                    "tail_lines": int(args.get("tail_lines", 120)),
                    "previous": str(bool(args.get("previous", False))).lower(),
                    **({"container": str(args["container"])} if args.get("container") else {}),
                    **({"cluster_id": str(args["cluster_id"])} if args.get("cluster_id") else {}),
                }
            )
            return await _req("GET", f"/api/v1/cluster-monitor/pods/{ns}/{pod}/logs?{qs}")
        if name == "gpu_smart_match_gpu":
            return await _req("POST", "/api/v1/allocator/match", args)
        if name == "gpu_smart_allocate_gpu":
            return await _req("POST", "/api/v1/allocator/allocate", args)
        if name == "gpu_release_gpu_allocation":
            aid = urllib.parse.quote(str(args["allocation_id"]), safe="")
            return await _req("POST", f"/api/v1/allocator/release/{aid}", {})
        if name == "gpu_submit_scheduler_job":
            return await _req("POST", "/api/v1/scheduler/jobs", args)
        if name == "gpu_cluster_status":
            ver, _ = await _req("GET", "/version")
            fs, _ = await _req("GET", "/api/v1/fair-share")
            slo, _ = await _req("GET", "/api/v1/monitoring/slo")
            return {"version": ver, "fair_share": fs, "slo": slo}, False
        if name == "gpu_cluster_monitor_overview":
            return await _req("GET", "/api/v1/cluster-monitor/overview")
        if name == "gpu_idle_gpu_radar":
            qs = urllib.parse.urlencode(
                {
                    "sm_threshold_pct": args.get("sm_threshold_pct", 5.0),
                    "min_idle_minutes": args.get("min_idle_minutes", 30.0),
                }
            )
            return await _req("GET", f"/api/v1/cluster-monitor/idle-radar?{qs}")
        if name == "gpu_cluster_alerts":
            qs = f"?status={urllib.parse.quote(str(args['status']))}" if args.get("status") else ""
            return await _req("GET", f"/api/v1/cluster-monitor/alerts{qs}")
        if name == "gpu_ask_copilot":
            return await _req("POST", "/api/v1/copilot/query", {"query": str(args["query"])})
        if name == "gpu_smart_submit_advisor":
            return await _req("POST", "/api/v1/advisor/submit-plan", args)
        if name == "gpu_find_calendar_slots":
            return await _req("POST", "/api/v1/reservations/calendar/find-slots", args)
        if name == "gpu_calendar_book":
            return await _req("POST", "/api/v1/reservations/calendar", args)
        if name == "gpu_deploy_hf_model":
            return await _req("POST", "/api/v1/quick/deploy-model", args)
        if name == "gpu_diagnose_failure":
            return await _req("POST", "/api/v1/diagnostics/analyze-failure", args)
        if name == "gpu_plan_3d_parallel":
            return await _req("POST", "/api/v1/training/plan-3d-parallel", args)
        if name == "gpu_plan_grpo":
            return await _req("POST", "/api/v1/ai-workloads/grpo-plan", args)
        if name == "gpu_scheduler_simulate":
            return await _req("POST", "/api/v1/scheduler/simulate", args)
        if name == "gpu_queue_explain":
            jid = urllib.parse.quote(str(args["job_id"]), safe="")
            return await _req("GET", f"/api/v1/scheduler/jobs/{jid}/explain")
        if name == "gpu_iam_evaluate":
            return await _req("POST", "/api/v1/iam/evaluate", args)
        if name == "gpu_blueprints_preview":
            if args.get("blueprint_id"):
                bid = urllib.parse.quote(str(args["blueprint_id"]), safe="")
                return await _req("POST", f"/api/v1/blueprints/{bid}/preview", args)
            return await _req("GET", "/api/v1/blueprints")
        if name == "gpu_pack_serving_models":
            return await _req("POST", "/api/v1/serving-fleet/pack", args)
        if name == "gpu_deploy_app":
            return await _req("POST", "/api/v1/apps", args)
        if name == "gpu_workspace_connect_profile":
            wid = urllib.parse.quote(str(args["workspace_id"]), safe="")
            return await _req("POST", f"/api/v1/workspaces/{wid}/connect-profile", args)
        if name == "gpu_checkpoint_catalog":
            return await _req("GET", "/api/v1/checkpoints/catalog")
        if name == "gpu_migrate_slurm":
            return await _req("POST", "/api/v1/migrate/slurm", args)
        if name == "gpu_reap_idle_gpus":
            return await _req("POST", "/api/v1/cluster-monitor/reap-idle", args)
        if name == "gpu_carbon_estimate":
            return await _req("GET", "/api/v1/finops/carbon-report")
        if name == "gpu_capacity_roi":
            return await _req("POST", "/api/v1/capacity/roi-plan", args)
        if name == "gpu_generate_invoice":
            return await _req("POST", "/api/v1/billing/invoices/generate", args)
        if name == "gpu_k8s_apply_manifest":
            return await _req("POST", "/api/v1/execution/k8s/apply", args)
        if name == "gpu_storage_gc":
            if args.get("dry_run", True):
                return await _req("GET", "/api/v1/ops/storage/stats")
            return await _req("POST", "/api/v1/ops/storage/gc", args)
        if name == "gpu_list_volumes":
            qs = (
                f"?cluster_id={urllib.parse.quote(str(args['cluster_id']))}"
                if args.get("cluster_id")
                else ""
            )
            return await _req("GET", f"/api/v1/volumes{qs}")
        if name == "gpu_create_volume":
            return await _req("POST", "/api/v1/volumes", args)
        if name == "gpu_delete_volume":
            vid = urllib.parse.quote(str(args["volume_id"]), safe="")
            qparams: dict[str, str] = {}
            if bool(args.get("delete_k8s_pvc", False)):
                qparams["delete_k8s_pvc"] = "true"
            if bool(args.get("force", False)):
                qparams["force"] = "true"
            qs = f"?{urllib.parse.urlencode(qparams)}" if qparams else ""
            return await _req("DELETE", f"/api/v1/volumes/{vid}{qs}")
        if name == "gpu_resize_volume":
            vid = urllib.parse.quote(str(args["volume_id"]), safe="")
            return await _req(
                "POST",
                f"/api/v1/volumes/{vid}/resize",
                {
                    "new_size_gib": int(args["new_size_gib"]),
                    "patch_k8s": bool(args.get("patch_k8s", True)),
                },
            )
        if name == "gpu_gc_expired_volumes":
            return await _req(
                "POST",
                "/api/v1/volumes/gc",
                {
                    "dry_run": bool(args.get("dry_run", True)),
                    "delete_k8s_pvc": bool(args.get("delete_k8s_pvc", False)),
                },
            )
        if name == "gpu_job_k8s_manifest":
            jid = urllib.parse.quote(str(args["job_id"]), safe="")
            mode_arg = str(args.get("gpu_allocation_mode") or "auto")
            dc_arg = str(args.get("dra_device_class") or "gpu.nvidia.com")
            if bool(args.get("launch", False)):
                body: dict[str, Any] = {
                    "namespace": str(args.get("namespace") or "default"),
                    "dry_run": bool(args.get("dry_run", True)),
                    "gpu_allocation_mode": mode_arg,
                    "dra_device_class": dc_arg,
                }
                if args.get("command"):
                    body["command"] = list(args["command"])
                return await _req("POST", f"/api/v1/scheduler/jobs/{jid}/launch-k8s", body)
            qs = urllib.parse.urlencode(
                {
                    "namespace": str(args.get("namespace") or "default"),
                    "gpu_allocation_mode": mode_arg,
                    "dra_device_class": dc_arg,
                }
            )
            return await _req("GET", f"/api/v1/scheduler/jobs/{jid}/k8s-manifest?{qs}")
        if name == "gpu_snapshot_volume":
            vid = urllib.parse.quote(str(args["volume_id"]), safe="")
            return await _req(
                "POST",
                f"/api/v1/volumes/{vid}/snapshots",
                {
                    "label": str(args.get("label") or ""),
                    "snapshot_class": str(args.get("snapshot_class") or ""),
                    "create_k8s_snapshot": bool(args.get("create_k8s_snapshot", False)),
                },
            )
        if name == "gpu_restore_volume_snapshot":
            vid = urllib.parse.quote(str(args["volume_id"]), safe="")
            sid = urllib.parse.quote(str(args["snapshot_id"]), safe="")
            body_r: dict[str, Any] = {
                "new_name": str(args["new_name"]),
                "provision_k8s": bool(args.get("provision_k8s", False)),
            }
            if args.get("size_gib") is not None:
                body_r["size_gib"] = int(args["size_gib"])
            return await _req("POST", f"/api/v1/volumes/{vid}/snapshots/{sid}/restore", body_r)
        if name == "gpu_sync_volume_s3_secret":
            vid = urllib.parse.quote(str(args["volume_id"]), safe="")
            return await _req(
                "POST",
                f"/api/v1/volumes/{vid}/sync-secret",
                {
                    "cluster_id": str(args.get("cluster_id") or ""),
                    "namespace": str(args.get("namespace") or "default"),
                    "dry_run": bool(args.get("dry_run", False)),
                },
            )
        if name == "gpu_sync_k8s_job_status":
            jid = urllib.parse.quote(str(args["job_id"]), safe="")
            return await _req("POST", f"/api/v1/scheduler/jobs/{jid}/sync-k8s", {})
        if name == "gpu_my_usage_summary":
            qmap: dict[str, Any] = {
                "days": int(args.get("days", 14)),
                "scope": str(args.get("scope") or "me"),
            }
            if args.get("cluster_id"):
                qmap["cluster_id"] = str(args["cluster_id"])
            return await _req("GET", f"/api/v1/my/usage-summary?{urllib.parse.urlencode(qmap)}")
        if name == "gpu_list_registries":
            qs = (
                f"?cluster_id={urllib.parse.quote(str(args['cluster_id']))}"
                if args.get("cluster_id")
                else ""
            )
            return await _req("GET", f"/api/v1/registries{qs}")
        if name == "gpu_register_registry":
            return await _req("POST", "/api/v1/registries", args)
        if name == "gpu_provision_in_cluster_registry":
            return await _req("POST", "/api/v1/registries/provision-in-cluster", args)
        if name == "gpu_sync_registry_pull_secret":
            rid = urllib.parse.quote(str(args["registry_id"]), safe="")
            return await _req("POST", f"/api/v1/registries/{rid}/sync-secret", args)
        if name == "gpu_diagnose_bottleneck":
            return await _req("POST", "/api/v1/telemetry/diagnose-bottleneck", args)
        if name == "gpu_defrag_plan":
            return await _req("POST", "/api/v1/optimizer/defrag-plan", args)
        if name == "gpu_eval_tool_guardrail":
            return await _req("POST", "/api/v1/guardrails/tools/evaluate", args)
        if name == "gpu_run_model_eval":
            return await _req("POST", "/api/v1/evals/runs", args)
        if name == "gpu_bootstrap_team":
            return await _req("POST", "/api/v1/onboarding/bootstrap-team", args)
        if name == "gpu_launch_workspace":
            return await _req("POST", "/api/v1/workspaces/live", args)
        if name == "gpu_job_training_metrics":
            jid = urllib.parse.quote(str(args["job_id"]), safe="")
            if args.get("points") or args.get("log_text"):
                return await _req(
                    "POST",
                    f"/api/v1/scheduler/jobs/{jid}/metrics",
                    {
                        "points": args.get("points") or [],
                        "log_text": str(args.get("log_text") or ""),
                    },
                )
            return await _req("GET", f"/api/v1/scheduler/jobs/{jid}/metrics")
        if name == "gpu_estimate_job_cost":
            qmap_c: dict[str, Any] = {
                "gpus": int(args.get("gpus", 1)),
                "gpu_sku": str(args.get("gpu_sku") or "NVIDIA-H100-80GB"),
                "estimated_minutes": int(args.get("estimated_minutes", 60)),
                "priority_tier": str(args.get("priority_tier") or "normal"),
            }
            if args.get("cluster_id"):
                qmap_c["cluster_id"] = str(args["cluster_id"])
            return await _req(
                "GET", f"/api/v1/scheduler/estimate-cost?{urllib.parse.urlencode(qmap_c)}"
            )
        if name == "gpu_list_node_tags":
            qs_nt = (
                f"?cluster_id={urllib.parse.quote(str(args['cluster_id']))}"
                if args.get("cluster_id")
                else ""
            )
            return await _req("GET", f"/api/v1/nodes/tags{qs_nt}")
        if name == "gpu_set_node_tags":
            cid_nt = urllib.parse.quote(str(args["cluster_id"]), safe="")
            nn_nt = urllib.parse.quote(str(args["node_name"]), safe="")
            return await _req("PUT", f"/api/v1/clusters/{cid_nt}/nodes/{nn_nt}/governance", args)
        if name == "gpu_list_equipment_log_templates":
            return await _req("GET", "/api/v1/equipment-logs/templates")
        if name == "gpu_list_equipment_logs":
            qmap_el = {
                k: str(args[k])
                for k in ("cluster_id", "node_name", "template_id", "status", "scope")
                if args.get(k)
            }
            qs_el = f"?{urllib.parse.urlencode(qmap_el)}" if qmap_el else ""
            return await _req("GET", f"/api/v1/equipment-logs{qs_el}")
        if name == "gpu_submit_equipment_log":
            return await _req("POST", "/api/v1/equipment-logs", args)
        if name == "gpu_finalize_equipment_log":
            lid = urllib.parse.quote(str(args["log_id"]), safe="")
            return await _req(
                "POST",
                f"/api/v1/equipment-logs/{lid}/finalize",
                {"values": args.get("values") or {}},
            )
        if name == "gpu_equipment_log_defaults":
            if str(args.get("action") or "get").lower() == "save":
                return await _req("PUT", "/api/v1/equipment-logs/defaults", args)
            return await _req("GET", "/api/v1/equipment-logs/defaults")
        if name == "gpu_compare_training_runs":
            return await _req(
                "POST",
                "/api/v1/scheduler/metrics/compare",
                {"job_ids": args.get("job_ids") or [], "metric": args.get("metric") or "loss"},
            )
        if name == "gpu_volume_files":
            vid = urllib.parse.quote(str(args["volume_id"]), safe="")
            act = str(args.get("action") or "list").lower()
            fpath = str(args.get("path") or "")
            if act == "upload":
                return await _req(
                    "POST",
                    f"/api/v1/volumes/{vid}/files",
                    {"path": fpath, "content": args.get("content") or ""},
                )
            if act == "delete":
                return await _req(
                    "DELETE", f"/api/v1/volumes/{vid}/files?path={urllib.parse.quote(fpath)}"
                )
            if act == "read" and fpath:
                return await _req(
                    "GET", f"/api/v1/volumes/{vid}/files?path={urllib.parse.quote(fpath)}"
                )
            return await _req("GET", f"/api/v1/volumes/{vid}/files")
        if name == "gpu_list_grants":
            return await _req("GET", "/api/v1/grants")
        if name == "gpu_grant_report":
            gc = urllib.parse.quote(str(args["grant_code"]), safe="")
            return await _req("GET", f"/api/v1/grants/{gc}/report?fmt=json")
        if name == "gpu_admin_inbox":
            if str(args.get("action") or "list").lower() == "decide":
                k_in = urllib.parse.quote(str(args.get("kind") or ""), safe="")
                iid = urllib.parse.quote(str(args.get("item_id") or ""), safe="")
                return await _req(
                    "POST",
                    f"/api/v1/admin/inbox/{k_in}/{iid}/decide",
                    {"decision": args.get("decision") or "approve", "note": args.get("note") or ""},
                )
            return await _req("GET", "/api/v1/admin/inbox")
        if name == "gpu_node_maintenance":
            cid_m = urllib.parse.quote(str(args["cluster_id"]), safe="")
            nn_m = urllib.parse.quote(str(args["node_name"]), safe="")
            return await _req(
                "POST",
                f"/api/v1/clusters/{cid_m}/nodes/{nn_m}/maintenance",
                {"action": args.get("action") or "cordon", "reason": args.get("reason") or ""},
            )
        if name == "gpu_cluster_cert_expiry":
            return await _req("GET", "/api/v1/clusters/cert-expiry")
        if name == "gpu_zombie_reaper_run":
            return await _req(
                "POST",
                "/api/v1/ops/zombie-reaper/run",
                {
                    "dry_run": bool(args.get("dry_run", True)),
                    "idle_observations": args.get("idle_observations"),
                },
            )
        if name == "gpu_reconciler_status":
            return await _req("GET", "/api/v1/ops/reconciler/status")
        if name == "gpu_reconciler_tick":
            return await _req(
                "POST", "/api/v1/ops/reconciler/tick", {"dry_run": bool(args.get("dry_run", True))}
            )
        if name == "gpu_alert_channels":
            if str(args.get("action") or "list").lower() == "create":
                return await _req("POST", "/api/v1/ops/alert-channels", args)
            return await _req("GET", "/api/v1/ops/alert-channels")
        if name == "gpu_launch_distributed_job":
            return await _req("POST", "/api/v1/distributed/jobs", args)
        if name == "gpu_report_xid_event":
            return await _req("POST", "/api/v1/ops/xid-events", args)
        if name == "gpu_volume_presigned_url":
            vid = urllib.parse.quote(str(args["volume_id"]), safe="")
            return await _req(
                "POST",
                f"/api/v1/volumes/{vid}/presigned-url",
                {"path": args.get("path") or "", "method": args.get("method") or "PUT"},
            )
        if name == "gpu_provision_team_isolation":
            t_id = urllib.parse.quote(str(args["team_id"]), safe="")
            return await _req("POST", f"/api/v1/teams/{t_id}/k8s-isolation", args)
        if name == "gpu_backup_export":
            return await _req("GET", "/api/v1/ops/backup/snapshot")

    return {"error": f"Unknown MCP tool: {name}"}, True


MCP_RESOURCES = [
    {
        "uri": "gpu://workflow-guide",
        "name": "Autonomous GPU Cloud Agent Workflow Guide",
        "mimeType": "text/plain",
        "description": "Step-by-step guide for AI agents discovering clusters, matching/allocating GPUs, checking logs, and releasing claims.",
    },
    {
        "uri": "gpu://clusters",
        "name": "Registered Kubernetes GPU Clusters",
        "mimeType": "application/json",
        "description": "Live list of registered Kubernetes clusters and health status.",
    },
    {
        "uri": "gpu://topology",
        "name": "Live Cluster Hardware & GPU Topology",
        "mimeType": "application/json",
        "description": "Real-time node, GPU, VRAM, interconnect, and free GPU slots.",
    },
    {
        "uri": "gpu://storage",
        "name": "Live Storage & DiskPressure Inventory",
        "mimeType": "application/json",
        "description": "Per-node physical disk capacity, schedulable free GiB, and DiskPressure alerts.",
    },
]


def register_mcp_http_routes(app, uow_factory, run, token_parser) -> None:
    """Register remote Streamable HTTP MCP endpoints (`GET /mcp/info`, `POST /mcp`)."""

    @app.get("/mcp/info", include_in_schema=True, tags=["mcp"])
    def mcp_discovery_info(request: Request):
        """Public discovery metadata for AI Agents & MCP clients (zero secrets)."""
        base = str(request.base_url).rstrip("/")
        mcp_url = f"{base}/mcp"
        return JSONResponse(
            {
                "name": "kube-gpu-cloud-mcp",
                "version": MCP_SERVER_VERSION,
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "endpoint": mcp_url,
                "transports": ["streamable-http", "stdio"],
                "auth": {
                    "type": "bearer",
                    "header": "Authorization: Bearer <gp_sk_...>",
                    "self_service_key_endpoint": f"{base}/api/v1/api-keys",
                },
                "tool_count": len(MCP_TOOLS),
                "tools": [{"name": t["name"], "description": t["description"]} for t in MCP_TOOLS],
                "instructions": MCP_AGENT_INSTRUCTIONS,
                "client_configs": {
                    "cursor_antigravity": {
                        "mcpServers": {
                            "kube-gpu-cloud": {
                                "url": mcp_url,
                                "headers": {"Authorization": "Bearer <YOUR_API_KEY>"},
                            }
                        }
                    },
                    "claude_desktop_stdio": {
                        "mcpServers": {
                            "kube-gpu-cloud": {
                                "command": "gpuctl",
                                "args": ["mcp-serve"],
                                "env": {
                                    "GPU_PLATFORM_BASE_URL": base,
                                    "GPU_PLATFORM_API_KEY": "<YOUR_API_KEY>",
                                },
                            }
                        }
                    },
                },
            }
        )

    @app.post("/mcp", include_in_schema=True, tags=["mcp"])
    async def mcp_streamable_http_endpoint(
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        """MCP Streamable HTTP JSON-RPC 2.0 endpoint authenticated by user Bearer token or Scoped API Key."""
        if not authorization or not authorization.startswith("Bearer "):
            return JSONResponse(
                {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {
                        "code": -32001,
                        "message": "Missing Authorization: Bearer <gp_sk_...> header",
                    },
                },
                status_code=401,
                headers={"WWW-Authenticate": 'Bearer realm="kube-gpu-cloud-mcp"'},
            )
        # Validate caller credential (works for local user sessions, scoped API keys, and OIDC tokens)
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        try:
            msg = await request.json()
        except Exception:
            return JSONResponse(
                {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}},
                status_code=400,
            )

        if not isinstance(msg, dict):
            return JSONResponse(
                {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32600, "message": "Invalid Request"},
                },
                status_code=400,
            )

        req_id = msg.get("id")
        method = str(msg.get("method") or "")
        params = msg.get("params") or {}

        if method in {"notifications/initialized", "notifications/cancelled"}:
            return Response(status_code=202)
        if method == "ping":
            return JSONResponse({"jsonrpc": "2.0", "id": req_id, "result": {}})
        if method == "initialize":
            return JSONResponse(
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "protocolVersion": MCP_PROTOCOL_VERSION,
                        "capabilities": {"tools": {}, "resources": {}},
                        "serverInfo": {
                            "name": "kube-gpu-cloud-mcp",
                            "version": MCP_SERVER_VERSION,
                        },
                        "instructions": MCP_AGENT_INSTRUCTIONS,
                    },
                }
            )
        if method == "tools/list":
            return JSONResponse({"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS}})
        if method == "tools/call":
            tname = str(params.get("name") or "")
            targs = params.get("arguments") or {}
            if not isinstance(targs, dict):
                targs = {}
            gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
            if gr_mgr is not None:
                mcp_cid = str(targs.get("cluster_id") or "").strip() or None
                mcp_is_auto = (mcp_cid or "").lower() == "auto"
                mcp_submit_tools = {
                    "gpu_smart_allocate_gpu",
                    "gpu_submit_scheduler_job",
                    "gpu_k8s_apply_manifest",
                }
                mcp_c_action = "submit" if tname in mcp_submit_tools else "read"
                # For cluster_id="auto" or smart allocator auto-routing, defer per-cluster RBAC to the allocator's eligible cluster filter
                if mcp_is_auto:
                    eff_check_cid = None
                elif mcp_cid is not None:
                    eff_check_cid = mcp_cid
                elif tname in mcp_submit_tools:
                    reg = getattr(app.state, "cluster_registry", None)
                    d_cls = (
                        reg.get_default_cluster(tid)
                        if (reg is not None and hasattr(reg, "get_default_cluster"))
                        else None
                    )
                    eff_check_cid = (
                        str(d_cls["id"]) if (d_cls and d_cls.get("id")) else "in-cluster-local"
                    )
                else:
                    eff_check_cid = None
                ok_gr, viol = gr_mgr.check_action(
                    tenant_id=tid,
                    owner_id=owner,
                    user_account_manager=getattr(app.state, "user_account_manager", None),
                    team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
                    mcp_tool=tname,
                    cluster_id=eff_check_cid,
                    cluster_action=mcp_c_action,
                )
                if not ok_gr and viol is not None:
                    return JSONResponse(
                        {
                            "jsonrpc": "2.0",
                            "id": req_id,
                            "result": {
                                "content": [
                                    {
                                        "type": "text",
                                        "text": json.dumps(
                                            {"error": viol}, ensure_ascii=False, indent=2
                                        ),
                                    }
                                ],
                                "isError": True,
                            },
                        }
                    )
            try:
                data, is_err = await _dispatch_tool_in_process(app, authorization, tname, targs)
                return JSONResponse(
                    {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {
                            "content": [
                                {
                                    "type": "text",
                                    "text": json.dumps(data, ensure_ascii=False, indent=2),
                                }
                            ],
                            "isError": is_err,
                        },
                    }
                )
            except Exception as exc:
                return JSONResponse(
                    {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {
                            "content": [{"type": "text", "text": f"Tool execution error: {exc}"}],
                            "isError": True,
                        },
                    }
                )
        if method == "resources/list":
            return JSONResponse(
                {"jsonrpc": "2.0", "id": req_id, "result": {"resources": MCP_RESOURCES}}
            )
        if method == "resources/read":
            uri = str(params.get("uri") or "")
            if uri == "gpu://workflow-guide":
                return JSONResponse(
                    {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {
                            "contents": [
                                {
                                    "uri": uri,
                                    "mimeType": "text/plain",
                                    "text": MCP_AGENT_INSTRUCTIONS,
                                }
                            ]
                        },
                    }
                )
            uri_map = {
                "gpu://clusters": "gpu_list_clusters",
                "gpu://topology": "gpu_cluster_topology",
                "gpu://storage": "gpu_cluster_storage",
            }
            if uri in uri_map:
                data, _ = await _dispatch_tool_in_process(app, authorization, uri_map[uri], {})
                return JSONResponse(
                    {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {
                            "contents": [
                                {
                                    "uri": uri,
                                    "mimeType": "application/json",
                                    "text": json.dumps(data, ensure_ascii=False, indent=2),
                                }
                            ]
                        },
                    }
                )
            return JSONResponse(
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32602, "message": f"Unknown resource URI: {uri}"},
                }
            )

        return JSONResponse(
            {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Method not found: {method}"},
            }
        )
