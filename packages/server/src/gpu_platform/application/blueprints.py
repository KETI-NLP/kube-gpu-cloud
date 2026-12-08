"""Verified Workload Blueprint Catalog (Job App Store) with peak vs off-peak/spot cost simulator."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.billing_reports import quote_gpu_cost
from gpu_platform.application.mig_fractional import quote_slice_cost
from gpu_platform.transport.enforcement import authenticate_actor_or_api_key


@dataclass(frozen=True)
class WorkloadBlueprint:
    id: str
    title: str
    category: str  # training | serving | workspace
    description: str
    recommended_sku: str
    default_gpus: int
    default_mig_profile: str | None
    default_duration_hours: float
    image: str
    scheduler: str  # volcano | lws | workspace


BLUEPRINT_CATALOG: dict[str, WorkloadBlueprint] = {
    "pytorch-ddp-lora": WorkloadBlueprint(
        id="pytorch-ddp-lora",
        title="PyTorch DDP LoRA Fine-Tuning",
        category="training",
        description="Multi-node PyTorch DDP + LoRA fine-tuning with automatic checkpointing.",
        recommended_sku="NVIDIA-H100-80GB",
        default_gpus=4,
        default_mig_profile=None,
        default_duration_hours=2.0,
        image="nvcr.io/nvidia/pytorch:24.10-py3",
        scheduler="volcano",
    ),
    "vllm-qwen-72b-serving": WorkloadBlueprint(
        id="vllm-qwen-72b-serving",
        title="vLLM Multi-Node LLM Serving (OpenAI Compatible)",
        category="serving",
        description="LeaderWorkerSet tensor-parallel vLLM serving with Prefix-Cache routing & Scale-to-Zero.",
        recommended_sku="NVIDIA-H100-80GB",
        default_gpus=4,
        default_mig_profile=None,
        default_duration_hours=8.0,
        image="ghcr.io/gpu-platform/vllm-serving:v1.4.0",
        scheduler="lws",
    ),
    "deepspeed-zero3-pretrain": WorkloadBlueprint(
        id="deepspeed-zero3-pretrain",
        title="DeepSpeed ZeRO-3 Multi-Node Pretraining",
        category="training",
        description="Topology-aware NVLink/InfiniBand Gang pretraining with verified checkpoint resume.",
        recommended_sku="NVIDIA-H100-80GB",
        default_gpus=8,
        default_mig_profile=None,
        default_duration_hours=12.0,
        image="nvcr.io/nvidia/pytorch:24.10-py3",
        scheduler="volcano",
    ),
    "jupyterlab-mig-dev": WorkloadBlueprint(
        id="jupyterlab-mig-dev",
        title="JupyterLab CUDA Dev Workspace (MIG 1g.10gb)",
        category="workspace",
        description="Zero-SSH browser JupyterLab on a 1/7th MIG slice with 30m idle GPU auto-reclaim.",
        recommended_sku="NVIDIA-H100-80GB",
        default_gpus=1,
        default_mig_profile="1g.10gb",
        default_duration_hours=4.0,
        image="ghcr.io/gpu-platform/workspace-jupyterlab:v1.4.0",
        scheduler="workspace",
    ),
}


def preview_blueprint_cost(
    blueprint_id: str,
    *,
    gpu_sku: str | None = None,
    gpus: int | None = None,
    duration_hours: float | None = None,
    mig_profile: str | None = None,
) -> dict[str, Any]:
    """Simulate weekday-peak vs off-peak+spot microcredit cost for a verified blueprint."""
    bp = BLUEPRINT_CATALOG.get(blueprint_id)
    if bp is None:
        raise KeyError(f"Unknown blueprint '{blueprint_id}'")
    sku = gpu_sku or bp.recommended_sku
    count = gpus if gpus is not None else bp.default_gpus
    hours = duration_hours if duration_hours is not None else bp.default_duration_hours
    dur_s = max(60.0, float(hours) * 3600.0)
    mig = mig_profile if mig_profile is not None else bp.default_mig_profile

    peak_ts = datetime(2026, 12, 8, 14, 0, tzinfo=UTC)  # Tuesday 14:00 UTC (Peak)
    offpeak_ts = datetime(2026, 12, 12, 23, 0, tzinfo=UTC)  # Saturday 23:00 UTC (Off-Peak)

    if mig:
        q_peak = quote_slice_cost(
            gpu_sku=sku, duration_seconds=dur_s, mig_profile=mig, count=count, at_time=peak_ts
        )
        q_saver = quote_slice_cost(
            gpu_sku=sku,
            duration_seconds=dur_s,
            mig_profile=mig,
            count=count,
            at_time=offpeak_ts,
            spot=True,
        )
    else:
        q_peak = quote_gpu_cost(
            gpu_sku=sku, gpu_count=count, duration_seconds=dur_s, at_time=peak_ts
        )
        q_saver = quote_gpu_cost(
            gpu_sku=sku, gpu_count=count, duration_seconds=dur_s, at_time=offpeak_ts, spot=True
        )

    peak_uc = int(q_peak["estimated_microcredits"])
    saver_uc = int(q_saver["estimated_microcredits"])
    return {
        "blueprint": asdict(bp),
        "selected": {
            "gpu_sku": sku,
            "gpus": count,
            "mig_profile": mig,
            "duration_hours": hours,
        },
        "cost_comparison": {
            "weekday_peak_microcredits": peak_uc,
            "off_peak_spot_microcredits": saver_uc,
            "savings_microcredits": max(0, peak_uc - saver_uc),
            "savings_pct": round(((peak_uc - saver_uc) / peak_uc) * 100.0, 1)
            if peak_uc > 0
            else 0.0,
        },
    }


def register_blueprint_routes(app, uow_factory, run, token_parser) -> None:
    def _auth(authorization: str | None) -> None:
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )

    @app.get("/api/v1/blueprints", include_in_schema=False)
    def list_blueprints(authorization: str | None = Header(default=None)):
        _auth(authorization)
        return JSONResponse({"items": [asdict(bp) for bp in BLUEPRINT_CATALOG.values()]})

    @app.post("/api/v1/blueprints/{blueprint_id}/preview", include_in_schema=False)
    async def preview_blueprint(
        blueprint_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        _auth(authorization)
        try:
            body = await request.json()
        except Exception:
            body = {}
        try:
            res = preview_blueprint_cost(
                blueprint_id,
                gpu_sku=body.get("gpu_sku"),
                gpus=int(body["gpus"]) if body.get("gpus") is not None else None,
                duration_hours=(
                    float(body["duration_hours"])
                    if body.get("duration_hours") is not None
                    else None
                ),
                mig_profile=body.get("mig_profile"),
            )
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)
