"""Non-destructive Chaos Resilience Drill and Carbon-Aware FinOps Sustainability reporting."""

from __future__ import annotations

import hashlib
import time
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.transport.audit_sink import canonical_audit_chain, verify_audit_chain
from gpu_platform.transport.enforcement import authenticate_actor_or_api_key

DEFAULT_SKU_TDP_WATTS: dict[str, float] = {
    "NVIDIA-H100-80GB": 700.0,
    "NVIDIA-A100-80GB": 400.0,
    "NVIDIA-L40S-48GB": 350.0,
    "NVIDIA-GB10": 170.0,
    "NVIDIA-TITAN-RTX": 280.0,
}

REGIONAL_GRID_INTENSITY_GCO2_PER_KWH: dict[str, float] = {
    "kr-seoul": 415.0,
    "us-west": 210.0,
    "us-east": 370.0,
    "eu-north": 45.0,
    "eu-central": 295.0,
}


def compute_carbon_report(
    workloads: list[dict[str, Any]],
    *,
    region: str = "kr-seoul",
    grid_gco2_per_kwh: float | None = None,
    pue: float = 1.25,
) -> dict[str, Any]:
    """Estimate GPU energy consumption (kWh) and carbon emissions (kgCO2e) with green-window savings."""
    intensity = (
        float(grid_gco2_per_kwh)
        if grid_gco2_per_kwh is not None
        else REGIONAL_GRID_INTENSITY_GCO2_PER_KWH.get(region.strip().lower(), 400.0)
    )
    eff_pue = max(1.0, float(pue))
    items: list[dict[str, Any]] = []
    total_kwh = 0.0
    total_kg_co2 = 0.0

    for w in workloads:
        wid = str(w.get("workload_id", "unknown"))
        sku = str(w.get("gpu_sku", "NVIDIA-H100-80GB"))
        gpus = max(1, int(w.get("gpus", 1)))
        hours = max(0.0, float(w.get("duration_hours", 1.0)))
        watts_per_gpu = float(w.get("avg_power_watts") or DEFAULT_SKU_TDP_WATTS.get(sku, 350.0))
        kwh = (watts_per_gpu * gpus * hours / 1000.0) * eff_pue
        kg_co2 = (kwh * intensity) / 1000.0
        total_kwh += kwh
        total_kg_co2 += kg_co2
        items.append(
            {
                "workload_id": wid,
                "gpu_sku": sku,
                "gpus": gpus,
                "duration_hours": round(hours, 3),
                "avg_power_watts_per_gpu": round(watts_per_gpu, 1),
                "energy_kwh": round(kwh, 4),
                "carbon_kg_co2e": round(kg_co2, 4),
            }
        )

    green_intensity = REGIONAL_GRID_INTENSITY_GCO2_PER_KWH["eu-north"]
    green_kg = (total_kwh * green_intensity) / 1000.0
    return {
        "region": region,
        "grid_intensity_gco2_per_kwh": intensity,
        "datacenter_pue": eff_pue,
        "total_energy_kwh": round(total_kwh, 4),
        "total_carbon_kg_co2e": round(total_kg_co2, 4),
        "green_region_comparison": {
            "reference_region": "eu-north",
            "reference_kg_co2e": round(green_kg, 4),
            "potential_reduction_pct": (
                round(((total_kg_co2 - green_kg) / total_kg_co2) * 100.0, 1)
                if total_kg_co2 > 0
                else 0.0
            ),
        },
        "items": items,
    }


def run_chaos_resilience_drill(uow_factory, *, app_state: Any) -> dict[str, Any]:
    """Execute non-destructive self-verifying resilience probes against the live control plane."""
    probes: list[dict[str, Any]] = []

    # Probe 1: Database pool & exact 68-migration schema integrity
    t0 = time.monotonic()
    try:
        with uow_factory() as u:
            cnt = u.conn.execute("SELECT count(*) AS c FROM public.schema_migrations").fetchone()[
                "c"
            ]
        probes.append(
            {
                "probe": "postgres_pool_and_schema",
                "passed": int(cnt) == 68,
                "detail": f"schema_migrations={cnt}",
                "latency_ms": round((time.monotonic() - t0) * 1000.0, 2),
            }
        )
    except Exception as exc:
        probes.append(
            {
                "probe": "postgres_pool_and_schema",
                "passed": False,
                "detail": str(exc)[:160],
                "latency_ms": round((time.monotonic() - t0) * 1000.0, 2),
            }
        )

    # Probe 2: Durable PlatformStateStore write -> read -> delete round-trip
    t0 = time.monotonic()
    store = getattr(app_state, "state_store", None)
    try:
        assert store is not None
        key = f"drill-{uuid4().hex[:12]}"
        store.put("chaos_drill", key, {"ok": True, "ts": datetime.now(UTC).isoformat()})
        loaded = store.get("chaos_drill", key)
        deleted = store.delete("chaos_drill", key)
        probes.append(
            {
                "probe": "state_store_roundtrip",
                "passed": bool(loaded and loaded.get("ok") and deleted),
                "detail": f"backend={store.backend_name}",
                "latency_ms": round((time.monotonic() - t0) * 1000.0, 2),
            }
        )
    except Exception as exc:
        probes.append(
            {
                "probe": "state_store_roundtrip",
                "passed": False,
                "detail": str(exc)[:160],
                "latency_ms": round((time.monotonic() - t0) * 1000.0, 2),
            }
        )

    # Probe 3: Audit SHA-256 hash-chain tamper-detection self-test
    t0 = time.monotonic()
    chain, head = canonical_audit_chain(
        [{"id": "drill-1", "action": "chaos.start"}, {"id": "drill-2", "action": "chaos.end"}]
    )
    ok_clean, _ = verify_audit_chain(chain)
    tampered_event = {**dict(chain[1]["event"]), "action": "chaos.tampered"}
    tampered = [dict(chain[0]), {**dict(chain[1]), "event": tampered_event}]
    ok_tampered, _ = verify_audit_chain(tampered)
    probes.append(
        {
            "probe": "audit_hash_chain_tamper_detection",
            "passed": bool(ok_clean and not ok_tampered and len(head) == 64),
            "detail": "clean=valid tampered=rejected",
            "latency_ms": round((time.monotonic() - t0) * 1000.0, 2),
        }
    )

    # Probe 4: Metrics & SLO registry responsiveness
    t0 = time.monotonic()
    reg = getattr(app_state, "metrics_registry", None)
    snap = reg.slo_snapshot() if reg is not None else None
    probes.append(
        {
            "probe": "observability_slo_registry",
            "passed": snap is not None and "total_requests" in snap,
            "detail": f"total_requests={snap['total_requests']}" if snap else "missing",
            "latency_ms": round((time.monotonic() - t0) * 1000.0, 2),
        }
    )

    all_passed = all(p["passed"] for p in probes)
    return {
        "drill_id": str(uuid4()),
        "executed_at": datetime.now(UTC).isoformat(),
        "passed": all_passed,
        "probes_passed": sum(1 for p in probes if p["passed"]),
        "probes_total": len(probes),
        "probes": probes,
    }


def register_chaos_carbon_routes(app, uow_factory, run, token_parser) -> None:
    @app.post("/api/v1/finops/carbon-report", include_in_schema=False)
    async def carbon_report_endpoint(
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
            workloads = body.get("workloads")
            if not isinstance(workloads, list):
                raise ValueError("'workloads' list is required")
            rep = compute_carbon_report(
                workloads,
                region=str(body.get("region", "kr-seoul")),
                grid_gco2_per_kwh=(
                    float(body["grid_gco2_per_kwh"])
                    if body.get("grid_gco2_per_kwh") is not None
                    else None
                ),
                pue=float(body.get("pue", 1.25)),
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(rep)

    @app.post("/api/v1/ops/chaos/drill", include_in_schema=False)
    def chaos_drill_endpoint(authorization: str | None = Header(default=None)):
        credential = token_parser(authorization)
        key_store = getattr(app.state, "api_key_store", None)
        if credential.startswith("gp_sk_") and key_store is not None:
            authenticate_actor_or_api_key(
                uow_factory,
                run,
                token_parser,
                authorization,
                api_key_store=key_store,
                required_scope="ops:admin",
            )
        else:

            def _require_admin() -> None:
                with uow_factory() as u:
                    actor = u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())
                    u.identity.require_admin(actor)

            run(_require_admin)
        return JSONResponse(
            run(lambda: run_chaos_resilience_drill(uow_factory, app_state=app.state))
        )
