"""Zero-dependency JSON-RPC 2.0 Model Context Protocol (MCP) server for AI Agents (Claude/Gemini/Cursor)."""

from __future__ import annotations

import json
import sys
from typing import Any

from gpu_platform_client.sdk import GpuCloud

MCP_PROTOCOL_VERSION = "2024-11-05"

MCP_TOOLS: list[dict[str, Any]] = [
    {
        "name": "gpu_cluster_status",
        "description": "Inspect Kube GPU Cloud version, headless/full mode, durable store backend, and live API SLO health.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "gpu_blueprints_preview",
        "description": "List verified GPU blueprints or estimate peak vs off-peak+spot microcredit savings for a blueprint.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "blueprint_id": {"type": "string"},
                "gpus": {"type": "integer", "minimum": 1},
                "hours": {"type": "number", "minimum": 0.1},
            },
        },
    },
    {
        "name": "gpu_calendar_book",
        "description": "Reserve GPU capacity in advance on the cluster calendar with sweep-line conflict protection.",
        "inputSchema": {
            "type": "object",
            "required": ["title", "gpu_count", "start_at", "end_at"],
            "properties": {
                "title": {"type": "string"},
                "gpu_sku": {"type": "string", "default": "NVIDIA-H100-80GB"},
                "gpu_count": {"type": "integer", "minimum": 1},
                "start_at": {"type": "string"},
                "end_at": {"type": "string"},
                "project_id": {"type": "string", "default": "default"},
            },
        },
    },
    {
        "name": "gpu_diagnose_bottleneck",
        "description": "Classify GPU training/inference bottleneck (DataLoader I/O vs NCCL vs VRAM vs Compute) and get tuning steps.",
        "inputSchema": {
            "type": "object",
            "required": ["workload_id", "gpu_util_pct"],
            "properties": {
                "workload_id": {"type": "string"},
                "gpu_util_pct": {"type": "number"},
                "vram_used_pct": {"type": "number"},
                "dataloader_time_pct": {"type": "number"},
                "nccl_wait_pct": {"type": "number"},
            },
        },
    },
    {
        "name": "gpu_carbon_estimate",
        "description": "Compute GPU energy consumption (kWh) and CO2e carbon footprint with green-region comparison.",
        "inputSchema": {
            "type": "object",
            "required": ["workloads"],
            "properties": {
                "region": {"type": "string", "default": "kr-seoul"},
                "workloads": {"type": "array", "items": {"type": "object"}},
            },
        },
    },
    {
        "name": "gpu_compliance_bundle",
        "description": "Generate a tamper-evident SHA-256 signed SOC2/ISO27001 compliance audit bundle.",
        "inputSchema": {
            "type": "object",
            "properties": {"framework": {"type": "string", "default": "SOC2-Type2"}},
        },
    },
    {
        "name": "gpu_chaos_drill",
        "description": "Run a non-destructive 4-probe control-plane resilience drill (DB 68, state store, audit chain, SLO).",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "gpu_queue_explain",
        "description": "Explain why a scheduled GPU job is waiting, its queue position, score breakdown, and ETA.",
        "inputSchema": {
            "type": "object",
            "required": ["job_id"],
            "properties": {
                "job_id": {"type": "string"},
                "cluster_free_gpus": {"type": "integer", "default": 0},
            },
        },
    },
    {
        "name": "gpu_defrag_plan",
        "description": "Compute GPU cluster fragmentation score and checkpoint-safe defragmentation migrations for a target Gang size.",
        "inputSchema": {
            "type": "object",
            "required": ["nodes"],
            "properties": {
                "nodes": {"type": "array", "items": {"type": "object"}},
                "target_gang_gpus": {"type": "integer", "default": 4},
            },
        },
    },
    {
        "name": "gpu_node_burnin",
        "description": "Validate GPU node GEMM/NCCL/HBM/thermal burn-in and detect straggler GPUs before pool admission.",
        "inputSchema": {
            "type": "object",
            "required": ["node", "fp16_tflops", "nccl_busbw_gbps", "hbm_bw_gbps"],
            "properties": {
                "node": {"type": "string"},
                "gpu_sku": {"type": "string", "default": "NVIDIA-H100-80GB"},
                "fp16_tflops": {"type": "number"},
                "nccl_busbw_gbps": {"type": "number"},
                "hbm_bw_gbps": {"type": "number"},
                "max_temp_c": {"type": "number", "default": 65.0},
            },
        },
    },
    {
        "name": "gpu_scheduler_simulate",
        "description": "Dry-run compare multiple scheduling algorithms (easy_backfill, tiresias_las, deadline_edf, drf, fifo) on the live queue.",
        "inputSchema": {
            "type": "object",
            "required": ["cluster_nodes"],
            "properties": {
                "algorithms": {"type": "array", "items": {"type": "string"}},
                "cluster_nodes": {"type": "array", "items": {"type": "object"}},
            },
        },
    },
    {
        "name": "gpu_iam_evaluate",
        "description": "Dry-run evaluate Hybrid IAM decision (Allow/Deny) for principals, action, resource ARN, and ABAC context.",
        "inputSchema": {
            "type": "object",
            "required": ["principals", "action"],
            "properties": {
                "principals": {"type": "array", "items": {"type": "string"}},
                "action": {"type": "string"},
                "resource": {"type": "string", "default": "*"},
                "context": {"type": "object"},
            },
        },
    },
    {
        "name": "gpu_plan_3d_parallel",
        "description": "Compute OOM-safe optimal (TP, PP, DP, ZeRO stage, activation checkpointing) and MFU for LLM training.",
        "inputSchema": {
            "type": "object",
            "required": ["model_params_b"],
            "properties": {
                "model_params_b": {"type": "number"},
                "nodes": {"type": "integer", "default": 1},
                "gpus_per_node": {"type": "integer", "default": 8},
                "gpu_sku": {"type": "string", "default": "NVIDIA-H100-80GB"},
                "precision": {"type": "string", "default": "bf16"},
            },
        },
    },
    {
        "name": "gpu_young_daly_checkpoint",
        "description": "Calculate mathematically optimal Young-Daly checkpoint interval from write time and MTBF/preemption rate.",
        "inputSchema": {
            "type": "object",
            "required": ["checkpoint_write_minutes"],
            "properties": {
                "checkpoint_write_minutes": {"type": "number"},
                "mtbf_hours": {"type": "number"},
                "hourly_preemption_rate": {"type": "number"},
            },
        },
    },
    {
        "name": "gpu_temporal_shift",
        "description": "Optimize batch/training execution hours before a deadline against hourly electricity tariffs and grid CO2e.",
        "inputSchema": {
            "type": "object",
            "required": ["duration_hours", "deadline_hours"],
            "properties": {
                "duration_hours": {"type": "integer"},
                "deadline_hours": {"type": "integer"},
                "gpus": {"type": "integer", "default": 4},
                "carbon_weight": {"type": "number", "default": 0.5},
            },
        },
    },
    {
        "name": "gpu_detect_drift",
        "description": "Run CUSUM + Robust MAD Z-Score pre-failure thermal/NCCL drift or training loss spike detection.",
        "inputSchema": {
            "type": "object",
            "required": ["values"],
            "properties": {
                "metric_name": {"type": "string", "default": "gpu_temp_c"},
                "values": {"type": "array", "items": {"type": "number"}},
            },
        },
    },
    {
        "name": "gpu_plan_grpo",
        "description": "Plan GRPO / PPO-RLHF multi-role GPU colocation (sleep-wake vs split pools) and identify rollout vs train bottlenecks.",
        "inputSchema": {
            "type": "object",
            "required": ["actor_params_b"],
            "properties": {
                "actor_params_b": {"type": "number"},
                "algorithm": {"type": "string", "default": "grpo"},
                "total_gpus": {"type": "integer", "default": 8},
                "group_size": {"type": "integer", "default": 8},
            },
        },
    },
    {
        "name": "gpu_federation_route",
        "description": "Route a GPU job across federated on-prem & cloud clusters optimizing dataset locality, tariff & carbon.",
        "inputSchema": {
            "type": "object",
            "required": ["gpus"],
            "properties": {
                "gpus": {"type": "integer"},
                "gpu_sku": {"type": "string"},
                "dataset_name": {"type": "string"},
            },
        },
    },
    {
        "name": "gpu_deploy_hf_model",
        "description": "1-Click deploy a Hugging Face model (hf://org/model) with auto VRAM/quantization/TP sizing and OpenAI+Anthropic gateway registration.",
        "inputSchema": {
            "type": "object",
            "required": ["model_ref"],
            "properties": {
                "model_ref": {"type": "string"},
                "gpu_sku": {"type": "string", "default": "NVIDIA-H100-80GB"},
                "quantization": {"type": "string", "default": "auto"},
                "engine": {"type": "string", "default": "vllm"},
            },
        },
    },
    {
        "name": "gpu_diagnose_failure",
        "description": "Analyze failed GPU job logs, exit code & Pod events (OOM/NCCL/XID/NaN/Auth) and return actionable root cause + fix command.",
        "inputSchema": {
            "type": "object",
            "required": ["log_lines"],
            "properties": {
                "job_id": {"type": "string"},
                "exit_code": {"type": "integer"},
                "pod_events": {"type": "array", "items": {"type": "string"}},
                "log_lines": {"type": "array", "items": {"type": "string"}},
            },
        },
    },
    {
        "name": "gpu_experiment_diff",
        "description": "Compare two air-gapped experiment runs (changed hyperparams, metric deltas, and winning checkpoint).",
        "inputSchema": {
            "type": "object",
            "required": ["run_a_id", "run_b_id"],
            "properties": {
                "run_a_id": {"type": "string"},
                "run_b_id": {"type": "string"},
                "primary_metric": {"type": "string", "default": "eval_loss"},
                "lower_is_better": {"type": "boolean", "default": True},
            },
        },
    },
    {
        "name": "gpu_request_quota",
        "description": "Submit a self-service temporary GPU or credit quota increase request for manager approval.",
        "inputSchema": {
            "type": "object",
            "required": ["justification"],
            "properties": {
                "team_id": {"type": "string", "default": "default-team"},
                "extra_gpus": {"type": "integer", "default": 4},
                "extra_microcredits": {"type": "integer", "default": 0},
                "duration_hours": {"type": "integer", "default": 72},
                "justification": {"type": "string"},
            },
        },
    },
    {
        "name": "gpu_flywheel_export",
        "description": "Export annotated production LLM traces into a ready-to-train SFT, DPO, or GRPO JSONL dataset.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "format": {"type": "string", "default": "dpo"},
                "model": {"type": "string"},
            },
        },
    },
    {
        "name": "gpu_eval_tool_guardrail",
        "description": "Evaluate an AI agent tool/function call against security policy (Allow / Deny / RequireApproval HITL).",
        "inputSchema": {
            "type": "object",
            "required": ["tool_name"],
            "properties": {
                "tool_name": {"type": "string"},
                "arguments": {"type": "object"},
            },
        },
    },
    {
        "name": "gpu_audit_dataset",
        "description": "Pre-training audit of dataset records for exact/near duplicates and PII leaks before GPU training.",
        "inputSchema": {
            "type": "object",
            "required": ["dataset_name", "records"],
            "properties": {
                "dataset_name": {"type": "string"},
                "records": {"type": "array", "items": {"type": "string"}},
            },
        },
    },
    {
        "name": "gpu_capacity_roi",
        "description": "Calculate Buy-On-Prem vs Cloud-Burst GPU capacity ROI, monthly TCO, and Break-Even months.",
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
        "name": "gpu_reconciler_status",
        "description": "Inspect autonomous background reconciler daemon health, cycle count, and last automated actions.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "gpu_generate_image",
        "description": "Generate images via the in-house multimodal Flux/SDXL gateway (/v1/images/generations).",
        "inputSchema": {
            "type": "object",
            "required": ["prompt"],
            "properties": {
                "prompt": {"type": "string"},
                "model": {"type": "string", "default": "flux-1-schnell"},
                "size": {"type": "string", "default": "1024x1024"},
            },
        },
    },
    {
        "name": "gpu_cluster_monitor_overview",
        "description": "Inspect live cluster GPU overview (ready nodes, allocated/free GPUs, avg SM util, temperature, power kW, active alerts).",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "gpu_idle_gpu_radar",
        "description": "Scan for allocated-but-idle zombie GPUs wasting cluster capacity and microcredits per hour.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "max_sm_util_pct": {"type": "number", "default": 5.0},
                "min_idle_minutes": {"type": "number", "default": 15.0},
            },
        },
    },
    {
        "name": "gpu_cluster_alerts",
        "description": "List active or acknowledged GPU cluster monitoring alerts (XID, ECC, HighTemp, IdleWaste, NodeNotReady).",
        "inputSchema": {
            "type": "object",
            "properties": {"status": {"type": "string"}},
        },
    },
    {
        "name": "gpu_reap_idle_gpus",
        "description": "Evaluate or execute the Idle-GPU Auto-Reaper policy to reclaim zombie allocated GPUs.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "dry_run": {"type": "boolean", "default": True},
                "force": {"type": "boolean", "default": True},
            },
        },
    },
    {
        "name": "gpu_migrate_slurm",
        "description": "Convert a Slurm #SBATCH script into Kube GPU Cloud Partition/Volcano/QuickRun specs with cost estimate.",
        "inputSchema": {
            "type": "object",
            "required": ["script_text"],
            "properties": {
                "script_text": {"type": "string"},
                "auto_submit": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "gpu_create_environment",
        "description": "Create or cache-reuse a deterministic ML Environment Recipe (Dockerfile + Rootless Kaniko Job manifest).",
        "inputSchema": {
            "type": "object",
            "required": ["name", "base_image"],
            "properties": {
                "name": {"type": "string"},
                "base_image": {"type": "string"},
                "pip_packages": {"type": "array", "items": {"type": "string"}},
            },
        },
    },
    {
        "name": "gpu_run_model_eval",
        "description": "Run an A/B model and prompt evaluation harness with quality/JSON/latency/cost leaderboard and Canary promotion gate.",
        "inputSchema": {
            "type": "object",
            "required": ["name", "candidates", "cases"],
            "properties": {
                "name": {"type": "string"},
                "candidates": {"type": "array", "items": {"type": "object"}},
                "cases": {"type": "array", "items": {"type": "object"}},
            },
        },
    },
    {
        "name": "gpu_ask_copilot",
        "description": "Ask the air-gapped Korean/English GPU Cloud Copilot (cluster status, zombie GPUs, cost estimate, 3D parallelism, budgets, checkpoints).",
        "inputSchema": {
            "type": "object",
            "required": ["query"],
            "properties": {"query": {"type": "string"}},
        },
    },
    {
        "name": "gpu_smart_submit_advisor",
        "description": "Compare Fastest Now vs Off-Peak (30% off) vs Spot Backfill (40% off) GPU execution plans with live team budget check.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "gpu_sku": {"type": "string", "default": "NVIDIA-H100-80GB"},
                "gpus": {"type": "integer", "default": 4},
                "duration_hours": {"type": "number", "default": 6.0},
                "team_id": {"type": "string"},
            },
        },
    },
    {
        "name": "gpu_workspace_connect_profile",
        "description": "Generate Zero-SSH VS Code Remote / Cursor / .devcontainer / kubectl port-forward connection profile for a GPU workspace.",
        "inputSchema": {
            "type": "object",
            "required": ["workspace_id"],
            "properties": {
                "workspace_id": {"type": "string"},
                "ide": {"type": "string", "default": "vscode"},
                "local_port": {"type": "integer", "default": 8888},
            },
        },
    },
    {
        "name": "gpu_checkpoint_catalog",
        "description": "List tracked training checkpoints (with is_best flags) for a tenant or specific workload.",
        "inputSchema": {
            "type": "object",
            "properties": {"workload_name": {"type": "string"}},
        },
    },
    {
        "name": "gpu_bootstrap_team",
        "description": "1-Click provision a new team (Org/Team + IAM role + Monthly Budget Cap + RWX Volume + Scoped API Key + Welcome Kit).",
        "inputSchema": {
            "type": "object",
            "required": ["team_name"],
            "properties": {
                "team_name": {"type": "string"},
                "preset_role": {"type": "string", "default": "researcher"},
                "monthly_budget_microcredits": {"type": "integer", "default": 500000},
                "volume_size_gib": {"type": "integer", "default": 200},
            },
        },
    },
    {
        "name": "gpu_eval_automation_rules",
        "description": "Evaluate an event payload against tenant IF-THEN automation rules (with optional dry_run).",
        "inputSchema": {
            "type": "object",
            "required": ["event_type", "metrics"],
            "properties": {
                "event_type": {"type": "string"},
                "metrics": {"type": "object"},
                "dry_run": {"type": "boolean", "default": True},
            },
        },
    },
    {
        "name": "gpu_deploy_app",
        "description": "Deploy an in-house Gradio/Streamlit/ComfyUI/FastAPI AI demo app with authenticated share URL and Scale-to-Zero.",
        "inputSchema": {
            "type": "object",
            "required": ["name"],
            "properties": {
                "name": {"type": "string"},
                "framework": {"type": "string", "default": "gradio"},
                "gpu_count": {"type": "integer", "default": 1},
            },
        },
    },
    {
        "name": "gpu_pack_serving_models",
        "description": "Bin-pack heterogeneous serving models (LLM + Embedding + Reranker + Whisper) onto minimal GPUs by VRAM budget.",
        "inputSchema": {
            "type": "object",
            "required": ["models"],
            "properties": {
                "gpu_sku": {"type": "string", "default": "NVIDIA-H100-80GB"},
                "models": {"type": "array", "items": {"type": "object"}},
            },
        },
    },
    {
        "name": "gpu_find_calendar_slots",
        "description": "Find TOP conflict-free GPU calendar reservation slots ranked by earliest availability and off-peak 30% discount.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "gpu_sku": {"type": "string", "default": "NVIDIA-H100-80GB"},
                "gpu_count": {"type": "integer", "default": 4},
                "duration_hours": {"type": "integer", "default": 4},
            },
        },
    },
    {
        "name": "gpu_generate_invoice",
        "description": "Generate an official SHA-256 verified cost-center monthly GPU invoice with VAT, discounts, rollover, and printable HTML.",
        "inputSchema": {
            "type": "object",
            "required": ["team_id", "cost_center"],
            "properties": {
                "team_id": {"type": "string"},
                "cost_center": {"type": "string"},
                "grant_code": {"type": "string"},
                "line_items": {"type": "array", "items": {"type": "object"}},
            },
        },
    },
    {
        "name": "gpu_smart_allocate_gpu",
        "description": "Analyze workload memory (VRAM) and compute (TFLOPS) from model specs or explicit requirements, select the best live cluster GPU (full GPU, MIG slice, or NVLink gang), and optionally claim it atomically.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workload_type": {
                    "type": "string",
                    "enum": [
                        "training",
                        "finetuning_lora",
                        "inference",
                        "embedding",
                        "batch_vision",
                    ],
                    "default": "inference",
                },
                "model_params_b": {"type": "number"},
                "precision": {"type": "string", "default": "bf16"},
                "required_vram_gib": {"type": "number"},
                "required_tflops": {"type": "number"},
                "gpus": {"type": "integer"},
                "objective": {
                    "type": "string",
                    "enum": [
                        "apex_throughput_flow",
                        "max_performance",
                        "min_cost",
                        "min_fragmentation",
                    ],
                    "default": "apex_throughput_flow",
                },
                "claim": {"type": "boolean", "default": False},
                "workload_name": {"type": "string", "default": "mcp-smart-gpu-job"},
            },
        },
    },
    {
        "name": "gpu_k8s_apply_manifest",
        "description": "Validate and apply a Kubernetes Deployment/Job/PVC/Service manifest via the Zero-SSH execution actuator (with safe dry_run default).",
        "inputSchema": {
            "type": "object",
            "required": ["manifest"],
            "properties": {
                "manifest": {"type": "object"},
                "namespace": {"type": "string", "default": "default"},
                "dry_run": {"type": "boolean", "default": True},
            },
        },
    },
    {
        "name": "gpu_upstream_probe",
        "description": "Probe configured real upstream inference servers (anthropic/rerank/whisper/image/eval) for reachability and latency.",
        "inputSchema": {
            "type": "object",
            "properties": {"channel": {"type": "string"}},
        },
    },
    {
        "name": "gpu_storage_gc",
        "description": "Inspect or run retention garbage collection on platform_ext operational history tables.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "retention_days": {"type": "integer", "default": 30},
                "dry_run": {"type": "boolean", "default": True},
            },
        },
    },
    {
        "name": "gpu_list_clusters",
        "description": "[Step 1 — Discovery] List all registered Kubernetes GPU clusters (in-cluster + kubeconfig) with health, K8s version, node count, and GPU count.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "gpu_cluster_topology",
        "description": "[Step 1 — Discovery] Inspect real-time cluster hardware topology (nodes, GPU SKUs, VRAM, NVLink/PCIe/Ethernet interconnect, free GPUs).",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "gpu_cluster_services",
        "description": "[Observability] Discover where cluster platform services (Registry, Longhorn, Prometheus, DCGM, Schedulers, Workloads) run across physical nodes.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "gpu_cluster_storage",
        "description": "[Step 1 — Storage Check] Inspect per-node Longhorn physical disk free GiB, DiskPressure flags, PVCs, and orphan PVs before large jobs.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "gpu_get_pod_logs",
        "description": "[Zero-SSH Debugging] Fetch read-only tail logs of any Kubernetes pod without SSH.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "namespace": {"type": "string"},
                "pod_name": {"type": "string"},
                "tail_lines": {"type": "integer", "default": 120},
                "container": {"type": "string"},
            },
            "required": ["namespace", "pod_name"],
        },
    },
    {
        "name": "gpu_smart_match_gpu",
        "description": "[Step 2 — Dry-Run Sizing] Calculate VRAM/TFLOPS/storage GiB requirements and rank live cluster GPU candidates without allocating yet.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workload_type": {"type": "string", "default": "inference"},
                "model_params_b": {"type": "number"},
                "precision": {"type": "string", "default": "bf16"},
                "required_storage_gib": {"type": "number"},
                "objective": {"type": "string", "default": "apex_throughput_flow"},
            },
        },
    },
    {
        "name": "gpu_release_gpu_allocation",
        "description": "[Step 4 — Cleanup] Atomically release a previously allocated Smart GPU claim by allocation_id.",
        "inputSchema": {
            "type": "object",
            "properties": {"allocation_id": {"type": "string"}},
            "required": ["allocation_id"],
        },
    },
    {
        "name": "gpu_submit_scheduler_job",
        "description": "[Step 3 — Enqueue Job] Submit a prioritized GPU job (normal/urgent/preemptible) to the scheduler queue.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "gpus": {"type": "integer", "default": 1},
                "gpu_sku": {"type": "string", "default": "NVIDIA-GB10"},
                "priority_tier": {"type": "string", "default": "normal"},
                "estimated_minutes": {"type": "number", "default": 60},
            },
            "required": ["name"],
        },
    },
]


class GpuCloudMcpServer:
    """Stateless JSON-RPC 2.0 MCP handler delegating tool invocations to `GpuCloud` SDK."""

    def __init__(self, sdk: GpuCloud) -> None:
        self._sdk = sdk

    def _call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if name == "gpu_cluster_status":
            return {"version": self._sdk.version(), "slo": self._sdk.slo()}
        if name == "gpu_blueprints_preview":
            bp_id = str(arguments.get("blueprint_id", "")).strip()
            if not bp_id:
                return {"items": self._sdk.blueprints()}
            return self._sdk.preview_blueprint(
                bp_id,
                gpus=int(arguments["gpus"]) if arguments.get("gpus") is not None else None,
                hours=float(arguments["hours"]) if arguments.get("hours") is not None else None,
            )
        if name == "gpu_calendar_book":
            return self._sdk.book_calendar(
                title=str(arguments["title"]),
                gpu_count=int(arguments["gpu_count"]),
                start_at=str(arguments["start_at"]),
                end_at=str(arguments["end_at"]),
                gpu_sku=str(arguments.get("gpu_sku", "NVIDIA-H100-80GB")),
                project_id=str(arguments.get("project_id", "default")),
            )
        if name == "gpu_diagnose_bottleneck":
            return self._sdk.diagnose_bottleneck(arguments)
        if name == "gpu_carbon_estimate":
            return self._sdk.carbon_report(
                list(arguments.get("workloads") or []),
                region=str(arguments.get("region", "kr-seoul")),
            )
        if name == "gpu_compliance_bundle":
            return self._sdk.export_compliance_bundle(
                framework=str(arguments.get("framework", "SOC2-Type2"))
            )
        if name == "gpu_chaos_drill":
            return self._sdk.run_chaos_drill()
        if name == "gpu_queue_explain":
            return self._sdk.explain_job(
                str(arguments["job_id"]),
                cluster_free_gpus=int(arguments.get("cluster_free_gpus", 0)),
            )
        if name == "gpu_defrag_plan":
            return self._sdk.plan_defrag(
                list(arguments.get("nodes") or []),
                target_gang_gpus=int(arguments.get("target_gang_gpus", 4)),
            )
        if name == "gpu_node_burnin":
            return self._sdk.evaluate_node_burnin(arguments)
        if name == "gpu_scheduler_simulate":
            return self._sdk.simulate_scheduler(
                algorithms=list(
                    arguments.get("algorithms")
                    or ["fifo", "priority", "easy_backfill", "tiresias_las"]
                ),
                cluster_nodes=list(arguments.get("cluster_nodes") or []),
            )
        if name == "gpu_iam_evaluate":
            return self._sdk.evaluate_iam(
                principals=[str(p) for p in (arguments.get("principals") or [])],
                action=str(arguments["action"]),
                resource=str(arguments.get("resource", "*")),
                context=dict(arguments.get("context") or {}),
            )
        if name == "gpu_plan_3d_parallel":
            return self._sdk.plan_3d_parallel(arguments)
        if name == "gpu_young_daly_checkpoint":
            return self._sdk.young_daly_checkpoint(arguments)
        if name == "gpu_temporal_shift":
            return self._sdk.optimize_temporal_shift(arguments)
        if name == "gpu_detect_drift":
            return self._sdk.detect_drift(arguments)
        if name == "gpu_plan_grpo":
            return self._sdk.plan_grpo(arguments)
        if name == "gpu_federation_route":
            return self._sdk.route_federated_job(arguments)
        if name == "gpu_deploy_hf_model":
            return self._sdk.deploy_hf_model(
                str(arguments["model_ref"]),
                gpu_sku=str(arguments.get("gpu_sku", "NVIDIA-H100-80GB")),
                quantization=str(arguments.get("quantization", "auto")),
                engine=str(arguments.get("engine", "vllm")),
            )
        if name == "gpu_diagnose_failure":
            return self._sdk.diagnose_failure(arguments)
        if name == "gpu_experiment_diff":
            return self._sdk.diff_experiment_runs(
                str(arguments["run_a_id"]),
                str(arguments["run_b_id"]),
                primary_metric=str(arguments.get("primary_metric", "eval_loss")),
                lower_is_better=bool(arguments.get("lower_is_better", True)),
            )
        if name == "gpu_request_quota":
            return self._sdk.request_quota(arguments)
        if name == "gpu_flywheel_export":
            return self._sdk.export_flywheel_dataset(
                export_format=str(arguments.get("format", "dpo")),
                model=str(arguments["model"]) if arguments.get("model") else None,
            )
        if name == "gpu_eval_tool_guardrail":
            return self._sdk.evaluate_tool_guardrail(
                str(arguments["tool_name"]),
                arguments=dict(arguments.get("arguments") or {}),
            )
        if name == "gpu_audit_dataset":
            return self._sdk.audit_dataset(
                str(arguments["dataset_name"]),
                [str(x) for x in list(arguments.get("records") or [])],
            )
        if name == "gpu_capacity_roi":
            return self._sdk.plan_capacity_roi(arguments)
        if name == "gpu_reconciler_status":
            return self._sdk.reconciler_status()
        if name == "gpu_generate_image":
            return self._sdk.generate_image(
                prompt=str(arguments["prompt"]),
                model=str(arguments.get("model", "flux-1-schnell")),
                size=str(arguments.get("size", "1024x1024")),
            )
        if name == "gpu_cluster_monitor_overview":
            return self._sdk.cluster_monitor_overview()
        if name == "gpu_idle_gpu_radar":
            return self._sdk.cluster_idle_radar(
                max_sm_util_pct=float(arguments.get("max_sm_util_pct", 5.0)),
                min_idle_minutes=float(arguments.get("min_idle_minutes", 15.0)),
            )
        if name == "gpu_cluster_alerts":
            return {
                "items": self._sdk.cluster_monitor_alerts(
                    status=str(arguments["status"]) if arguments.get("status") else None
                )
            }
        if name == "gpu_reap_idle_gpus":
            return self._sdk.reap_idle_gpus(
                dry_run=bool(arguments.get("dry_run", True)),
                force=bool(arguments.get("force", True)),
            )
        if name == "gpu_migrate_slurm":
            return self._sdk.migrate_slurm_script(
                str(arguments["script_text"]),
                auto_submit=bool(arguments.get("auto_submit", False)),
            )
        if name == "gpu_create_environment":
            return self._sdk.create_environment(
                name=str(arguments["name"]),
                base_image=str(arguments["base_image"]),
                pip_packages=list(arguments.get("pip_packages") or []),
            )
        if name == "gpu_run_model_eval":
            return self._sdk.run_model_eval(
                name=str(arguments["name"]),
                candidates=list(arguments.get("candidates") or []),
                cases=list(arguments.get("cases") or []),
            )
        if name == "gpu_ask_copilot":
            return self._sdk.ask_copilot(str(arguments["query"]))
        if name == "gpu_smart_submit_advisor":
            return self._sdk.smart_submit_advisor(
                gpu_sku=str(arguments.get("gpu_sku", "NVIDIA-H100-80GB")),
                gpus=int(arguments.get("gpus", 4)),
                duration_hours=float(arguments.get("duration_hours", 6.0)),
                team_id=str(arguments["team_id"]) if arguments.get("team_id") else None,
            )
        if name == "gpu_workspace_connect_profile":
            return self._sdk.workspace_connect_profile(
                str(arguments["workspace_id"]),
                ide=str(arguments.get("ide", "vscode")),
                local_port=int(arguments.get("local_port", 8888)),
            )
        if name == "gpu_checkpoint_catalog":
            return {
                "items": self._sdk.list_checkpoints(
                    workload_name=str(arguments["workload_name"])
                    if arguments.get("workload_name")
                    else None
                )
            }
        if name == "gpu_bootstrap_team":
            return self._sdk.bootstrap_team(arguments)
        if name == "gpu_eval_automation_rules":
            return self._sdk.evaluate_automation_rules(
                event_type=str(arguments["event_type"]),
                metrics=dict(arguments.get("metrics") or {}),
                dry_run=bool(arguments.get("dry_run", True)),
            )
        if name == "gpu_deploy_app":
            return self._sdk.deploy_hosted_app(arguments)
        if name == "gpu_pack_serving_models":
            return self._sdk.pack_serving_models(
                models=list(arguments.get("models") or []),
                gpu_sku=str(arguments.get("gpu_sku", "NVIDIA-H100-80GB")),
            )
        if name == "gpu_find_calendar_slots":
            return self._sdk.find_calendar_slots(
                gpu_sku=str(arguments.get("gpu_sku", "NVIDIA-H100-80GB")),
                gpu_count=int(arguments.get("gpu_count", 4)),
                duration_hours=int(arguments.get("duration_hours", 4)),
            )
        if name == "gpu_generate_invoice":
            return self._sdk.generate_invoice(arguments)
        if name == "gpu_smart_allocate_gpu":
            spec = {k: v for k, v in arguments.items() if k != "claim"}
            if bool(arguments.get("claim", False)):
                return self._sdk.allocate_gpu(spec)
            return self._sdk.match_gpu(spec)
        if name == "gpu_k8s_apply_manifest":
            return self._sdk.k8s_apply_manifest(
                dict(arguments.get("manifest") or {}),
                namespace=str(arguments.get("namespace", "default")),
                dry_run=bool(arguments.get("dry_run", True)),
            )
        if name == "gpu_upstream_probe":
            return self._sdk.probe_upstreams(channel=arguments.get("channel"))
        if name == "gpu_storage_gc":
            return self._sdk.storage_gc(
                retention_days=int(arguments.get("retention_days", 30)),
                dry_run=bool(arguments.get("dry_run", True)),
            )
        if name == "gpu_list_clusters":
            return {"items": self._sdk.list_registered_clusters()}
        if name == "gpu_cluster_topology":
            return self._sdk.cluster_topology()
        if name == "gpu_cluster_services":
            return self._sdk.list_cluster_services()
        if name == "gpu_cluster_storage":
            return self._sdk.get_cluster_storage()
        if name == "gpu_get_pod_logs":
            return self._sdk.get_pod_logs(
                str(arguments["namespace"]),
                str(arguments["pod_name"]),
                container=arguments.get("container"),
                tail_lines=int(arguments.get("tail_lines", 120)),
            )
        if name == "gpu_smart_match_gpu":
            return self._sdk.match_gpu(dict(arguments))
        if name == "gpu_release_gpu_allocation":
            return self._sdk.release_gpu_allocation(str(arguments["allocation_id"]))
        if name == "gpu_submit_scheduler_job":
            return self._sdk.submit_scheduled_job(
                name=str(arguments["name"]),
                gpus=int(arguments.get("gpus", 1)),
                gpu_sku=str(arguments.get("gpu_sku", "NVIDIA-GB10")),
                priority_tier=str(arguments.get("priority_tier", "normal")),
                estimated_minutes=float(arguments.get("estimated_minutes", 60)),
            )
        raise ValueError(f"Unknown MCP tool '{name}'")

    def handle_request(self, message: dict[str, Any]) -> dict[str, Any] | None:
        req_id = message.get("id")
        method = str(message.get("method", ""))
        params = dict(message.get("params") or {})

        if method == "notifications/initialized":
            return None
        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": MCP_PROTOCOL_VERSION,
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "kube-gpu-cloud-mcp", "version": "4.36.0"},
                    "instructions": (
                        "Recommended autonomous GPU workflow: 1) gpu_list_clusters + gpu_cluster_topology + gpu_cluster_storage "
                        "2) gpu_smart_match_gpu -> gpu_smart_allocate_gpu 3) gpu_submit_scheduler_job / gpu_get_pod_logs "
                        "4) gpu_release_gpu_allocation when done."
                    ),
                },
            }
        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS}}
        if method == "tools/call":
            tool_name = str(params.get("name", ""))
            args = dict(params.get("arguments") or {})
            try:
                data = self._call_tool(tool_name, args)
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": json.dumps(data, indent=2)}],
                        "isError": False,
                    },
                }
            except Exception as exc:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": str(exc)}],
                        "isError": True,
                    },
                }
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }

    def serve_stdio(self) -> None:
        for raw_line in sys.stdin:
            line = raw_line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue
            resp = self.handle_request(msg)
            if resp is not None:
                sys.stdout.write(json.dumps(resp) + "\n")
                sys.stdout.flush()


def main() -> None:
    with GpuCloud() as sdk:
        GpuCloudMcpServer(sdk).serve_stdio()


if __name__ == "__main__":
    main()
