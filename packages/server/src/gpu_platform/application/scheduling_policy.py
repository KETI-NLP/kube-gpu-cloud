"""Pluggable Scheduling Policy Engine, Priority Queue, Emergency Expedite, Preempt-and-Auto-Resume, Aging, Approval Gate & Queue Explainer."""

from __future__ import annotations

import math
import threading
import time
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

from fastapi import Header, Query, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore
from gpu_platform.transport.enforcement import authenticate_actor_or_api_key

_NS_POLICY = "v2_3_sched_policy"
_NS_JOBS = "v2_3_priority_queue"
_NS_DECAY = "v2_3_team_usage_decay"

SUPPORTED_ALGORITHMS = frozenset({"fifo", "priority", "drf", "fair_share_decay", "sjf_fast_lane"})
SUPPORTED_PLACEMENTS = frozenset({"bin_pack", "spread"})
TIER_BASE_SCORE: dict[str, float] = {
    "emergency": 1000.0,
    "high": 500.0,
    "normal": 200.0,
    "spot": 50.0,
}

DEFAULT_POLICY: dict[str, Any] = {
    "algorithm": "priority",
    "placement_strategy": "bin_pack",
    "aging_points_per_minute": 1.5,
    "fair_share_half_life_hours": 24.0,
    "preemption_enabled": True,
    "preemption_immunity_seconds": 600,
    "require_checkpoint_for_preemption": True,
    "fast_lane_max_gpus": 2,
    "fast_lane_max_minutes": 30,
    "approval_gpu_threshold": 8,
    "approval_cost_threshold_uc": 500_000,
    "require_emergency_approval": False,
    "monthly_expedite_quota": 3,
}


class PluggableSchedulerEngine:
    """Durable policy-driven GPU job queue with Expedite, Preempt-and-Auto-Resume, Aging, Approval Gate & Replay."""

    def __init__(
        self,
        *,
        state_store: PlatformStateStore | None = None,
        metrics_registry=None,
    ) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )
        self._metrics = metrics_registry

    # --- Policy Configuration ---
    def get_policy(self, tenant_id: str) -> dict[str, Any]:
        stored = self._store.get(_NS_POLICY, tenant_id)
        merged = dict(DEFAULT_POLICY)
        if stored:
            merged.update(stored)
        merged["tenant_id"] = tenant_id
        return merged

    def set_policy(self, tenant_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        policy = self.get_policy(tenant_id)
        if "algorithm" in updates:
            alg = str(updates["algorithm"]).strip().lower()
            if alg not in SUPPORTED_ALGORITHMS:
                raise ValueError(
                    f"Unsupported algorithm '{alg}'; choose from {sorted(SUPPORTED_ALGORITHMS)}"
                )
            policy["algorithm"] = alg
        if "placement_strategy" in updates:
            ps = str(updates["placement_strategy"]).strip().lower()
            if ps not in SUPPORTED_PLACEMENTS:
                raise ValueError(
                    f"Unsupported placement_strategy '{ps}'; choose from {sorted(SUPPORTED_PLACEMENTS)}"
                )
            policy["placement_strategy"] = ps
        for float_key in ("aging_points_per_minute", "fair_share_half_life_hours"):
            if float_key in updates:
                val = float(updates[float_key])
                if val < 0:
                    raise ValueError(f"{float_key} must be >= 0")
                policy[float_key] = val
        for int_key in (
            "preemption_immunity_seconds",
            "fast_lane_max_gpus",
            "fast_lane_max_minutes",
            "approval_gpu_threshold",
            "approval_cost_threshold_uc",
            "monthly_expedite_quota",
        ):
            if int_key in updates:
                ival = int(updates[int_key])
                if ival < 0:
                    raise ValueError(f"{int_key} must be >= 0")
                policy[int_key] = ival
        for bool_key in (
            "preemption_enabled",
            "require_checkpoint_for_preemption",
            "require_emergency_approval",
        ):
            if bool_key in updates:
                policy[bool_key] = bool(updates[bool_key])
        policy["updated_at"] = datetime.now(UTC).isoformat()
        with self._lock:
            self._store.put(_NS_POLICY, tenant_id, policy, tenant_id=tenant_id)
        return policy

    # --- Team Historical Usage Decay & Expedite Pass Tracking ---
    def _decay_key(self, tenant_id: str, team_id: str) -> str:
        return f"{tenant_id}::{team_id}"

    def record_team_usage(
        self,
        *,
        tenant_id: str,
        team_id: str,
        gpu_hours: float,
        now_ts: float | None = None,
    ) -> dict[str, Any]:
        ts = time.time() if now_ts is None else float(now_ts)
        key = self._decay_key(tenant_id, team_id)
        policy = self.get_policy(tenant_id)
        half_life_s = max(60.0, float(policy["fair_share_half_life_hours"]) * 3600.0)
        with self._lock:
            doc = self._store.get(_NS_DECAY, key) or {
                "team_id": team_id,
                "decayed_gpu_hours": 0.0,
                "last_ts": ts,
                "expedite_counts": {},
            }
            elapsed = max(0.0, ts - float(doc.get("last_ts", ts)))
            decayed = float(doc.get("decayed_gpu_hours", 0.0)) * math.pow(
                0.5, elapsed / half_life_s
            )
            doc["decayed_gpu_hours"] = round(decayed + max(0.0, float(gpu_hours)), 4)
            doc["last_ts"] = ts
            self._store.put(_NS_DECAY, key, doc, tenant_id=tenant_id)
            return doc

    def effective_team_usage(
        self, tenant_id: str, team_id: str, *, half_life_hours: float, now_ts: float
    ) -> float:
        doc = self._store.get(_NS_DECAY, self._decay_key(tenant_id, team_id))
        if not doc:
            return 0.0
        half_life_s = max(60.0, half_life_hours * 3600.0)
        elapsed = max(0.0, now_ts - float(doc.get("last_ts", now_ts)))
        return float(doc.get("decayed_gpu_hours", 0.0)) * math.pow(0.5, elapsed / half_life_s)

    # --- Job Submission, Approval Gate & Replay ---
    def submit_job(
        self,
        *,
        tenant_id: str,
        owner_id: str,
        name: str,
        project_id: str = "default",
        team_id: str = "default",
        gpus: int = 1,
        cpus: int = 4,
        memory_gib: float = 32.0,
        priority_tier: str = "normal",
        estimated_minutes: float = 60.0,
        estimated_microcredits: int = 0,
        preemptible: bool | None = None,
        checkpoint_ready: bool = True,
        gpu_sku: str = "NVIDIA-H100-80GB",
        replay_manifest: dict[str, Any] | None = None,
        now_ts: float | None = None,
    ) -> dict[str, Any]:
        tier = priority_tier.strip().lower()
        if tier not in TIER_BASE_SCORE:
            raise ValueError(
                f"Unsupported priority_tier '{tier}'; choose from {sorted(TIER_BASE_SCORE)}"
            )
        if gpus < 1:
            raise ValueError("gpus must be >= 1")
        if not name.strip():
            raise ValueError("name is required")

        policy = self.get_policy(tenant_id)
        ts = time.time() if now_ts is None else float(now_ts)
        needs_approval = (
            (policy["approval_gpu_threshold"] > 0 and gpus >= policy["approval_gpu_threshold"])
            or (
                policy["approval_cost_threshold_uc"] > 0
                and estimated_microcredits >= policy["approval_cost_threshold_uc"]
            )
            or (tier == "emergency" and bool(policy["require_emergency_approval"]))
        )
        is_preemptible = (tier in {"spot", "normal"}) if preemptible is None else bool(preemptible)
        job_id = f"job_{uuid4().hex[:16]}"
        manifest = dict(replay_manifest or {})
        manifest.setdefault("gpu_sku", gpu_sku)
        manifest.setdefault("gpus", int(gpus))
        manifest.setdefault("cpus", int(cpus))
        manifest.setdefault("memory_gib", float(memory_gib))
        manifest.setdefault("captured_at", datetime.now(UTC).isoformat())

        doc: dict[str, Any] = {
            "id": job_id,
            "tenant_id": tenant_id,
            "owner_id": owner_id,
            "name": name.strip(),
            "project_id": project_id,
            "team_id": team_id,
            "gpus": int(gpus),
            "cpus": int(cpus),
            "memory_gib": float(memory_gib),
            "gpu_sku": gpu_sku,
            "priority_tier": tier,
            "expedited": False,
            "expedite_reason": "",
            "estimated_minutes": float(estimated_minutes),
            "estimated_microcredits": int(estimated_microcredits),
            "preemptible": is_preemptible,
            "checkpoint_ready": bool(checkpoint_ready),
            "last_checkpoint_id": f"ckpt-{job_id}-init" if checkpoint_ready else None,
            "preemption_count": 0,
            "immune_until": 0.0,
            "state": "PendingApproval" if needs_approval else "Queued",
            "approval_status": "pending" if needs_approval else "not_required",
            "assigned_nodes": [],
            "submitted_at_ts": ts,
            "submitted_at": datetime.fromtimestamp(ts, UTC).isoformat(),
            "started_at_ts": None,
            "completed_at_ts": None,
            "replay_manifest": manifest,
        }
        with self._lock:
            self._store.put(_NS_JOBS, job_id, doc, tenant_id=tenant_id)
        return doc

    def get_job(self, job_id: str, *, tenant_id: str) -> dict[str, Any] | None:
        doc = self._store.get(_NS_JOBS, job_id)
        if doc is None or str(doc.get("tenant_id")) != tenant_id:
            return None
        return doc

    def list_jobs(self, tenant_id: str, *, state: str | None = None) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_JOBS, tenant_id=tenant_id)
        if state:
            rows = [r for r in rows if r.get("state") == state]
        rows.sort(key=lambda r: float(r.get("submitted_at_ts", 0.0)))
        return rows

    def decide_approval(
        self,
        job_id: str,
        *,
        tenant_id: str,
        approver_id: str,
        approved: bool,
        note: str = "",
    ) -> dict[str, Any]:
        with self._lock:
            doc = self._store.get(_NS_JOBS, job_id)
            if doc is None or str(doc.get("tenant_id")) != tenant_id:
                raise KeyError("JobNotFound")
            if doc["state"] != "PendingApproval":
                raise ValueError(f"Job is in state '{doc['state']}', not PendingApproval")
            doc["approval_status"] = "approved" if approved else "rejected"
            doc["approved_by"] = approver_id
            doc["approval_note"] = note
            doc["state"] = "Queued" if approved else "Rejected"
            self._store.put(_NS_JOBS, job_id, doc, tenant_id=tenant_id)
            return doc

    def expedite_job(
        self,
        job_id: str,
        *,
        tenant_id: str,
        reason: str,
        force_admin: bool = False,
    ) -> dict[str, Any]:
        if not reason.strip():
            raise ValueError("Expedite reason is required for auditability")
        policy = self.get_policy(tenant_id)
        month_key = datetime.now(UTC).strftime("%Y-%m")
        with self._lock:
            doc = self._store.get(_NS_JOBS, job_id)
            if doc is None or str(doc.get("tenant_id")) != tenant_id:
                raise KeyError("JobNotFound")
            if doc["state"] not in {"Queued", "PausedByPreemption"}:
                raise ValueError(
                    f"Only Queued/PausedByPreemption jobs can be expedited (got {doc['state']})"
                )
            dkey = self._decay_key(tenant_id, str(doc["team_id"]))
            ddoc = self._store.get(_NS_DECAY, dkey) or {
                "team_id": doc["team_id"],
                "decayed_gpu_hours": 0.0,
                "last_ts": time.time(),
                "expedite_counts": {},
            }
            counts = dict(ddoc.get("expedite_counts") or {})
            used = int(counts.get(month_key, 0))
            limit = int(policy["monthly_expedite_quota"])
            if not force_admin and limit > 0 and used >= limit:
                raise PermissionError(
                    f"Monthly expedite quota exceeded for team '{doc['team_id']}' ({used}/{limit})"
                )
            counts[month_key] = used + 1
            ddoc["expedite_counts"] = counts
            self._store.put(_NS_DECAY, dkey, ddoc, tenant_id=tenant_id)

            doc["priority_tier"] = "emergency"
            doc["expedited"] = True
            doc["expedite_reason"] = reason.strip()
            doc["preemptible"] = False
            self._store.put(_NS_JOBS, job_id, doc, tenant_id=tenant_id)
            return {
                "job": doc,
                "monthly_expedites_used": used + 1,
                "monthly_expedite_quota": limit,
            }

    def replay_job(
        self,
        source_job_id: str,
        *,
        tenant_id: str,
        owner_id: str,
        new_name: str | None = None,
    ) -> dict[str, Any]:
        src = self.get_job(source_job_id, tenant_id=tenant_id)
        if src is None:
            raise KeyError("JobNotFound")
        manifest = dict(src.get("replay_manifest") or {})
        manifest["replayed_from_job_id"] = source_job_id
        return self.submit_job(
            tenant_id=tenant_id,
            owner_id=owner_id,
            name=new_name or f"{src['name']}-replay",
            project_id=str(src["project_id"]),
            team_id=str(src["team_id"]),
            gpus=int(src["gpus"]),
            cpus=int(src["cpus"]),
            memory_gib=float(src["memory_gib"]),
            priority_tier=str(src["priority_tier"]),
            estimated_minutes=float(src["estimated_minutes"]),
            estimated_microcredits=int(src["estimated_microcredits"]),
            gpu_sku=str(src["gpu_sku"]),
            replay_manifest=manifest,
        )

    # --- Multi-Algorithm Queue Scoring & Ranking ---
    def _score_job(
        self,
        job: dict[str, Any],
        *,
        policy: dict[str, Any],
        running_jobs: list[dict[str, Any]],
        cluster_totals: tuple[int, int, float],
        now_ts: float,
    ) -> tuple[float, dict[str, Any]]:
        alg = str(policy["algorithm"])
        wait_min = max(0.0, (now_ts - float(job["submitted_at_ts"])) / 60.0)
        aging_bonus = round(wait_min * float(policy["aging_points_per_minute"]), 3)
        resumed_bonus = 350.0 if job["state"] == "PausedByPreemption" else 0.0
        expedite_bonus = 500.0 if job.get("expedited") else 0.0
        tier_score = TIER_BASE_SCORE.get(str(job["priority_tier"]), 200.0)

        if alg == "fifo":
            # Earlier submissions score higher; expedite still jumps ahead
            base = max(0.0, 100_000.0 - (float(job["submitted_at_ts"]) % 100_000.0))
            total = base + expedite_bonus * 1000.0 + resumed_bonus * 10.0
            detail: dict[str, Any] = {
                "algorithm": alg,
                "fifo_base": round(base, 2),
                "expedite_bonus": expedite_bonus,
            }
        elif alg == "drf":
            tot_g, tot_c, tot_m = cluster_totals
            team = str(job["team_id"])
            team_g = sum(int(r["gpus"]) for r in running_jobs if r["team_id"] == team)
            team_c = sum(int(r["cpus"]) for r in running_jobs if r["team_id"] == team)
            team_m = sum(float(r["memory_gib"]) for r in running_jobs if r["team_id"] == team)
            dominant_share = max(
                team_g / max(1, tot_g),
                team_c / max(1, tot_c),
                team_m / max(1.0, tot_m),
            )
            # Lower dominant share => higher fairness priority
            drf_score = round((1.0 - min(1.0, dominant_share)) * 1000.0, 3)
            total = drf_score + tier_score * 0.5 + aging_bonus + resumed_bonus + expedite_bonus
            detail = {
                "algorithm": alg,
                "dominant_share": round(dominant_share, 4),
                "drf_score": drf_score,
                "aging_bonus": aging_bonus,
                "resumed_bonus": resumed_bonus,
            }
        elif alg == "fair_share_decay":
            eff_usage = self.effective_team_usage(
                str(job["tenant_id"]),
                str(job["team_id"]),
                half_life_hours=float(policy["fair_share_half_life_hours"]),
                now_ts=now_ts,
            )
            fs_score = round(1000.0 / (1.0 + eff_usage / 10.0), 3)
            total = fs_score + tier_score * 0.5 + aging_bonus + resumed_bonus + expedite_bonus
            detail = {
                "algorithm": alg,
                "decayed_team_gpu_hours": round(eff_usage, 3),
                "fair_share_score": fs_score,
                "aging_bonus": aging_bonus,
                "resumed_bonus": resumed_bonus,
            }
        elif alg == "sjf_fast_lane":
            is_fast = int(job["gpus"]) <= int(policy["fast_lane_max_gpus"]) and float(
                job["estimated_minutes"]
            ) <= float(policy["fast_lane_max_minutes"])
            fast_bonus = 600.0 if is_fast else 0.0
            sjf_score = round(300.0 / (1.0 + float(job["estimated_minutes"]) / 30.0), 3)
            total = (
                tier_score + fast_bonus + sjf_score + aging_bonus + resumed_bonus + expedite_bonus
            )
            detail = {
                "algorithm": alg,
                "fast_lane_qualified": is_fast,
                "sjf_score": sjf_score,
                "aging_bonus": aging_bonus,
                "resumed_bonus": resumed_bonus,
            }
        else:  # "priority"
            total = tier_score + aging_bonus + resumed_bonus + expedite_bonus
            detail = {
                "algorithm": "priority",
                "tier_score": tier_score,
                "aging_bonus": aging_bonus,
                "resumed_bonus": resumed_bonus,
                "expedite_bonus": expedite_bonus,
            }
        return round(total, 3), detail

    def rank_queue(
        self,
        tenant_id: str,
        *,
        cluster_total_gpus: int = 8,
        cluster_total_cpus: int = 128,
        cluster_total_memory_gib: float = 1024.0,
        now_ts: float | None = None,
    ) -> list[dict[str, Any]]:
        ts = time.time() if now_ts is None else float(now_ts)
        policy = self.get_policy(tenant_id)
        all_jobs = self.list_jobs(tenant_id)
        running = [j for j in all_jobs if j["state"] == "Running"]
        waiting = [j for j in all_jobs if j["state"] in {"Queued", "PausedByPreemption"}]
        ranked: list[tuple[float, float, dict[str, Any], dict[str, Any]]] = []
        for job in waiting:
            score, breakdown = self._score_job(
                job,
                policy=policy,
                running_jobs=running,
                cluster_totals=(cluster_total_gpus, cluster_total_cpus, cluster_total_memory_gib),
                now_ts=ts,
            )
            ranked.append((score, -float(job["submitted_at_ts"]), job, breakdown))
        ranked.sort(key=lambda item: (item[0], item[1]), reverse=True)
        out: list[dict[str, Any]] = []
        for pos, (score, _tie, job, breakdown) in enumerate(ranked, start=1):
            out.append(
                {
                    "position": pos,
                    "job_id": job["id"],
                    "name": job["name"],
                    "team_id": job["team_id"],
                    "priority_tier": job["priority_tier"],
                    "expedited": bool(job.get("expedited")),
                    "state": job["state"],
                    "gpus": job["gpus"],
                    "estimated_minutes": job["estimated_minutes"],
                    "score": score,
                    "score_breakdown": breakdown,
                }
            )
        return out

    # --- Dispatch + Preempt-and-Auto-Resume ---
    @staticmethod
    def _select_nodes(
        nodes: list[dict[str, Any]], *, gpus_needed: int, strategy: str
    ) -> list[tuple[dict[str, Any], int]] | None:
        total_free = sum(int(n["free_gpus"]) for n in nodes)
        if total_free < gpus_needed:
            return None
        # Single-node fit first when possible (preserves Gang locality)
        single_fits = [n for n in nodes if int(n["free_gpus"]) >= gpus_needed]
        if single_fits:
            if strategy == "bin_pack":
                chosen = min(single_fits, key=lambda n: (int(n["free_gpus"]), str(n["node"])))
            else:
                chosen = max(single_fits, key=lambda n: (int(n["free_gpus"]), str(n["node"])))
            return [(chosen, gpus_needed)]
        # Multi-node allocation
        ordered = sorted(
            [n for n in nodes if int(n["free_gpus"]) > 0],
            key=lambda n: int(n["free_gpus"]),
            reverse=(strategy == "spread"),
        )
        alloc: list[tuple[dict[str, Any], int]] = []
        rem = gpus_needed
        for n in ordered:
            take = min(int(n["free_gpus"]), rem)
            if take > 0:
                alloc.append((n, take))
                rem -= take
            if rem == 0:
                return alloc
        return None

    def dispatch_tick(
        self,
        tenant_id: str,
        *,
        cluster_nodes: list[dict[str, Any]],
        now_ts: float | None = None,
    ) -> dict[str, Any]:
        ts = time.time() if now_ts is None else float(now_ts)
        policy = self.get_policy(tenant_id)
        nodes: list[dict[str, Any]] = [
            {
                "node": str(n["node"]),
                "total_gpus": int(n["total_gpus"]),
                "free_gpus": int(n.get("free_gpus", n["total_gpus"])),
            }
            for n in cluster_nodes
        ]
        tot_g = sum(n["total_gpus"] for n in nodes)
        ranked = self.rank_queue(tenant_id, cluster_total_gpus=max(1, tot_g), now_ts=ts)

        dispatched: list[dict[str, Any]] = []
        preempted: list[dict[str, Any]] = []
        still_waiting: list[str] = []

        for entry in ranked:
            job = self.get_job(entry["job_id"], tenant_id=tenant_id)
            if job is None or job["state"] not in {"Queued", "PausedByPreemption"}:
                continue
            needed = int(job["gpus"])
            alloc = self._select_nodes(
                nodes, gpus_needed=needed, strategy=str(policy["placement_strategy"])
            )

            # Attempt checkpoint-safe preemption when higher-priority job cannot fit
            if alloc is None and bool(policy["preemption_enabled"]):
                req_rank = TIER_BASE_SCORE.get(str(job["priority_tier"]), 200.0)
                running = self.list_jobs(tenant_id, state="Running")
                victims = [
                    r
                    for r in running
                    if bool(r.get("preemptible", True))
                    and TIER_BASE_SCORE.get(str(r["priority_tier"]), 200.0) < req_rank
                    and float(r.get("immune_until", 0.0)) <= ts
                    and (
                        not bool(policy["require_checkpoint_for_preemption"])
                        or bool(r.get("checkpoint_ready"))
                    )
                ]
                victims.sort(
                    key=lambda r: (
                        TIER_BASE_SCORE.get(str(r["priority_tier"]), 200.0),
                        -float(r.get("started_at_ts") or 0.0),
                    )
                )
                deficit = needed - sum(n["free_gpus"] for n in nodes)
                chosen_victims: list[dict[str, Any]] = []
                freed = 0
                for v in victims:
                    chosen_victims.append(v)
                    freed += int(v["gpus"])
                    if freed >= deficit:
                        break
                if freed >= deficit:
                    node_by_name = {n["node"]: n for n in nodes}
                    for v in chosen_victims:
                        for an in v.get("assigned_nodes") or []:
                            target = node_by_name.get(str(an["node"]))
                            if target is not None:
                                target["free_gpus"] = min(
                                    target["total_gpus"], target["free_gpus"] + int(an["gpus"])
                                )
                        v["state"] = "PausedByPreemption"
                        v["preemption_count"] = int(v.get("preemption_count", 0)) + 1
                        v["last_checkpoint_id"] = f"ckpt-{v['id']}-preempt-{v['preemption_count']}"
                        v["assigned_nodes"] = []
                        v["paused_by_job_id"] = job["id"]
                        with self._lock:
                            self._store.put(_NS_JOBS, v["id"], v, tenant_id=tenant_id)
                        if self._metrics is not None and hasattr(self._metrics, "inc_preemptions"):
                            self._metrics.inc_preemptions()
                        preempted.append(
                            {
                                "victim_job_id": v["id"],
                                "preempted_by": job["id"],
                                "freed_gpus": v["gpus"],
                                "saved_checkpoint_id": v["last_checkpoint_id"],
                            }
                        )
                    alloc = self._select_nodes(
                        nodes, gpus_needed=needed, strategy=str(policy["placement_strategy"])
                    )

            if alloc is None:
                still_waiting.append(job["id"])
                continue

            was_resumed = job["state"] == "PausedByPreemption"
            assigned: list[dict[str, Any]] = []
            for node_obj, count in alloc:
                node_obj["free_gpus"] -= count
                assigned.append({"node": node_obj["node"], "gpus": count})
            job["state"] = "Running"
            job["assigned_nodes"] = assigned
            job["started_at_ts"] = ts
            if was_resumed:
                job["immune_until"] = ts + float(policy["preemption_immunity_seconds"])
            with self._lock:
                self._store.put(_NS_JOBS, job["id"], job, tenant_id=tenant_id)
            dispatched.append(
                {
                    "job_id": job["id"],
                    "name": job["name"],
                    "priority_tier": job["priority_tier"],
                    "resumed_from_checkpoint": job["last_checkpoint_id"] if was_resumed else None,
                    "assigned_nodes": assigned,
                }
            )

        return {
            "algorithm": policy["algorithm"],
            "placement_strategy": policy["placement_strategy"],
            "dispatched": dispatched,
            "preempted": preempted,
            "still_waiting": still_waiting,
            "remaining_nodes": nodes,
        }

    def complete_job(
        self,
        job_id: str,
        *,
        tenant_id: str,
        cluster_nodes: list[dict[str, Any]] | None = None,
        now_ts: float | None = None,
    ) -> dict[str, Any]:
        ts = time.time() if now_ts is None else float(now_ts)
        with self._lock:
            doc = self._store.get(_NS_JOBS, job_id)
            if doc is None or str(doc.get("tenant_id")) != tenant_id:
                raise KeyError("JobNotFound")
            assigned = list(doc.get("assigned_nodes") or [])
            doc["state"] = "Completed"
            doc["completed_at_ts"] = ts
            doc["assigned_nodes"] = []
            self._store.put(_NS_JOBS, job_id, doc, tenant_id=tenant_id)

        run_hours = max(0.05, (ts - float(doc.get("started_at_ts") or ts)) / 3600.0)
        self.record_team_usage(
            tenant_id=tenant_id,
            team_id=str(doc["team_id"]),
            gpu_hours=run_hours * int(doc["gpus"]),
            now_ts=ts,
        )

        # Auto-resume paused jobs on freed nodes when cluster_nodes provided (or reconstructed from assigned)
        nodes_for_resume = cluster_nodes
        if nodes_for_resume is None and assigned:
            nodes_for_resume = [
                {"node": a["node"], "total_gpus": int(a["gpus"]), "free_gpus": int(a["gpus"])}
                for a in assigned
            ]
        auto_resume = (
            self.dispatch_tick(tenant_id, cluster_nodes=nodes_for_resume, now_ts=ts)
            if nodes_for_resume
            else None
        )
        return {"completed_job": doc, "auto_resume_dispatch": auto_resume}

    # --- Queue Position & Why-Pending ETA Explainer ---
    def explain_job(
        self,
        job_id: str,
        *,
        tenant_id: str,
        cluster_free_gpus: int = 0,
        now_ts: float | None = None,
    ) -> dict[str, Any]:
        ts = time.time() if now_ts is None else float(now_ts)
        job = self.get_job(job_id, tenant_id=tenant_id)
        if job is None:
            raise KeyError("JobNotFound")
        policy = self.get_policy(tenant_id)
        if job["state"] == "Running":
            return {
                "job_id": job_id,
                "state": "Running",
                "queue_position": 0,
                "blocking_reasons": [],
                "estimated_wait_minutes": 0.0,
                "assigned_nodes": job.get("assigned_nodes") or [],
            }
        if job["state"] == "PendingApproval":
            return {
                "job_id": job_id,
                "state": "PendingApproval",
                "queue_position": None,
                "blocking_reasons": [
                    f"Awaiting team/operator approval (gpus={job['gpus']}, threshold={policy['approval_gpu_threshold']})"
                ],
                "estimated_wait_minutes": None,
            }
        if job["state"] in {"Completed", "Rejected"}:
            return {
                "job_id": job_id,
                "state": job["state"],
                "queue_position": None,
                "blocking_reasons": [],
            }

        ranked = self.rank_queue(tenant_id, now_ts=ts)
        entry = next((r for r in ranked if r["job_id"] == job_id), None)
        pos = int(entry["position"]) if entry else len(ranked) + 1
        ahead = ranked[: max(0, pos - 1)]
        running = self.list_jobs(tenant_id, state="Running")

        reasons: list[str] = []
        if job["state"] == "PausedByPreemption":
            reasons.append(
                f"Temporarily paused by higher-priority job {job.get('paused_by_job_id')}; queued for auto-resume from {job.get('last_checkpoint_id')}"
            )
        if ahead:
            reasons.append(
                f"{len(ahead)} higher-scoring job(s) ahead under '{policy['algorithm']}' policy"
            )
        if int(job["gpus"]) > cluster_free_gpus:
            reasons.append(
                f"Needs {job['gpus']} GPU(s), currently {cluster_free_gpus} free ({len(running)} running job(s))"
            )

        # Estimate wait from soonest-finishing running jobs + jobs ahead
        running_rem: list[float] = []
        for r in running:
            elapsed_m = max(0.0, (ts - float(r.get("started_at_ts") or ts)) / 60.0)
            running_rem.append(max(1.0, float(r["estimated_minutes"]) - elapsed_m))
        running_rem.sort()
        wait_min = 0.0
        if int(job["gpus"]) > cluster_free_gpus and running_rem:
            wait_min += running_rem[0]
        wait_min += sum(float(a["estimated_minutes"]) * 0.25 for a in ahead)
        wait_min = round(wait_min, 1)
        eta = (datetime.fromtimestamp(ts, UTC) + timedelta(minutes=wait_min)).isoformat()

        return {
            "job_id": job_id,
            "state": job["state"],
            "algorithm": policy["algorithm"],
            "placement_strategy": policy["placement_strategy"],
            "queue_position": pos,
            "score": entry["score"] if entry else 0.0,
            "score_breakdown": entry["score_breakdown"] if entry else {},
            "blocking_reasons": reasons,
            "estimated_wait_minutes": wait_min,
            "estimated_start_at": eta,
        }


def register_scheduling_policy_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    engine: PluggableSchedulerEngine | None = None,
    state_store: PlatformStateStore | None = None,
    metrics_registry=None,
) -> PluggableSchedulerEngine:
    eng = (
        engine
        if engine is not None
        else PluggableSchedulerEngine(state_store=state_store, metrics_registry=metrics_registry)
    )
    app.state.scheduler_engine = eng

    @app.get("/api/v1/scheduler/policy", include_in_schema=False)
    def get_sched_policy(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return JSONResponse(eng.get_policy(tid))

    @app.put("/api/v1/scheduler/policy", include_in_schema=False)
    async def put_sched_policy(request: Request, authorization: str | None = Header(default=None)):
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
            res = eng.set_policy(tid, dict(body))
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    @app.post("/api/v1/scheduler/jobs", include_in_schema=False)
    async def submit_sched_job(request: Request, authorization: str | None = Header(default=None)):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        try:
            body = await request.json()
            doc = eng.submit_job(
                tenant_id=tid,
                owner_id=owner,
                name=str(body["name"]),
                project_id=str(body.get("project_id", "default")),
                team_id=str(body.get("team_id", "default")),
                gpus=int(body.get("gpus", 1)),
                cpus=int(body.get("cpus", 4)),
                memory_gib=float(body.get("memory_gib", 32.0)),
                priority_tier=str(body.get("priority_tier", "normal")),
                estimated_minutes=float(body.get("estimated_minutes", 60.0)),
                estimated_microcredits=int(body.get("estimated_microcredits", 0)),
                preemptible=body.get("preemptible"),
                checkpoint_ready=bool(body.get("checkpoint_ready", True)),
                gpu_sku=str(body.get("gpu_sku", "NVIDIA-H100-80GB")),
                replay_manifest=body.get("replay_manifest"),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(doc, status_code=201)

    @app.get("/api/v1/scheduler/queue", include_in_schema=False)
    def get_sched_queue(
        cluster_total_gpus: int = Query(default=8, ge=1),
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
        return JSONResponse(
            {
                "policy": eng.get_policy(tid),
                "queue": eng.rank_queue(tid, cluster_total_gpus=cluster_total_gpus),
            }
        )

    @app.post("/api/v1/scheduler/jobs/{job_id}/approval", include_in_schema=False)
    async def approve_sched_job(
        job_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        try:
            body = await request.json()
            doc = eng.decide_approval(
                job_id,
                tenant_id=tid,
                approver_id=owner,
                approved=bool(body.get("approved", True)),
                note=str(body.get("note", "")),
            )
        except KeyError:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Job not found"}}, status_code=404
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(doc)

    @app.post("/api/v1/scheduler/jobs/{job_id}/expedite", include_in_schema=False)
    async def expedite_sched_job(
        job_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        try:
            body = await request.json()
            res = eng.expedite_job(
                job_id,
                tenant_id=tid,
                reason=str(body.get("reason", "")),
                force_admin=bool(body.get("force_admin", False)),
            )
        except KeyError:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Job not found"}}, status_code=404
            )
        except PermissionError as exc:
            return JSONResponse(
                {"error": {"code": "ExpediteQuotaExceeded", "message": str(exc)}}, status_code=429
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    @app.get("/api/v1/scheduler/jobs/{job_id}/explain", include_in_schema=False)
    def explain_sched_job(
        job_id: str,
        cluster_free_gpus: int = Query(default=0, ge=0),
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
        try:
            res = eng.explain_job(job_id, tenant_id=tid, cluster_free_gpus=cluster_free_gpus)
        except KeyError:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Job not found"}}, status_code=404
            )
        return JSONResponse(res)

    @app.post("/api/v1/scheduler/dispatch", include_in_schema=False)
    async def dispatch_sched_tick(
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
            nodes = list(body.get("cluster_nodes") or [])
            if not nodes:
                raise ValueError("cluster_nodes list is required")
            res = eng.dispatch_tick(tid, cluster_nodes=nodes)
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    @app.post("/api/v1/scheduler/jobs/{job_id}/complete", include_in_schema=False)
    async def complete_sched_job(
        job_id: str, request: Request, authorization: str | None = Header(default=None)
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
            raw = await request.body()
            body = await request.json() if raw else {}
            res = eng.complete_job(
                job_id,
                tenant_id=tid,
                cluster_nodes=body.get("cluster_nodes"),
            )
        except KeyError:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Job not found"}}, status_code=404
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    @app.post("/api/v1/scheduler/jobs/{job_id}/replay", include_in_schema=False)
    async def replay_sched_job(
        job_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        try:
            raw = await request.body()
            body = await request.json() if raw else {}
            doc = eng.replay_job(job_id, tenant_id=tid, owner_id=owner, new_name=body.get("name"))
        except KeyError:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Job not found"}}, status_code=404
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(doc, status_code=201)

    return eng
