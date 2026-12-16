"""v4.0.0 Intelligent Workload-Aware Auto-GPU Matcher & Live Cluster Allocator.

Bridges two critical capabilities into one atomic decision & allocation engine:
1. Workload Physics Estimator:
   Accepts either explicit resource requests (`required_vram_gib`, `required_tflops`, `gpus`) OR a
   high-level ML workload description (`workload_type`: training | finetuning_lora | inference |
   embedding | batch_vision, `model_params_b`, `precision`, `batch_size`, `seq_len`,
   `kv_cache_concurrency`) and calculates exact VRAM breakdown, compute TFLOPS, memory-bandwidth
   pressure, multi-GPU needs, and MIG slice candidacy.
2. Live Cluster-Aware Best-Fit Matcher & Atomic Allocator:
   Reads real-time per-node / per-GPU inventory from `ClusterMonitorManager`, filters out unhealthy,
   cordoned, quarantined, overheated, XID/ECC-faulty, or already allocated GPUs (with full rejection
   audit), scores every eligible MIG-slice / full-GPU / same-node NVLink gang candidate across 5
   dimensions (`vram_fit`, `compute_bw`, `topology`, `health_thermal`, `cost_efficiency`), and
   atomically claims/releases the winning GPUs while persisting `AllocationRecord` state.
"""

from __future__ import annotations

import itertools
import math
import threading
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.advanced_scheduler import (
    DEFAULT_ESTIMATED_MINUTES,
    DEFAULT_EXPECTED_SM_UTIL_PCT,
    compute_apex_throughput_flow_score,
    compute_rightsize_efficiency,
    infer_workload_profile_key,
)
from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_SMART_ALLOCATIONS = "v4_0_smart_allocations"

# Hardware physics profiles for common NVIDIA data-center & workstation GPUs
GPU_HARDWARE_SPECS: dict[str, dict[str, Any]] = {
    "NVIDIA-B200-192GB": {
        "vram_gib": 192.0,
        "fp16_tflops": 2250.0,
        "fp8_tflops": 4500.0,
        "hbm_gbps": 8000.0,
        "nvlink_gbps": 1800.0,
        "mig_supported": True,
        "hourly_microcredits": 5800,
        "tdp_w": 1000.0,
        "tier": "flagship",
    },
    "NVIDIA-H200-141GB": {
        "vram_gib": 141.0,
        "fp16_tflops": 989.0,
        "fp8_tflops": 1979.0,
        "hbm_gbps": 4800.0,
        "nvlink_gbps": 900.0,
        "mig_supported": True,
        "hourly_microcredits": 4200,
        "tdp_w": 700.0,
        "tier": "flagship",
    },
    "NVIDIA-H100-80GB": {
        "vram_gib": 80.0,
        "fp16_tflops": 989.0,
        "fp8_tflops": 1979.0,
        "hbm_gbps": 3350.0,
        "nvlink_gbps": 900.0,
        "mig_supported": True,
        "hourly_microcredits": 3100,
        "tdp_w": 700.0,
        "tier": "flagship",
    },
    "NVIDIA-A100-80GB": {
        "vram_gib": 80.0,
        "fp16_tflops": 312.0,
        "fp8_tflops": 312.0,
        "hbm_gbps": 2039.0,
        "nvlink_gbps": 600.0,
        "mig_supported": True,
        "hourly_microcredits": 1850,
        "tdp_w": 400.0,
        "tier": "datacenter",
    },
    "NVIDIA-A100-40GB": {
        "vram_gib": 40.0,
        "fp16_tflops": 312.0,
        "fp8_tflops": 312.0,
        "hbm_gbps": 1555.0,
        "nvlink_gbps": 600.0,
        "mig_supported": True,
        "hourly_microcredits": 1350,
        "tdp_w": 400.0,
        "tier": "datacenter",
    },
    "NVIDIA-L40S-48GB": {
        "vram_gib": 48.0,
        "fp16_tflops": 362.0,
        "fp8_tflops": 733.0,
        "hbm_gbps": 864.0,
        "nvlink_gbps": 0.0,
        "mig_supported": False,
        "hourly_microcredits": 1150,
        "tdp_w": 350.0,
        "tier": "midrange",
    },
    "NVIDIA-L4-24GB": {
        "vram_gib": 24.0,
        "fp16_tflops": 121.0,
        "fp8_tflops": 242.0,
        "hbm_gbps": 300.0,
        "nvlink_gbps": 0.0,
        "mig_supported": False,
        "hourly_microcredits": 520,
        "tdp_w": 72.0,
        "tier": "entry",
    },
    "NVIDIA-GB10": {
        "vram_gib": 121.7,
        "fp16_tflops": 250.0,
        "fp8_tflops": 500.0,
        "hbm_gbps": 273.0,
        "nvlink_gbps": 0.0,
        "mig_supported": False,
        "hourly_microcredits": 900,
        "tdp_w": 140.0,
        "tier": "blackwell_unified",
    },
    "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition": {
        "vram_gib": 96.0,
        "fp16_tflops": 500.0,
        "fp8_tflops": 1000.0,
        "hbm_gbps": 1792.0,
        "nvlink_gbps": 0.0,
        "mig_supported": True,
        "hourly_microcredits": 1400,
        "tdp_w": 600.0,
        "tier": "datacenter_blackwell",
    },
    "Tesla-V100-SXM2-32GB": {
        "vram_gib": 32.0,
        "fp16_tflops": 125.0,
        "fp8_tflops": 0.0,
        "hbm_gbps": 900.0,
        "nvlink_gbps": 300.0,
        "mig_supported": False,
        "hourly_microcredits": 750,
        "tdp_w": 300.0,
        "tier": "datacenter_sxm",
    },
    "NVIDIA-RTX-5090-32GB": {
        "vram_gib": 32.0,
        "fp16_tflops": 419.0,
        "fp8_tflops": 838.0,
        "hbm_gbps": 1792.0,
        "nvlink_gbps": 0.0,
        "mig_supported": False,
        "hourly_microcredits": 820,
        "tdp_w": 575.0,
        "tier": "workstation",
    },
    "NVIDIA-RTX-4090-24GB": {
        "vram_gib": 24.0,
        "fp16_tflops": 165.0,
        "fp8_tflops": 330.0,
        "hbm_gbps": 1008.0,
        "nvlink_gbps": 0.0,
        "mig_supported": False,
        "hourly_microcredits": 650,
        "tdp_w": 450.0,
        "tier": "workstation",
    },
    "NVIDIA-TITAN-RTX": {
        "vram_gib": 24.0,
        "fp16_tflops": 130.0,
        "fp8_tflops": 130.0,
        "hbm_gbps": 672.0,
        "nvlink_gbps": 100.0,
        "mig_supported": False,
        "hourly_microcredits": 420,
        "tdp_w": 280.0,
        "tier": "workstation",
    },
    "NVIDIA-A10G-24GB": {
        "vram_gib": 24.0,
        "fp16_tflops": 125.0,
        "fp8_tflops": 125.0,
        "hbm_gbps": 600.0,
        "nvlink_gbps": 0.0,
        "mig_supported": False,
        "hourly_microcredits": 600,
        "tdp_w": 150.0,
        "tier": "entry",
    },
    "NVIDIA-T4-16GB": {
        "vram_gib": 16.0,
        "fp16_tflops": 65.0,
        "fp8_tflops": 65.0,
        "hbm_gbps": 300.0,
        "nvlink_gbps": 0.0,
        "mig_supported": False,
        "hourly_microcredits": 320,
        "tdp_w": 70.0,
        "tier": "entry",
    },
}

MIG_SLICE_PROFILES: list[dict[str, Any]] = [
    {"profile": "1g.10gb", "vram_gib": 10.0, "compute_fraction": 1.0 / 7.0, "cost_fraction": 0.18},
    {"profile": "2g.20gb", "vram_gib": 20.0, "compute_fraction": 2.0 / 7.0, "cost_fraction": 0.34},
    {"profile": "3g.40gb", "vram_gib": 40.0, "compute_fraction": 3.0 / 7.0, "cost_fraction": 0.52},
]

_BYTES_PER_PARAM: dict[str, float] = {
    "fp32": 4.0,
    "bf16": 2.0,
    "fp16": 2.0,
    "fp8": 1.0,
    "int8": 1.0,
    "int4": 0.55,
    "awq": 0.55,
    "gptq": 0.55,
}

_OBJECTIVE_WEIGHTS: dict[str, dict[str, float]] = {
    "apex_throughput_flow": {
        "rightsize_efficiency": 0.35,
        "compute_bw": 0.25,
        "vram_fit": 0.15,
        "topology": 0.12,
        "health_thermal": 0.05,
        "cost_efficiency": 0.08,
    },
    "max_performance": {
        "vram_fit": 0.15,
        "compute_bw": 0.40,
        "topology": 0.25,
        "health_thermal": 0.15,
        "cost_efficiency": 0.05,
    },
    "min_cost": {
        "vram_fit": 0.25,
        "compute_bw": 0.10,
        "topology": 0.10,
        "health_thermal": 0.15,
        "cost_efficiency": 0.40,
    },
    "min_fragmentation": {
        "vram_fit": 0.45,
        "compute_bw": 0.15,
        "topology": 0.15,
        "health_thermal": 0.15,
        "cost_efficiency": 0.10,
    },
}


_OBJECTIVE_ALIASES: dict[str, str] = {
    "balanced": "apex_throughput_flow",
    "efficiency_rightsize": "apex_throughput_flow",
    "rightsize": "apex_throughput_flow",
    "opportunity_cost": "apex_throughput_flow",
    "smart_rightsize": "apex_throughput_flow",
    "auto_rightsize": "apex_throughput_flow",
    "apex": "apex_throughput_flow",
    "sota": "apex_throughput_flow",
    "comparative_flow": "apex_throughput_flow",
    "max_throughput_flow": "apex_throughput_flow",
    "max_perf": "max_performance",
    "performance": "max_performance",
    "pack_mig": "min_fragmentation",
    "bin_pack": "min_fragmentation",
    "green": "min_cost",
    "cost": "min_cost",
    "cheapest": "min_cost",
}


def resolve_gpu_spec(gpu_sku: str, vram_override_gib: float | None = None) -> dict[str, Any]:
    """Lookup hardware physics spec for a GPU SKU string (exact or substring match)."""
    sku = str(gpu_sku or "NVIDIA-H100-80GB").strip()
    if sku in GPU_HARDWARE_SPECS:
        spec = dict(GPU_HARDWARE_SPECS[sku])
    else:
        up = sku.upper()
        matched = None
        if "6000" in up and ("BLACKWELL" in up or "PRO" in up):
            matched = GPU_HARDWARE_SPECS["NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition"]
        elif "V100" in up:
            matched = GPU_HARDWARE_SPECS["Tesla-V100-SXM2-32GB"]
        else:
            for key, val in GPU_HARDWARE_SPECS.items():
                token = key.split("-")[1]  # e.g. H200, H100, A100, L40S, L4, RTX, A10G, T4
                if token in up:
                    if token == "A100" and "40" in up and "40" not in key:
                        continue
                    matched = val
                    break
        spec = dict(
            matched
            if matched is not None
            else {
                "vram_gib": 80.0,
                "fp16_tflops": 300.0,
                "fp8_tflops": 300.0,
                "hbm_gbps": 1500.0,
                "nvlink_gbps": 0.0,
                "mig_supported": False,
                "hourly_microcredits": 1800,
                "tdp_w": 350.0,
                "tier": "generic",
            }
        )
    if vram_override_gib is not None and float(vram_override_gib) > 0:
        spec["vram_gib"] = float(vram_override_gib)
    spec["gpu_sku"] = sku
    return spec


def estimate_workload_requirements(
    *,
    workload_type: str = "inference",
    model_params_b: float | None = None,
    precision: str = "bf16",
    batch_size: int = 1,
    seq_len: int = 4096,
    kv_cache_concurrency: int = 4,
    optimizer: str = "adamw",
    required_vram_gib: float | None = None,
    required_tflops: float | None = None,
    required_storage_gib: float | None = None,
    required_cpu_cores: float | None = None,
    required_ram_gib: float | None = None,
    gpus: int | None = None,
    require_nvlink: bool | None = None,
    allow_mig: bool = True,
) -> dict[str, Any]:
    """Derive exact VRAM, compute TFLOPS, bandwidth pressure, and multi-GPU needs from workload physics or explicit request."""
    wtype = str(workload_type or "inference").strip().lower()
    if wtype not in {"training", "finetuning_lora", "inference", "embedding", "batch_vision"}:
        raise ValueError(
            "workload_type must be one of: training, finetuning_lora, inference, embedding, batch_vision"
        )
    prec = str(precision or "bf16").strip().lower()
    bpp = _BYTES_PER_PARAM.get(prec, 2.0)
    bs = max(1, int(batch_size))
    s_len = max(128, int(seq_len))
    conc = max(1, int(kv_cache_concurrency))
    opt = str(optimizer or "adamw").strip().lower()

    # Path A: Explicit resource request without model_params_b
    if model_params_b is None and required_vram_gib is not None:
        req_vram = max(1.0, float(required_vram_gib))
        req_tf = (
            max(10.0, float(required_tflops))
            if required_tflops is not None
            else round(max(40.0, req_vram * (8.0 if wtype == "training" else 3.5)), 1)
        )
        req_gpus = (
            max(1, int(gpus)) if gpus is not None else max(1, int(math.ceil(req_vram / 74.0)))
        )
        nvlink_needed = (
            bool(require_nvlink)
            if require_nvlink is not None
            else (req_gpus >= 2 and wtype in {"training", "finetuning_lora"})
        )
        mig_eligible = bool(allow_mig and req_gpus == 1 and req_vram <= 36.0 and not nvlink_needed)
        mig_hint = _pick_mig_profile(req_vram) if mig_eligible else None
        return {
            "mode": "explicit",
            "workload_type": wtype,
            "precision": prec,
            "model_params_b": None,
            "vram_breakdown_gib": {
                "weights_gib": round(req_vram * 0.65, 2),
                "activations_or_kv_gib": round(req_vram * 0.25, 2),
                "optimizer_and_grads_gib": 0.0,
                "runtime_overhead_gib": round(req_vram * 0.10, 2),
            },
            "required_vram_gib": round(req_vram, 2),
            "required_tflops": round(req_tf, 1),
            "required_storage_gib": round(
                float(required_storage_gib)
                if required_storage_gib is not None
                else max(10.0, req_vram * (2.5 if wtype == "training" else 1.2)),
                1,
            ),
            "required_cpu_cores": float(required_cpu_cores)
            if required_cpu_cores is not None
            else None,
            "required_ram_gib": float(required_ram_gib) if required_ram_gib is not None else None,
            "bandwidth_intensity": "compute_bound" if wtype == "training" else "memory_bound",
            "recommended_gpus": req_gpus,
            "require_nvlink": nvlink_needed,
            "mig_eligible": mig_eligible,
            "mig_profile_hint": mig_hint,
        }

    # Path B: Physics-based ML workload estimation
    params = max(0.1, float(model_params_b if model_params_b is not None else 7.0))
    # 1B params * bpp bytes = bpp * 1e9 / 1024^3 ~= bpp * 0.9313 GiB
    weights_gib = params * bpp * 0.9313

    if wtype == "training":
        # Full pretraining / SFT: FP32 master weights + gradients + AdamW states (12-16 bytes/param) + activations
        opt_factor = 14.0 if opt == "adamw" else (8.0 if "8bit" in opt else 6.0)
        opt_grads_gib = params * opt_factor * 0.9313
        act_kv_gib = params * 0.35 * bs * (s_len / 2048.0)
        overhead_gib = max(2.5, (weights_gib + opt_grads_gib) * 0.08)
        # 6 * N * tokens_per_sec proxy -> target TFLOPS scales strongly with params & batch
        calc_tflops = max(120.0, params * 45.0 * (1.0 + 0.15 * math.log2(bs + 1)))
        bw_intensity = "compute_bound"
    elif wtype == "finetuning_lora":
        # Frozen base weights + ~2% trainable LoRA adapters + activations (with gradient checkpointing)
        opt_grads_gib = params * 0.65 * 0.9313
        act_kv_gib = params * 0.22 * bs * (s_len / 2048.0)
        overhead_gib = max(2.0, weights_gib * 0.12)
        calc_tflops = max(80.0, params * 18.0 * (1.0 + 0.1 * math.log2(bs + 1)))
        bw_intensity = "balanced"
    elif wtype == "embedding":
        opt_grads_gib = 0.0
        act_kv_gib = max(0.8, params * 0.18 * bs * (s_len / 512.0))
        overhead_gib = max(1.0, weights_gib * 0.12)
        calc_tflops = max(35.0, params * 12.0 * (1.0 + 0.1 * bs))
        bw_intensity = "balanced"
    elif wtype == "batch_vision":
        opt_grads_gib = 0.0
        act_kv_gib = max(2.0, 0.75 * bs * (s_len / 1024.0))
        overhead_gib = max(1.5, weights_gib * 0.15)
        calc_tflops = max(90.0, params * 24.0 + bs * 8.0)
        bw_intensity = "compute_bound"
    else:  # inference
        opt_grads_gib = 0.0
        # KV cache scales with params^0.75 * seq_len * concurrency * precision
        kv_bytes = 0.00018 * (params**0.75) * s_len * conc * max(1.0, bpp / 2.0)
        act_kv_gib = max(1.2, kv_bytes)
        overhead_gib = max(1.5, (weights_gib + act_kv_gib) * 0.12)
        calc_tflops = max(45.0, params * 11.0 * (1.0 + 0.2 * math.log2(conc + 1)))
        bw_intensity = "memory_bound"

    total_vram = weights_gib + opt_grads_gib + act_kv_gib + overhead_gib
    if required_vram_gib is not None:
        total_vram = max(total_vram, float(required_vram_gib))
    req_tf = float(required_tflops) if required_tflops is not None else calc_tflops

    # Determine GPU count: fit within 74 GiB usable on 80GB class GPUs by default (or 1 if <=130GB and H200 exists)
    if gpus is not None and int(gpus) >= 1:
        req_gpus = int(gpus)
    elif total_vram <= 74.0:
        req_gpus = 1
    elif total_vram <= 132.0 and wtype in {"inference", "finetuning_lora"}:
        # Can fit on 1x GB10-122GB / H200-141GB / B200-180GB OR 2x 80GB; let matcher evaluate per SKU!
        req_gpus = 1
    else:
        raw_n = math.ceil(total_vram / 70.0)
        # Round up to power of 2 for tensor/FSDP parallelism (2, 4, 8, ...)
        req_gpus = 1
        while req_gpus < raw_n:
            req_gpus *= 2

    nvlink_needed = (
        bool(require_nvlink)
        if require_nvlink is not None
        else (req_gpus >= 2 and wtype in {"training", "finetuning_lora", "inference"})
    )
    mig_eligible = bool(allow_mig and req_gpus == 1 and total_vram <= 36.0 and not nvlink_needed)
    mig_hint = _pick_mig_profile(total_vram) if mig_eligible else None
    if required_storage_gib is not None:
        est_storage_gib = max(0.0, float(required_storage_gib))
    elif wtype == "training":
        est_storage_gib = max(20.0, weights_gib * 4.5 + 30.0)
    elif wtype == "finetuning_lora":
        est_storage_gib = max(15.0, weights_gib * 2.2 + 15.0)
    else:
        est_storage_gib = max(10.0, weights_gib * 1.4 + 5.0)

    return {
        "mode": "workload_physics",
        "workload_type": wtype,
        "precision": prec,
        "model_params_b": round(params, 2),
        "batch_size": bs,
        "seq_len": s_len,
        "kv_cache_concurrency": conc,
        "vram_breakdown_gib": {
            "weights_gib": round(weights_gib, 2),
            "activations_or_kv_gib": round(act_kv_gib, 2),
            "optimizer_and_grads_gib": round(opt_grads_gib, 2),
            "runtime_overhead_gib": round(overhead_gib, 2),
        },
        "required_vram_gib": round(total_vram, 2),
        "required_tflops": round(req_tf, 1),
        "required_storage_gib": round(est_storage_gib, 1),
        "required_cpu_cores": float(required_cpu_cores) if required_cpu_cores is not None else None,
        "required_ram_gib": float(required_ram_gib) if required_ram_gib is not None else None,
        "bandwidth_intensity": bw_intensity,
        "recommended_gpus": req_gpus,
        "require_nvlink": nvlink_needed,
        "mig_eligible": mig_eligible,
        "mig_profile_hint": mig_hint,
    }


def _pick_mig_profile(req_vram_gib: float) -> str | None:
    for sl in MIG_SLICE_PROFILES:
        if float(sl["vram_gib"]) >= req_vram_gib:
            return str(sl["profile"])
    return None


def _link_affinity_score(code: str) -> float:
    """Convert an nvidia-smi topo -m pairwise link code into a 0..100 scheduler affinity score."""
    c = str(code or "").upper().strip()
    if c.startswith("NV"):
        try:
            lanes = int(c[2:]) if len(c) > 2 else 4
        except ValueError:
            lanes = 4
        return 100.0 if lanes >= 12 else 95.0
    if c == "PIX":
        return 86.0
    if c == "PXB":
        return 78.0
    if c == "PHB":
        return 74.0
    if c == "NODE":
        return 70.0
    if c == "SYS":
        return 54.0
    return 72.0


def _select_topology_optimal_gang(
    sku_gpus: list[dict[str, Any]],
    needed: int,
    topo_matrix: list[list[str]] | None,
) -> tuple[list[dict[str, Any]], float, str]:
    """Select the highest-affinity subset of `needed` free GPUs using the real topo_matrix / DRA PCIe tree."""
    if needed <= 1 or len(sku_gpus) <= 1:
        chosen = sku_gpus[:needed]
        return chosen, 94.0, "SINGLE_GPU"

    # Cap combinatorial search cleanly for very large nodes
    pool = sku_gpus[: min(len(sku_gpus), 16)]

    def _pair_code(a: dict[str, Any], b: dict[str, Any]) -> str:
        ia, ib = int(a["gpu_index"]), int(b["gpu_index"])
        if topo_matrix and ia < len(topo_matrix) and ib < len(topo_matrix[ia]):
            return str(topo_matrix[ia][ib]).upper()
        if a.get("pcie_root") and a.get("pcie_root") == b.get("pcie_root"):
            return "PIX"
        if a.get("numa_node") is not None and a.get("numa_node") == b.get("numa_node"):
            return "PHB"
        if float(a.get("nvlink_gbps", 0.0)) > 0 and float(b.get("nvlink_gbps", 0.0)) > 0:
            return "NV18" if float(a.get("nvlink_gbps", 0.0)) >= 800 else "NV4"
        return "PXB"

    best_combo: list[dict[str, Any]] = pool[:needed]
    best_key: tuple[float, float, float] = (-1.0, -1.0, -999.0)
    best_min_code = "PXB"

    for combo in itertools.combinations(pool, needed):
        pair_scores: list[tuple[float, str]] = []
        for i in range(len(combo)):
            for j in range(i + 1, len(combo)):
                code = _pair_code(combo[i], combo[j])
                pair_scores.append((_link_affinity_score(code), code))
        min_sc, min_code = min(pair_scores, key=lambda x: x[0])
        avg_sc = sum(x[0] for x in pair_scores) / max(1, len(pair_scores))
        avg_temp = sum(float(g.get("temp_c", 0.0)) for g in combo) / needed
        # Bottleneck link governs AllReduce collective speed, tie-break by average link & cooler temp
        cand_key = (round(min_sc, 2), round(avg_sc, 2), -round(avg_temp, 2))
        if cand_key > best_key:
            best_key = cand_key
            best_combo = list(combo)
            best_min_code = min_code

    return best_combo, round(0.65 * best_key[0] + 0.35 * best_key[1], 1), best_min_code


def _score_candidate(
    *,
    profile: dict[str, Any],
    total_vram_gib: float,
    eff_tflops: float,
    eff_hbm_gbps: float,
    has_nvlink: bool,
    same_node: bool,
    avg_temp_c: float,
    hourly_cost_uc: float,
    is_mig: bool,
    objective: str,
    topology_affinity_score: float | None = None,
    inter_node_rdma: bool = False,
    inter_node_gbps: float = 0.0,
    gpu_count: int = 1,
    fp8_emulated: bool = False,
    rightsize_score: float | None = None,
) -> tuple[float, dict[str, float]]:
    weights = _OBJECTIVE_WEIGHTS.get(objective, _OBJECTIVE_WEIGHTS["apex_throughput_flow"])
    req_vram = max(1.0, float(profile["required_vram_gib"]))
    req_tf = max(10.0, float(profile["required_tflops"]))
    bw_int = str(profile.get("bandwidth_intensity", "balanced"))
    need_nvlink = bool(profile.get("require_nvlink", False))

    # 1. VRAM Best-Fit: ideal headroom is 1.10x .. 1.35x required VRAM; penalize huge overprovisioning (waste)
    ratio = total_vram_gib / req_vram
    if ratio < 1.0:
        vram_score = 0.0
    elif 1.05 <= ratio <= 1.45:
        vram_score = 100.0
    elif ratio < 1.05:
        vram_score = 86.0  # tight fit, slightly higher OOM risk
    else:
        # Gradual decay for over-allocation (e.g., putting 8GB job on 141GB H200 -> waste!)
        vram_score = max(18.0, 100.0 - (ratio - 1.45) * 14.0)
    if is_mig and profile.get("mig_eligible"):
        vram_score = min(100.0, vram_score + 6.0)

    # 2. Compute & Memory Bandwidth Fit
    tf_ratio = eff_tflops / req_tf
    tf_score = (
        min(100.0, 55.0 + 45.0 * min(1.5, tf_ratio) / 1.5)
        if tf_ratio >= 0.7
        else max(25.0, tf_ratio * 75.0)
    )
    hbm_score = min(100.0, (eff_hbm_gbps / 3350.0) * 100.0)
    if bw_int == "memory_bound":
        compute_bw_score = 0.45 * tf_score + 0.55 * hbm_score
    elif bw_int == "compute_bound":
        compute_bw_score = 0.75 * tf_score + 0.25 * hbm_score
    else:
        compute_bw_score = 0.60 * tf_score + 0.40 * hbm_score

    # 3. Topology Score driven by REAL observed topo_matrix / DRA PCIe+NUMA / RDMA fabric
    if same_node and topology_affinity_score is not None:
        topo_score = float(topology_affinity_score)
        if need_nvlink and not has_nvlink:
            topo_score = min(topo_score, 62.0)
    elif same_node and has_nvlink:
        topo_score = 100.0
    elif same_node and not need_nvlink:
        topo_score = 88.0
    elif same_node and need_nvlink:
        topo_score = 52.0
    else:
        # Multi-node placement: reward real RDMA / InfiniBand; realistically penalize 1 GbE LAN!
        if inter_node_rdma and inter_node_gbps >= 400.0:
            topo_score = 84.0 if not need_nvlink else 74.0
        elif inter_node_rdma and inter_node_gbps >= 100.0:
            topo_score = 76.0 if not need_nvlink else 64.0
        elif inter_node_gbps >= 100.0:
            topo_score = 58.0 if not need_nvlink else 46.0
        elif inter_node_gbps >= 10.0:
            topo_score = 44.0 if not need_nvlink else 32.0
        else:
            # 1 GbE LAN or unprobed link: strong bottleneck for cross-node AllReduce
            topo_score = 28.0 if not need_nvlink else 18.0

    # 4. Health & Thermal Headroom (cooler GPUs score higher)
    if avg_temp_c <= 0.0:
        health_score = 92.0  # telemetry unknown/idle
    elif avg_temp_c <= 55.0:
        health_score = 100.0
    elif avg_temp_c <= 70.0:
        health_score = 90.0 - (avg_temp_c - 55.0) * 1.0
    else:
        health_score = max(40.0, 75.0 - (avg_temp_c - 70.0) * 2.5)

    # 5. Cost Efficiency (microcredits/hr relative to a 4500 uC/hr flagship baseline)
    cost_score = max(10.0, min(100.0, 100.0 - (hourly_cost_uc / 65.0)))

    breakdown = {
        "vram_fit": round(vram_score, 1),
        "compute_bw": round(compute_bw_score, 1),
        "topology": round(topo_score, 1),
        "health_thermal": round(health_score, 1),
        "cost_efficiency": round(cost_score, 1),
    }
    if rightsize_score is not None:
        breakdown["rightsize_efficiency"] = round(float(rightsize_score), 1)
    elif "rightsize_efficiency" in weights:
        breakdown["rightsize_efficiency"] = 70.0
    total = sum(breakdown[k] * weights[k] for k in weights)
    if (
        gpu_count == 1
        and not is_mig
        and objective in {"apex_throughput_flow", "min_fragmentation", "min_cost"}
    ):
        total = min(100.0, total + 5.0)
    if fp8_emulated:
        total = max(5.0, total - 28.0)
    return round(total, 2), breakdown


class SmartGpuAllocatorManager:
    """Live cluster-aware best-fit GPU matcher & atomic allocator."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    @staticmethod
    def _norm_cid(cluster_id: str | None) -> str:
        raw = str(cluster_id or "").strip()
        if raw in {"", "in-cluster", "in-cluster-local", "kube-gpu-cloud"}:
            return "in-cluster-local"
        return raw

    def _active_claimed_slots(
        self, tenant_id: str, cluster_id: str | None
    ) -> dict[tuple[str, int], dict[str, Any]]:
        """Authoritative map of (node, gpu_index) -> Active AllocationRecord from persisted store."""
        norm_cid = self._norm_cid(cluster_id)
        claimed: dict[tuple[str, int], dict[str, Any]] = {}
        for rec in self._store.list(_NS_SMART_ALLOCATIONS, tenant_id=tenant_id):
            if str(rec.get("status", "")).lower() != "active":
                continue
            if self._norm_cid(rec.get("cluster_id")) != norm_cid:
                continue
            for p in list(rec.get("placements") or []):
                n_name = str(p.get("node") or rec.get("node") or "")
                if n_name:
                    claimed[(n_name, int(p.get("gpu_index", 0)))] = rec
        return claimed

    def _active_reserved_storage_by_node(
        self, tenant_id: str, cluster_id: str | None
    ) -> dict[str, float]:
        """Authoritative map of node -> sum(required_storage_gib) across Active allocations (v4.29.0)."""
        norm_cid = self._norm_cid(cluster_id)
        reserved: dict[str, float] = {}
        for rec in self._store.list(_NS_SMART_ALLOCATIONS, tenant_id=tenant_id):
            if str(rec.get("status", "")).lower() != "active":
                continue
            if self._norm_cid(rec.get("cluster_id")) != norm_cid:
                continue
            raw_st = rec.get("required_storage_gib")
            if raw_st is None:
                wp = rec.get("workload_profile")
                raw_st = wp.get("required_storage_gib") if isinstance(wp, dict) else 0.0
            st = float(raw_st or 0.0)
            if st <= 0.0:
                continue
            n_name = str(rec.get("node") or "")
            if n_name:
                reserved[n_name] = round(reserved.get(n_name, 0.0) + st, 2)
        return reserved

    def match(
        self,
        *,
        tenant_id: str,
        cluster_monitor_manager=None,
        workload_type: str = "inference",
        model_params_b: float | None = None,
        precision: str = "bf16",
        batch_size: int = 1,
        seq_len: int = 4096,
        kv_cache_concurrency: int = 4,
        optimizer: str = "adamw",
        required_vram_gib: float | None = None,
        required_tflops: float | None = None,
        required_storage_gib: float | None = None,
        required_cpu_cores: float | None = None,
        required_ram_gib: float | None = None,
        gpus: int | None = None,
        require_nvlink: bool | None = None,
        allow_mig: bool = True,
        objective: str = "apex_throughput_flow",
        preferred_sku: str | None = None,
        allowed_skus: list[str] | None = None,
        max_gpus_per_job: int | None = None,
        estimated_minutes: float | None = None,
        expected_sm_util_pct: float | None = None,
        max_acceptable_slowdown_pct: float = 25.0,
        fleet_available_skus: list[str] | None = None,
        cluster_id: str | None = None,
        cluster_registry_manager=None,
        override_nodes: list[dict[str, Any]] | None = None,
        allowed_nodes: set[str] | None = None,
    ) -> dict[str, Any]:
        raw_obj = str(objective or "apex_throughput_flow").strip().lower()
        obj = _OBJECTIVE_ALIASES.get(raw_obj, raw_obj)
        if obj not in _OBJECTIVE_WEIGHTS:
            raise ValueError(
                f"objective must be one of: {', '.join(sorted(_OBJECTIVE_WEIGHTS.keys()))}"
            )

        norm_cid = self._norm_cid(cluster_id)

        profile = estimate_workload_requirements(
            workload_type=workload_type,
            model_params_b=model_params_b,
            precision=precision,
            batch_size=batch_size,
            seq_len=seq_len,
            kv_cache_concurrency=kv_cache_concurrency,
            optimizer=optimizer,
            required_vram_gib=required_vram_gib,
            required_tflops=required_tflops,
            required_storage_gib=required_storage_gib,
            required_cpu_cores=required_cpu_cores,
            required_ram_gib=required_ram_gib,
            gpus=gpus,
            require_nvlink=require_nvlink,
            allow_mig=allow_mig,
        )

        # Read per-cluster live/ingested nodes from ClusterMonitorManager or remote ClusterRegistry
        cluster_unreachable = False
        if override_nodes is not None:
            raw_nodes = list(override_nodes)
            inventory_source = "simulation_override"
        elif cluster_monitor_manager is not None:
            raw_state = cluster_monitor_manager.get_raw_state(tenant_id, cluster_id=norm_cid)
            raw_nodes = list(raw_state.get("nodes") or [])
            inventory_source = (
                "live_cluster_monitor"
                if norm_cid == "in-cluster-local"
                else f"cluster_snapshot:{norm_cid}"
            )
            if (
                not raw_nodes
                and norm_cid != "in-cluster-local"
                and cluster_registry_manager is not None
                and hasattr(cluster_registry_manager, "poll_remote_cluster_topology")
            ):
                remote_topo = cluster_registry_manager.poll_remote_cluster_topology(
                    tenant_id, norm_cid
                )
                if remote_topo.get("unreachable"):
                    cluster_unreachable = True
                    inventory_source = f"remote_unreachable:{norm_cid}"
                else:
                    raw_nodes = list(remote_topo.get("nodes") or [])
                    inventory_source = f"remote_k8s_live:{norm_cid}"
        else:
            raw_nodes = []
            inventory_source = "empty"

        # Overlay authoritative persisted Active allocations (GPUs + ephemeral storage!) so concurrent calls NEVER double-book!
        claimed_slots = (
            {} if override_nodes is not None else self._active_claimed_slots(tenant_id, norm_cid)
        )
        reserved_storage = (
            {}
            if override_nodes is not None
            else self._active_reserved_storage_by_node(tenant_id, norm_cid)
        )
        if claimed_slots or reserved_storage:
            merged_nodes: list[dict[str, Any]] = []
            for raw_n in raw_nodes:
                n_copy = dict(raw_n)
                n_name = str(n_copy.get("node", ""))
                res_st = float(reserved_storage.get(n_name, 0.0))
                if res_st > 0.0:
                    if n_copy.get("storage_schedulable_gib") is not None:
                        n_copy["storage_schedulable_gib"] = round(
                            max(0.0, float(n_copy["storage_schedulable_gib"]) - res_st), 2
                        )
                    if n_copy.get("storage_available_gib") is not None:
                        n_copy["storage_available_gib"] = round(
                            max(0.0, float(n_copy["storage_available_gib"]) - res_st), 2
                        )
                g_copies: list[dict[str, Any]] = []
                for idx, raw_g in enumerate(list(n_copy.get("gpus") or [])):
                    g_copy = dict(raw_g)
                    g_idx = int(g_copy.get("gpu_index", idx))
                    slot_rec = claimed_slots.get((n_name, g_idx))
                    if slot_rec is not None:
                        g_copy["allocated"] = True
                        g_copy["pod_name"] = g_copy.get("pod_name") or str(
                            slot_rec.get("pod_name") or ""
                        )
                        g_copy["owner"] = g_copy.get("owner") or str(slot_rec.get("owner") or "")
                    g_copies.append(g_copy)
                n_copy["gpus"] = g_copies
                merged_nodes.append(n_copy)
            raw_nodes = merged_nodes

        if allowed_nodes is not None:
            raw_nodes = [n for n in raw_nodes if str(n.get("node", "")) in allowed_nodes]

        req_vram = float(profile["required_vram_gib"])
        req_gpus = int(profile["recommended_gpus"])
        req_storage = float(profile.get("required_storage_gib") or 0.0)
        req_cpu = profile.get("required_cpu_cores")
        req_ram = profile.get("required_ram_gib")
        explicit_gpus = gpus is not None
        pref_sku_up = preferred_sku.strip().upper() if preferred_sku else ""
        allowed_skus_up = [s.strip().upper() for s in (allowed_skus or []) if str(s).strip()]

        # Duration & utilization parameters for Amdahl's Law Right-Sizing (v4.19.0)
        eff_est_minutes = (
            float(estimated_minutes)
            if estimated_minutes is not None
            else float(DEFAULT_ESTIMATED_MINUTES.get(profile["workload_type"], 45.0))
        )
        eff_sm_util_pct = (
            float(expected_sm_util_pct)
            if expected_sm_util_pct is not None
            else float(DEFAULT_EXPECTED_SM_UTIL_PCT.get(profile["workload_type"], 50.0))
        )
        wf_profile_key = infer_workload_profile_key(profile["workload_type"], profile["precision"])
        profile["estimated_minutes"] = round(eff_est_minutes, 1)
        profile["expected_sm_util_pct"] = round(eff_sm_util_pct, 1)
        profile["max_acceptable_slowdown_pct"] = round(float(max_acceptable_slowdown_pct), 1)
        local_cluster_skus = sorted(
            {
                str(g.get("gpu_sku"))
                for n in raw_nodes
                if bool(n.get("ready", True)) and not bool(n.get("cordoned", False))
                for g in list(n.get("gpus") or [])
                if not bool(g.get("allocated", False)) and g.get("gpu_sku")
            }
        )
        rightsize_sku_pool = sorted(set(list(fleet_available_skus or []) + local_cluster_skus))

        rejected: list[dict[str, Any]] = []
        candidates: list[dict[str, Any]] = []
        free_gpus_flat: list[dict[str, Any]] = []

        for node in raw_nodes:
            node_name = str(node.get("node", "unknown"))
            if not bool(node.get("ready", True)):
                rejected.append({"node": node_name, "gpu_index": None, "reason": "node_not_ready"})
                continue
            if bool(node.get("cordoned", False)):
                rejected.append({"node": node_name, "gpu_index": None, "reason": "node_cordoned"})
                continue
            if bool(node.get("quarantined", False)):
                rejected.append(
                    {"node": node_name, "gpu_index": None, "reason": "node_quarantined"}
                )
                continue
            # Storage, CPU & RAM host capacity checks (v4.6.0)
            has_storage_telemetry = (
                float(node.get("storage_total_gib", 0.0) or 0.0) > 0.0
                or float(node.get("storage_available_gib", 0.0) or 0.0) > 0.0
                or bool(node.get("disks"))
                or bool(node.get("disk_pressure"))
            )
            node_sched_storage = float(
                node.get(
                    "storage_schedulable_gib",
                    node.get("storage_available_gib", 0.0) or 0.0,
                )
                or 0.0
            )
            if has_storage_telemetry and req_storage > 0.0 and node_sched_storage < req_storage:
                rejected.append(
                    {
                        "node": node_name,
                        "gpu_index": None,
                        "reason": f"insufficient_storage(need={req_storage}GiB,schedulable_avail={node_sched_storage}GiB,disk_pressure={bool(node.get('disk_pressure', False))})",
                    }
                )
                continue
            node_cpu = float(node.get("cpu_cores", 0.0) or 0.0)
            if req_cpu is not None and node_cpu > 0.0 and node_cpu < float(req_cpu):
                rejected.append(
                    {
                        "node": node_name,
                        "gpu_index": None,
                        "reason": f"insufficient_cpu(need={req_cpu}c,node={node_cpu}c)",
                    }
                )
                continue
            node_ram = float(node.get("memory_gib", 0.0) or 0.0)
            if req_ram is not None and node_ram > 0.0 and node_ram < float(req_ram):
                rejected.append(
                    {
                        "node": node_name,
                        "gpu_index": None,
                        "reason": f"insufficient_ram(need={req_ram}GiB,node={node_ram}GiB)",
                    }
                )
                continue

            healthy_free_on_node: list[dict[str, Any]] = []
            for idx, g in enumerate(list(node.get("gpus") or [])):
                g_idx = int(g.get("gpu_index", idx))
                g_sku = str(g.get("gpu_sku", "NVIDIA-H100-80GB"))
                temp_c = float(g.get("temp_c", 0.0))
                xids = g.get("xid_errors") or []
                ecc = int(g.get("ecc_dbe", 0))
                health = str(g.get("health_state", "IdleFree"))
                allocated = bool(g.get("allocated", False))

                if allocated:
                    rejected.append(
                        {
                            "node": node_name,
                            "gpu_index": g_idx,
                            "gpu_sku": g_sku,
                            "reason": "already_allocated",
                        }
                    )
                    continue
                if xids or ecc > 0 or health == "CriticalFault" or temp_c >= 85.0:
                    rejected.append(
                        {
                            "node": node_name,
                            "gpu_index": g_idx,
                            "gpu_sku": g_sku,
                            "reason": f"unhealthy_gpu(health={health},temp={temp_c}C,xids={len(xids)},ecc={ecc})",
                        }
                    )
                    continue
                if allowed_skus_up and not any(
                    a == g_sku.upper() or a in g_sku.upper() for a in allowed_skus_up
                ):
                    rejected.append(
                        {
                            "node": node_name,
                            "gpu_index": g_idx,
                            "gpu_sku": g_sku,
                            "reason": "guardrail_sku_disallowed",
                        }
                    )
                    continue
                if pref_sku_up and pref_sku_up not in g_sku.upper():
                    rejected.append(
                        {
                            "node": node_name,
                            "gpu_index": g_idx,
                            "gpu_sku": g_sku,
                            "reason": "sku_filter_mismatch",
                        }
                    )
                    continue

                spec = resolve_gpu_spec(g_sku, vram_override_gib=g.get("vram_total_gib"))
                nvlink_gbps = float(g.get("nvlink_gbps", 0.0)) or float(spec["nvlink_gbps"])
                node_ic = node.get("interconnect") or {}
                entry = {
                    "node": node_name,
                    "gpu_index": g_idx,
                    "gpu_sku": g_sku,
                    "spec": spec,
                    "vram_gib": float(spec["vram_gib"]),
                    "temp_c": temp_c,
                    "nvlink_gbps": nvlink_gbps,
                    "pcie_root": str(g.get("pcie_root") or ""),
                    "numa_node": g.get("numa_node"),
                    "addressing_mode": str(g.get("addressing_mode") or ""),
                    "rdma_enabled": bool(node_ic.get("rdma_enabled", False)),
                    "link_speed_gbps": float(node_ic.get("link_speed_gbps", 0.0) or 0.0),
                    "interconnect_protocol": str(node_ic.get("protocol") or "Ethernet (Unprobed)"),
                }
                healthy_free_on_node.append(entry)
                free_gpus_flat.append(entry)

            if not healthy_free_on_node:
                continue

            # Resolve this node's canonical intra-node topology matrix (observed nvidia-smi topo -m or DRA PCIe/NUMA)
            node_topo_matrix = node.get("observed_topo_matrix") or (
                node.get("intra_topology") or {}
            ).get("topo_matrix")
            node_topo_src = (
                "nvidia_smi_topo"
                if node.get("observed_topo_matrix")
                else str(
                    (node.get("intra_topology") or {}).get("discovery_source")
                    or (
                        "k8s_dra_pcie_numa"
                        if any(
                            x.get("pcie_root") or x.get("numa_node") is not None
                            for x in healthy_free_on_node
                        )
                        else "sku_heuristic"
                    )
                )
            )
            node_ic_meta = node.get("interconnect") or {}

            # Group free GPUs on this node by SKU for homogeneous single/multi-GPU candidates
            by_sku: dict[str, list[dict[str, Any]]] = {}
            for item in healthy_free_on_node:
                by_sku.setdefault(str(item["gpu_sku"]), []).append(item)

            for sku_name, sku_gpus in by_sku.items():
                # Sort by descending VRAM (handling heterogeneous full+MIG nodes like blackwell!), then coolest first
                sku_gpus.sort(
                    key=lambda x: (-float(x["vram_gib"]), float(x["temp_c"]), int(x["gpu_index"]))
                )
                spec = sku_gpus[0]["spec"]
                per_gpu_vram = float(sku_gpus[0]["vram_gib"])
                wants_fp8 = profile["precision"] in {"fp8", "int8", "int4", "awq", "gptq"}
                raw_fp8_tf = float(spec.get("fp8_tflops", 0.0))
                fp8_emulated = bool(wants_fp8 and raw_fp8_tf <= 0.0)
                per_gpu_tf = (
                    float(spec["fp16_tflops"]) * 0.45
                    if fp8_emulated
                    else (raw_fp8_tf if wants_fp8 else float(spec["fp16_tflops"]))
                )
                per_gpu_hbm = float(spec["hbm_gbps"])
                hourly_uc = float(spec["hourly_microcredits"])

                # Candidate 1: Single-GPU MIG slice (prevents wasting full 80GB H100/A100 on small workloads!)
                if (
                    allow_mig
                    and profile["mig_eligible"]
                    and not explicit_gpus
                    and bool(spec.get("mig_supported", False))
                    and per_gpu_vram >= 40.0
                ):
                    mig_prof = _pick_mig_profile(req_vram)
                    if mig_prof is not None:
                        sl = next(s for s in MIG_SLICE_PROFILES if s["profile"] == mig_prof)
                        chosen = sku_gpus[0]
                        slice_cost = round(hourly_uc * float(sl["cost_fraction"]), 1)
                        rs_mig = compute_rightsize_efficiency(
                            workload_profile=wf_profile_key,
                            target_gpu_sku=sku_name,
                            estimated_minutes=eff_est_minutes,
                            expected_sm_util_pct=eff_sm_util_pct,
                            available_skus=rightsize_sku_pool,
                            max_acceptable_slowdown_pct=max_acceptable_slowdown_pct,
                            target_is_mig=True,
                        )
                        apex_mig = compute_apex_throughput_flow_score(
                            workload_profile=wf_profile_key,
                            target_gpu_sku=sku_name,
                            estimated_minutes=eff_est_minutes,
                            expected_sm_util_pct=eff_sm_util_pct,
                            available_skus=rightsize_sku_pool,
                            gpus=1,
                            nvlink_enabled=False,
                            target_is_mig=True,
                        )
                        rs_mig["apex_score_100"] = apex_mig["allocator_score_100"]
                        rs_mig["lossless_downshift"] = apex_mig["lossless_downshift"]
                        score, breakdown = _score_candidate(
                            profile=profile,
                            total_vram_gib=float(sl["vram_gib"]),
                            eff_tflops=per_gpu_tf * float(sl["compute_fraction"]),
                            eff_hbm_gbps=per_gpu_hbm * float(sl["compute_fraction"]),
                            has_nvlink=False,
                            same_node=True,
                            avg_temp_c=float(chosen["temp_c"]),
                            hourly_cost_uc=slice_cost,
                            is_mig=True,
                            objective=obj,
                            gpu_count=1,
                            fp8_emulated=fp8_emulated,
                            rightsize_score=float(
                                apex_mig["allocator_score_100"]
                                if obj == "apex_throughput_flow"
                                else rs_mig["rightsize_score"]
                            ),
                        )
                        candidates.append(
                            _build_candidate_dict(
                                node=node_name,
                                gpus=[chosen],
                                gpu_sku=sku_name,
                                allocation_mode="mig_slice",
                                mig_profile=mig_prof,
                                total_vram_gib=float(sl["vram_gib"]),
                                effective_tflops=round(
                                    per_gpu_tf * float(sl["compute_fraction"]), 1
                                ),
                                effective_hbm_gbps=round(
                                    per_gpu_hbm * float(sl["compute_fraction"]), 1
                                ),
                                nvlink_enabled=False,
                                estimated_hourly_microcredits=int(round(slice_cost)),
                                score=score,
                                score_breakdown=breakdown,
                                profile=profile,
                                rightsize_analysis=rs_mig,
                            )
                        )

                # Candidate 2: Same-node GPU(s) — accurate cumulative VRAM sum (handles heterogeneous full + MIG GPUs!)
                min_cnt = max(1, int(gpus or 1)) if explicit_gpus else 1
                cum_vram = 0.0
                needed_on_sku = 0
                for idx_s, g_item in enumerate(sku_gpus, start=1):
                    cum_vram += float(g_item["vram_gib"])
                    if idx_s >= min_cnt and cum_vram >= req_vram:
                        needed_on_sku = idx_s
                        break
                if needed_on_sku == 0:
                    est_need = max(
                        min_cnt, int(math.ceil(req_vram / max(1.0, per_gpu_vram * 0.94)))
                    )
                    rejected.append(
                        {
                            "node": node_name,
                            "gpu_index": None,
                            "gpu_sku": sku_name,
                            "reason": f"insufficient_same_node_vram_or_gpus(need={est_need},free={len(sku_gpus)},free_vram={round(cum_vram, 1)}GiB,req_vram={req_vram}GiB)",
                        }
                    )
                    continue
                if max_gpus_per_job is not None and needed_on_sku > int(max_gpus_per_job):
                    rejected.append(
                        {
                            "node": node_name,
                            "gpu_index": None,
                            "gpu_sku": sku_name,
                            "reason": f"guardrail_max_gpus_per_job(need={needed_on_sku},limit={max_gpus_per_job})",
                        }
                    )
                    continue
                if needed_on_sku <= len(sku_gpus):
                    # When node has heterogeneous VRAM (e.g. full 95.6G + MIG 23.6G), restrict topology pool to GPUs that satisfy VRAM
                    eligible_pool = sku_gpus
                    if len({round(float(x["vram_gib"]), 1) for x in sku_gpus}) > 1:
                        if needed_on_sku == 1:
                            fit_singles = [x for x in sku_gpus if float(x["vram_gib"]) >= req_vram]
                            if fit_singles:
                                fit_singles.sort(
                                    key=lambda x: (
                                        float(x["vram_gib"]),
                                        float(x["temp_c"]),
                                        int(x["gpu_index"]),
                                    )
                                )
                                eligible_pool = [fit_singles[0]]
                        else:
                            eligible_pool = sku_gpus[:needed_on_sku]
                    chosen_list, gang_topo_score, gang_min_link = _select_topology_optimal_gang(
                        eligible_pool, needed_on_sku, node_topo_matrix
                    )
                    gang_has_nvlink = gang_min_link.startswith("NV") if needed_on_sku > 1 else True
                    tot_vram = sum(float(x["vram_gib"]) for x in chosen_list)
                    if tot_vram >= req_vram:
                        avg_t = sum(float(x["temp_c"]) for x in chosen_list) / needed_on_sku
                        tot_cost = hourly_uc * needed_on_sku
                        chosen_is_mig = (
                            needed_on_sku == 1
                            and float(chosen_list[0]["vram_gib"]) < float(spec["vram_gib"]) * 0.65
                        )
                        rs_full = compute_rightsize_efficiency(
                            workload_profile=wf_profile_key,
                            target_gpu_sku=sku_name,
                            estimated_minutes=eff_est_minutes,
                            expected_sm_util_pct=eff_sm_util_pct,
                            available_skus=rightsize_sku_pool,
                            max_acceptable_slowdown_pct=max_acceptable_slowdown_pct,
                            target_is_mig=chosen_is_mig,
                        )
                        apex_full = compute_apex_throughput_flow_score(
                            workload_profile=wf_profile_key,
                            target_gpu_sku=sku_name,
                            estimated_minutes=eff_est_minutes,
                            expected_sm_util_pct=eff_sm_util_pct,
                            available_skus=rightsize_sku_pool,
                            gpus=needed_on_sku,
                            nvlink_enabled=bool(gang_has_nvlink and needed_on_sku > 1),
                            target_is_mig=chosen_is_mig,
                        )
                        rs_full["apex_score_100"] = apex_full["allocator_score_100"]
                        rs_full["lossless_downshift"] = apex_full["lossless_downshift"]
                        score, breakdown = _score_candidate(
                            profile=profile,
                            total_vram_gib=tot_vram,
                            eff_tflops=per_gpu_tf * needed_on_sku,
                            eff_hbm_gbps=per_gpu_hbm * needed_on_sku,
                            has_nvlink=gang_has_nvlink,
                            same_node=True,
                            avg_temp_c=avg_t,
                            hourly_cost_uc=tot_cost,
                            is_mig=False,
                            objective=obj,
                            topology_affinity_score=gang_topo_score,
                            gpu_count=needed_on_sku,
                            fp8_emulated=fp8_emulated,
                            rightsize_score=float(
                                apex_full["allocator_score_100"]
                                if obj == "apex_throughput_flow"
                                else rs_full["rightsize_score"]
                            ),
                        )
                        candidates.append(
                            _build_candidate_dict(
                                node=node_name,
                                gpus=chosen_list,
                                gpu_sku=sku_name,
                                allocation_mode="full_gpu"
                                if needed_on_sku == 1
                                else "same_node_gang",
                                mig_profile="",
                                total_vram_gib=round(tot_vram, 2),
                                effective_tflops=round(per_gpu_tf * needed_on_sku, 1),
                                effective_hbm_gbps=round(per_gpu_hbm * needed_on_sku, 1),
                                nvlink_enabled=bool(gang_has_nvlink and needed_on_sku > 1),
                                estimated_hourly_microcredits=int(round(tot_cost)),
                                score=score,
                                score_breakdown=breakdown,
                                profile=profile,
                                topology_evidence={
                                    "intra_link_code": gang_min_link,
                                    "discovery_source": node_topo_src,
                                    "interconnect_protocol": str(
                                        node_ic_meta.get("protocol") or "Ethernet (Unprobed)"
                                    ),
                                    "link_speed_gbps": float(
                                        node_ic_meta.get("link_speed_gbps", 0.0) or 0.0
                                    ),
                                    "rdma_enabled": bool(node_ic_meta.get("rdma_enabled", False)),
                                    "network_observed": bool(node_ic_meta.get("observed", False)),
                                    "required_storage_gib": req_storage,
                                    "node_schedulable_storage_gib": round(node_sched_storage, 1)
                                    if has_storage_telemetry
                                    else None,
                                    "disk_pressure": bool(node.get("disk_pressure", False)),
                                    "pcie_roots": sorted(
                                        {
                                            str(x.get("pcie_root"))
                                            for x in chosen_list
                                            if x.get("pcie_root")
                                        }
                                    ),
                                    "numa_nodes": sorted(
                                        {
                                            int(x["numa_node"])
                                            for x in chosen_list
                                            if x.get("numa_node") is not None
                                        }
                                    ),
                                    "fp8_emulated": fp8_emulated,
                                },
                                rightsize_analysis=rs_full,
                            )
                        )

        # Fallback: Multi-node gang across homogeneous SKU if no single node could satisfy VRAM/GPU count
        if not candidates and len(free_gpus_flat) >= 2:
            by_sku_all: dict[str, list[dict[str, Any]]] = {}
            for item in free_gpus_flat:
                by_sku_all.setdefault(str(item["gpu_sku"]), []).append(item)
            for sku_name, items in by_sku_all.items():
                spec = items[0]["spec"]
                per_gpu_vram = float(spec["vram_gib"])
                needed = max(
                    int(gpus or 1) if explicit_gpus else req_gpus,
                    int(math.ceil(req_vram / max(1.0, per_gpu_vram * 0.94))),
                )
                if max_gpus_per_job is not None and needed > int(max_gpus_per_job):
                    continue
                if needed <= len(items):
                    # Prefer RDMA-enabled & highest-speed inter-node fabrics first!
                    chosen_list = sorted(
                        items,
                        key=lambda x: (
                            0 if x.get("rdma_enabled") else 1,
                            -float(x.get("link_speed_gbps", 0.0)),
                            str(x["node"]),
                            float(x["temp_c"]),
                        ),
                    )[:needed]
                    tot_vram = per_gpu_vram * needed
                    per_gpu_tf = float(spec["fp16_tflops"])
                    per_gpu_hbm = float(spec["hbm_gbps"])
                    tot_cost = float(spec["hourly_microcredits"]) * needed
                    avg_t = sum(float(x["temp_c"]) for x in chosen_list) / needed
                    all_rdma = all(bool(x.get("rdma_enabled")) for x in chosen_list)
                    min_link_gbps = min(float(x.get("link_speed_gbps", 10.0)) for x in chosen_list)
                    score, breakdown = _score_candidate(
                        profile=profile,
                        total_vram_gib=tot_vram,
                        eff_tflops=per_gpu_tf * needed,
                        eff_hbm_gbps=per_gpu_hbm * needed,
                        has_nvlink=False,
                        same_node=False,
                        avg_temp_c=avg_t,
                        hourly_cost_uc=tot_cost,
                        is_mig=False,
                        objective=obj,
                        inter_node_rdma=all_rdma,
                        inter_node_gbps=min_link_gbps,
                    )
                    nodes_used = sorted({str(x["node"]) for x in chosen_list})
                    candidates.append(
                        _build_candidate_dict(
                            node=",".join(nodes_used),
                            gpus=chosen_list,
                            gpu_sku=sku_name,
                            allocation_mode="multi_node_gang",
                            mig_profile="",
                            total_vram_gib=round(tot_vram, 2),
                            effective_tflops=round(per_gpu_tf * needed, 1),
                            effective_hbm_gbps=round(per_gpu_hbm * needed, 1),
                            nvlink_enabled=False,
                            estimated_hourly_microcredits=int(round(tot_cost)),
                            score=score,
                            score_breakdown=breakdown,
                            profile=profile,
                            topology_evidence={
                                "intra_link_code": "RDMA_FABRIC" if all_rdma else "ETH_FABRIC",
                                "discovery_source": "inter_node_fabric",
                                "interconnect_protocol": str(
                                    chosen_list[0].get("interconnect_protocol") or "Ethernet"
                                ),
                                "link_speed_gbps": min_link_gbps,
                                "rdma_enabled": all_rdma,
                                "nodes_spanned": nodes_used,
                            },
                        )
                    )

        candidates.sort(
            key=lambda c: (
                -float(c["score"]),
                int(c["estimated_hourly_microcredits"]),
                str(c["node"]),
            )
        )
        best = candidates[0] if candidates else None
        if best is not None:
            profile["recommended_gpus"] = max(
                int(profile.get("recommended_gpus", 1)), int(best["gpu_count"])
            )

        if best is not None:
            mode_label = (
                f"MIG {best['mig_profile']}"
                if best["mig_profile"]
                else f"{best['gpu_count']}x {best['gpu_sku']}"
            )
            raw_rs = best.get("rightsize_analysis")
            rs_info: dict[str, Any] = raw_rs if isinstance(raw_rs, dict) else {}
            rs_note_ko = (
                f" ({rs_info['reason_ko']})"
                if obj == "apex_throughput_flow" and rs_info.get("reason_ko")
                else ""
            )
            rs_note_en = (
                f" ({rs_info['reason_en']})"
                if obj == "apex_throughput_flow" and rs_info.get("reason_en")
                else ""
            )
            exp_ko = (
                f"요청 작업({profile['workload_type']}, 필요 VRAM {req_vram} GiB / 연산 {profile['required_tflops']} TFLOPS)에 "
                f"가장 적합한 자원으로 노드 '{best['node']}'의 {mode_label} (GPU {best['gpu_indices']}, 점수 {best['score']}/100, "
                f"시간당 {best['estimated_hourly_microcredits']} µC)을 선정했습니다.{rs_note_ko}"
            )
            exp_en = (
                f"Selected {mode_label} on node '{best['node']}' (GPUs {best['gpu_indices']}, score {best['score']}/100, "
                f"{best['estimated_hourly_microcredits']} uC/hr) as the optimal fit for {profile['workload_type']} "
                f"requiring {req_vram} GiB VRAM and {profile['required_tflops']} TFLOPS.{rs_note_en}"
            )
        else:
            exp_ko = (
                f"현재 클러스터에서 필요 VRAM {req_vram} GiB ({req_gpus} GPU)을 충족하는 가용/정상 GPU가 없습니다 "
                f"(제외된 후보 {len(rejected)}건)."
            )
            exp_en = (
                f"No healthy free GPU candidate satisfies {req_vram} GiB VRAM ({req_gpus} GPU) "
                f"in current cluster inventory ({len(rejected)} candidate(s) rejected)."
            )

        return {
            "matched": best is not None,
            "cluster_id": norm_cid,
            "cluster_unreachable": cluster_unreachable,
            "objective": obj,
            "inventory_source": inventory_source,
            "workload_profile": profile,
            "best_match": best,
            "alternatives": candidates[1:5],
            "total_candidates_evaluated": len(candidates),
            "rejected_candidates": rejected[:30],
            "explanation_ko": exp_ko,
            "explanation_en": exp_en,
        }

    def _claim_and_persist_locked(
        self,
        *,
        tenant_id: str,
        owner: str,
        cluster_id: str,
        result: dict[str, Any],
        cluster_monitor_manager=None,
        quick_run_manager=None,
        metrics_registry=None,
        workload_name: str = "smart-gpu-job",
        team: str = "",
        auto_submit: bool = False,
        command: list[str] | None = None,
        override_nodes=None,
        pre_claim_validator=None,
    ) -> dict[str, Any]:
        best = result.get("best_match")
        if best is None:
            return {
                "allocated": False,
                "reason": "NoEligibleGpuFound",
                **result,
            }

        if pre_claim_validator is not None:
            viol = pre_claim_validator(best, cluster_id)
            if viol is not None:
                return {
                    "allocated": False,
                    "error": viol,
                    "status_code_override": int(viol.get("status_code", 403)),
                }

        # Belt-and-suspenders atomic double-booking guard against persisted Active allocations
        target_pairs = {
            (str(item["node"]), int(item["gpu_index"]))
            for item in list(best.get("placements") or [])
        }
        if override_nodes is None:
            existing_slots = self._active_claimed_slots(tenant_id, cluster_id)
            conflicts = [pair for pair in target_pairs if pair in existing_slots]
            if conflicts:
                return {
                    "allocated": False,
                    "reason": "GpuSlotAlreadyClaimed",
                    "conflicts": [{"node": n, "gpu_index": i} for n, i in conflicts],
                    **result,
                }

        alloc_id = f"alloc_{uuid4().hex[:12]}"
        pod_name = f"{workload_name.strip().lower().replace(' ', '-')[:28]}-{alloc_id[-6:]}"
        now_iso = datetime.now(UTC).isoformat()

        claimed_live = False
        if cluster_monitor_manager is not None and override_nodes is None:
            state = cluster_monitor_manager.get_raw_state(tenant_id, cluster_id=cluster_id)
            nodes = list(state.get("nodes") or [])
            for n in nodes:
                n_name = str(n.get("node", ""))
                for g in list(n.get("gpus") or []):
                    if (n_name, int(g.get("gpu_index", 0))) in target_pairs:
                        g["allocated"] = True
                        g["pod_name"] = pod_name
                        g["team"] = team.strip() or "default"
                        g["owner"] = owner
                        g["idle_minutes"] = 0.0
                        g["sm_util_pct"] = max(float(g.get("sm_util_pct", 0.0)), 15.0)
                        g["vram_used_gib"] = min(
                            float(g.get("vram_total_gib", 80.0)),
                            round(
                                float(result["workload_profile"]["required_vram_gib"])
                                / max(1, len(target_pairs)),
                                2,
                            ),
                        )
                        if best.get("mig_profile"):
                            g["mig_profile"] = str(best["mig_profile"])
                        claimed_live = True
            if claimed_live:
                cluster_monitor_manager.ingest_snapshot(
                    tenant_id=tenant_id,
                    cluster_id=cluster_id,
                    nodes=nodes,
                    events=list(state.get("events") or []),
                    pending_queue_depth=int(state.get("pending_queue_depth", 0)),
                    data_source=str(state.get("data_source") or "telemetry_live"),
                    metrics_registry=metrics_registry,
                )

        submitted_run = None
        if auto_submit and quick_run_manager is not None:
            submitted_run = quick_run_manager.submit_quick_run(
                tenant_id=tenant_id,
                owner=owner,
                command=list(command or ["python", "train.py"]),
                gpus=int(best["gpu_count"]),
                gpu_sku=str(best["gpu_sku"]),
                name=workload_name.strip() or pod_name,
            )

        rec: dict[str, Any] = {
            "id": alloc_id,
            "tenant_id": tenant_id,
            "cluster_id": cluster_id,
            "owner": owner,
            "team": team.strip() or "default",
            "workload_name": workload_name.strip() or pod_name,
            "pod_name": pod_name,
            "status": "Active",
            "claimed_live_inventory": claimed_live,
            "objective": result["objective"],
            "node": best["node"],
            "gpu_indices": best["gpu_indices"],
            "placements": best["placements"],
            "gpu_sku": best["gpu_sku"],
            "gpu_count": best["gpu_count"],
            "allocation_mode": best["allocation_mode"],
            "mig_profile": best["mig_profile"],
            "total_vram_gib": best["total_vram_gib"],
            "required_storage_gib": round(
                float((result.get("workload_profile") or {}).get("required_storage_gib") or 0.0), 2
            ),
            "score": best["score"],
            "score_breakdown": best["score_breakdown"],
            "estimated_hourly_microcredits": best["estimated_hourly_microcredits"],
            "workload_profile": result["workload_profile"],
            "k8s_affinity_patch": best["k8s_affinity_patch"],
            "cli_command": best["cli_command"],
            "submitted_run": submitted_run,
            "explanation_ko": result["explanation_ko"],
            "explanation_en": result["explanation_en"],
            "created_at": now_iso,
            "released_at": None,
        }
        self._store.put(_NS_SMART_ALLOCATIONS, alloc_id, rec, tenant_id=tenant_id)
        if metrics_registry is not None and hasattr(metrics_registry, "inc_smart_allocations"):
            metrics_registry.inc_smart_allocations()
        return {
            "allocated": True,
            "cluster_id": cluster_id,
            "allocation": rec,
            "alternatives": result.get("alternatives") or [],
        }

    def allocate(
        self,
        *,
        tenant_id: str,
        owner: str,
        cluster_monitor_manager=None,
        cluster_registry_manager=None,
        quick_run_manager=None,
        metrics_registry=None,
        workload_name: str = "smart-gpu-job",
        team: str = "",
        auto_submit: bool = False,
        command: list[str] | None = None,
        cluster_id: str | None = None,
        pre_claim_validator=None,
        **match_kwargs: Any,
    ) -> dict[str, Any]:
        """Atomically match, claim live GPU(s) in ClusterMonitorManager, and persist AllocationRecord."""
        norm_cid = self._norm_cid(cluster_id)
        with self._lock:
            result = self.match(
                tenant_id=tenant_id,
                cluster_monitor_manager=cluster_monitor_manager,
                cluster_registry_manager=cluster_registry_manager,
                cluster_id=norm_cid,
                **match_kwargs,
            )
            return self._claim_and_persist_locked(
                tenant_id=tenant_id,
                owner=owner,
                cluster_id=norm_cid,
                result=result,
                cluster_monitor_manager=cluster_monitor_manager,
                quick_run_manager=quick_run_manager,
                metrics_registry=metrics_registry,
                workload_name=workload_name,
                team=team,
                auto_submit=auto_submit,
                command=command,
                override_nodes=match_kwargs.get("override_nodes"),
                pre_claim_validator=pre_claim_validator,
            )

    def allocate_across_clusters(
        self,
        *,
        tenant_id: str,
        owner: str,
        candidate_clusters: list[dict[str, Any]],
        cluster_monitor_manager=None,
        cluster_registry_manager=None,
        quick_run_manager=None,
        metrics_registry=None,
        workload_name: str = "smart-gpu-job",
        team: str = "",
        auto_submit: bool = False,
        command: list[str] | None = None,
        dry_run: bool = False,
        pre_claim_validator=None,
        **match_kwargs: Any,
    ) -> dict[str, Any]:
        """Atomically evaluate all permitted healthy clusters and claim the global Best-Fit GPU(s)."""
        with self._lock:
            evaluated: list[dict[str, Any]] = []
            rejected_clusters: list[dict[str, Any]] = []
            best_tuple: tuple[float, str, dict[str, Any]] | None = None
            all_rejected_candidates: list[dict[str, Any]] = []

            # Pre-collect global free SKU envelope across all eligible healthy clusters for cross-cluster Right-Sizing
            fleet_skus_union: set[str] = set(match_kwargs.get("fleet_available_skus") or [])
            if cluster_monitor_manager is not None and match_kwargs.get("override_nodes") is None:
                for c_info in candidate_clusters:
                    cid_pre = str(c_info.get("id") or "in-cluster-local")
                    if str(c_info.get("status") or "Connected") == "Unreachable":
                        continue
                    claimed_pre = self._active_claimed_slots(tenant_id, cid_pre)
                    st_pre = cluster_monitor_manager.get_raw_state(tenant_id, cluster_id=cid_pre)
                    for n_pre in list(st_pre.get("nodes") or []):
                        if not bool(n_pre.get("ready", True)) or bool(n_pre.get("cordoned", False)):
                            continue
                        nn_pre = str(n_pre.get("node", ""))
                        for idx_p, g_pre in enumerate(list(n_pre.get("gpus") or [])):
                            gi_pre = int(g_pre.get("gpu_index", idx_p))
                            if (
                                not bool(g_pre.get("allocated", False))
                                and (nn_pre, gi_pre) not in claimed_pre
                            ):
                                if g_pre.get("gpu_sku"):
                                    fleet_skus_union.add(str(g_pre["gpu_sku"]))
            match_kwargs_with_fleet = {
                **match_kwargs,
                "fleet_available_skus": sorted(fleet_skus_union),
            }

            for c_info in candidate_clusters:
                cid = str(c_info.get("id") or "in-cluster-local")
                c_status = str(c_info.get("status") or "Connected")
                if c_status == "Unreachable":
                    rejected_clusters.append(
                        {
                            "cluster_id": cid,
                            "name": c_info.get("name", cid),
                            "reason": "cluster_unreachable",
                        }
                    )
                    continue
                res = self.match(
                    tenant_id=tenant_id,
                    cluster_monitor_manager=cluster_monitor_manager,
                    cluster_registry_manager=cluster_registry_manager,
                    cluster_id=cid,
                    **match_kwargs_with_fleet,
                )
                if res.get("cluster_unreachable"):
                    rejected_clusters.append(
                        {
                            "cluster_id": cid,
                            "name": c_info.get("name", cid),
                            "reason": "cluster_unreachable",
                        }
                    )
                    continue
                for r in res.get("rejected_candidates") or []:
                    all_rejected_candidates.append({**r, "cluster_id": cid})
                bm = res.get("best_match")
                evaluated.append(
                    {
                        "cluster_id": cid,
                        "name": c_info.get("name", cid),
                        "matched": bm is not None,
                        "score": float(bm["score"]) if bm is not None else 0.0,
                        "node": bm.get("node") if bm is not None else None,
                        "gpu_sku": bm.get("gpu_sku") if bm is not None else None,
                    }
                )
                if bm is not None:
                    sc = float(bm["score"])
                    if best_tuple is None or sc > best_tuple[0]:
                        best_tuple = (sc, cid, res)

            if best_tuple is None:
                return {
                    "allocated": False,
                    "matched": False,
                    "reason": "NoEligibleGpuFound",
                    "evaluated_clusters": evaluated,
                    "rejected_clusters": rejected_clusters,
                    "rejected_candidates": all_rejected_candidates[:40],
                    "explanation_ko": "허용된 모든 정상 클러스터에서 조건을 만족하는 가용 GPU를 찾지 못했습니다.",
                    "explanation_en": "No eligible free GPU found across any permitted healthy cluster.",
                }

            _, win_cid, win_res = best_tuple
            failover_used = len(rejected_clusters) > 0
            if dry_run:
                return {
                    **win_res,
                    "cluster_id": win_cid,
                    "failover_used": failover_used,
                    "evaluated_clusters": evaluated,
                    "rejected_clusters": rejected_clusters,
                }
            out = self._claim_and_persist_locked(
                tenant_id=tenant_id,
                owner=owner,
                cluster_id=win_cid,
                result=win_res,
                cluster_monitor_manager=cluster_monitor_manager,
                quick_run_manager=quick_run_manager,
                metrics_registry=metrics_registry,
                workload_name=workload_name,
                team=team,
                auto_submit=auto_submit,
                command=command,
                override_nodes=match_kwargs.get("override_nodes"),
                pre_claim_validator=pre_claim_validator,
            )
            out["failover_used"] = failover_used
            out["evaluated_clusters"] = evaluated
            out["rejected_clusters"] = rejected_clusters
            return out

    def release(
        self,
        *,
        tenant_id: str,
        allocation_id: str,
        cluster_monitor_manager=None,
        metrics_registry=None,
    ) -> dict[str, Any]:
        """Release a previously claimed GPU allocation and return GPU(s) to live free pool."""
        with self._lock:
            rec = self._store.get(_NS_SMART_ALLOCATIONS, allocation_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                raise KeyError(f"Allocation '{allocation_id}' not found")
            if rec.get("status") == "Released":
                return rec

            alloc_cid = str(rec.get("cluster_id") or "in-cluster-local")
            placements = list(rec.get("placements") or [])
            # Persist Released status FIRST so ingest_snapshot() does not re-overlay this released allocation!
            rec["status"] = "Released"
            rec["released_at"] = datetime.now(UTC).isoformat()
            rec["freed_live_gpus"] = len(placements)
            self._store.put(_NS_SMART_ALLOCATIONS, allocation_id, rec, tenant_id=tenant_id)

            freed_live = 0
            if cluster_monitor_manager is not None:
                state = cluster_monitor_manager.get_raw_state(tenant_id, cluster_id=alloc_cid)
                nodes = list(state.get("nodes") or [])
                target_pairs = {(str(item["node"]), int(item["gpu_index"])) for item in placements}
                pod_name = str(rec.get("pod_name", ""))
                for n in nodes:
                    n_name = str(n.get("node", ""))
                    for g in list(n.get("gpus") or []):
                        if (n_name, int(g.get("gpu_index", 0))) in target_pairs and (
                            not pod_name or not g.get("pod_name") or g.get("pod_name") == pod_name
                        ):
                            g["allocated"] = False
                            g["pod_name"] = ""
                            g["team"] = ""
                            g["owner"] = ""
                            g["sm_util_pct"] = 0.0
                            g["vram_used_gib"] = 0.0
                            g["mig_profile"] = ""
                            freed_live += 1
                if freed_live > 0:
                    cluster_monitor_manager.ingest_snapshot(
                        tenant_id=tenant_id,
                        cluster_id=alloc_cid,
                        nodes=nodes,
                        events=list(state.get("events") or []),
                        pending_queue_depth=int(state.get("pending_queue_depth", 0)),
                        data_source=str(state.get("data_source") or "telemetry_live"),
                        metrics_registry=metrics_registry,
                    )

            rec["freed_live_gpus"] = max(freed_live, len(placements))
            self._store.put(_NS_SMART_ALLOCATIONS, allocation_id, rec, tenant_id=tenant_id)
            return rec

    def list_allocations(
        self,
        tenant_id: str,
        *,
        status: str | None = None,
        cluster_id: str | None = None,
    ) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_SMART_ALLOCATIONS, tenant_id=tenant_id)
        if status:
            st = status.strip().lower()
            rows = [r for r in rows if str(r.get("status", "")).lower() == st]
        if cluster_id and cluster_id.strip() not in {"", "all", "*"}:
            norm = (
                "in-cluster-local"
                if cluster_id.strip() in {"in-cluster", "in-cluster-local", "kube-gpu-cloud"}
                else cluster_id.strip()
            )
            rows = [r for r in rows if str(r.get("cluster_id") or "in-cluster-local") == norm]
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows


def _build_candidate_dict(
    *,
    node: str,
    gpus: list[dict[str, Any]],
    gpu_sku: str,
    allocation_mode: str,
    mig_profile: str,
    total_vram_gib: float,
    effective_tflops: float,
    effective_hbm_gbps: float,
    nvlink_enabled: bool,
    estimated_hourly_microcredits: int,
    score: float,
    score_breakdown: dict[str, float],
    profile: dict[str, Any],
    topology_evidence: dict[str, Any] | None = None,
    rightsize_analysis: dict[str, Any] | None = None,
) -> dict[str, Any]:
    placements = [{"node": str(g["node"]), "gpu_index": int(g["gpu_index"])} for g in gpus]
    gpu_indices = [int(g["gpu_index"]) for g in gpus]
    resource_key = f"nvidia.com/mig-{mig_profile}" if mig_profile else "nvidia.com/gpu"
    resource_qty = 1 if mig_profile else len(gpus)
    k8s_affinity = {
        "nodeSelector": {"kubernetes.io/hostname": str(gpus[0]["node"])} if "," not in node else {},
        "resources": {"limits": {resource_key: resource_qty}},
        "annotations": {
            "gpu-platform.io/allocator-mode": allocation_mode,
            "gpu-platform.io/selected-gpu-indices": ",".join(str(i) for i in gpu_indices),
            "gpu-platform.io/estimated-vram-gib": str(profile["required_vram_gib"]),
        },
    }
    cli_cmd = (
        f"gpuctl allocate --workload-type {profile['workload_type']} "
        f"--vram {profile['required_vram_gib']} --gpus {len(gpus)} --sku {gpu_sku}"
    )
    return {
        "node": node,
        "gpu_indices": gpu_indices,
        "placements": placements,
        "gpu_count": len(gpus),
        "gpu_sku": gpu_sku,
        "allocation_mode": allocation_mode,
        "mig_profile": mig_profile,
        "total_vram_gib": total_vram_gib,
        "effective_tflops": effective_tflops,
        "effective_hbm_gbps": effective_hbm_gbps,
        "nvlink_enabled": nvlink_enabled,
        "estimated_hourly_microcredits": estimated_hourly_microcredits,
        "score": score,
        "score_breakdown": score_breakdown,
        "topology_evidence": topology_evidence or {},
        "rightsize_analysis": rightsize_analysis or {},
        "k8s_affinity_patch": k8s_affinity,
        "cli_command": cli_cmd,
    }


def register_smart_gpu_allocator_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    state_store: PlatformStateStore | None = None,
    metrics_registry=None,
) -> SmartGpuAllocatorManager:
    mgr = SmartGpuAllocatorManager(state_store=state_store)
    app.state.smart_gpu_allocator_manager = mgr

    def _parse_match_kwargs(body: dict[str, Any]) -> dict[str, Any]:
        return {
            "workload_type": str(body.get("workload_type", "inference")),
            "model_params_b": float(body["model_params_b"])
            if body.get("model_params_b") is not None
            else None,
            "precision": str(body.get("precision", "bf16")),
            "batch_size": int(body.get("batch_size", 1)),
            "seq_len": int(body.get("seq_len", 4096)),
            "kv_cache_concurrency": int(body.get("kv_cache_concurrency", 4)),
            "optimizer": str(body.get("optimizer", "adamw")),
            "required_vram_gib": float(body["required_vram_gib"])
            if body.get("required_vram_gib") is not None
            else None,
            "required_tflops": float(body["required_tflops"])
            if body.get("required_tflops") is not None
            else None,
            "required_storage_gib": float(body["required_storage_gib"])
            if body.get("required_storage_gib") is not None
            else None,
            "required_cpu_cores": float(body["required_cpu_cores"])
            if body.get("required_cpu_cores") is not None
            else None,
            "required_ram_gib": float(body["required_ram_gib"])
            if body.get("required_ram_gib") is not None
            else None,
            "gpus": (
                int(body["gpus"])
                if body.get("gpus") is not None
                else (int(body["required_gpus"]) if body.get("required_gpus") is not None else None)
            ),
            "require_nvlink": bool(body["require_nvlink"])
            if body.get("require_nvlink") is not None
            else None,
            "allow_mig": bool(body.get("allow_mig", True)),
            "objective": str(body.get("objective", "apex_throughput_flow")),
            "estimated_minutes": float(body["estimated_minutes"])
            if body.get("estimated_minutes") is not None
            else None,
            "expected_sm_util_pct": float(body["expected_sm_util_pct"])
            if body.get("expected_sm_util_pct") is not None
            else None,
            "max_acceptable_slowdown_pct": float(body.get("max_acceptable_slowdown_pct", 25.0)),
            "preferred_sku": str(body.get("preferred_sku") or body.get("preferred_gpu_sku") or "")
            or None,
            "override_nodes": body.get("override_nodes"),
        }

    def _resolve_allowed_nodes_by_tags(
        tid: str, cid: str | None, raw_tags: Any
    ) -> tuple[list[str], set[str] | None]:
        if not raw_tags:
            return [], None
        ngm = getattr(app.state, "node_governance_manager", None)
        if ngm is None:
            return [], None
        from gpu_platform.application.node_governance_and_logs import normalize_node_tags

        req_tags = normalize_node_tags(raw_tags)
        if not req_tags:
            return [], None
        matched = ngm.matching_nodes_for_tags(
            tid, req_tags, cluster_id=cid if (cid and cid.lower() != "auto") else None
        )
        return req_tags, matched

    def _default_cluster_id(tid: str) -> str:
        reg = getattr(app.state, "cluster_registry", None)
        if reg is not None and hasattr(reg, "get_default_cluster"):
            d = reg.get_default_cluster(tid)
            if d and d.get("id"):
                return str(d["id"])
        return "in-cluster-local"

    def _collect_eligible_clusters(
        tid: str, owner: str, action: str = "submit"
    ) -> list[dict[str, Any]]:
        """Enumerate ONLY Admin-registered + non-empty ingested clusters where caller passes multi-cluster RBAC."""
        cm = getattr(app.state, "cluster_monitor_manager", None)
        reg = getattr(app.state, "cluster_registry", None)
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        by_id: dict[str, dict[str, Any]] = {}
        if reg is not None and hasattr(reg, "list_clusters"):
            for c in reg.list_clusters(tid):
                cid = str(c.get("id") or "")
                if not cid:
                    continue
                by_id[cid] = {
                    "id": cid,
                    "name": str(c.get("name") or cid),
                    "status": str(c.get("status") or "Connected"),
                }
        has_registered = len(by_id) > 0
        if cm is not None and hasattr(cm, "list_ingested_cluster_ids"):
            for cid in cm.list_ingested_cluster_ids(tid):
                if cid == "in-cluster-local" and has_registered:
                    continue
                if cid:
                    by_id.setdefault(cid, {"id": cid, "name": cid, "status": "Connected"})
        out: list[dict[str, Any]] = []
        for cid, info in by_id.items():
            if gr_mgr is not None and hasattr(gr_mgr, "check_cluster_access"):
                ok_c, _ = gr_mgr.check_cluster_access(
                    tenant_id=tid,
                    owner_id=owner,
                    cluster_id=cid,
                    action=action,
                    user_account_manager=getattr(app.state, "user_account_manager", None),
                    team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
                )
                if not ok_c:
                    continue
            out.append(info)
        return out

    @app.post("/api/v1/allocator/match", include_in_schema=False)
    async def smart_allocator_match_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        """Dry-run workload physics estimation & live/multi-cluster best-fit GPU matching."""
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        body = await request.json()
        raw_cid = str(body.get("cluster_id") or "").strip()
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        eff_allowed_skus: list[str] | None = None
        eff_max_gpus_per_job: int | None = None
        if gr_mgr is not None:
            eff_gr = gr_mgr.resolve_effective(
                tenant_id=tid,
                owner_id=owner,
                user_account_manager=getattr(app.state, "user_account_manager", None),
                team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
            )
            if not eff_gr.get("is_admin") and eff_gr.get("guardrail"):
                skus_list = list(eff_gr["guardrail"].get("allowed_skus") or [])
                if skus_list:
                    eff_allowed_skus = skus_list
                if eff_gr["guardrail"].get("max_gpus_per_job") is not None:
                    eff_max_gpus_per_job = int(eff_gr["guardrail"]["max_gpus_per_job"])
        try:
            if raw_cid.lower() == "auto":
                eligible = _collect_eligible_clusters(tid, owner, action="read")
                if not eligible:
                    return JSONResponse(
                        {
                            "matched": False,
                            "error": {
                                "code": "ClusterAccessDenied",
                                "message": "No clusters permitted for your account.",
                            },
                        },
                        status_code=403,
                    )
                return mgr.allocate_across_clusters(
                    tenant_id=tid,
                    owner=owner,
                    candidate_clusters=eligible,
                    cluster_monitor_manager=getattr(app.state, "cluster_monitor_manager", None),
                    cluster_registry_manager=getattr(app.state, "cluster_registry", None),
                    allowed_skus=eff_allowed_skus,
                    max_gpus_per_job=eff_max_gpus_per_job,
                    dry_run=True,
                    **_parse_match_kwargs(body),
                )
            if raw_cid and gr_mgr is not None and hasattr(gr_mgr, "check_cluster_access"):
                ok_c, viol_c = gr_mgr.check_cluster_access(
                    tenant_id=tid,
                    owner_id=owner,
                    cluster_id=raw_cid,
                    action="read",
                    user_account_manager=getattr(app.state, "user_account_manager", None),
                    team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
                )
                if not ok_c and viol_c is not None:
                    return JSONResponse({"matched": False, "error": viol_c}, status_code=403)
            req_tags, tag_allowed_nodes = _resolve_allowed_nodes_by_tags(
                tid, raw_cid or _default_cluster_id(tid), body.get("required_node_tags")
            )
            if req_tags and tag_allowed_nodes is not None and not tag_allowed_nodes:
                return JSONResponse(
                    {
                        "matched": False,
                        "required_node_tags": req_tags,
                        "reason": f"No nodes match required_node_tags={req_tags}",
                        "candidates": [],
                    }
                )
            return mgr.match(
                tenant_id=tid,
                cluster_monitor_manager=getattr(app.state, "cluster_monitor_manager", None),
                cluster_registry_manager=getattr(app.state, "cluster_registry", None),
                cluster_id=raw_cid or _default_cluster_id(tid),
                allowed_skus=eff_allowed_skus,
                max_gpus_per_job=eff_max_gpus_per_job,
                allowed_nodes=tag_allowed_nodes,
                **_parse_match_kwargs(body),
            )
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.post("/api/v1/allocator/allocate", include_in_schema=False)
    async def smart_allocator_allocate_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        """Atomically match and claim the most suitable GPU(s) on the target or auto-selected cluster."""
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        body = await request.json()
        raw_cid = str(body.get("cluster_id") or "").strip()
        is_auto = raw_cid.lower() == "auto"
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        eff_allowed_skus: list[str] | None = None
        eff_max_gpus_per_job: int | None = None
        resolved_team = str(body.get("team") or body.get("team_id") or "").strip()
        if gr_mgr is not None:
            req_gpus = (
                body.get("gpus") if body.get("gpus") is not None else body.get("required_gpus")
            )
            pref_sku_val = (
                str(body.get("preferred_sku") or body.get("preferred_gpu_sku") or "") or None
            )
            ok_gr, viol = gr_mgr.check_action(
                tenant_id=tid,
                owner_id=owner,
                user_account_manager=getattr(app.state, "user_account_manager", None),
                team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
                smart_allocator_manager=mgr,
                scheduling_policy_engine=getattr(app.state, "scheduler_engine", None),
                gpus=int(req_gpus) if req_gpus is not None else 1,
                gpu_sku=pref_sku_val,
                duration_hours=float(body.get("duration_hours", 1.0)),
                cluster_id=None if is_auto else (raw_cid or _default_cluster_id(tid)),
                cluster_action="submit",
                estimated_microcredits=int(body.get("estimated_microcredits", 0)),
            )
            if not ok_gr and viol is not None:
                return JSONResponse(
                    {"allocated": False, "error": viol},
                    status_code=int(viol.get("status_code", 403)),
                )
            eff_gr = gr_mgr.resolve_effective(
                tenant_id=tid,
                owner_id=owner,
                user_account_manager=getattr(app.state, "user_account_manager", None),
                team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
            )
            if not resolved_team or resolved_team == "default":
                resolved_team = str(eff_gr.get("team_id") or "default")
            if not eff_gr.get("is_admin") and eff_gr.get("guardrail"):
                skus_list = list(eff_gr["guardrail"].get("allowed_skus") or [])
                if skus_list:
                    eff_allowed_skus = skus_list
                if eff_gr["guardrail"].get("max_gpus_per_job") is not None:
                    eff_max_gpus_per_job = int(eff_gr["guardrail"]["max_gpus_per_job"])

        req_tags, tag_allowed_nodes = _resolve_allowed_nodes_by_tags(
            tid,
            None if is_auto else (raw_cid or _default_cluster_id(tid)),
            body.get("required_node_tags"),
        )
        if req_tags and tag_allowed_nodes is not None and not tag_allowed_nodes:
            return JSONResponse(
                {
                    "allocated": False,
                    "error": {
                        "code": "NoNodesMatchTags",
                        "message": f"No nodes match required_node_tags={req_tags}",
                    },
                },
                status_code=409,
            )

        ngm = getattr(app.state, "node_governance_manager", None)
        raw_eq_alloc = (
            body.get("equipment_log") if isinstance(body.get("equipment_log"), dict) else None
        )
        eq_log_payload = (
            ngm.merge_with_user_defaults(
                tenant_id=tid,
                owner=owner,
                incoming=raw_eq_alloc,
                fallback_summary=str(body.get("workload_name") or "smart-gpu-job"),
            )
            if ngm is not None
            else raw_eq_alloc
        )
        matched_log_policy: dict[str, Any] = {}

        def _pre_claim_guardrail_check(
            best_cand: dict[str, Any], win_cid: str
        ) -> dict[str, Any] | None:
            if ngm is not None:
                cand_node = str(best_cand.get("node") or "")
                pol = ngm.resolve_required_log_policy(
                    tenant_id=tid,
                    cluster_id=win_cid,
                    node_name=cand_node,
                    required_node_tags=req_tags,
                )
                if pol is not None:
                    tpl = ngm.get_template(tid, str(pol.get("log_template_id") or "tpl-itube-v1"))
                    if tpl is not None:
                        if not eq_log_payload:
                            return ngm.build_missing_log_error(
                                pol, tpl, ["equipment_log is required before using this equipment"]
                            )
                        errs = ngm.validate_log_values(
                            template=tpl, values=eq_log_payload, stage="pre_start"
                        )
                        if errs:
                            return ngm.build_missing_log_error(pol, tpl, errs)
                        matched_log_policy["policy"] = pol
                        matched_log_policy["template"] = tpl
                        matched_log_policy["node_name"] = cand_node
                        matched_log_policy["cluster_id"] = win_cid
            if gr_mgr is None:
                return None
            dur_h = max(0.25, float(body.get("duration_hours", 1.0)))
            est_uc = int(
                body.get("estimated_microcredits")
                or round(float(best_cand.get("estimated_hourly_microcredits") or 0) * dur_h)
            )
            ok_post, viol_post = gr_mgr.check_action(
                tenant_id=tid,
                owner_id=owner,
                user_account_manager=getattr(app.state, "user_account_manager", None),
                team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
                smart_allocator_manager=mgr,
                scheduling_policy_engine=getattr(app.state, "scheduler_engine", None),
                gpus=int(best_cand.get("gpu_count") or 1),
                gpu_sku=str(best_cand.get("gpu_sku") or "") or None,
                duration_hours=dur_h,
                cluster_id=win_cid,
                cluster_action="submit",
                estimated_microcredits=est_uc,
            )
            return None if ok_post else viol_post

        try:
            if is_auto:
                eligible = _collect_eligible_clusters(tid, owner, action="submit")
                if not eligible:
                    return JSONResponse(
                        {
                            "allocated": False,
                            "error": {
                                "code": "ClusterAccessDenied",
                                "message": "No clusters allow workload submission for your account.",
                            },
                        },
                        status_code=403,
                    )
                out = mgr.allocate_across_clusters(
                    tenant_id=tid,
                    owner=owner,
                    candidate_clusters=eligible,
                    cluster_monitor_manager=getattr(app.state, "cluster_monitor_manager", None),
                    cluster_registry_manager=getattr(app.state, "cluster_registry", None),
                    quick_run_manager=getattr(app.state, "quick_run_manager", None),
                    metrics_registry=metrics_registry,
                    workload_name=str(body.get("workload_name", "smart-gpu-job")),
                    team=resolved_team or "default",
                    auto_submit=bool(body.get("auto_submit", False)),
                    command=body.get("command"),
                    allowed_skus=eff_allowed_skus,
                    max_gpus_per_job=eff_max_gpus_per_job,
                    allowed_nodes=tag_allowed_nodes,
                    pre_claim_validator=_pre_claim_guardrail_check,
                    **_parse_match_kwargs(body),
                )
            else:
                out = mgr.allocate(
                    tenant_id=tid,
                    owner=owner,
                    cluster_monitor_manager=getattr(app.state, "cluster_monitor_manager", None),
                    cluster_registry_manager=getattr(app.state, "cluster_registry", None),
                    quick_run_manager=getattr(app.state, "quick_run_manager", None),
                    metrics_registry=metrics_registry,
                    workload_name=str(body.get("workload_name", "smart-gpu-job")),
                    team=resolved_team or "default",
                    auto_submit=bool(body.get("auto_submit", False)),
                    command=body.get("command"),
                    cluster_id=raw_cid or _default_cluster_id(tid),
                    allowed_skus=eff_allowed_skus,
                    max_gpus_per_job=eff_max_gpus_per_job,
                    allowed_nodes=tag_allowed_nodes,
                    pre_claim_validator=_pre_claim_guardrail_check,
                    **_parse_match_kwargs(body),
                )
            if not out.get("allocated") and out.get("error") and out.get("status_code_override"):
                sc_ov = int(out.pop("status_code_override"))
                return JSONResponse(out, status_code=sc_ov)
            if (
                not out.get("allocated")
                and eff_allowed_skus
                and any(
                    r.get("reason") == "guardrail_sku_disallowed"
                    for r in (out.get("rejected_candidates") or [])
                )
            ):
                return JSONResponse(
                    {
                        "allocated": False,
                        "error": {
                            "code": "GuardrailViolation",
                            "status_code": 403,
                            "rule": "allowed_skus",
                            "allowed_skus": eff_allowed_skus,
                            "message": (
                                "Matching GPU SKU(s) are not permitted by your Guardrail "
                                f"(allowed: {', '.join(eff_allowed_skus)})."
                            ),
                        },
                        "rejected_candidates": out.get("rejected_candidates") or [],
                    },
                    status_code=403,
                )
            if out.get("allocated") and gr_mgr is not None:
                est_uc = int(
                    body.get("estimated_microcredits")
                    or ((out.get("allocation") or {}).get("estimated_hourly_microcredits") or 0)
                )
                if est_uc > 0:
                    gr_mgr.record_spend(
                        tenant_id=tid,
                        owner_id=owner,
                        amount_microcredits=est_uc,
                        user_account_manager=getattr(app.state, "user_account_manager", None),
                        team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
                    )
            if out.get("allocated") and ngm is not None and (matched_log_policy or eq_log_payload):
                alloc_doc = out.get("allocation") or {}
                tpl_id = str((matched_log_policy.get("template") or {}).get("id") or "") or str(
                    (eq_log_payload or {}).get("template_id") or "tpl-itube-v1"
                )
                elog = ngm.create_log(
                    tenant_id=tid,
                    owner=owner,
                    template_id=tpl_id,
                    values=eq_log_payload or {},
                    cluster_id=str(
                        matched_log_policy.get("cluster_id")
                        or alloc_doc.get("cluster_id")
                        or raw_cid
                        or "in-cluster-local"
                    ),
                    node_name=str(
                        matched_log_policy.get("node_name") or alloc_doc.get("node") or ""
                    ),
                    allocation_id=str(alloc_doc.get("id") or ""),
                    status="InProgress",
                    strict=bool(matched_log_policy),
                )
                out["equipment_log_id"] = elog["id"]
                out["equipment_log"] = elog
            status_code = 201 if out.get("allocated") else 409
            return JSONResponse(out, status_code=status_code)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    def _release_allocation_with_ownership(allocation_id: str, authorization: str | None):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        # Ownership check: only allocation owner or admin ('*' / 'ops:admin') may release
        existing = mgr._store.get(_NS_SMART_ALLOCATIONS, allocation_id)
        if existing is None or str(existing.get("tenant_id")) != tid:
            return JSONResponse(
                {
                    "error": {
                        "code": "NotFound",
                        "message": f"Allocation '{allocation_id}' not found",
                    }
                },
                status_code=404,
            )
        alloc_owner = str(existing.get("owner") or "")
        uname = owner[5:] if owner.startswith("user:") else owner
        owner_aliases = {owner, uname, f"user:{uname}"}
        is_priv_admin = False
        raw = (
            authorization[7:].strip()
            if authorization and authorization.startswith("Bearer ")
            else ""
        )
        ks = getattr(app.state, "api_key_store", None)
        if not raw.startswith("gp_sk_"):
            is_priv_admin = True
        elif ks is not None:
            krec = ks.verify(raw)
            if krec is not None and (
                "*" in (krec.scopes or []) or "ops:admin" in (krec.scopes or [])
            ):
                is_priv_admin = True
        if alloc_owner and alloc_owner not in owner_aliases and not is_priv_admin:
            return JSONResponse(
                {
                    "error": {
                        "code": "OwnershipViolation",
                        "message": "Only the allocation owner or a platform admin may release this GPU allocation.",
                    }
                },
                status_code=403,
            )
        try:
            rel = mgr.release(
                tenant_id=tid,
                allocation_id=allocation_id,
                cluster_monitor_manager=getattr(app.state, "cluster_monitor_manager", None),
                metrics_registry=metrics_registry,
            )
            ngm = getattr(app.state, "node_governance_manager", None)
            if ngm is not None and hasattr(ngm, "auto_finalize_by_ref"):
                rel["equipment_logs_finalized"] = ngm.auto_finalize_by_ref(
                    tenant_id=tid, allocation_id=allocation_id
                )
            return rel
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )

    @app.post("/api/v1/allocator/release/{allocation_id}", include_in_schema=False)
    def smart_allocator_release_route(
        allocation_id: str, authorization: str | None = Header(default=None)
    ):
        """Release a smart GPU allocation back to the live free pool."""
        return _release_allocation_with_ownership(allocation_id, authorization)

    @app.delete("/api/v1/allocator/allocations/{allocation_id}", include_in_schema=False)
    def smart_allocator_delete_route(
        allocation_id: str, authorization: str | None = Header(default=None)
    ):
        """RESTful alias to release a smart GPU allocation back to the live free pool."""
        return _release_allocation_with_ownership(allocation_id, authorization)

    @app.get("/api/v1/allocator/allocations", include_in_schema=False)
    def smart_allocator_list_route(
        status: str | None = None,
        cluster_id: str | None = None,
        authorization: str | None = Header(default=None),
    ):
        """List active and historical smart GPU allocations (optionally filtered by cluster_id)."""
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return {"items": mgr.list_allocations(tid, status=status, cluster_id=cluster_id)}

    return mgr
