"""GPU Micro-Profiling & Bottleneck Auto-Diagnostics (DataLoader I/O vs NCCL vs Memory vs Compute)."""

from __future__ import annotations

from typing import Any

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.transport.enforcement import authenticate_actor_or_api_key


def diagnose_gpu_bottleneck(sample: dict[str, Any]) -> dict[str, Any]:
    """Classify the primary GPU performance bottleneck and emit actionable tuning prescriptions."""
    wid = str(sample.get("workload_id", "unknown"))
    gpu_util = float(sample.get("gpu_util_pct", 0.0))
    vram_pct = float(sample.get("vram_used_pct", 0.0))
    dataloader_pct = float(sample.get("dataloader_time_pct", 0.0))
    nccl_wait_pct = float(sample.get("nccl_wait_pct", 0.0))
    cpu_wait_pct = float(sample.get("cpu_wait_pct", 0.0))
    pcie_gbps = float(sample.get("pcie_tx_rx_gbps", 0.0))

    findings: list[dict[str, Any]] = []
    if vram_pct >= 92.0:
        findings.append(
            {
                "bottleneck": "MemoryBoundOrOomRisk",
                "severity": "critical",
                "evidence": f"vram_used_pct={vram_pct:.1f}% (>= 92%)",
                "recommendations": [
                    "Enable gradient/activation checkpointing and FlashAttention-3.",
                    "Use BF16/FP8 mixed precision or ZeRO-3 / FSDP sharding.",
                    "Move to a higher-VRAM SKU (e.g. H100-80GB / GB200) if OOM persists.",
                ],
            }
        )
    if gpu_util < 65.0 and (dataloader_pct >= 25.0 or cpu_wait_pct >= 30.0):
        findings.append(
            {
                "bottleneck": "DataLoaderIoBottleneck",
                "severity": "high",
                "evidence": f"gpu_util={gpu_util:.1f}%, dataloader_time={dataloader_pct:.1f}%, cpu_wait={cpu_wait_pct:.1f}%",
                "recommendations": [
                    "Increase PyTorch DataLoader num_workers (e.g. 4-8 per GPU) and enable pin_memory=True & persistent_workers=True.",
                    "Pre-warm dataset artifacts onto local NVMe node cache via POST /api/v1/artifacts/{id}/sync-nodes.",
                    "Convert small files to WebDataset / Parquet shards to eliminate metadata IOPS overhead.",
                ],
            }
        )
    if gpu_util < 75.0 and nccl_wait_pct >= 20.0:
        findings.append(
            {
                "bottleneck": "NcclCommunicationBottleneck",
                "severity": "high",
                "evidence": f"gpu_util={gpu_util:.1f}%, nccl_wait={nccl_wait_pct:.1f}%, pcie_gbps={pcie_gbps:.1f}",
                "recommendations": [
                    "Re-plan Gang placement within a single NVLink domain / InfiniBand fabric via POST /api/v1/placement/plan.",
                    "Overlap communication with compute using DDP bucket_cap_mb tuning or FSDP prefetching.",
                    "Consider FP8/BF16 gradient compression to cut AllReduce bandwidth.",
                ],
            }
        )
    if not findings and gpu_util < 45.0:
        findings.append(
            {
                "bottleneck": "UnderUtilizedCompute",
                "severity": "medium",
                "evidence": f"gpu_util={gpu_util:.1f}% with low I/O and NCCL wait",
                "recommendations": [
                    "Increase micro-batch size or enable torch.compile() to fuse small kernels.",
                    "Down-size to an NVIDIA MIG slice (1g.10gb / 2g.20gb) via POST /api/v1/finops/efficiency to cut GPU cost.",
                ],
            }
        )

    if not findings:
        primary = "HealthyComputeBound"
        severity = "ok"
        findings.append(
            {
                "bottleneck": "HealthyComputeBound",
                "severity": "ok",
                "evidence": f"gpu_util={gpu_util:.1f}%, vram={vram_pct:.1f}%, nccl_wait={nccl_wait_pct:.1f}%",
                "recommendations": [
                    "GPU compute saturation is healthy; no immediate tuning needed."
                ],
            }
        )
    else:
        primary = findings[0]["bottleneck"]
        severity = findings[0]["severity"]

    return {
        "workload_id": wid,
        "primary_bottleneck": primary,
        "severity": severity,
        "findings": findings,
    }


def register_bottleneck_profiler_routes(app, uow_factory, run, token_parser) -> None:
    @app.post("/api/v1/telemetry/diagnose-bottleneck", include_in_schema=False)
    async def diagnose_bottleneck_endpoint(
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
            if not isinstance(body, dict):
                raise ValueError("JSON object required")
            diagnosis = diagnose_gpu_bottleneck(body)
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(diagnosis)
