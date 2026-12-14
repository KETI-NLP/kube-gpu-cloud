"""Advanced SOTA GPU Scheduling Helpers: Partitions, EASY Backfill, Tiresias 2D-LAS, Deadline EDF, Gavel Heterogeneity Affinity, Multifactor & What-If Simulator."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

# Gavel-style Workload Profile x GPU SKU Effective Throughput Gain Matrix (baseline = 1.0 on L4 / entry)
HETEROGENEITY_GAIN_MATRIX: dict[str, dict[str, float]] = {
    "llm_fp8": {
        "NVIDIA-B200-192GB": 9.2,
        "NVIDIA-H200-141GB": 6.5,
        "NVIDIA-H100-80GB": 5.5,
        "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition": 4.8,
        "NVIDIA-RTX-5090-32GB": 3.8,
        "NVIDIA-L40S-48GB": 2.9,
        "NVIDIA-GB10": 2.1,
        "NVIDIA-A100-80GB": 1.8,
        "NVIDIA-A100-40GB": 1.7,
        "NVIDIA-RTX-4090-24GB": 1.6,
        "NVIDIA-L4-24GB": 1.0,
        "Tesla-V100-SXM2-32GB": 0.9,  # Volta lacks native FP8
        "NVIDIA-TITAN-RTX": 0.85,
        "NVIDIA-A10G-24GB": 0.85,
        "NVIDIA-T4-16GB": 0.55,
    },
    "llm_bf16": {
        "NVIDIA-B200-192GB": 7.0,
        "NVIDIA-H200-141GB": 4.8,
        "NVIDIA-H100-80GB": 4.2,
        "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition": 3.4,
        "NVIDIA-RTX-5090-32GB": 2.8,
        "NVIDIA-A100-80GB": 2.4,
        "NVIDIA-A100-40GB": 2.2,
        "NVIDIA-L40S-48GB": 2.1,
        "NVIDIA-GB10": 1.6,
        "NVIDIA-RTX-4090-24GB": 1.5,
        "Tesla-V100-SXM2-32GB": 1.25,
        "NVIDIA-TITAN-RTX": 1.15,
        "NVIDIA-L4-24GB": 1.0,
        "NVIDIA-A10G-24GB": 1.0,
        "NVIDIA-T4-16GB": 0.6,
    },
    "llm_fp16": {
        "NVIDIA-B200-192GB": 6.8,
        "NVIDIA-H200-141GB": 4.7,
        "NVIDIA-H100-80GB": 4.1,
        "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition": 3.3,
        "NVIDIA-RTX-5090-32GB": 2.7,
        "NVIDIA-A100-80GB": 2.3,
        "NVIDIA-A100-40GB": 2.1,
        "NVIDIA-L40S-48GB": 2.0,
        "Tesla-V100-SXM2-32GB": 1.6,
        "NVIDIA-GB10": 1.55,
        "NVIDIA-RTX-4090-24GB": 1.45,
        "NVIDIA-TITAN-RTX": 1.2,
        "NVIDIA-L4-24GB": 1.0,
        "NVIDIA-A10G-24GB": 1.0,
        "NVIDIA-T4-16GB": 0.65,
    },
    "vision_cnn": {
        "NVIDIA-B200-192GB": 3.0,
        "NVIDIA-H200-141GB": 2.4,
        "NVIDIA-H100-80GB": 2.2,
        "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition": 2.1,
        "NVIDIA-A100-80GB": 1.9,
        "NVIDIA-L40S-48GB": 1.85,
        "NVIDIA-RTX-5090-32GB": 1.8,
        "Tesla-V100-SXM2-32GB": 1.45,
        "NVIDIA-GB10": 1.4,
        "NVIDIA-RTX-4090-24GB": 1.4,
        "NVIDIA-TITAN-RTX": 1.25,
        "NVIDIA-L4-24GB": 1.2,
        "NVIDIA-A10G-24GB": 1.15,
        "NVIDIA-T4-16GB": 0.8,
    },
    "embedding_eval": {
        "NVIDIA-B200-192GB": 1.65,
        "NVIDIA-H200-141GB": 1.5,
        "NVIDIA-H100-80GB": 1.4,
        "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition": 1.38,
        "NVIDIA-A100-80GB": 1.3,
        "NVIDIA-L40S-48GB": 1.25,
        "NVIDIA-RTX-5090-32GB": 1.25,
        "Tesla-V100-SXM2-32GB": 1.18,
        "NVIDIA-GB10": 1.15,
        "NVIDIA-RTX-4090-24GB": 1.15,
        "NVIDIA-TITAN-RTX": 1.1,
        "NVIDIA-L4-24GB": 1.1,
        "NVIDIA-A10G-24GB": 1.05,
        "NVIDIA-T4-16GB": 0.9,
    },
}

# Normalized scarcity / opportunity-cost tier per GPU SKU (0.15 = abundant/value, 1.0 = scarce flagship)
GPU_OPPORTUNITY_TIER: dict[str, float] = {
    "NVIDIA-B200-192GB": 1.00,
    "NVIDIA-H200-141GB": 0.96,
    "NVIDIA-H100-80GB": 0.92,
    "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition": 0.82,
    "NVIDIA-A100-80GB": 0.72,
    "NVIDIA-A100-40GB": 0.62,
    "NVIDIA-L40S-48GB": 0.56,
    "NVIDIA-RTX-5090-32GB": 0.50,
    "Tesla-V100-SXM2-32GB": 0.42,
    "NVIDIA-GB10": 0.34,
    "NVIDIA-RTX-4090-24GB": 0.34,
    "NVIDIA-A10G-24GB": 0.28,
    "NVIDIA-L4-24GB": 0.24,
    "NVIDIA-TITAN-RTX": 0.22,
    "NVIDIA-T4-16GB": 0.16,
}

DEFAULT_EXPECTED_SM_UTIL_PCT: dict[str, float] = {
    "embedding": 25.0,
    "embedding_eval": 25.0,
    "batch_vision": 45.0,
    "vision_cnn": 45.0,
    "inference": 40.0,
    "finetuning_lora": 72.0,
    "training": 88.0,
    "llm_fp8": 85.0,
    "llm_bf16": 82.0,
    "llm_fp16": 80.0,
}

DEFAULT_ESTIMATED_MINUTES: dict[str, float] = {
    "embedding": 15.0,
    "batch_vision": 25.0,
    "inference": 30.0,
    "finetuning_lora": 120.0,
    "training": 360.0,
}


def resolve_sku_gain_and_tier(
    workload_profile: str, gpu_sku: str
) -> tuple[float, float, str]:
    """Resolve (throughput_gain, opportunity_tier, canonical_sku) for any GPU SKU string."""
    prof_key = workload_profile.strip().lower()
    if prof_key not in HETEROGENEITY_GAIN_MATRIX:
        if "embed" in prof_key:
            prof_key = "embedding_eval"
        elif "vision" in prof_key:
            prof_key = "vision_cnn"
        elif "fp8" in prof_key or "int4" in prof_key or "int8" in prof_key:
            prof_key = "llm_fp8"
        elif "fp16" in prof_key:
            prof_key = "llm_fp16"
        else:
            prof_key = "llm_bf16"
    gains = HETEROGENEITY_GAIN_MATRIX[prof_key]
    sku = str(gpu_sku or "NVIDIA-H100-80GB").strip()
    if sku in gains:
        return float(gains[sku]), float(GPU_OPPORTUNITY_TIER.get(sku, 0.5)), sku
    up = sku.upper()
    if "6000" in up and ("BLACKWELL" in up or "PRO" in up):
        k = "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition"
    elif "V100" in up:
        k = "Tesla-V100-SXM2-32GB"
    elif "GB10" in up:
        k = "NVIDIA-GB10"
    elif "TITAN" in up:
        k = "NVIDIA-TITAN-RTX"
    elif "B200" in up:
        k = "NVIDIA-B200-192GB"
    elif "H200" in up:
        k = "NVIDIA-H200-141GB"
    elif "H100" in up:
        k = "NVIDIA-H100-80GB"
    elif "A100" in up:
        k = "NVIDIA-A100-40GB" if "40" in up else "NVIDIA-A100-80GB"
    elif "L40" in up:
        k = "NVIDIA-L40S-48GB"
    elif "5090" in up:
        k = "NVIDIA-RTX-5090-32GB"
    elif "4090" in up:
        k = "NVIDIA-RTX-4090-24GB"
    elif "A10G" in up:
        k = "NVIDIA-A10G-24GB"
    elif "L4" in up:
        k = "NVIDIA-L4-24GB"
    elif "T4" in up:
        k = "NVIDIA-T4-16GB"
    else:
        return 1.5, 0.50, sku
    return float(gains[k]), float(GPU_OPPORTUNITY_TIER.get(k, 0.5)), k


def infer_workload_profile_key(workload_type: str, precision: str = "bf16") -> str:
    wt = str(workload_type or "inference").strip().lower()
    pr = str(precision or "bf16").strip().lower()
    if wt in {"embedding", "embedding_eval"}:
        return "embedding_eval"
    if wt in {"batch_vision", "vision_cnn"}:
        return "vision_cnn"
    if pr in {"fp8", "int8", "int4", "awq", "gptq"}:
        return "llm_fp8"
    if pr == "fp16":
        return "llm_fp16"
    return "llm_bf16"


def compute_rightsize_efficiency(
    *,
    workload_profile: str,
    target_gpu_sku: str,
    estimated_minutes: float = 60.0,
    expected_sm_util_pct: float | None = None,
    available_skus: list[str] | None = None,
    max_acceptable_slowdown_pct: float = 25.0,
    target_is_mig: bool = False,
) -> dict[str, Any]:
    """Amdahl's Law + Opportunity-Cost Right-Sizing score for heterogeneous GPU placement & queue ranking.

    Key principle:
      - Low-utilization or short workloads gain minimal real wall-clock speedup on flagship GPUs
        (by Amdahl's Law: S_eff = 1 / ((1 - u) + u / S_hw)).
      - When placing on a lower-tier GPU (or MIG slice) causes negligible slowdown
        (<= max_acceptable_slowdown_pct OR <= 5 min difference), downshift to the lower GPU and
        penalize over-provisioning flagship GPUs so scarce Blackwell/H100 capacity is preserved
        for long, high-utilization workloads that realize large absolute time savings!
    """
    est_min = max(1.0, float(estimated_minutes or 60.0))
    u_pct = (
        float(expected_sm_util_pct)
        if expected_sm_util_pct is not None
        else float(DEFAULT_EXPECTED_SM_UTIL_PCT.get(workload_profile.strip().lower(), 55.0))
    )
    u = max(0.08, min(0.98, u_pct / 100.0))
    max_slow = max(5.0, float(max_acceptable_slowdown_pct or 25.0))

    target_gain, raw_tier, canon_target = resolve_sku_gain_and_tier(workload_profile, target_gpu_sku)
    # MIG slices consume only a fraction of flagship opportunity cost
    opp_tier = round(raw_tier * 0.45, 3) if target_is_mig else round(raw_tier, 3)

    pool_skus = list(available_skus or [])
    if canon_target not in pool_skus:
        pool_skus.append(canon_target)
    if len(pool_skus) < 2:
        # Reference heterogeneous fleet envelope when only 1 SKU is provided
        pool_skus.extend(["NVIDIA-TITAN-RTX", "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition"])

    sku_metrics = [resolve_sku_gain_and_tier(workload_profile, s) for s in pool_skus]
    fastest_gain, _fastest_tier, fastest_sku = max(sku_metrics, key=lambda x: x[0])
    cheapest_gain, _cheapest_tier, cheapest_sku = min(sku_metrics, key=lambda x: (x[1], x[0]))

    def _amdahl(hw_ratio: float) -> float:
        r = max(0.15, hw_ratio)
        return 1.0 / ((1.0 - u) + (u / r))

    # Effective speedup of fastest vs target (>= 1.0)
    eff_fastest_vs_target = _amdahl(fastest_gain / max(0.1, target_gain))
    slowdown_vs_fastest_pct = round(max(0.0, (eff_fastest_vs_target - 1.0) * 100.0), 1)

    # Effective speedup of target vs cheapest feasible GPU
    eff_target_vs_cheapest = _amdahl(target_gain / max(0.1, cheapest_gain))
    speedup_over_cheapest_pct = round(max(0.0, (eff_target_vs_cheapest - 1.0) * 100.0), 1)

    # Effective speedup of fastest vs cheapest (measures how much the job actually benefits from top-tier hardware!)
    eff_fastest_vs_cheapest = _amdahl(fastest_gain / max(0.1, cheapest_gain))

    # Treat estimated_minutes as runtime on cheapest/baseline feasible GPU; project runtime on target & fastest
    time_on_cheapest_min = round(est_min, 1)
    time_on_target_min = round(est_min / max(0.25, eff_target_vs_cheapest), 1)
    time_on_fastest_min = round(est_min / max(0.25, eff_fastest_vs_cheapest), 1)
    time_diff_vs_fastest_min = round(max(0.0, time_on_target_min - time_on_fastest_min), 1)
    time_saved_over_cheapest_min = round(max(0.0, time_on_cheapest_min - time_on_target_min), 1)
    max_possible_time_saved_min = round(max(0.0, time_on_cheapest_min - time_on_fastest_min), 1)

    # Core Right-Sizing Decision:
    # A job does NOT justify a scarce flagship GPU if upgrading from cheapest -> fastest yields
    # small relative speedup (<= max_acceptable_slowdown_pct) OR small absolute time savings (< 8 min)
    negligible_gain_from_flagship = (
        ((eff_fastest_vs_cheapest - 1.0) * 100.0 <= max_slow)
        or (max_possible_time_saved_min < 8.0)
        or (u < 0.35 and max_possible_time_saved_min < 15.0)
    )
    target_acceptable_vs_fastest = (
        slowdown_vs_fastest_pct <= max_slow or time_diff_vs_fastest_min <= 8.0
    )
    is_flagship = opp_tier >= 0.70
    is_value_tier = opp_tier <= 0.45

    # Score (0..100) for SmartGpuAllocator right-sizing dimension
    base = 70.0
    downshift_recommended = False
    if negligible_gain_from_flagship:
        if is_value_tier:
            # Strongly reward placing low-sensitivity/short/low-util jobs on value/lower GPUs!
            bonus = min(28.0, 18.0 + (0.50 - opp_tier) * 28.0)
            score = min(100.0, base + bonus)
            downshift_recommended = True
            reason_ko = (
                f"예상 소요 {time_on_target_min}분(SM 사용률 {round(u_pct)}%)으로 상위 GPU({fastest_sku}) 대비 "
                f"차이가 {time_diff_vs_fastest_min}분({slowdown_vs_fastest_pct}%)에 불과해 하위 GPU({canon_target})로 다운시프트하여 상위 자원을 보존했습니다."
            )
            reason_en = (
                f"Estimated {time_on_target_min}m at {round(u_pct)}% SM util is only +{time_diff_vs_fastest_min}m "
                f"({slowdown_vs_fastest_pct}%) vs {fastest_sku}; downshifted to {canon_target} to preserve flagship capacity."
            )
        elif is_flagship:
            # Strong opportunity-cost penalty for wasting Blackwell/H100 on negligible-gain work
            penalty = min(46.0, 26.0 + (opp_tier - 0.60) * 45.0)
            score = max(12.0, base - penalty)
            downshift_recommended = True
            reason_ko = (
                f"상위 GPU({canon_target}) 투입 시 예상 시간 절감이 {time_saved_over_cheapest_min}분({speedup_over_cheapest_pct}%)으로 미미하여 "
                f"기회비용 페널티가 적용되었습니다 (하위 GPU 권장)."
            )
            reason_en = (
                f"Flagship {canon_target} saves only {time_saved_over_cheapest_min}m ({speedup_over_cheapest_pct}%) "
                f"at {round(u_pct)}% util; penalized for over-provisioning opportunity cost."
            )
        else:
            score = 76.0
            downshift_recommended = True
            reason_ko = (
                f"중급 GPU({canon_target})에서 상위 대비 +{time_diff_vs_fastest_min}분({slowdown_vs_fastest_pct}%) 차이로 균형 배치되었습니다."
            )
            reason_en = (
                f"Mid-tier {canon_target} adds only +{time_diff_vs_fastest_min}m ({slowdown_vs_fastest_pct}%) vs {fastest_sku}."
            )
    else:
        # Heavy / long / high-utilization job where flagship hardware saves substantial real time!
        if is_flagship and time_saved_over_cheapest_min >= 15.0:
            time_bonus = min(28.0, 14.0 + (time_saved_over_cheapest_min / 15.0) * 2.5 + u * 6.0)
            score = min(100.0, base + time_bonus)
            reason_ko = (
                f"장시간·고사용률({round(u_pct)}%, {est_min}분) 작업으로 상위 GPU({canon_target}) 배치 시 "
                f"하위 GPU 대비 {time_saved_over_cheapest_min}분({speedup_over_cheapest_pct}% 가속) 단축되어 최적 매칭되었습니다."
            )
            reason_en = (
                f"Long high-util workload ({round(u_pct)}% SM, {est_min}m) saves {time_saved_over_cheapest_min}m "
                f"({speedup_over_cheapest_pct}% Amdahl speedup) on flagship {canon_target}."
            )
        elif not target_acceptable_vs_fastest:
            slow_pen = min(45.0, (slowdown_vs_fastest_pct - max_slow) * 0.45 + min(20.0, time_diff_vs_fastest_min / 6.0))
            score = max(15.0, base - slow_pen)
            reason_ko = (
                f"하위 GPU({canon_target}) 배치 시 상위 대비 +{time_diff_vs_fastest_min}분({slowdown_vs_fastest_pct}% 지연) 손실이 발생하여 감점되었습니다."
            )
            reason_en = (
                f"Placing heavy job on {canon_target} incurs +{time_diff_vs_fastest_min}m ({slowdown_vs_fastest_pct}% slowdown) vs {fastest_sku}."
            )
        else:
            score = min(92.0, base + 12.0 - opp_tier * 8.0)
            reason_ko = (
                f"허용 지연 범위 내(+{time_diff_vs_fastest_min}분, {slowdown_vs_fastest_pct}%)로 효율 배치되었습니다."
            )
            reason_en = (
                f"Within acceptable slowdown (+{time_diff_vs_fastest_min}m, {slowdown_vs_fastest_pct}%) on {canon_target}."
            )

    # Queue scheduler priority score (0..1000 scale) for PluggableSchedulerEngine ("efficiency_rightsize"):
    # - For a flagship target SKU: jobs with highest absolute time saved * utilization win the flagship slot!
    # - For a value/lower target SKU: jobs with lowest slowdown (downshift-friendly) drain rapidly!
    if is_flagship:
        sched_priority = round(
            min(950.0, 120.0 + time_saved_over_cheapest_min * 4.2 * u + speedup_over_cheapest_pct * 1.4)
            - (260.0 if negligible_gain_from_flagship else 0.0),
            3,
        )
    else:
        sched_priority = round(
            min(920.0, 680.0 - min(420.0, slowdown_vs_fastest_pct * 3.5) + (180.0 if downshift_recommended else 0.0)),
            3,
        )

    return {
        "target_gpu_sku": canon_target,
        "fastest_reference_sku": fastest_sku,
        "cheapest_reference_sku": cheapest_sku,
        "estimated_minutes": est_min,
        "expected_sm_util_pct": round(u_pct, 1),
        "max_acceptable_slowdown_pct": max_slow,
        "amdahl_speedup_over_cheapest": round(eff_target_vs_cheapest, 2),
        "speedup_over_cheapest_pct": speedup_over_cheapest_pct,
        "slowdown_vs_fastest_pct": slowdown_vs_fastest_pct,
        "time_on_target_min": time_on_target_min,
        "time_on_fastest_min": time_on_fastest_min,
        "time_diff_vs_fastest_min": time_diff_vs_fastest_min,
        "time_saved_over_cheapest_min": time_saved_over_cheapest_min,
        "opportunity_tier": opp_tier,
        "negligible_gain_from_flagship": negligible_gain_from_flagship,
        "downshift_recommended": downshift_recommended,
        "rightsize_score": round(score, 2),
        "scheduler_priority_score": max(10.0, sched_priority),
        "reason_ko": reason_ko,
        "reason_en": reason_en,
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
