"""Green FinOps & Pre-Failure Statistical Algorithms: Carbon/Tariff Temporal Shifting, SkyPilot Spot Arbitrage & CUSUM/MAD Drift Detector."""

from __future__ import annotations

import math
import statistics
from typing import Any

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.transport.enforcement import authenticate_actor_or_api_key

# Default 24h TOU Tariff ($/kWh) & Grid Carbon Intensity (gCO2/kWh) forecast (solar dip + night off-peak)
DEFAULT_24H_GRID_FORECAST: list[dict[str, float | int]] = [
    {
        "hour": h,
        "tariff_per_kwh": (0.08 if h < 7 or h >= 23 else (0.22 if 13 <= h <= 18 else 0.14)),
        "carbon_g_per_kwh": (240.0 if 11 <= h <= 15 else (310.0 if h < 6 else 440.0)),
    }
    for h in range(24)
]

GPU_TDP_KW: dict[str, float] = {
    "NVIDIA-H200-141GB": 0.70,
    "NVIDIA-H100-80GB": 0.70,
    "NVIDIA-A100-80GB": 0.40,
    "NVIDIA-L4-24GB": 0.072,
}


def optimize_temporal_shift(
    *,
    duration_hours: int,
    deadline_hours: int,
    gpus: int = 4,
    gpu_sku: str = "NVIDIA-H100-80GB",
    carbon_weight: float = 0.5,
    allow_interruptible_split: bool = True,
    hourly_forecast: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Select optimal execution hours before deadline minimizing weighted electricity tariff + CO2e."""
    if duration_hours < 1 or deadline_hours < duration_hours:
        raise ValueError("Require duration_hours >= 1 and deadline_hours >= duration_hours")
    forecast = list(hourly_forecast or DEFAULT_24H_GRID_FORECAST)[:deadline_hours]
    if len(forecast) < duration_hours:
        raise ValueError("hourly_forecast must contain at least duration_hours entries")

    cw = max(0.0, min(1.0, float(carbon_weight)))
    kw = GPU_TDP_KW.get(gpu_sku, 0.70) * int(gpus) * 1.25  # includes 1.25 PUE

    max_t = max(float(s["tariff_per_kwh"]) for s in forecast) or 1.0
    max_c = max(float(s["carbon_g_per_kwh"]) for s in forecast) or 1.0

    def _slot_score(s: dict[str, Any]) -> float:
        return (1.0 - cw) * (float(s["tariff_per_kwh"]) / max_t) + cw * (
            float(s["carbon_g_per_kwh"]) / max_c
        )

    baseline_slots = forecast[:duration_hours]
    if allow_interruptible_split:
        chosen = sorted(
            sorted(forecast, key=_slot_score)[:duration_hours],
            key=lambda s: int(s["hour"]),
        )
    else:
        # Optimal contiguous window of length `duration_hours`
        best_start = 0
        best_val = float("inf")
        for start in range(len(forecast) - duration_hours + 1):
            win_val = sum(_slot_score(s) for s in forecast[start : start + duration_hours])
            if win_val < best_val:
                best_val = win_val
                best_start = start
        chosen = forecast[best_start : best_start + duration_hours]

    base_cost = sum(float(s["tariff_per_kwh"]) * kw for s in baseline_slots)
    opt_cost = sum(float(s["tariff_per_kwh"]) * kw for s in chosen)
    base_co2_kg = sum((float(s["carbon_g_per_kwh"]) * kw) / 1000.0 for s in baseline_slots)
    opt_co2_kg = sum((float(s["carbon_g_per_kwh"]) * kw) / 1000.0 for s in chosen)

    return {
        "duration_hours": duration_hours,
        "deadline_hours": deadline_hours,
        "allow_interruptible_split": allow_interruptible_split,
        "selected_hours": [int(s["hour"]) for s in chosen],
        "baseline_cost_usd": round(base_cost, 3),
        "optimized_cost_usd": round(opt_cost, 3),
        "cost_savings_pct": round(((base_cost - opt_cost) / max(1e-6, base_cost)) * 100.0, 1),
        "baseline_co2e_kg": round(base_co2_kg, 3),
        "optimized_co2e_kg": round(opt_co2_kg, 3),
        "carbon_savings_pct": round(
            ((base_co2_kg - opt_co2_kg) / max(1e-6, base_co2_kg)) * 100.0, 1
        ),
    }


def optimize_spot_arbitrage(
    *,
    gpus: int,
    duration_hours: float,
    checkpoint_interval_minutes: float = 30.0,
    pools: list[dict[str, Any]],
) -> dict[str, Any]:
    """SkyPilot-style Expected Total Cost = Price * Hours * (1 + interruption_rate * expected_rework_overhead)."""
    if not pools or gpus < 1 or duration_hours <= 0:
        raise ValueError("Non-empty pools, gpus >= 1, and duration_hours > 0 are required")

    ranked: list[dict[str, Any]] = []
    for p in pools:
        price = float(p["spot_price_per_gpu_hr"])
        int_rate = max(0.0, float(p.get("hourly_interruption_prob", 0.0)))
        rec_min = max(0.0, float(p.get("checkpoint_recovery_minutes", 5.0)))
        # Expected rework per interruption = 0.5 * checkpoint_interval + recovery time
        rework_hrs_per_int = (0.5 * checkpoint_interval_minutes + rec_min) / 60.0
        overhead_mult = 1.0 + int_rate * rework_hrs_per_int
        raw_cost = price * gpus * duration_hours
        expected_cost = raw_cost * overhead_mult
        ranked.append(
            {
                "provider": str(p["provider"]),
                "region": str(p["region"]),
                "gpu_sku": str(p.get("gpu_sku", "NVIDIA-H100-80GB")),
                "spot_price_per_gpu_hr": price,
                "hourly_interruption_prob": int_rate,
                "raw_spot_cost_usd": round(raw_cost, 2),
                "expected_total_cost_usd": round(expected_cost, 2),
                "rework_overhead_pct": round((overhead_mult - 1.0) * 100.0, 2),
            }
        )
    ranked.sort(
        key=lambda item: (item["expected_total_cost_usd"], item["hourly_interruption_prob"])
    )
    return {
        "recommended_pool": ranked[0],
        "ranked_pools": ranked,
    }


def detect_cusum_mad_drift(
    *,
    metric_name: str,
    values: list[float],
    baseline_window: int = 5,
    cusum_k_sigma: float = 0.5,
    cusum_h_sigma: float = 4.0,
    mad_spike_z: float = 3.5,
) -> dict[str, Any]:
    """Detect gradual pre-failure drift (One-Sided Upper CUSUM) & sudden spikes/NaNs (Robust MAD Z-Score)."""
    if len(values) < max(4, baseline_window + 1):
        raise ValueError(f"Need at least {max(4, baseline_window + 1)} numeric observations")

    has_nan = any(math.isnan(float(v)) or math.isinf(float(v)) for v in values)
    clean = [float(v) for v in values if not (math.isnan(float(v)) or math.isinf(float(v)))]
    base = clean[:baseline_window]
    med = statistics.median(base)
    abs_devs = [abs(x - med) for x in base]
    mad = statistics.median(abs_devs)
    robust_sigma = (
        max(1e-4, 1.4826 * mad)
        if mad > 0
        else max(1e-4, statistics.pstdev(base) or (abs(med) * 0.02 + 1e-4))
    )

    # One-sided upper CUSUM over post-baseline observations
    k = cusum_k_sigma * robust_sigma
    h = cusum_h_sigma * robust_sigma
    s_pos = 0.0
    cusum_peak = 0.0
    drift_index: int | None = None
    max_z = 0.0
    spike_indices: list[int] = []

    for idx, val in enumerate(clean[baseline_window:], start=baseline_window):
        z = (val - med) / robust_sigma
        if abs(z) > max_z:
            max_z = abs(z)
        if abs(z) >= mad_spike_z:
            spike_indices.append(idx)
        s_pos = max(0.0, s_pos + (val - med - k))
        if s_pos > cusum_peak:
            cusum_peak = s_pos
        if s_pos >= h and drift_index is None:
            drift_index = idx

    drift_detected = drift_index is not None
    spike_detected = has_nan or len(spike_indices) > 0
    if has_nan or (drift_detected and spike_detected):
        action = "TriggerCheckpointAndEvacuate"
    elif drift_detected or spike_detected:
        action = "AlertOperatorAndPrepareCheckpoint"
    else:
        action = "Healthy"

    return {
        "metric_name": metric_name,
        "baseline_median": round(med, 4),
        "robust_sigma": round(robust_sigma, 4),
        "cusum_peak": round(cusum_peak, 4),
        "cusum_threshold": round(h, 4),
        "drift_detected": drift_detected,
        "drift_onset_index": drift_index,
        "spike_detected": spike_detected,
        "nan_or_inf_detected": has_nan,
        "max_mad_zscore": round(max_z, 3),
        "spike_indices": spike_indices,
        "preemptive_action": action,
    }


def register_finops_drift_routes(
    app, uow_factory, run, token_parser, *, metrics_registry=None
) -> None:
    @app.post("/api/v1/finops/temporal-shift", include_in_schema=False)
    async def temporal_shift_endpoint(
        request: Request, authorization: str | None = Header(default=None)
    ):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="billing:read",
        )
        try:
            body = await request.json()
            res = optimize_temporal_shift(
                duration_hours=int(body["duration_hours"]),
                deadline_hours=int(body["deadline_hours"]),
                gpus=int(body.get("gpus", 4)),
                gpu_sku=str(body.get("gpu_sku", "NVIDIA-H100-80GB")),
                carbon_weight=float(body.get("carbon_weight", 0.5)),
                allow_interruptible_split=bool(body.get("allow_interruptible_split", True)),
                hourly_forecast=body.get("hourly_forecast"),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    @app.post("/api/v1/finops/spot-arbitrage", include_in_schema=False)
    async def spot_arbitrage_endpoint(
        request: Request, authorization: str | None = Header(default=None)
    ):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="billing:read",
        )
        try:
            body = await request.json()
            res = optimize_spot_arbitrage(
                gpus=int(body.get("gpus", 4)),
                duration_hours=float(body.get("duration_hours", 8.0)),
                checkpoint_interval_minutes=float(body.get("checkpoint_interval_minutes", 30.0)),
                pools=list(body.get("pools") or []),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    @app.post("/api/v1/telemetry/detect-drift", include_in_schema=False)
    async def detect_drift_endpoint(
        request: Request, authorization: str | None = Header(default=None)
    ):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="telemetry:read",
        )
        try:
            body = await request.json()
            res = detect_cusum_mad_drift(
                metric_name=str(body.get("metric_name", "gpu_temp_c")),
                values=[float(v) for v in (body.get("values") or [])],
                baseline_window=int(body.get("baseline_window", 5)),
                cusum_k_sigma=float(body.get("cusum_k_sigma", 0.5)),
                cusum_h_sigma=float(body.get("cusum_h_sigma", 4.0)),
                mad_spike_z=float(body.get("mad_spike_z", 3.5)),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        if (res["drift_detected"] or res["spike_detected"]) and metrics_registry is not None:
            if hasattr(metrics_registry, "inc_drift_alerts"):
                metrics_registry.inc_drift_alerts()
        return JSONResponse(res)
