"""Advanced SOTA GPU Scheduling Helpers: Partitions, EASY Backfill, Tiresias 2D-LAS, Deadline EDF, Gavel Heterogeneity Affinity, Multifactor & What-If Simulator."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

# Gavel-style Workload Profile x GPU SKU Effective Throughput Gain Matrix (baseline = 1.0 on L4)
HETEROGENEITY_GAIN_MATRIX: dict[str, dict[str, float]] = {
    "llm_fp8": {
        "NVIDIA-H200-141GB": 6.5,
        "NVIDIA-H100-80GB": 5.5,
        "NVIDIA-A100-80GB": 1.8,
        "NVIDIA-L4-24GB": 1.0,
    },
    "llm_bf16": {
        "NVIDIA-H200-141GB": 4.8,
        "NVIDIA-H100-80GB": 4.2,
        "NVIDIA-A100-80GB": 2.4,
        "NVIDIA-L4-24GB": 1.0,
    },
    "vision_cnn": {
        "NVIDIA-H200-141GB": 2.4,
        "NVIDIA-H100-80GB": 2.2,
        "NVIDIA-A100-80GB": 1.9,
        "NVIDIA-L4-24GB": 1.2,
    },
    "embedding_eval": {
        "NVIDIA-H200-141GB": 1.5,
        "NVIDIA-H100-80GB": 1.4,
        "NVIDIA-A100-80GB": 1.3,
        "NVIDIA-L4-24GB": 1.1,
    },
}

DEFAULT_MULTIFACTOR_WEIGHTS: dict[str, float] = {
    "w_age": 1.5,
    "w_fairshare": 0.8,
    "w_tier": 1.0,
    "w_deadline": 1.2,
    "w_size": 0.25,
}

# Built-in Slurm-style Partitions (Queues) binding algorithm, OIDC groups, limits & preemption scope
DEFAULT_PARTITIONS: dict[str, dict[str, Any]] = {
    "debug-fast": {
        "name": "debug-fast",
        "description": "Fast-lane interactive debugging queue (<= 2 GPUs, <= 30 min, non-preemptible).",
        "algorithm": "sjf_fast_lane",
        "placement_strategy": "spread",
        "allowed_groups": ["*"],
        "max_gpus": 2,
        "max_minutes": 30,
        "preemptible_default": False,
        "preemption_scope": "spot_only",
        "gpu_skus": ["NVIDIA-L4-24GB", "NVIDIA-A100-80GB", "NVIDIA-H100-80GB"],
    },
    "train-shared": {
        "name": "train-shared",
        "description": "General multi-team training queue with Fair-Share Decay + EASY Backfilling.",
        "algorithm": "easy_backfill",
        "placement_strategy": "bin_pack",
        "allowed_groups": ["*"],
        "max_gpus": 16,
        "max_minutes": 4320,
        "preemptible_default": True,
        "preemption_scope": "borrowed_and_own_team",
        "gpu_skus": ["NVIDIA-A100-80GB", "NVIDIA-H100-80GB", "NVIDIA-H200-141GB"],
    },
    "h100-vip": {
        "name": "h100-vip",
        "description": "High-priority H100/H200 queue with Deadline EDF and 4-Eyes approval enforcement.",
        "algorithm": "deadline_edf",
        "placement_strategy": "bin_pack",
        "allowed_groups": ["llm-core-team", "org-admins", "platform-admins"],
        "max_gpus": 64,
        "max_minutes": 10080,
        "preemptible_default": False,
        "preemption_scope": "any_with_approval",
        "gpu_skus": ["NVIDIA-H100-80GB", "NVIDIA-H200-141GB"],
    },
    "spot-backfill": {
        "name": "spot-backfill",
        "description": "40%-discounted preemptible backfill queue auto-resuming from checkpoints.",
        "algorithm": "tiresias_las",
        "placement_strategy": "bin_pack",
        "allowed_groups": ["*"],
        "max_gpus": 32,
        "max_minutes": 1440,
        "preemptible_default": True,
        "preemption_scope": "spot_only",
        "gpu_skus": ["NVIDIA-L4-24GB", "NVIDIA-A100-80GB", "NVIDIA-H100-80GB"],
    },
}


def compute_deadline_urgency(
    deadline_iso: str | None, *, estimated_minutes: float, now_ts: float
) -> tuple[float, float | None, bool]:
    """Return (urgency_score, slack_minutes, feasible)."""
    if not deadline_iso:
        return 0.0, None, True
    dt = datetime.fromisoformat(deadline_iso.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    remaining_window_min = (dt.timestamp() - now_ts) / 60.0
    slack_min = remaining_window_min - float(estimated_minutes)
    feasible = slack_min >= 0.0
    if slack_min <= 0:
        urgency = 1200.0 + min(500.0, abs(slack_min))
    else:
        urgency = round(1000.0 / (1.0 + slack_min / 30.0), 3)
    return round(urgency, 3), round(slack_min, 2), feasible


def compute_heterogeneity_affinity_score(
    workload_profile: str, *, target_gpu_sku: str
) -> tuple[float, str, float]:
    """Compute Gavel-style speedup ratio relative to baseline L4 and best recommended SKU."""
    gains = HETEROGENEITY_GAIN_MATRIX.get(
        workload_profile.strip().lower(), HETEROGENEITY_GAIN_MATRIX["llm_bf16"]
    )
    gain = float(gains.get(target_gpu_sku, 1.0))
    best_sku = max(gains.items(), key=lambda item: item[1])[0]
    best_gain = float(gains[best_sku])
    # Jobs with high relative speedup on the target SKU get priority for scarce top-tier GPUs
    affinity_ratio = round(gain / max(0.1, best_gain), 4)
    score = round(gain * 180.0 * affinity_ratio, 3)
    return score, best_sku, gain


def compute_easy_backfill_shadow_window(
    running_jobs: list[dict[str, Any]],
    *,
    head_gpus_needed: int,
    current_free_gpus: int,
    now_ts: float,
) -> float:
    """Compute how many minutes until `head_gpus_needed` becomes available (Shadow Reservation)."""
    if current_free_gpus >= head_gpus_needed:
        return 0.0
    if not running_jobs:
        return 0.0
    finish_events: list[tuple[float, int]] = []
    for r in running_jobs:
        elapsed_m = max(0.0, (now_ts - float(r.get("started_at_ts") or now_ts)) / 60.0)
        rem_m = max(1.0, float(r.get("estimated_minutes", 60.0)) - elapsed_m)
        finish_events.append((rem_m, int(r["gpus"])))
    finish_events.sort(key=lambda x: x[0])
    avail = current_free_gpus
    for rem_m, freed_g in finish_events:
        avail += freed_g
        if avail >= head_gpus_needed:
            return round(rem_m, 2)
    return round(finish_events[-1][0], 2)


def preemption_victim_bucket(
    victim: dict[str, Any],
    *,
    requester_team: str,
    preemption_scope: str,
) -> int | None:
    """Return ordered preemption bucket (0=spot, 1=borrowed, 2=own_team, 3=cross_team) or None if protected."""
    tier = str(victim.get("priority_tier", "normal"))
    v_team = str(victim.get("team_id", "default"))
    is_borrowed = bool(victim.get("is_borrowed_quota", False))

    if tier == "spot":
        return 0
    if preemption_scope == "spot_only":
        return None
    if is_borrowed:
        return 1
    if v_team == requester_team:
        return 2
    if preemption_scope == "any_with_approval":
        return 3
    return None
