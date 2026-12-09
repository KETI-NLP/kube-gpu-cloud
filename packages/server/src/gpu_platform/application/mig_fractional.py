"""Fractional GPU & NVIDIA MIG profile partitioning, DRA claim specs, bin-packing, and proportional pricing."""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.billing_reports import quote_gpu_cost


@dataclass(frozen=True)
class MigProfileSpec:
    profile: str
    compute_slices: int
    total_slices: int
    memory_gib: int
    supported_skus: tuple[str, ...]

    @property
    def share_fraction(self) -> float:
        return round(self.compute_slices / self.total_slices, 4)


MIG_PROFILES: dict[str, MigProfileSpec] = {
    "1g.10gb": MigProfileSpec("1g.10gb", 1, 7, 10, ("NVIDIA-A100-80GB", "NVIDIA-H100-80GB")),
    "2g.20gb": MigProfileSpec("2g.20gb", 2, 7, 20, ("NVIDIA-A100-80GB", "NVIDIA-H100-80GB")),
    "3g.40gb": MigProfileSpec("3g.40gb", 3, 7, 40, ("NVIDIA-A100-80GB", "NVIDIA-H100-80GB")),
    "4g.40gb": MigProfileSpec("4g.40gb", 4, 7, 40, ("NVIDIA-A100-80GB", "NVIDIA-H100-80GB")),
    "7g.80gb": MigProfileSpec("7g.80gb", 7, 7, 80, ("NVIDIA-A100-80GB", "NVIDIA-H100-80GB")),
    "1g.24gb": MigProfileSpec("1g.24gb", 1, 7, 24, ("NVIDIA-B200",)),
    "3g.96gb": MigProfileSpec("3g.96gb", 3, 7, 96, ("NVIDIA-B200",)),
    "7g.192gb": MigProfileSpec("7g.192gb", 7, 7, 192, ("NVIDIA-B200",)),
}

ALLOWED_FRACTIONAL_SHARES = (0.25, 0.5, 0.75, 1.0)


def build_slice_dra_claim_spec(
    *,
    claim_name: str,
    gpu_sku: str,
    mig_profile: str | None = None,
    fractional_share: float | None = None,
    count: int = 1,
) -> dict[str, Any]:
    """Build a Kubernetes DRA `resource.k8s.io/v1` ResourceClaim spec for a MIG or fractional GPU slice."""
    if count < 1 or count > 8:
        raise ValueError("count must be between 1 and 8")
    if bool(mig_profile) == (fractional_share is not None):
        raise ValueError("Specify exactly one of mig_profile or fractional_share")

    if mig_profile is not None:
        spec = MIG_PROFILES.get(mig_profile)
        if spec is None:
            raise ValueError(
                f"Unsupported MIG profile '{mig_profile}'; valid: {sorted(MIG_PROFILES)}"
            )
        if gpu_sku not in spec.supported_skus:
            raise ValueError(f"MIG profile '{mig_profile}' is not supported on SKU '{gpu_sku}'")
        selectors = [
            f'device.attributes["gpu.nvidia.com"].productName == "{gpu_sku}"',
            f'device.attributes["gpu.nvidia.com"].migProfile == "{mig_profile}"',
        ]
        slice_meta: dict[str, Any] = {
            "mode": "mig",
            "mig_profile": mig_profile,
            "share_fraction": spec.share_fraction,
            "memory_gib": spec.memory_gib,
        }
    else:
        assert fractional_share is not None
        if fractional_share not in ALLOWED_FRACTIONAL_SHARES:
            raise ValueError(
                f"Unsupported fractional_share {fractional_share}; allowed: {ALLOWED_FRACTIONAL_SHARES}"
            )
        selectors = [
            f'device.attributes["gpu.nvidia.com"].productName == "{gpu_sku}"',
            'device.attributes["gpu.nvidia.com"].sharingStrategy == "mps"',
        ]
        slice_meta = {
            "mode": "fractional_mps",
            "mig_profile": None,
            "share_fraction": fractional_share,
            "memory_gib": None,
        }

    return {
        "apiVersion": "resource.k8s.io/v1",
        "kind": "ResourceClaim",
        "metadata": {"name": claim_name},
        "spec": {
            "devices": {
                "requests": [
                    {
                        "name": "gpu-slice",
                        "deviceClassName": "gpu.nvidia.com",
                        "allocationMode": "ExactCount",
                        "count": count,
                        "selectors": [{"cel": {"expression": expr}} for expr in selectors],
                    }
                ]
            }
        },
        "gpu_platform_slice": slice_meta,
    }


def quote_slice_cost(
    *,
    gpu_sku: str,
    duration_seconds: float,
    mig_profile: str | None = None,
    fractional_share: float | None = None,
    count: int = 1,
    at_time: datetime | None = None,
    spot: bool = False,
) -> dict[str, Any]:
    """Compute proportional microcredit quote for a MIG partition or fractional GPU slice."""
    claim = build_slice_dra_claim_spec(
        claim_name="quote-preview",
        gpu_sku=gpu_sku,
        mig_profile=mig_profile,
        fractional_share=fractional_share,
        count=count,
    )
    share = float(claim["gpu_platform_slice"]["share_fraction"])
    full_quote = quote_gpu_cost(
        gpu_sku=gpu_sku,
        gpu_count=count,
        duration_seconds=duration_seconds,
        at_time=at_time,
        spot=spot,
    )
    proportional = (
        max(1, int(round(full_quote["estimated_microcredits"] * share)))
        if duration_seconds > 0
        else 0
    )
    return {
        **full_quote,
        "slice": claim["gpu_platform_slice"],
        "full_gpu_microcredits": full_quote["estimated_microcredits"],
        "estimated_microcredits": proportional,
        "dra_claim_spec": claim,
    }


def pack_gpu_slices(physical_gpus: int, requested_shares: list[float]) -> dict[str, Any]:
    """First-Fit Decreasing bin-packer verifying whether fractional/MIG slices fit on physical GPUs."""
    if physical_gpus < 1:
        raise ValueError("physical_gpus must be >= 1")
    bins = [1.0 for _ in range(physical_gpus)]
    placements: list[dict[str, Any]] = []
    unplaced: list[float] = []
    for req in sorted(requested_shares, reverse=True):
        placed = False
        for idx, rem in enumerate(bins):
            if rem + 1e-9 >= req:
                bins[idx] = round(rem - req, 6)
                placements.append(
                    {"gpu_index": idx, "share": req, "remaining_after": max(0.0, bins[idx])}
                )
                placed = True
                break
        if not placed:
            unplaced.append(req)
    used_capacity = round(sum(1.0 - max(0.0, b) for b in bins), 4)
    return {
        "fits": len(unplaced) == 0,
        "physical_gpus": physical_gpus,
        "utilization_ratio": round(used_capacity / physical_gpus, 4),
        "placements": placements,
        "unplaced_shares": unplaced,
    }


def register_mig_routes(app, uow_factory, run, token_parser, *, metrics_registry=None) -> None:
    def _auth(authorization: str | None) -> None:
        credential = token_parser(authorization)
        if (
            credential.startswith("gp_sk_")
            and getattr(app.state, "api_key_store", None) is not None
        ):
            from gpu_platform.domain.models import Problem

            if app.state.api_key_store.verify(credential, required_scope="fleet:read") is None:
                raise Problem("Forbidden", 403, "fleet:read API key scope required")
            return

        def _check() -> None:
            with uow_factory() as u:
                u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())

        run(_check)

    @app.get("/api/v1/gpu/profiles", include_in_schema=False)
    def list_gpu_profiles(authorization: str | None = Header(default=None)):
        _auth(authorization)
        return JSONResponse(
            {
                "mig_profiles": [
                    {**asdict(p), "share_fraction": p.share_fraction} for p in MIG_PROFILES.values()
                ],
                "fractional_shares": list(ALLOWED_FRACTIONAL_SHARES),
            }
        )

    @app.post("/api/v1/gpu/quote-slice", include_in_schema=False)
    async def quote_gpu_slice(request: Request, authorization: str | None = Header(default=None)):
        _auth(authorization)
        try:
            body = await request.json()
            quote = quote_slice_cost(
                gpu_sku=str(body["gpu_sku"]),
                duration_seconds=float(body.get("duration_seconds", 3600)),
                mig_profile=body.get("mig_profile"),
                fractional_share=(
                    float(body["fractional_share"])
                    if body.get("fractional_share") is not None
                    else None
                ),
                count=int(body.get("count", 1)),
                spot=bool(body.get("spot", False)),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        if metrics_registry is not None:
            metrics_registry.inc_mig_quotes()
        return JSONResponse(quote)
