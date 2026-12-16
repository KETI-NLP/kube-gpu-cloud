"""v4.35.0 Real-World Adoption & Admin Operational Stability Suite.

Implements:
1) Zero-SSH Managed Volume File Browser & Upload/Download (`/api/v1/volumes/{vol_id}/files`)
2) Research Grant / Project (`과제`) Registry & Compliance Reporting (`/api/v1/grants*`)
3) Unified Admin Approval Inbox (`/api/v1/admin/inbox*`)
4) Node Maintenance Workflow — Cordon / Safe Drain / Uncordon (`/api/v1/clusters/{cid}/nodes/{node}/maintenance`)
5) Kubeconfig X.509 Client Certificate Expiry Monitor (`/api/v1/clusters/cert-expiry`)
6) 2-Stage Zombie GPU Auto-Reaper (`/api/v1/ops/zombie-reaper/*`)
"""

from __future__ import annotations

import base64
import csv
import hashlib
import io
import re
import subprocess
import threading
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Query, Request
from fastapi.responses import JSONResponse, Response

from gpu_platform.application.node_governance_and_logs import build_itube_xlsx_bytes
from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_VOLUME_FILES = "v4_35_volume_files"
_NS_GRANTS = "v4_35_research_grants"
_NS_NODE_MAINT = "v4_35_node_maintenance"
_NS_ZOMBIE_POLICY = "v4_35_zombie_reaper_policy"
_NS_ZOMBIE_HISTORY = "v4_35_zombie_reaper_history"

_MAX_VOLUME_FILE_BYTES = 512 * 1024  # 512 KiB per script/config file
_GRANT_CODE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{1,63}$")


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _normalize_rel_path(raw: str) -> str:
    cleaned = str(raw or "").strip().replace("\\", "/")
    while cleaned.startswith("/"):
        cleaned = cleaned[1:]
    parts = [p for p in cleaned.split("/") if p and p != "."]
    if not parts or any(p == ".." for p in parts):
        raise ValueError("Invalid relative file path (must not contain '..' or be empty)")
    norm = "/".join(parts)
    if len(norm) > 256:
        raise ValueError("File path exceeds 256 characters")
    return norm


def parse_pem_cert_expiry(pem_bytes: bytes) -> dict[str, Any]:
    """Parse X.509 PEM certificate not_valid_after using cryptography or openssl fallback."""
    if not pem_bytes or b"BEGIN CERTIFICATE" not in pem_bytes:
        return {"parsed": False, "error": "No PEM certificate block found"}

    # Try cryptography library first
    try:
        from cryptography import x509  # type: ignore[import-untyped]

        cert = x509.load_pem_x509_certificate(pem_bytes)
        not_after = getattr(cert, "not_valid_after_utc", None)
        if not_after is None:
            not_after = cert.not_valid_after.replace(tzinfo=UTC)
        subject = cert.subject.rfc4514_string()
        now = datetime.now(UTC)
        days_rem = int((not_after - now).total_seconds() // 86400)
        return {
            "parsed": True,
            "not_after": not_after.isoformat(),
            "days_remaining": days_rem,
            "subject": subject,
        }
    except Exception:
        pass

    # Fallback: openssl CLI via stdin (no temp file needed)
    try:
        proc = subprocess.run(
            ["openssl", "x509", "-noout", "-enddate", "-subject"],
            input=pem_bytes,
            capture_output=True,
            timeout=3.0,
            check=False,
        )
        if proc.returncode == 0:
            out = proc.stdout.decode("utf-8", errors="replace")
            end_str = ""
            subj = ""
            for line in out.splitlines():
                if line.startswith("notAfter="):
                    end_str = line.split("=", 1)[1].strip()
                elif line.startswith("subject="):
                    subj = line.split("=", 1)[1].strip()
            if end_str:
                # Example: Dec 16 03:12:45 2027 GMT
                dt = datetime.strptime(end_str, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=UTC)
                days_rem = int((dt - datetime.now(UTC)).total_seconds() // 86400)
                return {
                    "parsed": True,
                    "not_after": dt.isoformat(),
                    "days_remaining": days_rem,
                    "subject": subj,
                }
    except Exception as exc:
        return {"parsed": False, "error": str(exc)}

    return {"parsed": False, "error": "Unable to parse X.509 certificate expiry"}


class VolumeFileBrowserManager:
    """Zero-SSH file manager for scripts, configs, and small files stored on managed volumes."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._store: PlatformStateStore = state_store or MemoryStateStore()
        self._lock = threading.RLock()

    @staticmethod
    def _fkey(tenant_id: str, volume_id: str, rel_path: str) -> str:
        digest = hashlib.sha256(rel_path.encode("utf-8")).hexdigest()[:16]
        return f"{tenant_id}::{volume_id}::{digest}"

    def put_file(
        self,
        *,
        tenant_id: str,
        volume_id: str,
        rel_path: str,
        content_bytes: bytes,
        content_type: str = "text/plain; charset=utf-8",
        actor: str = "system",
    ) -> dict[str, Any]:
        norm = _normalize_rel_path(rel_path)
        if len(content_bytes) > _MAX_VOLUME_FILE_BYTES:
            raise ValueError(
                f"File exceeds maximum inline upload limit ({_MAX_VOLUME_FILE_BYTES // 1024} KiB)"
            )
        rec = {
            "tenant_id": tenant_id,
            "volume_id": volume_id,
            "path": norm,
            "size_bytes": len(content_bytes),
            "sha256": hashlib.sha256(content_bytes).hexdigest(),
            "content_type": str(content_type or "application/octet-stream").strip()[:120],
            "content_base64": base64.b64encode(content_bytes).decode("ascii"),
            "updated_by": actor,
            "updated_at": _now_iso(),
        }
        with self._lock:
            self._store.put(
                _NS_VOLUME_FILES, self._fkey(tenant_id, volume_id, norm), rec, tenant_id=tenant_id
            )
        return self._public_meta(rec)

    @staticmethod
    def _public_meta(rec: dict[str, Any]) -> dict[str, Any]:
        return {
            "volume_id": rec["volume_id"],
            "path": rec["path"],
            "size_bytes": rec["size_bytes"],
            "sha256": rec["sha256"],
            "content_type": rec.get("content_type", "application/octet-stream"),
            "updated_by": rec.get("updated_by", ""),
            "updated_at": rec.get("updated_at", ""),
        }

    def list_files(self, *, tenant_id: str, volume_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_VOLUME_FILES, tenant_id=tenant_id)
        matched = [self._public_meta(r) for r in rows if r.get("volume_id") == volume_id]
        matched.sort(key=lambda r: str(r.get("path", "")))
        return matched

    def get_file(self, *, tenant_id: str, volume_id: str, rel_path: str) -> dict[str, Any] | None:
        norm = _normalize_rel_path(rel_path)
        rec = self._store.get(_NS_VOLUME_FILES, self._fkey(tenant_id, volume_id, norm))
        if rec is None or rec.get("tenant_id") != tenant_id or rec.get("volume_id") != volume_id:
            return None
        return dict(rec)

    def delete_file(self, *, tenant_id: str, volume_id: str, rel_path: str) -> bool:
        norm = _normalize_rel_path(rel_path)
        key = self._fkey(tenant_id, volume_id, norm)
        with self._lock:
            rec = self._store.get(_NS_VOLUME_FILES, key)
            if (
                rec is None
                or rec.get("tenant_id") != tenant_id
                or rec.get("volume_id") != volume_id
            ):
                return False
            self._store.delete(_NS_VOLUME_FILES, key)
            return True


class ResearchGrantManager:
    """Research Grant / Project (`과제`) registry & compliance report aggregator."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._store: PlatformStateStore = state_store or MemoryStateStore()
        self._lock = threading.RLock()

    @staticmethod
    def _gkey(tenant_id: str, grant_code: str) -> str:
        return f"{tenant_id}::{grant_code.strip()}"

    def upsert_grant(
        self,
        *,
        tenant_id: str,
        grant_code: str,
        title: str,
        pi_name: str = "",
        funding_agency: str = "IITP",
        team_id: str = "",
        budget_microcredits: int = 0,
        gpu_hours_quota: float = 0.0,
        start_date: str = "",
        end_date: str = "",
        description: str = "",
        actor: str = "system",
    ) -> dict[str, Any]:
        code = str(grant_code or "").strip()
        if not _GRANT_CODE_RE.match(code):
            raise ValueError(
                "grant_code must be 2-64 alphanumeric/._- characters (e.g., IITP-2026-001)"
            )
        ttl = str(title or "").strip()
        if not ttl:
            raise ValueError("Grant title is required")
        key = self._gkey(tenant_id, code)
        with self._lock:
            existing = self._store.get(_NS_GRANTS, key)
            now = _now_iso()
            rec = {
                "grant_code": code,
                "tenant_id": tenant_id,
                "title": ttl[:200],
                "pi_name": str(pi_name or "").strip()[:120],
                "funding_agency": str(funding_agency or "IITP").strip()[:80],
                "team_id": str(team_id or "").strip()[:80],
                "budget_microcredits": max(0, int(budget_microcredits or 0)),
                "gpu_hours_quota": round(max(0.0, float(gpu_hours_quota or 0.0)), 2),
                "start_date": str(start_date or "").strip()[:32],
                "end_date": str(end_date or "").strip()[:32],
                "description": str(description or "").strip()[:500],
                "created_at": existing["created_at"] if existing else now,
                "updated_at": now,
                "updated_by": actor,
            }
            self._store.put(_NS_GRANTS, key, rec, tenant_id=tenant_id)
            return dict(rec)

    def get_grant(self, tenant_id: str, grant_code: str) -> dict[str, Any] | None:
        rec = self._store.get(_NS_GRANTS, self._gkey(tenant_id, grant_code))
        if rec is None or rec.get("tenant_id") != tenant_id:
            return None
        return dict(rec)

    def list_grants(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_GRANTS, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("grant_code", "")))
        return rows

    def delete_grant(self, tenant_id: str, grant_code: str) -> bool:
        key = self._gkey(tenant_id, grant_code)
        with self._lock:
            rec = self._store.get(_NS_GRANTS, key)
            if rec is None or rec.get("tenant_id") != tenant_id:
                return False
            self._store.delete(_NS_GRANTS, key)
            return True

    def build_grant_report(
        self,
        *,
        tenant_id: str,
        grant_code: str,
        scheduler_engine: Any = None,
        workspace_manager: Any = None,
        node_governance_manager: Any = None,
    ) -> dict[str, Any]:
        grant = self.get_grant(tenant_id, grant_code)
        if grant is None:
            raise KeyError(f"Grant '{grant_code}' not found")

        jobs: list[dict[str, Any]] = []
        if scheduler_engine is not None and hasattr(scheduler_engine, "list_jobs"):
            all_jobs = scheduler_engine.list_jobs(tenant_id=tenant_id)
            jobs = [j for j in all_jobs if str(j.get("grant_code") or "") == grant_code]

        workspaces: list[dict[str, Any]] = []
        if workspace_manager is not None and hasattr(workspace_manager, "list_workspaces"):
            all_ws = workspace_manager.list_workspaces(tenant_id=tenant_id)
            workspaces = [w for w in all_ws if str(w.get("grant_code") or "") == grant_code]

        eq_logs: list[dict[str, Any]] = []
        if node_governance_manager is not None and hasattr(node_governance_manager, "list_logs"):
            eq_logs = node_governance_manager.list_logs(tenant_id=tenant_id, grant_code=grant_code)

        total_gpu_hours = 0.0
        total_cpu_hours = 0.0
        total_spend_uc = 0
        for j in jobs:
            dur_h = float(j.get("estimated_duration_minutes") or 60.0) / 60.0
            gpus = int(j.get("gpus") or 0)
            cpus = float(j.get("cpus") or j.get("cpu_cores") or 4.0)
            total_gpu_hours += gpus * dur_h
            total_cpu_hours += cpus * dur_h
            # Standard cost estimate: 2500 uC per GPU-hr, 150 uC per CPU-hr if explicit cost absent
            cost = int(
                j.get("actual_cost_microcredits") or j.get("estimated_cost_microcredits") or 0
            )
            if cost <= 0:
                cost = int(round(gpus * dur_h * 2500 + cpus * dur_h * 150))
            total_spend_uc += cost

        for w in workspaces:
            ttl_h = float(w.get("ttl_hours") or 2.0)
            gpus = int(w.get("gpus") or 0)
            cpus = float(w.get("cpu_cores") or 4.0)
            total_gpu_hours += gpus * ttl_h
            total_cpu_hours += cpus * ttl_h
            total_spend_uc += int(round(gpus * ttl_h * 2500 + cpus * ttl_h * 150))

        budget_uc = int(grant.get("budget_microcredits") or 0)
        gpu_quota = float(grant.get("gpu_hours_quota") or 0.0)
        budget_util_pct = round((total_spend_uc / budget_uc) * 100.0, 2) if budget_uc > 0 else 0.0
        gpu_util_pct = round((total_gpu_hours / gpu_quota) * 100.0, 2) if gpu_quota > 0 else 0.0

        return {
            "grant": grant,
            "generated_at": _now_iso(),
            "summary": {
                "total_jobs": len(jobs),
                "total_workspaces": len(workspaces),
                "total_equipment_logs": len(eq_logs),
                "total_gpu_hours": round(total_gpu_hours, 2),
                "total_cpu_hours": round(total_cpu_hours, 2),
                "estimated_spend_microcredits": total_spend_uc,
                "budget_microcredits": budget_uc,
                "budget_utilization_pct": budget_util_pct,
                "gpu_hours_quota": gpu_quota,
                "gpu_quota_utilization_pct": gpu_util_pct,
            },
            "jobs": [
                {
                    "job_id": j.get("id") or j.get("job_id"),
                    "name": j.get("name"),
                    "owner_id": j.get("owner_id"),
                    "state": j.get("state"),
                    "gpus": j.get("gpus", 0),
                    "cluster_id": j.get("cluster_id"),
                    "created_at": j.get("created_at"),
                }
                for j in jobs
            ],
            "workspaces": [
                {
                    "id": w.get("id"),
                    "name": w.get("name"),
                    "owner": w.get("owner"),
                    "status": w.get("status"),
                    "gpus": w.get("gpus", 0),
                    "cluster_id": w.get("cluster_id"),
                }
                for w in workspaces
            ],
            "equipment_logs": eq_logs,
        }


class AdminOpsStabilityManager:
    """Node Maintenance (Cordon/Safe Drain/Uncordon) & 2-Stage Zombie GPU Auto-Reaper."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._store: PlatformStateStore = state_store or MemoryStateStore()
        self._lock = threading.RLock()

    @staticmethod
    def _mkey(tenant_id: str, cluster_id: str, node_name: str) -> str:
        return f"{tenant_id}::{cluster_id}::{node_name}"

    def list_maintenance_states(
        self, tenant_id: str, *, cluster_id: str | None = None
    ) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_NODE_MAINT, tenant_id=tenant_id)
        if cluster_id:
            rows = [r for r in rows if r.get("cluster_id") == cluster_id]
        rows.sort(key=lambda r: (str(r.get("cluster_id", "")), str(r.get("node_name", ""))))
        return rows

    def set_node_maintenance(
        self,
        *,
        tenant_id: str,
        cluster_id: str,
        node_name: str,
        action: str,
        reason: str = "",
        actor: str = "admin",
        cluster_registry: Any = None,
        scheduler_engine: Any = None,
        node_governance_manager: Any = None,
    ) -> dict[str, Any]:
        act = str(action or "").strip().lower()
        if act not in {"cordon", "safe_drain", "uncordon"}:
            raise ValueError("action must be one of 'cordon', 'safe_drain', 'uncordon'")
        unschedulable = act in {"cordon", "safe_drain"}

        # 1) Best-effort live K8s node spec.unschedulable patch
        k8s_sync = "skipped_no_cluster"
        if cluster_registry is not None and hasattr(cluster_registry, "k8s_request"):
            try:
                status_code, _body = cluster_registry.k8s_request(
                    tenant_id,
                    cluster_id,
                    "PATCH",
                    f"/api/v1/nodes/{node_name}",
                    {"spec": {"unschedulable": unschedulable}},
                    timeout=5.0,
                )
                k8s_sync = (
                    f"patched_http_{status_code}"
                    if 200 <= status_code < 300
                    else f"k8s_http_{status_code}"
                )
            except KeyError:
                k8s_sync = "cluster_not_registered_local_state_updated"
            except Exception as exc:
                k8s_sync = f"k8s_unreachable_local_state_updated:{str(exc)[:80]}"

        # 2) On safe_drain, gracefully checkpoint & evacuate running jobs assigned to this node
        evacuated_jobs: list[str] = []
        finalized_logs_count = 0
        if (
            act == "safe_drain"
            and scheduler_engine is not None
            and hasattr(scheduler_engine, "list_jobs")
        ):
            for job in scheduler_engine.list_jobs(tenant_id=tenant_id):
                if job.get("state") != "Running":
                    continue
                assigned = list(job.get("assigned_nodes") or [])
                j_cluster = str(job.get("cluster_id") or "")
                matches_node = (node_name in assigned) or (
                    not assigned
                    and j_cluster == cluster_id
                    and str(job.get("assigned_node") or "") == node_name
                )
                if not matches_node:
                    continue
                jid = str(job.get("id") or job.get("job_id") or "")
                if not jid:
                    continue
                with scheduler_engine._lock:
                    doc = scheduler_engine._store.get("v2_3_priority_queue", jid)
                    if doc is not None and doc.get("state") == "Running":
                        doc["state"] = "PausedByPreemption"
                        doc["checkpoint_triggered"] = True
                        doc["maintenance_evicted_from"] = node_name
                        doc["maintenance_reason"] = reason or "node safe_drain"
                        doc["evicted_at"] = _now_iso()
                        scheduler_engine._store.put(
                            "v2_3_priority_queue", jid, doc, tenant_id=tenant_id
                        )
                        evacuated_jobs.append(jid)
                if node_governance_manager is not None and hasattr(
                    node_governance_manager, "auto_finalize_by_ref"
                ):
                    closed_n = node_governance_manager.auto_finalize_by_ref(
                        tenant_id=tenant_id,
                        job_id=jid,
                    )
                    finalized_logs_count += int(closed_n or 0)

        rec = {
            "tenant_id": tenant_id,
            "cluster_id": cluster_id,
            "node_name": node_name,
            "action": act,
            "cordoned": unschedulable,
            "status": "Drained"
            if act == "safe_drain"
            else ("Cordoned" if act == "cordon" else "Schedulable"),
            "reason": str(reason or "").strip()[:300],
            "k8s_sync": k8s_sync,
            "evacuated_job_ids": evacuated_jobs,
            "finalized_equipment_logs_count": finalized_logs_count,
            "updated_by": actor,
            "updated_at": _now_iso(),
        }
        with self._lock:
            self._store.put(
                _NS_NODE_MAINT,
                self._mkey(tenant_id, cluster_id, node_name),
                rec,
                tenant_id=tenant_id,
            )
        return rec

    def get_zombie_policy(self, tenant_id: str) -> dict[str, Any]:
        rec = self._store.get(_NS_ZOMBIE_POLICY, tenant_id)
        if rec is None:
            return {
                "tenant_id": tenant_id,
                "enabled": True,
                "warn_idle_minutes": 30,
                "reclaim_idle_minutes": 60,
                "sm_threshold_pct": 5.0,
                "exempt_tags": ["keep-alive", "interactive-debug"],
                "auto_checkpoint": True,
                "updated_at": None,
            }
        return dict(rec)

    def set_zombie_policy(
        self,
        tenant_id: str,
        *,
        enabled: bool | None = None,
        warn_idle_minutes: int | None = None,
        reclaim_idle_minutes: int | None = None,
        sm_threshold_pct: float | None = None,
        exempt_tags: list[str] | None = None,
        auto_checkpoint: bool | None = None,
        actor: str = "admin",
    ) -> dict[str, Any]:
        cur = self.get_zombie_policy(tenant_id)
        if enabled is not None:
            cur["enabled"] = bool(enabled)
        if warn_idle_minutes is not None:
            cur["warn_idle_minutes"] = max(1, int(warn_idle_minutes))
        if reclaim_idle_minutes is not None:
            cur["reclaim_idle_minutes"] = max(
                cur["warn_idle_minutes"] + 1, int(reclaim_idle_minutes)
            )
        if sm_threshold_pct is not None:
            cur["sm_threshold_pct"] = round(max(0.0, min(100.0, float(sm_threshold_pct))), 2)
        if exempt_tags is not None:
            cur["exempt_tags"] = sorted(
                {str(t).strip().lower() for t in exempt_tags if str(t).strip()}
            )
        if auto_checkpoint is not None:
            cur["auto_checkpoint"] = bool(auto_checkpoint)
        cur["updated_by"] = actor
        cur["updated_at"] = _now_iso()
        with self._lock:
            self._store.put(_NS_ZOMBIE_POLICY, tenant_id, cur, tenant_id=tenant_id)
        return dict(cur)

    def run_zombie_reaper(
        self,
        *,
        tenant_id: str,
        actor: str = "admin",
        dry_run: bool = False,
        idle_observations: list[dict[str, Any]] | None = None,
        scheduler_engine: Any = None,
        workspace_manager: Any = None,
        node_governance_manager: Any = None,
        notification_manager: Any = None,
    ) -> dict[str, Any]:
        policy = self.get_zombie_policy(tenant_id)
        warn_min = int(policy["warn_idle_minutes"])
        reclaim_min = int(policy["reclaim_idle_minutes"])
        sm_thresh = float(policy["sm_threshold_pct"])
        exempt_set = {str(t).strip().lower() for t in (policy.get("exempt_tags") or [])}

        # Build candidate observations
        candidates: list[dict[str, Any]] = []
        if idle_observations is not None:
            candidates = list(idle_observations)
        else:
            now = datetime.now(UTC)
            if scheduler_engine is not None and hasattr(scheduler_engine, "list_jobs"):
                for j in scheduler_engine.list_jobs(tenant_id=tenant_id):
                    if j.get("state") != "Running" or int(j.get("gpus") or 0) <= 0:
                        continue
                    idle_m = float(j.get("idle_minutes") or 0.0)
                    sm_u = float(j.get("observed_sm_util_pct") or 100.0)
                    candidates.append(
                        {
                            "kind": "job",
                            "ref_id": str(j.get("id") or j.get("job_id")),
                            "owner": str(j.get("owner_id") or ""),
                            "gpus": int(j.get("gpus") or 0),
                            "idle_minutes": idle_m,
                            "sm_util_pct": sm_u,
                            "tags": list(j.get("tags") or [])
                            + list(j.get("required_node_tags") or []),
                            "cluster_id": str(j.get("cluster_id") or ""),
                        }
                    )
            if workspace_manager is not None and hasattr(workspace_manager, "list_workspaces"):
                for w in workspace_manager.list_workspaces(tenant_id=tenant_id):
                    if w.get("status") != "Running" or int(w.get("gpus") or 0) <= 0:
                        continue
                    created = str(w.get("created_at") or "")
                    age_m = 0.0
                    try:
                        age_m = max(
                            0.0, (now - datetime.fromisoformat(created)).total_seconds() / 60.0
                        )
                    except Exception:
                        age_m = 0.0
                    candidates.append(
                        {
                            "kind": "workspace",
                            "ref_id": str(w.get("id")),
                            "owner": str(w.get("owner") or ""),
                            "gpus": int(w.get("gpus") or 0),
                            "idle_minutes": float(w.get("idle_minutes") or 0.0)
                            if "idle_minutes" in w
                            else 0.0,
                            "age_minutes": round(age_m, 1),
                            "sm_util_pct": float(w.get("observed_sm_util_pct") or 100.0),
                            "tags": list(w.get("required_node_tags") or []),
                            "cluster_id": str(w.get("cluster_id") or ""),
                        }
                    )

        warned: list[dict[str, Any]] = []
        reclaimed: list[dict[str, Any]] = []
        exempted: list[dict[str, Any]] = []
        reclaimed_gpus = 0

        for cand in candidates:
            sm_util = float(cand.get("sm_util_pct") or 0.0)
            idle_m = float(cand.get("idle_minutes") or 0.0)
            ref_id = str(cand.get("ref_id") or "")
            kind = str(cand.get("kind") or "job")
            tags = {str(t).strip().lower() for t in (cand.get("tags") or [])}
            if sm_util > sm_thresh or idle_m < warn_min:
                continue

            if tags & exempt_set:
                exempted.append(
                    {
                        "kind": kind,
                        "ref_id": ref_id,
                        "owner": cand.get("owner", ""),
                        "idle_minutes": idle_m,
                        "matched_exempt_tags": sorted(tags & exempt_set),
                    }
                )
                continue

            if idle_m >= reclaim_min:
                action_item = {
                    "stage": "reclaim_stage_2",
                    "kind": kind,
                    "ref_id": ref_id,
                    "owner": cand.get("owner", ""),
                    "gpus": int(cand.get("gpus") or 0),
                    "idle_minutes": idle_m,
                    "sm_util_pct": sm_util,
                    "checkpoint_triggered": bool(policy.get("auto_checkpoint", True)),
                    "dry_run": dry_run,
                    "equipment_logs_finalized": [],
                }
                if not dry_run:
                    if kind == "job" and scheduler_engine is not None:
                        with scheduler_engine._lock:
                            doc = scheduler_engine._store.get("v2_3_priority_queue", ref_id)
                            if doc is not None and doc.get("tenant_id") == tenant_id:
                                doc["state"] = "ReclaimedIdle"
                                doc["checkpoint_triggered"] = bool(
                                    policy.get("auto_checkpoint", True)
                                )
                                doc["reclaimed_reason"] = (
                                    f"Zombie GPU Reaper Stage 2: idle {idle_m:.0f}m (SM {sm_util:.1f}%)"
                                )
                                doc["reclaimed_at"] = _now_iso()
                                scheduler_engine._store.put(
                                    "v2_3_priority_queue", ref_id, doc, tenant_id=tenant_id
                                )
                    elif (
                        kind == "workspace"
                        and workspace_manager is not None
                        and hasattr(workspace_manager, "delete_workspace")
                    ):
                        try:
                            workspace_manager.delete_workspace(tenant_id, ref_id)
                        except Exception:
                            pass
                    if node_governance_manager is not None and hasattr(
                        node_governance_manager, "auto_finalize_by_ref"
                    ):
                        closed_n = node_governance_manager.auto_finalize_by_ref(
                            tenant_id=tenant_id,
                            job_id=ref_id if kind == "job" else None,
                            workspace_id=ref_id if kind == "workspace" else None,
                        )
                        action_item["equipment_logs_finalized_count"] = int(closed_n or 0)
                    if notification_manager is not None and hasattr(
                        notification_manager, "dispatch_event"
                    ):
                        try:
                            notification_manager.dispatch_event(
                                tenant_id=tenant_id,
                                event_type="zombie_gpu_reclaimed",
                                payload=action_item,
                            )
                        except Exception:
                            pass
                reclaimed.append(action_item)
                reclaimed_gpus += int(cand.get("gpus") or 0)
            else:
                warn_item = {
                    "stage": "warn_stage_1",
                    "kind": kind,
                    "ref_id": ref_id,
                    "owner": cand.get("owner", ""),
                    "gpus": int(cand.get("gpus") or 0),
                    "idle_minutes": idle_m,
                    "sm_util_pct": sm_util,
                    "reclaim_in_minutes": round(max(0.0, reclaim_min - idle_m), 1),
                    "dry_run": dry_run,
                }
                if (
                    not dry_run
                    and notification_manager is not None
                    and hasattr(notification_manager, "dispatch_event")
                ):
                    try:
                        notification_manager.dispatch_event(
                            tenant_id=tenant_id,
                            event_type="zombie_gpu_warning",
                            payload=warn_item,
                        )
                    except Exception:
                        pass
                warned.append(warn_item)

        run_id = f"zreap_{uuid4().hex[:10]}"
        run_rec = {
            "run_id": run_id,
            "tenant_id": tenant_id,
            "executed_by": actor,
            "executed_at": _now_iso(),
            "dry_run": dry_run,
            "policy": policy,
            "scanned_count": len(candidates),
            "warned_count": len(warned),
            "reclaimed_count": len(reclaimed),
            "exempted_count": len(exempted),
            "reclaimed_gpus": reclaimed_gpus,
            "warned": warned,
            "reclaimed": reclaimed,
            "exempted": exempted,
        }
        with self._lock:
            self._store.put(_NS_ZOMBIE_HISTORY, run_id, run_rec, tenant_id=tenant_id)
        return run_rec

    def list_zombie_history(self, tenant_id: str, *, limit: int = 20) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_ZOMBIE_HISTORY, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("executed_at", "")), reverse=True)
        return rows[: max(1, min(100, int(limit)))]


def inspect_cluster_cert_expiry(cluster_registry: Any, tenant_id: str) -> dict[str, Any]:
    """Inspect all registered clusters' X.509 client certificates for upcoming expiration."""
    clusters = cluster_registry.list_clusters(tenant_id) if cluster_registry is not None else []
    items: list[dict[str, Any]] = []
    counts = {"ok": 0, "warn": 0, "critical": 0, "expired": 0, "token_auth": 0, "unknown": 0}
    for c in clusters:
        cid = str(c.get("id") or "")
        cname = str(c.get("name") or cid)
        auth_mode = str(c.get("auth_mode") or "none")
        entry: dict[str, Any] = {
            "cluster_id": cid,
            "cluster_name": cname,
            "auth_mode": auth_mode,
            "server": c.get("server", ""),
            "not_after": None,
            "days_remaining": None,
            "severity": "unknown",
            "message": "",
        }
        conn = (
            cluster_registry.get_decrypted_connection(tenant_id, cid) if cluster_registry else None
        )
        cert_b64 = str(
            (conn or {}).get("client_cert_data")
            or (conn or {}).get("client_certificate_data")
            or ""
        ).strip()
        if not cert_b64:
            if auth_mode in {"token", "bearer"} or (conn or {}).get("token"):
                entry["severity"] = "token_auth"
                entry["message"] = "Bearer token auth (no X.509 client certificate)"
            else:
                entry["severity"] = "unknown"
                entry["message"] = "No inline client-certificate-data present"
        else:
            try:
                pem_bytes = base64.b64decode(cert_b64)
            except Exception:
                pem_bytes = cert_b64.encode("utf-8")
            parsed = parse_pem_cert_expiry(pem_bytes)
            if not parsed.get("parsed"):
                entry["severity"] = "unknown"
                entry["message"] = str(parsed.get("error") or "Certificate parse error")
            else:
                days_rem = int(parsed["days_remaining"])
                entry["not_after"] = parsed["not_after"]
                entry["days_remaining"] = days_rem
                entry["subject"] = parsed.get("subject", "")
                if days_rem <= 0:
                    entry["severity"] = "expired"
                    entry["message"] = (
                        f"Certificate EXPIRED ({abs(days_rem)}d ago) — renew kubeconfig immediately"
                    )
                elif days_rem <= 7:
                    entry["severity"] = "critical"
                    entry["message"] = f"CRITICAL: Expires in D-{days_rem} days"
                elif days_rem <= 30:
                    entry["severity"] = "warn"
                    entry["message"] = f"WARNING: Expires in D-{days_rem} days"
                else:
                    entry["severity"] = "ok"
                    entry["message"] = f"Healthy (D-{days_rem} days remaining)"
        sev = str(entry["severity"])
        counts[sev] = counts.get(sev, 0) + 1
        items.append(entry)

    return {
        "checked_at": _now_iso(),
        "total_clusters": len(items),
        "counts": counts,
        "has_alerts": (counts["expired"] + counts["critical"] + counts["warn"]) > 0,
        "items": items,
    }


def register_grants_and_admin_ops_routes(
    app,
    uow,
    run,
    token,
    *,
    state_store: PlatformStateStore | None = None,
):
    vol_files_mgr = VolumeFileBrowserManager(state_store=state_store)
    grant_mgr = ResearchGrantManager(state_store=state_store)
    ops_mgr = AdminOpsStabilityManager(state_store=state_store)
    app.state.volume_file_browser_manager = vol_files_mgr
    app.state.research_grant_manager = grant_mgr
    app.state.admin_ops_stability_manager = ops_mgr

    def _auth(authorization: str | None, *, scope: str = "monitoring:read") -> tuple[str, str]:
        return authenticate_actor_or_api_key(
            uow,
            run,
            token,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope=scope,
        )

    def _is_actor_admin(tid: str, actor: str) -> bool:
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        if gr_mgr is None:
            return True
        eff = gr_mgr.resolve_effective(
            tenant_id=tid,
            owner_id=actor,
            user_account_manager=getattr(app.state, "user_account_manager", None),
        )
        return bool(eff.get("is_admin"))

    def _check_volume_access(
        tid: str, vol_id: str, actor: str
    ) -> tuple[dict[str, Any] | None, JSONResponse | None]:
        vmgr = getattr(app.state, "volume_manager", None)
        if vmgr is None:
            return None, JSONResponse(
                status_code=503, content={"error": "VolumeManagerUnavailable"}
            )
        vol = vmgr.get_volume(tid, vol_id)
        if vol is None:
            return None, JSONResponse(
                status_code=404, content={"error": f"Volume '{vol_id}' not found"}
            )
        owner = str(vol.get("owner") or vol.get("created_by") or "")
        if not _is_actor_admin(tid, actor) and owner and owner != actor:
            return None, JSONResponse(status_code=403, content={"error": "VolumeAccessDenied"})
        return vol, None

    # ── 1) Zero-SSH Managed Volume File Browser ─────────────────────────

    @app.get("/api/v1/volumes/{vol_id}/files", include_in_schema=False)
    def list_or_read_volume_files_route(
        vol_id: str,
        path: str | None = Query(default=None),
        download: bool = Query(default=False),
        authorization: str | None = Header(default=None),
    ):
        tid, actor = _auth(authorization, scope="monitoring:read")
        vol, err = _check_volume_access(tid, vol_id, actor)
        if err is not None:
            return err
        assert vol is not None
        canonical_id = str(vol.get("id") or vol_id)
        if path:
            try:
                rec = vol_files_mgr.get_file(tenant_id=tid, volume_id=canonical_id, rel_path=path)
            except ValueError as exc:
                return JSONResponse(status_code=400, content={"error": str(exc)})
            if rec is None:
                return JSONResponse(
                    status_code=404, content={"error": f"File '{path}' not found in volume"}
                )
            raw = base64.b64decode(rec["content_base64"])
            if download:
                fname = str(rec["path"]).rsplit("/", 1)[-1]
                return Response(
                    content=raw,
                    media_type=str(rec.get("content_type") or "application/octet-stream"),
                    headers={"Content-Disposition": f'attachment; filename="{fname}"'},
                )
            text_preview: str | None = None
            try:
                text_preview = raw.decode("utf-8")
            except UnicodeDecodeError:
                text_preview = None
            return {
                "volume_id": canonical_id,
                "path": rec["path"],
                "size_bytes": rec["size_bytes"],
                "sha256": rec["sha256"],
                "content_type": rec["content_type"],
                "content_text": text_preview,
                "content_base64": rec["content_base64"],
                "updated_by": rec["updated_by"],
                "updated_at": rec["updated_at"],
            }
        files = vol_files_mgr.list_files(tenant_id=tid, volume_id=canonical_id)
        return {
            "volume_id": canonical_id,
            "volume_name": vol.get("name", canonical_id),
            "count": len(files),
            "total_bytes": sum(int(f["size_bytes"]) for f in files),
            "files": files,
        }

    @app.post("/api/v1/volumes/{vol_id}/files", include_in_schema=False)
    async def upload_volume_file_route(
        vol_id: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, actor = _auth(authorization, scope="workloads:submit")
        vol, err = _check_volume_access(tid, vol_id, actor)
        if err is not None:
            return err
        assert vol is not None
        body = await request.json()
        rel_path = str(body.get("path") or "").strip()
        if "content_base64" in body and body["content_base64"] is not None:
            try:
                raw_bytes = base64.b64decode(str(body["content_base64"]))
            except Exception as exc:
                return JSONResponse(
                    status_code=400, content={"error": f"Invalid base64 content: {exc}"}
                )
        else:
            raw_bytes = str(body.get("content") or "").encode("utf-8")
        try:
            meta = vol_files_mgr.put_file(
                tenant_id=tid,
                volume_id=str(vol.get("id") or vol_id),
                rel_path=rel_path,
                content_bytes=raw_bytes,
                content_type=str(body.get("content_type") or "text/plain; charset=utf-8"),
                actor=actor,
            )
        except ValueError as exc:
            return JSONResponse(status_code=400, content={"error": str(exc)})
        return JSONResponse(status_code=201, content=meta)

    @app.delete("/api/v1/volumes/{vol_id}/files", include_in_schema=False)
    def delete_volume_file_route(
        vol_id: str,
        path: str = Query(...),
        authorization: str | None = Header(default=None),
    ):
        tid, actor = _auth(authorization, scope="workloads:submit")
        vol, err = _check_volume_access(tid, vol_id, actor)
        if err is not None:
            return err
        assert vol is not None
        try:
            deleted = vol_files_mgr.delete_file(
                tenant_id=tid, volume_id=str(vol.get("id") or vol_id), rel_path=path
            )
        except ValueError as exc:
            return JSONResponse(status_code=400, content={"error": str(exc)})
        if not deleted:
            return JSONResponse(status_code=404, content={"error": f"File '{path}' not found"})
        return {"deleted": True, "volume_id": str(vol.get("id") or vol_id), "path": path}

    # ── 2) Research Grants (`과제`) Registry & Compliance Reporting ─────

    @app.get("/api/v1/grants", include_in_schema=False)
    def list_grants_route(authorization: str | None = Header(default=None)):
        tid, _actor = _auth(authorization, scope="monitoring:read")
        items = grant_mgr.list_grants(tid)
        return {"count": len(items), "grants": items}

    @app.post("/api/v1/grants", include_in_schema=False)
    async def upsert_grant_route(
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, actor = _auth(authorization, scope="workloads:submit")
        body = await request.json()
        try:
            rec = grant_mgr.upsert_grant(
                tenant_id=tid,
                grant_code=str(body.get("grant_code") or ""),
                title=str(body.get("title") or ""),
                pi_name=str(body.get("pi_name") or ""),
                funding_agency=str(body.get("funding_agency") or "IITP"),
                team_id=str(body.get("team_id") or ""),
                budget_microcredits=int(body.get("budget_microcredits") or 0),
                gpu_hours_quota=float(body.get("gpu_hours_quota") or 0.0),
                start_date=str(body.get("start_date") or ""),
                end_date=str(body.get("end_date") or ""),
                description=str(body.get("description") or ""),
                actor=actor,
            )
        except ValueError as exc:
            return JSONResponse(status_code=400, content={"error": str(exc)})
        return JSONResponse(status_code=201, content=rec)

    @app.delete("/api/v1/grants/{grant_code}", include_in_schema=False)
    def delete_grant_route(
        grant_code: str,
        authorization: str | None = Header(default=None),
    ):
        tid, _actor = _auth(authorization, scope="ops:admin")
        ok = grant_mgr.delete_grant(tid, grant_code)
        if not ok:
            return JSONResponse(
                status_code=404, content={"error": f"Grant '{grant_code}' not found"}
            )
        return {"deleted": True, "grant_code": grant_code}

    @app.get("/api/v1/grants/{grant_code}/report", include_in_schema=False)
    def grant_report_route(
        grant_code: str,
        fmt: str = Query(default="json"),
        authorization: str | None = Header(default=None),
    ):
        tid, _actor = _auth(authorization, scope="monitoring:read")
        try:
            report = grant_mgr.build_grant_report(
                tenant_id=tid,
                grant_code=grant_code,
                scheduler_engine=getattr(app.state, "scheduler_engine", None),
                workspace_manager=getattr(app.state, "live_workspace_manager", None),
                node_governance_manager=getattr(app.state, "node_governance_manager", None),
            )
        except KeyError as exc:
            return JSONResponse(status_code=404, content={"error": str(exc)})

        out_fmt = fmt.strip().lower()
        if out_fmt == "xlsx":
            eq_rows = list(report.get("equipment_logs") or [])
            if not eq_rows:
                s = report["summary"]
                g = report["grant"]
                eq_rows = [
                    {
                        "log_id": f"grant-summary-{grant_code}",
                        "values": {
                            "user_name": g.get("pi_name") or "PI",
                            "org_name": g.get("funding_agency") or "KETI",
                            "usage_details": (
                                f"[{grant_code}] {g.get('title')} — "
                                f"Jobs: {s['total_jobs']}, Workspaces: {s['total_workspaces']}, "
                                f"GPU-hrs: {s['total_gpu_hours']}, Spend: {s['estimated_spend_microcredits']} uC"
                            ),
                            "usage_hours": s["total_gpu_hours"],
                            "usage_fee_krw": s["estimated_spend_microcredits"],
                        },
                    }
                ]
            xlsx_bytes = build_itube_xlsx_bytes(eq_rows)
            return Response(
                content=xlsx_bytes,
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                headers={
                    "Content-Disposition": f'attachment; filename="grant_{grant_code}_report.xlsx"'
                },
            )
        if out_fmt == "csv":
            buf = io.StringIO()
            writer = csv.writer(buf)
            g = report["grant"]
            s = report["summary"]
            writer.writerow(
                [
                    "grant_code",
                    "title",
                    "funding_agency",
                    "pi_name",
                    "total_jobs",
                    "total_workspaces",
                    "total_equipment_logs",
                    "total_gpu_hours",
                    "total_cpu_hours",
                    "estimated_spend_microcredits",
                    "budget_microcredits",
                    "budget_utilization_pct",
                ]
            )
            writer.writerow(
                [
                    g["grant_code"],
                    g["title"],
                    g.get("funding_agency", ""),
                    g.get("pi_name", ""),
                    s["total_jobs"],
                    s["total_workspaces"],
                    s["total_equipment_logs"],
                    s["total_gpu_hours"],
                    s["total_cpu_hours"],
                    s["estimated_spend_microcredits"],
                    s["budget_microcredits"],
                    s["budget_utilization_pct"],
                ]
            )
            return Response(
                content=buf.getvalue().encode("utf-8-sig"),
                media_type="text/csv; charset=utf-8",
                headers={
                    "Content-Disposition": f'attachment; filename="grant_{grant_code}_report.csv"'
                },
            )
        return report

    # ── 3) Unified Admin Approval Inbox ─────────────────────────────────

    @app.get("/api/v1/admin/inbox", include_in_schema=False)
    def admin_inbox_route(authorization: str | None = Header(default=None)):
        tid, _actor = _auth(authorization, scope="ops:admin")
        items: list[dict[str, Any]] = []

        sched = getattr(app.state, "scheduler_engine", None)
        if sched is not None and hasattr(sched, "list_jobs"):
            for j in sched.list_jobs(tenant_id=tid):
                if j.get("state") == "PendingApproval":
                    items.append(
                        {
                            "kind": "job",
                            "item_id": str(j.get("id") or j.get("job_id")),
                            "title": f"Job: {j.get('name') or j.get('id') or j.get('job_id')}",
                            "requester": str(j.get("owner_id") or ""),
                            "summary": f"{j.get('gpus', 0)} GPUs · {j.get('cluster_id') or 'auto'} · prio {j.get('priority', 50)}",
                            "created_at": str(j.get("created_at") or ""),
                            "details": {
                                "gpus": j.get("gpus", 0),
                                "cluster_id": j.get("cluster_id"),
                                "grant_code": j.get("grant_code"),
                            },
                        }
                    )

        qmgr = getattr(app.state, "quota_request_manager", None)
        if qmgr is not None and hasattr(qmgr, "list_requests"):
            for q in qmgr.list_requests(tid, status="Pending"):
                items.append(
                    {
                        "kind": "quota",
                        "item_id": str(q.get("id") or q.get("request_id")),
                        "title": f"Quota Boost: +{q.get('extra_gpus', q.get('requested_extra_gpus', 0))} GPUs ({q.get('duration_hours', 24)}h)",
                        "requester": str(q.get("requester") or ""),
                        "summary": str(
                            q.get("justification")
                            or q.get("reason")
                            or "Temporary GPU quota increase"
                        ),
                        "created_at": str(q.get("created_at") or ""),
                        "details": q,
                    }
                )

        inv_mgr = getattr(app.state, "invoice_topup_manager", None)
        if inv_mgr is not None and hasattr(inv_mgr, "list_topups"):
            for t in inv_mgr.list_topups(tid):
                if str(t.get("status") or "").lower() == "pending":
                    items.append(
                        {
                            "kind": "topup",
                            "item_id": str(t.get("id")),
                            "title": f"Credit Top-Up: +{int(t.get('amount_microcredits') or 0):,} uC ({t.get('team_id', '')})",
                            "requester": str(t.get("requester") or ""),
                            "summary": str(t.get("reason") or "Team budget top-up request"),
                            "created_at": str(t.get("created_at") or ""),
                            "details": t,
                        }
                    )

        items.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        counts = {
            "total": len(items),
            "job": sum(1 for x in items if x["kind"] == "job"),
            "quota": sum(1 for x in items if x["kind"] == "quota"),
            "topup": sum(1 for x in items if x["kind"] == "topup"),
        }
        return {"counts": counts, "items": items}

    @app.post("/api/v1/admin/inbox/{kind}/{item_id}/decide", include_in_schema=False)
    async def admin_inbox_decide_route(
        kind: str,
        item_id: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, actor = _auth(authorization, scope="ops:admin")
        body = await request.json()
        decision = str(body.get("decision") or "").strip().lower()
        if decision not in {"approve", "reject"}:
            return JSONResponse(
                status_code=400, content={"error": "decision must be 'approve' or 'reject'"}
            )
        note = str(body.get("note") or "").strip()
        force_admin = bool(body.get("force_admin", True))
        k = kind.strip().lower()

        try:
            if k == "job":
                sched = getattr(app.state, "scheduler_engine", None)
                if sched is None:
                    return JSONResponse(
                        status_code=503, content={"error": "SchedulerEngineUnavailable"}
                    )
                res = sched.decide_approval(
                    item_id,
                    tenant_id=tid,
                    approver_id=actor,
                    approved=(decision == "approve"),
                    note=note,
                    force_admin=force_admin,
                )
                return {"kind": "job", "decision": decision, "result": res}
            if k == "quota":
                qmgr = getattr(app.state, "quota_request_manager", None)
                if qmgr is None:
                    return JSONResponse(
                        status_code=503, content={"error": "QuotaRequestManagerUnavailable"}
                    )
                res = qmgr.decide_request(
                    tenant_id=tid,
                    request_id=item_id,
                    approver=actor,
                    decision=decision,
                    note=note,
                    enforce_four_eyes=not force_admin,
                )
                return {"kind": "quota", "decision": decision, "result": res}
            if k == "topup":
                inv_mgr = getattr(app.state, "invoice_topup_manager", None)
                if inv_mgr is None:
                    return JSONResponse(
                        status_code=503, content={"error": "InvoiceTopupManagerUnavailable"}
                    )
                res = inv_mgr.decide_topup(
                    tenant_id=tid,
                    req_id=item_id,
                    approver=actor,
                    decision=decision,
                    budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
                )
                return {"kind": "topup", "decision": decision, "result": res}
            return JSONResponse(
                status_code=400, content={"error": f"Unsupported inbox kind '{kind}'"}
            )
        except KeyError as exc:
            return JSONResponse(status_code=404, content={"error": str(exc)})
        except PermissionError as exc:
            return JSONResponse(status_code=403, content={"error": str(exc)})
        except ValueError as exc:
            return JSONResponse(status_code=400, content={"error": str(exc)})

    # ── 4) Node Maintenance Workflow (Cordon / Safe Drain / Uncordon) ───

    @app.get("/api/v1/clusters/{cluster_id}/nodes/maintenance", include_in_schema=False)
    def list_node_maintenance_route(
        cluster_id: str,
        authorization: str | None = Header(default=None),
    ):
        tid, _actor = _auth(authorization, scope="monitoring:read")
        rows = ops_mgr.list_maintenance_states(tid, cluster_id=cluster_id)
        return {"cluster_id": cluster_id, "count": len(rows), "nodes": rows}

    @app.post(
        "/api/v1/clusters/{cluster_id}/nodes/{node_name}/maintenance", include_in_schema=False
    )
    async def node_maintenance_route(
        cluster_id: str,
        node_name: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, actor = _auth(authorization, scope="ops:admin")
        body = await request.json()
        try:
            rec = ops_mgr.set_node_maintenance(
                tenant_id=tid,
                cluster_id=cluster_id,
                node_name=node_name,
                action=str(body.get("action") or ""),
                reason=str(body.get("reason") or ""),
                actor=actor,
                cluster_registry=getattr(app.state, "cluster_registry", None),
                scheduler_engine=getattr(app.state, "scheduler_engine", None),
                node_governance_manager=getattr(app.state, "node_governance_manager", None),
            )
        except ValueError as exc:
            return JSONResponse(status_code=400, content={"error": str(exc)})
        return rec

    # ── 5) Kubeconfig X.509 Client Cert Expiry Monitor ──────────────────

    @app.get("/api/v1/clusters/cert-expiry", include_in_schema=False)
    def cluster_cert_expiry_route(authorization: str | None = Header(default=None)):
        tid, _actor = _auth(authorization, scope="ops:admin")
        return inspect_cluster_cert_expiry(getattr(app.state, "cluster_registry", None), tid)

    # ── 6) 2-Stage Zombie GPU Auto-Reaper ───────────────────────────────

    @app.get("/api/v1/ops/zombie-reaper/policy", include_in_schema=False)
    def get_zombie_policy_route(authorization: str | None = Header(default=None)):
        tid, _actor = _auth(authorization, scope="monitoring:read")
        return ops_mgr.get_zombie_policy(tid)

    @app.put("/api/v1/ops/zombie-reaper/policy", include_in_schema=False)
    async def put_zombie_policy_route(
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, actor = _auth(authorization, scope="ops:admin")
        body = await request.json()
        return ops_mgr.set_zombie_policy(
            tid,
            enabled=body.get("enabled"),
            warn_idle_minutes=body.get("warn_idle_minutes"),
            reclaim_idle_minutes=body.get("reclaim_idle_minutes"),
            sm_threshold_pct=body.get("sm_threshold_pct"),
            exempt_tags=body.get("exempt_tags"),
            auto_checkpoint=body.get("auto_checkpoint"),
            actor=actor,
        )

    @app.post("/api/v1/ops/zombie-reaper/run", include_in_schema=False)
    async def run_zombie_reaper_route(
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, actor = _auth(authorization, scope="ops:admin")
        try:
            body = await request.json()
        except Exception:
            body = {}
        return ops_mgr.run_zombie_reaper(
            tenant_id=tid,
            actor=actor,
            dry_run=bool(body.get("dry_run", False)),
            idle_observations=body.get("idle_observations"),
            scheduler_engine=getattr(app.state, "scheduler_engine", None),
            workspace_manager=getattr(app.state, "live_workspace_manager", None),
            node_governance_manager=getattr(app.state, "node_governance_manager", None),
            notification_manager=getattr(app.state, "notification_preference_manager", None),
        )

    @app.get("/api/v1/ops/zombie-reaper/history", include_in_schema=False)
    def zombie_history_route(
        limit: int = Query(default=20),
        authorization: str | None = Header(default=None),
    ):
        tid, _actor = _auth(authorization, scope="ops:admin")
        rows = ops_mgr.list_zombie_history(tid, limit=limit)
        return {"count": len(rows), "runs": rows}

    return vol_files_mgr, grant_mgr, ops_mgr
