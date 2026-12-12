"""Native Prometheus /metrics (with TTL cache & optional auth), distributed rate limiting, and SSE events."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import socket
import threading
import time
import urllib.parse
from collections.abc import Iterator
from typing import Any

from fastapi import Header, Query
from fastapi.responses import JSONResponse, PlainTextResponse, StreamingResponse

UUID_SEGMENT_RE = re.compile(
    r"/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}(?=/|$)",
    re.IGNORECASE,
)
LATENCY_BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0)
PROMETHEUS_CONTENT_TYPE = "text/plain; version=0.0.4; charset=utf-8"
BYPASS_RATE_LIMIT_PATHS = frozenset(
    {
        "/health/ready",
        "/metrics",
        "/ui",
        "/ui/auth/config",
        "/version",
        "/status",
        "/api/v1/extensions/docs",
        "/api/v1/extensions/openapi.json",
    }
)
PLATFORM_VERSION = "4.14.0"


def normalize_path(path: str) -> str:
    """Collapse UUID path segments so metric label cardinality stays bounded."""
    if not path:
        return "/"
    return UUID_SEGMENT_RE.sub("/{id}", path)


class MetricsRegistry:
    """Thread-safe zero-dependency Prometheus metrics collector."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._requests: dict[tuple[str, str, str], int] = {}
        self._duration_buckets: dict[float, int] = {b: 0 for b in LATENCY_BUCKETS}
        self._duration_inf: int = 0
        self._duration_sum: float = 0.0
        self._rate_limited: int = 0
        self._openai_requests: int = 0
        self._openai_prompt_tokens: int = 0
        self._openai_completion_tokens: int = 0
        self._autopilot_ticks: int = 0
        self._workspaces_reclaimed: int = 0
        self._mig_quotes: int = 0
        self._fleet_bursts: int = 0
        self._cache_warm_models: int = 0
        self._guardrail_redactions: int = 0
        self._webhook_dlq_pending: int = 0
        self._calendar_reservations: int = 0
        self._registered_artifacts: int = 0
        self._anomalies_detected: int = 0
        self._openai_cache_hits: int = 0
        self._preemptions_total: int = 0
        self._dag_nodes_completed: int = 0
        self._oom_retries_total: int = 0
        self._iam_denials_total: int = 0
        self._backfill_dispatches_total: int = 0
        self._semantic_cache_hits_total: int = 0
        self._drift_alerts_total: int = 0
        self._model_promotions_total: int = 0
        self._sandbox_leases_total: int = 0
        self._federation_routes_total: int = 0
        self._hf_deployments_total: int = 0
        self._anthropic_messages_total: int = 0
        self._rerank_requests_total: int = 0
        self._key_budget_blocks_total: int = 0
        self._flywheel_exports_total: int = 0
        self._tool_guardrail_blocks_total: int = 0
        self._responses_api_total: int = 0
        self._cronjob_triggers_total: int = 0
        self._multimodal_requests_total: int = 0
        self._reconciler_cycles_total: int = 0
        self._cluster_gpus_total: int = 0
        self._cluster_gpus_allocated: int = 0
        self._cluster_avg_sm_util_pct: float = 0.0
        self._cluster_power_watts: float = 0.0
        self._cluster_active_alerts: int = 0
        self._idle_gpus_reaped_total: int = 0
        self._team_budget_blocks_total: int = 0
        self._slurm_migrations_total: int = 0
        self._eval_runs_total: int = 0
        self._copilot_queries_total: int = 0
        self._teams_bootstrapped_total: int = 0
        self._checkpoints_pruned_total: int = 0
        self._automation_triggers_total: int = 0
        self._hosted_apps_total: int = 0
        self._batch_chunks_completed_total: int = 0
        self._invoices_issued_total: int = 0
        self._smart_allocations_total: int = 0
        self._k8s_actuations_total: int = 0
        self._upstream_proxy_calls_total: int = 0
        self._storage_gc_pruned_total: int = 0
        self._user_logins_total: int = 0
        self._started_at: float = time.time()

    def observe_request(self, method: str, path: str, status: int, duration_s: float) -> None:
        norm = normalize_path(path)
        key = (method.upper(), norm, str(status))
        with self._lock:
            self._requests[key] = self._requests.get(key, 0) + 1
            self._duration_sum += max(0.0, duration_s)
            self._duration_inf += 1
            for bound in LATENCY_BUCKETS:
                if duration_s <= bound:
                    self._duration_buckets[bound] += 1

    def inc_rate_limited(self) -> None:
        with self._lock:
            self._rate_limited += 1

    def observe_openai_tokens(self, prompt_tokens: int, completion_tokens: int) -> None:
        with self._lock:
            self._openai_requests += 1
            self._openai_prompt_tokens += max(0, int(prompt_tokens))
            self._openai_completion_tokens += max(0, int(completion_tokens))

    def inc_autopilot_ticks(self) -> None:
        with self._lock:
            self._autopilot_ticks += 1

    def inc_workspaces_reclaimed(self, count: int = 1) -> None:
        with self._lock:
            self._workspaces_reclaimed += max(0, int(count))

    def inc_mig_quotes(self) -> None:
        with self._lock:
            self._mig_quotes += 1

    def inc_fleet_bursts(self) -> None:
        with self._lock:
            self._fleet_bursts += 1

    def set_cache_warm_models(self, count: int) -> None:
        with self._lock:
            self._cache_warm_models = max(0, int(count))

    def inc_guardrail_redactions(self) -> None:
        with self._lock:
            self._guardrail_redactions += 1

    def set_webhook_dlq_pending(self, count: int) -> None:
        with self._lock:
            self._webhook_dlq_pending = max(0, int(count))

    def set_calendar_reservations(self, count: int) -> None:
        with self._lock:
            self._calendar_reservations = max(0, int(count))

    def set_registered_artifacts(self, count: int) -> None:
        with self._lock:
            self._registered_artifacts = max(0, int(count))

    def inc_anomalies_detected(self, count: int = 1) -> None:
        with self._lock:
            self._anomalies_detected += max(0, int(count))

    def inc_openai_cache_hits(self) -> None:
        with self._lock:
            self._openai_cache_hits += 1

    def inc_preemptions(self) -> None:
        with self._lock:
            self._preemptions_total += 1

    def inc_dag_nodes_completed(self) -> None:
        with self._lock:
            self._dag_nodes_completed += 1

    def inc_oom_retries(self) -> None:
        with self._lock:
            self._oom_retries_total += 1

    def inc_iam_denials(self) -> None:
        with self._lock:
            self._iam_denials_total += 1

    def inc_backfill_dispatches(self) -> None:
        with self._lock:
            self._backfill_dispatches_total += 1

    def inc_semantic_cache_hits(self) -> None:
        with self._lock:
            self._semantic_cache_hits_total += 1

    def inc_drift_alerts(self) -> None:
        with self._lock:
            self._drift_alerts_total += 1

    def inc_model_promotions(self) -> None:
        with self._lock:
            self._model_promotions_total += 1

    def inc_sandbox_leases(self) -> None:
        with self._lock:
            self._sandbox_leases_total += 1

    def inc_federation_routes(self) -> None:
        with self._lock:
            self._federation_routes_total += 1

    def inc_hf_deployments(self) -> None:
        with self._lock:
            self._hf_deployments_total += 1

    def inc_anthropic_messages(self) -> None:
        with self._lock:
            self._anthropic_messages_total += 1

    def inc_rerank_requests(self) -> None:
        with self._lock:
            self._rerank_requests_total += 1

    def inc_key_budget_blocks(self) -> None:
        with self._lock:
            self._key_budget_blocks_total += 1

    def inc_flywheel_exports(self) -> None:
        with self._lock:
            self._flywheel_exports_total += 1

    def inc_tool_guardrail_blocks(self) -> None:
        with self._lock:
            self._tool_guardrail_blocks_total += 1

    def inc_responses_api(self) -> None:
        with self._lock:
            self._responses_api_total += 1

    def inc_cronjob_triggers(self) -> None:
        with self._lock:
            self._cronjob_triggers_total += 1

    def inc_multimodal_requests(self) -> None:
        with self._lock:
            self._multimodal_requests_total += 1

    def inc_reconciler_cycles(self) -> None:
        with self._lock:
            self._reconciler_cycles_total += 1

    def set_cluster_monitor_gauges(
        self,
        *,
        total_gpus: int,
        allocated_gpus: int,
        avg_sm_util_pct: float,
        total_power_watts: float,
        active_alerts: int,
    ) -> None:
        with self._lock:
            self._cluster_gpus_total = max(0, int(total_gpus))
            self._cluster_gpus_allocated = max(0, int(allocated_gpus))
            self._cluster_avg_sm_util_pct = round(max(0.0, float(avg_sm_util_pct)), 2)
            self._cluster_power_watts = round(max(0.0, float(total_power_watts)), 2)
            self._cluster_active_alerts = max(0, int(active_alerts))

    def inc_idle_gpus_reaped(self, count: int = 1) -> None:
        with self._lock:
            self._idle_gpus_reaped_total += max(0, int(count))

    def inc_team_budget_blocks(self) -> None:
        with self._lock:
            self._team_budget_blocks_total += 1

    def inc_slurm_migrations(self) -> None:
        with self._lock:
            self._slurm_migrations_total += 1

    def inc_eval_runs(self) -> None:
        with self._lock:
            self._eval_runs_total += 1

    def inc_copilot_queries(self) -> None:
        with self._lock:
            self._copilot_queries_total += 1

    def inc_teams_bootstrapped(self) -> None:
        with self._lock:
            self._teams_bootstrapped_total += 1

    def inc_checkpoints_pruned(self, count: int = 1) -> None:
        with self._lock:
            self._checkpoints_pruned_total += max(0, int(count))

    def inc_automation_triggers(self, count: int = 1) -> None:
        with self._lock:
            self._automation_triggers_total += max(0, int(count))

    def inc_hosted_apps(self) -> None:
        with self._lock:
            self._hosted_apps_total += 1

    def inc_batch_chunks_completed(self, count: int = 1) -> None:
        with self._lock:
            self._batch_chunks_completed_total += max(0, int(count))

    def inc_invoices_issued(self) -> None:
        with self._lock:
            self._invoices_issued_total += 1

    def inc_smart_allocations(self) -> None:
        with self._lock:
            self._smart_allocations_total += 1

    def inc_k8s_actuations(self) -> None:
        with self._lock:
            self._k8s_actuations_total += 1

    def inc_upstream_proxy_calls(self) -> None:
        with self._lock:
            self._upstream_proxy_calls_total += 1

    def inc_storage_gc_pruned(self, count: int = 1) -> None:
        with self._lock:
            self._storage_gc_pruned_total += max(0, int(count))

    def inc_user_logins(self) -> None:
        with self._lock:
            self._user_logins_total += 1

    def slo_snapshot(self) -> dict[str, Any]:
        with self._lock:
            total = sum(self._requests.values())
            err_5xx = sum(c for (_m, _p, st), c in self._requests.items() if st.startswith("5"))
            p95_target = self._duration_inf * 0.95
            p95_le = LATENCY_BUCKETS[-1]
            if self._duration_inf == 0:
                p95_le = 0.0
            else:
                for bound in LATENCY_BUCKETS:
                    if self._duration_buckets[bound] >= p95_target:
                        p95_le = bound
                        break
            return {"total_requests": total, "errors_5xx": err_5xx, "p95_bucket_le": p95_le}

    def render(self, db_snapshot: dict[str, Any] | None = None) -> str:
        lines: list[str] = [
            "# HELP gpu_platform_uptime_seconds Process uptime in seconds.",
            "# TYPE gpu_platform_uptime_seconds gauge",
            f"gpu_platform_uptime_seconds {max(0.0, time.time() - self._started_at):.3f}",
            "# HELP gpu_platform_http_requests_total Total HTTP requests handled by API.",
            "# TYPE gpu_platform_http_requests_total counter",
        ]
        with self._lock:
            for (method, path, status), count in sorted(self._requests.items()):
                esc_path = path.replace("\\", "\\\\").replace('"', '\\"')
                lines.append(
                    f'gpu_platform_http_requests_total{{method="{method}",path="{esc_path}",status="{status}"}} {count}'
                )
            lines.extend(
                [
                    "# HELP gpu_platform_http_request_duration_seconds HTTP request latency histogram.",
                    "# TYPE gpu_platform_http_request_duration_seconds histogram",
                ]
            )
            for bound in LATENCY_BUCKETS:
                lines.append(
                    f'gpu_platform_http_request_duration_seconds_bucket{{le="{bound}"}} {self._duration_buckets[bound]}'
                )
            lines.append(
                f'gpu_platform_http_request_duration_seconds_bucket{{le="+Inf"}} {self._duration_inf}'
            )
            lines.append(f"gpu_platform_http_request_duration_seconds_sum {self._duration_sum:.6f}")
            lines.append(f"gpu_platform_http_request_duration_seconds_count {self._duration_inf}")
            lines.extend(
                [
                    "# HELP gpu_platform_rate_limited_total Total HTTP 429 responses from global rate limiter.",
                    "# TYPE gpu_platform_rate_limited_total counter",
                    f"gpu_platform_rate_limited_total {self._rate_limited}",
                    "# HELP gpu_platform_openai_requests_total Total OpenAI-compatible gateway inference requests.",
                    "# TYPE gpu_platform_openai_requests_total counter",
                    f"gpu_platform_openai_requests_total {self._openai_requests}",
                    "# HELP gpu_platform_openai_tokens_total Total metered LLM tokens processed by OpenAI gateway.",
                    "# TYPE gpu_platform_openai_tokens_total counter",
                    f'gpu_platform_openai_tokens_total{{type="prompt"}} {self._openai_prompt_tokens}',
                    f'gpu_platform_openai_tokens_total{{type="completion"}} {self._openai_completion_tokens}',
                    "# HELP gpu_platform_autopilot_ticks_total Total autonomous Autopilot control cycles completed.",
                    "# TYPE gpu_platform_autopilot_ticks_total counter",
                    f"gpu_platform_autopilot_ticks_total {self._autopilot_ticks}",
                    "# HELP gpu_platform_workspaces_reclaimed_total Total interactive GPU workspaces auto-reclaimed for idleness.",
                    "# TYPE gpu_platform_workspaces_reclaimed_total counter",
                    f"gpu_platform_workspaces_reclaimed_total {self._workspaces_reclaimed}",
                    "# HELP gpu_platform_mig_quotes_total Total MIG and fractional GPU slice quotes computed.",
                    "# TYPE gpu_platform_mig_quotes_total counter",
                    f"gpu_platform_mig_quotes_total {self._mig_quotes}",
                    "# HELP gpu_platform_fleet_bursts_total Total multi-cluster hybrid cloud burst routing decisions.",
                    "# TYPE gpu_platform_fleet_bursts_total counter",
                    f"gpu_platform_fleet_bursts_total {self._fleet_bursts}",
                    "# HELP gpu_platform_cache_warm_models Number of pre-warmed models currently cached on GPU nodes.",
                    "# TYPE gpu_platform_cache_warm_models gauge",
                    f"gpu_platform_cache_warm_models {self._cache_warm_models}",
                    "# HELP gpu_platform_guardrail_redactions_total Total OpenAI prompts redacted or blocked by PII/secret guardrail.",
                    "# TYPE gpu_platform_guardrail_redactions_total counter",
                    f"gpu_platform_guardrail_redactions_total {self._guardrail_redactions}",
                    "# HELP gpu_platform_webhook_dlq_pending Pending failed webhook deliveries awaiting DLQ replay.",
                    "# TYPE gpu_platform_webhook_dlq_pending gauge",
                    f"gpu_platform_webhook_dlq_pending {self._webhook_dlq_pending}",
                    "# HELP gpu_platform_calendar_reservations_active Confirmed advance GPU calendar reservations.",
                    "# TYPE gpu_platform_calendar_reservations_active gauge",
                    f"gpu_platform_calendar_reservations_active {self._calendar_reservations}",
                    "# HELP gpu_platform_registered_artifacts_total Shared models and datasets registered in artifact catalog.",
                    "# TYPE gpu_platform_registered_artifacts_total gauge",
                    f"gpu_platform_registered_artifacts_total {self._registered_artifacts}",
                    "# HELP gpu_platform_anomalies_detected_total Total cost spike and zombie GPU anomalies detected.",
                    "# TYPE gpu_platform_anomalies_detected_total counter",
                    f"gpu_platform_anomalies_detected_total {self._anomalies_detected}",
                    "# HELP gpu_platform_openai_cache_hits_total Total zero-cost OpenAI prompt cache hits.",
                    "# TYPE gpu_platform_openai_cache_hits_total counter",
                    f"gpu_platform_openai_cache_hits_total {self._openai_cache_hits}",
                    "# HELP gpu_platform_preemptions_total Total priority checkpoint-safe GPU preemptions executed.",
                    "# TYPE gpu_platform_preemptions_total counter",
                    f"gpu_platform_preemptions_total {self._preemptions_total}",
                    "# HELP gpu_platform_dag_nodes_completed_total Total DAG workflow pipeline nodes completed.",
                    "# TYPE gpu_platform_dag_nodes_completed_total counter",
                    f"gpu_platform_dag_nodes_completed_total {self._dag_nodes_completed}",
                    "# HELP gpu_platform_oom_retries_total Total CUDA OOM automatic mitigation retries triggered.",
                    "# TYPE gpu_platform_oom_retries_total counter",
                    f"gpu_platform_oom_retries_total {self._oom_retries_total}",
                    "# HELP gpu_platform_iam_denials_total Total Hybrid IAM policy evaluations returning Deny.",
                    "# TYPE gpu_platform_iam_denials_total counter",
                    f"gpu_platform_iam_denials_total {self._iam_denials_total}",
                    "# HELP gpu_platform_backfill_dispatches_total Total jobs dispatched via EASY Backfilling without delaying head job.",
                    "# TYPE gpu_platform_backfill_dispatches_total counter",
                    f"gpu_platform_backfill_dispatches_total {self._backfill_dispatches_total}",
                    "# HELP gpu_platform_semantic_cache_hits_total Total 0-cost semantic similarity prompt cache hits.",
                    "# TYPE gpu_platform_semantic_cache_hits_total counter",
                    f"gpu_platform_semantic_cache_hits_total {self._semantic_cache_hits_total}",
                    "# HELP gpu_platform_drift_alerts_total Total CUSUM/MAD pre-failure drift or loss spike alerts triggered.",
                    "# TYPE gpu_platform_drift_alerts_total counter",
                    f"gpu_platform_drift_alerts_total {self._drift_alerts_total}",
                    "# HELP gpu_platform_model_promotions_total Total Model Factory candidates automatically promoted to Canary.",
                    "# TYPE gpu_platform_model_promotions_total counter",
                    f"gpu_platform_model_promotions_total {self._model_promotions_total}",
                    "# HELP gpu_platform_sandbox_leases_total Total isolated warm Agent Sandbox leases granted.",
                    "# TYPE gpu_platform_sandbox_leases_total counter",
                    f"gpu_platform_sandbox_leases_total {self._sandbox_leases_total}",
                    "# HELP gpu_platform_hf_deployments_total Total 1-click Hugging Face model deployments registered.",
                    "# TYPE gpu_platform_hf_deployments_total counter",
                    f"gpu_platform_hf_deployments_total {self._hf_deployments_total}",
                    "# HELP gpu_platform_anthropic_messages_total Total Anthropic Messages API (/v1/messages) requests.",
                    "# TYPE gpu_platform_anthropic_messages_total counter",
                    f"gpu_platform_anthropic_messages_total {self._anthropic_messages_total}",
                    "# HELP gpu_platform_rerank_requests_total Total RAG reranker (/v1/rerank) requests.",
                    "# TYPE gpu_platform_rerank_requests_total counter",
                    f"gpu_platform_rerank_requests_total {self._rerank_requests_total}",
                    "# HELP gpu_platform_key_budget_blocks_total Total requests blocked by API Key hard budget caps.",
                    "# TYPE gpu_platform_key_budget_blocks_total counter",
                    f"gpu_platform_key_budget_blocks_total {self._key_budget_blocks_total}",
                    "# HELP gpu_platform_flywheel_exports_total Total production LLM trace datasets exported via Data Flywheel.",
                    "# TYPE gpu_platform_flywheel_exports_total counter",
                    f"gpu_platform_flywheel_exports_total {self._flywheel_exports_total}",
                    "# HELP gpu_platform_tool_guardrail_blocks_total Total agent tool calls denied or held for HITL approval.",
                    "# TYPE gpu_platform_tool_guardrail_blocks_total counter",
                    f"gpu_platform_tool_guardrail_blocks_total {self._tool_guardrail_blocks_total}",
                    "# HELP gpu_platform_responses_api_total Total stateful /v1/responses API requests handled.",
                    "# TYPE gpu_platform_responses_api_total counter",
                    f"gpu_platform_responses_api_total {self._responses_api_total}",
                    "# HELP gpu_platform_cronjob_triggers_total Total recurring GPU CronJob executions dispatched.",
                    "# TYPE gpu_platform_cronjob_triggers_total counter",
                    f"gpu_platform_cronjob_triggers_total {self._cronjob_triggers_total}",
                    "# HELP gpu_platform_multimodal_requests_total Total multimodal (/v1/audio/transcriptions, /v1/images/generations) requests.",
                    "# TYPE gpu_platform_multimodal_requests_total counter",
                    f"gpu_platform_multimodal_requests_total {self._multimodal_requests_total}",
                    "# HELP gpu_platform_reconciler_cycles_total Total autonomous background reconciler cycles completed.",
                    "# TYPE gpu_platform_reconciler_cycles_total counter",
                    f"gpu_platform_reconciler_cycles_total {self._reconciler_cycles_total}",
                    "# HELP gpu_platform_cluster_monitor_gpus_total Total physical GPUs observed by Cluster Monitor.",
                    "# TYPE gpu_platform_cluster_monitor_gpus_total gauge",
                    f"gpu_platform_cluster_monitor_gpus_total {self._cluster_gpus_total}",
                    "# HELP gpu_platform_cluster_monitor_gpus_allocated Currently allocated GPUs observed by Cluster Monitor.",
                    "# TYPE gpu_platform_cluster_monitor_gpus_allocated gauge",
                    f"gpu_platform_cluster_monitor_gpus_allocated {self._cluster_gpus_allocated}",
                    "# HELP gpu_platform_cluster_monitor_avg_sm_util_pct Average SM GPU utilization percent across cluster.",
                    "# TYPE gpu_platform_cluster_monitor_avg_sm_util_pct gauge",
                    f"gpu_platform_cluster_monitor_avg_sm_util_pct {self._cluster_avg_sm_util_pct}",
                    "# HELP gpu_platform_cluster_monitor_power_watts Total GPU power draw in watts across cluster.",
                    "# TYPE gpu_platform_cluster_monitor_power_watts gauge",
                    f"gpu_platform_cluster_monitor_power_watts {self._cluster_power_watts}",
                    "# HELP gpu_platform_cluster_monitor_active_alerts Active unacknowledged Cluster Monitor alerts.",
                    "# TYPE gpu_platform_cluster_monitor_active_alerts gauge",
                    f"gpu_platform_cluster_monitor_active_alerts {self._cluster_active_alerts}",
                    "# HELP gpu_platform_idle_gpus_reaped_total Total idle zombie GPUs reclaimed by Idle-GPU Auto-Reaper.",
                    "# TYPE gpu_platform_idle_gpus_reaped_total counter",
                    f"gpu_platform_idle_gpus_reaped_total {self._idle_gpus_reaped_total}",
                    "# HELP gpu_platform_team_budget_blocks_total Total submissions blocked by team monthly hard budget caps.",
                    "# TYPE gpu_platform_team_budget_blocks_total counter",
                    f"gpu_platform_team_budget_blocks_total {self._team_budget_blocks_total}",
                    "# HELP gpu_platform_slurm_migrations_total Total Slurm sbatch scripts migrated via 1-click converter.",
                    "# TYPE gpu_platform_slurm_migrations_total counter",
                    f"gpu_platform_slurm_migrations_total {self._slurm_migrations_total}",
                    "# HELP gpu_platform_eval_runs_total Total model and prompt A/B evaluation harness runs completed.",
                    "# TYPE gpu_platform_eval_runs_total counter",
                    f"gpu_platform_eval_runs_total {self._eval_runs_total}",
                    "# HELP gpu_platform_copilot_queries_total Total air-gapped natural-language copilot queries handled.",
                    "# TYPE gpu_platform_copilot_queries_total counter",
                    f"gpu_platform_copilot_queries_total {self._copilot_queries_total}",
                    "# HELP gpu_platform_teams_bootstrapped_total Total teams provisioned via 1-click onboarding bootstrapper.",
                    "# TYPE gpu_platform_teams_bootstrapped_total counter",
                    f"gpu_platform_teams_bootstrapped_total {self._teams_bootstrapped_total}",
                    "# HELP gpu_platform_checkpoints_pruned_total Total obsolete checkpoints pruned by retention policies.",
                    "# TYPE gpu_platform_checkpoints_pruned_total counter",
                    f"gpu_platform_checkpoints_pruned_total {self._checkpoints_pruned_total}",
                    "# HELP gpu_platform_automation_triggers_total Total IF-THEN event automation rule executions.",
                    "# TYPE gpu_platform_automation_triggers_total counter",
                    f"gpu_platform_automation_triggers_total {self._automation_triggers_total}",
                    "# HELP gpu_platform_hosted_apps_total Total in-house AI demo apps deployed.",
                    "# TYPE gpu_platform_hosted_apps_total counter",
                    f"gpu_platform_hosted_apps_total {self._hosted_apps_total}",
                    "# HELP gpu_platform_batch_chunks_completed_total Total distributed GPU batch Map-Reduce chunks completed.",
                    "# TYPE gpu_platform_batch_chunks_completed_total counter",
                    f"gpu_platform_batch_chunks_completed_total {self._batch_chunks_completed_total}",
                    "# HELP gpu_platform_invoices_issued_total Total official cost-center monthly invoices issued.",
                    "# TYPE gpu_platform_invoices_issued_total counter",
                    f"gpu_platform_invoices_issued_total {self._invoices_issued_total}",
                    "# HELP gpu_platform_smart_allocations_total Total workload-aware intelligent auto-GPU allocations.",
                    "# TYPE gpu_platform_smart_allocations_total counter",
                    f"gpu_platform_smart_allocations_total {self._smart_allocations_total}",
                    "# HELP gpu_platform_k8s_actuations_total Total real Kubernetes execution actuator operations.",
                    "# TYPE gpu_platform_k8s_actuations_total counter",
                    f"gpu_platform_k8s_actuations_total {self._k8s_actuations_total}",
                    "# HELP gpu_platform_upstream_proxy_calls_total Total real upstream inference proxy calls forwarded.",
                    "# TYPE gpu_platform_upstream_proxy_calls_total counter",
                    f"gpu_platform_upstream_proxy_calls_total {self._upstream_proxy_calls_total}",
                    "# HELP gpu_platform_storage_gc_pruned_total Total expired extension records pruned by storage retention GC.",
                    "# TYPE gpu_platform_storage_gc_pruned_total counter",
                    f"gpu_platform_storage_gc_pruned_total {self._storage_gc_pruned_total}",
                    "# HELP gpu_platform_user_logins_total Total local console user authentications.",
                    "# TYPE gpu_platform_user_logins_total counter",
                    f"gpu_platform_user_logins_total {self._user_logins_total}",
                    "# HELP gpu_platform_federation_routes_total Total global multi-cluster federation routing decisions.",
                    "# TYPE gpu_platform_federation_routes_total counter",
                    f"gpu_platform_federation_routes_total {self._federation_routes_total}",
                ]
            )

        if db_snapshot is not None:
            lines.extend(
                [
                    "# HELP gpu_platform_db_scrape_ok Whether live DB metrics scrape succeeded (1=ok, 0=error).",
                    "# TYPE gpu_platform_db_scrape_ok gauge",
                    f"gpu_platform_db_scrape_ok {1 if db_snapshot.get('ok') else 0}",
                    "# HELP gpu_platform_db_scrape_cached Whether DB metrics snapshot was served from TTL cache (1=cached, 0=fresh).",
                    "# TYPE gpu_platform_db_scrape_cached gauge",
                    f"gpu_platform_db_scrape_cached {1 if db_snapshot.get('cached') else 0}",
                ]
            )
            if db_snapshot.get("ok"):
                gauges = [
                    (
                        "gpu_platform_reservations_active",
                        "Current active Held/Bound GPU reservations.",
                        "gauge",
                        int(db_snapshot.get("active_reservations", 0)),
                    ),
                    (
                        "gpu_platform_credit_holds_unknown",
                        "Current Unknown credit holds awaiting formal disposition.",
                        "gauge",
                        int(db_snapshot.get("unknown_holds", 0)),
                    ),
                    (
                        "gpu_platform_credit_holds_unknown_microcredits",
                        "Total unconsumed microcredits in Unknown credit holds.",
                        "gauge",
                        int(db_snapshot.get("unknown_hold_microcredits", 0)),
                    ),
                    (
                        "gpu_platform_serving_groups_settled_total",
                        "Total settled serving groups.",
                        "counter",
                        int(db_snapshot.get("settled_groups", 0)),
                    ),
                    (
                        "gpu_platform_ledger_settled_gpu_ms_total",
                        "Total settled GPU milliseconds recorded in append-only ledger.",
                        "counter",
                        int(db_snapshot.get("settled_gpu_ms", 0)),
                    ),
                    (
                        "gpu_platform_credit_charged_microcredits_total",
                        "Total microcredits charged in append-only credit postings.",
                        "counter",
                        int(db_snapshot.get("charged_microcredits", 0)),
                    ),
                ]
                for name, help_text, kind, value in gauges:
                    lines.append(f"# HELP {name} {help_text}")
                    lines.append(f"# TYPE {name} {kind}")
                    lines.append(f"{name} {value}")
        return "\n".join(lines) + "\n"


def scrape_db_metrics(uow_factory) -> dict[str, Any]:
    """Run a bounded read-only aggregate query for Prometheus business KPIs."""
    try:
        with uow_factory() as u:
            row = u.conn.execute(
                """
                SELECT
                  (SELECT count(*) FROM control.reservations WHERE state IN ('Held', 'Bound') AND gpu > 0) AS active_reservations,
                  (SELECT count(*) FROM control.credit_holds WHERE state = 'Unknown') AS unknown_holds,
                  (SELECT coalesce(sum(unconsumed_microcredits), 0) FROM control.credit_holds WHERE state = 'Unknown') AS unknown_hold_microcredits,
                  (SELECT count(*) FROM control.serving_groups WHERE state = 'Settled') AS settled_groups,
                  (SELECT coalesce(sum(gpu_ms), 0) FROM control.ledger) AS settled_gpu_ms,
                  (SELECT coalesce(sum(abs(amount_microcredits)), 0) FROM control.credit_postings WHERE kind = 'Charge') AS charged_microcredits
                """
            ).fetchone()
        if row is None:
            return {"ok": False}
        return {"ok": True, **dict(row)}
    except Exception:
        return {"ok": False}


class CachedDbMetricsScraper:
    """Short-TTL thread-safe cache preventing scrape storms on Primary PostgreSQL."""

    def __init__(self, scraper, *, ttl_seconds: float = 5.0) -> None:
        self._scraper = scraper
        self.ttl_seconds = max(0.0, float(ttl_seconds))
        self._lock = threading.Lock()
        self._cached_at: float = 0.0
        self._cached_value: dict[str, Any] | None = None

    def get(self, *, now: float | None = None) -> dict[str, Any]:
        ts = time.monotonic() if now is None else now
        if self.ttl_seconds > 0:
            with self._lock:
                if self._cached_value is not None and (ts - self._cached_at) < self.ttl_seconds:
                    return {**self._cached_value, "cached": True}
        fresh = self._scraper()
        with self._lock:
            if fresh.get("ok"):
                self._cached_value = dict(fresh)
                self._cached_at = ts
            return {**fresh, "cached": False}

    def invalidate(self) -> None:
        with self._lock:
            self._cached_value = None
            self._cached_at = 0.0


class TokenBucketRateLimiter:
    """In-memory per-client token bucket limiter keyed by credential hash or peer IP."""

    def __init__(self, *, requests_per_minute: float, burst: int) -> None:
        self.rate_per_sec = max(0.0, float(requests_per_minute)) / 60.0
        self.capacity = max(1.0, float(burst))
        self._lock = threading.Lock()
        self._buckets: dict[str, tuple[float, float]] = {}

    def allow(self, key: str, *, now: float | None = None) -> tuple[bool, float]:
        if self.rate_per_sec <= 0:
            return True, 0.0
        ts = time.monotonic() if now is None else now
        with self._lock:
            # Bound table size safely to avoid unbounded memory growth under IP spray
            if len(self._buckets) > 4096:
                cutoff = ts - 300.0
                self._buckets = {k: v for k, v in self._buckets.items() if v[1] >= cutoff}
            tokens, last = self._buckets.get(key, (self.capacity, ts))
            tokens = min(self.capacity, tokens + max(0.0, ts - last) * self.rate_per_sec)
            if tokens >= 1.0:
                self._buckets[key] = (tokens - 1.0, ts)
                return True, 0.0
            retry_after = (1.0 - tokens) / self.rate_per_sec
            self._buckets[key] = (tokens, ts)
            return False, retry_after


def _encode_resp(*args: str) -> bytes:
    parts = [f"*{len(args)}\r\n".encode()]
    for arg in args:
        raw = arg.encode("utf-8")
        parts.append(f"${len(raw)}\r\n".encode() + raw + b"\r\n")
    return b"".join(parts)


def _read_resp_line(sock: socket.socket) -> str:
    chunks = bytearray()
    while not chunks.endswith(b"\r\n"):
        data = sock.recv(1)
        if not data:
            raise OSError("Unexpected EOF from Redis")
        chunks.extend(data)
    return chunks[:-2].decode("utf-8", errors="replace")


class RedisRateLimiter:
    """Zero-dependency RESP2 distributed fixed-window rate limiter with local fail-open fallback.

    Shares counters atomically across all horizontally scaled API replicas using
    Redis `INCR` + `PEXPIRE` (per-minute bucket). If Redis is temporarily
    unavailable, falls back to an in-process `TokenBucketRateLimiter`.
    """

    def __init__(
        self,
        redis_url: str,
        *,
        requests_per_minute: float,
        burst: int,
        timeout_seconds: float = 0.5,
        key_prefix: str = "gp:rl:",
    ) -> None:
        parsed = urllib.parse.urlparse(redis_url)
        if parsed.scheme not in {"redis", "tcp"} or not parsed.hostname:
            raise ValueError("Unsupported Redis URL; expected redis://host:port/db")
        self.host = parsed.hostname
        self.port = parsed.port or 6379
        self.password = parsed.password
        self.db = int((parsed.path or "/0").lstrip("/") or "0")
        self.limit = max(1, int(requests_per_minute))
        self.timeout_seconds = timeout_seconds
        self.key_prefix = key_prefix
        self._fallback = TokenBucketRateLimiter(
            requests_per_minute=requests_per_minute, burst=burst
        )

    def _redis_incr(self, redis_key: str, window_ms: int) -> tuple[int, int]:
        with socket.create_connection((self.host, self.port), timeout=self.timeout_seconds) as sock:
            sock.settimeout(self.timeout_seconds)
            if self.password:
                sock.sendall(_encode_resp("AUTH", self.password))
                auth_reply = _read_resp_line(sock)
                if not auth_reply.startswith("+"):
                    raise OSError(f"Redis AUTH failed: {auth_reply}")
            if self.db:
                sock.sendall(_encode_resp("SELECT", str(self.db)))
                sel_reply = _read_resp_line(sock)
                if not sel_reply.startswith("+"):
                    raise OSError(f"Redis SELECT failed: {sel_reply}")
            sock.sendall(_encode_resp("INCR", redis_key))
            incr_reply = _read_resp_line(sock)
            if not incr_reply.startswith(":"):
                raise OSError(f"Redis INCR error: {incr_reply}")
            count = int(incr_reply[1:])
            if count == 1:
                sock.sendall(_encode_resp("PEXPIRE", redis_key, str(window_ms)))
                _read_resp_line(sock)
                return count, window_ms
            sock.sendall(_encode_resp("PTTL", redis_key))
            ttl_reply = _read_resp_line(sock)
            ttl_ms = int(ttl_reply[1:]) if ttl_reply.startswith(":") else window_ms
            return count, max(1000, ttl_ms)

    def allow(self, key: str, *, now: float | None = None) -> tuple[bool, float]:
        window = int((time.time() if now is None else now) // 60)
        redis_key = f"{self.key_prefix}{key}:{window}"
        try:
            count, ttl_ms = self._redis_incr(redis_key, 60_000)
            if count <= self.limit:
                return True, 0.0
            return False, ttl_ms / 1000.0
        except OSError:
            return self._fallback.allow(key)


class ObservabilityMiddleware:
    """ASGI middleware combining Prometheus latency/status metrics and optional rate limiting."""

    def __init__(
        self,
        app,
        *,
        registry: MetricsRegistry,
        limiter: TokenBucketRateLimiter | RedisRateLimiter | None = None,
    ) -> None:
        self.app = app
        self.registry = registry
        self.limiter = limiter

    @staticmethod
    def _client_key(scope: dict[str, Any]) -> str:
        for name, value in scope.get("headers") or ():
            if name.lower() == b"authorization" and value.startswith(b"Bearer "):
                digest = hashlib.sha256(value[7:]).hexdigest()[:16]
                return f"tok:{digest}"
        client = scope.get("client")
        host = client[0] if client else "unknown"
        return f"ip:{host}"

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        path = scope.get("path", "/")
        method = scope.get("method", "GET")
        t0 = time.monotonic()
        if self.limiter is not None and path not in BYPASS_RATE_LIMIT_PATHS:
            allowed, retry_after = self.limiter.allow(self._client_key(scope))
            if not allowed:
                self.registry.inc_rate_limited()
                wait_sec = max(1, int(retry_after + 0.999))
                response = JSONResponse(
                    {
                        "error": {
                            "code": "RateLimited",
                            "message": "요청 한도를 초과했습니다. 잠시 후 다시 시도하세요.",
                            "retryable": True,
                        }
                    },
                    status_code=429,
                    headers={"Retry-After": str(wait_sec)},
                )
                self.registry.observe_request(method, path, 429, time.monotonic() - t0)
                return await response(scope, receive, send)

        status_holder = [500]

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                status_holder[0] = int(message["status"])
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            self.registry.observe_request(method, path, status_holder[0], time.monotonic() - t0)


def default_rate_limiter() -> TokenBucketRateLimiter | RedisRateLimiter | None:
    """Build rate limiter from env (default 600 req/min, burst 120; set 0 to disable).

    When `GPU_PLATFORM_RATE_LIMIT_REDIS_URL` is configured, uses the distributed
    Redis limiter so limits apply uniformly across horizontally scaled replicas.
    """
    rpm = float(os.environ.get("GPU_PLATFORM_RATE_LIMIT_RPM", "600"))
    burst = int(os.environ.get("GPU_PLATFORM_RATE_LIMIT_BURST", "120"))
    if rpm <= 0:
        return None
    redis_url = os.environ.get("GPU_PLATFORM_RATE_LIMIT_REDIS_URL", "").strip()
    if redis_url:
        return RedisRateLimiter(redis_url, requests_per_minute=rpm, burst=burst)
    return TokenBucketRateLimiter(requests_per_minute=rpm, burst=burst)


def register_observability_routes(
    app,
    registry: MetricsRegistry,
    uow_factory,
    run,
    *,
    service=None,
    token_parser=None,
    metrics_token: str | None = None,
    metrics_cache_ttl_s: float | None = None,
) -> None:
    ttl = (
        float(os.environ.get("GPU_PLATFORM_METRICS_CACHE_TTL_S", "5.0"))
        if metrics_cache_ttl_s is None
        else float(metrics_cache_ttl_s)
    )
    scraper = CachedDbMetricsScraper(
        lambda: run(lambda: scrape_db_metrics(uow_factory)), ttl_seconds=ttl
    )
    app.state.metrics_scraper = scraper

    @app.get("/version", include_in_schema=False)
    def platform_version():
        ui_active = bool(getattr(app.state, "ui_enabled", True))
        state_store = getattr(app.state, "state_store", None)
        backend = getattr(state_store, "backend_name", "memory")
        features = [
            "prometheus_metrics",
            "metrics_ttl_cache",
            "distributed_rate_limit",
            "w3c_tracing_otlp",
            "audit_hash_chain_siem",
            "sse_events",
            "checkpoint_safe_preemption",
            "fair_share_borrow_reclaim",
            "budget_webhook_alerts",
            "openai_inference_gateway",
            "scale_to_zero",
            "dcgm_xid_self_healing",
            "interactive_gpu_workspaces",
            "idle_workspace_reclaim",
            "dynamic_gpu_rate_card",
            "monthly_chargeback_reports",
            "autonomous_autopilot_loop",
            "mig_fractional_gpu",
            "prefix_aware_lora_router",
            "topology_cache_gang_placement",
            "hybrid_cloud_fleet_burst",
            "scoped_api_keys",
            "image_supply_chain_policy",
            "openai_pii_guardrail",
            "finops_efficiency_slo",
            "maintenance_drain_webhook_hub",
            "durable_extension_state_store",
            "webhook_retry_dlq",
            "enforcing_security_middleware",
            "optional_headless_ui",
            "blueprint_catalog",
            "org_team_oidc_rbac",
            "gpu_calendar_reservations",
            "shared_artifact_registry",
            "telemetry_logs_anomaly_breaker",
            "openai_prompt_cache_fallback_tpm",
            "sweeps_early_stop_backfill_elastic",
            "dynamic_netpol_confidential_compliance_bundle",
            "gitops_crds_chaos_drill",
            "carbon_aware_finops",
            "python_sdk_gpuctl_doctor",
            "gitops_crd_operator",
            "redis_openai_cache_tpm",
            "openai_batches_canary",
            "gpu_bottleneck_profiler",
            "mcp_agent_server",
            "workspace_http_proxy",
            "zero_gpu_demo_sandbox",
            "ecosystem_adapters",
            "pluggable_scheduling_policies",
            "priority_expedite_preempt_resume",
            "queue_aging_and_eta_explainer",
            "approval_gate_and_job_replay",
            "dag_pipelines_and_job_arrays",
            "oom_auto_mitigation",
            "gpu_defrag_planner",
            "team_quota_lending",
            "node_burnin_straggler_validator",
            "hybrid_iam_preset_and_custom_policies",
            "iam_permission_boundary_and_4_eyes",
            "slurm_style_partitions_and_scoped_preemption",
            "easy_backfill_tiresias_edf_gavel_multifactor",
            "scheduler_what_if_simulator",
            "kv_prefix_pd_disaggregated_routing",
            "semantic_prompt_similarity_cache",
            "slo_predictive_holt_autoscaler",
            "auto_3d_parallelism_vram_mfu_planner",
            "pollux_goodput_and_young_daly_checkpoint",
            "temporal_carbon_shift_and_spot_arbitrage",
            "cusum_mad_prefailure_drift_detector",
            "k8s_live_dcgm_actuation_taint_bridge",
            "grpo_rlhf_colocation_planner",
            "model_factory_promotion_gate",
            "warm_isolated_agent_sandbox_pool",
            "v3_interactive_control_center_ui",
            "bidirectional_chatops_and_multicluster_federation",
            "shared_volumes_and_encrypted_secrets_vault",
            "one_click_quick_run_clone_and_hf_deploy",
            "failure_root_cause_auto_diagnoser",
            "anthropic_messages_rerank_and_key_hard_budget",
            "air_gapped_experiment_tracker_and_diff",
            "self_service_notifications_quota_requests_and_ext_docs",
            "llmops_traces_prompt_registry_and_data_flywheel",
            "agent_tool_guardrails_json_schema_and_stateful_responses",
            "dataset_pii_dedup_audit_and_model_lineage_graph",
            "gpu_cronjobs_and_buy_vs_burst_capacity_roi",
            "signed_tenant_dr_export_import",
            "public_status_page_and_typescript_sdk",
            "anthropic_native_sse_streaming",
            "multimodal_audio_whisper_and_image_flux_gateway",
            "autonomous_background_reconciler_daemon",
            "enterprise_grafana_v3_observability_and_cross_tenant_hardening",
            "live_cluster_node_gpu_monitor_and_k8s_poller",
            "allocated_but_idle_gpu_zombie_radar",
            "cluster_timeseries_history_and_alert_center",
            "ui_v34_live_cluster_monitor_svg_console",
            "live_telemetry_collector_sse_and_idle_gpu_auto_reaper",
            "team_monthly_hard_budget_caps_and_daily_ops_digest",
            "slurm_sbatch_one_click_migration_and_env_recipes",
            "model_and_prompt_ab_eval_harness_canary_gate",
            "ui_v36_role_tabs_ctrlk_palette_and_ko_en_i18n",
            "air_gapped_natural_language_copilot_ko_en",
            "smart_submit_cost_carbon_advisor",
            "workspace_zero_ssh_ide_connect_profiles",
            "checkpoint_catalog_retention_resume_and_team_bootstrap",
            "no_code_if_then_automation_rules_and_custom_blueprints",
            "in_house_ai_demo_app_hosting_with_scale_to_zero",
            "distributed_gpu_batch_map_reduce_pipeline",
            "multi_model_vram_bin_packing_and_lora_hotswap",
            "shareable_snapshots_smart_slots_and_cost_center_invoices",
            "intelligent_workload_aware_smart_gpu_allocator",
            "real_k8s_zero_ssh_execution_actuator",
            "real_upstream_inference_proxy_bridge",
            "platform_ext_storage_index_and_retention_gc",
            "enterprise_3pane_light_dark_console_ui",
            "local_user_accounts_pbkdf2_auth_and_rbac_directory",
        ]
        if ui_active:
            features.extend(["interactive_ui_oidc_sso", "blueprint_catalog_ui_allinone"])
        return JSONResponse(
            {
                "version": PLATFORM_VERSION,
                "release_version": os.environ.get("GPU_PLATFORM_RELEASE_VERSION", PLATFORM_VERSION),
                "mode": "full" if ui_active else "headless",
                "ui_enabled": ui_active,
                "state_store_backend": backend,
                "features": features,
            },
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/metrics", include_in_schema=False)
    def prometheus_metrics(authorization: str | None = Header(default=None)):
        expected = (
            os.environ.get("GPU_PLATFORM_METRICS_TOKEN", "").strip()
            if metrics_token is None
            else metrics_token.strip()
        )
        if expected:
            provided = (
                authorization[7:].strip()
                if authorization and authorization.startswith("Bearer ")
                else ""
            )
            if not hmac.compare_digest(provided, expected):
                return JSONResponse(
                    {
                        "error": {
                            "code": "Unauthenticated",
                            "message": "유효한 Metrics Bearer 토큰이 필요합니다.",
                            "retryable": False,
                        }
                    },
                    status_code=401,
                    headers={"WWW-Authenticate": "Bearer"},
                )
        snapshot = scraper.get()
        return PlainTextResponse(registry.render(snapshot), media_type=PROMETHEUS_CONTENT_TYPE)

    if service is not None and token_parser is not None:

        @app.get("/api/v1/events/stream", include_in_schema=False)
        def events_stream(
            project_id: str | None = Query(default=None),
            interval_s: float = Query(default=3.0, ge=0.2, le=30.0),
            max_events: int = Query(default=20, ge=1, le=200),
            authorization: str | None = Header(default=None),
        ):
            """Authenticated Server-Sent Events feed of live cluster KPIs and project activity."""
            credential = token_parser(authorization)
            me = run(lambda: service.me(credential))

            def _generate() -> Iterator[str]:
                for idx in range(max_events):
                    db_snap = scraper.get()
                    payload: dict[str, Any] = {
                        "seq": idx + 1,
                        "timestamp": time.time(),
                        "subject": me.get("subject") or me.get("id"),
                        "metrics": {
                            "active_reservations": int(db_snap.get("active_reservations", 0)),
                            "unknown_holds": int(db_snap.get("unknown_holds", 0)),
                            "unknown_hold_microcredits": int(
                                db_snap.get("unknown_hold_microcredits", 0)
                            ),
                            "settled_groups": int(db_snap.get("settled_groups", 0)),
                            "charged_microcredits": int(db_snap.get("charged_microcredits", 0)),
                            "db_scrape_ok": bool(db_snap.get("ok")),
                        },
                    }
                    if project_id:
                        try:
                            from uuid import UUID

                            pid = UUID(project_id)
                            usage = run(
                                lambda project_uuid=pid: service.usage(credential, project_uuid)
                            )
                            payload["project_usage"] = usage
                        except Exception:
                            pass
                    yield f"id: {idx + 1}\nevent: snapshot\ndata: {json.dumps(payload, default=str)}\n\n"
                    if idx + 1 < max_events:
                        time.sleep(interval_s)

            return StreamingResponse(
                _generate(),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "X-Accel-Buffering": "no",
                },
            )
