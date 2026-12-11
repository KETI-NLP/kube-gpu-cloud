"""High-level ergonomic Python SDK (`GpuCloud`) for Kube GPU Cloud v2.1+."""

from __future__ import annotations

import os
from typing import Any

from gpu_platform_client.client import Client


class GpuCloud:
    """5-line Python SDK wrapping Kube GPU Cloud's REST APIs with OIDC or Scoped API Key auth."""

    def __init__(
        self,
        url: str | None = None,
        api_key: str | None = None,
        *,
        timeout: float = 15.0,
        verify: Any = True,
    ) -> None:
        resolved_url = (url or os.environ.get("GPU_PLATFORM_URL", "http://127.0.0.1:8000")).rstrip(
            "/"
        )
        resolved_key = (api_key or os.environ.get("GPU_PLATFORM_API_KEY", "")).strip()
        self._client = Client(resolved_url, resolved_key, timeout=timeout, verify=verify)

    def close(self) -> None:
        self._client.close()

    def __enter__(self) -> GpuCloud:
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def version(self) -> dict[str, Any]:
        return self._client.request("GET", "/version")

    def slo(self) -> dict[str, Any]:
        return self._client.request("GET", "/api/v1/monitoring/slo")

    def blueprints(self) -> list[dict[str, Any]]:
        return list(self._client.request("GET", "/api/v1/blueprints").get("items") or [])

    def preview_blueprint(
        self, blueprint_id: str, *, gpus: int | None = None, hours: float | None = None
    ) -> dict[str, Any]:
        body: dict[str, Any] = {}
        if gpus is not None:
            body["gpus"] = gpus
        if hours is not None:
            body["duration_hours"] = hours
        return self._client.request("POST", f"/api/v1/blueprints/{blueprint_id}/preview", json=body)

    def book_calendar(
        self,
        *,
        title: str,
        gpu_count: int,
        start_at: str,
        end_at: str,
        gpu_sku: str = "NVIDIA-H100-80GB",
        project_id: str = "default",
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/reservations/calendar",
            json={
                "title": title,
                "gpu_count": gpu_count,
                "gpu_sku": gpu_sku,
                "start_at": start_at,
                "end_at": end_at,
                "project_id": project_id,
            },
        )

    def register_artifact(
        self,
        *,
        name: str,
        version: str,
        source_uri: str,
        sha256: str,
        kind: str = "model",
        size_gib: float = 0.0,
        tags: list[str] | None = None,
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/artifacts",
            json={
                "kind": kind,
                "name": name,
                "version": version,
                "source_uri": source_uri,
                "sha256": sha256,
                "size_gib": size_gib,
                "tags": tags or [],
            },
        )

    def sync_artifact(self, artifact_id: str, nodes: list[str]) -> dict[str, Any]:
        return self._client.request(
            "POST", f"/api/v1/artifacts/{artifact_id}/sync-nodes", json={"nodes": nodes}
        )

    def create_sweep(
        self,
        *,
        name: str,
        trials: list[dict[str, Any]],
        metric_name: str = "val_loss",
        goal: str = "minimize",
        gpus_per_trial: int = 1,
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/sweeps",
            json={
                "name": name,
                "trials": trials,
                "metric_name": metric_name,
                "goal": goal,
                "gpus_per_trial": gpus_per_trial,
            },
        )

    def render_network_policy(
        self,
        *,
        workload_id: str,
        namespace: str = "gpu-platform",
        allowed_egress_cidrs: list[str] | None = None,
        confidential_gpu: bool = False,
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/security/network-policy/render",
            json={
                "namespace": namespace,
                "workload_id": workload_id,
                "allowed_egress_cidrs": allowed_egress_cidrs or [],
                "confidential_gpu": confidential_gpu,
            },
        )

    def export_compliance_bundle(
        self, *, framework: str = "SOC2-Type2", hmac_secret: str = ""
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/compliance/bundle",
            json={"framework": framework, "hmac_secret": hmac_secret},
        )

    def carbon_report(
        self, workloads: list[dict[str, Any]], *, region: str = "kr-seoul"
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/finops/carbon-report",
            json={"workloads": workloads, "region": region},
        )

    def run_chaos_drill(self) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/ops/chaos/drill")

    def reconcile_gitops(self, manifests: list[dict[str, Any]]) -> dict[str, Any]:
        return self._client.request(
            "POST", "/api/v1/gitops/reconcile", json={"manifests": manifests}
        )

    def diagnose_bottleneck(self, sample: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/telemetry/diagnose-bottleneck", json=sample)

    def create_batch(
        self,
        *,
        model: str,
        requests: list[dict[str, Any]],
        completion_window: str = "24h",
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/v1/batches",
            json={
                "model": model,
                "requests": requests,
                "completion_window": completion_window,
                "metadata": metadata or {},
            },
        )

    def list_batches(self) -> list[dict[str, Any]]:
        return list(self._client.request("GET", "/v1/batches").get("data") or [])

    def get_batch(self, batch_id: str) -> dict[str, Any]:
        return self._client.request("GET", f"/v1/batches/{batch_id}")

    def cancel_batch(self, batch_id: str) -> dict[str, Any]:
        return self._client.request("POST", f"/v1/batches/{batch_id}/cancel")

    def upsert_canary(
        self,
        *,
        primary_model: str,
        canary_model: str,
        canary_weight_pct: int = 10,
        shadow_mode: bool = False,
        max_error_rate: float = 0.05,
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/openai/canary",
            json={
                "primary_model": primary_model,
                "canary_model": canary_model,
                "canary_weight_pct": canary_weight_pct,
                "shadow_mode": shadow_mode,
                "max_error_rate": max_error_rate,
            },
        )

    def evaluate_canary(self, primary_model: str) -> dict[str, Any]:
        return self._client.request(
            "POST", "/api/v1/openai/canary/evaluate", json={"primary_model": primary_model}
        )

    def set_scheduler_policy(self, **policy_updates: Any) -> dict[str, Any]:
        return self._client.request("PUT", "/api/v1/scheduler/policy", json=policy_updates)

    def get_scheduler_policy(self) -> dict[str, Any]:
        return self._client.request("GET", "/api/v1/scheduler/policy")

    def submit_scheduled_job(self, **job_spec: Any) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/scheduler/jobs", json=job_spec)

    def expedite_job(
        self, job_id: str, *, reason: str, force_admin: bool = False
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            f"/api/v1/scheduler/jobs/{job_id}/expedite",
            json={"reason": reason, "force_admin": force_admin},
        )

    def explain_job(self, job_id: str, *, cluster_free_gpus: int = 0) -> dict[str, Any]:
        return self._client.request(
            "GET",
            f"/api/v1/scheduler/jobs/{job_id}/explain",
            params={"cluster_free_gpus": cluster_free_gpus},
        )

    def dispatch_scheduler(self, cluster_nodes: list[dict[str, Any]]) -> dict[str, Any]:
        return self._client.request(
            "POST", "/api/v1/scheduler/dispatch", json={"cluster_nodes": cluster_nodes}
        )

    def create_dag(self, *, name: str, nodes: list[dict[str, Any]]) -> dict[str, Any]:
        return self._client.request(
            "POST", "/api/v1/workflows/dags", json={"name": name, "nodes": nodes}
        )

    def create_job_array(
        self,
        *,
        name: str,
        array_spec: str,
        gpus_per_task: int = 1,
        command_template: str = "",
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/workflows/arrays",
            json={
                "name": name,
                "array_spec": array_spec,
                "gpus_per_task": gpus_per_task,
                "command_template": command_template,
            },
        )

    def plan_defrag(
        self, nodes: list[dict[str, Any]], *, target_gang_gpus: int = 4
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/optimizer/defrag-plan",
            json={"nodes": nodes, "target_gang_gpus": target_gang_gpus},
        )

    def lend_quota(
        self,
        *,
        from_team: str,
        to_team: str,
        gpu_count: int,
        start_at: str,
        end_at: str,
        lender_base_quota: int | None = None,
        reason: str = "",
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "from_team": from_team,
            "to_team": to_team,
            "gpu_count": gpu_count,
            "start_at": start_at,
            "end_at": end_at,
            "reason": reason,
        }
        if lender_base_quota is not None:
            payload["lender_base_quota"] = lender_base_quota
        return self._client.request("POST", "/api/v1/quotas/lend", json=payload)

    def evaluate_node_burnin(self, sample: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/nodes/burn-in/evaluate", json=sample)

    def list_iam_roles(self) -> list[dict[str, Any]]:
        return list(self._client.request("GET", "/api/v1/iam/roles").get("items") or [])

    def upsert_iam_policy(
        self, *, name: str, statements: list[dict[str, Any]], description: str = ""
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/iam/policies",
            json={"name": name, "statements": statements, "description": description},
        )

    def bind_iam_principal(
        self,
        *,
        principal: str,
        preset_roles: list[str] | None = None,
        custom_policy_ids: list[str] | None = None,
        permission_boundary_policy_id: str | None = None,
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/iam/bindings",
            json={
                "principal": principal,
                "preset_roles": preset_roles or [],
                "custom_policy_ids": custom_policy_ids or [],
                "permission_boundary_policy_id": permission_boundary_policy_id,
            },
        )

    def evaluate_iam(
        self,
        *,
        principals: list[str],
        action: str,
        resource: str = "*",
        context: dict[str, Any] | None = None,
        extra_roles: list[str] | None = None,
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/iam/evaluate",
            json={
                "principals": principals,
                "action": action,
                "resource": resource,
                "context": context or {},
                "extra_roles": extra_roles,
            },
        )

    def list_partitions(self) -> list[dict[str, Any]]:
        return list(self._client.request("GET", "/api/v1/scheduler/partitions").get("items") or [])

    def simulate_scheduler(
        self, *, algorithms: list[str], cluster_nodes: list[dict[str, Any]]
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/scheduler/simulate",
            json={"algorithms": algorithms, "cluster_nodes": cluster_nodes},
        )

    def route_pd_disaggregated(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/serving/route-pd", json=payload)

    def autoscale_slo(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/serving/autoscale-slo", json=payload)

    def semantic_cache_put(
        self, *, model: str, prompt: str, response_text: str, estimated_microcredits: int = 50
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/serving/semantic-cache/put",
            json={
                "model": model,
                "prompt": prompt,
                "response_text": response_text,
                "estimated_microcredits": estimated_microcredits,
            },
        )

    def semantic_cache_lookup(
        self, *, model: str, prompt: str, threshold: float = 0.72
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/serving/semantic-cache/lookup",
            json={"model": model, "prompt": prompt, "threshold": threshold},
        )

    def plan_3d_parallel(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/training/plan-3d-parallel", json=spec)

    def optimize_goodput(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/training/goodput-scale", json=spec)

    def young_daly_checkpoint(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/training/checkpoint-interval", json=spec)

    def optimize_temporal_shift(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/finops/temporal-shift", json=spec)

    def optimize_spot_arbitrage(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/finops/spot-arbitrage", json=spec)

    def detect_drift(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/telemetry/detect-drift", json=spec)

    def ingest_dcgm_actuation(
        self,
        *,
        metrics_text: str,
        temp_history_by_node: dict[str, list[float]] | None = None,
        dry_run: bool = True,
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/actuation/dcgm-ingest",
            json={
                "metrics_text": metrics_text,
                "temp_history_by_node": temp_history_by_node,
                "dry_run": dry_run,
            },
        )

    def plan_grpo(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/ai-workloads/grpo-plan", json=spec)

    def create_model_factory(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/ai-workloads/model-factory", json=spec)

    def evaluate_model_factory_gate(self, run_id: str, scores: dict[str, float]) -> dict[str, Any]:
        return self._client.request(
            "POST",
            f"/api/v1/ai-workloads/model-factory/{run_id}/evaluate-gate",
            json={"scores": scores},
        )

    def ensure_sandbox_pool(self, *, pool_size: int = 4, ttl_seconds: int = 300) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/ai-workloads/sandboxes/pool",
            json={"pool_size": pool_size, "ttl_seconds": ttl_seconds},
        )

    def acquire_sandbox(self, *, agent_id: str, task_id: str = "") -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/ai-workloads/sandboxes/acquire",
            json={"agent_id": agent_id, "task_id": task_id},
        )

    def register_federated_cluster(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/federation/clusters", json=spec)

    def route_federated_job(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/federation/route", json=spec)

    # --- v3.1.0 Commercial DX, LLM Gateway v3, Air-Gapped Experiments & Self-Service ---
    def create_volume(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/volumes", json=spec)

    def list_volumes(self) -> list[dict[str, Any]]:
        return list(self._client.request("GET", "/api/v1/volumes").get("items") or [])

    def snapshot_volume(self, volume_id: str, *, label: str = "") -> dict[str, Any]:
        return self._client.request(
            "POST", f"/api/v1/volumes/{volume_id}/snapshot", json={"label": label}
        )

    def set_secret(self, name: str, value: str, *, description: str = "") -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/secrets",
            json={"name": name, "value": value, "description": description},
        )

    def list_secrets(self) -> list[dict[str, Any]]:
        return list(self._client.request("GET", "/api/v1/secrets").get("items") or [])

    def quick_run(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/quick/run", json=spec)

    def clone_run(self, run_id: str, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._client.request(
            "POST", f"/api/v1/quick/runs/{run_id}/clone", json=overrides or {}
        )

    def deploy_hf_model(
        self,
        model_ref: str,
        *,
        gpu_sku: str = "NVIDIA-H100-80GB",
        quantization: str = "auto",
        engine: str = "vllm",
        params_b: float | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "model_ref": model_ref,
            "gpu_sku": gpu_sku,
            "quantization": quantization,
            "engine": engine,
        }
        if params_b is not None:
            body["params_b"] = params_b
        return self._client.request("POST", "/api/v1/quick/deploy-model", json=body)

    def diagnose_failure(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/diagnostics/analyze-failure", json=spec)

    def anthropic_messages(
        self,
        *,
        model: str,
        messages: list[dict[str, Any]],
        max_tokens: int = 256,
        system: str = "",
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/v1/messages",
            json={
                "model": model,
                "messages": messages,
                "max_tokens": max_tokens,
                "system": system,
            },
        )

    def rerank(
        self,
        *,
        query: str,
        documents: list[str],
        model: str = "bge-reranker-v2-m3",
        top_n: int | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"model": model, "query": query, "documents": documents}
        if top_n is not None:
            body["top_n"] = top_n
        return self._client.request("POST", "/v1/rerank", json=body)

    def set_key_budget(
        self, key_id: str, budget_limit_microcredits: int, *, reset_spent: bool = False
    ) -> dict[str, Any]:
        return self._client.request(
            "PUT",
            f"/api/v1/keys/{key_id}/budget",
            json={
                "budget_limit_microcredits": budget_limit_microcredits,
                "reset_spent": reset_spent,
            },
        )

    def create_experiment_run(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/experiments/runs", json=spec)

    def log_experiment_metrics(self, run_id: str, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", f"/api/v1/experiments/runs/{run_id}/metrics", json=spec)

    def diff_experiment_runs(
        self,
        run_a_id: str,
        run_b_id: str,
        *,
        primary_metric: str = "eval_loss",
        lower_is_better: bool = True,
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/experiments/diff",
            json={
                "run_a_id": run_a_id,
                "run_b_id": run_b_id,
                "primary_metric": primary_metric,
                "lower_is_better": lower_is_better,
            },
        )

    def request_quota(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/quota-requests", json=spec)

    def decide_quota_request(
        self, request_id: str, *, decision: str, note: str = "", approver: str | None = None
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"decision": decision, "note": note}
        if approver:
            body["approver"] = approver
        return self._client.request(
            "POST", f"/api/v1/quota-requests/{request_id}/decide", json=body
        )

    def subscribe_notifications(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/notifications/subscriptions", json=spec)

    # --- v3.2.0 LLMOps Flywheel, Tool Guardrails, Governance, Capacity ROI & DR ---
    def register_prompt(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/llmops/prompts", json=spec)

    def record_llm_trace(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/llmops/traces", json=spec)

    def add_trace_feedback(self, trace_id: str, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", f"/api/v1/llmops/traces/{trace_id}/feedback", json=spec)

    def export_flywheel_dataset(
        self, *, export_format: str = "dpo", model: str | None = None
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"format": export_format}
        if model:
            body["model"] = model
        return self._client.request("POST", "/api/v1/llmops/flywheel/export-dataset", json=body)

    def evaluate_tool_guardrail(
        self, tool_name: str, arguments: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/guardrails/tools/evaluate",
            json={"tool_name": tool_name, "arguments": arguments or {}},
        )

    def create_stateful_response(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/v1/responses", json=spec)

    def audit_dataset(self, dataset_name: str, records: list[str]) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/datasets/audit",
            json={"dataset_name": dataset_name, "records": records},
        )

    def trace_lineage(self, node_id: str) -> dict[str, Any]:
        return self._client.request("GET", f"/api/v1/lineage/trace/{node_id}")

    def create_cronjob(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/cronjobs", json=spec)

    def plan_capacity_roi(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/capacity/roi-plan", json=spec)

    def export_dr_bundle(self) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/dr/export", json={})

    # --- v3.3.0 Multimodal AI Gateway & Autonomous Background Reconciler ---
    def transcribe_audio(
        self,
        *,
        audio_base64: str = "",
        file_name: str = "audio.wav",
        language: str = "ko",
        model: str = "whisper-large-v3-turbo",
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/v1/audio/transcriptions",
            json={
                "model": model,
                "language": language,
                "file_name": file_name,
                "audio_base64": audio_base64,
            },
        )

    def generate_image(
        self, *, prompt: str, model: str = "flux-1-schnell", size: str = "1024x1024", n: int = 1
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/v1/images/generations",
            json={"model": model, "prompt": prompt, "size": size, "n": n},
        )

    def reconciler_status(self) -> dict[str, Any]:
        return self._client.request("GET", "/api/v1/reconciler/status")

    def run_reconciler_once(self, *, now_iso: str | None = None) -> dict[str, Any]:
        body: dict[str, Any] = {}
        if now_iso:
            body["now_iso"] = now_iso
        return self._client.request("POST", "/api/v1/reconciler/run-once", json=body)

    # --- v3.4.0 Live Cluster Monitor, Idle-GPU Radar & Alert Center ---
    def ingest_cluster_telemetry(self, snapshot: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/cluster-monitor/ingest", json=snapshot)

    def cluster_monitor_overview(self) -> dict[str, Any]:
        return self._client.request("GET", "/api/v1/cluster-monitor/overview")

    def cluster_monitor_nodes(self) -> list[dict[str, Any]]:
        return list(self._client.request("GET", "/api/v1/cluster-monitor/nodes").get("items") or [])

    def cluster_monitor_gpus(self) -> list[dict[str, Any]]:
        return list(self._client.request("GET", "/api/v1/cluster-monitor/gpus").get("items") or [])

    def cluster_idle_radar(
        self, *, max_sm_util_pct: float = 5.0, min_idle_minutes: float = 15.0
    ) -> dict[str, Any]:
        return self._client.request(
            "GET",
            "/api/v1/cluster-monitor/idle-radar",
            params={"max_sm_util_pct": max_sm_util_pct, "min_idle_minutes": min_idle_minutes},
        )

    def cluster_monitor_alerts(self, *, status: str | None = None) -> list[dict[str, Any]]:
        params = {"status": status} if status else None
        return list(
            self._client.request("GET", "/api/v1/cluster-monitor/alerts", params=params).get(
                "items"
            )
            or []
        )

    def ack_cluster_alert(self, alert_id: str) -> dict[str, Any]:
        return self._client.request(
            "POST", f"/api/v1/cluster-monitor/alerts/{alert_id}/ack", json={}
        )

    def cluster_monitor_history(self) -> list[dict[str, Any]]:
        return list(
            self._client.request("GET", "/api/v1/cluster-monitor/history").get("points") or []
        )

    # --- v3.5.0 Auto-Reaper, Team Budget Caps, Daily Digest, Slurm Migration, Env Recipes & Eval Harness ---
    def set_idle_reaper_policy(self, **policy: Any) -> dict[str, Any]:
        return self._client.request("PUT", "/api/v1/cluster-monitor/reaper-policy", json=policy)

    def reap_idle_gpus(self, *, dry_run: bool | None = None, force: bool = False) -> dict[str, Any]:
        body: dict[str, Any] = {"force": force}
        if dry_run is not None:
            body["dry_run"] = dry_run
        return self._client.request("POST", "/api/v1/cluster-monitor/reap-idle", json=body)

    def daily_cluster_digest(self, *, dispatch: bool = False) -> dict[str, Any]:
        return self._client.request(
            "POST", "/api/v1/cluster-monitor/daily-digest", json={"dispatch": dispatch}
        )

    def set_team_budget_cap(
        self,
        *,
        team_id: str,
        monthly_limit_microcredits: int,
        warn_pct: float = 80.0,
        action_on_exceed: str = "block",
    ) -> dict[str, Any]:
        return self._client.request(
            "PUT",
            "/api/v1/budgets/team-caps",
            json={
                "team_id": team_id,
                "monthly_limit_microcredits": monthly_limit_microcredits,
                "warn_pct": warn_pct,
                "action_on_exceed": action_on_exceed,
            },
        )

    def evaluate_team_budget_cap(
        self, *, team_id: str, estimated_cost_microcredits: int = 0
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/budgets/team-caps/evaluate",
            json={
                "team_id": team_id,
                "estimated_cost_microcredits": estimated_cost_microcredits,
            },
        )

    def migrate_slurm_script(
        self, script_text: str, *, auto_submit: bool = False
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/migrate/slurm",
            json={"script_text": script_text, "auto_submit": auto_submit},
        )

    def create_environment(
        self,
        *,
        name: str,
        base_image: str,
        pip_packages: list[str] | None = None,
        apt_packages: list[str] | None = None,
        env_vars: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/environments",
            json={
                "name": name,
                "base_image": base_image,
                "pip_packages": pip_packages or [],
                "apt_packages": apt_packages or [],
                "env_vars": env_vars or {},
            },
        )

    def list_environments(self) -> list[dict[str, Any]]:
        return list(self._client.request("GET", "/api/v1/environments").get("items") or [])

    def run_model_eval(
        self,
        *,
        name: str,
        candidates: list[dict[str, Any]],
        cases: list[dict[str, Any]],
        min_quality_for_promotion: float = 0.80,
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/evals/runs",
            json={
                "name": name,
                "candidates": candidates,
                "cases": cases,
                "min_quality_for_promotion": min_quality_for_promotion,
            },
        )

    def list_model_evals(self) -> list[dict[str, Any]]:
        return list(self._client.request("GET", "/api/v1/evals/runs").get("items") or [])

    # --- v3.6.0 Everyday UX: Copilot, Smart Submit Advisor, Team Bootstrap, Checkpoints & IDE Connect ---
    def ask_copilot(self, query: str) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/copilot/query", json={"query": query})

    def smart_submit_advisor(
        self,
        *,
        gpu_sku: str = "NVIDIA-H100-80GB",
        gpus: int = 4,
        duration_hours: float = 6.0,
        team_id: str | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {
            "gpu_sku": gpu_sku,
            "gpus": gpus,
            "duration_hours": duration_hours,
        }
        if team_id:
            body["team_id"] = team_id
        return self._client.request("POST", "/api/v1/advisor/submit-plan", json=body)

    def workspace_connect_profile(
        self,
        workspace_id: str,
        *,
        ide: str = "vscode",
        local_port: int = 8888,
        namespace: str = "gpu-platform",
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            f"/api/v1/workspaces/{workspace_id}/connect-profile",
            json={"ide": ide, "local_port": local_port, "namespace": namespace},
        )

    def register_checkpoint(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/checkpoints/catalog", json=spec)

    def list_checkpoints(self, *, workload_name: str | None = None) -> list[dict[str, Any]]:
        params = {"workload_name": workload_name} if workload_name else None
        return list(
            self._client.request("GET", "/api/v1/checkpoints/catalog", params=params).get("items")
            or []
        )

    def prune_checkpoints(
        self,
        *,
        workload_name: str,
        keep_last: int = 2,
        keep_best: int = 1,
        dry_run: bool = False,
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/checkpoints/catalog/prune",
            json={
                "workload_name": workload_name,
                "keep_last": keep_last,
                "keep_best": keep_best,
                "dry_run": dry_run,
            },
        )

    def resume_checkpoint(
        self, checkpoint_id: str, *, gpus: int = 2, auto_submit: bool = True
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            f"/api/v1/checkpoints/catalog/{checkpoint_id}/resume",
            json={"gpus": gpus, "auto_submit": auto_submit},
        )

    def promote_checkpoint_model(
        self, checkpoint_id: str, *, model_name: str | None = None, version: str | None = None
    ) -> dict[str, Any]:
        body: dict[str, Any] = {}
        if model_name:
            body["model_name"] = model_name
        if version:
            body["version"] = version
        return self._client.request(
            "POST", f"/api/v1/checkpoints/catalog/{checkpoint_id}/promote-model", json=body
        )

    def bootstrap_team(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/onboarding/bootstrap-team", json=spec)

    # --- v3.7.0 Freedom & Versatility: Automation Rules, Custom Blueprints, Apps, Batch, VRAM Packing, Shares, Smart Slots & Invoices ---
    def create_automation_rule(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/automations/rules", json=spec)

    def evaluate_automation_rules(
        self, *, event_type: str, metrics: dict[str, Any], dry_run: bool = False
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/automations/evaluate",
            json={"event_type": event_type, "metrics": metrics, "dry_run": dry_run},
        )

    def create_custom_blueprint(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/blueprints/custom", json=spec)

    def deploy_hosted_app(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/apps", json=spec)

    def list_hosted_apps(self) -> list[dict[str, Any]]:
        return list(self._client.request("GET", "/api/v1/apps").get("items") or [])

    def submit_batch_job(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/batch-jobs", json=spec)

    def pack_serving_models(
        self, *, models: list[dict[str, Any]], gpu_sku: str = "NVIDIA-H100-80GB"
    ) -> dict[str, Any]:
        return self._client.request(
            "POST", "/api/v1/serving-fleet/pack", json={"models": models, "gpu_sku": gpu_sku}
        )

    def create_share_snapshot(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/shares", json=spec)

    def find_calendar_slots(
        self,
        *,
        gpu_sku: str = "NVIDIA-H100-80GB",
        gpu_count: int = 4,
        duration_hours: int = 4,
        auto_book: bool = False,
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/reservations/calendar/find-slots",
            json={
                "gpu_sku": gpu_sku,
                "gpu_count": gpu_count,
                "duration_hours": duration_hours,
                "auto_book": auto_book,
            },
        )

    def generate_invoice(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/billing/invoices/generate", json=spec)

    # --- v4.0.0 Intelligent Auto-GPU Allocator & Real Execution Engine ---
    def match_gpu(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/allocator/match", json=spec)

    def allocate_gpu(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/allocator/allocate", json=spec)

    def release_gpu_allocation(self, allocation_id: str) -> dict[str, Any]:
        return self._client.request("POST", f"/api/v1/allocator/release/{allocation_id}", json={})

    def list_gpu_allocations(self, *, status: str | None = None) -> list[dict[str, Any]]:
        params = {"status": status} if status else None
        return list(
            self._client.request("GET", "/api/v1/allocator/allocations", params=params).get("items")
            or []
        )

    def k8s_apply_manifest(
        self, manifest: dict[str, Any], *, namespace: str = "default", dry_run: bool | None = None
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"manifest": manifest, "namespace": namespace}
        if dry_run is not None:
            body["dry_run"] = dry_run
        return self._client.request("POST", "/api/v1/execution/k8s/apply", json=body)

    def k8s_evict_pod(
        self, pod_name: str, *, namespace: str = "default", dry_run: bool | None = None
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"pod_name": pod_name, "namespace": namespace}
        if dry_run is not None:
            body["dry_run"] = dry_run
        return self._client.request("POST", "/api/v1/execution/k8s/evict-pod", json=body)

    def k8s_execution_journal(self, *, limit: int = 50) -> dict[str, Any]:
        return self._client.request("GET", "/api/v1/execution/k8s/journal", params={"limit": limit})

    def set_upstreams(self, upstreams: dict[str, Any]) -> dict[str, Any]:
        return self._client.request(
            "PUT", "/api/v1/execution/upstreams", json={"upstreams": upstreams}
        )

    def probe_upstreams(self, *, channel: str | None = None) -> dict[str, Any]:
        body = {"channel": channel} if channel else {}
        return self._client.request("POST", "/api/v1/execution/upstreams/probe", json=body)

    def storage_stats(self) -> dict[str, Any]:
        return self._client.request("GET", "/api/v1/ops/storage/stats")

    def storage_gc(
        self, *, retention_days: int = 30, namespaces: list[str] | None = None, dry_run: bool = True
    ) -> dict[str, Any]:
        body: dict[str, Any] = {"retention_days": retention_days, "dry_run": dry_run}
        if namespaces is not None:
            body["namespaces"] = namespaces
        return self._client.request("POST", "/api/v1/ops/storage/gc", json=body)

    # --- v4.1.0 Local User Accounts & RBAC Directory ---
    def auth_me(self) -> dict[str, Any]:
        return self._client.request("GET", "/api/v1/auth/me")

    def list_users(self) -> list[dict[str, Any]]:
        return list(self._client.request("GET", "/api/v1/users").get("items") or [])

    def create_user(
        self,
        *,
        username: str,
        password: str,
        role: str = "Researcher",
        display_name: str = "",
        email: str = "",
        team_id: str = "default",
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/users",
            json={
                "username": username,
                "password": password,
                "role": role,
                "display_name": display_name,
                "email": email,
                "team_id": team_id,
            },
        )

    def update_user(self, user_id: str, **updates: Any) -> dict[str, Any]:
        return self._client.request("PATCH", f"/api/v1/users/{user_id}", json=updates)

    def delete_user(self, user_id: str) -> dict[str, Any]:
        return self._client.request("DELETE", f"/api/v1/users/{user_id}")

    # --- v4.2.0 Cluster Topology & Real-Time Monitoring ---
    def cluster_topology(self, *, include_k8s: bool = True) -> dict[str, Any]:
        return self._client.request(
            "GET",
            "/api/v1/cluster-monitor/topology",
            params={"include_k8s": str(include_k8s).lower()},
        )

    def sync_cluster_topology(
        self, *, mode: str = "auto", seed_demo_if_empty: bool = False
    ) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/cluster-monitor/topology/sync",
            json={"mode": mode, "seed_demo_if_empty": seed_demo_if_empty},
        )

    # --- v4.3.0 Multi-Cluster Selector & Live Fabric Telemetry ---
    def list_monitored_clusters(self) -> list[dict[str, Any]]:
        return list(
            self._client.request("GET", "/api/v1/cluster-monitor/clusters").get("items") or []
        )

    # --- v4.6.0 Cluster Services Placement & Real Storage / DiskPressure ---
    def list_cluster_services(
        self,
        *,
        category: str | None = None,
        node: str | None = None,
        q: str | None = None,
    ) -> dict[str, Any]:
        params = {}
        if category:
            params["category"] = category
        if node:
            params["node"] = node
        if q:
            params["q"] = q
        return self._client.request("GET", "/api/v1/cluster-monitor/services", params=params)

    def get_cluster_storage(self) -> dict[str, Any]:
        return self._client.request("GET", "/api/v1/cluster-monitor/storage")

    def get_pod_logs(
        self,
        namespace: str,
        pod_name: str,
        *,
        container: str | None = None,
        tail_lines: int = 120,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"tail_lines": tail_lines}
        if container:
            params["container"] = container
        return self._client.request(
            "GET",
            f"/api/v1/cluster-monitor/pods/{namespace}/{pod_name}/logs",
            params=params,
        )

    # --- v4.8.0 Multi-Cluster Kubeconfig Registry & Remote HTTP MCP ---
    def list_registered_clusters(self) -> list[dict[str, Any]]:
        return list(self._client.request("GET", "/api/v1/clusters").get("items") or [])

    def test_kubeconfig(
        self, kubeconfig: str, *, context: str | None = None
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"kubeconfig": kubeconfig}
        if context:
            payload["context"] = context
        return self._client.request("POST", "/api/v1/clusters/test", json=payload)

    def register_cluster_kubeconfig(
        self,
        kubeconfig: str,
        *,
        name: str | None = None,
        context: str | None = None,
        description: str = "",
        set_default: bool = False,
        verify_connection: bool = True,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "kubeconfig": kubeconfig,
            "description": description,
            "set_default": set_default,
            "verify_connection": verify_connection,
        }
        if name:
            payload["name"] = name
        if context:
            payload["context"] = context
        return self._client.request("POST", "/api/v1/clusters", json=payload)

    def test_saved_cluster(self, cluster_id: str) -> dict[str, Any]:
        return self._client.request("POST", f"/api/v1/clusters/{cluster_id}/test", json={})

    def delete_registered_cluster(self, cluster_id: str) -> dict[str, Any]:
        return self._client.request("DELETE", f"/api/v1/clusters/{cluster_id}")

    def get_mcp_info(self) -> dict[str, Any]:
        return self._client.request("GET", "/mcp/info")

    def change_password(self, *, current_password: str, new_password: str) -> dict[str, Any]:
        return self._client.request(
            "POST",
            "/api/v1/auth/change-password",
            json={"current_password": current_password, "new_password": new_password},
        )

    # --- v4.10.0 OpenRouter-Style Guardrail Profiles & Team Governance ---
    def list_guardrail_profiles(self) -> list[dict[str, Any]]:
        return list(self._client.request("GET", "/api/v1/guardrails/profiles").get("items") or [])

    def get_effective_guardrail(self) -> dict[str, Any]:
        return self._client.request("GET", "/api/v1/guardrails/effective")

    def upsert_guardrail_profile(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/guardrails/profiles", json=spec)

    def list_teams_governance(self) -> list[dict[str, Any]]:
        return list(self._client.request("GET", "/api/v1/teams/governance").get("items") or [])

    def upsert_team_governance(self, spec: dict[str, Any]) -> dict[str, Any]:
        return self._client.request("POST", "/api/v1/teams/governance", json=spec)
