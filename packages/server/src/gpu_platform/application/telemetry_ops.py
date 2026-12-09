"""v3.5.0 Autonomous Telemetry Ops: Live NOC SSE Stream, Idle-GPU Auto-Reaper, Team Monthly Budget Caps & Daily Cluster Digest."""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Query, Request
from fastapi.responses import JSONResponse, StreamingResponse

from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_REAPER_POLICY = "v3_5_idle_reaper_policy"
_NS_REAPER_HISTORY = "v3_5_idle_reaper_history"
_NS_TEAM_BUDGET_CAPS = "v3_5_team_budget_caps"


class IdleGpuReaperManager:
    """Policy-driven Idle-GPU Auto-Reaper (warn -> checkpoint/reap) backed by PlatformStateStore."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def _default_policy(self, tenant_id: str) -> dict[str, Any]:
        return {
            "tenant_id": tenant_id,
            "enabled": False,
            "warn_idle_minutes": 30.0,
            "reap_idle_minutes": 60.0,
            "max_sm_util_pct": 5.0,
            "dry_run": True,
            "exempt_teams": [],
            "exempt_pods": [],
            "updated_at": None,
        }

    def get_policy(self, tenant_id: str) -> dict[str, Any]:
        saved = self._store.get(_NS_REAPER_POLICY, tenant_id)
        return saved if saved is not None else self._default_policy(tenant_id)

    def set_policy(
        self,
        *,
        tenant_id: str,
        enabled: bool,
        warn_idle_minutes: float = 30.0,
        reap_idle_minutes: float = 60.0,
        max_sm_util_pct: float = 5.0,
        dry_run: bool = True,
        exempt_teams: list[str] | None = None,
        exempt_pods: list[str] | None = None,
    ) -> dict[str, Any]:
        warn_m = max(1.0, float(warn_idle_minutes))
        reap_m = max(warn_m, float(reap_idle_minutes))
        rec = {
            "tenant_id": tenant_id,
            "enabled": bool(enabled),
            "warn_idle_minutes": round(warn_m, 1),
            "reap_idle_minutes": round(reap_m, 1),
            "max_sm_util_pct": round(max(0.0, min(100.0, float(max_sm_util_pct))), 1),
            "dry_run": bool(dry_run),
            "exempt_teams": [str(t).strip() for t in (exempt_teams or []) if str(t).strip()],
            "exempt_pods": [str(p).strip() for p in (exempt_pods or []) if str(p).strip()],
            "updated_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_REAPER_POLICY, tenant_id, rec, tenant_id=tenant_id)
        return rec

    def evaluate_and_reap(
        self,
        *,
        tenant_id: str,
        cluster_monitor_manager,
        override_dry_run: bool | None = None,
        force: bool = False,
        notification_manager=None,
        metrics_registry=None,
    ) -> dict[str, Any]:
        policy = self.get_policy(tenant_id)
        effective_dry_run = (
            bool(override_dry_run) if override_dry_run is not None else bool(policy["dry_run"])
        )
        now_iso = datetime.now(UTC).isoformat()

        if not policy.get("enabled") and not force:
            return {
                "executed": False,
                "reason": "Idle-GPU Auto-Reaper policy is disabled (set enabled=true or pass force=true).",
                "dry_run": effective_dry_run,
                "warned": [],
                "reaped": [],
                "estimated_reclaimed_microcredits_per_hr": 0,
                "evaluated_at": now_iso,
            }

        exempt_teams = set(policy.get("exempt_teams") or [])
        exempt_pods = set(policy.get("exempt_pods") or [])
        warn_m = float(policy.get("warn_idle_minutes", 30.0))
        reap_m = float(policy.get("reap_idle_minutes", 60.0))
        max_sm = float(policy.get("max_sm_util_pct", 5.0))

        radar = cluster_monitor_manager.idle_gpu_radar(
            tenant_id, max_sm_util_pct=max_sm, min_idle_minutes=warn_m
        )
        warned: list[dict[str, Any]] = []
        reaped: list[dict[str, Any]] = []
        reclaimed_uc_hr = 0

        for item in radar.get("items") or []:
            if item.get("team") in exempt_teams or item.get("pod_name") in exempt_pods:
                continue
            idle_min = float(item.get("idle_minutes", 0.0))
            rate = int(item.get("estimated_waste_microcredits_per_hr", 0))
            if idle_min >= reap_m:
                act = {
                    "action": "dry_run_reap" if effective_dry_run else "checkpoint_and_reap",
                    "node": item["node"],
                    "gpu_index": item["gpu_index"],
                    "pod_name": item.get("pod_name", ""),
                    "team": item.get("team", "unassigned"),
                    "owner": item.get("owner", "unknown"),
                    "idle_minutes": idle_min,
                    "sm_util_pct": item["sm_util_pct"],
                    "estimated_saved_microcredits_per_hr": rate,
                }
                reaped.append(act)
                reclaimed_uc_hr += rate
                if notification_manager is not None and hasattr(
                    notification_manager, "dispatch_event"
                ):
                    notification_manager.dispatch_event(
                        tenant_id=tenant_id,
                        event_type="job.failed",
                        message=(
                            f"[IDLE-REAPER/{act['action']}] Pod '{act['pod_name']}' on "
                            f"{act['node']}/gpu-{act['gpu_index']} idle {idle_min}m (SM={act['sm_util_pct']}%)"
                        ),
                    )
            else:
                warned.append(
                    {
                        "action": "idle_warning",
                        "node": item["node"],
                        "gpu_index": item["gpu_index"],
                        "pod_name": item.get("pod_name", ""),
                        "team": item.get("team", "unassigned"),
                        "idle_minutes": idle_min,
                        "reap_in_minutes": round(max(0.0, reap_m - idle_min), 1),
                    }
                )

        if (
            not effective_dry_run
            and reaped
            and metrics_registry is not None
            and hasattr(metrics_registry, "inc_idle_gpus_reaped")
        ):
            metrics_registry.inc_idle_gpus_reaped(len(reaped))

        run_id = f"reap_{uuid4().hex[:12]}"
        run_record = {
            "id": run_id,
            "tenant_id": tenant_id,
            "executed": True,
            "dry_run": effective_dry_run,
            "warned_count": len(warned),
            "reaped_count": len(reaped),
            "warned": warned,
            "reaped": reaped,
            "estimated_reclaimed_microcredits_per_hr": reclaimed_uc_hr,
            "evaluated_at": now_iso,
        }
        with self._lock:
            self._store.put(_NS_REAPER_HISTORY, run_id, run_record, tenant_id=tenant_id)
        return run_record

    def list_history(self, tenant_id: str, *, limit: int = 25) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_REAPER_HISTORY, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("evaluated_at", "")), reverse=True)
        return rows[: max(1, min(100, int(limit)))]


class TeamBudgetCapManager:
    """Team/Project monthly hard budget caps (warn -> block or downgrade_to_spot)."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def _key(self, tenant_id: str, team_id: str) -> str:
        return f"{tenant_id}::{team_id}"

    def set_cap(
        self,
        *,
        tenant_id: str,
        team_id: str,
        monthly_limit_microcredits: int,
        warn_pct: float = 80.0,
        action_on_exceed: str = "block",
    ) -> dict[str, Any]:
        team = team_id.strip()
        if not team:
            raise ValueError("team_id is required")
        limit_uc = int(monthly_limit_microcredits)
        if limit_uc <= 0:
            raise ValueError("monthly_limit_microcredits must be > 0")
        action = action_on_exceed.strip().lower()
        if action not in {"block", "downgrade_to_spot"}:
            raise ValueError("action_on_exceed must be 'block' or 'downgrade_to_spot'")
        warn = round(max(1.0, min(99.0, float(warn_pct))), 1)

        with self._lock:
            existing = self._store.get(_NS_TEAM_BUDGET_CAPS, self._key(tenant_id, team))
            spent = int(existing.get("spent_microcredits", 0)) if existing else 0
            rec = {
                "tenant_id": tenant_id,
                "team_id": team,
                "monthly_limit_microcredits": limit_uc,
                "spent_microcredits": spent,
                "warn_pct": warn,
                "action_on_exceed": action,
                "updated_at": datetime.now(UTC).isoformat(),
            }
            self._store.put(
                _NS_TEAM_BUDGET_CAPS, self._key(tenant_id, team), rec, tenant_id=tenant_id
            )
            return self._decorate(rec)

    def _decorate(self, rec: dict[str, Any]) -> dict[str, Any]:
        limit_uc = max(1, int(rec["monthly_limit_microcredits"]))
        spent = max(0, int(rec.get("spent_microcredits", 0)))
        util_pct = round((spent / limit_uc) * 100.0, 2)
        if spent >= limit_uc:
            status = "Exceeded"
        elif util_pct >= float(rec.get("warn_pct", 80.0)):
            status = "Warning"
        else:
            status = "Healthy"
        return {
            **rec,
            "remaining_microcredits": max(0, limit_uc - spent),
            "utilization_pct": util_pct,
            "status": status,
        }

    def record_spend(
        self, *, tenant_id: str, team_id: str, amount_microcredits: int
    ) -> dict[str, Any]:
        delta = max(0, int(amount_microcredits))
        with self._lock:
            rec = self._store.get(_NS_TEAM_BUDGET_CAPS, self._key(tenant_id, team_id.strip()))
            if rec is None or rec.get("tenant_id") != tenant_id:
                raise KeyError(f"Team budget cap for '{team_id}' not found")
            rec["spent_microcredits"] = int(rec.get("spent_microcredits", 0)) + delta
            rec["updated_at"] = datetime.now(UTC).isoformat()
            self._store.put(
                _NS_TEAM_BUDGET_CAPS,
                self._key(tenant_id, team_id.strip()),
                rec,
                tenant_id=tenant_id,
            )
            return self._decorate(rec)

    def list_caps(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_TEAM_BUDGET_CAPS, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("team_id", "")))
        return [self._decorate(r) for r in rows]

    def evaluate_submission(
        self,
        *,
        tenant_id: str,
        team_id: str,
        estimated_cost_microcredits: int = 0,
        metrics_registry=None,
    ) -> dict[str, Any]:
        rec = self._store.get(_NS_TEAM_BUDGET_CAPS, self._key(tenant_id, team_id.strip()))
        if rec is None or rec.get("tenant_id") != tenant_id:
            return {
                "team_id": team_id,
                "cap_configured": False,
                "allowed": True,
                "status": "Uncapped",
                "recommended_action": "allow",
                "effective_tier": "standard",
            }
        dec = self._decorate(rec)
        projected = int(dec["spent_microcredits"]) + max(0, int(estimated_cost_microcredits))
        limit_uc = int(dec["monthly_limit_microcredits"])
        proj_pct = round((projected / max(1, limit_uc)) * 100.0, 2)
        exceeded = projected > limit_uc

        if exceeded and dec["action_on_exceed"] == "block":
            if metrics_registry is not None and hasattr(metrics_registry, "inc_team_budget_blocks"):
                metrics_registry.inc_team_budget_blocks()
            return {
                "team_id": team_id,
                "cap_configured": True,
                "allowed": False,
                "status": "Exceeded",
                "recommended_action": "block",
                "effective_tier": "blocked",
                "projected_microcredits": projected,
                "monthly_limit_microcredits": limit_uc,
                "projected_utilization_pct": proj_pct,
            }
        if exceeded and dec["action_on_exceed"] == "downgrade_to_spot":
            return {
                "team_id": team_id,
                "cap_configured": True,
                "allowed": True,
                "status": "ExceededDowngraded",
                "recommended_action": "downgrade_to_spot",
                "effective_tier": "spot-backfill",
                "projected_microcredits": projected,
                "monthly_limit_microcredits": limit_uc,
                "projected_utilization_pct": proj_pct,
            }
        return {
            "team_id": team_id,
            "cap_configured": True,
            "allowed": True,
            "status": "Warning" if proj_pct >= float(dec["warn_pct"]) else "Healthy",
            "recommended_action": "warn" if proj_pct >= float(dec["warn_pct"]) else "allow",
            "effective_tier": "standard",
            "projected_microcredits": projected,
            "monthly_limit_microcredits": limit_uc,
            "projected_utilization_pct": proj_pct,
        }


def build_daily_cluster_digest(
    *,
    tenant_id: str,
    cluster_monitor_manager,
    reaper_manager: IdleGpuReaperManager,
    budget_cap_manager: TeamBudgetCapManager,
    dispatch: bool = False,
    notification_manager=None,
) -> dict[str, Any]:
    """Assemble executive/ops daily cluster digest (JSON + Markdown/Slack text)."""
    now_iso = datetime.now(UTC).isoformat()
    ov = cluster_monitor_manager.overview(tenant_id)
    radar = cluster_monitor_manager.idle_gpu_radar(tenant_id)
    alerts = cluster_monitor_manager.list_alerts(tenant_id, status="Active")
    caps = budget_cap_manager.list_caps(tenant_id)
    reap_hist = reaper_manager.list_history(tenant_id, limit=5)

    top_idle = list(radar.get("items") or [])[:3]
    at_risk_teams = [c for c in caps if c["status"] in {"Warning", "Exceeded"}]

    md_lines = [
        f"## Daily GPU Cluster Ops Digest ({now_iso[:10]})",
        f"- **Nodes**: {ov['ready_nodes']}/{ov['total_nodes']} Ready (Cordoned: {ov['cordoned_nodes']})",
        f"- **GPUs**: {ov['allocated_gpus']}/{ov['total_gpus']} Allocated | Avg SM: {ov['avg_sm_util_pct']}% | Power: {ov['total_power_kw']} kW",
        f"- **Idle-GPU Waste**: {radar['idle_gpu_count']} zombie GPUs (~{radar['estimated_total_waste_microcredits_per_hr']} µC/hr)",
        f"- **Active Alerts**: {len(alerts)} | **Budget Caps At Risk**: {len(at_risk_teams)}/{len(caps)}",
    ]
    if top_idle:
        md_lines.append("### Top Idle Zombie GPUs")
        for g in top_idle:
            md_lines.append(
                f"  - `{g['node']}/gpu-{g['gpu_index']}` ({g['pod_name'] or 'unknown'}, team={g['team']}): "
                f"SM {g['sm_util_pct']}%, idle {g['idle_minutes']}m (~{g['estimated_waste_microcredits_per_hr']} µC/hr)"
            )
    if at_risk_teams:
        md_lines.append("### Team Monthly Budget Alerts")
        for c in at_risk_teams:
            md_lines.append(
                f"  - `{c['team_id']}`: {c['utilization_pct']}% ({c['spent_microcredits']}/{c['monthly_limit_microcredits']} µC, status={c['status']})"
            )

    markdown = "\n".join(md_lines)
    dispatched = False
    if (
        dispatch
        and notification_manager is not None
        and hasattr(notification_manager, "dispatch_event")
    ):
        notification_manager.dispatch_event(
            tenant_id=tenant_id, event_type="job.completed", message=markdown
        )
        dispatched = True

    return {
        "generated_at": now_iso,
        "overview": ov,
        "idle_waste_summary": {
            "idle_gpu_count": radar["idle_gpu_count"],
            "estimated_total_waste_microcredits_per_hr": radar[
                "estimated_total_waste_microcredits_per_hr"
            ],
            "top_idle": top_idle,
        },
        "active_alerts_count": len(alerts),
        "team_budget_caps_total": len(caps),
        "team_budget_caps_at_risk": at_risk_teams,
        "recent_reap_runs": len(reap_hist),
        "dispatched": dispatched,
        "markdown": markdown,
    }


def register_telemetry_ops_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    state_store: PlatformStateStore | None = None,
    metrics_registry=None,
) -> tuple[IdleGpuReaperManager, TeamBudgetCapManager]:
    reaper_mgr = IdleGpuReaperManager(state_store=state_store)
    budget_mgr = TeamBudgetCapManager(state_store=state_store)
    app.state.idle_reaper_manager = reaper_mgr
    app.state.team_budget_cap_manager = budget_mgr

    @app.get("/api/v1/cluster-monitor/stream", include_in_schema=False)
    def cluster_monitor_sse_stream_route(
        interval_s: float = Query(default=2.0, ge=0.1, le=30.0),
        max_events: int = Query(default=10, ge=1, le=200),
        authorization: str | None = Header(default=None),
    ):
        """Authenticated Server-Sent Events live stream of cluster monitor overview, idle radar & alerts."""
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        cm = getattr(app.state, "cluster_monitor_manager", None)

        def _gen() -> Iterator[str]:
            for idx in range(max_events):
                payload = {
                    "seq": idx + 1,
                    "timestamp": datetime.now(UTC).isoformat(),
                    "overview": cm.overview(tid) if cm is not None else {},
                    "idle_radar": cm.idle_gpu_radar(tid)
                    if cm is not None
                    else {"idle_gpu_count": 0, "items": []},
                    "active_alerts": cm.list_alerts(tid, status="Active") if cm is not None else [],
                }
                yield f"id: {idx + 1}\nevent: cluster_snapshot\ndata: {json.dumps(payload, default=str)}\n\n"
                if idx + 1 < max_events:
                    time.sleep(interval_s)

        return StreamingResponse(
            _gen(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.get("/api/v1/cluster-monitor/reaper-policy", include_in_schema=False)
    def get_reaper_policy_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return reaper_mgr.get_policy(tid)

    @app.put("/api/v1/cluster-monitor/reaper-policy", include_in_schema=False)
    async def set_reaper_policy_route(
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
        body = await request.json()
        return reaper_mgr.set_policy(
            tenant_id=tid,
            enabled=bool(body.get("enabled", True)),
            warn_idle_minutes=float(body.get("warn_idle_minutes", 30.0)),
            reap_idle_minutes=float(body.get("reap_idle_minutes", 60.0)),
            max_sm_util_pct=float(body.get("max_sm_util_pct", 5.0)),
            dry_run=bool(body.get("dry_run", True)),
            exempt_teams=body.get("exempt_teams"),
            exempt_pods=body.get("exempt_pods"),
        )

    @app.post("/api/v1/cluster-monitor/reap-idle", include_in_schema=False)
    async def run_reap_idle_route(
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
        try:
            body = await request.json()
        except Exception:
            body = {}
        cm = app.state.cluster_monitor_manager
        return reaper_mgr.evaluate_and_reap(
            tenant_id=tid,
            cluster_monitor_manager=cm,
            override_dry_run=body.get("dry_run") if "dry_run" in body else None,
            force=bool(body.get("force", False)),
            notification_manager=getattr(app.state, "notification_preference_manager", None),
            metrics_registry=metrics_registry,
        )

    @app.get("/api/v1/cluster-monitor/reap-history", include_in_schema=False)
    def list_reap_history_route(
        limit: int = Query(default=25, ge=1, le=100),
        authorization: str | None = Header(default=None),
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return {"items": reaper_mgr.list_history(tid, limit=limit)}

    @app.post("/api/v1/cluster-monitor/daily-digest", include_in_schema=False)
    async def daily_digest_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        try:
            body = await request.json()
        except Exception:
            body = {}
        return build_daily_cluster_digest(
            tenant_id=tid,
            cluster_monitor_manager=app.state.cluster_monitor_manager,
            reaper_manager=reaper_mgr,
            budget_cap_manager=budget_mgr,
            dispatch=bool(body.get("dispatch", False)),
            notification_manager=getattr(app.state, "notification_preference_manager", None),
        )

    @app.put("/api/v1/budgets/team-caps", include_in_schema=False)
    async def set_team_budget_cap_route(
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
        body = await request.json()
        try:
            return budget_mgr.set_cap(
                tenant_id=tid,
                team_id=str(body.get("team_id", "")),
                monthly_limit_microcredits=int(body.get("monthly_limit_microcredits", 0)),
                warn_pct=float(body.get("warn_pct", 80.0)),
                action_on_exceed=str(body.get("action_on_exceed", "block")),
            )
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/budgets/team-caps", include_in_schema=False)
    def list_team_budget_caps_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="billing:read",
        )
        return {"items": budget_mgr.list_caps(tid)}

    @app.post("/api/v1/budgets/team-caps/{team_id}/spend", include_in_schema=False)
    async def record_team_budget_spend_route(
        team_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        body = await request.json()
        try:
            return budget_mgr.record_spend(
                tenant_id=tid,
                team_id=team_id,
                amount_microcredits=int(body.get("amount_microcredits", 0)),
            )
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )

    @app.post("/api/v1/budgets/team-caps/evaluate", include_in_schema=False)
    async def evaluate_team_budget_cap_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="billing:read",
        )
        body = await request.json()
        res = budget_mgr.evaluate_submission(
            tenant_id=tid,
            team_id=str(body.get("team_id", "")),
            estimated_cost_microcredits=int(body.get("estimated_cost_microcredits", 0)),
            metrics_registry=metrics_registry,
        )
        status_code = 402 if not res["allowed"] else 200
        return JSONResponse(res, status_code=status_code)

    return reaper_mgr, budget_mgr
