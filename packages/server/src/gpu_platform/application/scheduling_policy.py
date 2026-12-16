"""Pluggable Scheduling Policy Engine, Priority Queue, Emergency Expedite, Preempt-and-Auto-Resume, Aging, Approval Gate & Queue Explainer."""

from __future__ import annotations

import math
import re
import threading
import time
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

from fastapi import Header, Query, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.advanced_scheduler import (
    DEFAULT_MULTIFACTOR_WEIGHTS,
    DEFAULT_PARTITIONS,
    compute_apex_throughput_flow_score,
    compute_cluster_efficiency_scorecard,
    compute_deadline_urgency,
    compute_empirical_bayes_bias,
    match_apex_bipartite_batch,
    plan_apex_v3_turbo_actions,
    plan_apex_v4_surgical_spot_preemptions,
    plan_gpu_priority_cpu_reclaims,
    plan_proactive_cpu_drain_back,
    plan_thermal_ecc_evacuations,
    preemption_victim_bucket,
    select_mixed_cpu_node,
)
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore
from gpu_platform.transport.enforcement import authenticate_actor_or_api_key

_NS_POLICY = "v2_3_sched_policy"
_NS_JOBS = "v2_3_priority_queue"
_NS_DECAY = "v2_3_team_usage_decay"
_NS_PARTITIONS = "v2_4_sched_partitions"
_NS_PREDICTOR = "v4_22_online_predictor"

# Core 4 non-overlapping scheduling algorithms (v4.23.0 — 8 superseded legacy algorithms pruned!)
SUPPORTED_ALGORITHMS = frozenset(
    {
        "apex_throughput_flow",
        "drf",
        "deadline_edf",
        "fifo",
    }
)
# Safe automatic DB-read migration map for any tenant policy persisted before v4.23.0
LEGACY_ALGORITHM_MIGRATION_MAP: dict[str, str] = {
    "priority": "apex_throughput_flow",
    "sjf_fast_lane": "apex_throughput_flow",
    "tiresias_las": "apex_throughput_flow",
    "easy_backfill": "apex_throughput_flow",
    "heterogeneity_affinity": "apex_throughput_flow",
    "efficiency_rightsize": "apex_throughput_flow",
    "multifactor": "apex_throughput_flow",
    "fair_share_decay": "drf",
}
SUPPORTED_PLACEMENTS = frozenset({"bin_pack", "spread"})
SUPPORTED_PREEMPTION_SCOPES = frozenset({"spot_only", "borrowed_and_own_team", "any_with_approval"})
TIER_BASE_SCORE: dict[str, float] = {
    "emergency": 1000.0,
    "high": 500.0,
    "normal": 200.0,
    "spot": 50.0,
}

DEFAULT_POLICY: dict[str, Any] = {
    "algorithm": "apex_throughput_flow",
    "placement_strategy": "bin_pack",
    "aging_points_per_minute": 1.5,
    "fair_share_half_life_hours": 24.0,
    "preemption_enabled": True,
    "preemption_scope": "borrowed_and_own_team",
    "preemption_immunity_seconds": 600,
    "require_checkpoint_for_preemption": True,
    "fast_lane_max_gpus": 2,
    "fast_lane_max_minutes": 30,
    "approval_gpu_threshold": 8,
    "approval_cost_threshold_uc": 500_000,
    "require_emergency_approval": False,
    "require_four_eyes_approval": False,
    "monthly_expedite_quota": 3,
    "multifactor_weights": dict(DEFAULT_MULTIFACTOR_WEIGHTS),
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
        raw_alg = str(merged.get("algorithm") or "apex_throughput_flow").strip().lower()
        if raw_alg not in SUPPORTED_ALGORITHMS:
            merged["algorithm"] = LEGACY_ALGORITHM_MIGRATION_MAP.get(
                raw_alg, "apex_throughput_flow"
            )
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
            "require_four_eyes_approval",
        ):
            if bool_key in updates:
                policy[bool_key] = bool(updates[bool_key])
        if "preemption_scope" in updates:
            pscope = str(updates["preemption_scope"]).strip().lower()
            if pscope not in SUPPORTED_PREEMPTION_SCOPES:
                raise ValueError(
                    f"Unsupported preemption_scope '{pscope}'; choose from {sorted(SUPPORTED_PREEMPTION_SCOPES)}"
                )
            policy["preemption_scope"] = pscope
        if "multifactor_weights" in updates and isinstance(updates["multifactor_weights"], dict):
            w = dict(policy.get("multifactor_weights") or DEFAULT_MULTIFACTOR_WEIGHTS)
            for k, v in updates["multifactor_weights"].items():
                if k in DEFAULT_MULTIFACTOR_WEIGHTS:
                    w[k] = float(v)
            policy["multifactor_weights"] = w
        policy["updated_at"] = datetime.now(UTC).isoformat()
        with self._lock:
            self._store.put(_NS_POLICY, tenant_id, policy, tenant_id=tenant_id)
        return policy

    # --- Slurm-Style Partitions (Queues) ---
    def _partition_key(self, tenant_id: str, name: str) -> str:
        return f"{tenant_id}::{name.strip()}"

    def list_partitions(self, tenant_id: str) -> list[dict[str, Any]]:
        merged: dict[str, dict[str, Any]] = {k: dict(v) for k, v in DEFAULT_PARTITIONS.items()}
        for row in self._store.list(_NS_PARTITIONS, tenant_id=tenant_id):
            migrated = dict(row)
            raw_alg = str(migrated.get("algorithm") or "apex_throughput_flow").strip().lower()
            if raw_alg not in SUPPORTED_ALGORITHMS:
                migrated["algorithm"] = LEGACY_ALGORITHM_MIGRATION_MAP.get(
                    raw_alg, "apex_throughput_flow"
                )
            merged[str(migrated["name"])] = migrated
        return [merged[k] for k in sorted(merged)]

    def get_partition(self, tenant_id: str, name: str) -> dict[str, Any] | None:
        stored = self._store.get(_NS_PARTITIONS, self._partition_key(tenant_id, name))
        if stored is not None:
            migrated = dict(stored)
            raw_alg = str(migrated.get("algorithm") or "apex_throughput_flow").strip().lower()
            if raw_alg not in SUPPORTED_ALGORITHMS:
                migrated["algorithm"] = LEGACY_ALGORITHM_MIGRATION_MAP.get(
                    raw_alg, "apex_throughput_flow"
                )
            return migrated
        default = DEFAULT_PARTITIONS.get(name.strip())
        return dict(default) if default is not None else None

    def upsert_partition(
        self,
        *,
        tenant_id: str,
        name: str,
        algorithm: str = "apex_throughput_flow",
        placement_strategy: str = "bin_pack",
        allowed_groups: list[str] | None = None,
        max_gpus: int = 16,
        max_minutes: int = 1440,
        preemptible_default: bool = True,
        preemption_scope: str = "borrowed_and_own_team",
        gpu_skus: list[str] | None = None,
        description: str = "",
    ) -> dict[str, Any]:
        pname = name.strip()
        if not pname:
            raise ValueError("partition name is required")
        alg = algorithm.strip().lower()
        if alg not in SUPPORTED_ALGORITHMS:
            raise ValueError(f"Unsupported algorithm '{alg}'")
        ps = placement_strategy.strip().lower()
        if ps not in SUPPORTED_PLACEMENTS:
            raise ValueError(f"Unsupported placement_strategy '{ps}'")
        pscope = preemption_scope.strip().lower()
        if pscope not in SUPPORTED_PREEMPTION_SCOPES:
            raise ValueError(f"Unsupported preemption_scope '{pscope}'")
        doc: dict[str, Any] = {
            "name": pname,
            "tenant_id": tenant_id,
            "description": description.strip(),
            "algorithm": alg,
            "placement_strategy": ps,
            "allowed_groups": [str(g) for g in (allowed_groups or ["*"])],
            "max_gpus": max(1, int(max_gpus)),
            "max_minutes": max(1, int(max_minutes)),
            "preemptible_default": bool(preemptible_default),
            "preemption_scope": pscope,
            "gpu_skus": [str(s) for s in (gpu_skus or ["NVIDIA-H100-80GB"])],
            "updated_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(
                _NS_PARTITIONS, self._partition_key(tenant_id, pname), doc, tenant_id=tenant_id
            )
        return doc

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

    # --- APEX v3 Closed-Loop Empirical-Bayes Online Runtime & SM-Util Predictor ---
    def _predictor_user_key(self, tenant_id: str, owner_id: str) -> str:
        return f"{tenant_id}::user::{owner_id}"

    def _predictor_profile_key(self, tenant_id: str, workload_profile: str) -> str:
        return f"{tenant_id}::prof::{workload_profile.strip().lower()}"

    def record_job_completion_telemetry(
        self,
        *,
        tenant_id: str,
        owner_id: str,
        workload_profile: str,
        estimated_minutes: float,
        actual_minutes: float,
        observed_sm_util_pct: float | None = None,
    ) -> dict[str, Any]:
        """Record observed job runtime & SM util into durable Empirical-Bayes predictor."""
        ratio = max(0.25, min(4.0, float(actual_minutes) / max(1.0, float(estimated_minutes))))
        ukey = self._predictor_user_key(tenant_id, owner_id)
        with self._lock:
            udoc = self._store.get(_NS_PREDICTOR, ukey) or {"owner_id": owner_id, "log_ratios": []}
            hist = [float(x) for x in (udoc.get("log_ratios") or [])]
            hist.append(round(math.log(ratio), 5))
            if len(hist) > 24:
                hist = hist[-24:]
            bias = compute_empirical_bayes_bias(hist)
            udoc["log_ratios"] = hist
            udoc["bias_factor"] = bias
            udoc["samples"] = len(hist)
            self._store.put(_NS_PREDICTOR, ukey, udoc, tenant_id=tenant_id)

            prof_sm: float | None = None
            if observed_sm_util_pct is not None:
                pkey = self._predictor_profile_key(tenant_id, workload_profile)
                pdoc = self._store.get(_NS_PREDICTOR, pkey) or {
                    "workload_profile": workload_profile,
                    "ewma_sm_pct": float(observed_sm_util_pct),
                }
                prev_sm = float(pdoc.get("ewma_sm_pct", float(observed_sm_util_pct)))
                prof_sm = round(
                    0.65 * prev_sm + 0.35 * max(5.0, min(99.0, float(observed_sm_util_pct))), 2
                )
                pdoc["ewma_sm_pct"] = prof_sm
                pdoc["samples"] = int(pdoc.get("samples", 0)) + 1
                self._store.put(_NS_PREDICTOR, pkey, pdoc, tenant_id=tenant_id)
        return {
            "owner_id": owner_id,
            "bias_factor": bias,
            "samples": len(hist),
            "learned_sm_pct": prof_sm,
        }

    def calibrate_job_estimates(
        self, tenant_id: str, job: dict[str, Any]
    ) -> tuple[float, float | None, float]:
        """Return (calibrated_minutes, calibrated_sm_util_pct, bias_factor) via Empirical-Bayes predictor."""
        owner_id = str(job.get("owner_id", "unknown"))
        udoc = self._store.get(_NS_PREDICTOR, self._predictor_user_key(tenant_id, owner_id))
        bias = (
            compute_empirical_bayes_bias([float(x) for x in (udoc.get("log_ratios") or [])])
            if udoc
            else 1.0
        )
        cal_min = round(max(3.0, float(job.get("estimated_minutes", 60.0)) * bias), 2)
        raw_sm = job.get("expected_sm_util_pct")
        cal_sm = float(raw_sm) if raw_sm is not None else None
        if cal_sm is None or abs(cal_sm - 55.0) < 1e-3:
            pdoc = self._store.get(
                _NS_PREDICTOR,
                self._predictor_profile_key(
                    tenant_id, str(job.get("workload_profile", "llm_bf16"))
                ),
            )
            if pdoc is not None and pdoc.get("ewma_sm_pct") is not None:
                cal_sm = float(pdoc["ewma_sm_pct"])
        return cal_min, cal_sm, bias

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
        storage_gib: float = 0.0,
        volume_mounts: list[dict[str, Any]] | None = None,
        pod_storage_spec: dict[str, Any] | None = None,
        image: str | None = None,
        image_pull_secrets: list[dict[str, str]] | None = None,
        priority_tier: str = "normal",
        estimated_minutes: float = 60.0,
        estimated_microcredits: int = 0,
        preemptible: bool | None = None,
        checkpoint_ready: bool = True,
        gpu_sku: str = "NVIDIA-H100-80GB",
        partition: str | None = None,
        caller_groups: list[str] | None = None,
        deadline_at: str | None = None,
        workload_profile: str = "llm_bf16",
        expected_sm_util_pct: float | None = None,
        max_acceptable_slowdown_pct: float = 25.0,
        attained_gpu_minutes: float = 0.0,
        is_borrowed_quota: bool = False,
        elastic: bool = False,
        allow_mps_colocation: bool = False,
        cluster_id: str = "in-cluster-local",
        replay_manifest: dict[str, Any] | None = None,
        now_ts: float | None = None,
    ) -> dict[str, Any]:
        tier = priority_tier.strip().lower()
        if tier not in TIER_BASE_SCORE:
            raise ValueError(
                f"Unsupported priority_tier '{tier}'; choose from {sorted(TIER_BASE_SCORE)}"
            )
        if gpus < 0:
            raise ValueError("gpus must be >= 0")
        if not name.strip():
            raise ValueError("name is required")
        if gpus == 0:
            if gpu_sku in {"", "NVIDIA-H100-80GB", "NVIDIA-GB10"}:
                gpu_sku = "CPU-ONLY"
            if workload_profile.strip().lower() in {"", "llm_bf16", "llm_fp16"}:
                workload_profile = "cpu_batch"

        policy = self.get_policy(tenant_id)
        ts = time.time() if now_ts is None else float(now_ts)
        part_name = partition.strip() if partition else None
        part_doc = self.get_partition(tenant_id, part_name) if part_name else None
        if part_name and part_doc is None:
            raise ValueError(f"Unknown partition '{part_name}'")
        if part_doc is not None:
            allowed_g = set(part_doc.get("allowed_groups") or ["*"])
            if "*" not in allowed_g:
                cg = set(caller_groups or [])
                if not (cg & allowed_g):
                    raise PermissionError(
                        f"Partition '{part_name}' restricted to groups {sorted(allowed_g)}"
                    )
            if gpus > int(part_doc["max_gpus"]):
                raise ValueError(
                    f"Partition '{part_name}' max_gpus={part_doc['max_gpus']} exceeded (got {gpus})"
                )
            if estimated_minutes > float(part_doc["max_minutes"]):
                raise ValueError(
                    f"Partition '{part_name}' max_minutes={part_doc['max_minutes']} exceeded"
                )

        needs_approval = (
            (policy["approval_gpu_threshold"] > 0 and gpus >= policy["approval_gpu_threshold"])
            or (
                policy["approval_cost_threshold_uc"] > 0
                and estimated_microcredits >= policy["approval_cost_threshold_uc"]
            )
            or (tier == "emergency" and bool(policy["require_emergency_approval"]))
        )
        default_preempt = (
            bool(part_doc["preemptible_default"])
            if part_doc is not None
            else (tier in {"spot", "normal"})
        )
        is_preemptible = default_preempt if preemptible is None else bool(preemptible)
        _urg, slack_min, deadline_feasible = compute_deadline_urgency(
            deadline_at, estimated_minutes=estimated_minutes, now_ts=ts
        )
        job_id = f"job_{uuid4().hex[:16]}"
        manifest = dict(replay_manifest or {})
        manifest.setdefault("gpu_sku", gpu_sku)
        manifest.setdefault("gpus", int(gpus))
        manifest.setdefault("cpus", int(cpus))
        manifest.setdefault("memory_gib", float(memory_gib))
        manifest.setdefault("storage_gib", max(0.0, float(storage_gib)))
        if volume_mounts:
            manifest.setdefault("volume_mounts", list(volume_mounts))
        if pod_storage_spec:
            manifest.setdefault("pod_storage_spec", dict(pod_storage_spec))
        if image:
            manifest.setdefault("image", str(image).strip())
        if image_pull_secrets:
            manifest.setdefault("image_pull_secrets", list(image_pull_secrets))
        manifest.setdefault("captured_at", datetime.now(UTC).isoformat())

        norm_cid = (
            "in-cluster-local"
            if str(cluster_id or "").strip()
            in {"", "in-cluster", "in-cluster-local", "kube-gpu-cloud"}
            else str(cluster_id).strip()
        )
        doc: dict[str, Any] = {
            "id": job_id,
            "tenant_id": tenant_id,
            "cluster_id": norm_cid,
            "owner_id": owner_id,
            "name": name.strip(),
            "project_id": project_id,
            "team_id": team_id,
            "partition": part_name or "default",
            "gpus": int(gpus),
            "cpus": int(cpus),
            "memory_gib": float(memory_gib),
            "storage_gib": max(0.0, float(storage_gib)),
            "volume_mounts": list(volume_mounts or []),
            "pod_storage_spec": dict(pod_storage_spec) if pod_storage_spec else None,
            "image": str(image).strip() if image else None,
            "image_pull_secrets": list(image_pull_secrets or []),
            "gpu_sku": gpu_sku,
            "workload_profile": workload_profile.strip().lower(),
            "priority_tier": tier,
            "expedited": False,
            "expedite_reason": "",
            "estimated_minutes": float(estimated_minutes),
            "expected_sm_util_pct": float(expected_sm_util_pct)
            if expected_sm_util_pct is not None
            else None,
            "max_acceptable_slowdown_pct": float(max_acceptable_slowdown_pct),
            "estimated_microcredits": int(estimated_microcredits),
            "deadline_at": deadline_at,
            "deadline_slack_minutes": slack_min,
            "deadline_feasible": deadline_feasible,
            "attained_gpu_minutes": max(0.0, float(attained_gpu_minutes)),
            "is_borrowed_quota": bool(is_borrowed_quota),
            "elastic": bool(elastic),
            "allow_mps_colocation": bool(allow_mps_colocation),
            "preemptible": is_preemptible,
            "spilled_on_gpu_node": False,
            "placement_reason": "",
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

    def list_jobs(
        self,
        tenant_id: str,
        *,
        state: str | None = None,
        cluster_id: str | None = None,
    ) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_JOBS, tenant_id=tenant_id)
        if state:
            rows = [r for r in rows if r.get("state") == state]
        if cluster_id and cluster_id.strip() not in {"", "all", "*"}:
            norm = (
                "in-cluster-local"
                if cluster_id.strip() in {"in-cluster", "in-cluster-local", "kube-gpu-cloud"}
                else cluster_id.strip()
            )
            rows = [r for r in rows if str(r.get("cluster_id") or "in-cluster-local") == norm]
        rows.sort(key=lambda r: float(r.get("submitted_at_ts", 0.0)))
        return rows

    def failover_cluster_jobs(
        self,
        tenant_id: str,
        *,
        from_cluster_id: str,
        to_cluster_id: str,
        guardrail_profile_manager=None,
        user_account_manager=None,
        team_budget_cap_manager=None,
    ) -> dict[str, Any]:
        """Safely migrate Queued/PausedByPreemption jobs from a down/congested cluster to a healthy cluster."""
        moved: list[str] = []
        skipped_unauthorized: list[dict[str, Any]] = []
        with self._lock:
            candidates = self.list_jobs(tenant_id, cluster_id=from_cluster_id)
            for j in candidates:
                if j.get("state") not in {"Queued", "PausedByPreemption"}:
                    continue
                if guardrail_profile_manager is not None and hasattr(
                    guardrail_profile_manager, "check_cluster_access"
                ):
                    ok_c, viol_c = guardrail_profile_manager.check_cluster_access(
                        tenant_id=tenant_id,
                        owner_id=str(j.get("owner_id") or ""),
                        cluster_id=to_cluster_id,
                        action="submit",
                        user_account_manager=user_account_manager,
                        team_budget_cap_manager=team_budget_cap_manager,
                    )
                    if not ok_c:
                        skipped_unauthorized.append(
                            {
                                "job_id": j["id"],
                                "owner_id": j.get("owner_id"),
                                "reason": (viol_c or {}).get("message", "ClusterAccessDenied"),
                            }
                        )
                        continue
                j["failover_from_cluster_id"] = from_cluster_id
                j["cluster_id"] = to_cluster_id
                self._store.put(_NS_JOBS, j["id"], j, tenant_id=tenant_id)
                moved.append(j["id"])
        return {
            "from_cluster_id": from_cluster_id,
            "to_cluster_id": to_cluster_id,
            "moved_count": len(moved),
            "moved_job_ids": moved,
            "skipped_unauthorized": skipped_unauthorized,
        }

    def decide_approval(
        self,
        job_id: str,
        *,
        tenant_id: str,
        approver_id: str,
        approved: bool,
        note: str = "",
        force_admin: bool = False,
        enforce_four_eyes: bool = False,
    ) -> dict[str, Any]:
        policy = self.get_policy(tenant_id)
        with self._lock:
            doc = self._store.get(_NS_JOBS, job_id)
            if doc is None or str(doc.get("tenant_id")) != tenant_id:
                raise KeyError("JobNotFound")
            if doc["state"] != "PendingApproval":
                raise ValueError(f"Job is in state '{doc['state']}', not PendingApproval")
            if (
                approved
                and (enforce_four_eyes or bool(policy.get("require_four_eyes_approval", False)))
                and not force_admin
                and str(doc.get("owner_id")) == str(approver_id)
            ):
                raise PermissionError(
                    "SelfApprovalForbidden: 4-Eyes policy requires a different approver than the job submitter"
                )
            doc["approval_status"] = "approved" if approved else "rejected"
            doc["approved_by"] = approver_id
            doc["approval_note"] = note
            doc["force_admin_override"] = bool(force_admin)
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

    def _team_fair_share_deficit(
        self,
        tenant_id: str,
        team_id: str,
        *,
        running_jobs: list[dict[str, Any]],
        waiting_jobs: list[dict[str, Any]] | None = None,
        half_life_hours: float,
        now_ts: float,
    ) -> float | None:
        """Relative sliding-window fair-share deficit in [-1.0, +1.0] (+1 = underserved, -1 = whale)."""
        active_teams = {team_id} | {str(r.get("team_id", "default")) for r in running_jobs}
        if waiting_jobs:
            active_teams |= {str(w.get("team_id", "default")) for w in waiting_jobs}
        if len(active_teams) <= 1:
            return None
        fair_share = 1.0 / len(active_teams)
        tot_run = sum(int(r.get("gpus", 1)) for r in running_jobs)
        run_share = (
            sum(
                int(r.get("gpus", 1))
                for r in running_jobs
                if str(r.get("team_id", "default")) == team_id
            )
            / tot_run
            if tot_run > 0
            else fair_share
        )
        usages = {
            t: self.effective_team_usage(
                tenant_id, t, half_life_hours=half_life_hours, now_ts=now_ts
            )
            for t in active_teams
        }
        tot_hist = sum(usages.values())
        hist_share = (usages.get(team_id, 0.0) / tot_hist) if tot_hist > 1e-6 else fair_share
        actual_share = 0.45 * run_share + 0.55 * hist_share
        return max(-1.0, min(1.0, (fair_share - actual_share) / max(0.05, fair_share)))

    # --- Multi-Algorithm Queue Scoring & Ranking ---
    def _score_job(
        self,
        job: dict[str, Any],
        *,
        policy: dict[str, Any],
        running_jobs: list[dict[str, Any]],
        cluster_totals: tuple[int, int, float],
        now_ts: float,
        waiting_jobs: list[dict[str, Any]] | None = None,
    ) -> tuple[float, dict[str, Any]]:
        alg = str(policy["algorithm"])
        wait_min = max(0.0, (now_ts - float(job["submitted_at_ts"])) / 60.0)
        aging_bonus = round(wait_min * float(policy["aging_points_per_minute"]), 3)
        resumed_bonus = 350.0 if job["state"] == "PausedByPreemption" else 0.0
        expedite_bonus = 500.0 if job.get("expedited") else 0.0
        tier_score = TIER_BASE_SCORE.get(str(job["priority_tier"]), 200.0)

        if alg == "fifo":
            # Strict submission order; expedite still jumps ahead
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
            # Lower dominant share => higher strict multi-resource fairness priority
            drf_score = round((1.0 - min(1.0, dominant_share)) * 1000.0, 3)
            total = drf_score + tier_score * 0.5 + aging_bonus + resumed_bonus + expedite_bonus
            detail = {
                "algorithm": alg,
                "dominant_share": round(dominant_share, 4),
                "drf_score": drf_score,
                "aging_bonus": aging_bonus,
                "resumed_bonus": resumed_bonus,
            }
        elif alg == "deadline_edf":
            urg, slack_min, feasible = compute_deadline_urgency(
                job.get("deadline_at"),
                estimated_minutes=float(job["estimated_minutes"]),
                now_ts=now_ts,
            )
            total = urg + tier_score * 0.5 + aging_bonus + resumed_bonus + expedite_bonus
            detail = {
                "algorithm": alg,
                "deadline_urgency": urg,
                "slack_minutes": slack_min,
                "deadline_feasible": feasible,
                "aging_bonus": aging_bonus,
            }
        elif int(job.get("gpus", 1)) == 0:
            # Mixed CPU-only job scoring under APEX v4: SRPT + Deadline + Priority + Aging
            urg, slack_min, feasible = compute_deadline_urgency(
                job.get("deadline_at"),
                estimated_minutes=float(job["estimated_minutes"]),
                now_ts=now_ts,
            )
            srpt_bonus = round(
                140.0 / math.sqrt(max(3.0, float(job["estimated_minutes"])) / 15.0), 3
            )
            total = (
                urg * 0.8
                + tier_score * 0.6
                + srpt_bonus
                + aging_bonus
                + resumed_bonus
                + expedite_bonus
            )
            detail = {
                "algorithm": "apex_throughput_flow",
                "workload_class": "cpu_only",
                "srpt_bonus": srpt_bonus,
                "deadline_urgency": urg,
                "slack_minutes": slack_min,
                "deadline_feasible": feasible,
                "aging_bonus": aging_bonus,
                "resumed_bonus": resumed_bonus,
                "expedite_bonus": expedite_bonus,
            }
        else:  # "apex_throughput_flow" (default universal SOTA scheduler)
            hl_h = float(policy["fair_share_half_life_hours"])
            eff_usage = self.effective_team_usage(
                str(job["tenant_id"]),
                str(job["team_id"]),
                half_life_hours=hl_h,
                now_ts=now_ts,
            )
            deficit = self._team_fair_share_deficit(
                str(job["tenant_id"]),
                str(job["team_id"]),
                running_jobs=running_jobs,
                waiting_jobs=waiting_jobs,
                half_life_hours=hl_h,
                now_ts=now_ts,
            )
            cal_min, cal_sm, bias_factor = self.calibrate_job_estimates(str(job["tenant_id"]), job)
            apex = compute_apex_throughput_flow_score(
                workload_profile=str(job.get("workload_profile", "llm_bf16")),
                target_gpu_sku=str(job.get("gpu_sku", "NVIDIA-H100-80GB")),
                estimated_minutes=cal_min,
                expected_sm_util_pct=cal_sm,
                priority_tier=str(job.get("priority_tier", "normal")),
                wait_minutes=wait_min,
                team_effective_usage=eff_usage,
                team_fair_share_deficit=deficit,
                attained_gpu_minutes=float(job.get("attained_gpu_minutes", 0.0)),
                deadline_iso=job.get("deadline_at"),
                now_ts=now_ts,
                gpus=int(job.get("gpus", 1)),
            )
            total = float(apex["bipartite_utility"]) + resumed_bonus + expedite_bonus
            detail = {
                "algorithm": "apex_throughput_flow",
                **apex,
                "calibrated_minutes": cal_min,
                "runtime_bias_factor": bias_factor,
                "calibrated_sm_util_pct": cal_sm,
                "team_fair_share_deficit": round(deficit, 4) if deficit is not None else None,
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
        cluster_id: str | None = None,
        now_ts: float | None = None,
    ) -> list[dict[str, Any]]:
        ts = time.time() if now_ts is None else float(now_ts)
        policy = self.get_policy(tenant_id)
        all_jobs = self.list_jobs(tenant_id, cluster_id=cluster_id)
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
                waiting_jobs=waiting,
            )
            ranked.append((score, -float(job["submitted_at_ts"]), job, breakdown))
        ranked.sort(key=lambda item: (item[0], item[1]), reverse=True)
        out: list[dict[str, Any]] = []
        for pos, (score, _tie, job, breakdown) in enumerate(ranked, start=1):
            out.append(
                {
                    "position": pos,
                    "job_id": job["id"],
                    "cluster_id": str(job.get("cluster_id") or "in-cluster-local"),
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
    def _node_host_fits(
        node: dict[str, Any],
        *,
        cpus_needed: int = 0,
        mem_needed: float = 0.0,
        storage_needed: float = 0.0,
    ) -> bool:
        if node.get("free_cpus") is not None and int(node["free_cpus"]) < cpus_needed:
            return False
        if node.get("free_memory_gib") is not None and float(node["free_memory_gib"]) < mem_needed:
            return False
        if (
            storage_needed > 0.0
            and node.get("free_storage_gib") is not None
            and float(node["free_storage_gib"]) < storage_needed
        ):
            return False
        return True

    @classmethod
    def _select_nodes(
        cls,
        nodes: list[dict[str, Any]],
        *,
        gpus_needed: int,
        strategy: str,
        cpus_needed: int = 0,
        mem_needed: float = 0.0,
        storage_needed: float = 0.0,
    ) -> list[tuple[dict[str, Any], int]] | None:
        total_free = sum(int(n["free_gpus"]) for n in nodes)
        if total_free < gpus_needed:
            return None
        # Single-node fit first when possible (preserves Gang locality & host CPU/RAM/Storage fit)
        single_fits = [
            n
            for n in nodes
            if int(n["free_gpus"]) >= gpus_needed
            and cls._node_host_fits(
                n, cpus_needed=cpus_needed, mem_needed=mem_needed, storage_needed=storage_needed
            )
        ]
        if single_fits:
            if strategy == "bin_pack":
                chosen = min(single_fits, key=lambda n: (int(n["free_gpus"]), str(n["node"])))
            else:
                chosen = max(single_fits, key=lambda n: (int(n["free_gpus"]), str(n["node"])))
            return [(chosen, gpus_needed)]
        # Multi-node allocation (if a single node lacked host CPU/RAM, do not split 1-GPU job)
        if gpus_needed <= 1:
            return None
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
        cluster_id: str | None = None,
        now_ts: float | None = None,
    ) -> dict[str, Any]:
        ts = time.time() if now_ts is None else float(now_ts)
        policy = self.get_policy(tenant_id)
        nodes: list[dict[str, Any]] = [
            {
                "node": str(n["node"]),
                "total_gpus": int(n["total_gpus"]),
                "free_gpus": int(n.get("free_gpus", n["total_gpus"])),
                **({"gpu_sku": str(n["gpu_sku"])} if n.get("gpu_sku") else {}),
                **({"nvlink_enabled": bool(n["nvlink_enabled"])} if "nvlink_enabled" in n else {}),
                **({"is_mig": bool(n["is_mig"])} if "is_mig" in n else {}),
                **(
                    {"eta_free_minutes": float(n["eta_free_minutes"])}
                    if n.get("eta_free_minutes") is not None
                    else {}
                ),
                **({"total_cpus": int(n["total_cpus"])} if n.get("total_cpus") is not None else {}),
                **(
                    {"free_cpus": int(n["free_cpus"])}
                    if n.get("free_cpus") is not None
                    else (
                        {"free_cpus": int(n["total_cpus"])}
                        if n.get("total_cpus") is not None
                        else {}
                    )
                ),
                **(
                    {"total_memory_gib": float(n["total_memory_gib"])}
                    if n.get("total_memory_gib") is not None
                    else {}
                ),
                **(
                    {"free_memory_gib": float(n["free_memory_gib"])}
                    if n.get("free_memory_gib") is not None
                    else (
                        {"free_memory_gib": float(n["total_memory_gib"])}
                        if n.get("total_memory_gib") is not None
                        else {}
                    )
                ),
                **(
                    {"total_storage_gib": float(n["total_storage_gib"])}
                    if n.get("total_storage_gib") is not None
                    else {}
                ),
                **(
                    {"free_storage_gib": float(n["free_storage_gib"])}
                    if n.get("free_storage_gib") is not None
                    else (
                        {"free_storage_gib": float(n["total_storage_gib"])}
                        if n.get("total_storage_gib") is not None
                        else {}
                    )
                ),
                **({"temp_c": float(n["temp_c"])} if n.get("temp_c") is not None else {}),
                **(
                    {"ecc_sbe_count": int(n["ecc_sbe_count"])}
                    if n.get("ecc_sbe_count") is not None
                    else {}
                ),
            }
            for n in cluster_nodes
        ]
        tot_g = sum(n["total_gpus"] for n in nodes)
        ranked = self.rank_queue(
            tenant_id,
            cluster_total_gpus=max(1, tot_g),
            cluster_id=cluster_id,
            now_ts=ts,
        )

        dispatched: list[dict[str, Any]] = []
        mixed_cpu_dispatched: list[dict[str, Any]] = []
        reclaimed_spilled_cpu_jobs: list[dict[str, Any]] = []
        drained_back_cpu_jobs: list[dict[str, Any]] = []
        health_evacuated_jobs: list[dict[str, Any]] = []
        preempted: list[dict[str, Any]] = []
        preemption_notifications: list[dict[str, Any]] = []
        backfilled: list[dict[str, Any]] = []
        still_waiting: list[str] = []

        # APEX v5 Stability:
        #   (A) Speed-Safe Thermal/ECC Live Checkpoint Evacuation off overheating/ECC-warning GPU nodes
        #   (B) Proactive CPU Drain-Back from busy GPU nodes back to freed CPU-only nodes
        #   (C) Instant GPU-Priority CPU Reclaim & DataLoader Anti-Throttling Guard
        node_by_name_all = {n["node"]: n for n in nodes}
        all_running_pre = self.list_jobs(tenant_id, state="Running", cluster_id=cluster_id)
        run_by_id_all = {str(r["id"]): r for r in all_running_pre}

        if all_running_pre and any(
            (n.get("temp_c") is not None and float(n["temp_c"]) >= 80.0)
            or int(n.get("ecc_sbe_count") or 0) > 0
            for n in nodes
        ):
            evac_actions = plan_thermal_ecc_evacuations(
                running_jobs=all_running_pre,
                cluster_nodes=nodes,
            )
            for ev in evac_actions:
                ej = run_by_id_all.get(str(ev["job_id"]))
                src_nd = node_by_name_all.get(str(ev["from_node"]))
                dst_nd = node_by_name_all.get(str(ev["to_node"]))
                if ej is None or src_nd is None or dst_nd is None or ej["state"] != "Running":
                    continue
                ev_g = int(ev["gpus"])
                if int(dst_nd["free_gpus"]) < ev_g:
                    continue
                src_nd["free_gpus"] = min(
                    int(src_nd["total_gpus"]), int(src_nd["free_gpus"]) + ev_g
                )
                dst_nd["free_gpus"] = max(0, int(dst_nd["free_gpus"]) - ev_g)
                req_c = int(ej.get("cpus", 0))
                req_m = float(ej.get("memory_gib", 0.0))
                req_st = max(0.0, float(ej.get("storage_gib", 0.0)))
                if src_nd.get("free_cpus") is not None:
                    cap_sc = int(src_nd.get("total_cpus") or (int(src_nd["free_cpus"]) + req_c))
                    src_nd["free_cpus"] = min(cap_sc, int(src_nd["free_cpus"]) + req_c)
                if dst_nd.get("free_cpus") is not None:
                    dst_nd["free_cpus"] = max(0, int(dst_nd["free_cpus"]) - req_c)
                if src_nd.get("free_memory_gib") is not None:
                    cap_sm = float(
                        src_nd.get("total_memory_gib") or (float(src_nd["free_memory_gib"]) + req_m)
                    )
                    src_nd["free_memory_gib"] = min(
                        cap_sm, float(src_nd["free_memory_gib"]) + req_m
                    )
                if dst_nd.get("free_memory_gib") is not None:
                    dst_nd["free_memory_gib"] = max(0.0, float(dst_nd["free_memory_gib"]) - req_m)
                if req_st > 0.0:
                    if src_nd.get("free_storage_gib") is not None:
                        cap_sst = float(
                            src_nd.get("total_storage_gib")
                            or (float(src_nd["free_storage_gib"]) + req_st)
                        )
                        src_nd["free_storage_gib"] = round(
                            min(cap_sst, float(src_nd["free_storage_gib"]) + req_st), 2
                        )
                    if dst_nd.get("free_storage_gib") is not None:
                        dst_nd["free_storage_gib"] = round(
                            max(0.0, float(dst_nd["free_storage_gib"]) - req_st), 2
                        )
                ej["assigned_nodes"] = [{"node": dst_nd["node"], "gpus": ev_g}]
                ej["last_checkpoint_id"] = f"ckpt-{ej['id']}-health-evac"
                ej["placement_reason"] = "thermal_ecc_speed_safe_evacuation"
                with self._lock:
                    self._store.put(_NS_JOBS, ej["id"], ej, tenant_id=tenant_id)
                health_evacuated_jobs.append(ev)

        if all_running_pre and any(
            int(r.get("gpus", 0)) == 0 and bool(r.get("spilled_on_gpu_node", False))
            for r in all_running_pre
        ):
            drain_actions = plan_proactive_cpu_drain_back(
                running_jobs=all_running_pre,
                cluster_nodes=nodes,
            )
            for da in drain_actions:
                dj = run_by_id_all.get(str(da["job_id"]))
                src_nd = node_by_name_all.get(str(da["from_node"]))
                dst_nd = node_by_name_all.get(str(da["to_node"]))
                if dj is None or src_nd is None or dst_nd is None or dj["state"] != "Running":
                    continue
                req_c = int(da["cpus"])
                req_m = float(da["memory_gib"])
                req_st_d = max(0.0, float(dj.get("storage_gib", 0.0)))
                if src_nd.get("free_cpus") is not None:
                    cap_sc = int(src_nd.get("total_cpus") or (int(src_nd["free_cpus"]) + req_c))
                    src_nd["free_cpus"] = min(cap_sc, int(src_nd["free_cpus"]) + req_c)
                if dst_nd.get("free_cpus") is not None:
                    dst_nd["free_cpus"] = max(0, int(dst_nd["free_cpus"]) - req_c)
                if src_nd.get("free_memory_gib") is not None:
                    cap_sm = float(
                        src_nd.get("total_memory_gib") or (float(src_nd["free_memory_gib"]) + req_m)
                    )
                    src_nd["free_memory_gib"] = min(
                        cap_sm, float(src_nd["free_memory_gib"]) + req_m
                    )
                if dst_nd.get("free_memory_gib") is not None:
                    dst_nd["free_memory_gib"] = max(0.0, float(dst_nd["free_memory_gib"]) - req_m)
                if req_st_d > 0.0:
                    if src_nd.get("free_storage_gib") is not None:
                        cap_sd = float(
                            src_nd.get("total_storage_gib")
                            or (float(src_nd["free_storage_gib"]) + req_st_d)
                        )
                        src_nd["free_storage_gib"] = round(
                            min(cap_sd, float(src_nd["free_storage_gib"]) + req_st_d), 2
                        )
                    if dst_nd.get("free_storage_gib") is not None:
                        dst_nd["free_storage_gib"] = round(
                            max(0.0, float(dst_nd["free_storage_gib"]) - req_st_d), 2
                        )
                dj["assigned_nodes"] = [
                    {"node": dst_nd["node"], "gpus": 0, "cpus": req_c, "memory_gib": req_m}
                ]
                dj["spilled_on_gpu_node"] = False
                dj["placement_reason"] = "proactive_cpu_drain_back"
                with self._lock:
                    self._store.put(_NS_JOBS, dj["id"], dj, tenant_id=tenant_id)
                drained_back_cpu_jobs.append(da)
            if drain_actions:
                all_running_pre = self.list_jobs(tenant_id, state="Running", cluster_id=cluster_id)

        if bool(policy["preemption_enabled"]) and any(
            int(r.get("gpus", 0)) == 0 and bool(r.get("spilled_on_gpu_node", False))
            for r in all_running_pre
        ):
            queued_gpu_pre = [
                j
                for j in (self.get_job(e["job_id"], tenant_id=tenant_id) for e in ranked)
                if j is not None
                and j["state"] in {"Queued", "PausedByPreemption"}
                and int(j.get("gpus", 1)) >= 1
            ]
            cpu_reclaims = plan_gpu_priority_cpu_reclaims(
                queued_gpu_jobs=queued_gpu_pre,
                running_jobs=all_running_pre,
                cluster_nodes=nodes,
                now_ts=ts,
            )
            run_by_id_pre = {str(r["id"]): r for r in all_running_pre}
            for ract in cpu_reclaims:
                v = run_by_id_pre.get(str(ract["victim_job_id"]))
                if v is None or v["state"] != "Running":
                    continue
                for an in v.get("assigned_nodes") or []:
                    target = node_by_name_all.get(str(an["node"]))
                    if target is not None:
                        if target.get("free_cpus") is not None:
                            cap_c = int(
                                target.get("total_cpus")
                                or (int(target["free_cpus"]) + int(v.get("cpus", 4)))
                            )
                            target["free_cpus"] = min(
                                cap_c, int(target["free_cpus"]) + int(v.get("cpus", 4))
                            )
                        if target.get("free_memory_gib") is not None:
                            cap_m = float(
                                target.get("total_memory_gib")
                                or (
                                    float(target["free_memory_gib"])
                                    + float(v.get("memory_gib", 16.0))
                                )
                            )
                            target["free_memory_gib"] = min(
                                cap_m,
                                float(target["free_memory_gib"]) + float(v.get("memory_gib", 16.0)),
                            )
                        v_st = max(0.0, float(v.get("storage_gib", 0.0)))
                        if target.get("free_storage_gib") is not None and v_st > 0.0:
                            cap_st = float(
                                target.get("total_storage_gib")
                                or (float(target["free_storage_gib"]) + v_st)
                            )
                            target["free_storage_gib"] = round(
                                min(cap_st, float(target["free_storage_gib"]) + v_st), 2
                            )
                v["state"] = "PausedByPreemption"
                v["spilled_on_gpu_node"] = False
                v["preemption_count"] = int(v.get("preemption_count", 0)) + 1
                v["last_checkpoint_id"] = f"ckpt-{v['id']}-reclaim-{v['preemption_count']}"
                v["assigned_nodes"] = []
                v["paused_by_job_id"] = str(ract["preempted_by"])
                with self._lock:
                    self._store.put(_NS_JOBS, v["id"], v, tenant_id=tenant_id)
                if self._metrics is not None and hasattr(self._metrics, "inc_preemptions"):
                    self._metrics.inc_preemptions()
                reclaimed_spilled_cpu_jobs.append(ract)
                preempted.append(
                    {
                        "victim_job_id": v["id"],
                        "victim_team": v["team_id"],
                        "victim_owner": v["owner_id"],
                        "preemption_bucket": "cpu_spillover_reclaim",
                        "preemption_reason": ract["reason"],
                        "preempted_by": ract["preempted_by"],
                        "freed_gpus": 0,
                        "freed_cpus": ract["freed_cpus"],
                        "freed_memory_gib": ract["freed_memory_gib"],
                        "saved_checkpoint_id": v["last_checkpoint_id"],
                    }
                )
                preemption_notifications.append(
                    {
                        "recipient_owner_id": v["owner_id"],
                        "victim_job_id": v["id"],
                        "message": (
                            f"Spilled CPU job '{v['name']}' reclaimed from GPU node {ract['node']} "
                            f"({ract['reason']}); auto-resume queued from {v['last_checkpoint_id']}."
                        ),
                        "saved_checkpoint_id": v["last_checkpoint_id"],
                    }
                )

        # APEX v4 Surgical Spot Preemption + Global Optimal Hungarian Bipartite + Turbo Plan
        bipartite_dispatched_ids: set[str] = set()
        apex_v3_turbo_plan: dict[str, list[dict[str, Any]]] | None = None
        if str(policy["algorithm"]) == "apex_throughput_flow" and any(
            int(n["total_gpus"]) > 0 and "gpu_sku" in n for n in nodes
        ):
            waiting_docs: list[dict[str, Any]] = []
            calibrated_waiting: list[dict[str, Any]] = []
            for entry in ranked:
                jdoc = self.get_job(entry["job_id"], tenant_id=tenant_id)
                if (
                    jdoc is not None
                    and jdoc["state"] in {"Queued", "PausedByPreemption"}
                    and int(jdoc.get("gpus", 1)) >= 1
                ):
                    waiting_docs.append(jdoc)
                    cmin, csm, _bf = self.calibrate_job_estimates(tenant_id, jdoc)
                    cal_copy = dict(jdoc)
                    cal_copy["estimated_minutes"] = cmin
                    cal_copy["expected_sm_util_pct"] = csm
                    calibrated_waiting.append(cal_copy)
            running_docs = self.list_jobs(tenant_id, state="Running", cluster_id=cluster_id)
            node_by_name = {n["node"]: n for n in nodes}

            # APEX v4: Execute surgical spot-only preemptions BEFORE Hungarian matching to unlock
            # starving >=4-GPU gangs, tight deadlines (incl. fast-slot upgrades), & short high-tier jobs!
            if bool(policy["preemption_enabled"]) and waiting_docs and running_docs:
                spot_actions = plan_apex_v4_surgical_spot_preemptions(
                    queued_jobs=calibrated_waiting,
                    running_jobs=running_docs,
                    cluster_nodes=nodes,
                    now_ts=ts,
                    require_checkpoint=bool(policy["require_checkpoint_for_preemption"]),
                )
                run_by_id = {str(r["id"]): r for r in running_docs}
                for act in spot_actions:
                    v = run_by_id.get(str(act["victim_job_id"]))
                    if v is None or v["state"] != "Running":
                        continue
                    for an in v.get("assigned_nodes") or []:
                        target = node_by_name.get(str(an["node"]))
                        if target is not None:
                            target["free_gpus"] = min(
                                target["total_gpus"], target["free_gpus"] + int(an["gpus"])
                            )
                            if target.get("free_cpus") is not None:
                                cap_vc = int(
                                    target.get("total_cpus")
                                    or (int(target["free_cpus"]) + int(v.get("cpus", 0)))
                                )
                                target["free_cpus"] = min(
                                    cap_vc, int(target["free_cpus"]) + int(v.get("cpus", 0))
                                )
                            if target.get("free_memory_gib") is not None:
                                cap_vm = float(
                                    target.get("total_memory_gib")
                                    or (
                                        float(target["free_memory_gib"])
                                        + float(v.get("memory_gib", 0.0))
                                    )
                                )
                                target["free_memory_gib"] = min(
                                    cap_vm,
                                    float(target["free_memory_gib"])
                                    + float(v.get("memory_gib", 0.0)),
                                )
                            v_st = max(0.0, float(v.get("storage_gib", 0.0)))
                            if target.get("free_storage_gib") is not None and v_st > 0.0:
                                cap_vst = float(
                                    target.get("total_storage_gib")
                                    or (float(target["free_storage_gib"]) + v_st)
                                )
                                target["free_storage_gib"] = round(
                                    min(cap_vst, float(target["free_storage_gib"]) + v_st), 2
                                )
                    v["state"] = "PausedByPreemption"
                    v["preemption_count"] = int(v.get("preemption_count", 0)) + 1
                    v["last_checkpoint_id"] = f"ckpt-{v['id']}-preempt-{v['preemption_count']}"
                    v["assigned_nodes"] = []
                    v["paused_by_job_id"] = str(act["preempted_by"])
                    with self._lock:
                        self._store.put(_NS_JOBS, v["id"], v, tenant_id=tenant_id)
                    if self._metrics is not None and hasattr(self._metrics, "inc_preemptions"):
                        self._metrics.inc_preemptions()
                    preempted.append(
                        {
                            "victim_job_id": v["id"],
                            "victim_team": v["team_id"],
                            "victim_owner": v["owner_id"],
                            "preemption_bucket": "spot",
                            "preemption_reason": act["reason"],
                            "preempted_by": act["preempted_by"],
                            "freed_gpus": v["gpus"],
                            "saved_checkpoint_id": v["last_checkpoint_id"],
                        }
                    )
                    preemption_notifications.append(
                        {
                            "recipient_owner_id": v["owner_id"],
                            "victim_job_id": v["id"],
                            "message": (
                                f"Spot job '{v['name']}' checkpoint-paused ({act['reason']}) for job '{act['preempted_by']}'; "
                                f"auto-resume queued from {v['last_checkpoint_id']}."
                            ),
                            "saved_checkpoint_id": v["last_checkpoint_id"],
                        }
                    )
                if spot_actions:
                    running_docs = self.list_jobs(tenant_id, state="Running", cluster_id=cluster_id)

            active_teams = {
                str(j.get("team_id", "default")) for j in [*waiting_docs, *running_docs]
            }
            hl_h = float(policy["fair_share_half_life_hours"])
            team_usage_map = {
                t: self.effective_team_usage(tenant_id, t, half_life_hours=hl_h, now_ts=ts)
                for t in active_teams
            }
            doc_by_id = {str(d["id"]): d for d in waiting_docs}
            bipartite_matches = match_apex_bipartite_batch(
                calibrated_waiting,
                nodes,
                team_usage_map=team_usage_map,
                running_jobs=running_docs,
                now_ts=ts,
            )
            for m_cal_job, m_nd, m_detail in bipartite_matches:
                m_job = doc_by_id.get(str(m_cal_job["id"]))
                target_nd = node_by_name.get(str(m_nd["node"]))
                if m_job is None or target_nd is None:
                    continue
                needed = int(m_job["gpus"])
                if int(target_nd["free_gpus"]) < needed:
                    continue
                if not self._node_host_fits(
                    target_nd,
                    cpus_needed=int(m_job.get("cpus", 0)),
                    mem_needed=float(m_job.get("memory_gib", 0.0)),
                    storage_needed=float(m_job.get("storage_gib", 0.0)),
                ):
                    continue
                was_resumed = m_job["state"] == "PausedByPreemption"
                target_nd["free_gpus"] -= needed
                if target_nd.get("free_cpus") is not None:
                    target_nd["free_cpus"] = max(
                        0, int(target_nd["free_cpus"]) - int(m_job.get("cpus", 0))
                    )
                if target_nd.get("free_memory_gib") is not None:
                    target_nd["free_memory_gib"] = max(
                        0.0,
                        float(target_nd["free_memory_gib"]) - float(m_job.get("memory_gib", 0.0)),
                    )
                if (
                    target_nd.get("free_storage_gib") is not None
                    and float(m_job.get("storage_gib", 0.0)) > 0.0
                ):
                    target_nd["free_storage_gib"] = round(
                        max(
                            0.0,
                            float(target_nd["free_storage_gib"])
                            - float(m_job.get("storage_gib", 0.0)),
                        ),
                        2,
                    )
                bipartite_assigned = [{"node": target_nd["node"], "gpus": needed}]
                m_job["state"] = "Running"
                m_job["assigned_nodes"] = bipartite_assigned
                m_job["started_at_ts"] = ts
                if was_resumed:
                    m_job["immune_until"] = ts + float(policy["preemption_immunity_seconds"])
                with self._lock:
                    self._store.put(_NS_JOBS, m_job["id"], m_job, tenant_id=tenant_id)
                bipartite_dispatched_ids.add(str(m_job["id"]))
                dispatched.append(
                    {
                        "job_id": m_job["id"],
                        "name": m_job["name"],
                        "priority_tier": m_job["priority_tier"],
                        "backfilled": False,
                        "bipartite_matched": True,
                        "apex_version": "v5",
                        "matching_solver": m_detail.get("matching_solver", "hungarian_exact"),
                        "bipartite_utility": m_detail["bipartite_utility"],
                        "resumed_from_checkpoint": m_job["last_checkpoint_id"]
                        if was_resumed
                        else None,
                        "assigned_nodes": bipartite_assigned,
                    }
                )
            still_q = [d for d in waiting_docs if str(d["id"]) not in bipartite_dispatched_ids]
            running_after = self.list_jobs(tenant_id, state="Running", cluster_id=cluster_id)
            apex_v3_turbo_plan = plan_apex_v3_turbo_actions(
                queued_jobs=still_q,
                running_jobs=running_after,
                cluster_nodes=nodes,
                now_ts=ts,
            )

        for entry in ranked:
            if str(entry["job_id"]) in bipartite_dispatched_ids:
                continue
            job = self.get_job(entry["job_id"], tenant_id=tenant_id)
            if job is None or job["state"] not in {"Queued", "PausedByPreemption"}:
                continue
            needed = int(job["gpus"])
            if needed == 0:
                continue

            alloc = self._select_nodes(
                nodes,
                gpus_needed=needed,
                strategy=str(policy["placement_strategy"]),
                cpus_needed=int(job.get("cpus", 0)),
                mem_needed=float(job.get("memory_gib", 0.0)),
                storage_needed=float(job.get("storage_gib", 0.0)),
            )

            # Attempt checkpoint-safe SCOPED preemption when higher-priority job cannot fit
            if alloc is None and bool(policy["preemption_enabled"]):
                req_rank = TIER_BASE_SCORE.get(str(job["priority_tier"]), 200.0)
                req_team = str(job.get("team_id", "default"))
                pscope = str(policy.get("preemption_scope", "borrowed_and_own_team"))
                running = self.list_jobs(tenant_id, state="Running", cluster_id=cluster_id)
                scored_victims: list[tuple[int, float, float, dict[str, Any]]] = []
                for r in running:
                    if not bool(r.get("preemptible", True)):
                        continue
                    if TIER_BASE_SCORE.get(str(r["priority_tier"]), 200.0) >= req_rank:
                        continue
                    if float(r.get("immune_until", 0.0)) > ts:
                        continue
                    if bool(policy["require_checkpoint_for_preemption"]) and not bool(
                        r.get("checkpoint_ready")
                    ):
                        continue
                    bucket = preemption_victim_bucket(
                        r, requester_team=req_team, preemption_scope=pscope
                    )
                    if bucket is None:
                        continue
                    scored_victims.append(
                        (
                            bucket,
                            TIER_BASE_SCORE.get(str(r["priority_tier"]), 200.0),
                            -float(r.get("started_at_ts") or 0.0),
                            r,
                        )
                    )
                scored_victims.sort(key=lambda item: (item[0], item[1], item[2]))
                deficit = needed - sum(n["free_gpus"] for n in nodes)
                chosen_victims: list[tuple[int, dict[str, Any]]] = []
                freed = 0
                if deficit > 0:
                    for bucket, _tr, _st, v in scored_victims:
                        chosen_victims.append((bucket, v))
                        freed += int(v["gpus"])
                        if freed >= deficit:
                            break
                if deficit > 0 and freed >= deficit:
                    bucket_names = {0: "spot", 1: "borrowed", 2: "own_team", 3: "cross_team"}
                    node_by_name = {n["node"]: n for n in nodes}
                    for bucket, v in chosen_victims:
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
                        preempt_ev = {
                            "victim_job_id": v["id"],
                            "victim_team": v["team_id"],
                            "victim_owner": v["owner_id"],
                            "preemption_bucket": bucket_names.get(bucket, "spot"),
                            "preempted_by": job["id"],
                            "freed_gpus": v["gpus"],
                            "saved_checkpoint_id": v["last_checkpoint_id"],
                        }
                        preempted.append(preempt_ev)
                        preemption_notifications.append(
                            {
                                "recipient_owner_id": v["owner_id"],
                                "victim_job_id": v["id"],
                                "message": (
                                    f"Job '{v['name']}' paused by higher-priority job '{job['name']}'; "
                                    f"auto-resume queued from checkpoint {v['last_checkpoint_id']}."
                                ),
                                "saved_checkpoint_id": v["last_checkpoint_id"],
                            }
                        )
                    alloc = self._select_nodes(
                        nodes,
                        gpus_needed=needed,
                        strategy=str(policy["placement_strategy"]),
                        cpus_needed=int(job.get("cpus", 0)),
                        mem_needed=float(job.get("memory_gib", 0.0)),
                        storage_needed=float(job.get("storage_gib", 0.0)),
                    )

            if alloc is None:
                still_waiting.append(job["id"])
                continue

            was_resumed = job["state"] == "PausedByPreemption"
            assigned: list[dict[str, Any]] = []
            for node_obj, count in alloc:
                node_obj["free_gpus"] -= count
                if len(alloc) == 1:
                    if node_obj.get("free_cpus") is not None:
                        node_obj["free_cpus"] = max(
                            0, int(node_obj["free_cpus"]) - int(job.get("cpus", 0))
                        )
                    if node_obj.get("free_memory_gib") is not None:
                        node_obj["free_memory_gib"] = max(
                            0.0,
                            float(node_obj["free_memory_gib"]) - float(job.get("memory_gib", 0.0)),
                        )
                    if (
                        node_obj.get("free_storage_gib") is not None
                        and float(job.get("storage_gib", 0.0)) > 0.0
                    ):
                        node_obj["free_storage_gib"] = round(
                            max(
                                0.0,
                                float(node_obj["free_storage_gib"])
                                - float(job.get("storage_gib", 0.0)),
                            ),
                            2,
                        )
                assigned.append({"node": node_obj["node"], "gpus": count})
            job["state"] = "Running"
            job["assigned_nodes"] = assigned
            job["started_at_ts"] = ts
            if was_resumed:
                job["immune_until"] = ts + float(policy["preemption_immunity_seconds"])
            with self._lock:
                self._store.put(_NS_JOBS, job["id"], job, tenant_id=tenant_id)
            disp_item = {
                "job_id": job["id"],
                "name": job["name"],
                "priority_tier": job["priority_tier"],
                "backfilled": False,
                "resumed_from_checkpoint": job["last_checkpoint_id"] if was_resumed else None,
                "assigned_nodes": assigned,
            }
            dispatched.append(disp_item)

        # Phase 2: Mixed CPU-Only Dispatch (`gpus == 0`) — CPU-only nodes first, then Two-Tier GPU-node spillover
        for entry in ranked:
            job = self.get_job(entry["job_id"], tenant_id=tenant_id)
            if (
                job is None
                or job["state"] not in {"Queued", "PausedByPreemption"}
                or int(job.get("gpus", 1)) != 0
            ):
                continue
            chosen_nd, is_spilled, place_reason = select_mixed_cpu_node(job, nodes)
            if chosen_nd is None:
                still_waiting.append(job["id"])
                continue
            req_c = max(1, int(job.get("cpus", 4)))
            req_m = max(1.0, float(job.get("memory_gib", 16.0)))
            if chosen_nd.get("free_cpus") is not None:
                chosen_nd["free_cpus"] = max(0, int(chosen_nd["free_cpus"]) - req_c)
            if chosen_nd.get("free_memory_gib") is not None:
                chosen_nd["free_memory_gib"] = max(0.0, float(chosen_nd["free_memory_gib"]) - req_m)
            req_st = max(0.0, float(job.get("storage_gib", 0.0)))
            if chosen_nd.get("free_storage_gib") is not None and req_st > 0.0:
                chosen_nd["free_storage_gib"] = round(
                    max(0.0, float(chosen_nd["free_storage_gib"]) - req_st), 2
                )
            was_resumed = job["state"] == "PausedByPreemption"
            cpu_assigned = [
                {"node": chosen_nd["node"], "gpus": 0, "cpus": req_c, "memory_gib": req_m}
            ]
            job["state"] = "Running"
            job["assigned_nodes"] = cpu_assigned
            job["spilled_on_gpu_node"] = bool(is_spilled)
            job["placement_reason"] = place_reason
            job["started_at_ts"] = ts
            if was_resumed:
                job["immune_until"] = ts + float(policy["preemption_immunity_seconds"])
            with self._lock:
                self._store.put(_NS_JOBS, job["id"], job, tenant_id=tenant_id)
            cpu_disp = {
                "job_id": job["id"],
                "name": job["name"],
                "priority_tier": job["priority_tier"],
                "workload_class": "cpu_only",
                "spilled_on_gpu_node": bool(is_spilled),
                "placement_reason": place_reason,
                "backfilled": False,
                "resumed_from_checkpoint": job["last_checkpoint_id"] if was_resumed else None,
                "assigned_nodes": cpu_assigned,
            }
            dispatched.append(cpu_disp)
            mixed_cpu_dispatched.append(cpu_disp)

        return {
            "algorithm": policy["algorithm"],
            "placement_strategy": policy["placement_strategy"],
            "dispatched": dispatched,
            "mixed_cpu_dispatched": mixed_cpu_dispatched,
            "reclaimed_spilled_cpu_jobs": reclaimed_spilled_cpu_jobs,
            "drained_back_cpu_jobs": drained_back_cpu_jobs,
            "health_evacuated_jobs": health_evacuated_jobs,
            "backfilled": backfilled,
            "preempted": preempted,
            "preemption_notifications": preemption_notifications,
            "still_waiting": still_waiting,
            "remaining_nodes": nodes,
            **(
                {"apex_v3_turbo_plan": apex_v3_turbo_plan} if apex_v3_turbo_plan is not None else {}
            ),
        }

    # --- What-If Policy Simulator (Non-Destructive Dry-Run Comparison) ---
    def simulate_policies(
        self,
        tenant_id: str,
        *,
        algorithms: list[str],
        cluster_nodes: list[dict[str, Any]],
        now_ts: float | None = None,
    ) -> dict[str, Any]:
        ts = time.time() if now_ts is None else float(now_ts)
        base_policy = self.get_policy(tenant_id)
        all_jobs = self.list_jobs(tenant_id)
        running = [j for j in all_jobs if j["state"] == "Running"]
        waiting = [j for j in all_jobs if j["state"] in {"Queued", "PausedByPreemption"}]
        tot_g = max(1, sum(int(n["total_gpus"]) for n in cluster_nodes))
        init_free = sum(int(n.get("free_gpus", n["total_gpus"])) for n in cluster_nodes)

        comparisons: list[dict[str, Any]] = []
        for raw_alg in algorithms:
            alg = str(raw_alg).strip().lower()
            if alg not in SUPPORTED_ALGORITHMS:
                raise ValueError(f"Unsupported algorithm '{alg}'")
            sim_pol = dict(base_policy, algorithm=alg)
            ranked: list[tuple[float, float, dict[str, Any]]] = []
            for j in waiting:
                sc, _bd = self._score_job(
                    j,
                    policy=sim_pol,
                    running_jobs=running,
                    cluster_totals=(tot_g, tot_g * 16, tot_g * 128.0),
                    now_ts=ts,
                )
                ranked.append((sc, -float(j["submitted_at_ts"]), j))
            ranked.sort(key=lambda item: (item[0], item[1]), reverse=True)

            free = init_free
            dispatched_ids: list[str] = []
            backfilled_ids: list[str] = []
            head_blocked = False
            for _sc, _tie, j in ranked:
                need = int(j["gpus"])
                if not head_blocked and need <= free:
                    free -= need
                    dispatched_ids.append(j["id"])
                elif alg != "fifo" and need <= free:
                    free -= need
                    dispatched_ids.append(j["id"])
                    backfilled_ids.append(j["id"])
                else:
                    head_blocked = True

            used_after = tot_g - free
            util_pct = round((used_after / tot_g) * 100.0, 1)
            comparisons.append(
                {
                    "algorithm": alg,
                    "top_order": [j["id"] for _s, _t, j in ranked],
                    "dispatched_count": len(dispatched_ids),
                    "backfilled_count": len(backfilled_ids),
                    "projected_gpu_utilization_pct": util_pct,
                }
            )

        best = (
            max(
                comparisons,
                key=lambda c: (c["projected_gpu_utilization_pct"], c["dispatched_count"]),
            )["algorithm"]
            if comparisons
            else base_policy["algorithm"]
        )
        return {
            "waiting_jobs_evaluated": len(waiting),
            "cluster_total_gpus": tot_g,
            "initial_free_gpus": init_free,
            "recommended_algorithm": best,
            "comparisons": comparisons,
        }

    def detect_cluster_gpu_mode(
        self,
        *,
        tenant_id: str,
        cluster_id: str,
        dra_device_class: str = "gpu.nvidia.com",
        cluster_registry: Any | None = None,
        k8s_executor: Any | None = None,
    ) -> str:
        """Auto-detect Kubernetes DRA v1 (`resource.k8s.io/v1`) vs legacy `nvidia.com/gpu` device-plugin (v4.31.0)."""
        dc = (dra_device_class or "gpu.nvidia.com").strip()
        path = f"/apis/resource.k8s.io/v1/deviceclasses/{dc}"
        try:
            if k8s_executor is not None:
                sc, _ = k8s_executor(cluster_id, "GET", path, None)
            elif cluster_registry is not None and hasattr(cluster_registry, "k8s_request"):
                sc, _ = cluster_registry.k8s_request(tenant_id, cluster_id, "GET", path, None)
            else:
                return "device_plugin"
            return "dra" if sc == 200 else "device_plugin"
        except Exception:
            return "device_plugin"

    def build_dra_claim_template(
        self,
        job_id: str,
        *,
        tenant_id: str,
        namespace: str = "default",
        dra_device_class: str = "gpu.nvidia.com",
    ) -> dict[str, Any] | None:
        """Build a Kubernetes `resource.k8s.io/v1` ResourceClaimTemplate for DRA GPU allocation (v4.31.0)."""
        job = self.get_job(job_id, tenant_id=tenant_id)
        if job is None:
            raise KeyError("JobNotFound")
        gpus = int(job.get("gpus", 0))
        if gpus <= 0:
            return None
        clean_ns = (namespace or "default").strip().lower()
        k8s_name = f"gp-job-{job['id'].replace('_', '-').lower()}"[:58]
        tpl_name = f"{k8s_name}-gpu"[:63]
        dc = (dra_device_class or "gpu.nvidia.com").strip()
        return {
            "apiVersion": "resource.k8s.io/v1",
            "kind": "ResourceClaimTemplate",
            "metadata": {
                "name": tpl_name,
                "namespace": clean_ns,
                "labels": {
                    "gpu-platform.io/job-id": str(job["id"]),
                    "gpu-platform.io/team": str(job.get("team_id", "default")),
                    "gpu-platform.io/managed-by": "kube-gpu-cloud",
                },
            },
            "spec": {
                "spec": {
                    "devices": {
                        "requests": [
                            {
                                "name": "gpu",
                                "exactly": {
                                    "deviceClassName": dc,
                                    "allocationMode": "ExactCount",
                                    "count": gpus,
                                },
                            }
                        ]
                    }
                }
            },
        }

    def build_k8s_job_manifest(
        self,
        job_id: str,
        *,
        tenant_id: str,
        namespace: str = "default",
        command: list[str] | None = None,
        default_image: str = "nvcr.io/nvidia/pytorch:24.10-py3",
        gpu_allocation_mode: str = "device_plugin",
        dra_device_class: str = "gpu.nvidia.com",
        dra_claim_template_name: str | None = None,
    ) -> dict[str, Any]:
        """P1-6 + v4.31.0: Synthesize a runnable Kubernetes `batch/v1 Job` combining GPU (DRA v1 ResourceClaimTemplate
        or legacy `nvidia.com/gpu`), CPU/RAM, Tier-1 ephemeral-storage, Tier-2/3 PVC/NFS/S3 mounts + initContainers,
        and imagePullSecrets.
        """
        job = self.get_job(job_id, tenant_id=tenant_id)
        if job is None:
            raise KeyError("JobNotFound")
        clean_ns = (namespace or "default").strip().lower()
        k8s_name = f"gp-job-{job['id'].replace('_', '-').lower()}"[:58]
        gpus = int(job.get("gpus", 0))
        cpus = max(1, int(job.get("cpus", 4)))
        mem_gi = max(1, int(round(float(job.get("memory_gib", 32.0)))))
        st_gi = float(job.get("storage_gib") or 0.0)
        mode = (gpu_allocation_mode or "device_plugin").strip().lower()
        use_dra = gpus > 0 and mode == "dra"

        requests: dict[str, str] = {"cpu": str(cpus), "memory": f"{mem_gi}Gi"}
        limits: dict[str, str] = {"cpu": str(cpus), "memory": f"{mem_gi}Gi"}
        if gpus > 0 and not use_dra:
            requests["nvidia.com/gpu"] = str(gpus)
            limits["nvidia.com/gpu"] = str(gpus)
        if st_gi > 0.0:
            st_str = f"{int(math.ceil(st_gi))}Gi"
            requests["ephemeral-storage"] = st_str
            limits["ephemeral-storage"] = st_str

        pod_st = job.get("pod_storage_spec") or {}
        volumes = list(pod_st.get("k8s_pod_volumes") or [])
        vol_mounts = list(pod_st.get("k8s_volume_mounts") or [])
        init_containers = list(pod_st.get("k8s_init_containers") or [])
        pull_secrets = list(job.get("image_pull_secrets") or [])

        res_block: dict[str, Any] = {"requests": requests, "limits": limits}
        if use_dra:
            res_block["claims"] = [{"name": "gpu"}]

        container: dict[str, Any] = {
            "name": "workload",
            "image": str(job.get("image") or default_image),
            "resources": res_block,
        }
        if command:
            container["command"] = [str(c) for c in command]
        if vol_mounts:
            container["volumeMounts"] = vol_mounts

        pod_spec: dict[str, Any] = {
            "restartPolicy": "Never",
            "containers": [container],
        }
        if use_dra:
            tpl_name = (dra_claim_template_name or f"{k8s_name}-gpu")[:63]
            pod_spec["resourceClaims"] = [{"name": "gpu", "resourceClaimTemplateName": tpl_name}]
        if init_containers:
            pod_spec["initContainers"] = init_containers
        if volumes:
            pod_spec["volumes"] = volumes
        if pull_secrets:
            pod_spec["imagePullSecrets"] = pull_secrets
        assigned = list(job.get("assigned_nodes") or [])
        if assigned and assigned[0].get("node"):
            pod_spec["nodeName"] = str(assigned[0]["node"])
        req_tags = [
            str(t).strip().lower() for t in (job.get("required_node_tags") or []) if str(t).strip()
        ]
        if req_tags:
            pod_spec["nodeSelector"] = {f"gpu-platform.io/tag-{t}": "true" for t in req_tags}
        git_repo = str(job.get("git_repo") or "").strip()
        if git_repo:
            volumes.append({"name": "git-repo", "emptyDir": {}})
            vol_mounts.append({"name": "git-repo", "mountPath": "/workspace/repo"})
            safe_br = (
                re.sub(r"[^a-zA-Z0-9._/-]", "", str(job.get("git_branch") or "main")) or "main"
            )
            init_containers.append(
                {
                    "name": "git-clone",
                    "image": "alpine/git:2.47.2",
                    "args": [
                        "clone",
                        "--depth",
                        "1",
                        "--branch",
                        safe_br,
                        git_repo,
                        "/workspace/repo",
                    ],
                    "volumeMounts": [{"name": "git-repo", "mountPath": "/workspace/repo"}],
                }
            )
            container["volumeMounts"] = vol_mounts
            pod_spec["initContainers"] = init_containers
            pod_spec["volumes"] = volumes
        if bool(job.get("mount_shared_cache", False)):
            volumes.append({"name": "shared-ml-cache", "emptyDir": {}})
            vol_mounts.append({"name": "shared-ml-cache", "mountPath": "/root/.cache"})
            container["volumeMounts"] = vol_mounts
            pod_spec["volumes"] = volumes
            container.setdefault("env", []).extend(
                [
                    {"name": "HF_HOME", "value": "/root/.cache/huggingface"},
                    {"name": "PIP_CACHE_DIR", "value": "/root/.cache/pip"},
                ]
            )

        return {
            "apiVersion": "batch/v1",
            "kind": "Job",
            "metadata": {
                "name": k8s_name,
                "namespace": clean_ns,
                "labels": {
                    "gpu-platform.io/job-id": str(job["id"]),
                    "gpu-platform.io/team": str(job.get("team_id", "default")),
                    "gpu-platform.io/gpu-mode": "dra"
                    if use_dra
                    else ("device_plugin" if gpus > 0 else "cpu_only"),
                    "gpu-platform.io/managed-by": "kube-gpu-cloud",
                },
            },
            "spec": {
                "backoffLimit": 1,
                "template": {
                    "metadata": {"labels": {"gpu-platform.io/job-id": str(job["id"])}},
                    "spec": pod_spec,
                },
            },
        }

    def record_k8s_job_launch(
        self,
        job_id: str,
        *,
        tenant_id: str,
        cluster_id: str,
        namespace: str,
        k8s_job_name: str,
        gpu_allocation_mode: str = "device_plugin",
        dra_claim_template_name: str | None = None,
    ) -> dict[str, Any]:
        """Persist live K8s batch/v1 Job reference on a scheduler job for automatic status back-sync (v4.30.0)."""
        with self._lock:
            job = self._store.get(_NS_JOBS, job_id)
            if job is None or job.get("tenant_id") != tenant_id:
                raise KeyError(f"Job '{job_id}' not found")
            ref = {
                "cluster_id": cluster_id,
                "namespace": namespace,
                "k8s_job_name": k8s_job_name,
                "gpu_allocation_mode": gpu_allocation_mode,
                "dra_claim_template_name": dra_claim_template_name,
                "k8s_state": "Active",
                "launched_at": datetime.now(UTC).isoformat(),
            }
            job["k8s_job_ref"] = ref
            if job.get("state") == "Queued":
                job["state"] = "Running"
            self._store.put(_NS_JOBS, job_id, job, tenant_id=tenant_id)
            return dict(job)

    def sync_k8s_job_status(
        self,
        job_id: str,
        *,
        tenant_id: str,
        cluster_registry: Any | None = None,
        k8s_executor: Any | None = None,
    ) -> dict[str, Any]:
        """Poll K8s batch/v1 Job status and auto-transition scheduler job on Succeeded/Failed to release RWO/storage (v4.30.0)."""
        job = self.get_job(job_id, tenant_id=tenant_id)
        if job is None:
            raise KeyError(f"Job '{job_id}' not found")
        ref = job.get("k8s_job_ref")
        if not isinstance(ref, dict) or not ref.get("k8s_job_name"):
            raise ValueError(
                f"Job '{job_id}' has not been launched to Kubernetes yet (no k8s_job_ref)"
            )
        cid = str(ref.get("cluster_id") or job.get("cluster_id") or "in-cluster-local")
        ns = str(ref.get("namespace") or "default")
        kname = str(ref["k8s_job_name"])
        path = f"/apis/batch/v1/namespaces/{ns}/jobs/{kname}"

        if k8s_executor is not None:
            sc, body = k8s_executor(cid, "GET", path, None)
        elif cluster_registry is not None and hasattr(cluster_registry, "k8s_request"):
            sc, body = cluster_registry.k8s_request(tenant_id, cid, "GET", path, None)
        else:
            raise ValueError("No Kubernetes cluster connector available for Job status sync")

        transitioned = False
        final_state = str(job.get("state") or "Running")
        k8s_state = str(ref.get("k8s_state") or "Active")
        if sc == 404:
            k8s_state = "NotFound"
            if final_state in {"Running", "Queued", "PausedByPreemption"}:
                self.complete_job(job_id, tenant_id=tenant_id)
                final_state = "Completed"
                transitioned = True
        elif sc == 200 and isinstance(body, dict):
            raw_st = body.get("status")
            st: dict[str, Any] = raw_st if isinstance(raw_st, dict) else {}
            succeeded = int(st.get("succeeded") or 0)
            failed = int(st.get("failed") or 0)
            active = int(st.get("active") or 0)
            if succeeded >= 1:
                k8s_state = "Succeeded"
                if final_state in {"Running", "Queued", "PausedByPreemption"}:
                    self.complete_job(job_id, tenant_id=tenant_id)
                    final_state = "Completed"
                    transitioned = True
            elif failed >= 1 and active == 0:
                k8s_state = "Failed"
                if final_state in {"Running", "Queued", "PausedByPreemption"}:
                    self.complete_job(job_id, tenant_id=tenant_id)
                    final_state = "Failed"
                    transitioned = True
            else:
                k8s_state = "Active" if active > 0 else "Pending"
        else:
            raise ValueError(f"K8s Job status fetch failed ({sc}): {body.get('message', '')}")

        with self._lock:
            cur = self._store.get(_NS_JOBS, job_id)
            if cur is not None:
                cur_ref = dict(cur.get("k8s_job_ref") or ref)
                cur_ref["k8s_state"] = k8s_state
                cur_ref["last_synced_at"] = datetime.now(UTC).isoformat()
                cur["k8s_job_ref"] = cur_ref
                if transitioned and final_state == "Failed":
                    cur["state"] = "Failed"
                self._store.put(_NS_JOBS, job_id, cur, tenant_id=tenant_id)
        return {
            "job_id": job_id,
            "cluster_id": cid,
            "namespace": ns,
            "k8s_job_name": kname,
            "k8s_state": k8s_state,
            "scheduler_state": final_state,
            "transitioned": transitioned,
        }

    def complete_job(
        self,
        job_id: str,
        *,
        tenant_id: str,
        cluster_nodes: list[dict[str, Any]] | None = None,
        actual_minutes: float | None = None,
        observed_sm_util_pct: float | None = None,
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

        elapsed_min = max(1.0, (ts - float(doc.get("started_at_ts") or ts)) / 60.0)
        obs_min = float(actual_minutes) if actual_minutes is not None else elapsed_min
        run_hours = max(0.05, obs_min / 60.0)
        self.record_team_usage(
            tenant_id=tenant_id,
            team_id=str(doc["team_id"]),
            gpu_hours=run_hours * int(doc["gpus"]),
            now_ts=ts,
        )
        if actual_minutes is not None or doc.get("started_at_ts") is not None:
            self.record_job_completion_telemetry(
                tenant_id=tenant_id,
                owner_id=str(doc.get("owner_id", "unknown")),
                workload_profile=str(doc.get("workload_profile", "llm_bf16")),
                estimated_minutes=float(doc.get("estimated_minutes", 60.0)),
                actual_minutes=obs_min,
                observed_sm_util_pct=observed_sm_util_pct,
            )

        # Auto-resume paused jobs on freed nodes when cluster_nodes provided (or reconstructed from assigned)
        nodes_for_resume = cluster_nodes
        if nodes_for_resume is None and assigned:
            nodes_for_resume = [
                {"node": a["node"], "total_gpus": int(a["gpus"]), "free_gpus": int(a["gpus"])}
                for a in assigned
            ]
        job_cid = str(doc.get("cluster_id") or "in-cluster-local")
        auto_resume = (
            self.dispatch_tick(
                tenant_id,
                cluster_nodes=nodes_for_resume,
                cluster_id=job_cid,
                now_ts=ts,
            )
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
            req_gpus = int(body.get("gpus", 1))
            req_cpus = int(body.get("cpus", 4))
            req_storage = max(
                0.0,
                float(
                    body.get("storage_gib")
                    if body.get("storage_gib") is not None
                    else (body.get("ephemeral_storage_gib") or 0.0)
                ),
            )
            raw_mounts = list(body.get("volume_mounts") or body.get("volumes") or [])
            req_minutes = float(
                body.get("estimated_minutes")
                if body.get("estimated_minutes") is not None
                else float(body.get("estimated_hours", 1.0)) * 60.0
            )
            req_sku = (
                "CPU-ONLY"
                if req_gpus == 0 and not body.get("gpu_sku")
                else str(body.get("gpu_sku", "NVIDIA-H100-80GB"))
            )
            raw_est_uc = int(
                body.get("estimated_microcredits")
                if body.get("estimated_microcredits") is not None
                else (body.get("estimated_cost_microcredits") or 0)
            )
            if raw_est_uc <= 0:
                if req_gpus == 0:
                    est_uc = max(
                        1, int(round(max(1, req_cpus) * (max(1.0, req_minutes) / 60.0) * 15))
                    )
                else:
                    sku_up = req_sku.upper()
                    hr_rate = (
                        1200
                        if "H100" in sku_up or "B200" in sku_up
                        else (
                            900
                            if "GB10" in sku_up or "A100" in sku_up
                            else (350 if "TITAN" in sku_up else 500)
                        )
                    )
                    est_uc = max(
                        1, int(round(max(1, req_gpus) * (max(1.0, req_minutes) / 60.0) * hr_rate))
                    )
            else:
                est_uc = raw_est_uc
            raw_priority = (
                "high"
                if bool(body.get("expedite", False))
                else str(body.get("priority_tier", "normal")).strip().lower()
            )
            priority_aliases = {
                "urgent": "high",
                "preemptible": "spot",
                "low": "spot",
                "critical": "emergency",
            }
            req_priority = priority_aliases.get(raw_priority, raw_priority)
            req_cid = str(body.get("cluster_id") or "").strip()
            if not req_cid or req_cid.lower() == "auto":
                reg = getattr(app.state, "cluster_registry", None)
                d_cls = (
                    reg.get_default_cluster(tid)
                    if (reg is not None and hasattr(reg, "get_default_cluster"))
                    else None
                )
                req_cid = str(d_cls["id"]) if (d_cls and d_cls.get("id")) else "in-cluster-local"
            resolved_team_id = str(body.get("team_id") or "").strip()
            gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
            if gr_mgr is not None:
                if not resolved_team_id or resolved_team_id == "default":
                    eff_gr = gr_mgr.resolve_effective(
                        tenant_id=tid,
                        owner_id=owner,
                        user_account_manager=getattr(app.state, "user_account_manager", None),
                        team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
                    )
                    resolved_team_id = str(eff_gr.get("team_id") or "default")
                ok_gr, viol = gr_mgr.check_action(
                    tenant_id=tid,
                    owner_id=owner,
                    user_account_manager=getattr(app.state, "user_account_manager", None),
                    team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
                    smart_allocator_manager=getattr(app.state, "smart_gpu_allocator_manager", None),
                    scheduling_policy_engine=eng,
                    gpus=req_gpus,
                    gpu_sku=None if req_gpus == 0 else (str(body.get("gpu_sku") or "") or None),
                    duration_hours=req_minutes / 60.0,
                    priority_tier=(
                        "urgent"
                        if (
                            raw_priority in {"urgent", "emergency", "critical"}
                            or bool(body.get("expedite", False))
                        )
                        else req_priority
                    ),
                    cluster_id=req_cid,
                    cluster_action="submit",
                    estimated_microcredits=est_uc,
                    storage_gib=req_storage if req_storage > 0.0 else None,
                )
                if not ok_gr and viol is not None:
                    return JSONResponse(
                        {"error": viol},
                        status_code=int(viol.get("status_code", 403)),
                    )
            resolved_mounts: list[dict[str, Any]] = []
            pod_storage_spec: dict[str, Any] | None = None
            if raw_mounts:
                vol_mgr = getattr(app.state, "volume_manager", None)
                if vol_mgr is not None and hasattr(vol_mgr, "resolve_volume_mounts"):
                    active_jobs = [
                        j
                        for j in eng.list_jobs(tid, cluster_id=req_cid)
                        if j.get("state") in {"Running", "Queued", "PausedByPreemption"}
                    ]
                    pod_storage_spec = vol_mgr.resolve_volume_mounts(
                        tenant_id=tid,
                        mounts=raw_mounts,
                        cluster_id=req_cid,
                        gpus=req_gpus,
                        active_jobs=active_jobs,
                        multi_node=bool(body.get("multi_node", False)) or req_gpus > 8,
                    )
                    resolved_mounts = list(pod_storage_spec.get("resolved_mounts") or [])
            req_image = str(body.get("image") or "").strip() or None
            resolved_pull_secrets: list[dict[str, str]] = []
            if req_image:
                crm = getattr(app.state, "container_registry_manager", None)
                if crm is not None and hasattr(crm, "resolve_image_and_pull_secrets"):
                    img_check = crm.resolve_image_and_pull_secrets(
                        tenant_id=tid,
                        image=req_image,
                        cluster_id=req_cid,
                    )
                    if not img_check.get("allowed", False):
                        return JSONResponse(
                            {
                                "error": {
                                    "code": "ImagePolicyViolation",
                                    "message": f"Image '{req_image}' violates registry policy: {img_check.get('violations')}",
                                    "violations": img_check.get("violations"),
                                    "allowed_registries": img_check.get("allowed_registries"),
                                }
                            },
                            status_code=422,
                        )
                    resolved_pull_secrets = list(img_check.get("image_pull_secrets") or [])
            # Node Tag validation & Equipment Log pre-start enforcement (v4.34.0)
            from gpu_platform.application.node_governance_and_logs import normalize_node_tags

            req_node_tags = normalize_node_tags(body.get("required_node_tags"))
            target_node_hint = str(body.get("target_node") or "").strip() or None
            req_git_repo = str(body.get("git_repo") or "").strip() or None
            req_git_branch = str(body.get("git_branch") or "main").strip() or "main"
            req_mount_cache = bool(body.get("mount_shared_cache", False))
            req_grant_code = str(body.get("grant_code") or "").strip() or None
            ngm = getattr(app.state, "node_governance_manager", None)
            raw_eq_in = (
                body.get("equipment_log") if isinstance(body.get("equipment_log"), dict) else None
            )
            eq_log_in = (
                ngm.merge_with_user_defaults(
                    tenant_id=tid,
                    owner=owner,
                    incoming=raw_eq_in,
                    fallback_summary=str(body.get("name") or ""),
                )
                if ngm is not None
                else raw_eq_in
            )
            enforced_pol: dict[str, Any] | None = None
            enforced_tpl: dict[str, Any] | None = None
            if ngm is not None:
                if req_node_tags:
                    matched_tag_nodes = ngm.matching_nodes_for_tags(
                        tid, req_node_tags, cluster_id=req_cid
                    )
                    if not matched_tag_nodes:
                        return JSONResponse(
                            {
                                "error": {
                                    "code": "NoNodesMatchTags",
                                    "message": f"No nodes in cluster '{req_cid}' match required_node_tags={req_node_tags}",
                                    "required_node_tags": req_node_tags,
                                }
                            },
                            status_code=422,
                        )
                    if not target_node_hint:
                        target_node_hint = sorted(matched_tag_nodes)[0]
                enforced_pol = ngm.resolve_required_log_policy(
                    tenant_id=tid,
                    cluster_id=req_cid,
                    node_name=target_node_hint,
                    required_node_tags=req_node_tags,
                )
                if enforced_pol is not None:
                    enforced_tpl = ngm.get_template(
                        tid, str(enforced_pol.get("log_template_id") or "tpl-itube-v1")
                    )
                    if enforced_tpl is not None:
                        if not eq_log_in:
                            return JSONResponse(
                                {
                                    "error": ngm.build_missing_log_error(
                                        enforced_pol,
                                        enforced_tpl,
                                        [
                                            "equipment_log is required before submitting to this equipment"
                                        ],
                                    )
                                },
                                status_code=422,
                            )
                        log_errs = ngm.validate_log_values(
                            template=enforced_tpl, values=eq_log_in, stage="pre_start"
                        )
                        if log_errs:
                            return JSONResponse(
                                {
                                    "error": ngm.build_missing_log_error(
                                        enforced_pol, enforced_tpl, log_errs
                                    )
                                },
                                status_code=422,
                            )

            doc = eng.submit_job(
                tenant_id=tid,
                owner_id=owner,
                name=str(body["name"]),
                project_id=str(body.get("project_id", "default")),
                team_id=resolved_team_id or "default",
                gpus=req_gpus,
                cpus=req_cpus,
                memory_gib=float(body.get("memory_gib", 32.0)),
                storage_gib=req_storage,
                volume_mounts=resolved_mounts,
                pod_storage_spec=pod_storage_spec,
                image=req_image,
                image_pull_secrets=resolved_pull_secrets,
                priority_tier=req_priority,
                estimated_minutes=req_minutes,
                estimated_microcredits=est_uc,
                preemptible=body.get("preemptible"),
                checkpoint_ready=bool(body.get("checkpoint_ready", True)),
                gpu_sku=req_sku,
                partition=body.get("partition"),
                caller_groups=body.get("caller_groups"),
                deadline_at=body.get("deadline_at"),
                workload_profile=str(
                    body.get("workload_profile")
                    or (
                        "cpu_batch"
                        if req_gpus == 0
                        else ("llm_fp16" if "V100" in req_sku.upper() else "llm_bf16")
                    )
                ),
                expected_sm_util_pct=float(body["expected_sm_util_pct"])
                if body.get("expected_sm_util_pct") is not None
                else None,
                max_acceptable_slowdown_pct=float(body.get("max_acceptable_slowdown_pct", 25.0)),
                attained_gpu_minutes=float(body.get("attained_gpu_minutes", 0.0)),
                is_borrowed_quota=bool(body.get("is_borrowed_quota", False)),
                cluster_id=req_cid,
                replay_manifest=body.get("replay_manifest"),
            )
            if (
                req_node_tags
                or target_node_hint
                or req_git_repo
                or req_mount_cache
                or req_grant_code
            ):
                if req_node_tags:
                    doc["required_node_tags"] = req_node_tags
                if target_node_hint and not doc.get("assigned_nodes"):
                    doc["target_node"] = target_node_hint
                if req_git_repo:
                    doc["git_repo"] = req_git_repo
                    doc["git_branch"] = req_git_branch
                if req_mount_cache:
                    doc["mount_shared_cache"] = True
                if req_grant_code:
                    doc["grant_code"] = req_grant_code
                eng._store.put(_NS_JOBS, doc["id"], doc, tenant_id=tid)
            if ngm is not None and (enforced_pol is not None or eq_log_in is not None):
                elog = ngm.create_log(
                    tenant_id=tid,
                    owner=owner,
                    template_id=str(
                        (enforced_tpl or {}).get("id")
                        or (eq_log_in or {}).get("template_id")
                        or "tpl-itube-v1"
                    ),
                    values=eq_log_in or {},
                    cluster_id=req_cid,
                    node_name=str((enforced_pol or {}).get("node_name") or target_node_hint or ""),
                    job_id=str(doc["id"]),
                    grant_code=req_grant_code,
                    status="InProgress",
                    strict=enforced_pol is not None,
                )
                doc["equipment_log_id"] = elog["id"]
                doc["equipment_log"] = elog
                eng._store.put(_NS_JOBS, doc["id"], doc, tenant_id=tid)
            if gr_mgr is not None and est_uc > 0:
                gr_mgr.record_spend(
                    tenant_id=tid,
                    owner_id=owner,
                    amount_microcredits=est_uc,
                    user_account_manager=getattr(app.state, "user_account_manager", None),
                    team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
                )
        except PermissionError as exc:
            return JSONResponse(
                {"error": {"code": "PartitionAccessDenied", "message": str(exc)}}, status_code=403
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(doc, status_code=201)

    @app.get("/api/v1/scheduler/queue", include_in_schema=False)
    def get_sched_queue(
        cluster_total_gpus: int = Query(default=8, ge=1),
        cluster_id: str | None = Query(default=None),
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
        pending_approvals = [
            {
                "job_id": j["id"],
                "cluster_id": str(j.get("cluster_id") or "in-cluster-local"),
                "name": j["name"],
                "team_id": j["team_id"],
                "owner_id": j["owner_id"],
                "priority_tier": j["priority_tier"],
                "state": j["state"],
                "gpus": j["gpus"],
                "gpu_sku": j.get("gpu_sku", ""),
                "estimated_minutes": j["estimated_minutes"],
                "submitted_at": j.get("submitted_at", ""),
            }
            for j in eng.list_jobs(tid, cluster_id=cluster_id)
            if j.get("state") == "PendingApproval"
        ]
        return JSONResponse(
            {
                "cluster_id": cluster_id or "all",
                "policy": eng.get_policy(tid),
                "queue": eng.rank_queue(
                    tid, cluster_total_gpus=cluster_total_gpus, cluster_id=cluster_id
                ),
                "pending_approvals": pending_approvals,
            }
        )

    @app.post("/api/v1/scheduler/jobs/{job_id}/approval", include_in_schema=False)
    async def approve_sched_job(
        job_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        ks = getattr(app.state, "api_key_store", None)
        raw = (
            authorization[7:].strip()
            if authorization and authorization.startswith("Bearer ")
            else ""
        )
        req_scope = "ops:admin"
        if raw.startswith("gp_sk_") and ks is not None:
            if ks.verify(raw, required_scope="approvals:manage") is not None:
                req_scope = "approvals:manage"
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=ks,
            required_scope=req_scope,
        )
        is_superadmin = not raw.startswith("gp_sk_")
        if raw.startswith("gp_sk_") and ks is not None:
            krec = ks.verify(raw)
            if krec is not None and "*" in (krec.scopes or []):
                is_superadmin = True
        try:
            body = await request.json()
            doc = eng.decide_approval(
                job_id,
                tenant_id=tid,
                approver_id=owner,
                approved=bool(body.get("approved", True)),
                note=str(body.get("note", "")),
                force_admin=bool(body.get("force_admin", False)) if is_superadmin else False,
                enforce_four_eyes=not is_superadmin,
            )
        except KeyError:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Job not found"}}, status_code=404
            )
        except PermissionError as exc:
            return JSONResponse(
                {"error": {"code": "SelfApprovalForbidden", "message": str(exc)}}, status_code=403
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
        cluster_free_gpus: int | None = Query(default=None, ge=0),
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
        eff_free = cluster_free_gpus
        if eff_free is None:
            eff_free = 0
            cm = getattr(app.state, "cluster_monitor_manager", None)
            if cm is not None:
                job_obj = eng._store.get(_NS_JOBS, job_id)
                j_cid = str(job_obj.get("cluster_id") or "") if isinstance(job_obj, dict) else ""
                ov = cm.overview(tid, cluster_id=j_cid or None)
                eff_free = int(ov.get("free_gpus", 0) or 0)
        try:
            res = eng.explain_job(job_id, tenant_id=tid, cluster_free_gpus=eff_free)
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
            cid = str(body.get("cluster_id") or "").strip() or None
            nodes = list(body.get("cluster_nodes") or [])
            if not nodes:
                cm = getattr(app.state, "cluster_monitor_manager", None)
                if cm is not None:
                    st_nodes = list(cm.get_raw_state(tid, cluster_id=cid).get("nodes") or [])
                    for n in st_nodes:
                        if not bool(n.get("ready", True)) or bool(n.get("cordoned", False)):
                            continue
                        glist = list(n.get("gpus") or [])
                        tot = len(glist)
                        tot_c = int(round(float(n.get("cpu_cores") or 0.0)))
                        tot_m = round(float(n.get("memory_gib") or 0.0), 1)
                        if tot > 0 or tot_c > 0:
                            free = sum(1 for g in glist if not bool(g.get("allocated", False)))
                            cpu_pct = float(n.get("cpu_util_pct") or 0.0)
                            ram_pct = float(n.get("ram_util_pct") or 0.0)
                            node_rec: dict[str, Any] = {
                                "node": n["node"],
                                "total_gpus": tot,
                                "free_gpus": free,
                                "gpu_sku": (
                                    str(glist[0].get("gpu_sku") or glist[0].get("sku") or "")
                                    if glist
                                    else "CPU-ONLY"
                                ),
                                "nvlink_enabled": bool(
                                    n.get("nvlink_enabled")
                                    or ("NVLINK" in str(n.get("interconnect", "")).upper())
                                ),
                            }
                            if tot_c > 0:
                                node_rec["total_cpus"] = tot_c
                                node_rec["free_cpus"] = max(
                                    0, int(round(tot_c * max(0.0, 1.0 - cpu_pct / 100.0)))
                                )
                            if tot_m > 0.0:
                                node_rec["total_memory_gib"] = tot_m
                                node_rec["free_memory_gib"] = round(
                                    max(0.0, tot_m * max(0.0, 1.0 - ram_pct / 100.0)), 1
                                )
                            tot_st = round(float(n.get("storage_total_gib") or 0.0), 1)
                            free_st = round(
                                float(
                                    n.get("storage_schedulable_gib")
                                    if n.get("storage_schedulable_gib") is not None
                                    else (n.get("storage_available_gib") or 0.0)
                                ),
                                1,
                            )
                            if tot_st > 0.0 or free_st > 0.0:
                                node_rec["total_storage_gib"] = max(tot_st, free_st)
                                node_rec["free_storage_gib"] = max(0.0, free_st)
                            if glist:
                                max_temp = max(
                                    (
                                        float(g.get("temperature_c") or g.get("temp_c") or 0.0)
                                        for g in glist
                                    ),
                                    default=0.0,
                                )
                                ecc_sum = sum(
                                    int(g.get("ecc_sbe_count") or g.get("ecc_errors") or 0)
                                    for g in glist
                                )
                                if max_temp > 0.0:
                                    node_rec["temp_c"] = round(max_temp, 1)
                                if ecc_sum > 0:
                                    node_rec["ecc_sbe_count"] = ecc_sum
                            nodes.append(node_rec)
            if not nodes:
                raise ValueError("cluster_nodes list is required")
            res = eng.dispatch_tick(tid, cluster_nodes=nodes, cluster_id=cid)
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    @app.get("/api/v1/scheduler/efficiency-scorecard", include_in_schema=False)
    def get_cluster_efficiency_scorecard(
        cluster_id: str | None = Query(default=None),
        authorization: str | None = Header(default=None),
    ):
        """Return live 5-Axis Mixed CPU+GPU Cluster Efficiency Scorecard (v4.25.0)."""
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        cm = getattr(app.state, "cluster_monitor_manager", None)
        st_nodes = (
            list(cm.get_raw_state(tid, cluster_id=cluster_id).get("nodes") or [])
            if cm is not None
            else []
        )
        all_jobs = eng.list_jobs(tid, cluster_id=cluster_id)
        running_jobs = [j for j in all_jobs if j.get("state") == "Running"]
        queued_jobs = [j for j in all_jobs if j.get("state") in {"Queued", "PausedByPreemption"}]
        completed_jobs = [j for j in all_jobs if j.get("state") == "Completed"]

        # Compute live node-level goodput, zombie %, GPU stranding %, & DataLoader throttling %
        tot_gpus = 0
        alloc_gpus = 0
        zombie_gpus = 0
        sm_vals: list[float] = []
        active_gpu_nodes = 0
        throttled_gpu_nodes = 0
        stranded_gpu_nodes = 0
        for nd in st_nodes:
            glist = list(nd.get("gpus") or [])
            tot_gpus += len(glist)
            node_alloc = sum(1 for g in glist if bool(g.get("allocated", False)))
            alloc_gpus += node_alloc
            for g in glist:
                if bool(g.get("allocated", False)):
                    sm = float(g.get("sm_util_pct") or 0.0)
                    sm_vals.append(sm)
                    if sm < 5.0:
                        zombie_gpus += 1
            cpu_pct = float(nd.get("cpu_util_pct") or 0.0)
            if len(glist) > 0 and node_alloc > 0:
                active_gpu_nodes += 1
                if cpu_pct > 85.0:
                    throttled_gpu_nodes += 1
            if len(glist) > node_alloc and cpu_pct >= 92.0:
                stranded_gpu_nodes += 1

        goodput_pct = (sum(sm_vals) / len(sm_vals)) if sm_vals else (90.0 if tot_gpus > 0 else 85.0)
        zombie_pct = (zombie_gpus / max(1, alloc_gpus)) * 100.0 if alloc_gpus > 0 else 0.0
        dl_throt_pct = (
            (throttled_gpu_nodes / max(1, active_gpu_nodes)) * 100.0
            if active_gpu_nodes > 0
            else 0.0
        )
        gpu_nodes_cnt = sum(1 for nd in st_nodes if len(list(nd.get("gpus") or [])) > 0)
        stranding_pct = (
            (stranded_gpu_nodes / max(1, gpu_nodes_cnt)) * 100.0 if gpu_nodes_cnt > 0 else 0.0
        )

        now_ts = time.time()
        waits = [
            max(0.0, (now_ts - float(j.get("submitted_at_ts") or now_ts)) / 60.0)
            for j in queued_jobs
        ]
        for j in completed_jobs:
            if j.get("started_at_ts") and j.get("submitted_at_ts"):
                waits.append(
                    max(0.0, (float(j["started_at_ts"]) - float(j["submitted_at_ts"])) / 60.0)
                )
        runs = [
            max(1.0, float(j.get("estimated_minutes") or 30.0))
            for j in [*running_jobs, *completed_jobs]
        ]
        avg_wait = (sum(waits) / len(waits)) if waits else 0.0
        avg_run = (sum(runs) / len(runs)) if runs else 30.0

        dl_jobs = [j for j in all_jobs if j.get("deadline_at")]
        dl_ok = sum(1 for j in dl_jobs if bool(j.get("deadline_feasible", True)))
        dl_hit_pct = (dl_ok / len(dl_jobs)) * 100.0 if dl_jobs else 100.0

        spill_cnt = sum(
            1
            for j in running_jobs
            if int(j.get("gpus", 1)) == 0 and bool(j.get("spilled_on_gpu_node", False))
        )
        reclaim_cnt = sum(
            int(j.get("preemption_count", 0)) for j in all_jobs if int(j.get("gpus", 1)) == 0
        )

        card = compute_cluster_efficiency_scorecard(
            goodput_pct=goodput_pct,
            avg_wait_minutes=avg_wait,
            avg_run_minutes=avg_run,
            gpu_stranding_pct=stranding_pct,
            dataloader_throttling_pct=dl_throt_pct,
            deadline_hit_pct=dl_hit_pct,
            zombie_gpu_pct=zombie_pct,
            cpu_spillover_count=spill_cnt,
            cpu_reclaim_count=reclaim_cnt,
        )
        return JSONResponse(
            {
                "cluster_id": cluster_id or "all",
                "policy_algorithm": eng.get_policy(tid).get("algorithm", "apex_throughput_flow"),
                "scorecard": card,
            }
        )

    @app.post("/api/v1/scheduler/failover", include_in_schema=False)
    async def failover_sched_jobs_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        """Migrate Queued/PausedByPreemption jobs from an unavailable cluster to a healthy cluster (RBAC-checked)."""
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
            from_cid = str(body.get("from_cluster_id") or "").strip()
            to_cid = str(body.get("to_cluster_id") or "").strip()
            if not from_cid or not to_cid or from_cid == to_cid:
                raise ValueError("Distinct from_cluster_id and to_cluster_id are required")
            res = eng.failover_cluster_jobs(
                tid,
                from_cluster_id=from_cid,
                to_cluster_id=to_cid,
                guardrail_profile_manager=getattr(app.state, "guardrail_profile_manager", None),
                user_account_manager=getattr(app.state, "user_account_manager", None),
                team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    @app.get("/api/v1/scheduler/jobs/{job_id}/k8s-manifest", include_in_schema=False)
    def get_sched_job_k8s_manifest(
        job_id: str,
        namespace: str = Query(default="default"),
        gpu_allocation_mode: str = Query(default="auto"),
        dra_device_class: str = Query(default="gpu.nvidia.com"),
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
            job = eng.get_job(job_id, tenant_id=tid)
            if job is None:
                raise KeyError("JobNotFound")
            cid = str(job.get("cluster_id") or "in-cluster-local")
            req_mode = (gpu_allocation_mode or "auto").strip().lower()
            if req_mode == "auto":
                eff_mode = (
                    eng.detect_cluster_gpu_mode(
                        tenant_id=tid,
                        cluster_id=cid,
                        dra_device_class=dra_device_class,
                        cluster_registry=getattr(app.state, "cluster_registry", None),
                    )
                    if int(job.get("gpus", 0)) > 0
                    else "cpu_only"
                )
            else:
                eff_mode = req_mode
            dra_tpl = (
                eng.build_dra_claim_template(
                    job_id, tenant_id=tid, namespace=namespace, dra_device_class=dra_device_class
                )
                if eff_mode == "dra"
                else None
            )
            mf = eng.build_k8s_job_manifest(
                job_id,
                tenant_id=tid,
                namespace=namespace,
                gpu_allocation_mode=eff_mode,
                dra_device_class=dra_device_class,
                dra_claim_template_name=str(dra_tpl["metadata"]["name"]) if dra_tpl else None,
            )
        except KeyError:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Job not found"}}, status_code=404
            )
        return JSONResponse(
            {
                "job_id": job_id,
                "gpu_allocation_mode": eff_mode,
                "manifest": mf,
                "dra_claim_template": dra_tpl,
            }
        )

    @app.post("/api/v1/scheduler/jobs/{job_id}/launch-k8s", include_in_schema=False)
    async def launch_sched_job_k8s(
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
            body = await request.json() if (await request.body()) else {}
            ns = str(body.get("namespace") or "default").strip().lower()
            dry_run = bool(body.get("dry_run", True))
            cmd = body.get("command")
            req_mode = str(body.get("gpu_allocation_mode") or "auto").strip().lower()
            dra_dc = str(body.get("dra_device_class") or "gpu.nvidia.com").strip()
            job = eng.get_job(job_id, tenant_id=tid)
            if job is None:
                raise KeyError("JobNotFound")
            cid = str(job.get("cluster_id") or "in-cluster-local")
            reg = getattr(app.state, "cluster_registry", None)
            if req_mode == "auto":
                eff_mode = (
                    eng.detect_cluster_gpu_mode(
                        tenant_id=tid,
                        cluster_id=cid,
                        dra_device_class=dra_dc,
                        cluster_registry=reg,
                    )
                    if int(job.get("gpus", 0)) > 0
                    else "cpu_only"
                )
            else:
                eff_mode = req_mode
            dra_tpl = (
                eng.build_dra_claim_template(
                    job_id, tenant_id=tid, namespace=ns, dra_device_class=dra_dc
                )
                if eff_mode == "dra"
                else None
            )
            mf = eng.build_k8s_job_manifest(
                job_id,
                tenant_id=tid,
                namespace=ns,
                command=list(cmd) if isinstance(cmd, list) else None,
                gpu_allocation_mode=eff_mode,
                dra_device_class=dra_dc,
                dra_claim_template_name=str(dra_tpl["metadata"]["name"]) if dra_tpl else None,
            )
            if dry_run:
                return JSONResponse(
                    {
                        "launched": False,
                        "dry_run": True,
                        "cluster_id": cid,
                        "gpu_allocation_mode": eff_mode,
                        "dra_claim_template": dra_tpl,
                        "manifest": mf,
                    }
                )
            if reg is None or not hasattr(reg, "k8s_request"):
                raise ValueError("Cluster registry connector unavailable for live K8s launch")
            dra_tpl_name: str | None = None
            if dra_tpl is not None:
                dra_tpl_name = str(dra_tpl["metadata"]["name"])
                sc_d, resp_d = reg.k8s_request(
                    tid,
                    cid,
                    "POST",
                    f"/apis/resource.k8s.io/v1/namespaces/{ns}/resourceclaimtemplates",
                    dra_tpl,
                )
                if sc_d not in (200, 201, 409):
                    raise ValueError(
                        f"K8s DRA ResourceClaimTemplate creation failed ({sc_d}): {resp_d.get('message', '')}"
                    )
            sc, resp = reg.k8s_request(tid, cid, "POST", f"/apis/batch/v1/namespaces/{ns}/jobs", mf)
            if sc not in (200, 201):
                raise ValueError(f"K8s Job launch failed ({sc}): {resp.get('message', '')}")
            eng.record_k8s_job_launch(
                job_id,
                tenant_id=tid,
                cluster_id=cid,
                namespace=ns,
                k8s_job_name=str(mf["metadata"]["name"]),
                gpu_allocation_mode=eff_mode,
                dra_claim_template_name=dra_tpl_name,
            )
            return JSONResponse(
                {
                    "launched": True,
                    "dry_run": False,
                    "cluster_id": cid,
                    "gpu_allocation_mode": eff_mode,
                    "dra_claim_template": dra_tpl,
                    "http_status": sc,
                    "manifest": mf,
                },
                status_code=201,
            )
        except KeyError:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Job not found"}}, status_code=404
            )
        except (ValueError, RuntimeError) as exc:
            return JSONResponse(
                {"error": {"code": "LaunchError", "message": str(exc)}}, status_code=422
            )

    @app.post("/api/v1/scheduler/jobs/{job_id}/sync-k8s", include_in_schema=False)
    def sync_sched_job_k8s(job_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        try:
            res = eng.sync_k8s_job_status(
                job_id,
                tenant_id=tid,
                cluster_registry=getattr(app.state, "cluster_registry", None),
            )
            if res.get("transitioned") and res.get("job_state") in {"Completed", "Failed"}:
                ngm = getattr(app.state, "node_governance_manager", None)
                if ngm is not None and hasattr(ngm, "auto_finalize_by_ref"):
                    res["equipment_logs_finalized"] = ngm.auto_finalize_by_ref(
                        tenant_id=tid, job_id=job_id
                    )
            return JSONResponse(res)
        except KeyError:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Job not found"}}, status_code=404
            )
        except (ValueError, RuntimeError) as exc:
            return JSONResponse(
                {"error": {"code": "SyncError", "message": str(exc)}}, status_code=422
            )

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
            ngm = getattr(app.state, "node_governance_manager", None)
            if ngm is not None and hasattr(ngm, "auto_finalize_by_ref"):
                res["equipment_logs_finalized"] = ngm.auto_finalize_by_ref(
                    tenant_id=tid, job_id=job_id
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

    @app.post("/api/v1/scheduler/jobs/{job_id}/cancel", include_in_schema=False)
    def cancel_sched_job(job_id: str, authorization: str | None = Header(default=None)):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        rec = eng._store.get(_NS_JOBS, job_id)
        if rec is None or str(rec.get("tenant_id")) != tid:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Job not found"}}, status_code=404
            )
        job_owner = str(rec.get("owner_id") or "")
        uname = owner[5:] if owner.startswith("user:") else owner
        owner_aliases = {owner, uname, f"user:{uname}"}
        is_priv = False
        raw = (
            authorization[7:].strip()
            if authorization and authorization.startswith("Bearer ")
            else ""
        )
        ks = getattr(app.state, "api_key_store", None)
        if not raw.startswith("gp_sk_"):
            is_priv = True
        elif ks is not None:
            krec = ks.verify(raw)
            if krec is not None and any(
                s in (krec.scopes or []) for s in ("*", "ops:admin", "approvals:manage")
            ):
                is_priv = True
        if job_owner and job_owner not in owner_aliases and not is_priv:
            return JSONResponse(
                {
                    "error": {
                        "code": "OwnershipViolation",
                        "message": "Only the job owner or an authorized admin/lead may cancel this job.",
                    }
                },
                status_code=403,
            )
        rec["state"] = "Cancelled"
        rec["completed_at_ts"] = time.time()
        eng._store.put(_NS_JOBS, job_id, rec, tenant_id=tid)
        ngm = getattr(app.state, "node_governance_manager", None)
        if ngm is not None and hasattr(ngm, "auto_finalize_by_ref"):
            rec["equipment_logs_finalized"] = ngm.auto_finalize_by_ref(tenant_id=tid, job_id=job_id)
        return JSONResponse(rec)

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

    @app.get("/api/v1/scheduler/partitions", include_in_schema=False)
    def list_partitions_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return JSONResponse({"items": eng.list_partitions(tid)})

    @app.post("/api/v1/scheduler/partitions", include_in_schema=False)
    async def upsert_partition_route(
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
            doc = eng.upsert_partition(
                tenant_id=tid,
                name=str(body["name"]),
                algorithm=str(body.get("algorithm", "apex_throughput_flow")),
                placement_strategy=str(body.get("placement_strategy", "bin_pack")),
                allowed_groups=body.get("allowed_groups"),
                max_gpus=int(body.get("max_gpus", 16)),
                max_minutes=int(body.get("max_minutes", 1440)),
                preemptible_default=bool(body.get("preemptible_default", True)),
                preemption_scope=str(body.get("preemption_scope", "borrowed_and_own_team")),
                gpu_skus=body.get("gpu_skus"),
                description=str(body.get("description", "")),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(doc, status_code=201)

    @app.post("/api/v1/scheduler/simulate", include_in_schema=False)
    async def simulate_sched_route(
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
            algs = list(
                body.get("algorithms")
                or [
                    "apex_throughput_flow",
                    "drf",
                    "deadline_edf",
                    "fifo",
                ]
            )
            nodes = list(body.get("cluster_nodes") or [])
            if not nodes and body.get("cluster_gpus"):
                nodes = [{"node": "sim-cluster-0", "total_gpus": int(body["cluster_gpus"])}]
            if not nodes:
                cm = getattr(app.state, "cluster_monitor_manager", None)
                reg = getattr(app.state, "cluster_registry", None)
                cids = (
                    [str(body["cluster_id"])]
                    if body.get("cluster_id")
                    else (
                        [str(c["id"]) for c in reg.list_clusters(tid)]
                        if (reg is not None and hasattr(reg, "list_clusters"))
                        else []
                    )
                )
                if not cids and cm is not None and hasattr(cm, "list_ingested_cluster_ids"):
                    cids = list(cm.list_ingested_cluster_ids(tid))
                if not cids:
                    cids = ["in-cluster-local"]
                if cm is not None:
                    for cid_item in cids:
                        for n in list(
                            cm.get_raw_state(tid, cluster_id=cid_item).get("nodes") or []
                        ):
                            glist = list(n.get("gpus") or [])
                            if glist:
                                nodes.append(
                                    {
                                        "node": f"{cid_item}:{n['node']}",
                                        "total_gpus": len(glist),
                                        "free_gpus": sum(
                                            1 for g in glist if not bool(g.get("allocated", False))
                                        ),
                                    }
                                )
            if not nodes:
                raise ValueError("cluster_nodes list is required")
            # Normalize shorthand {"name": ..., "gpus": N} entries into {"node": ..., "total_gpus": N}
            norm_nodes = []
            for n in nodes:
                nd = dict(n)
                if "node" not in nd and "name" in nd:
                    nd["node"] = nd["name"]
                if "total_gpus" not in nd and "gpus" in nd:
                    nd["total_gpus"] = int(nd["gpus"])
                norm_nodes.append(nd)
            res = eng.simulate_policies(tid, algorithms=algs, cluster_nodes=norm_nodes)
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    return eng
