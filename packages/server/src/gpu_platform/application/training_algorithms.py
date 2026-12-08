"""Distributed Training SOTA Algorithms: 3D Parallelism Auto-Planner (TPxPPxDP+ZeRO), Pollux Goodput Elastic Scaler & Young-Daly Optimal Checkpoint Interval."""

from __future__ import annotations

import math
from typing import Any

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.transport.enforcement import authenticate_actor_or_api_key

GPU_VRAM_GIB: dict[str, float] = {
    "NVIDIA-H200-141GB": 141.0,
    "NVIDIA-H100-80GB": 80.0,
    "NVIDIA-A100-80GB": 80.0,
    "NVIDIA-A100-40GB": 40.0,
    "NVIDIA-L4-24GB": 24.0,
}


def plan_3d_parallelism(
    *,
    model_params_b: float,
    precision: str = "bf16",
    seq_len: int = 4096,
    global_batch_size: int = 64,
    nodes: int = 1,
    gpus_per_node: int = 8,
    gpu_sku: str = "NVIDIA-H100-80GB",
    training_mode: str = "full_ft",
) -> dict[str, Any]:
    """Compute OOM-safe optimal (TP, PP, DP, ZeRO stage, activation_checkpointing) & estimated MFU."""
    if model_params_b <= 0 or nodes < 1 or gpus_per_node < 1:
        raise ValueError("model_params_b > 0, nodes >= 1, and gpus_per_node >= 1 are required")
    vram_gib = GPU_VRAM_GIB.get(gpu_sku, 80.0)
    usable_vram = vram_gib * 0.88
    total_gpus = nodes * gpus_per_node
    prec = precision.strip().lower()
    param_bytes = 1.0 if prec == "fp8" else 2.0
    mode = training_mode.strip().lower()

    # Base model states (GiB across full model)
    weights_total = model_params_b * param_bytes * (1e9 / (1024**3))
    if mode == "qlora":
        weights_total *= 0.28  # 4-bit quantized base weights
        grad_total = weights_total * 0.08
        opt_total = grad_total * 6.0
    elif mode == "lora":
        grad_total = weights_total * 0.04
        opt_total = grad_total * 6.0
    else:  # full_ft with AdamW FP32 master + m + v (12 bytes/param)
        grad_total = model_params_b * 2.0 * (1e9 / (1024**3))
        opt_total = model_params_b * 12.0 * (1e9 / (1024**3))

    # Candidate TP values kept inside single-node NVLink boundary (powers of 2 <= gpus_per_node)
    tp_cands = [t for t in (1, 2, 4, 8) if t <= gpus_per_node and gpus_per_node % t == 0]
    best: dict[str, Any] | None = None

    for tp in tp_cands:
        rem = total_gpus // tp
        pp_cands = [p for p in (1, 2, 4, 8, 16) if p <= rem and rem % p == 0]
        for pp in pp_cands:
            dp = rem // pp
            for zero_stage in (0, 1, 2, 3):
                for act_ckpt in (False, True):
                    # Per-GPU static state memory
                    w_gpu = (weights_total / (tp * pp)) / (dp if zero_stage == 3 else 1)
                    g_gpu = (grad_total / (tp * pp)) / (dp if zero_stage >= 2 else 1)
                    o_gpu = (opt_total / (tp * pp)) / (dp if zero_stage >= 1 else 1)
                    # Approximate per-GPU activation memory for micro_batch=1..4
                    micro_batch = max(1, min(4, global_batch_size // max(1, dp)))
                    act_base = model_params_b * 0.18 * (seq_len / 4096.0) * micro_batch / (tp * pp)
                    act_gpu = act_base * (0.28 if act_ckpt else 1.0)
                    overhead = 2.5
                    total_vram = round(w_gpu + g_gpu + o_gpu + act_gpu + overhead, 2)
                    if total_vram > usable_vram:
                        continue
                    # Model FLOPs Utilization (MFU) model penalizing PP bubble, ZeRO-3 comm, and recompute
                    pp_bubble = (pp - 1) / max(1.0, pp + 4.0)
                    tp_comm = 0.03 * math.log2(max(1, tp))
                    zero_comm = 0.07 if zero_stage == 3 else (0.02 if zero_stage == 2 else 0.0)
                    ckpt_penalty = 0.16 if act_ckpt else 0.0
                    base_mfu = 0.56 if prec == "fp8" else 0.52
                    est_mfu = max(
                        0.15,
                        round(
                            base_mfu
                            * (1.0 - pp_bubble)
                            * (1.0 - tp_comm - zero_comm)
                            * (1.0 - ckpt_penalty),
                            3,
                        ),
                    )
                    cand = {
                        "feasible": True,
                        "tp": tp,
                        "pp": pp,
                        "dp": dp,
                        "zero_stage": zero_stage,
                        "activation_checkpointing": act_ckpt,
                        "micro_batch_size": micro_batch,
                        "grad_accum_steps": max(
                            1, math.ceil(global_batch_size / max(1, dp * micro_batch))
                        ),
                        "estimated_vram_per_gpu_gib": total_vram,
                        "gpu_vram_limit_gib": vram_gib,
                        "vram_headroom_gib": round(vram_gib - total_vram, 2),
                        "estimated_mfu_pct": round(est_mfu * 100.0, 1),
                        "vram_breakdown_gib": {
                            "weights": round(w_gpu, 2),
                            "gradients": round(g_gpu, 2),
                            "optimizer": round(o_gpu, 2),
                            "activations": round(act_gpu, 2),
                            "cuda_overhead": overhead,
                        },
                    }
                    if best is None or cand["estimated_mfu_pct"] > best["estimated_mfu_pct"]:
                        best = cand

    if best is None:
        return {
            "feasible": False,
            "reason": (
                f"Model ({model_params_b}B, {precision}, {training_mode}) exceeds usable VRAM "
                f"across {total_gpus}x {gpu_sku} ({usable_vram:.1f} GiB/GPU). "
                "Increase node count, use FP8/QLoRA, or move to H200-141GB."
            ),
            "total_gpus": total_gpus,
            "gpu_sku": gpu_sku,
        }
    return {"model_params_b": model_params_b, "total_gpus": total_gpus, "gpu_sku": gpu_sku, **best}


def optimize_pollux_goodput(
    *,
    current_gpus: int,
    min_gpus: int,
    max_gpus: int,
    base_batch_size: int = 32,
    gradient_noise_scale: float = 256.0,
    single_gpu_step_seconds: float = 0.4,
    comm_overhead_alpha: float = 0.08,
) -> dict[str, Any]:
    """Pollux (OSDI'21) Goodput = SystemThroughput(g, B) * StatisticalEfficiency(B) elastic optimizer."""
    if min_gpus < 1 or max_gpus < min_gpus or gradient_noise_scale <= 0:
        raise ValueError("Valid min_gpus <= max_gpus and gradient_noise_scale > 0 required")

    curve: list[dict[str, Any]] = []
    for g in range(min_gpus, max_gpus + 1):
        batch = base_batch_size * g
        # Statistical efficiency drops when batch exceeds Gradient Noise Scale (McCandlish / Pollux)
        stat_eff = (gradient_noise_scale + base_batch_size) / (gradient_noise_scale + batch)
        # Ring-AllReduce communication overhead scales sub-linearly with GPU count
        step_time = single_gpu_step_seconds * (1.0 + comm_overhead_alpha * math.log2(max(1, g)))
        sys_throughput = batch / max(1e-6, step_time)
        goodput = sys_throughput * stat_eff
        goodput_per_gpu = goodput / g
        curve.append(
            {
                "gpus": g,
                "batch_size": batch,
                "statistical_efficiency": round(stat_eff, 4),
                "system_throughput_samples_per_s": round(sys_throughput, 2),
                "goodput": round(goodput, 2),
                "goodput_per_gpu": round(goodput_per_gpu, 2),
            }
        )

    # Optimal balances peak total Goodput while avoiding diminishing returns (< 50% per-GPU efficiency)
    viable = [c for c in curve if c["statistical_efficiency"] >= 0.5] or curve
    best = max(viable, key=lambda c: c["goodput"])
    cur_entry = next((c for c in curve if c["gpus"] == current_gpus), curve[0])
    gain_pct = round(
        ((best["goodput"] - cur_entry["goodput"]) / max(1e-6, cur_entry["goodput"])) * 100.0, 1
    )

    return {
        "current_gpus": current_gpus,
        "optimal_gpus": best["gpus"],
        "optimal_batch_size": best["batch_size"],
        "optimal_goodput": best["goodput"],
        "goodput_gain_pct": gain_pct,
        "recommendation": (
            "scale_up"
            if best["gpus"] > current_gpus
            else ("scale_down" if best["gpus"] < current_gpus else "keep_current")
        ),
        "curve": curve,
    }


def compute_young_daly_checkpoint_interval(
    *,
    checkpoint_write_minutes: float,
    mtbf_hours: float | None = None,
    hourly_preemption_rate: float | None = None,
    current_interval_minutes: float | None = None,
) -> dict[str, Any]:
    """Young-Daly (FAST/HPC) optimal checkpoint interval T* = sqrt(2 * C / lambda)."""
    if checkpoint_write_minutes <= 0:
        raise ValueError("checkpoint_write_minutes must be > 0")
    if hourly_preemption_rate is not None and hourly_preemption_rate > 0:
        lam_per_min = float(hourly_preemption_rate) / 60.0
    elif mtbf_hours is not None and mtbf_hours > 0:
        lam_per_min = 1.0 / (float(mtbf_hours) * 60.0)
    else:
        raise ValueError("Provide either mtbf_hours > 0 or hourly_preemption_rate > 0")

    raw_opt_min = math.sqrt((2.0 * float(checkpoint_write_minutes)) / lam_per_min)
    opt_min = round(max(5.0, min(240.0, raw_opt_min)), 1)
    # Expected fractional time lost to checkpointing + rework at T*: C/T + 0.5 * lambda * T
    opt_waste_pct = round(
        ((checkpoint_write_minutes / opt_min) + 0.5 * lam_per_min * opt_min) * 100.0, 2
    )
    cur_waste_pct = (
        round(
            (
                (checkpoint_write_minutes / current_interval_minutes)
                + 0.5 * lam_per_min * current_interval_minutes
            )
            * 100.0,
            2,
        )
        if current_interval_minutes and current_interval_minutes > 0
        else None
    )
    return {
        "optimal_interval_minutes": opt_min,
        "raw_young_daly_minutes": round(raw_opt_min, 2),
        "checkpoint_write_minutes": checkpoint_write_minutes,
        "failure_rate_per_hour": round(lam_per_min * 60.0, 5),
        "optimal_overhead_and_rework_pct": opt_waste_pct,
        "current_overhead_and_rework_pct": cur_waste_pct,
    }


def register_training_algorithm_routes(app, uow_factory, run, token_parser) -> None:
    @app.post("/api/v1/training/plan-3d-parallel", include_in_schema=False)
    async def plan_3d_endpoint(request: Request, authorization: str | None = Header(default=None)):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        try:
            body = await request.json()
            res = plan_3d_parallelism(
                model_params_b=float(body["model_params_b"]),
                precision=str(body.get("precision", "bf16")),
                seq_len=int(body.get("seq_len", 4096)),
                global_batch_size=int(body.get("global_batch_size", 64)),
                nodes=int(body.get("nodes", 1)),
                gpus_per_node=int(body.get("gpus_per_node", 8)),
                gpu_sku=str(body.get("gpu_sku", "NVIDIA-H100-80GB")),
                training_mode=str(body.get("training_mode", "full_ft")),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    @app.post("/api/v1/training/goodput-scale", include_in_schema=False)
    async def goodput_scale_endpoint(
        request: Request, authorization: str | None = Header(default=None)
    ):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        try:
            body = await request.json()
            res = optimize_pollux_goodput(
                current_gpus=int(body["current_gpus"]),
                min_gpus=int(body.get("min_gpus", 1)),
                max_gpus=int(body.get("max_gpus", 16)),
                base_batch_size=int(body.get("base_batch_size", 32)),
                gradient_noise_scale=float(body.get("gradient_noise_scale", 256.0)),
                single_gpu_step_seconds=float(body.get("single_gpu_step_seconds", 0.4)),
                comm_overhead_alpha=float(body.get("comm_overhead_alpha", 0.08)),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    @app.post("/api/v1/training/checkpoint-interval", include_in_schema=False)
    async def young_daly_endpoint(
        request: Request, authorization: str | None = Header(default=None)
    ):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        try:
            body = await request.json()
            res = compute_young_daly_checkpoint_interval(
                checkpoint_write_minutes=float(body["checkpoint_write_minutes"]),
                mtbf_hours=float(body["mtbf_hours"])
                if body.get("mtbf_hours") is not None
                else None,
                hourly_preemption_rate=(
                    float(body["hourly_preemption_rate"])
                    if body.get("hourly_preemption_rate") is not None
                    else None
                ),
                current_interval_minutes=(
                    float(body["current_interval_minutes"])
                    if body.get("current_interval_minutes") is not None
                    else None
                ),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)
