"""v3.3.0 Multimodal AI Gateway (/v1/audio/transcriptions, /v1/images/generations) & Autonomous Background Reconciler Daemon."""

from __future__ import annotations

import base64
import hashlib
import os
import threading
import time
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.org_teams import authenticate_actor_or_api_key

# Valid 1x1 PNG pixel (67 bytes) for zero-dependency synthetic Flux/SDXL image generation fallback
_TINY_PNG_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="
)


def _cron_field_matches(field: str, value: int) -> bool:
    for part in field.split(","):
        p = part.strip()
        if not p or p == "*":
            return True
        if p.startswith("*/"):
            try:
                step = int(p[2:])
                if step > 0 and value % step == 0:
                    return True
            except ValueError:
                continue
        elif "-" in p:
            lo_s, _, hi_s = p.partition("-")
            try:
                if int(lo_s) <= value <= int(hi_s):
                    return True
            except ValueError:
                continue
        else:
            try:
                if int(p) == value:
                    return True
            except ValueError:
                continue
    return False


def cron_schedule_is_due(schedule: str, dt: datetime) -> bool:
    """Evaluate a standard 5-field cron schedule (min hour dom month dow) against a UTC datetime."""
    parts = schedule.strip().split()
    if len(parts) != 5:
        return False
    cron_dow = (dt.weekday() + 1) % 7  # Sunday=0 .. Saturday=6
    return (
        _cron_field_matches(parts[0], dt.minute)
        and _cron_field_matches(parts[1], dt.hour)
        and _cron_field_matches(parts[2], dt.day)
        and _cron_field_matches(parts[3], dt.month)
        and _cron_field_matches(parts[4], cron_dow)
    )


class BackgroundReconcilerDaemon:
    """Unified autonomous background loop reconciling quota expiry, due GPU CronJobs, and Autopilot ticks."""

    def __init__(self, app, *, interval_seconds: float = 0.0) -> None:
        self._app = app
        self._interval = max(0.0, float(interval_seconds))
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.cycles_total: int = 0
        self.last_run_at: str | None = None
        self.last_duration_ms: float = 0.0
        self.last_actions: dict[str, Any] = {}
        self.last_error: str | None = None

    def start(self) -> None:
        if self._interval <= 0.0 or (self._thread is not None and self._thread.is_alive()):
            return
        self._stop.clear()
        self._thread = threading.Thread(
            target=self._loop, name="gpu-platform-reconciler", daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=2.0)

    def _loop(self) -> None:
        while not self._stop.wait(self._interval):
            try:
                self.run_once()
            except Exception as exc:  # pragma: no cover
                with self._lock:
                    self.last_error = str(exc)

    def run_once(
        self, *, tenant_id: str | None = None, now: datetime | None = None
    ) -> dict[str, Any]:
        t0 = time.perf_counter()
        ref = now if now is not None else datetime.now(UTC)
        actions: dict[str, Any] = {
            "expired_quota_requests": 0,
            "cronjobs_triggered": 0,
            "autopilot_ticked": False,
            "idle_gpus_reaped": 0,
        }
        err: str | None = None
        try:
            # 1) Auto-expire elapsed temporary quota requests
            q_mgr = getattr(self._app.state, "quota_request_manager", None)
            if q_mgr is not None and tenant_id:
                res_exp = q_mgr.expire_elapsed(tenant_id, now=ref)
                actions["expired_quota_requests"] = int(res_exp.get("expired_count", 0))

            # 2) Trigger due GPU CronJobs matching current UTC minute
            c_mgr = getattr(self._app.state, "gpu_cronjob_manager", None)
            if c_mgr is not None and tenant_id:
                triggered = 0
                for cj in c_mgr.list_cronjobs(tenant_id):
                    if cj.get("enabled", True) and cron_schedule_is_due(
                        str(cj.get("schedule", "")), ref
                    ):
                        c_mgr.trigger_cronjob(tenant_id=tenant_id, cronjob_id=str(cj["id"]))
                        triggered += 1
                actions["cronjobs_triggered"] = triggered

            # 3) Run AutopilotController tick if available
            ap = getattr(self._app.state, "autopilot_controller", None)
            if ap is not None and hasattr(ap, "tick"):
                ap.tick()
                actions["autopilot_ticked"] = True

            # 4) Enforce Idle-GPU Auto-Reaper policy if enabled for tenant
            reaper = getattr(self._app.state, "idle_reaper_manager", None)
            cm = getattr(self._app.state, "cluster_monitor_manager", None)
            if reaper is not None and cm is not None and tenant_id:
                r_res = reaper.evaluate_and_reap(
                    tenant_id=tenant_id,
                    cluster_monitor_manager=cm,
                    notification_manager=getattr(
                        self._app.state, "notification_preference_manager", None
                    ),
                    metrics_registry=getattr(self._app.state, "metrics_registry", None),
                )
                if r_res.get("executed"):
                    actions["idle_gpus_reaped"] = int(r_res.get("reaped_count", 0))

            # 5) Optional platform_ext storage retention GC (only deletes when env retention > 0)
            gc_mgr = getattr(self._app.state, "storage_gc_manager", None)
            st_store = getattr(self._app.state, "state_store", None)
            gc_days = int(os.environ.get("GPU_PLATFORM_STORAGE_GC_RETENTION_DAYS", "0") or 0)
            if gc_mgr is not None and st_store is not None and gc_days > 0:
                gc_res = gc_mgr.run_gc(
                    st_store,
                    retention_days=gc_days,
                    dry_run=False,
                    now=ref,
                    metrics_registry=getattr(self._app.state, "metrics_registry", None),
                )
                actions["storage_gc_pruned"] = int(gc_res.get("total_pruned", 0))

            # 6) Autonomous Multi-Cluster Scheduler Dispatch & Paused-Job Auto-Resume (v4.14.0)
            sched_eng = getattr(self._app.state, "scheduler_engine", None)
            if sched_eng is not None and cm is not None and tenant_id:
                dispatched_total = 0
                cids = (
                    cm.list_ingested_cluster_ids(tenant_id)
                    if hasattr(cm, "list_ingested_cluster_ids")
                    else ["in-cluster-local"]
                )
                for cid in cids:
                    waiting = [
                        j
                        for j in sched_eng.list_jobs(tenant_id, cluster_id=cid)
                        if j.get("state") in {"Queued", "PausedByPreemption"}
                    ]
                    if not waiting:
                        continue
                    raw_st = cm.get_raw_state(tenant_id, cluster_id=cid)
                    c_nodes: list[dict[str, Any]] = []
                    for n in list(raw_st.get("nodes") or []):
                        if not bool(n.get("ready", True)) or bool(n.get("cordoned", False)):
                            continue
                        glist = list(n.get("gpus") or [])
                        if glist:
                            free_g = sum(1 for g in glist if not bool(g.get("allocated", False)))
                            c_nodes.append(
                                {"node": n["node"], "total_gpus": len(glist), "free_gpus": free_g}
                            )
                    if c_nodes:
                        d_res = sched_eng.dispatch_tick(
                            tenant_id, cluster_nodes=c_nodes, cluster_id=cid
                        )
                        dispatched_total += len(d_res.get("dispatched") or [])
                actions["scheduler_dispatched"] = dispatched_total

            # 7) Automatic K8s batch/v1 Job Status Back-Sync (v4.30.0 — auto-releases RWO/storage on Job completion)
            k8s_synced = 0
            k8s_completed = 0
            if sched_eng is not None and tenant_id and hasattr(sched_eng, "sync_k8s_job_status"):
                reg = getattr(self._app.state, "cluster_registry", None)
                if reg is not None:
                    for j in sched_eng.list_jobs(tenant_id):
                        if j.get("state") in {
                            "Running",
                            "Queued",
                            "PausedByPreemption",
                        } and isinstance(j.get("k8s_job_ref"), dict):
                            try:
                                sres = sched_eng.sync_k8s_job_status(
                                    str(j["id"]),
                                    tenant_id=tenant_id,
                                    cluster_registry=reg,
                                )
                                k8s_synced += 1
                                if sres.get("transitioned"):
                                    k8s_completed += 1
                            except Exception:
                                pass
            actions["k8s_jobs_synced"] = k8s_synced
            actions["k8s_jobs_completed"] = k8s_completed

            # 8) Automatic TTL-Expired Volume GC (v4.30.0 — safely skips any volume mounted by active jobs)
            vol_mgr = getattr(self._app.state, "volume_manager", None)
            if vol_mgr is not None and tenant_id and hasattr(vol_mgr, "gc_expired_volumes"):
                all_jobs = (
                    sched_eng.list_jobs(tenant_id)
                    if (sched_eng is not None and hasattr(sched_eng, "list_jobs"))
                    else []
                )
                gc_res = vol_mgr.gc_expired_volumes(
                    tenant_id=tenant_id,
                    dry_run=False,
                    delete_k8s_pvc=False,
                    active_jobs=all_jobs,
                    cluster_registry=getattr(self._app.state, "cluster_registry", None),
                    now_dt=ref,
                )
                actions["expired_volumes_cleaned"] = len(gc_res.get("deleted_ids") or [])
                actions["expired_volumes_skipped_in_use"] = len(gc_res.get("skipped_in_use") or [])
        except Exception as exc:
            err = str(exc)

        dur_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        ts = ref.isoformat()
        with self._lock:
            self.cycles_total += 1
            self.last_run_at = ts
            self.last_duration_ms = dur_ms
            self.last_actions = actions
            self.last_error = err

        metrics = getattr(self._app.state, "metrics_registry", None)
        if metrics is not None and hasattr(metrics, "inc_reconciler_cycles"):
            metrics.inc_reconciler_cycles()
        return self.status()

    def status(self) -> dict[str, Any]:
        with self._lock:
            return {
                "enabled": self._interval > 0.0,
                "interval_seconds": self._interval,
                "running": bool(self._thread is not None and self._thread.is_alive()),
                "cycles_total": self.cycles_total,
                "last_run_at": self.last_run_at,
                "last_duration_ms": self.last_duration_ms,
                "last_actions": dict(self.last_actions),
                "last_error": self.last_error,
            }


def register_multimodal_and_reconciler_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    metrics_registry=None,
) -> BackgroundReconcilerDaemon:
    interval_raw = os.environ.get("GPU_PLATFORM_RECONCILER_INTERVAL_S", "0").strip()
    try:
        interval_s = float(interval_raw)
    except ValueError:
        interval_s = 0.0
    daemon = BackgroundReconcilerDaemon(app, interval_seconds=interval_s)
    daemon.start()
    app.state.background_reconciler = daemon

    def _resolve_key_id(auth_header: str | None) -> str | None:
        if not auth_header or not auth_header.startswith("Bearer "):
            return None
        raw = auth_header[7:].strip()
        if not raw.startswith("gp_sk_"):
            return None
        ks = getattr(app.state, "api_key_store", None)
        if ks is None:
            return None
        rec = ks.verify(raw, required_scope="inference:only")
        return str(rec.id) if rec is not None else None

    def _enforce_key_budget(
        tid: str, auth_header: str | None, charge_uc: int
    ) -> JSONResponse | None:
        key_id = _resolve_key_id(auth_header)
        bm = getattr(app.state, "key_budget_manager", None)
        if key_id is None or bm is None:
            return None
        ok, st = bm.check_and_charge(tenant_id=tid, key_id=key_id, charge_microcredits=charge_uc)
        if not ok:
            if metrics_registry is not None and hasattr(metrics_registry, "inc_key_budget_blocks"):
                metrics_registry.inc_key_budget_blocks()
            return JSONResponse(
                {
                    "error": {
                        "code": "KeyBudgetExceeded",
                        "message": f"API key budget exceeded ({st['spent_microcredits']}/{st['budget_limit_microcredits']} uC)",
                    }
                },
                status_code=402,
            )
        return None

    @app.post("/v1/audio/transcriptions", include_in_schema=False)
    async def audio_transcriptions_route(
        request: Request,
        authorization: str | None = Header(default=None),
        x_api_key: str | None = Header(default=None, alias="x-api-key"),
    ):
        """OpenAI Whisper-compatible audio transcription endpoint (/v1/audio/transcriptions)."""
        eff_auth = authorization or (f"Bearer {x_api_key.strip()}" if x_api_key else None)
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            eff_auth,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="inference:only",
        )
        ctype = str(request.headers.get("content-type", "")).lower()
        if "application/json" in ctype:
            body = await request.json()
            model = str(body.get("model", "whisper-large-v3-turbo"))
            language = str(body.get("language", "ko"))
            audio_b64 = str(body.get("audio_base64", ""))
            file_name = str(body.get("file_name", "audio.wav"))
            raw_len = len(base64.b64decode(audio_b64)) if audio_b64 else 16000
        else:
            raw_bytes = await request.body()
            model = "whisper-large-v3-turbo"
            language = "ko"
            file_name = "upload.bin"
            raw_len = max(1, len(raw_bytes))

        duration_s = round(max(1.0, raw_len / 16000.0), 2)
        charge_uc = max(1, int(duration_s * 2))
        blocked = _enforce_key_budget(tid, eff_auth, charge_uc)
        if blocked is not None:
            return blocked

        # v4.0.0 Real Upstream Proxy Bridge (faster-whisper / Whisper server)
        upstream_reg = getattr(app.state, "upstream_proxy_registry", None)
        if upstream_reg is not None:
            proxied, up_resp, up_meta = upstream_reg.forward_json(
                tenant_id=tid,
                channel="whisper",
                payload={
                    "model": model,
                    "language": language,
                    "file_name": file_name,
                    "audio_base64": audio_b64 if "application/json" in ctype else "",
                },
                metrics_registry=metrics_registry,
            )
            if proxied and isinstance(up_resp, dict):
                if metrics_registry is not None and hasattr(
                    metrics_registry, "inc_multimodal_requests"
                ):
                    metrics_registry.inc_multimodal_requests()
                up_resp["upstream_proxy"] = up_meta
                return up_resp

        if metrics_registry is not None and hasattr(metrics_registry, "inc_multimodal_requests"):
            metrics_registry.inc_multimodal_requests()
        audio_hash = hashlib.sha256(f"{file_name}:{raw_len}".encode()).hexdigest()[:12]
        return {
            "id": f"tr_{uuid4().hex[:14]}",
            "model": model,
            "language": language,
            "duration_seconds": duration_s,
            "estimated_microcredits": charge_uc,
            "text": f"[Transcribed by {model} ({language}) from {file_name} #{audio_hash}]",
        }

    @app.post("/v1/images/generations", include_in_schema=False)
    async def image_generations_route(
        request: Request,
        authorization: str | None = Header(default=None),
        x_api_key: str | None = Header(default=None, alias="x-api-key"),
    ):
        """OpenAI Flux/SDXL-compatible image generation endpoint (/v1/images/generations)."""
        eff_auth = authorization or (f"Bearer {x_api_key.strip()}" if x_api_key else None)
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            eff_auth,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="inference:only",
        )
        body = await request.json()
        prompt = str(body.get("prompt", "")).strip()
        if not prompt:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": "prompt is required"}},
                status_code=422,
            )
        model = str(body.get("model", "flux-1-schnell"))
        size = str(body.get("size", "1024x1024"))
        n = max(1, min(4, int(body.get("n", 1))))
        resp_fmt = str(body.get("response_format", "b64_json"))

        charge_uc = n * 25
        blocked = _enforce_key_budget(tid, eff_auth, charge_uc)
        if blocked is not None:
            return blocked

        vault = getattr(app.state, "secrets_vault_manager", None)
        safe_prompt = (
            str(vault.redact_text(tid, prompt)["redacted_text"]) if vault is not None else prompt
        )

        # v4.0.0 Real Upstream Proxy Bridge (Flux / SDXL / ComfyUI server)
        upstream_reg = getattr(app.state, "upstream_proxy_registry", None)
        if upstream_reg is not None:
            proxied, up_resp, up_meta = upstream_reg.forward_json(
                tenant_id=tid,
                channel="image",
                payload={
                    "model": model,
                    "prompt": safe_prompt,
                    "size": size,
                    "n": n,
                    "response_format": resp_fmt,
                },
                metrics_registry=metrics_registry,
            )
            if proxied and isinstance(up_resp, dict):
                if metrics_registry is not None and hasattr(
                    metrics_registry, "inc_multimodal_requests"
                ):
                    metrics_registry.inc_multimodal_requests()
                up_resp["upstream_proxy"] = up_meta
                return up_resp

        items: list[dict[str, Any]] = []
        for idx in range(n):
            if resp_fmt == "url":
                items.append(
                    {
                        "url": f"https://gpu-platform.internal/artifacts/generated/{uuid4().hex[:12]}-{idx}.png",
                        "revised_prompt": safe_prompt,
                    }
                )
            else:
                items.append({"b64_json": _TINY_PNG_B64, "revised_prompt": safe_prompt})

        if metrics_registry is not None and hasattr(metrics_registry, "inc_multimodal_requests"):
            metrics_registry.inc_multimodal_requests()
        return {
            "created": int(time.time()),
            "model": model,
            "size": size,
            "estimated_microcredits": charge_uc,
            "data": items,
        }

    @app.get("/api/v1/reconciler/status", include_in_schema=False)
    def reconciler_status_route(authorization: str | None = Header(default=None)):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return daemon.status()

    @app.post("/api/v1/reconciler/run-once", include_in_schema=False)
    async def reconciler_run_once_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        body = await request.json() if (await request.body()) else {}
        ref_now = datetime.fromisoformat(str(body["now_iso"])) if body.get("now_iso") else None
        return daemon.run_once(tenant_id=tid, now=ref_now)

    return daemon
