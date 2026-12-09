"""Policy-driven multi-cluster placement broker & hybrid on-prem -> cloud bursting router."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any

from fastapi import Header, Request
from fastapi.responses import JSONResponse


@dataclass(frozen=True)
class ClusterProfile:
    cluster_id: str
    tier: str  # "onprem" | "cloud"
    region: str
    arch: str
    gpu_sku: str
    available_gpus: int
    microcredits_per_gpu_hour: int
    ready: bool = True
    residency_tags: tuple[str, ...] = field(default_factory=tuple)


def route_multi_cluster_workload(
    clusters: list[ClusterProfile],
    *,
    needed_gpus: int,
    required_arch: str | None = None,
    required_sku: str | None = None,
    required_residency: str | None = None,
    onprem_only: bool = False,
    allow_cloud_burst: bool = True,
    max_microcredits_per_gpu_hour: int | None = None,
) -> dict[str, Any]:
    """Select the optimal cluster enforcing On-Prem First, Residency, Cost Ceiling, and Cloud Burst."""
    if needed_gpus < 1:
        raise ValueError("needed_gpus must be >= 1")

    eligible_onprem: list[ClusterProfile] = []
    eligible_cloud: list[ClusterProfile] = []
    rejections: dict[str, list[str]] = {}

    for c in clusters:
        reasons: list[str] = []
        if not c.ready:
            reasons.append("ClusterNotReady")
        if c.available_gpus < needed_gpus:
            reasons.append(f"InsufficientGPUs({c.available_gpus}<{needed_gpus})")
        if required_arch and c.arch != required_arch:
            reasons.append(f"ArchMismatch({c.arch}!={required_arch})")
        if required_sku and c.gpu_sku != required_sku:
            reasons.append(f"SkuMismatch({c.gpu_sku}!={required_sku})")
        if (
            required_residency
            and required_residency not in c.residency_tags
            and c.region != required_residency
        ):
            reasons.append(f"DataResidencyViolation({required_residency})")
        if c.tier == "cloud" and (onprem_only or not allow_cloud_burst):
            reasons.append("CloudBurstDisallowed")
        if (
            max_microcredits_per_gpu_hour is not None
            and c.microcredits_per_gpu_hour > max_microcredits_per_gpu_hour
        ):
            reasons.append(
                f"CostCeilingExceeded({c.microcredits_per_gpu_hour}>{max_microcredits_per_gpu_hour})"
            )

        if reasons:
            rejections[c.cluster_id] = reasons
        elif c.tier == "onprem":
            eligible_onprem.append(c)
        else:
            eligible_cloud.append(c)

    chosen: ClusterProfile | None = None
    burst_triggered = False
    decision_reason = "NoEligibleCluster"

    if eligible_onprem:
        # Prefer lowest cost, then highest headroom on-prem
        eligible_onprem.sort(
            key=lambda c: (c.microcredits_per_gpu_hour, -c.available_gpus, c.cluster_id)
        )
        chosen = eligible_onprem[0]
        decision_reason = "OnPremPrimarySelected"
    elif eligible_cloud:
        eligible_cloud.sort(
            key=lambda c: (c.microcredits_per_gpu_hour, -c.available_gpus, c.cluster_id)
        )
        chosen = eligible_cloud[0]
        burst_triggered = True
        decision_reason = "HybridCloudBurstSelected"

    return {
        "routed": chosen is not None,
        "selected_cluster": chosen.cluster_id if chosen is not None else None,
        "selected_tier": chosen.tier if chosen is not None else None,
        "selected_region": chosen.region if chosen is not None else None,
        "burst_triggered": burst_triggered,
        "decision_reason": decision_reason,
        "estimated_microcredits_per_hour": (
            chosen.microcredits_per_gpu_hour * needed_gpus if chosen is not None else 0
        ),
        "rejections": rejections,
    }


def register_fleet_broker_routes(
    app, uow_factory, run, token_parser, *, metrics_registry=None
) -> None:
    @app.post("/api/v1/fleet/route", include_in_schema=False)
    async def route_fleet_endpoint(
        request: Request, authorization: str | None = Header(default=None)
    ):
        credential = token_parser(authorization)
        if (
            credential.startswith("gp_sk_")
            and getattr(app.state, "api_key_store", None) is not None
        ):
            from gpu_platform.domain.models import Problem

            if app.state.api_key_store.verify(credential, required_scope="fleet:read") is None:
                raise Problem("Forbidden", 403, "fleet:read API key scope required")
        else:

            def _auth() -> None:
                with uow_factory() as u:
                    u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())

            run(_auth)
        try:
            body = await request.json()
            clusters = [
                ClusterProfile(
                    cluster_id=str(c["cluster_id"]),
                    tier=str(c.get("tier", "onprem")),
                    region=str(c.get("region", "local")),
                    arch=str(c.get("arch", "amd64")),
                    gpu_sku=str(c.get("gpu_sku", "NVIDIA-H100-80GB")),
                    available_gpus=int(c.get("available_gpus", 0)),
                    microcredits_per_gpu_hour=int(c.get("microcredits_per_gpu_hour", 10_000)),
                    ready=bool(c.get("ready", True)),
                    residency_tags=tuple(str(t) for t in (c.get("residency_tags") or [])),
                )
                for c in (body.get("clusters") or [])
            ]
            decision = route_multi_cluster_workload(
                clusters,
                needed_gpus=int(body["needed_gpus"]),
                required_arch=body.get("required_arch"),
                required_sku=body.get("required_sku"),
                required_residency=body.get("required_residency"),
                onprem_only=bool(body.get("onprem_only", False)),
                allow_cloud_burst=bool(body.get("allow_cloud_burst", True)),
                max_microcredits_per_gpu_hour=(
                    int(body["max_microcredits_per_gpu_hour"])
                    if body.get("max_microcredits_per_gpu_hour") is not None
                    else None
                ),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        if decision.get("burst_triggered") and metrics_registry is not None:
            metrics_registry.inc_fleet_bursts()
        return JSONResponse(decision)
