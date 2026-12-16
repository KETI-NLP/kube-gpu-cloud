"""v4.32.0 Self-Service User Usage Analytics, Guardrail Limits & Unified Activity/Pod Log Center.

Endpoints:
  - `GET /api/v1/my/usage-summary`: OpenRouter-style personal/team/platform usage metrics
    (GPU-hours, CPU core-hours, RAM GiB-hours, Storage GiB, Monthly Budget gauge,
    Daily time-series, SKU/Cluster breakdowns, Guardrail limits & live notifications).
  - `GET /api/v1/my/activity-log`: Unified chronological feed of Jobs, Smart GPU Allocations,
    Volumes/Snapshots, and Audit activity with search, kind filter, and CSV export (`fmt=csv`).
  - `GET /api/v1/my/jobs/{job_id}/pod-logs`: 1-click Zero-SSH Pod log fetcher for a user's
    launched Kubernetes `batch/v1 Job` (owner or admin RBAC enforced).
"""

from __future__ import annotations

import csv
import io
import urllib.parse
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi import Header, Query
from fastapi.responses import JSONResponse, PlainTextResponse

from gpu_platform.application.org_teams import authenticate_actor_or_api_key


def _parse_dt(raw: Any) -> datetime | None:
    if raw is None:
        return None
    if isinstance(raw, (int, float)) and raw > 1_000_000:
        return datetime.fromtimestamp(float(raw), tz=UTC)
    s = str(raw).strip()
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)
    except ValueError:
        return None


def _owner_matches(record_owner: Any, caller_owner: str, username: str) -> bool:
    ro = str(record_owner or "").strip().lower()
    if not ro:
        return False
    cands = {
        caller_owner.strip().lower(),
        username.strip().lower(),
        f"user:{username.strip().lower()}",
    }
    return ro in cands or ro.removeprefix("user:") in cands


def _job_duration_hours(job: dict[str, Any], now_ts: float) -> float:
    st_ts = float(job.get("started_at_ts") or job.get("submitted_at_ts") or 0.0)
    end_ts = float(job.get("completed_at_ts") or 0.0)
    if st_ts > 0 and end_ts > st_ts:
        return max(0.01, (end_ts - st_ts) / 3600.0)
    if job.get("state") == "Running" and st_ts > 0:
        return max(0.01, (now_ts - st_ts) / 3600.0)
    est = float(job.get("estimated_minutes") or 0.0)
    if job.get("state") in {"Completed", "Failed"} and est > 0:
        return max(0.01, est / 60.0)
    return 0.0


def _alloc_duration_hours(alloc: dict[str, Any], now_dt: datetime) -> float:
    st = _parse_dt(alloc.get("created_at"))
    if st is None:
        return 0.0
    end = _parse_dt(alloc.get("released_at"))
    if end is None:
        end = (
            now_dt
            if str(alloc.get("status", "")).lower() == "active"
            else st + timedelta(minutes=15)
        )
    return max(0.01, (end - st).total_seconds() / 3600.0)


def register_user_activity_analytics_routes(app, uow_factory, run, token_parser) -> None:
    """Register OpenRouter-style user self-service usage, activity timeline & 1-click job logs."""

    def _resolve_actor_context(tid: str, owner: str) -> dict[str, Any]:
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        uam = getattr(app.state, "user_account_manager", None)
        tbm = getattr(app.state, "team_budget_cap_manager", None)
        eff = (
            gr_mgr.resolve_effective(
                tenant_id=tid,
                owner_id=owner,
                user_account_manager=uam,
                team_budget_cap_manager=tbm,
            )
            if gr_mgr is not None
            else {"is_admin": True, "username": owner, "team_id": "default", "guardrail": {}}
        )
        uname = str(eff.get("username") or owner.removeprefix("user:")).strip()
        team_id = str(eff.get("team_id") or "default").strip()
        is_admin = bool(eff.get("is_admin"))
        return {"eff": eff, "username": uname, "team_id": team_id, "is_admin": is_admin}

    @app.get("/api/v1/my/usage-summary", include_in_schema=False)
    def my_usage_summary_route(
        days: int = Query(default=14, ge=1, le=90),
        scope: str = Query(default="me"),
        cluster_id: str | None = Query(default=None),
        authorization: str | None = Header(default=None),
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        ctx = _resolve_actor_context(tid, owner)
        eff = ctx["eff"]
        uname = ctx["username"]
        team_id = ctx["team_id"]
        is_admin = ctx["is_admin"]

        req_scope = (scope or "me").strip().lower()
        if req_scope == "all" and not is_admin:
            req_scope = "me"
        if req_scope not in {"me", "team", "all"}:
            req_scope = "me"

        cid_filter = (cluster_id or "").strip() or None
        now_dt = datetime.now(UTC)
        now_ts = now_dt.timestamp()
        start_day = (now_dt - timedelta(days=days - 1)).date()

        daily_buckets: dict[str, dict[str, Any]] = {}
        for i in range(days):
            d_key = (start_day + timedelta(days=i)).isoformat()
            daily_buckets[d_key] = {
                "date": d_key,
                "gpu_hours": 0.0,
                "cpu_core_hours": 0.0,
                "ram_gib_hours": 0.0,
                "storage_gib": 0.0,
                "jobs_count": 0,
                "allocations_count": 0,
                "spend_microcredits": 0,
            }

        def _in_scope(rec_owner: Any, rec_team: Any = None) -> bool:
            if req_scope == "all":
                return True
            if req_scope == "team":
                return str(rec_team or "").strip() == team_id or _owner_matches(
                    rec_owner, owner, uname
                )
            return _owner_matches(rec_owner, owner, uname)

        # 1) Scheduler Jobs aggregation (GPU / CPU / RAM / Ephemeral Storage)
        sched_eng = getattr(app.state, "scheduler_engine", None)
        all_jobs = (
            sched_eng.list_jobs(tid, cluster_id=cid_filter)
            if (sched_eng is not None and hasattr(sched_eng, "list_jobs"))
            else []
        )
        scoped_jobs = [j for j in all_jobs if _in_scope(j.get("owner_id"), j.get("team_id"))]

        gpu_hours = 0.0
        cpu_core_hours = 0.0
        ram_gib_hours = 0.0
        ephemeral_storage_gib_total = 0.0
        active_job_gpus = 0
        cpu_only_jobs = 0
        state_counts: dict[str, int] = {
            "Running": 0,
            "Queued": 0,
            "Completed": 0,
            "Failed": 0,
            "PausedByPreemption": 0,
            "Other": 0,
        }
        sku_gpu_hours: dict[str, float] = {}
        cluster_gpu_hours: dict[str, float] = {}
        cluster_jobs: dict[str, int] = {}

        for j in scoped_jobs:
            st = str(j.get("state") or "Other")
            if st in state_counts:
                state_counts[st] += 1
            else:
                state_counts["Other"] += 1

            g = max(0, int(j.get("gpus") or 0))
            c = max(0, int(j.get("cpus") or 0))
            m = max(0.0, float(j.get("memory_gib") or 0.0))
            st_gib = max(0.0, float(j.get("storage_gib") or 0.0))
            if g == 0:
                cpu_only_jobs += 1
            if st == "Running":
                active_job_gpus += g

            dur_h = _job_duration_hours(j, now_ts)
            j_gh = g * dur_h
            j_ch = c * dur_h
            j_mh = m * dur_h
            gpu_hours += j_gh
            cpu_core_hours += j_ch
            ram_gib_hours += j_mh
            ephemeral_storage_gib_total += st_gib

            sku = str(j.get("gpu_sku") or ("CPU-ONLY" if g == 0 else "GPU"))
            cid = str(j.get("cluster_id") or "in-cluster-local")
            if j_gh > 0:
                sku_gpu_hours[sku] = sku_gpu_hours.get(sku, 0.0) + j_gh
                cluster_gpu_hours[cid] = cluster_gpu_hours.get(cid, 0.0) + j_gh
            cluster_jobs[cid] = cluster_jobs.get(cid, 0) + 1

            sub_dt = _parse_dt(j.get("submitted_at_ts") or j.get("created_at"))
            if sub_dt is not None:
                dk = sub_dt.date().isoformat()
                if dk in daily_buckets:
                    b = daily_buckets[dk]
                    b["gpu_hours"] += j_gh
                    b["cpu_core_hours"] += j_ch
                    b["ram_gib_hours"] += j_mh
                    b["storage_gib"] += st_gib
                    b["jobs_count"] += 1
                    b["spend_microcredits"] += int(round(j_gh * 1200 + j_ch * 15))

        # 2) Smart GPU Allocator aggregation
        alloc_mgr = getattr(app.state, "smart_gpu_allocator_manager", None) or getattr(
            app.state, "smart_gpu_allocator", None
        )
        all_allocs = (
            alloc_mgr.list_allocations(tenant_id=tid, cluster_id=cid_filter)
            if (alloc_mgr is not None and hasattr(alloc_mgr, "list_allocations"))
            else []
        )
        scoped_allocs = [a for a in all_allocs if _in_scope(a.get("owner"), a.get("team"))]
        active_alloc_gpus = 0
        for a in scoped_allocs:
            g = max(1, int(a.get("gpu_count") or len(a.get("placements") or []) or 1))
            if str(a.get("status", "")).lower() == "active":
                active_alloc_gpus += g
            dur_h = _alloc_duration_hours(a, now_dt)
            a_gh = g * dur_h
            gpu_hours += a_gh
            sku = str(a.get("gpu_sku") or "GPU")
            cid = str(a.get("cluster_id") or "in-cluster-local")
            sku_gpu_hours[sku] = sku_gpu_hours.get(sku, 0.0) + a_gh
            cluster_gpu_hours[cid] = cluster_gpu_hours.get(cid, 0.0) + a_gh
            cdt = _parse_dt(a.get("created_at"))
            if cdt is not None:
                dk = cdt.date().isoformat()
                if dk in daily_buckets:
                    b = daily_buckets[dk]
                    b["gpu_hours"] += a_gh
                    b["allocations_count"] += 1
                    b["spend_microcredits"] += int(round(a_gh * 1200))

        # 3) Managed Volumes / Storage aggregation
        vol_mgr = getattr(app.state, "volume_manager", None)
        all_vols = (
            vol_mgr.list_volumes(tid, cluster_id=cid_filter)
            if (vol_mgr is not None and hasattr(vol_mgr, "list_volumes"))
            else []
        )
        scoped_vols = [v for v in all_vols if _in_scope(v.get("owner"), v.get("team_id"))]
        persistent_gib = sum(
            int(v.get("size_gib") or 0)
            for v in scoped_vols
            if v.get("tier") in {"pvc_managed", "pvc_existing"}
        )
        object_nfs_gib = sum(
            int(v.get("size_gib") or 0)
            for v in scoped_vols
            if v.get("tier") in {"object_s3", "nfs"}
        )
        snapshot_count = sum(len(v.get("snapshots") or []) for v in scoped_vols)
        tier_gib: dict[str, int] = {}
        for v in scoped_vols:
            tr = str(v.get("tier") or "pvc_managed")
            tier_gib[tr] = tier_gib.get(tr, 0) + int(v.get("size_gib") or 0)

        # 4) Guardrail, Quotas & Monthly Budget
        raw_gr = eff.get("guardrail")
        gr = raw_gr if isinstance(raw_gr, dict) else {}
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        spent_uc = (
            int(gr_mgr.get_user_monthly_spend(tid, uname))
            if (gr_mgr is not None and hasattr(gr_mgr, "get_user_monthly_spend"))
            else 0
        )
        budget_cap_uc = int(
            eff.get("effective_monthly_budget_microcredits")
            or gr.get("monthly_budget_microcredits")
            or 0
        )
        budget_pct = (
            round(min(100.0, (spent_uc / budget_cap_uc) * 100.0), 1) if budget_cap_uc > 0 else 0.0
        )

        max_persist_gib = int(gr.get("max_persistent_storage_gib") or 0)
        max_team_persist_gib = int(gr.get("max_team_persistent_storage_gib") or 0)
        max_ephemeral_gib = int(gr.get("max_ephemeral_storage_gib") or 0)
        max_gpus_job = int(gr.get("max_gpus_per_job") or 0)
        max_concurrent_gpus = int(gr.get("max_concurrent_gpus") or 0)
        team_max_concurrent_gpus = int(eff.get("team_max_concurrent_gpus") or 0)
        team_active_gpus = (
            gr_mgr.compute_team_active_gpus(
                tenant_id=tid,
                team_id=team_id,
                user_account_manager=getattr(app.state, "user_account_manager", None),
                smart_allocator_manager=alloc_mgr,
                scheduling_policy_engine=sched_eng,
            )
            if (gr_mgr is not None and hasattr(gr_mgr, "compute_team_active_gpus"))
            else 0
        )

        # 5) Notifications (Failed/Preempted Jobs + Budget >= 80% + Storage >= 85%)
        notifications: list[dict[str, Any]] = []
        if budget_cap_uc > 0 and budget_pct >= 80.0:
            notifications.append(
                {
                    "severity": "critical" if budget_pct >= 95.0 else "warn",
                    "kind": "budget",
                    "title": f"Monthly budget at {budget_pct}% ({spent_uc:,} / {budget_cap_uc:,} µC)",
                    "target_page": "activity",
                }
            )
        if max_persist_gib > 0 and (persistent_gib / max_persist_gib) >= 0.85:
            notifications.append(
                {
                    "severity": "warn",
                    "kind": "storage",
                    "title": f"Persistent storage quota at {round(persistent_gib / max_persist_gib * 100)}% ({persistent_gib}/{max_persist_gib} GiB)",
                    "target_page": "services",
                }
            )
        for j in scoped_jobs[:30]:
            if j.get("state") == "Failed":
                notifications.append(
                    {
                        "severity": "critical",
                        "kind": "job_failed",
                        "title": f"Job '{j.get('name')}' failed ({j.get('cluster_id', 'local')})",
                        "job_id": j.get("id"),
                        "target_page": "activity",
                    }
                )
            elif j.get("state") == "PausedByPreemption":
                notifications.append(
                    {
                        "severity": "warn",
                        "kind": "job_preempted",
                        "title": f"Job '{j.get('name')}' paused by higher-priority preemption",
                        "job_id": j.get("id"),
                        "target_page": "activity",
                    }
                )

        # Round daily buckets cleanly
        daily_series = [
            {
                **b,
                "gpu_hours": round(float(b["gpu_hours"]), 2),
                "cpu_core_hours": round(float(b["cpu_core_hours"]), 2),
                "ram_gib_hours": round(float(b["ram_gib_hours"]), 2),
                "storage_gib": round(float(b["storage_gib"]), 1),
            }
            for b in daily_buckets.values()
        ]

        total_jobs = len(scoped_jobs)
        terminal_ok = state_counts["Completed"]
        terminal_all = state_counts["Completed"] + state_counts["Failed"]
        success_rate_pct = (
            round((terminal_ok / terminal_all) * 100.0, 1) if terminal_all > 0 else 100.0
        )

        return JSONResponse(
            {
                "scope": req_scope,
                "is_admin": is_admin,
                "user": {
                    "username": uname,
                    "team_id": team_id,
                    "role": eff.get("role") or ("PlatformSuperAdmin" if is_admin else "Researcher"),
                },
                "window_days": days,
                "kpis": {
                    "gpu_hours": round(gpu_hours, 2),
                    "active_gpus": active_job_gpus + active_alloc_gpus,
                    "cpu_core_hours": round(cpu_core_hours, 2),
                    "ram_gib_hours": round(ram_gib_hours, 2),
                    "cpu_only_jobs": cpu_only_jobs,
                    "persistent_storage_gib": persistent_gib,
                    "object_nfs_storage_gib": object_nfs_gib,
                    "ephemeral_storage_gib_requested": round(ephemeral_storage_gib_total, 1),
                    "volume_count": len(scoped_vols),
                    "snapshot_count": snapshot_count,
                    "monthly_spend_microcredits": spent_uc,
                    "monthly_budget_microcredits": budget_cap_uc,
                    "budget_used_pct": budget_pct,
                    "total_jobs": total_jobs,
                    "total_allocations": len(scoped_allocs),
                    "running_jobs": state_counts["Running"],
                    "queued_jobs": state_counts["Queued"],
                    "completed_jobs": state_counts["Completed"],
                    "failed_jobs": state_counts["Failed"],
                    "success_rate_pct": success_rate_pct,
                },
                "guardrail": {
                    "id": gr.get("id") or ("admin-unrestricted" if is_admin else "default"),
                    "name": gr.get("name")
                    or ("PlatformSuperAdmin (Unrestricted)" if is_admin else "Standard"),
                    "badge": gr.get("badge") or ("👑 Admin" if is_admin else "🛡️ Standard"),
                    "max_gpus_per_job": max_gpus_job,
                    "max_concurrent_gpus": max_concurrent_gpus,
                    "max_persistent_storage_gib": max_persist_gib,
                    "max_team_persistent_storage_gib": max_team_persist_gib,
                    "max_ephemeral_storage_gib": max_ephemeral_gib,
                    "allowed_skus": list(eff.get("allowed_skus") or gr.get("allowed_skus") or []),
                    "allowed_clusters": list(
                        eff.get("allowed_clusters") or gr.get("allowed_clusters") or []
                    ),
                    "blocked_mcp_tools": list(gr.get("blocked_mcp_tools") or []),
                },
                "team_quota": {
                    "team_id": team_id,
                    "team_max_concurrent_gpus": team_max_concurrent_gpus,
                    "team_active_gpus": team_active_gpus,
                    "team_budget_microcredits": int(eff.get("team_budget_microcredits") or 0),
                    "team_spent_microcredits": int(eff.get("team_spent_microcredits") or 0),
                    "team_exceed_action": str(eff.get("team_exceed_action") or "block"),
                },
                "daily_series": daily_series,
                "breakdowns": {
                    "by_gpu_sku": [
                        {"label": k, "value": round(v, 2)}
                        for k, v in sorted(sku_gpu_hours.items(), key=lambda kv: -kv[1])
                    ],
                    "by_cluster": [
                        {
                            "label": k,
                            "gpu_hours": round(cluster_gpu_hours.get(k, 0.0), 2),
                            "jobs": cluster_jobs.get(k, 0),
                        }
                        for k in sorted(set(cluster_gpu_hours) | set(cluster_jobs))
                    ],
                    "by_storage_tier": [
                        {"label": k, "value": v}
                        for k, v in sorted(tier_gib.items(), key=lambda kv: -kv[1])
                    ],
                    "by_job_state": [
                        {"label": k, "value": v} for k, v in state_counts.items() if v > 0
                    ],
                },
                "notifications": notifications[:12],
                "generated_at": now_dt.isoformat(),
            }
        )

    @app.get("/api/v1/my/activity-log", include_in_schema=False)
    def my_activity_log_route(
        limit: int = Query(default=100, ge=1, le=500),
        scope: str = Query(default="me"),
        kind: str = Query(default="all"),
        q: str = Query(default=""),
        fmt: str = Query(default="json"),
        authorization: str | None = Header(default=None),
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        ctx = _resolve_actor_context(tid, owner)
        uname = ctx["username"]
        team_id = ctx["team_id"]
        is_admin = ctx["is_admin"]

        req_scope = (scope or "me").strip().lower()
        if req_scope == "all" and not is_admin:
            req_scope = "me"

        def _in_scope(rec_owner: Any, rec_team: Any = None) -> bool:
            if req_scope == "all":
                return True
            if req_scope == "team":
                return str(rec_team or "").strip() == team_id or _owner_matches(
                    rec_owner, owner, uname
                )
            return _owner_matches(rec_owner, owner, uname)

        k_filter = (kind or "all").strip().lower()
        q_low = (q or "").strip().lower()
        now_ts = datetime.now(UTC).timestamp()
        items: list[dict[str, Any]] = []

        if k_filter in {"all", "jobs"}:
            sched_eng = getattr(app.state, "scheduler_engine", None)
            for j in (
                sched_eng.list_jobs(tid)
                if (sched_eng is not None and hasattr(sched_eng, "list_jobs"))
                else []
            ):
                if not _in_scope(j.get("owner_id"), j.get("team_id")):
                    continue
                sub_dt = _parse_dt(j.get("submitted_at_ts") or j.get("created_at"))
                dur_min = round(_job_duration_hours(j, now_ts) * 60.0, 1)
                kref = j.get("k8s_job_ref") if isinstance(j.get("k8s_job_ref"), dict) else None
                items.append(
                    {
                        "id": str(j.get("id")),
                        "kind": "job",
                        "timestamp": sub_dt.isoformat() if sub_dt else "",
                        "title": str(j.get("name") or j.get("id")),
                        "owner": str(j.get("owner_id") or ""),
                        "team_id": str(j.get("team_id") or "default"),
                        "cluster_id": str(j.get("cluster_id") or "in-cluster-local"),
                        "status": str(j.get("state") or "Unknown"),
                        "gpus": int(j.get("gpus") or 0),
                        "cpus": int(j.get("cpus") or 0),
                        "memory_gib": float(j.get("memory_gib") or 0.0),
                        "storage_gib": float(j.get("storage_gib") or 0.0),
                        "gpu_sku": str(j.get("gpu_sku") or ""),
                        "duration_min": dur_min,
                        "image": j.get("image"),
                        "has_k8s_job": bool(kref and kref.get("k8s_job_name")),
                        "k8s_job_ref": kref,
                        "detail": f"{j.get('gpus', 0)} GPU · {j.get('cpus', 0)} CPU · {j.get('memory_gib', 0)}Gi RAM · {j.get('storage_gib', 0)}Gi NVMe",
                    }
                )

        if k_filter in {"all", "allocations"}:
            alloc_mgr = getattr(app.state, "smart_gpu_allocator", None)
            for a in (
                alloc_mgr.list_allocations(tenant_id=tid)
                if (alloc_mgr is not None and hasattr(alloc_mgr, "list_allocations"))
                else []
            ):
                if not _in_scope(a.get("owner"), a.get("team")):
                    continue
                items.append(
                    {
                        "id": str(a.get("id")),
                        "kind": "allocation",
                        "timestamp": str(a.get("created_at") or ""),
                        "title": str(a.get("workload_name") or a.get("id")),
                        "owner": str(a.get("owner") or ""),
                        "team_id": str(a.get("team") or "default"),
                        "cluster_id": str(a.get("cluster_id") or "in-cluster-local"),
                        "status": str(a.get("status") or "Active"),
                        "gpus": int(a.get("gpu_count") or 1),
                        "cpus": 0,
                        "memory_gib": 0.0,
                        "storage_gib": float(a.get("required_storage_gib") or 0.0),
                        "gpu_sku": str(a.get("gpu_sku") or ""),
                        "duration_min": round(
                            _alloc_duration_hours(a, datetime.now(UTC)) * 60.0, 1
                        ),
                        "image": None,
                        "has_k8s_job": False,
                        "k8s_job_ref": None,
                        "detail": f"Node {a.get('node', '-')} · {a.get('gpu_sku', 'GPU')} · {a.get('objective', 'apex')}",
                    }
                )

        if k_filter in {"all", "volumes"}:
            vol_mgr = getattr(app.state, "volume_manager", None)
            for v in (
                vol_mgr.list_volumes(tid)
                if (vol_mgr is not None and hasattr(vol_mgr, "list_volumes"))
                else []
            ):
                if not _in_scope(v.get("owner"), v.get("team_id")):
                    continue
                items.append(
                    {
                        "id": str(v.get("id")),
                        "kind": "volume",
                        "timestamp": str(v.get("created_at") or ""),
                        "title": str(v.get("name") or v.get("id")),
                        "owner": str(v.get("owner") or ""),
                        "team_id": str(v.get("team_id") or "default"),
                        "cluster_id": str(v.get("cluster_id") or "all"),
                        "status": str(v.get("k8s_phase") or v.get("state") or "Ready"),
                        "gpus": 0,
                        "cpus": 0,
                        "memory_gib": 0.0,
                        "storage_gib": float(v.get("size_gib") or 0.0),
                        "gpu_sku": str(v.get("tier") or "pvc_managed"),
                        "duration_min": 0.0,
                        "image": None,
                        "has_k8s_job": False,
                        "k8s_job_ref": None,
                        "detail": f"{v.get('tier')} · {v.get('size_gib')} GiB · {v.get('access_mode', 'RWX')} · {len(v.get('snapshots') or [])} snap(s)",
                    }
                )

        if q_low:
            items = [
                it
                for it in items
                if q_low
                in f"{it['id']} {it['kind']} {it['title']} {it['owner']} {it['cluster_id']} {it['status']} {it['gpu_sku']} {it['detail']}".lower()
            ]
        items.sort(key=lambda x: str(x.get("timestamp") or ""), reverse=True)
        items = items[:limit]

        if fmt.strip().lower() == "csv":
            buf = io.StringIO()
            w = csv.writer(buf)
            w.writerow(
                [
                    "timestamp",
                    "kind",
                    "id",
                    "title",
                    "owner",
                    "team_id",
                    "cluster_id",
                    "status",
                    "gpus",
                    "cpus",
                    "memory_gib",
                    "storage_gib",
                    "duration_min",
                    "detail",
                ]
            )
            for it in items:
                w.writerow(
                    [
                        it["timestamp"],
                        it["kind"],
                        it["id"],
                        it["title"],
                        it["owner"],
                        it["team_id"],
                        it["cluster_id"],
                        it["status"],
                        it["gpus"],
                        it["cpus"],
                        it["memory_gib"],
                        it["storage_gib"],
                        it["duration_min"],
                        it["detail"],
                    ]
                )
            return PlainTextResponse(
                buf.getvalue(),
                media_type="text/csv; charset=utf-8",
                headers={
                    "Content-Disposition": 'attachment; filename="kube-gpu-cloud-activity.csv"'
                },
            )

        return JSONResponse({"scope": req_scope, "count": len(items), "items": items})

    @app.get("/api/v1/my/jobs/{job_id}/pod-logs", include_in_schema=False)
    def my_job_pod_logs_route(
        job_id: str,
        tail_lines: int = Query(default=200, ge=10, le=2000),
        authorization: str | None = Header(default=None),
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        ctx = _resolve_actor_context(tid, owner)
        sched_eng = getattr(app.state, "scheduler_engine", None)
        job = (
            sched_eng.get_job(job_id, tenant_id=tid)
            if (sched_eng is not None and hasattr(sched_eng, "get_job"))
            else None
        )
        if job is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Job not found"}}, status_code=404
            )
        if not ctx["is_admin"] and not _owner_matches(job.get("owner_id"), owner, ctx["username"]):
            return JSONResponse(
                {
                    "error": {
                        "code": "Forbidden",
                        "message": "You can only inspect logs for your own jobs.",
                    }
                },
                status_code=403,
            )

        kref = job.get("k8s_job_ref") if isinstance(job.get("k8s_job_ref"), dict) else None
        if not kref or not kref.get("k8s_job_name"):
            synthetic_lines = [
                f"[scheduler] job_id={job['id']} name={job.get('name')} state={job.get('state')}",
                f"[scheduler] cluster={job.get('cluster_id', 'in-cluster-local')} gpus={job.get('gpus', 0)} cpus={job.get('cpus', 0)} ram={job.get('memory_gib', 0)}Gi nvme={job.get('storage_gib', 0)}Gi",
                f"[scheduler] priority={job.get('priority_tier', 'normal')} placement={job.get('placement_reason') or 'pending'}",
                "[info] This job has not been launched as a live Kubernetes batch/v1 Job yet (no live Pod logs available).",
                "[tip] Launch via POST /api/v1/scheduler/jobs/{id}/launch-k8s or click 'Manifest' to inspect the runnable Pod spec.",
            ]
            return JSONResponse(
                {
                    "job_id": job_id,
                    "source": "scheduler_journal",
                    "pod_name": None,
                    "namespace": "default",
                    "cluster_id": str(job.get("cluster_id") or "in-cluster-local"),
                    "logs": "\n".join(synthetic_lines),
                }
            )

        cid = str(kref.get("cluster_id") or job.get("cluster_id") or "in-cluster-local")
        ns = str(kref.get("namespace") or "default")
        kname = str(kref["k8s_job_name"])
        reg = getattr(app.state, "cluster_registry", None)
        if reg is None or not hasattr(reg, "k8s_request"):
            return JSONResponse(
                {
                    "job_id": job_id,
                    "source": "unavailable",
                    "pod_name": None,
                    "namespace": ns,
                    "cluster_id": cid,
                    "logs": "[warn] Cluster connector unavailable.",
                },
            )
        try:
            lsel = urllib.parse.quote(f"job-name={kname}", safe="")
            sc_p, pods_body = reg.k8s_request(
                tid, cid, "GET", f"/api/v1/namespaces/{ns}/pods?labelSelector={lsel}", None
            )
            pod_items = (pods_body.get("items") or []) if sc_p == 200 else []
            if not pod_items:
                return JSONResponse(
                    {
                        "job_id": job_id,
                        "source": "k8s_job_no_pod",
                        "pod_name": None,
                        "namespace": ns,
                        "cluster_id": cid,
                        "logs": f"[info] Kubernetes Job '{ns}/{kname}' currently has no active or retained Pod (may have been cleaned up).",
                    }
                )
            pod_name = str(pod_items[-1]["metadata"]["name"])
            sc_l, log_body = reg.k8s_request(
                tid,
                cid,
                "GET",
                f"/api/v1/namespaces/{ns}/pods/{urllib.parse.quote(pod_name, safe='')}/log?tailLines={tail_lines}&timestamps=true",
                None,
            )
            log_text = (
                str(log_body.get("raw") or log_body.get("message") or "")
                if isinstance(log_body, dict)
                else str(log_body)
            )
            return JSONResponse(
                {
                    "job_id": job_id,
                    "source": "k8s_pod_live",
                    "pod_name": pod_name,
                    "namespace": ns,
                    "cluster_id": cid,
                    "http_status": sc_l,
                    "logs": log_text or "[info] Pod returned empty stdout/stderr.",
                }
            )
        except Exception as exc:
            return JSONResponse(
                {
                    "job_id": job_id,
                    "source": "error",
                    "pod_name": None,
                    "namespace": ns,
                    "cluster_id": cid,
                    "logs": f"[error] Failed to fetch live Pod logs: {exc}",
                }
            )
