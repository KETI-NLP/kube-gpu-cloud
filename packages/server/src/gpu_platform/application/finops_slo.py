"""FinOps GPU Waste / Right-Sizing Advisor and live API SLO / Error Budget report."""

from __future__ import annotations

from typing import Any

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.billing_reports import load_rate_card
from gpu_platform.application.mig_fractional import MIG_PROFILES
from gpu_platform.transport.enforcement import authenticate_actor_or_api_key


def analyze_gpu_efficiency(samples: list[dict[str, Any]]) -> dict[str, Any]:
    """Identify under-utilized / over-provisioned GPU workloads and compute MIG/share savings."""
    card = load_rate_card()
    recommendations: list[dict[str, Any]] = []
    total_spend = 0
    total_potential_savings = 0
    weighted_util_sum = 0.0
    total_gpu_hours = 0.0

    for item in samples:
        wid = str(item.get("workload_id", "unknown"))
        pid = str(item.get("project_id", "unknown"))
        sku = str(item.get("gpu_sku", "NVIDIA-H100-80GB"))
        gpus = max(1, int(item.get("allocated_gpus", 1)))
        sm_util = max(0.0, min(100.0, float(item.get("avg_sm_util_pct", 0.0))))
        peak_vram = max(0.0, float(item.get("peak_vram_gib", 0.0)))
        hours = max(0.0, float(item.get("duration_hours", 1.0)))

        rate = card.get(sku, 10_000)
        spend = int(round(rate * gpus * hours))
        total_spend += spend
        weighted_util_sum += sm_util * gpus * hours
        total_gpu_hours += gpus * hours

        # Recommend MIG downsize or fractional share when severely under-utilized
        rec_action: str | None = None
        new_share = 1.0
        if gpus == 1 and sku in {"NVIDIA-A100-80GB", "NVIDIA-H100-80GB"}:
            if peak_vram <= 9.0 and sm_util < 25.0:
                rec_action = "Switch to MIG 1g.10gb"
                new_share = MIG_PROFILES["1g.10gb"].share_fraction
            elif peak_vram <= 18.0 and sm_util < 40.0:
                rec_action = "Switch to MIG 2g.20gb"
                new_share = MIG_PROFILES["2g.20gb"].share_fraction
            elif peak_vram <= 36.0 and sm_util < 55.0:
                rec_action = "Switch to MIG 3g.40gb"
                new_share = MIG_PROFILES["3g.40gb"].share_fraction
        elif gpus == 1 and sm_util < 25.0:
            rec_action = "Switch to Fractional 0.25 GPU (MPS)"
            new_share = 0.25
        elif gpus > 1 and sm_util < 35.0:
            rec_action = f"Reduce GPU count {gpus} -> {max(1, gpus // 2)}"
            new_share = max(1, gpus // 2) / gpus

        if rec_action is not None:
            savings = max(0, int(round(spend * (1.0 - new_share))))
            total_potential_savings += savings
            recommendations.append(
                {
                    "workload_id": wid,
                    "project_id": pid,
                    "gpu_sku": sku,
                    "allocated_gpus": gpus,
                    "avg_sm_util_pct": sm_util,
                    "peak_vram_gib": peak_vram,
                    "recommendation": rec_action,
                    "estimated_savings_microcredits": savings,
                }
            )

    avg_eff = round(weighted_util_sum / total_gpu_hours, 2) if total_gpu_hours > 0 else 100.0
    return {
        "samples_analyzed": len(samples),
        "efficiency_score_pct": avg_eff,
        "total_spend_microcredits": total_spend,
        "potential_savings_microcredits": total_potential_savings,
        "potential_savings_pct": (
            round((total_potential_savings / total_spend) * 100.0, 2) if total_spend > 0 else 0.0
        ),
        "recommendations": recommendations,
    }


def compute_slo_report(
    metrics_registry,
    *,
    availability_target: float = 0.999,
    latency_p95_target_s: float = 0.5,
) -> dict[str, Any]:
    """Compute live API availability SLO, error budget remaining, burn rate, and P95 latency compliance."""
    snap = metrics_registry.slo_snapshot()
    total = int(snap["total_requests"])
    errors_5xx = int(snap["errors_5xx"])
    ok_requests = max(0, total - errors_5xx)
    availability = (ok_requests / total) if total > 0 else 1.0
    allowed_error_rate = max(1e-6, 1.0 - availability_target)
    observed_error_rate = (errors_5xx / total) if total > 0 else 0.0
    burn_rate = round(observed_error_rate / allowed_error_rate, 3)
    budget_remaining_pct = round(
        max(0.0, (1.0 - observed_error_rate / allowed_error_rate) * 100.0), 2
    )
    p95_le = float(snap["p95_bucket_le"])
    p95_compliant = p95_le <= latency_p95_target_s
    avail_compliant = availability >= availability_target

    return {
        "slo_healthy": avail_compliant and p95_compliant,
        "total_requests": total,
        "errors_5xx": errors_5xx,
        "availability_target": availability_target,
        "availability_observed": round(availability, 6),
        "availability_compliant": avail_compliant,
        "error_budget_remaining_pct": budget_remaining_pct,
        "error_budget_burn_rate": burn_rate,
        "latency_p95_target_s": latency_p95_target_s,
        "latency_p95_upper_bound_s": p95_le,
        "latency_p95_compliant": p95_compliant,
    }


def register_finops_slo_routes(app, uow_factory, run, token_parser, *, metrics_registry) -> None:
    def _auth(authorization: str | None) -> None:
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )

    @app.post("/api/v1/finops/efficiency", include_in_schema=False)
    async def finops_efficiency(request: Request, authorization: str | None = Header(default=None)):
        _auth(authorization)
        try:
            body = await request.json()
            samples = body.get("samples")
            if not isinstance(samples, list):
                raise ValueError("'samples' list is required")
            report = analyze_gpu_efficiency(samples)
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(report)

    @app.get("/api/v1/monitoring/slo", include_in_schema=False)
    def monitoring_slo(authorization: str | None = Header(default=None)):
        _auth(authorization)
        return JSONResponse(compute_slo_report(metrics_registry))
