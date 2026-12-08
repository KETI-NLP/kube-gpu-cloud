"""Real-time GPU telemetry time-series, Pod log streaming, cost spike anomaly detection, and zombie GPU circuit breaker."""

from __future__ import annotations

import json
import threading
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

from fastapi import Header, Query, Request
from fastapi.responses import JSONResponse, StreamingResponse

from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore
from gpu_platform.transport.enforcement import authenticate_actor_or_api_key

_NS_TELEMETRY = "v2_workload_telemetry"
_NS_LOGS = "v2_workload_logs"
_MAX_SAMPLES_PER_WORKLOAD = 200
_MAX_LOG_LINES_PER_WORKLOAD = 300


class TelemetryAnomalyEngine:
    """Durable workload telemetry store with cost-spike anomaly detection and zombie GPU circuit breaker."""

    def __init__(
        self,
        *,
        state_store: PlatformStateStore | None = None,
        webhook_hub=None,
    ) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )
        self._webhook_hub = webhook_hub
        self.anomalies_detected_total: int = 0

    @property
    def backend_name(self) -> str:
        return self._store.backend_name

    def ingest_sample(
        self,
        *,
        tenant_id: str,
        workload_id: str,
        project_id: str = "default",
        gpu_util_pct: float,
        vram_used_mib: float = 0.0,
        vram_total_mib: float = 81920.0,
        temp_c: float = 55.0,
        power_watts: float = 200.0,
        loss: float | None = None,
        step: int | None = None,
        hourly_burn_microcredits: int = 0,
        idle_minutes: float = 0.0,
        log_line: str | None = None,
        timestamp: str | None = None,
    ) -> dict[str, Any]:
        wid = workload_id.strip()
        if not wid:
            raise ValueError("workload_id is required")
        ts = timestamp or datetime.now(UTC).isoformat()
        sample: dict[str, Any] = {
            "timestamp": ts,
            "gpu_util_pct": round(max(0.0, min(100.0, float(gpu_util_pct))), 2),
            "vram_used_mib": round(max(0.0, float(vram_used_mib)), 1),
            "vram_total_mib": round(max(1.0, float(vram_total_mib)), 1),
            "temp_c": round(float(temp_c), 1),
            "power_watts": round(max(0.0, float(power_watts)), 1),
            "loss": round(float(loss), 6) if loss is not None else None,
            "step": int(step) if step is not None else None,
            "hourly_burn_microcredits": max(0, int(hourly_burn_microcredits)),
            "idle_minutes": round(max(0.0, float(idle_minutes)), 2),
        }
        with self._lock:
            existing = self._store.get(_NS_TELEMETRY, wid) or {
                "workload_id": wid,
                "tenant_id": tenant_id,
                "project_id": project_id,
                "samples": [],
            }
            samples = list(existing.get("samples") or [])
            samples.append(sample)
            if len(samples) > _MAX_SAMPLES_PER_WORKLOAD:
                samples = samples[-_MAX_SAMPLES_PER_WORKLOAD:]
            existing["project_id"] = project_id or existing.get("project_id", "default")
            existing["samples"] = samples
            existing["updated_at"] = ts
            self._store.put(_NS_TELEMETRY, wid, existing, tenant_id=tenant_id)

            if log_line:
                log_doc = self._store.get(_NS_LOGS, wid) or {
                    "workload_id": wid,
                    "tenant_id": tenant_id,
                    "lines": [],
                }
                lines = list(log_doc.get("lines") or [])
                lines.append({"timestamp": ts, "line": str(log_line)})
                if len(lines) > _MAX_LOG_LINES_PER_WORKLOAD:
                    lines = lines[-_MAX_LOG_LINES_PER_WORKLOAD:]
                log_doc["lines"] = lines
                self._store.put(_NS_LOGS, wid, log_doc, tenant_id=tenant_id)
        return sample

    def workload_summary(self, workload_id: str, *, tenant_id: str) -> dict[str, Any] | None:
        doc = self._store.get(_NS_TELEMETRY, workload_id)
        if doc is None or str(doc.get("tenant_id")) != tenant_id:
            return None
        samples: list[dict[str, Any]] = list(doc.get("samples") or [])
        if not samples:
            return {
                "workload_id": workload_id,
                "project_id": doc.get("project_id", "default"),
                "sample_count": 0,
                "samples": [],
            }
        avg_gpu = round(sum(float(s["gpu_util_pct"]) for s in samples) / len(samples), 2)
        peak_gpu = max(float(s["gpu_util_pct"]) for s in samples)
        peak_vram = max(float(s["vram_used_mib"]) for s in samples)
        avg_power = round(sum(float(s["power_watts"]) for s in samples) / len(samples), 1)
        latest = samples[-1]
        return {
            "workload_id": workload_id,
            "project_id": doc.get("project_id", "default"),
            "sample_count": len(samples),
            "avg_gpu_util_pct": avg_gpu,
            "peak_gpu_util_pct": peak_gpu,
            "peak_vram_used_mib": peak_vram,
            "avg_power_watts": avg_power,
            "latest": latest,
            "samples": samples,
            "backend": self.backend_name,
        }

    def get_logs(
        self, workload_id: str, *, tenant_id: str, tail: int = 100
    ) -> list[dict[str, Any]]:
        doc = self._store.get(_NS_LOGS, workload_id)
        if doc is None or str(doc.get("tenant_id")) != tenant_id:
            return []
        lines = list(doc.get("lines") or [])
        return lines[-max(1, min(tail, _MAX_LOG_LINES_PER_WORKLOAD)) :]

    def evaluate_anomalies(
        self,
        *,
        tenant_id: str,
        baseline_hourly_microcredits: int = 50_000,
        spike_multiplier: float = 2.5,
        zombie_gpu_threshold_pct: float = 2.0,
        zombie_idle_minutes: float = 30.0,
        auto_trigger_webhooks: bool = True,
    ) -> dict[str, Any]:
        """Scan active workload telemetry for Cost Spikes and Zombie GPUs (0% util idle traps)."""
        docs = self._store.list(_NS_TELEMETRY, tenant_id=tenant_id)
        anomalies: list[dict[str, Any]] = []
        threshold_burn = int(max(1, baseline_hourly_microcredits) * max(1.1, spike_multiplier))

        for doc in docs:
            samples = list(doc.get("samples") or [])
            if not samples:
                continue
            wid = str(doc["workload_id"])
            pid = str(doc.get("project_id", "default"))
            latest = samples[-1]

            burn = int(latest.get("hourly_burn_microcredits", 0))
            if burn >= threshold_burn:
                item = {
                    "kind": "CostSpikeAnomaly",
                    "severity": "critical",
                    "workload_id": wid,
                    "project_id": pid,
                    "observed_hourly_microcredits": burn,
                    "baseline_hourly_microcredits": baseline_hourly_microcredits,
                    "ratio": round(burn / max(1, baseline_hourly_microcredits), 2),
                    "recommended_action": "throttle_or_alert_budget_owner",
                }
                anomalies.append(item)
                if auto_trigger_webhooks and self._webhook_hub is not None:
                    self._webhook_hub.publish(
                        tenant_id=tenant_id, topic="cost.anomaly", payload=item
                    )

            gpu_util = float(latest.get("gpu_util_pct", 100.0))
            idle_min = float(latest.get("idle_minutes", 0.0))
            if gpu_util < zombie_gpu_threshold_pct and idle_min >= zombie_idle_minutes:
                item = {
                    "kind": "ZombieGpuCircuitBreaker",
                    "severity": "warning",
                    "workload_id": wid,
                    "project_id": pid,
                    "gpu_util_pct": gpu_util,
                    "idle_minutes": idle_min,
                    "recommended_action": "snapshot_and_pause_workload",
                }
                anomalies.append(item)
                if auto_trigger_webhooks and self._webhook_hub is not None:
                    self._webhook_hub.publish(
                        tenant_id=tenant_id, topic="gpu.zombie_detected", payload=item
                    )

        with self._lock:
            self.anomalies_detected_total += len(anomalies)
        return {
            "scanned_workloads": len(docs),
            "anomaly_count": len(anomalies),
            "anomalies": anomalies,
        }


def register_telemetry_anomaly_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    engine: TelemetryAnomalyEngine | None = None,
    state_store: PlatformStateStore | None = None,
    webhook_hub=None,
    metrics_registry=None,
) -> TelemetryAnomalyEngine:
    eng = (
        engine
        if engine is not None
        else TelemetryAnomalyEngine(
            state_store=state_store,
            webhook_hub=webhook_hub or getattr(app.state, "webhook_hub", None),
        )
    )
    app.state.telemetry_engine = eng

    @app.post("/api/v1/telemetry/ingest", include_in_schema=False)
    async def ingest_telemetry(request: Request, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="telemetry:write",
        )
        try:
            body = await request.json()
            sample = eng.ingest_sample(
                tenant_id=tid,
                workload_id=str(body["workload_id"]),
                project_id=str(body.get("project_id", "default")),
                gpu_util_pct=float(body["gpu_util_pct"]),
                vram_used_mib=float(body.get("vram_used_mib", 0.0)),
                vram_total_mib=float(body.get("vram_total_mib", 81920.0)),
                temp_c=float(body.get("temp_c", 55.0)),
                power_watts=float(body.get("power_watts", 200.0)),
                loss=float(body["loss"]) if body.get("loss") is not None else None,
                step=int(body["step"]) if body.get("step") is not None else None,
                hourly_burn_microcredits=int(body.get("hourly_burn_microcredits", 0)),
                idle_minutes=float(body.get("idle_minutes", 0.0)),
                log_line=str(body["log_line"]) if body.get("log_line") else None,
                timestamp=str(body["timestamp"]) if body.get("timestamp") else None,
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse({"ingested": True, "sample": sample}, status_code=201)

    @app.get("/api/v1/telemetry/workloads/{workload_id}", include_in_schema=False)
    def get_workload_telemetry(workload_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="telemetry:read",
        )
        summary = eng.workload_summary(workload_id, tenant_id=tid)
        if summary is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Workload telemetry not found"}},
                status_code=404,
            )
        return JSONResponse(summary)

    @app.get("/api/v1/telemetry/workloads/{workload_id}/logs", include_in_schema=False)
    def get_workload_logs(
        workload_id: str,
        tail: int = Query(default=100, ge=1, le=300),
        stream: bool = Query(default=False),
        authorization: str | None = Header(default=None),
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="telemetry:read",
        )
        lines = eng.get_logs(workload_id, tenant_id=tid, tail=tail)
        if stream:

            def _sse() -> Iterator[str]:
                for idx, entry in enumerate(lines, start=1):
                    yield f"id: {idx}\nevent: log\ndata: {json.dumps(entry)}\n\n"

            return StreamingResponse(
                _sse(),
                media_type="text/event-stream",
                headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
            )
        return JSONResponse({"workload_id": workload_id, "lines": lines})

    @app.post("/api/v1/telemetry/evaluate-anomalies", include_in_schema=False)
    async def evaluate_telemetry_anomalies(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="telemetry:read",
        )
        try:
            body = await request.json()
        except Exception:
            body = {}
        report = eng.evaluate_anomalies(
            tenant_id=tid,
            baseline_hourly_microcredits=int(body.get("baseline_hourly_microcredits", 50_000)),
            spike_multiplier=float(body.get("spike_multiplier", 2.5)),
            zombie_gpu_threshold_pct=float(body.get("zombie_gpu_threshold_pct", 2.0)),
            zombie_idle_minutes=float(body.get("zombie_idle_minutes", 30.0)),
            auto_trigger_webhooks=bool(body.get("auto_trigger_webhooks", True)),
        )
        if (
            metrics_registry is not None
            and report["anomaly_count"] > 0
            and hasattr(metrics_registry, "inc_anomalies_detected")
        ):
            metrics_registry.inc_anomalies_detected(report["anomaly_count"])
        return JSONResponse(report)

    return eng
