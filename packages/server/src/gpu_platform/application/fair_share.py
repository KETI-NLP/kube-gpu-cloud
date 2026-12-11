"""Hierarchical Fair-Share elastic quota borrowing, checkpoint-safe reclaim, and budget alerts."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import threading
import urllib.request
from dataclasses import asdict, dataclass
from typing import Any
from uuid import UUID

from fastapi import Header
from fastapi.responses import JSONResponse

from gpu_platform.application.preemption import PreemptionCandidate, preempt_for_capacity

_ALERT_LOCK = threading.Lock()
_SENT_ALERTS: set[tuple[str, int]] = set()


@dataclass(frozen=True)
class ProjectFairShare:
    project_id: str
    guaranteed_gpu: int
    used_gpu: int
    borrowed_gpu: int
    idle_guaranteed_gpu: int
    fair_share_ratio: float


def compute_fair_share(uow_factory, *, tenant_id: UUID) -> dict[str, Any]:
    """Compute live project guaranteed vs used vs borrowed GPU distribution for a tenant."""
    with uow_factory() as u:
        bucket_rows = u.conn.execute(
            """
            SELECT scope_type, scope_id, gpu_cap
            FROM control.quota_buckets
            WHERE tenant_id = %s
            """,
            (str(tenant_id),),
        ).fetchall()
        res_rows = u.conn.execute(
            """
            SELECT a.project_id, coalesce(sum(r.gpu), 0) AS used_gpu
            FROM control.reservations r
            JOIN control.attempts a ON a.id = r.attempt_id
            WHERE r.tenant_id = %s AND r.state IN ('Held', 'Bound') AND r.gpu > 0
            GROUP BY a.project_id
            """,
            (str(tenant_id),),
        ).fetchall()

    tenant_cap = 0
    project_caps: dict[str, int] = {}
    for row in bucket_rows:
        scope = str(row["scope_type"])
        cap = int(row["gpu_cap"])
        if scope == "tenant":
            tenant_cap = max(tenant_cap, cap)
        elif scope == "project" and row["scope_id"] is not None:
            project_caps[str(row["scope_id"])] = cap

    used_by_project = {str(r["project_id"]): int(r["used_gpu"]) for r in res_rows}
    all_projects = sorted(set(project_caps) | set(used_by_project))

    shares: list[ProjectFairShare] = []
    total_used = 0
    total_idle_guaranteed = 0
    total_borrowed = 0
    for pid in all_projects:
        guaranteed = project_caps.get(pid, 0)
        used = used_by_project.get(pid, 0)
        borrowed = max(0, used - guaranteed)
        idle_g = max(0, guaranteed - used)
        ratio = round(used / max(1, guaranteed), 3)
        total_used += used
        total_idle_guaranteed += idle_g
        total_borrowed += borrowed
        shares.append(
            ProjectFairShare(
                project_id=pid,
                guaranteed_gpu=guaranteed,
                used_gpu=used,
                borrowed_gpu=borrowed,
                idle_guaranteed_gpu=idle_g,
                fair_share_ratio=ratio,
            )
        )

    effective_ceiling = (
        tenant_cap if tenant_cap > 0 else max(total_used, sum(project_caps.values()))
    )
    cluster_borrowable = max(0, effective_ceiling - total_used)
    return {
        "tenant_id": str(tenant_id),
        "tenant_gpu_cap": effective_ceiling,
        "total_used_gpu": total_used,
        "total_borrowed_gpu": total_borrowed,
        "total_idle_guaranteed_gpu": total_idle_guaranteed,
        "cluster_borrowable_gpus": cluster_borrowable,
        "projects": [asdict(s) for s in shares],
    }


def _select_donor_workloads_to_reclaim(
    uow_factory,
    *,
    tenant_id: UUID,
    donor_project_ids: list[str],
    needed_gpus: int,
    require_checkpoint: bool,
) -> list[PreemptionCandidate]:
    if needed_gpus <= 0 or not donor_project_ids:
        return []
    with uow_factory() as u:
        rows = u.conn.execute(
            """
            SELECT
              w.id AS workload_id,
              a.id AS attempt_id,
              w.tenant_id,
              w.submitter_id,
              w.project_id,
              r.gpu,
              c.id AS checkpoint_id,
              c.body_hash AS checkpoint_hash
            FROM control.workloads w
            JOIN control.attempts a ON a.workload_id = w.id AND a.phase <> 'Finished'
            JOIN control.reservations r ON r.attempt_id = a.id AND r.state IN ('Held', 'Bound') AND r.gpu > 0
            LEFT JOIN control.checkpoints c ON c.id = a.id AND c.state = 'Complete'
            WHERE w.tenant_id = %s
              AND w.project_id::text = ANY(%s)
              AND w.desired = 'Run'
            ORDER BY w.created_at DESC, w.id DESC
            """,
            (str(tenant_id), donor_project_ids),
        ).fetchall()

    selected: list[PreemptionCandidate] = []
    freed = 0
    for row in rows:
        if require_checkpoint and row["checkpoint_id"] is None:
            continue
        selected.append(
            PreemptionCandidate(
                workload_id=UUID(str(row["workload_id"])),
                attempt_id=UUID(str(row["attempt_id"])),
                tenant_id=UUID(str(row["tenant_id"])),
                submitter_id=UUID(str(row["submitter_id"])),
                project_id=UUID(str(row["project_id"])),
                gpu=int(row["gpu"]),
                checkpoint_id=UUID(str(row["checkpoint_id"])) if row["checkpoint_id"] else None,
                checkpoint_hash=str(row["checkpoint_hash"]) if row["checkpoint_hash"] else None,
            )
        )
        freed += int(row["gpu"])
        if freed >= needed_gpus:
            break
    return selected


def reclaim_borrowed_gpus(
    uow_factory,
    runtime,
    *,
    tenant_id: UUID,
    requesting_project_id: UUID,
    needed_gpus: int,
    require_checkpoint: bool = True,
) -> dict[str, Any]:
    """Reclaim borrowed over-quota GPUs from donor projects for a guaranteed-quota owner.

    Only projects currently exceeding their guaranteed quota (`borrowed_gpu > 0`)
    are eligible donors; in-quota neighbors are never touched. All stops flow through
    checkpoint-safe fenced `Scheduler.stop()`.
    """
    snapshot = compute_fair_share(uow_factory, tenant_id=tenant_id)
    req_pid = str(requesting_project_id)
    req_share = next((p for p in snapshot["projects"] if p["project_id"] == req_pid), None)
    if req_share is None or int(req_share["idle_guaranteed_gpu"]) < needed_gpus:
        return {
            "reclaimed_gpus": 0,
            "satisfied": False,
            "reason": "RequestingProjectHasNoIdleGuaranteedQuota",
            "preempted": [],
            "fair_share": snapshot,
        }

    donors = [
        p["project_id"]
        for p in sorted(
            snapshot["projects"],
            key=lambda item: (int(item["borrowed_gpu"]), float(item["fair_share_ratio"])),
            reverse=True,
        )
        if p["project_id"] != req_pid and int(p["borrowed_gpu"]) > 0
    ]
    if not donors:
        return {
            "reclaimed_gpus": 0,
            "satisfied": False,
            "reason": "NoBorrowingDonorProjects",
            "preempted": [],
            "fair_share": snapshot,
        }

    # Find workloads belonging to non-donor projects so preempt_for_capacity excludes them
    with uow_factory() as u:
        non_donor_rows = u.conn.execute(
            """
            SELECT id FROM control.workloads
            WHERE tenant_id = %s AND NOT (project_id::text = ANY(%s))
            """,
            (str(tenant_id), donors),
        ).fetchall()
    exclude_ids = tuple(UUID(str(r["id"])) for r in non_donor_rows)

    result = preempt_for_capacity(
        uow_factory,
        runtime,
        tenant_id=tenant_id,
        needed_gpus=needed_gpus,
        exclude_workload_ids=exclude_ids,
        require_checkpoint=require_checkpoint,
        stop_reason="Cancelled",
        preemption_note=f"FairShareReclaimFor:{req_pid}",
    )
    return {
        "requesting_project_id": req_pid,
        "donor_projects": donors,
        "reclaimed_gpus": result["freed_gpus"],
        "satisfied": result["satisfied"],
        "require_checkpoint": require_checkpoint,
        "preempted": result["preempted"],
        "fair_share": snapshot,
    }


def evaluate_budget_alerts(
    uow_factory,
    *,
    tenant_id: UUID,
    warning_pct: float = 80.0,
    critical_pct: float = 95.0,
) -> list[dict[str, Any]]:
    """Evaluate per-project credit burn rate against warning/critical budget thresholds."""
    with uow_factory() as u:
        grant_rows = u.conn.execute(
            """
            SELECT project_id, coalesce(sum(amount_microcredits), 0) AS granted
            FROM control.credit_grants
            WHERE tenant_id = %s
            GROUP BY project_id
            """,
            (str(tenant_id),),
        ).fetchall()
        charge_rows = u.conn.execute(
            """
            SELECT project_id, coalesce(sum(abs(amount_microcredits)), 0) AS charged
            FROM control.credit_postings
            WHERE tenant_id = %s AND kind = 'Charge'
            GROUP BY project_id
            """,
            (str(tenant_id),),
        ).fetchall()

    grants = {str(r["project_id"]): int(r["granted"]) for r in grant_rows}
    charges = {str(r["project_id"]): int(r["charged"]) for r in charge_rows}
    alerts: list[dict[str, Any]] = []
    for pid, granted in sorted(grants.items()):
        charged = charges.get(pid, 0)
        if granted <= 0:
            continue
        pct = round((charged / granted) * 100.0, 2)
        severity: str | None = None
        threshold: int | None = None
        if pct >= critical_pct:
            severity = "critical"
            threshold = int(critical_pct)
        elif pct >= warning_pct:
            severity = "warning"
            threshold = int(warning_pct)
        if severity is not None and threshold is not None:
            alerts.append(
                {
                    "project_id": pid,
                    "severity": severity,
                    "threshold_pct": threshold,
                    "utilization_pct": pct,
                    "charged_microcredits": charged,
                    "granted_microcredits": granted,
                    "remaining_microcredits": max(0, granted - charged),
                }
            )
    return alerts


def deliver_budget_alerts(
    alerts: list[dict[str, Any]],
    *,
    webhook_url: str | None = None,
    hmac_secret: str | None = None,
    deduplicate: bool = True,
    timeout_seconds: float = 5.0,
) -> dict[str, Any]:
    """Send Slack/Teams/generic webhook notifications for crossed project budget thresholds."""
    url = (
        webhook_url
        if webhook_url is not None
        else os.environ.get("GPU_PLATFORM_BUDGET_WEBHOOK_URL", "")
    ).strip()
    secret = (
        hmac_secret
        if hmac_secret is not None
        else os.environ.get("GPU_PLATFORM_BUDGET_WEBHOOK_SECRET", "")
    ).strip()
    to_send: list[dict[str, Any]] = []
    with _ALERT_LOCK:
        for alert in alerts:
            key = (str(alert["project_id"]), int(alert["threshold_pct"]))
            if deduplicate and key in _SENT_ALERTS:
                continue
            to_send.append(alert)
            if deduplicate:
                _SENT_ALERTS.add(key)

    if not to_send or not url:
        return {"dispatched": 0, "skipped_or_unconfigured": len(alerts) - len(to_send)}

    lines = [
        f"[{a['severity'].upper()}] Project {a['project_id']}: {a['utilization_pct']}% budget used "
        f"({a['charged_microcredits']:,} / {a['granted_microcredits']:,} uC)"
        for a in to_send
    ]
    payload = {
        "text": "\n".join(lines),
        "source": "gpu-platform-budget-monitor",
        "alerts": to_send,
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if secret:
        sig = hmac.new(secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()
        headers["X-GPU-Platform-Signature-256"] = f"sha256={sig}"
    req = urllib.request.Request(url, data=raw, method="POST", headers=headers)
    with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
        return {"dispatched": len(to_send), "webhook_status": resp.status}


def reset_alert_dedup_cache() -> None:
    with _ALERT_LOCK:
        _SENT_ALERTS.clear()


def register_fair_share_routes(app, uow_factory, run, token_parser) -> None:
    @app.get("/api/v1/fair-share", include_in_schema=False)
    def get_fair_share(authorization: str | None = Header(default=None)):
        credential = token_parser(authorization)

        def _load() -> dict[str, Any]:
            if (
                credential.startswith("gp_sk_")
                and getattr(app.state, "api_key_store", None) is not None
            ):
                from gpu_platform.domain.models import Problem

                rec = app.state.api_key_store.verify(credential, required_scope="billing:read")
                if rec is None:
                    raise Problem("Forbidden", 403, "billing:read API key scope required")
                try:
                    tid = UUID(str(rec.tenant_id))
                except ValueError:
                    with uow_factory() as u:
                        row = u.conn.execute(
                            "SELECT id FROM control.tenants ORDER BY id ASC LIMIT 1"
                        ).fetchone()
                    if row is None:
                        return {
                            "tenant_id": str(rec.tenant_id),
                            "tenant_gpu_cap": 0,
                            "total_used_gpu": 0,
                            "total_borrowed_gpu": 0,
                            "total_idle_guaranteed_gpu": 0,
                            "cluster_borrowable_gpus": 0,
                            "projects": [],
                            "budget_alerts": [],
                        }
                    tid = UUID(str(row["id"]))
            else:
                with uow_factory() as u:
                    actor = u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())
                    tid = actor.tenant_id
            share = compute_fair_share(uow_factory, tenant_id=tid)
            alerts = evaluate_budget_alerts(uow_factory, tenant_id=tid)
            return {**share, "budget_alerts": alerts}

        return JSONResponse(run(_load))
