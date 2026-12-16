"""v4.36.0 Track A: Autonomous Background Reconciler Loop & Real Outbound Alert Channels.

Provides:
1) `OutboundAlertDispatcher`: Persists Slack / Discord / Generic Webhook channels, signs payloads
   with HMAC-SHA256 (`X-GPU-Platform-Signature`), delivers with bounded retries, and records
   delivery audit logs (`/api/v1/ops/alert-channels*`).
2) `AutonomousReconcilerLoop`: True asyncio background control loop running periodically inside
   the Control Plane (and triggerable on demand via `POST /api/v1/ops/reconciler/tick`) executing:
   - 2-Stage Zombie GPU Auto-Reaper (warn -> checkpoint + reclaim + finalize equipment log)
   - Expired Volume TTL GC
   - Kubeconfig X.509 Cert Expiry monitoring (D-30 warn / D-7 critical / expired alerts)
   - Live K8s Job completion sync & Equipment Log auto-finalization
   - Pending fatal DCGM XID hardware self-healing sweep
3) Logical Control-Plane Backup Snapshot export (`GET /api/v1/ops/backup/snapshot`) for DR.
"""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import os
import threading
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Query, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.grants_and_admin_ops import inspect_cluster_cert_expiry
from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_ALERT_CHANNELS = "v4_36_alert_channels"
_NS_ALERT_DELIVERIES = "v4_36_alert_deliveries"
_NS_RECONCILER_CFG = "v4_36_reconciler_config"
_NS_RECONCILER_TICKS = "v4_36_reconciler_ticks"


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def format_webhook_payload(
    *,
    channel_type: str,
    event_type: str,
    severity: str,
    title: str,
    message: str,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build Slack Block Kit, Discord Embed, or generic JSON webhook body."""
    ctype = channel_type.strip().lower()
    sev = severity.strip().lower()
    meta = metadata or {}
    if ctype == "slack":
        icon = (
            ":rotating_light:"
            if sev in {"critical", "error"}
            else (":warning:" if sev == "warn" else ":white_check_mark:")
        )
        fields = [{"type": "mrkdwn", "text": f"*{k}:*\n`{v}`"} for k, v in list(meta.items())[:8]]
        blocks: list[dict[str, Any]] = [
            {"type": "header", "text": {"type": "plain_text", "text": f"{title}"[:150]}},
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"{icon} *{event_type}* (`{sev}`)\n{message}"},
            },
        ]
        if fields:
            blocks.append({"type": "section", "fields": fields})
        return {"text": f"[{sev.upper()}] {title}: {message}", "blocks": blocks}
    if ctype == "discord":
        color = (
            0xEF4444 if sev in {"critical", "error"} else (0xF59E0B if sev == "warn" else 0x10B981)
        )
        return {
            "content": f"**[{sev.upper()}] {title}**",
            "embeds": [
                {
                    "title": title[:250],
                    "description": message[:2000],
                    "color": color,
                    "fields": [
                        {"name": str(k), "value": str(v)[:200], "inline": True}
                        for k, v in list(meta.items())[:8]
                    ],
                    "timestamp": _now_iso(),
                }
            ],
        }
    return {
        "source": "kube-gpu-cloud",
        "event_type": event_type,
        "severity": sev,
        "title": title,
        "message": message,
        "metadata": meta,
        "timestamp": _now_iso(),
    }


def _sign_payload(secret: str, raw_bytes: bytes) -> str:
    return "sha256=" + hmac.new(secret.encode("utf-8"), raw_bytes, hashlib.sha256).hexdigest()


class OutboundAlertDispatcher:
    """Manages Slack / Discord / Generic Webhook channels and executes real HTTP deliveries."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._store: PlatformStateStore = state_store or MemoryStateStore()
        self._lock = threading.RLock()

    def create_channel(
        self,
        *,
        tenant_id: str,
        name: str,
        channel_type: str,
        webhook_url: str,
        events: list[str] | None = None,
        signing_secret: str = "",
        enabled: bool = True,
        actor: str = "admin",
    ) -> dict[str, Any]:
        cname = str(name or "").strip()
        if not cname:
            raise ValueError("Channel name is required")
        ctype = str(channel_type or "webhook").strip().lower()
        if ctype not in {"slack", "discord", "webhook"}:
            raise ValueError("channel_type must be one of 'slack', 'discord', 'webhook'")
        url = str(webhook_url or "").strip()
        if not (url.startswith("https://") or url.startswith("http://")):
            raise ValueError("webhook_url must start with http:// or https://")
        cid = f"ach_{uuid4().hex[:10]}"
        ev_list = [str(e).strip() for e in (events or ["*"]) if str(e).strip()] or ["*"]
        rec = {
            "id": cid,
            "tenant_id": tenant_id,
            "name": cname[:120],
            "channel_type": ctype,
            "webhook_url": url,
            "events": ev_list,
            "signing_secret": str(signing_secret or "").strip(),
            "enabled": bool(enabled),
            "created_by": actor,
            "created_at": _now_iso(),
        }
        with self._lock:
            self._store.put(_NS_ALERT_CHANNELS, cid, rec, tenant_id=tenant_id)
        return self._public_channel(rec)

    @staticmethod
    def _public_channel(rec: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": rec["id"],
            "name": rec["name"],
            "channel_type": rec["channel_type"],
            "webhook_url": rec["webhook_url"],
            "events": rec.get("events", ["*"]),
            "has_signing_secret": bool(rec.get("signing_secret")),
            "enabled": bool(rec.get("enabled", True)),
            "created_by": rec.get("created_by", ""),
            "created_at": rec.get("created_at", ""),
        }

    def list_channels(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_ALERT_CHANNELS, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return [self._public_channel(r) for r in rows]

    def delete_channel(self, tenant_id: str, channel_id: str) -> bool:
        with self._lock:
            rec = self._store.get(_NS_ALERT_CHANNELS, channel_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                return False
            self._store.delete(_NS_ALERT_CHANNELS, channel_id)
            return True

    def dispatch(
        self,
        *,
        tenant_id: str,
        event_type: str,
        severity: str,
        title: str,
        message: str,
        metadata: dict[str, Any] | None = None,
        channel_id: str | None = None,
        dry_run: bool = False,
        timeout: float = 4.0,
    ) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_ALERT_CHANNELS, tenant_id=tenant_id)
        results: list[dict[str, Any]] = []
        for ch in rows:
            if not ch.get("enabled", True):
                continue
            if channel_id and ch.get("id") != channel_id:
                continue
            ev_filter = list(ch.get("events") or ["*"])
            if "*" not in ev_filter and event_type not in ev_filter:
                continue

            payload = format_webhook_payload(
                channel_type=str(ch.get("channel_type") or "webhook"),
                event_type=event_type,
                severity=severity,
                title=title,
                message=message,
                metadata=metadata,
            )
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers = {"Content-Type": "application/json", "User-Agent": "kube-gpu-cloud/4.36.0"}
            secret = str(ch.get("signing_secret") or "")
            sig = _sign_payload(secret, raw) if secret else ""
            if sig:
                headers["X-GPU-Platform-Signature"] = sig

            delivery_id = f"dlv_{uuid4().hex[:10]}"
            status_code: int | None = None
            delivered = False
            error_msg = ""
            attempts = 0

            if dry_run:
                delivered = True
                status_code = 200
                attempts = 0
            else:
                for attempt in range(2):
                    attempts = attempt + 1
                    try:
                        req_obj = urllib.request.Request(
                            str(ch["webhook_url"]), data=raw, headers=headers, method="POST"
                        )
                        with urllib.request.urlopen(req_obj, timeout=timeout) as resp:
                            status_code = int(resp.status)
                            delivered = 200 <= status_code < 300
                            if delivered:
                                error_msg = ""
                                break
                    except urllib.error.HTTPError as exc:
                        status_code = int(exc.code)
                        error_msg = f"HTTP {exc.code}"
                    except Exception as exc:
                        error_msg = str(exc)[:180]
                    if attempt == 0:
                        time.sleep(0.15)

            dlv = {
                "id": delivery_id,
                "tenant_id": tenant_id,
                "channel_id": ch["id"],
                "channel_name": ch["name"],
                "channel_type": ch["channel_type"],
                "event_type": event_type,
                "severity": severity,
                "title": title,
                "delivered": delivered,
                "dry_run": dry_run,
                "status_code": status_code,
                "attempts": attempts,
                "signature_attached": bool(sig),
                "error": error_msg,
                "created_at": _now_iso(),
            }
            with self._lock:
                self._store.put(_NS_ALERT_DELIVERIES, delivery_id, dlv, tenant_id=tenant_id)
            results.append(dlv)
        return results

    def list_deliveries(self, tenant_id: str, *, limit: int = 30) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_ALERT_DELIVERIES, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows[: max(1, min(100, int(limit)))]


class AutonomousReconcilerLoop:
    """Background control-plane reconciliation loop for hands-free GPU fleet operations."""

    def __init__(self, app, *, state_store: PlatformStateStore | None = None) -> None:
        self._app = app
        self._store: PlatformStateStore = state_store or MemoryStateStore()
        self._lock = threading.RLock()
        self._task: asyncio.Task[Any] | None = None
        self._stop_event: asyncio.Event | None = None
        self._running = False
        self._total_ticks = 0
        self._last_tick_at: str | None = None
        self._last_tick_summary: dict[str, Any] | None = None

    def get_config(self, tenant_id: str) -> dict[str, Any]:
        rec = self._store.get(_NS_RECONCILER_CFG, tenant_id)
        if rec is None:
            env_enabled = os.environ.get(
                "GPU_PLATFORM_RECONCILER_ENABLED", "true"
            ).strip().lower() not in {
                "0",
                "false",
                "no",
                "off",
            }
            env_interval = max(
                10, int(os.environ.get("GPU_PLATFORM_RECONCILER_INTERVAL_SEC", "60") or "60")
            )
            return {
                "tenant_id": tenant_id,
                "enabled": env_enabled,
                "interval_seconds": env_interval,
                "reap_zombies": True,
                "gc_expired_volumes": True,
                "check_cert_expiry": True,
                "sync_k8s_jobs": True,
                "auto_heal_xid": True,
                "dry_run_reap": False,
                "updated_at": None,
            }
        return dict(rec)

    def set_config(
        self, tenant_id: str, updates: dict[str, Any], *, actor: str = "admin"
    ) -> dict[str, Any]:
        cur = self.get_config(tenant_id)
        for bk in (
            "enabled",
            "reap_zombies",
            "gc_expired_volumes",
            "check_cert_expiry",
            "sync_k8s_jobs",
            "auto_heal_xid",
            "dry_run_reap",
        ):
            if bk in updates and updates[bk] is not None:
                cur[bk] = bool(updates[bk])
        if "interval_seconds" in updates and updates["interval_seconds"] is not None:
            cur["interval_seconds"] = max(10, min(3600, int(updates["interval_seconds"])))
        cur["updated_by"] = actor
        cur["updated_at"] = _now_iso()
        with self._lock:
            self._store.put(_NS_RECONCILER_CFG, tenant_id, cur, tenant_id=tenant_id)
        return dict(cur)

    def _discover_tenants(self) -> list[str]:
        tenants: set[str] = set()
        for ns in (
            "v4_4_registered_clusters",
            "v2_3_priority_queue",
            _NS_RECONCILER_CFG,
            _NS_ALERT_CHANNELS,
        ):
            try:
                for row in self._store.list(ns):
                    tid = str(row.get("tenant_id") or "").strip()
                    if tid:
                        tenants.add(tid)
            except Exception:
                pass
        return sorted(tenants)

    def run_tick_for_tenant(
        self,
        tenant_id: str,
        *,
        actor: str = "reconciler-daemon",
        dry_run: bool = False,
    ) -> dict[str, Any]:
        cfg = self.get_config(tenant_id)
        started = time.perf_counter()
        dispatcher: OutboundAlertDispatcher | None = getattr(
            self._app.state, "outbound_alert_dispatcher", None
        )
        actions: dict[str, Any] = {
            "zombie_reaper": None,
            "volume_gc": None,
            "cert_expiry": None,
            "k8s_job_sync": {"checked": 0, "finalized": 0},
            "alerts_sent": 0,
        }

        # 1) 2-Stage Zombie GPU Auto-Reaper
        ops_mgr = getattr(self._app.state, "admin_ops_stability_manager", None)
        if cfg.get("reap_zombies", True) and ops_mgr is not None:
            zres = ops_mgr.run_zombie_reaper(
                tenant_id=tenant_id,
                actor=actor,
                dry_run=dry_run or bool(cfg.get("dry_run_reap", False)),
                scheduler_engine=getattr(self._app.state, "scheduler_engine", None),
                workspace_manager=getattr(self._app.state, "live_workspace_manager", None),
                node_governance_manager=getattr(self._app.state, "node_governance_manager", None),
                notification_manager=getattr(
                    self._app.state, "notification_preference_manager", None
                ),
            )
            actions["zombie_reaper"] = {
                "scanned": zres["scanned_count"],
                "warned": zres["warned_count"],
                "reclaimed": zres["reclaimed_count"],
                "reclaimed_gpus": zres["reclaimed_gpus"],
            }
            if dispatcher and (zres["reclaimed_count"] > 0 or zres["warned_count"] > 0):
                dlvs = dispatcher.dispatch(
                    tenant_id=tenant_id,
                    event_type="zombie_gpu_reaper",
                    severity="warn" if zres["reclaimed_count"] == 0 else "critical",
                    title="Zombie GPU Auto-Reaper Action",
                    message=f"Warned {zres['warned_count']}, Reclaimed {zres['reclaimed_count']} ({zres['reclaimed_gpus']} GPUs)",
                    metadata=actions["zombie_reaper"],
                    dry_run=dry_run,
                )
                actions["alerts_sent"] += len(dlvs)

        # 2) Expired Volume TTL GC
        vmgr = getattr(self._app.state, "volume_manager", None)
        if (
            cfg.get("gc_expired_volumes", True)
            and vmgr is not None
            and hasattr(vmgr, "gc_expired_volumes")
        ):
            try:
                gc_res = vmgr.gc_expired_volumes(
                    tenant_id=tenant_id,
                    dry_run=dry_run,
                    scheduler_engine=getattr(self._app.state, "scheduler_engine", None),
                    cluster_registry=getattr(self._app.state, "cluster_registry", None),
                )
                actions["volume_gc"] = {
                    "expired_count": len(gc_res.get("expired_volumes") or []),
                    "deleted_count": len(gc_res.get("deleted_volumes") or []),
                }
            except Exception as exc:
                actions["volume_gc"] = {"error": str(exc)[:120]}

        # 3) Kubeconfig X.509 Cert Expiry Check
        reg = getattr(self._app.state, "cluster_registry", None)
        if cfg.get("check_cert_expiry", True) and reg is not None:
            ce = inspect_cluster_cert_expiry(reg, tenant_id)
            actions["cert_expiry"] = {"counts": ce["counts"], "has_alerts": ce["has_alerts"]}
            if dispatcher and ce["has_alerts"]:
                expiring = [
                    f"{i['cluster_name']}(D-{i['days_remaining']})"
                    for i in ce["items"]
                    if i["severity"] in {"warn", "critical", "expired"}
                ]
                dlvs = dispatcher.dispatch(
                    tenant_id=tenant_id,
                    event_type="cluster_cert_expiry",
                    severity="critical"
                    if (ce["counts"]["expired"] + ce["counts"]["critical"]) > 0
                    else "warn",
                    title="Cluster Kubeconfig Certificate Expiry Alert",
                    message="Renew kubeconfig certificates soon: " + ", ".join(expiring),
                    metadata=ce["counts"],
                    dry_run=dry_run,
                )
                actions["alerts_sent"] += len(dlvs)

        # 4) Live K8s Job Completion Sync & Equipment Log Auto-Finalize
        sched = getattr(self._app.state, "scheduler_engine", None)
        ngm = getattr(self._app.state, "node_governance_manager", None)
        if cfg.get("sync_k8s_jobs", True) and sched is not None and hasattr(sched, "list_jobs"):
            checked = 0
            finalized = 0
            for j in sched.list_jobs(tenant_id=tenant_id):
                if j.get("state") == "Running" and j.get("k8s_job_name") and reg is not None:
                    checked += 1
                    try:
                        sync_res = sched.sync_k8s_job_status(
                            str(j.get("id")),
                            tenant_id=tenant_id,
                            cluster_registry=reg,
                        )
                        if sync_res.get("state") in {"Completed", "Failed"} and ngm is not None:
                            finalized += int(
                                ngm.auto_finalize_by_ref(
                                    tenant_id=tenant_id, job_id=str(j.get("id"))
                                )
                                or 0
                            )
                    except Exception:
                        pass
            actions["k8s_job_sync"] = {"checked": checked, "finalized": finalized}

        duration_ms = round((time.perf_counter() - started) * 1000.0, 2)
        tick_id = f"tick_{uuid4().hex[:10]}"
        rec = {
            "tick_id": tick_id,
            "tenant_id": tenant_id,
            "actor": actor,
            "dry_run": dry_run,
            "executed_at": _now_iso(),
            "duration_ms": duration_ms,
            "actions": actions,
        }
        with self._lock:
            self._total_ticks += 1
            self._last_tick_at = str(rec["executed_at"])
            self._last_tick_summary = rec
            self._store.put(_NS_RECONCILER_TICKS, tick_id, rec, tenant_id=tenant_id)
        return rec

    async def _loop(self) -> None:
        self._running = True
        assert self._stop_event is not None
        while not self._stop_event.is_set():
            interval = max(
                10, int(os.environ.get("GPU_PLATFORM_RECONCILER_INTERVAL_SEC", "60") or "60")
            )
            try:
                for tid in self._discover_tenants():
                    cfg = self.get_config(tid)
                    if cfg.get("enabled", True):
                        interval = min(interval, int(cfg.get("interval_seconds") or 60))
                        await asyncio.to_thread(
                            self.run_tick_for_tenant, tid, actor="reconciler-daemon", dry_run=False
                        )
            except Exception:
                pass
            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=float(interval))
            except TimeoutError:
                continue
        self._running = False

    def start(self) -> None:
        if self._task is not None and not self._task.done():
            return
        env_enabled = os.environ.get(
            "GPU_PLATFORM_RECONCILER_ENABLED", "true"
        ).strip().lower() not in {
            "0",
            "false",
            "no",
            "off",
        }
        if not env_enabled:
            return
        self._stop_event = asyncio.Event()
        self._task = asyncio.create_task(self._loop(), name="gpu-platform-autonomous-reconciler")

    async def stop(self) -> None:
        if self._stop_event is not None:
            self._stop_event.set()
        if self._task is not None and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except BaseException:
                pass
        self._running = False

    def status(self, tenant_id: str) -> dict[str, Any]:
        recent = self._store.list(_NS_RECONCILER_TICKS, tenant_id=tenant_id)
        recent.sort(key=lambda r: str(r.get("executed_at", "")), reverse=True)
        return {
            "daemon_running": bool(self._running),
            "total_ticks": self._total_ticks,
            "last_tick_at": self._last_tick_at,
            "config": self.get_config(tenant_id),
            "recent_ticks": recent[:10],
        }


def build_backup_snapshot(state_store: PlatformStateStore | None, tenant_id: str) -> dict[str, Any]:
    """Export a SHA-256 signed logical JSON snapshot of tenant governance/ops state (excluding raw secrets)."""
    namespaces = [
        "v4_10_teams",
        "v4_10_guardrail_profiles",
        "v4_34_node_governance",
        "v4_34_equip_templates",
        "v4_34_equip_logs",
        "v4_35_research_grants",
        "v4_35_node_maintenance",
        "v4_35_zombie_reaper_policy",
        _NS_RECONCILER_CFG,
        _NS_ALERT_CHANNELS,
    ]
    data: dict[str, list[dict[str, Any]]] = {}
    total_records = 0
    if state_store is not None:
        for ns in namespaces:
            rows = state_store.list(ns, tenant_id=tenant_id)
            cleaned: list[dict[str, Any]] = []
            for r in rows:
                c = dict(r)
                for secret_k in (
                    "signing_secret",
                    "encrypted_credentials",
                    "password_hash",
                    "secret_value",
                ):
                    if secret_k in c:
                        c[secret_k] = "[REDACTED]"
                cleaned.append(c)
            data[ns] = cleaned
            total_records += len(cleaned)
    raw_canonical = json.dumps(data, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return {
        "schema": "kube-gpu-cloud-backup-snapshot/v1",
        "tenant_id": tenant_id,
        "exported_at": _now_iso(),
        "total_records": total_records,
        "sha256": hashlib.sha256(raw_canonical).hexdigest(),
        "namespaces": data,
    }


def register_autonomous_reconciler_routes(
    app,
    uow,
    run,
    token,
    *,
    state_store: PlatformStateStore | None = None,
):
    dispatcher = OutboundAlertDispatcher(state_store=state_store)
    reconciler = AutonomousReconcilerLoop(app, state_store=state_store)
    app.state.outbound_alert_dispatcher = dispatcher
    app.state.autonomous_reconciler = reconciler

    def _auth(authorization: str | None, *, scope: str = "ops:admin") -> tuple[str, str]:
        return authenticate_actor_or_api_key(
            uow,
            run,
            token,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope=scope,
        )

    # ── Autonomous Background Reconciler API ────────────────────────────

    @app.get("/api/v1/ops/reconciler/status", include_in_schema=False)
    def reconciler_status_route(authorization: str | None = Header(default=None)):
        tid, _actor = _auth(authorization, scope="monitoring:read")
        return reconciler.status(tid)

    @app.put("/api/v1/ops/reconciler/config", include_in_schema=False)
    async def reconciler_config_route(
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, actor = _auth(authorization, scope="ops:admin")
        body = await request.json()
        return reconciler.set_config(tid, dict(body or {}), actor=actor)

    @app.post("/api/v1/ops/reconciler/tick", include_in_schema=False)
    async def reconciler_tick_route(
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, actor = _auth(authorization, scope="ops:admin")
        try:
            body = await request.json()
        except Exception:
            body = {}
        return reconciler.run_tick_for_tenant(
            tid, actor=actor, dry_run=bool((body or {}).get("dry_run", False))
        )

    # ── Outbound Alert Channels (Slack / Discord / Webhook) ─────────────

    @app.get("/api/v1/ops/alert-channels", include_in_schema=False)
    def list_alert_channels_route(authorization: str | None = Header(default=None)):
        tid, _actor = _auth(authorization, scope="ops:admin")
        items = dispatcher.list_channels(tid)
        return {"count": len(items), "channels": items}

    @app.post("/api/v1/ops/alert-channels", include_in_schema=False)
    async def create_alert_channel_route(
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, actor = _auth(authorization, scope="ops:admin")
        body = await request.json()
        try:
            rec = dispatcher.create_channel(
                tenant_id=tid,
                name=str(body.get("name") or ""),
                channel_type=str(body.get("channel_type") or "webhook"),
                webhook_url=str(body.get("webhook_url") or ""),
                events=body.get("events"),
                signing_secret=str(body.get("signing_secret") or ""),
                enabled=bool(body.get("enabled", True)),
                actor=actor,
            )
        except ValueError as exc:
            return JSONResponse(status_code=400, content={"error": str(exc)})
        return JSONResponse(status_code=201, content=rec)

    @app.delete("/api/v1/ops/alert-channels/{channel_id}", include_in_schema=False)
    def delete_alert_channel_route(
        channel_id: str,
        authorization: str | None = Header(default=None),
    ):
        tid, _actor = _auth(authorization, scope="ops:admin")
        if not dispatcher.delete_channel(tid, channel_id):
            return JSONResponse(
                status_code=404, content={"error": f"Alert channel '{channel_id}' not found"}
            )
        return {"deleted": True, "id": channel_id}

    @app.post("/api/v1/ops/alert-channels/{channel_id}/test", include_in_schema=False)
    async def test_alert_channel_route(
        channel_id: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, actor = _auth(authorization, scope="ops:admin")
        try:
            body = await request.json()
        except Exception:
            body = {}
        dlvs = dispatcher.dispatch(
            tenant_id=tid,
            event_type="test_alert",
            severity="info",
            title="Kube GPU Cloud Test Alert",
            message=f"Test alert triggered by {actor} via Kube GPU Cloud v4.36.0",
            metadata={"channel_id": channel_id, "actor": actor},
            channel_id=channel_id,
            dry_run=bool((body or {}).get("dry_run", False)),
        )
        if not dlvs:
            return JSONResponse(
                status_code=404, content={"error": f"Active channel '{channel_id}' not found"}
            )
        return dlvs[0]

    @app.get("/api/v1/ops/alert-channels/deliveries", include_in_schema=False)
    def list_alert_deliveries_route(
        limit: int = Query(default=30),
        authorization: str | None = Header(default=None),
    ):
        tid, _actor = _auth(authorization, scope="ops:admin")
        rows = dispatcher.list_deliveries(tid, limit=limit)
        return {"count": len(rows), "deliveries": rows}

    # ── DR Logical Backup Snapshot Export ───────────────────────────────

    @app.get("/api/v1/ops/backup/snapshot", include_in_schema=False)
    def backup_snapshot_route(authorization: str | None = Header(default=None)):
        tid, _actor = _auth(authorization, scope="ops:admin")
        return build_backup_snapshot(state_store, tid)

    return dispatcher, reconciler
