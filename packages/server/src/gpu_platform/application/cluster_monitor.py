"""v3.4.0 Live Cluster Monitoring: Node/GPU Heatmap, K8s Live Poller, Idle-GPU Zombie Radar, Time-Series History & Alert Center."""

from __future__ import annotations

import asyncio
import base64
import ipaddress
import json
import math
import os
import ssl
import threading
import urllib.error
import urllib.request
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse, StreamingResponse

from gpu_platform.application.k8s_actuation import parse_dcgm_prometheus_text
from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_CLUSTER_STATE = "v3_4_cluster_monitor_state"
_NS_CLUSTER_HISTORY = "v3_4_cluster_monitor_history"
_NS_NODE_HISTORY = "v4_5_cluster_node_history"
_NS_NODE_PROBES = "v4_5_1_node_hardware_probes"
_NS_CLUSTER_ALERTS = "v3_4_cluster_monitor_alerts"

_SKU_HOURLY_MICROCREDITS: dict[str, int] = {
    "NVIDIA-B200-192GB": 5800,
    "NVIDIA-H200-141GB": 4200,
    "NVIDIA-H100-80GB": 3100,
    "NVIDIA-A100-80GB": 1850,
    "NVIDIA-L40S-48GB": 1150,
    "NVIDIA-GB10": 900,
    "NVIDIA-RTX-5090-32GB": 820,
    "NVIDIA-RTX-4090-24GB": 650,
    "NVIDIA-TITAN-RTX": 420,
}

# Canonical GPU compute & memory performance metadata (shared by Topology UI & SmartGpuAllocator)
GPU_PERF_CATALOG: dict[str, dict[str, Any]] = {
    "NVIDIA-B200-192GB": {
        "fp16_tflops": 2250.0,
        "fp8_tflops": 4500.0,
        "mem_bw_gbps": 8000.0,
        "nvlink_gbps": 1800.0,
        "tier": "flagship",
    },
    "NVIDIA-H200-141GB": {
        "fp16_tflops": 989.0,
        "fp8_tflops": 1979.0,
        "mem_bw_gbps": 4800.0,
        "nvlink_gbps": 900.0,
        "tier": "flagship",
    },
    "NVIDIA-H100-80GB": {
        "fp16_tflops": 989.0,
        "fp8_tflops": 1979.0,
        "mem_bw_gbps": 3350.0,
        "nvlink_gbps": 900.0,
        "tier": "flagship",
    },
    "NVIDIA-A100-80GB": {
        "fp16_tflops": 312.0,
        "fp8_tflops": 312.0,
        "mem_bw_gbps": 2039.0,
        "nvlink_gbps": 600.0,
        "tier": "datacenter",
    },
    "NVIDIA-A100-40GB": {
        "fp16_tflops": 312.0,
        "fp8_tflops": 312.0,
        "mem_bw_gbps": 1555.0,
        "nvlink_gbps": 600.0,
        "tier": "datacenter",
    },
    "NVIDIA-L40S-48GB": {
        "fp16_tflops": 362.0,
        "fp8_tflops": 733.0,
        "mem_bw_gbps": 864.0,
        "nvlink_gbps": 0.0,
        "tier": "midrange",
    },
    "NVIDIA-L4-24GB": {
        "fp16_tflops": 121.0,
        "fp8_tflops": 242.0,
        "mem_bw_gbps": 300.0,
        "nvlink_gbps": 0.0,
        "tier": "edge",
    },
    "NVIDIA-GB10": {
        "fp16_tflops": 250.0,
        "fp8_tflops": 500.0,
        "mem_bw_gbps": 273.0,
        "nvlink_gbps": 0.0,
        "tier": "blackwell_unified",
    },
    "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition": {
        "fp16_tflops": 504.0,
        "fp8_tflops": 1008.0,
        "mem_bw_gbps": 1792.0,
        "nvlink_gbps": 0.0,
        "tdp_w": 600.0,
        "tier": "datacenter_blackwell",
    },
    "Tesla-V100-SXM2-32GB": {
        "fp16_tflops": 125.0,
        "fp8_tflops": 0.0,
        "mem_bw_gbps": 900.0,
        "nvlink_gbps": 300.0,
        "tdp_w": 300.0,
        "tier": "datacenter_sxm",
    },
    "NVIDIA-RTX-5090-32GB": {
        "fp16_tflops": 419.0,
        "fp8_tflops": 838.0,
        "mem_bw_gbps": 1792.0,
        "nvlink_gbps": 0.0,
        "tier": "workstation",
    },
    "NVIDIA-RTX-4090-24GB": {
        "fp16_tflops": 165.0,
        "fp8_tflops": 330.0,
        "mem_bw_gbps": 1008.0,
        "nvlink_gbps": 0.0,
        "tier": "workstation",
    },
    "NVIDIA-TITAN-RTX": {
        "fp16_tflops": 130.0,
        "fp8_tflops": 130.0,
        "mem_bw_gbps": 672.0,
        "nvlink_gbps": 100.0,
        "tier": "workstation",
    },
}


def lookup_gpu_perf(sku: str) -> dict[str, Any]:
    """Resolve canonical compute/memory performance profile for any NVIDIA GPU SKU string."""
    if sku in GPU_PERF_CATALOG:
        return dict(GPU_PERF_CATALOG[sku])
    u = sku.upper().replace(" ", "-")
    for key, val in GPU_PERF_CATALOG.items():
        if key in u or u in key:
            return dict(val)
    if "GB10" in u:
        return dict(GPU_PERF_CATALOG["NVIDIA-GB10"])
    if "PRO-6000" in u or "RTX-6000-BLACKWELL" in u:
        return dict(GPU_PERF_CATALOG["NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition"])
    if "V100" in u and "SXM" in u:
        return dict(GPU_PERF_CATALOG["Tesla-V100-SXM2-32GB"])
    if "TITAN" in u:
        return dict(GPU_PERF_CATALOG["NVIDIA-TITAN-RTX"])
    if "B200" in u or "GB200" in u:
        return dict(GPU_PERF_CATALOG["NVIDIA-B200-192GB"])
    if "H200" in u:
        return dict(GPU_PERF_CATALOG["NVIDIA-H200-141GB"])
    if "H100" in u:
        return dict(GPU_PERF_CATALOG["NVIDIA-H100-80GB"])
    if "A100" in u:
        return dict(GPU_PERF_CATALOG["NVIDIA-A100-80GB"])
    if "L40" in u:
        return dict(GPU_PERF_CATALOG["NVIDIA-L40S-48GB"])
    if "5090" in u:
        return dict(GPU_PERF_CATALOG["NVIDIA-RTX-5090-32GB"])
    if "4090" in u:
        return dict(GPU_PERF_CATALOG["NVIDIA-RTX-4090-24GB"])
    if "L4" in u:
        return dict(GPU_PERF_CATALOG["NVIDIA-L4-24GB"])
    return {
        "fp16_tflops": 120.0,
        "fp8_tflops": 120.0,
        "mem_bw_gbps": 500.0,
        "nvlink_gbps": 0.0,
        "tier": "generic",
    }


def parse_nvidia_smi_topo_matrix(text: str) -> dict[str, Any]:
    """Parse real `nvidia-smi topo -m` stdout into pairwise GPU matrix and GPU-to-NIC RDMA affinity."""
    lines = [ln.rstrip() for ln in text.splitlines() if ln.strip()]
    header_cols: list[str] = []
    gpu_rows: list[tuple[str, list[str]]] = []
    for ln in lines:
        stripped = ln.strip()
        if stripped.startswith("Legend:"):
            break
        parts = stripped.split()
        if not header_cols and parts and parts[0].startswith("GPU0"):
            header_cols = parts
            continue
        if header_cols and parts and parts[0].startswith("GPU") and parts[0][3:].isdigit():
            gpu_rows.append((parts[0], parts[1:]))

    n_gpus = len(gpu_rows)
    if n_gpus == 0:
        return {"observed": False, "topo_matrix": [], "nic_affinity": {}}

    gpu_col_indices = [
        i for i, col in enumerate(header_cols) if col.startswith("GPU") and col[3:].isdigit()
    ]
    nic_col_indices = [
        (i, col)
        for i, col in enumerate(header_cols)
        if col.startswith("NIC") or col.startswith("mlx")
    ]
    matrix: list[list[str]] = []
    nic_affinity: dict[str, dict[str, str]] = {}
    for r_idx, (row_name, vals) in enumerate(gpu_rows):
        row_cells: list[str] = []
        for c_idx in gpu_col_indices[:n_gpus]:
            cell = vals[c_idx] if c_idx < len(vals) else ("X" if c_idx == r_idx else "SYS")
            row_cells.append(cell)
        matrix.append(row_cells)
        if nic_col_indices:
            nic_map: dict[str, str] = {}
            for c_idx, nic_name in nic_col_indices:
                if c_idx < len(vals):
                    nic_map[nic_name] = vals[c_idx]
            nic_affinity[row_name] = nic_map
    return {"observed": True, "topo_matrix": matrix, "nic_affinity": nic_affinity}


def _link_code_meta(code: str) -> tuple[str, float]:
    """Map an nvidia-smi topo -m link token to (protocol_label, nominal_gbps)."""
    c = code.upper().strip()
    if c.startswith("NV"):
        try:
            lanes = int(c[2:]) if len(c) > 2 else 4
        except ValueError:
            lanes = 4
        if lanes >= 16:
            return f"NVLink 4.0 / NVSwitch ({c})", 900.0
        if lanes >= 8:
            return f"NVLink High-Speed ({c})", 600.0
        return f"NVLink Direct ({c})", float(max(100, lanes * 50))
    if c == "PIX":
        return "PCIe Same Switch (PIX)", 64.0
    if c == "PXB":
        return "PCIe Multi-Bridge (PXB)", 64.0
    if c == "PHB":
        return "PCIe Host Bridge / Same NUMA (PHB)", 48.0
    if c == "NODE":
        return "Same NUMA Node (NODE)", 40.0
    return "Cross-NUMA CPU Interconnect (SYS)", 32.0


def _classify_gpu_health(gpu: dict[str, Any]) -> str:
    xids = gpu.get("xid_errors") or []
    ecc = int(gpu.get("ecc_dbe", 0))
    temp_c = float(gpu.get("temp_c", 0.0))
    allocated = bool(gpu.get("allocated", False))
    sm_util = float(gpu.get("sm_util_pct", 0.0))
    idle_min = float(gpu.get("idle_minutes", 0.0))

    if xids or ecc > 0 or temp_c >= 88.0:
        return "CriticalFault"
    if temp_c >= 82.0:
        return "ThermalWarning"
    if allocated and sm_util < 5.0 and idle_min >= 15.0:
        return "IdleWarning"
    if allocated:
        return "Healthy"
    return "IdleFree"


def _parse_k8s_memory_gib(raw: Any) -> float:
    s = str(raw or "").strip()
    if not s:
        return 0.0
    try:
        if s.endswith("Ki"):
            return round(float(s[:-2]) / (1024.0 * 1024.0), 1)
        if s.endswith("Mi"):
            return round(float(s[:-2]) / 1024.0, 1)
        if s.endswith("Gi"):
            return round(float(s[:-2]), 1)
        if s.endswith("Ti"):
            return round(float(s[:-2]) * 1024.0, 1)
        return round(float(s) / (1024.0**3), 1)
    except ValueError:
        return 0.0


def _parse_k8s_cpu_cores(raw: Any) -> float:
    s = str(raw or "").strip()
    if not s:
        return 0.0
    try:
        if s.endswith("n"):
            return round(float(s[:-1]) / 1_000_000_000.0, 4)
        if s.endswith("u"):
            return round(float(s[:-1]) / 1_000_000.0, 4)
        if s.endswith("m"):
            return round(float(s[:-1]) / 1000.0, 3)
        return round(float(s), 2)
    except ValueError:
        return 0.0


def _resolve_k8s_credentials() -> tuple[str, str, str, ssl.SSLContext] | None:
    """Resolve in-cluster Kubernetes API credentials (standard SA mount OR hardened /runtime/route.token)."""
    host = os.environ.get("KUBERNETES_SERVICE_HOST", "").strip()
    port = os.environ.get("KUBERNETES_SERVICE_PORT", "443").strip()
    if not host:
        return None
    token_candidates = [
        Path(os.environ.get("GPU_PLATFORM_K8S_TOKEN_PATH", "").strip())
        if os.environ.get("GPU_PLATFORM_K8S_TOKEN_PATH", "").strip()
        else None,
        Path("/var/run/secrets/kubernetes.io/serviceaccount/token"),
        Path("/runtime/route.token"),
    ]
    token_path = next((p for p in token_candidates if p is not None and p.is_file()), None)
    if token_path is None:
        return None
    ca_candidates = [
        Path(os.environ.get("GPU_PLATFORM_K8S_CA_PATH", "").strip())
        if os.environ.get("GPU_PLATFORM_K8S_CA_PATH", "").strip()
        else None,
        Path("/var/run/secrets/kubernetes.io/serviceaccount/ca.crt"),
        Path("/runtime/cluster-ca.pem"),
    ]
    ca_path = next((p for p in ca_candidates if p is not None and p.is_file()), None)
    token = token_path.read_text(encoding="utf-8").strip()
    ctx = (
        ssl.create_default_context(cafile=str(ca_path))
        if ca_path is not None
        else ssl.create_default_context()
    )
    return host, port, token, ctx


def _k8s_get_text(
    host: str, port: str, token: str, ctx: ssl.SSLContext, path: str, *, timeout_s: float = 3.5
) -> str:
    req = urllib.request.Request(
        f"https://{host}:{port}{path}",
        headers={"Authorization": f"Bearer {token}", "Accept": "*/*"},
        method="GET",
    )
    with urllib.request.urlopen(req, context=ctx, timeout=timeout_s) as resp:
        return resp.read().decode("utf-8", errors="replace")


def _parse_dcgm_per_gpu_metrics(text: str) -> dict[tuple[str, int], dict[str, Any]]:
    """Parse Prometheus text from nvidia-dcgm-exporter into per-(node, gpu_index) live metrics."""
    out: dict[tuple[str, int], dict[str, Any]] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or not line.startswith("DCGM_FI_DEV_"):
            continue
        brace_open = line.find("{")
        brace_close = line.rfind("}")
        if brace_open < 0 or brace_close < 0:
            continue
        metric_name = line[:brace_open].strip()
        labels_str = line[brace_open + 1 : brace_close]
        val_str = line[brace_close + 1 :].strip().split()[0]
        try:
            val = float(val_str)
        except ValueError:
            continue
        labels: dict[str, str] = {}
        for part in labels_str.split(","):
            if "=" in part:
                k, v = part.split("=", 1)
                labels[k.strip()] = v.strip().strip('"')
        hostname = labels.get("Hostname") or labels.get("node") or ""
        if not hostname:
            continue
        try:
            gpu_idx = int(labels.get("gpu", "0"))
        except ValueError:
            gpu_idx = 0
        rec = out.setdefault(
            (hostname, gpu_idx),
            {
                "node": hostname,
                "gpu_index": gpu_idx,
                "uuid": labels.get("UUID", ""),
                "pci_bus_id": labels.get("pci_bus_id", ""),
                "model_name": labels.get("modelName", ""),
                "driver_version": labels.get("DCGM_FI_DRIVER_VERSION", ""),
            },
        )
        if metric_name == "DCGM_FI_DEV_GPU_TEMP":
            rec["temp_c"] = round(val, 1)
        elif metric_name == "DCGM_FI_DEV_POWER_USAGE":
            rec["power_w"] = round(val, 1)
        elif metric_name == "DCGM_FI_DEV_GPU_UTIL":
            rec["sm_util_pct"] = round(val, 1)
        elif metric_name == "DCGM_FI_DEV_FB_USED":
            rec["vram_used_mib"] = val
        elif metric_name == "DCGM_FI_DEV_FB_FREE":
            rec["vram_free_mib"] = val
        elif metric_name == "DCGM_FI_DEV_XID_ERRORS" and val > 0:
            rec.setdefault("xid_errors", []).append(int(val))
        elif metric_name in {"DCGM_FI_DEV_ECC_DBE_VOL_TOTAL", "DCGM_FI_DEV_ECC_DBE_AGG_TOTAL"}:
            rec["ecc_dbe"] = max(int(rec.get("ecc_dbe", 0)), int(val))
    return out


def _scrape_in_cluster_dcgm(
    host: str, port: str, token: str, ctx: ssl.SSLContext, *, timeout_s: float = 2.5
) -> dict[tuple[str, int], dict[str, Any]]:
    """Scrape live nvidia-dcgm-exporter pods in gpu-operator namespace via K8s API pod proxy (Zero-SSH)."""
    combined: dict[tuple[str, int], dict[str, Any]] = {}
    try:
        pods_json = json.loads(
            _k8s_get_text(
                host,
                port,
                token,
                ctx,
                "/api/v1/namespaces/gpu-operator/pods?labelSelector=app=nvidia-dcgm-exporter",
                timeout_s=timeout_s,
            )
        )
    except Exception:
        return combined

    for p in list(pods_json.get("items") or []):
        pname = str((p.get("metadata") or {}).get("name", ""))
        phase = str((p.get("status") or {}).get("phase", ""))
        if not pname or phase != "Running":
            continue
        try:
            txt = _k8s_get_text(
                host,
                port,
                token,
                ctx,
                f"/api/v1/namespaces/gpu-operator/pods/{pname}:9400/proxy/metrics",
                timeout_s=timeout_s,
            )
            combined.update(_parse_dcgm_per_gpu_metrics(txt))
        except Exception:
            continue
    return combined


def _infer_nvlink_fabric(gpu_sku: str, gpu_count: int) -> str:
    sku_u = gpu_sku.upper()
    if gpu_count <= 0:
        return "CPU-Only"
    if "H200" in sku_u or "H100" in sku_u:
        return "NVSwitch 900GB/s" if gpu_count >= 4 else "NVLink 4.0 (900GB/s)"
    if "A100" in sku_u:
        return "NVSwitch 600GB/s" if gpu_count >= 4 else "NVLink 3.0 (600GB/s)"
    if "B200" in sku_u or "GB200" in sku_u:
        return "NVLink 5.0 (1800GB/s)"
    if "V100" in sku_u and "SXM" in sku_u:
        return "NVLink 2.0 Cube-Mesh (300GB/s)" if gpu_count >= 4 else "NVLink 2.0 (300GB/s)"
    return "PCIe Gen5 x16"


def _infer_vram_gib(gpu_sku: str) -> float:
    sku_u = gpu_sku.upper()
    if "141" in sku_u or "H200" in sku_u:
        return 141.0
    if "80" in sku_u or "H100" in sku_u or "A100" in sku_u:
        return 80.0
    if "48" in sku_u or "L40" in sku_u or "A6000" in sku_u:
        return 48.0
    if "24" in sku_u or "4090" in sku_u or "L4" in sku_u:
        return 24.0
    return 80.0


def poll_in_cluster_k8s_pods(
    *, namespace: str | None = None, timeout_s: float = 3.0
) -> dict[str, Any]:
    """Read live Kubernetes Pods grouped by node via in-cluster ServiceAccount (Zero-SSH, read-only)."""
    creds = _resolve_k8s_credentials()
    if creds is None:
        return {"in_cluster": False, "ok": False, "pods_by_node": {}}
    host, port, token, ctx = creds
    path = f"/api/v1/namespaces/{namespace}/pods" if namespace else "/api/v1/pods"
    try:
        data = json.loads(_k8s_get_text(host, port, token, ctx, path, timeout_s=timeout_s))
    except Exception as exc:
        return {"in_cluster": True, "ok": False, "reason": str(exc), "pods_by_node": {}}

    pods_by_node: dict[str, list[dict[str, Any]]] = {}
    for item in list(data.get("items") or []):
        meta = item.get("metadata") or {}
        spec = item.get("spec") or {}
        status = item.get("status") or {}
        node_name = str(spec.get("nodeName") or "").strip()
        if not node_name:
            continue
        gpu_req = 0
        for c in list(spec.get("containers") or []):
            lim = (c.get("resources") or {}).get("limits") or {}
            gpu_req += int(lim.get("nvidia.com/gpu", 0) or 0)
        pods_by_node.setdefault(node_name, []).append(
            {
                "name": str(meta.get("name", "")),
                "namespace": str(meta.get("namespace", "")),
                "phase": str(status.get("phase", "Unknown")),
                "gpus_requested": gpu_req,
            }
        )
    return {"in_cluster": True, "ok": True, "pods_by_node": pods_by_node}


def _extract_sa_namespace(token: str) -> str:
    """Resolve current pod namespace from env, SA file, or JWT claim without external dependencies."""
    env_ns = os.environ.get("POD_NAMESPACE", "").strip()
    if env_ns:
        return env_ns
    ns_file = Path("/var/run/secrets/kubernetes.io/serviceaccount/namespace")
    if ns_file.exists():
        val = ns_file.read_text(encoding="utf-8").strip()
        if val:
            return val
    try:
        parts = token.split(".")
        if len(parts) >= 2:
            pad = "=" * (-len(parts[1]) % 4)
            claims = json.loads(base64.urlsafe_b64decode(parts[1] + pad).decode("utf-8"))
            ns = str(
                claims.get("kubernetes.io/serviceaccount/namespace")
                or (claims.get("kubernetes.io") or {}).get("namespace")
                or ""
            ).strip()
            if ns:
                return ns
    except Exception:
        pass
    return ""


def _load_in_cluster_node_probes(
    host: str, port: str, token: str, ctx: ssl.SSLContext, *, timeout_s: float = 2.0
) -> dict[str, dict[str, Any]]:
    """Read real per-node hardware/network probes from ConfigMap `gpu-platform-node-probes` (Zero-Guesswork)."""
    ns = _extract_sa_namespace(token)
    if not ns:
        return {}
    cm_name = os.environ.get(
        "GPU_PLATFORM_NODE_PROBES_CONFIGMAP", "gpu-platform-node-probes"
    ).strip()
    if not cm_name:
        return {}
    try:
        cm = json.loads(
            _k8s_get_text(
                host,
                port,
                token,
                ctx,
                f"/api/v1/namespaces/{ns}/configmaps/{cm_name}",
                timeout_s=timeout_s,
            )
        )
    except Exception:
        return {}
    out: dict[str, dict[str, Any]] = {}
    for k, raw_val in dict(cm.get("data") or {}).items():
        try:
            rec = json.loads(str(raw_val))
            if isinstance(rec, dict):
                node_key = str(rec.get("node") or k).strip()
                if node_key:
                    out[node_key] = rec
        except Exception:
            continue
    return out


def _subnet_from_ip(ip_cidr: str) -> str:
    """Normalize an IPv4 CIDR or bare IP into a /24 subnet label for L2/L3 switch grouping."""
    s = str(ip_cidr or "").strip()
    if not s:
        return ""
    try:
        if "/" in s:
            net = ipaddress.ip_interface(s).network
            return str(net)
        net = ipaddress.ip_network(f"{s}/24", strict=False)
        return str(net)
    except ValueError:
        return ""


def _infer_inter_node_fabric(
    gpu_sku: str, gpu_count: int, raw_interconnect: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Normalize Inter-Node fabric strictly from observed probe/input data — NEVER fabricate fake IB or 10G/100G."""
    if isinstance(raw_interconnect, dict) and raw_interconnect.get("protocol"):
        bw = float(raw_interconnect.get("link_speed_gbps", 0.0) or 0.0)
        tx = round(float(raw_interconnect.get("tx_gbps", 0.0) or 0.0), 1)
        rx = round(float(raw_interconnect.get("rx_gbps", 0.0) or 0.0), 1)
        proto = str(raw_interconnect.get("protocol"))
        proto_u = proto.upper()
        is_rdma = bool(
            raw_interconnect.get(
                "rdma_enabled",
                "INFINIBAND" in proto_u or "ROCE" in proto_u or "RDMA" in proto_u,
            )
        )
        subnet = str(raw_interconnect.get("subnet_cidr") or "")
        default_sw = (
            "sw-ib-ndr-01"
            if is_rdma
            else (f"sw-eth-{subnet.replace('/', '_')}" if subnet else "sw-eth-lan-01")
        )
        return {
            "protocol": proto,
            "interface": str(raw_interconnect.get("interface") or ""),
            "subnet_cidr": subnet,
            "switch_id": str(raw_interconnect.get("switch_id") or default_sw),
            "switch_name": str(raw_interconnect.get("switch_name") or ""),
            "link_speed_gbps": bw,
            "rails": int(raw_interconnect.get("rails", 4 if bw >= 400 else 1)),
            "rdma_enabled": is_rdma,
            "observed": bool(raw_interconnect.get("observed", bw > 0)),
            "tx_gbps": tx,
            "rx_gbps": rx,
            "util_pct": round(min(100.0, (max(tx, rx) / max(1.0, bw)) * 100.0), 1)
            if bw > 0
            else 0.0,
        }
    return {
        "protocol": "Ethernet (Unprobed)",
        "interface": "",
        "subnet_cidr": "",
        "switch_id": "sw-eth-unprobed",
        "switch_name": "Cluster LAN (NIC Speed Unprobed)",
        "link_speed_gbps": 0.0,
        "rails": 1,
        "rdma_enabled": False,
        "observed": False,
        "tx_gbps": 0.0,
        "rx_gbps": 0.0,
        "util_pct": 0.0,
    }


def _build_intra_node_topology(
    *,
    gpus: list[dict[str, Any]],
    nvlink_fabric: str,
    intra_mode: str | None = None,
    observed_topo_matrix: list[list[str]] | None = None,
    nic_affinity: dict[str, dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Build Intra-Node GPU-to-GPU interconnect graph and nvidia-smi topo -m affinity matrix.

    Priority order (honest, observed-first):
      1) Real `observed_topo_matrix` from `nvidia-smi topo -m` (node collector)
      2) Single-GPU exact hardware topology (unified ATS vs discrete PCIe)
      3) Real Kubernetes DRA `pcie_root` / `numa_node` topology derivation
      4) Fallback SKU/fabric topology model (for multi-GPU simulated/unprobed nodes)
    """
    n = len(gpus)
    if n == 0:
        return {
            "mode": "cpu_only",
            "discovery_source": "k8s_node_status",
            "switches": [],
            "links": [],
            "topo_matrix": [],
            "nic_affinity": {},
            "legend": {},
        }

    legend = {
        "NV18": "NVLink 4.0 via NVSwitch (900 GB/s)",
        "NV4": "Direct NVLink Bridge (600 GB/s)",
        "NV2": "NVLink 2.0 Dual-Link (100 GB/s)",
        "NV1": "NVLink 2.0 Single-Link (50 GB/s)",
        "PIX": "Single PCIe Switch (64 GB/s)",
        "PXB": "Multi-Bridge PCIe (64 GB/s)",
        "PHB": "Same PCIe Host Bridge / NUMA (48 GB/s)",
        "NODE": "Same NUMA Node (40 GB/s)",
        "SYS": "Cross-NUMA CPU Interconnect (32 GB/s)",
    }

    # 1) Ground-truth matrix from `nvidia-smi topo -m`
    if (
        observed_topo_matrix
        and len(observed_topo_matrix) == n
        and all(len(r) == n for r in observed_topo_matrix)
    ):
        links_obs: list[dict[str, Any]] = []
        has_nv = False
        all_nv = n > 1
        for i in range(n):
            for j in range(i + 1, n):
                code = str(observed_topo_matrix[i][j]).upper()
                proto, bw = _link_code_meta(code)
                if code.startswith("NV"):
                    has_nv = True
                else:
                    all_nv = False
                gi, gj = gpus[i], gpus[j]
                same_job = bool(gi.get("pod_name")) and gi.get("pod_name") == gj.get("pod_name")
                links_obs.append(
                    {
                        "src_gpu": int(gi.get("gpu_index", i)),
                        "dst_gpu": int(gj.get("gpu_index", j)),
                        "link_type": code,
                        "protocol": proto,
                        "bandwidth_gbps": bw,
                        "active_gbps": round(min(bw, float(gi.get("nvlink_gbps", 0.0))), 1)
                        if same_job
                        else 0.0,
                        "active_workload": str(gi.get("pod_name", "")) if same_job else "",
                    }
                )
        obs_mode = (
            "single_gpu_pcie"
            if n == 1
            else (
                "nvswitch_full_mesh"
                if all_nv
                else ("nvlink_pairwise" if has_nv else "pcie_dual_socket")
            )
        )
        return {
            "mode": obs_mode,
            "discovery_source": "nvidia_smi_topo",
            "switches": [
                {
                    "id": "Observed-Fabric-0",
                    "label": f"Observed nvidia-smi topo -m ({obs_mode})",
                    "kind": "nvswitch" if all_nv else ("nvlink" if has_nv else "pcie"),
                }
            ],
            "links": links_obs,
            "topo_matrix": observed_topo_matrix,
            "nic_affinity": dict(nic_affinity or {}),
            "legend": legend,
        }

    # 2) Single-GPU node (e.g., spark-6bd6 GB10 Unified ATS or workstation1 TITAN RTX PCIe)
    if n == 1:
        g0 = gpus[0]
        addr_mode = str(g0.get("addressing_mode") or "").upper()
        pcie_root = str(g0.get("pcie_root") or g0.get("pci_bus_id") or "PCIe Root 0")
        numa = g0.get("numa_node")
        is_unified = addr_mode == "ATS" or "GB10" in str(g0.get("gpu_sku", "")).upper()
        sw_label = (
            f"Unified Memory Coherent Fabric (ATS · {pcie_root})"
            if is_unified
            else f"PCIe Root {pcie_root}" + (f" · NUMA {numa}" if numa is not None else "")
        )
        return {
            "mode": "single_gpu_unified" if is_unified else "single_gpu_pcie",
            "discovery_source": "k8s_dra_pcie_numa"
            if (g0.get("pcie_root") or g0.get("pci_bus_id"))
            else "k8s_node_status",
            "switches": [
                {"id": "Host-Root-0", "label": sw_label, "kind": "nvlink" if is_unified else "pcie"}
            ],
            "links": [],
            "topo_matrix": [["X"]],
            "nic_affinity": dict(nic_affinity or {}),
            "legend": legend,
        }

    # 3) Multi-GPU DRA `pcie_root` / `numa_node` derivation when real DRA metadata exists (and not explicitly NVSwitch/NVLink)
    fab_u = nvlink_fabric.upper()
    has_dra_pcie = any(g.get("pcie_root") or g.get("numa_node") is not None for g in gpus)
    if has_dra_pcie and not intra_mode and "NVSWITCH" not in fab_u and "NVLINK" not in fab_u:
        matrix_dra: list[list[str]] = [
            ["X" if i == j else "SYS" for j in range(n)] for i in range(n)
        ]
        links_dra: list[dict[str, Any]] = []
        roots = sorted({str(g.get("pcie_root") or f"numa-{g.get('numa_node', 0)}") for g in gpus})
        switches_dra = [
            {"id": f"PCIe-{idx}", "label": f"DRA PCIe Root {r} (64 GB/s)", "kind": "pcie"}
            for idx, r in enumerate(roots)
        ]
        for i in range(n):
            for j in range(i + 1, n):
                gi, gj = gpus[i], gpus[j]
                same_root = bool(gi.get("pcie_root")) and gi.get("pcie_root") == gj.get("pcie_root")
                same_numa = gi.get("numa_node") is not None and gi.get("numa_node") == gj.get(
                    "numa_node"
                )
                code = "PIX" if same_root else ("PHB" if same_numa else "SYS")
                proto, bw = _link_code_meta(code)
                matrix_dra[i][j] = code
                matrix_dra[j][i] = code
                links_dra.append(
                    {
                        "src_gpu": int(gi.get("gpu_index", i)),
                        "dst_gpu": int(gj.get("gpu_index", j)),
                        "link_type": code,
                        "protocol": proto,
                        "bandwidth_gbps": bw,
                        "active_gbps": 0.0,
                        "active_workload": "",
                    }
                )
        return {
            "mode": "pcie_dual_socket",
            "discovery_source": "k8s_dra_pcie_numa",
            "switches": switches_dra,
            "links": links_dra,
            "topo_matrix": matrix_dra,
            "nic_affinity": dict(nic_affinity or {}),
            "legend": legend,
        }

    # 4) Fallback SKU/fabric topology model
    if intra_mode:
        mode = intra_mode
    elif "NVSWITCH" in fab_u:
        mode = "nvswitch_full_mesh"
    elif "CUBE-MESH" in fab_u:
        mode = "nvlink_cube_mesh"
    elif "NVLINK" in fab_u:
        mode = "nvlink_pairwise"
    else:
        mode = "pcie_dual_socket"

    matrix: list[list[str]] = [["X" if i == j else "SYS" for j in range(n)] for i in range(n)]
    links: list[dict[str, Any]] = []
    switches: list[dict[str, Any]] = []

    if mode == "nvswitch_full_mesh":
        switches = [
            {"id": "NVSwitch-0", "label": "NVSwitch 4.0 Fabric (900 GB/s)", "kind": "nvswitch"}
        ]
        for i in range(n):
            for j in range(i + 1, n):
                matrix[i][j] = "NV18"
                matrix[j][i] = "NV18"
                gi, gj = gpus[i], gpus[j]
                same_job = bool(gi.get("pod_name")) and gi.get("pod_name") == gj.get("pod_name")
                active_bw = round(
                    min(float(gi.get("nvlink_gbps", 0.0)), float(gj.get("nvlink_gbps", 0.0)))
                    if same_job
                    else 0.0,
                    1,
                )
                links.append(
                    {
                        "src_gpu": int(gi.get("gpu_index", i)),
                        "dst_gpu": int(gj.get("gpu_index", j)),
                        "link_type": "NV18",
                        "protocol": "NVLink 4.0 (NVSwitch)",
                        "bandwidth_gbps": 900.0,
                        "active_gbps": active_bw,
                        "active_workload": str(gi.get("pod_name", "")) if same_job else "",
                    }
                )
    elif mode == "nvlink_cube_mesh":
        # NVIDIA DGX-1 Hybrid Cube-Mesh (8x V100-SXM2 NVLink 2.0, 300 GB/s per GPU)
        switches = [
            {
                "id": "NVCube-Q0",
                "label": "NVLink 2.0 Quad 0 (GPU 0–3 · 300 GB/s)",
                "kind": "nvlink",
            },
            {
                "id": "NVCube-Q1",
                "label": "NVLink 2.0 Quad 1 (GPU 4–7 · 300 GB/s)",
                "kind": "nvlink",
            },
        ]
        nv2_pairs = {(0, 3), (1, 2), (4, 7), (5, 6)}
        nv1_pairs = {
            (0, 1),
            (0, 2),
            (1, 3),
            (2, 3),
            (4, 5),
            (4, 6),
            (5, 7),
            (6, 7),
            (0, 4),
            (1, 5),
            (2, 6),
            (3, 7),
        }
        for i in range(n):
            for j in range(i + 1, n):
                gi, gj = gpus[i], gpus[j]
                pair = (i, j)
                if pair in nv2_pairs:
                    ltype, proto, bw = "NV2", "NVLink 2.0 Dual-Link (Cube-Mesh)", 100.0
                elif pair in nv1_pairs:
                    ltype, proto, bw = "NV1", "NVLink 2.0 Single-Link (Cube-Mesh)", 50.0
                else:
                    ltype, proto, bw = "SYS", "Cross-NUMA PCIe/QPI", 32.0
                matrix[i][j] = ltype
                matrix[j][i] = ltype
                links.append(
                    {
                        "src_gpu": int(gi.get("gpu_index", i)),
                        "dst_gpu": int(gj.get("gpu_index", j)),
                        "link_type": ltype,
                        "protocol": proto,
                        "bandwidth_gbps": bw,
                        "active_gbps": 0.0,
                        "active_workload": "",
                    }
                )
    elif mode == "nvlink_pairwise":
        switches = [
            {"id": "NVBridge-01", "label": "NVLink Bridge (GPU 0↔1 · 600 GB/s)", "kind": "nvlink"},
            {"id": "NVBridge-23", "label": "NVLink Bridge (GPU 2↔3 · 600 GB/s)", "kind": "nvlink"},
            {"id": "PCIe-Root", "label": "PCIe Gen5 Root Complex (64 GB/s)", "kind": "pcie"},
        ]
        for i in range(n):
            for j in range(i + 1, n):
                gi, gj = gpus[i], gpus[j]
                same_pair = (i // 2) == (j // 2)
                if same_pair:
                    matrix[i][j] = "NV4"
                    matrix[j][i] = "NV4"
                    same_job = bool(gi.get("pod_name")) and gi.get("pod_name") == gj.get("pod_name")
                    active_bw = round(
                        max(float(gi.get("nvlink_gbps", 0.0)), float(gj.get("nvlink_gbps", 0.0)))
                        * 0.65
                        if same_job
                        else 0.0,
                        1,
                    )
                    links.append(
                        {
                            "src_gpu": int(gi.get("gpu_index", i)),
                            "dst_gpu": int(gj.get("gpu_index", j)),
                            "link_type": "NV4",
                            "protocol": "NVLink Bridge (Direct)",
                            "bandwidth_gbps": 600.0,
                            "active_gbps": active_bw,
                            "active_workload": str(gi.get("pod_name", "")) if same_job else "",
                        }
                    )
                else:
                    matrix[i][j] = "PXB"
                    matrix[j][i] = "PXB"
                    links.append(
                        {
                            "src_gpu": int(gi.get("gpu_index", i)),
                            "dst_gpu": int(gj.get("gpu_index", j)),
                            "link_type": "PXB",
                            "protocol": "PCIe Gen5 Cross-Bridge",
                            "bandwidth_gbps": 64.0,
                            "active_gbps": 0.0,
                            "active_workload": "",
                        }
                    )
    else:
        switches = [
            {"id": "CPU-Socket-0", "label": "NUMA 0 · PCIe Gen5 x16 (64 GB/s)", "kind": "pcie"},
            {"id": "CPU-Socket-1", "label": "NUMA 1 · PCIe Gen5 x16 (64 GB/s)", "kind": "pcie"},
        ]
        half = max(1, n // 2)
        for i in range(n):
            for j in range(i + 1, n):
                gi, gj = gpus[i], gpus[j]
                same_numa = (i < half) == (j < half)
                ltype = "PIX" if same_numa else "SYS"
                matrix[i][j] = ltype
                matrix[j][i] = ltype
                links.append(
                    {
                        "src_gpu": int(gi.get("gpu_index", i)),
                        "dst_gpu": int(gj.get("gpu_index", j)),
                        "link_type": ltype,
                        "protocol": "PCIe Gen5 Same-Root (PIX)"
                        if same_numa
                        else "Cross-NUMA UPI/QPI (SYS)",
                        "bandwidth_gbps": 64.0 if same_numa else 32.0,
                        "active_gbps": 0.0,
                        "active_workload": "",
                    }
                )

    return {
        "mode": mode,
        "discovery_source": "sku_heuristic",
        "switches": switches,
        "links": links,
        "topo_matrix": matrix,
        "nic_affinity": dict(nic_affinity or {}),
        "legend": legend,
    }


def build_sample_topology_nodes(*, tick: int = 0) -> list[dict[str, Any]]:
    """Build a realistic multi-rack GPU cluster snapshot with IB NDR / Ethernet & NVSwitch / Pairwise NVLink / PCIe."""
    wave = math.sin(tick * 0.55) * 3.8 + math.cos(tick * 0.25) * 1.6
    delta = round(wave, 1)
    return [
        {
            "node": "gpu-node-h100-01",
            "zone": "zone-a",
            "rack": "rack-a01",
            "ready": True,
            "cordoned": False,
            "k8s_version": "v1.31.2",
            "cpu_cores": 128.0,
            "memory_gib": 1024.0,
            "internal_ip": "10.240.1.11",
            "nvlink_fabric": "NVSwitch 900GB/s",
            "intra_mode": "nvswitch_full_mesh",
            "interconnect": {
                "protocol": "InfiniBand NDR",
                "switch_id": "sw-ib-ndr-01",
                "link_speed_gbps": 400.0,
                "rails": 4,
                "rdma_enabled": True,
                "tx_gbps": round(max(20.0, 286.0 + delta * 12.0), 1),
                "rx_gbps": round(max(20.0, 271.0 + delta * 10.0), 1),
            },
            "cpu_util_pct": round(min(98.0, max(12.0, 46.0 + delta)), 1),
            "ram_util_pct": round(min(96.0, max(20.0, 58.0 + delta * 0.5)), 1),
            "pods": [
                {
                    "name": "llama3-70b-fsdp-0",
                    "namespace": "ml-training",
                    "phase": "Running",
                    "gpus_requested": 2,
                },
                {
                    "name": "qwen2-5-vllm-mig",
                    "namespace": "ml-serving",
                    "phase": "Running",
                    "gpus_requested": 1,
                },
            ],
            "gpus": [
                {
                    "gpu_index": 0,
                    "gpu_sku": "NVIDIA-H100-80GB",
                    "temp_c": round(68.0 + delta * 0.6, 1),
                    "power_w": round(540.0 + delta * 8, 1),
                    "tdp_w": 700.0,
                    "sm_util_pct": round(min(99.0, max(40.0, 91.5 + delta)), 1),
                    "vram_used_gib": 72.4,
                    "vram_total_gib": 80.0,
                    "nvlink_gbps": round(max(100.0, 780.0 + delta * 14.0), 1),
                    "allocated": True,
                    "pod_name": "llama3-70b-fsdp-0",
                    "team": "nlp-core",
                    "owner": "alice",
                },
                {
                    "gpu_index": 1,
                    "gpu_sku": "NVIDIA-H100-80GB",
                    "temp_c": round(67.2 + delta * 0.6, 1),
                    "power_w": round(532.0 + delta * 8, 1),
                    "tdp_w": 700.0,
                    "sm_util_pct": round(min(99.0, max(40.0, 90.2 + delta)), 1),
                    "vram_used_gib": 71.8,
                    "vram_total_gib": 80.0,
                    "nvlink_gbps": round(max(100.0, 775.0 + delta * 14.0), 1),
                    "allocated": True,
                    "pod_name": "llama3-70b-fsdp-0",
                    "team": "nlp-core",
                    "owner": "alice",
                },
                {
                    "gpu_index": 2,
                    "gpu_sku": "NVIDIA-H100-80GB",
                    "temp_c": round(56.0 + delta * 0.5, 1),
                    "power_w": round(315.0 + delta * 5, 1),
                    "tdp_w": 700.0,
                    "sm_util_pct": round(min(95.0, max(20.0, 64.0 + delta)), 1),
                    "vram_used_gib": 36.0,
                    "vram_total_gib": 80.0,
                    "nvlink_gbps": 240.0,
                    "mig_profile": "3g.40gb",
                    "allocated": True,
                    "pod_name": "qwen2-5-vllm-mig",
                    "team": "inference-prod",
                    "owner": "bob",
                },
                {
                    "gpu_index": 3,
                    "gpu_sku": "NVIDIA-H100-80GB",
                    "temp_c": 34.0,
                    "power_w": 72.0,
                    "tdp_w": 700.0,
                    "sm_util_pct": 0.0,
                    "vram_used_gib": 0.0,
                    "vram_total_gib": 80.0,
                    "nvlink_gbps": 0.0,
                    "allocated": False,
                },
            ],
        },
        {
            "node": "gpu-node-h100-02",
            "zone": "zone-a",
            "rack": "rack-a02",
            "ready": True,
            "cordoned": False,
            "k8s_version": "v1.31.2",
            "cpu_cores": 128.0,
            "memory_gib": 1024.0,
            "internal_ip": "10.240.1.12",
            "nvlink_fabric": "NVLink Bridge (Pairwise 600GB/s)",
            "intra_mode": "nvlink_pairwise",
            "interconnect": {
                "protocol": "InfiniBand NDR",
                "switch_id": "sw-ib-ndr-01",
                "link_speed_gbps": 400.0,
                "rails": 4,
                "rdma_enabled": True,
                "tx_gbps": round(max(15.0, 214.0 + delta * 9.0), 1),
                "rx_gbps": round(max(15.0, 238.0 + delta * 11.0), 1),
            },
            "cpu_util_pct": round(min(95.0, max(10.0, 39.0 + delta)), 1),
            "ram_util_pct": round(min(95.0, max(15.0, 49.5 + delta * 0.5)), 1),
            "pods": [
                {
                    "name": "vllm-deepseek-r1-0",
                    "namespace": "ml-serving",
                    "phase": "Running",
                    "gpus_requested": 1,
                },
                {
                    "name": "jupyter-forgot-idle",
                    "namespace": "notebooks",
                    "phase": "Running",
                    "gpus_requested": 1,
                },
                {
                    "name": "grpo-rlhf-worker-0",
                    "namespace": "ml-training",
                    "phase": "Running",
                    "gpus_requested": 1,
                },
            ],
            "gpus": [
                {
                    "gpu_index": 0,
                    "gpu_sku": "NVIDIA-H100-80GB",
                    "temp_c": round(64.5 + delta * 0.5, 1),
                    "power_w": round(465.0 + delta * 7, 1),
                    "tdp_w": 700.0,
                    "sm_util_pct": round(min(98.0, max(30.0, 78.5 + delta)), 1),
                    "vram_used_gib": 66.0,
                    "vram_total_gib": 80.0,
                    "nvlink_gbps": round(max(50.0, 410.0 + delta * 8.0), 1),
                    "allocated": True,
                    "pod_name": "vllm-deepseek-r1-0",
                    "team": "inference-prod",
                    "owner": "carol",
                },
                {
                    "gpu_index": 1,
                    "gpu_sku": "NVIDIA-H100-80GB",
                    "temp_c": 38.0,
                    "power_w": 92.0,
                    "tdp_w": 700.0,
                    "sm_util_pct": 1.2,
                    "vram_used_gib": 18.4,
                    "vram_total_gib": 80.0,
                    "nvlink_gbps": 0.0,
                    "allocated": True,
                    "pod_name": "jupyter-forgot-idle",
                    "team": "vision-lab",
                    "owner": "dave",
                    "idle_minutes": 95.0,
                },
                {
                    "gpu_index": 2,
                    "gpu_sku": "NVIDIA-H100-80GB",
                    "temp_c": round(83.5 + max(0.0, delta * 0.4), 1),
                    "power_w": round(678.0 + delta * 3, 1),
                    "tdp_w": 700.0,
                    "sm_util_pct": round(min(99.0, max(60.0, 95.0 + delta * 0.7)), 1),
                    "vram_used_gib": 76.2,
                    "vram_total_gib": 80.0,
                    "nvlink_gbps": round(max(80.0, 520.0 + delta * 10.0), 1),
                    "allocated": True,
                    "pod_name": "grpo-rlhf-worker-0",
                    "team": "alignment",
                    "owner": "eve",
                },
                {
                    "gpu_index": 3,
                    "gpu_sku": "NVIDIA-H100-80GB",
                    "temp_c": 33.0,
                    "power_w": 68.0,
                    "tdp_w": 700.0,
                    "sm_util_pct": 0.0,
                    "vram_used_gib": 0.0,
                    "vram_total_gib": 80.0,
                    "nvlink_gbps": 0.0,
                    "allocated": False,
                },
            ],
        },
        {
            "node": "gpu-node-l40s-01",
            "zone": "zone-b",
            "rack": "rack-b01",
            "ready": True,
            "cordoned": False,
            "k8s_version": "v1.31.2",
            "cpu_cores": 64.0,
            "memory_gib": 512.0,
            "internal_ip": "10.240.2.21",
            "nvlink_fabric": "PCIe Gen5 x16 (Dual NUMA)",
            "intra_mode": "pcie_dual_socket",
            "interconnect": {
                "protocol": "Ethernet",
                "switch_id": "sw-eth-spine-01",
                "link_speed_gbps": 100.0,
                "rails": 2,
                "rdma_enabled": False,
                "tx_gbps": round(max(5.0, 34.0 + delta * 2.5), 1),
                "rx_gbps": round(max(5.0, 41.0 + delta * 2.8), 1),
            },
            "cpu_util_pct": round(min(95.0, max(10.0, 31.0 + delta)), 1),
            "ram_util_pct": round(min(95.0, max(15.0, 41.0 + delta * 0.5)), 1),
            "pods": [
                {
                    "name": "reranker-bge-m3",
                    "namespace": "ml-serving",
                    "phase": "Running",
                    "gpus_requested": 1,
                },
                {
                    "name": "lora-finetune-8b",
                    "namespace": "ml-training",
                    "phase": "Running",
                    "gpus_requested": 1,
                },
            ],
            "gpus": [
                {
                    "gpu_index": 0,
                    "gpu_sku": "NVIDIA-L40S-48GB",
                    "temp_c": round(59.0 + delta * 0.5, 1),
                    "power_w": round(245.0 + delta * 5, 1),
                    "tdp_w": 350.0,
                    "sm_util_pct": round(min(96.0, max(25.0, 68.0 + delta)), 1),
                    "vram_used_gib": 28.5,
                    "vram_total_gib": 48.0,
                    "allocated": True,
                    "pod_name": "reranker-bge-m3",
                    "team": "search-rag",
                    "owner": "frank",
                },
                {
                    "gpu_index": 1,
                    "gpu_sku": "NVIDIA-L40S-48GB",
                    "temp_c": round(63.0 + delta * 0.5, 1),
                    "power_w": round(288.0 + delta * 5, 1),
                    "tdp_w": 350.0,
                    "sm_util_pct": round(min(97.0, max(30.0, 82.0 + delta)), 1),
                    "vram_used_gib": 41.2,
                    "vram_total_gib": 48.0,
                    "allocated": True,
                    "pod_name": "lora-finetune-8b",
                    "team": "nlp-core",
                    "owner": "grace",
                },
                {
                    "gpu_index": 2,
                    "gpu_sku": "NVIDIA-L40S-48GB",
                    "temp_c": 32.0,
                    "power_w": 42.0,
                    "tdp_w": 350.0,
                    "sm_util_pct": 0.0,
                    "vram_used_gib": 0.0,
                    "vram_total_gib": 48.0,
                    "allocated": False,
                },
                {
                    "gpu_index": 3,
                    "gpu_sku": "NVIDIA-L40S-48GB",
                    "temp_c": 31.5,
                    "power_w": 41.0,
                    "tdp_w": 350.0,
                    "sm_util_pct": 0.0,
                    "vram_used_gib": 0.0,
                    "vram_total_gib": 48.0,
                    "allocated": False,
                },
            ],
        },
    ]


def poll_in_cluster_k8s_nodes(*, timeout_s: float = 3.5) -> dict[str, Any]:
    """Read live Kubernetes Nodes, DRA ResourceSlices/Claims, Metrics-Server CPU/RAM, Pods & DCGM GPU telemetry (Zero-SSH, read-only)."""
    creds = _resolve_k8s_credentials()
    if creds is None:
        return {
            "in_cluster": False,
            "ok": False,
            "reason": "Not running inside a Kubernetes Pod with mounted ServiceAccount token.",
            "nodes": [],
        }

    host, port, token, ctx = creds
    try:
        data = json.loads(
            _k8s_get_text(host, port, token, ctx, "/api/v1/nodes", timeout_s=timeout_s)
        )
    except urllib.error.HTTPError as exc:
        return {
            "in_cluster": True,
            "ok": False,
            "http_status": exc.code,
            "reason": f"Kubernetes API returned HTTP {exc.code} (least-privilege RBAC may restrict node listing).",
            "nodes": [],
        }
    except Exception as exc:
        return {
            "in_cluster": True,
            "ok": False,
            "reason": f"Kubernetes API unreachable: {exc}",
            "nodes": [],
        }

    # 1) Live Pods across all namespaces
    pods_res = poll_in_cluster_k8s_pods(timeout_s=timeout_s)
    pods_by_node = pods_res.get("pods_by_node") or {}

    # 2) Real NVIDIA DRA ResourceSlices (resource.k8s.io/v1)
    dra_by_node: dict[str, list[dict[str, Any]]] = {}
    try:
        slices_data = json.loads(
            _k8s_get_text(
                host,
                port,
                token,
                ctx,
                "/apis/resource.k8s.io/v1/resourceslices",
                timeout_s=timeout_s,
            )
        )
        for sl in list(slices_data.get("items") or []):
            sp = sl.get("spec") or {}
            driver = str(sp.get("driver", ""))
            n_name = str(sp.get("nodeName") or "").strip()
            if not n_name or "nvidia" not in driver.lower():
                continue
            for dev in list(sp.get("devices") or []):
                attrs = dev.get("attributes") or {}
                cap = dev.get("capacity") or {}
                mem_raw = (cap.get("memory") or {}).get("value")
                numa_attr = attrs.get("resource.kubernetes.io/numaNode") or {}
                numa_val = numa_attr.get("int") if "int" in numa_attr else None
                dra_by_node.setdefault(n_name, []).append(
                    {
                        "name": str(dev.get("name", "")),
                        "product_name": str((attrs.get("productName") or {}).get("string") or ""),
                        "architecture": str((attrs.get("architecture") or {}).get("string") or ""),
                        "addressing_mode": str(
                            (attrs.get("addressingMode") or {}).get("string") or ""
                        ),
                        "driver_version": str(
                            (attrs.get("driverVersion") or {}).get("version") or ""
                        ),
                        "cuda_driver_version": str(
                            (attrs.get("cudaDriverVersion") or {}).get("version") or ""
                        ),
                        "cuda_cc": str(
                            (attrs.get("cudaComputeCapability") or {}).get("version") or ""
                        ),
                        "pci_bus_id": str(
                            (attrs.get("resource.kubernetes.io/pciBusID") or {}).get("string") or ""
                        ),
                        "pcie_root": str(
                            (attrs.get("resource.kubernetes.io/pcieRoot") or {}).get("string") or ""
                        ),
                        "numa_node": int(numa_val) if numa_val is not None else None,
                        "uuid": str((attrs.get("uuid") or {}).get("string") or ""),
                        "memory_gib": _parse_k8s_memory_gib(mem_raw) if mem_raw else 0.0,
                    }
                )
    except Exception:
        pass

    # 3) Real DRA ResourceClaims (which pod currently holds a DRA GPU)
    dra_claims_by_device: dict[tuple[str, str], dict[str, str]] = {}
    try:
        claims_data = json.loads(
            _k8s_get_text(
                host,
                port,
                token,
                ctx,
                "/apis/resource.k8s.io/v1/resourceclaims",
                timeout_s=timeout_s,
            )
        )
        for cl in list(claims_data.get("items") or []):
            cmeta = cl.get("metadata") or {}
            cstat = cl.get("status") or {}
            alloc_res = ((cstat.get("allocation") or {}).get("devices") or {}).get("results") or []
            reserved_for = list(cstat.get("reservedFor") or [])
            pod_owner = (
                str(reserved_for[0].get("name", "")) if reserved_for else str(cmeta.get("name", ""))
            )
            ns_owner = str(cmeta.get("namespace", ""))
            for r in alloc_res:
                pool = str(r.get("pool") or "")
                dev_name = str(r.get("device") or "")
                if pool and dev_name:
                    dra_claims_by_device[(pool, dev_name)] = {
                        "pod": pod_owner,
                        "namespace": ns_owner,
                    }
    except Exception:
        pass

    # 4) Real Node CPU/RAM Utilization (metrics.k8s.io/v1beta1/nodes)
    metrics_by_node: dict[str, dict[str, float]] = {}
    try:
        nm_data = json.loads(
            _k8s_get_text(
                host, port, token, ctx, "/apis/metrics.k8s.io/v1beta1/nodes", timeout_s=timeout_s
            )
        )
        for nm in list(nm_data.get("items") or []):
            n_name = str((nm.get("metadata") or {}).get("name", ""))
            usage = nm.get("usage") or {}
            if n_name:
                metrics_by_node[n_name] = {
                    "cpu_used": _parse_k8s_cpu_cores(usage.get("cpu")),
                    "mem_used_gib": _parse_k8s_memory_gib(usage.get("memory")),
                }
    except Exception:
        pass

    # 5) Real Live DCGM Exporter Telemetry via K8s API Pod Proxy
    dcgm_by_slot = _scrape_in_cluster_dcgm(host, port, token, ctx, timeout_s=2.5)
    dcgm_active = len(dcgm_by_slot) > 0

    # 6) Real Host-Network / Sysfs / nvidia-smi Node Probes from ConfigMap `gpu-platform-node-probes`
    probes_by_node = _load_in_cluster_node_probes(host, port, token, ctx, timeout_s=2.0)

    # 7) Real Longhorn per-node physical disk status (storageMaximum / storageAvailable / DiskPressure)
    lh_disks_by_node: dict[str, dict[str, Any]] = {}
    try:
        lh_raw = None
        for lh_path in ("/apis/longhorn.io/v1beta2/nodes", "/apis/longhorn.io/v1beta1/nodes"):
            try:
                lh_raw = json.loads(_k8s_get_text(host, port, token, ctx, lh_path, timeout_s=2.0))
                break
            except Exception:
                continue
        if isinstance(lh_raw, dict):
            for ln in list(lh_raw.get("items") or []):
                ln_name = str((ln.get("metadata") or {}).get("name") or "").strip()
                if not ln_name:
                    continue
                d_list: list[dict[str, Any]] = []
                for dk, dv in sorted(((ln.get("status") or {}).get("diskStatus") or {}).items()):
                    mx = round(float(dv.get("storageMaximum", 0) or 0) / (1024**3), 1)
                    av = round(float(dv.get("storageAvailable", 0) or 0) / (1024**3), 1)
                    sc_b = round(float(dv.get("storageScheduled", 0) or 0) / (1024**3), 1)
                    cond_map = {
                        c.get("type"): c
                        for c in list(dv.get("conditions") or [])
                        if isinstance(c, dict)
                    }
                    sc_c = cond_map.get("Schedulable") or {}
                    is_sc = str(sc_c.get("status", "True")) == "True"
                    rsn = str(sc_c.get("reason") or "")
                    d_list.append(
                        {
                            "name": str(dv.get("diskName") or dk),
                            "path": str(dv.get("diskPath") or ""),
                            "max_gib": mx,
                            "available_gib": av,
                            "scheduled_gib": sc_b,
                            "schedulable": is_sc,
                            "disk_pressure": (not is_sc)
                            and (
                                "pressure" in rsn.lower()
                                or "pressure" in str(sc_c.get("message", "")).lower()
                            ),
                        }
                    )
                lh_disks_by_node[ln_name] = {
                    "storage_total_gib": round(sum(d["max_gib"] for d in d_list), 1),
                    "storage_available_gib": round(sum(d["available_gib"] for d in d_list), 1),
                    "storage_schedulable_gib": round(
                        sum(d["available_gib"] for d in d_list if d["schedulable"]), 1
                    ),
                    "disk_pressure": any(d["disk_pressure"] for d in d_list),
                    "disks": d_list,
                }
    except Exception:
        pass

    parsed_nodes: list[dict[str, Any]] = []
    for item in list(data.get("items") or []):
        meta = item.get("metadata") or {}
        spec = item.get("spec") or {}
        status = item.get("status") or {}
        conds = {
            c.get("type"): c.get("status")
            for c in (status.get("conditions") or [])
            if isinstance(c, dict)
        }
        alloc = status.get("allocatable") or {}
        labels = meta.get("labels") or {}
        node_name = str(meta.get("name", "unknown"))
        cpu_cores = _parse_k8s_cpu_cores(alloc.get("cpu"))
        memory_gib = _parse_k8s_memory_gib(alloc.get("memory"))
        nm = metrics_by_node.get(node_name) or {}
        cpu_pct = (
            round(min(100.0, (nm.get("cpu_used", 0.0) / max(0.1, cpu_cores)) * 100.0), 1)
            if nm
            else 0.0
        )
        ram_pct = (
            round(min(100.0, (nm.get("mem_used_gib", 0.0) / max(0.1, memory_gib)) * 100.0), 1)
            if nm
            else 0.0
        )

        zone = str(
            labels.get("topology.kubernetes.io/zone")
            or labels.get("failure-domain.beta.kubernetes.io/zone")
            or (
                "gpu-compute"
                if (dra_by_node.get(node_name) or int(alloc.get("nvidia.com/gpu", 0) or 0) > 0)
                else "control-plane"
            )
        )
        machine = str(labels.get("nvidia.com/gpu.machine") or "").strip()
        is_cp = labels.get("node-role.kubernetes.io/control-plane") == "true"
        rack = str(
            labels.get("topology.kubernetes.io/rack")
            or labels.get("rack")
            or (machine if machine else ("control-plane" if is_cp else "lan-node"))
        )
        node_info = status.get("nodeInfo") or {}
        arch = str(node_info.get("architecture") or labels.get("kubernetes.io/arch") or "")
        internal_ip = ""
        for addr in list(status.get("addresses") or []):
            if isinstance(addr, dict) and addr.get("type") == "InternalIP":
                internal_ip = str(addr.get("address", ""))
                break

        node_pods = list(pods_by_node.get(node_name) or [])
        running_pods = [p for p in node_pods if p.get("phase") == "Running"]
        gpu_pods = [p for p in running_pods if int(p.get("gpus_requested", 0)) > 0]

        # Build GPU list from REAL DRA ResourceSlices first, falling back to legacy nvidia.com/gpu
        dra_devs = list(dra_by_node.get(node_name) or [])
        gpus_list: list[dict[str, Any]] = []
        if dra_devs:
            for idx, dev in enumerate(dra_devs):
                dcgm = dcgm_by_slot.get((node_name, idx)) or {}
                sku = str(
                    dev.get("product_name") or labels.get("nvidia.com/gpu.product") or "NVIDIA-GPU"
                ).replace(" ", "-")
                # VRAM: DCGM FB_USED+FB_FREE > DRA capacity.memory > NFD gpu.memory label > Unified ATS system memory
                dcgm_used_gib = round(float(dcgm.get("vram_used_mib", 0.0)) / 1024.0, 2)
                dcgm_free_gib = round(float(dcgm.get("vram_free_mib", 0.0)) / 1024.0, 2)
                if dcgm_used_gib + dcgm_free_gib > 0.5:
                    vram_tot = round(dcgm_used_gib + dcgm_free_gib, 1)
                elif float(dev.get("memory_gib", 0.0)) > 0:
                    vram_tot = round(float(dev["memory_gib"]), 1)
                elif labels.get("nvidia.com/gpu.memory"):
                    vram_tot = round(float(labels["nvidia.com/gpu.memory"]) / 1024.0, 1)
                elif dev.get("addressing_mode") == "ATS" and memory_gib > 0:
                    vram_tot = round(memory_gib, 1)
                else:
                    vram_tot = _infer_vram_gib(sku)

                claim = dra_claims_by_device.get((node_name, dev["name"]))
                pod_name = claim["pod"] if claim else ""
                team_ns = claim["namespace"] if claim else ""
                perf = lookup_gpu_perf(sku)
                gpus_list.append(
                    {
                        "gpu_index": idx,
                        "gpu_sku": sku,
                        "architecture": dev.get("architecture", ""),
                        "addressing_mode": dev.get("addressing_mode", ""),
                        "cuda_cc": dev.get("cuda_cc", ""),
                        "driver_version": dcgm.get("driver_version")
                        or dev.get("driver_version", ""),
                        "uuid": dcgm.get("uuid") or dev.get("uuid", ""),
                        "pci_bus_id": dcgm.get("pci_bus_id") or dev.get("pci_bus_id", ""),
                        "pcie_root": dev.get("pcie_root", ""),
                        "numa_node": dev.get("numa_node"),
                        "fp16_tflops": perf["fp16_tflops"],
                        "fp8_tflops": perf["fp8_tflops"],
                        "mem_bw_gbps": perf["mem_bw_gbps"],
                        "temp_c": float(dcgm.get("temp_c", 0.0)),
                        "power_w": float(dcgm.get("power_w", 0.0)),
                        "tdp_w": 280.0
                        if "TITAN" in sku.upper()
                        else (140.0 if "GB10" in sku.upper() else 350.0),
                        "sm_util_pct": float(dcgm.get("sm_util_pct", 0.0)),
                        "vram_used_gib": dcgm_used_gib,
                        "vram_total_gib": vram_tot,
                        "allocated": bool(pod_name),
                        "pod_name": pod_name,
                        "team": team_ns,
                        "xid_errors": list(dcgm.get("xid_errors") or []),
                        "ecc_dbe": int(dcgm.get("ecc_dbe", 0)),
                    }
                )
        else:
            gpu_cap = int(alloc.get("nvidia.com/gpu", 0) or 0)
            sku = str(labels.get("nvidia.com/gpu.product") or "NVIDIA-GPU")
            vram_gib = _infer_vram_gib(sku)
            pod_cursor = 0
            for i in range(gpu_cap):
                dcgm = dcgm_by_slot.get((node_name, i)) or {}
                pod_name = ""
                if pod_cursor < len(gpu_pods):
                    pod_name = str(gpu_pods[pod_cursor].get("name", ""))
                    pod_cursor += 1
                gpus_list.append(
                    {
                        "gpu_index": i,
                        "gpu_sku": sku,
                        "temp_c": float(dcgm.get("temp_c", 0.0)),
                        "power_w": float(dcgm.get("power_w", 0.0)),
                        "tdp_w": 350.0,
                        "sm_util_pct": float(dcgm.get("sm_util_pct", 0.0)),
                        "vram_used_gib": round(float(dcgm.get("vram_used_mib", 0.0)) / 1024.0, 2),
                        "vram_total_gib": vram_gib,
                        "allocated": bool(pod_name),
                        "pod_name": pod_name,
                        "xid_errors": list(dcgm.get("xid_errors") or []),
                        "ecc_dbe": int(dcgm.get("ecc_dbe", 0)),
                    }
                )

        # Build Inter-Node fabric strictly from REAL host-network probe (ZERO guessing from NFD labels!)
        node_probe = probes_by_node.get(node_name) or {}
        probe_ic = (
            node_probe.get("interconnect")
            if isinstance(node_probe.get("interconnect"), dict)
            else None
        )
        subnet_guess = _subnet_from_ip(internal_ip)
        if probe_ic and probe_ic.get("protocol"):
            sub = str(probe_ic.get("subnet_cidr") or subnet_guess)
            is_rdma = bool(probe_ic.get("rdma_enabled", False))
            bw_g = float(probe_ic.get("link_speed_gbps", 0.0) or 0.0)
            iface = str(probe_ic.get("interface") or "")
            interconnect = {
                "protocol": str(probe_ic["protocol"]),
                "interface": iface,
                "subnet_cidr": sub,
                "switch_id": str(
                    probe_ic.get("switch_id")
                    or (
                        "sw-rdma-active-01"
                        if is_rdma
                        else f"sw-eth-{sub.replace('/', '_') or 'lan'}"
                    )
                ),
                "switch_name": str(
                    probe_ic.get("switch_name")
                    or (
                        f"Active RDMA Switch ({probe_ic['protocol']})"
                        if is_rdma
                        else (f"Ethernet LAN ({sub})" if sub else "Ethernet LAN")
                    )
                ),
                "link_speed_gbps": bw_g,
                "rails": int(probe_ic.get("rails", 1)),
                "rdma_enabled": is_rdma,
                "observed": True,
                "tx_gbps": float(probe_ic.get("tx_gbps", 0.0) or 0.0),
                "rx_gbps": float(probe_ic.get("rx_gbps", 0.0) or 0.0),
            }
        else:
            interconnect = {
                "protocol": "Ethernet (Unprobed)",
                "interface": "",
                "subnet_cidr": subnet_guess,
                "switch_id": f"sw-eth-{subnet_guess.replace('/', '_')}"
                if subnet_guess
                else "sw-eth-unprobed",
                "switch_name": f"Ethernet LAN ({subnet_guess} · Unprobed)"
                if subnet_guess
                else "Cluster LAN (Unprobed)",
                "link_speed_gbps": 0.0,
                "rails": 1,
                "rdma_enabled": False,
                "observed": False,
                "tx_gbps": 0.0,
                "rx_gbps": 0.0,
            }

        if not gpus_list:
            nv_label = "Control Plane / CPU-Only" if is_cp else "CPU-Only"
            intra_mode = "cpu_only"
        elif len(gpus_list) == 1:
            if any(d.get("addressing_mode") == "ATS" for d in dra_devs):
                nv_label = "Single GPU · Unified Memory (ATS)"
                intra_mode = "single_gpu_unified"
            else:
                nv_label = "Single GPU · PCIe Direct"
                intra_mode = "single_gpu_pcie"
        else:
            nv_label = _infer_nvlink_fabric(gpus_list[0]["gpu_sku"], len(gpus_list))
            intra_mode = ""

        ephem_gib = round(_parse_k8s_memory_gib(alloc.get("ephemeral-storage")), 1)
        lh_st = lh_disks_by_node.get(node_name)
        st_tot = float(lh_st["storage_total_gib"]) if lh_st else ephem_gib
        st_avail = float(lh_st["storage_available_gib"]) if lh_st else ephem_gib
        st_sched = (
            float(lh_st["storage_schedulable_gib"])
            if lh_st
            else (0.0 if conds.get("DiskPressure") == "True" else ephem_gib)
        )
        st_press = bool(lh_st["disk_pressure"]) if lh_st else (conds.get("DiskPressure") == "True")
        st_disks = list(lh_st["disks"]) if lh_st else []

        parsed_nodes.append(
            {
                "node": node_name,
                "zone": zone,
                "rack": f"{rack} ({arch})" if arch else rack,
                "ready": conds.get("Ready") == "True",
                "cordoned": bool(spec.get("unschedulable", False)),
                "k8s_version": str(node_info.get("kubeletVersion", "")),
                "cpu_cores": cpu_cores,
                "memory_gib": memory_gib,
                "storage_total_gib": st_tot,
                "storage_available_gib": st_avail,
                "storage_schedulable_gib": st_sched,
                "disk_pressure": st_press,
                "disks": st_disks,
                "internal_ip": internal_ip,
                "nvlink_fabric": nv_label,
                "intra_mode": intra_mode,
                "observed_topo_matrix": node_probe.get("topo_matrix")
                if node_probe.get("observed")
                else None,
                "nic_affinity": node_probe.get("nic_affinity") or {},
                "interconnect": interconnect,
                "cpu_util_pct": cpu_pct,
                "ram_util_pct": ram_pct,
                "pods": running_pods[:30],
                "gpus": gpus_list,
            }
        )
    return {
        "in_cluster": True,
        "ok": True,
        "dcgm_live": dcgm_active,
        "dra_nodes": len(dra_by_node),
        "nodes_discovered": len(parsed_nodes),
        "nodes": parsed_nodes,
    }


class ClusterMonitorManager:
    """Real-time cluster node/GPU telemetry aggregator, Idle-GPU Zombie Radar, time-series history & alert center."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    @staticmethod
    def _normalize_cluster_id(cluster_id: str | None) -> str:
        raw = str(cluster_id or "").strip()
        if raw in {"", "in-cluster", "in-cluster-local", "kube-gpu-cloud"}:
            return "in-cluster-local"
        return raw

    def _state_key(self, tenant_id: str, cluster_id: str | None = None) -> str:
        cid = self._normalize_cluster_id(cluster_id)
        return tenant_id if cid == "in-cluster-local" else f"{tenant_id}::{cid}"

    def _default_state(self, tenant_id: str, cluster_id: str | None = None) -> dict[str, Any]:
        return {
            "tenant_id": tenant_id,
            "cluster_id": self._normalize_cluster_id(cluster_id),
            "nodes": [],
            "events": [],
            "pending_queue_depth": 0,
            "updated_at": None,
        }

    def get_raw_state(self, tenant_id: str, cluster_id: str | None = None) -> dict[str, Any]:
        saved = self._store.get(_NS_CLUSTER_STATE, self._state_key(tenant_id, cluster_id))
        return saved if saved is not None else self._default_state(tenant_id, cluster_id)

    def list_ingested_cluster_ids(self, tenant_id: str) -> list[str]:
        rows = self._store.list(_NS_CLUSTER_STATE, tenant_id=tenant_id)
        cids: list[str] = []
        for r in rows:
            if not list(r.get("nodes") or []):
                continue
            cid = self._normalize_cluster_id(r.get("cluster_id"))
            if cid not in cids:
                cids.append(cid)
        return cids

    def ingest_snapshot(
        self,
        *,
        tenant_id: str,
        cluster_id: str | None = None,
        nodes: list[dict[str, Any]] | None = None,
        dcgm_metrics_text: str | None = None,
        events: list[dict[str, Any]] | None = None,
        pending_queue_depth: int = 0,
        data_source: str = "telemetry_live",
        metrics_registry=None,
        notification_manager=None,
    ) -> dict[str, Any]:
        now_iso = datetime.now(UTC).isoformat()
        node_map: dict[str, dict[str, Any]] = {}

        for raw_n in list(nodes or []):
            n_name = str(raw_n.get("node", "")).strip()
            if not n_name:
                continue
            norm_gpus: list[dict[str, Any]] = []
            for idx, g in enumerate(list(raw_n.get("gpus") or [])):
                sku_str = str(g.get("gpu_sku", "NVIDIA-H100-80GB"))
                perf = lookup_gpu_perf(sku_str)
                g_obj: dict[str, Any] = {
                    "node": n_name,
                    "gpu_index": int(g.get("gpu_index", idx)),
                    "gpu_sku": sku_str,
                    "architecture": str(g.get("architecture", "")),
                    "addressing_mode": str(g.get("addressing_mode", "")),
                    "cuda_cc": str(g.get("cuda_cc", "")),
                    "driver_version": str(g.get("driver_version", "")),
                    "uuid": str(g.get("uuid", "")),
                    "pci_bus_id": str(g.get("pci_bus_id", "")),
                    "pcie_root": str(g.get("pcie_root", "")),
                    "numa_node": g.get("numa_node"),
                    "fp16_tflops": float(
                        g.get("fp16_tflops")
                        if g.get("fp16_tflops") is not None
                        else perf["fp16_tflops"]
                    ),
                    "fp8_tflops": float(
                        g.get("fp8_tflops")
                        if g.get("fp8_tflops") is not None
                        else perf["fp8_tflops"]
                    ),
                    "mem_bw_gbps": float(g.get("mem_bw_gbps") or perf["mem_bw_gbps"]),
                    "temp_c": round(float(g.get("temp_c", 0.0)), 1),
                    "power_w": round(float(g.get("power_w", 0.0)), 1),
                    "tdp_w": round(float(g.get("tdp_w") or perf.get("tdp_w") or 350.0), 1),
                    "sm_util_pct": round(float(g.get("sm_util_pct", 0.0)), 1),
                    "vram_used_gib": round(float(g.get("vram_used_gib", 0.0)), 2),
                    "vram_total_gib": round(float(g.get("vram_total_gib", 80.0)), 2),
                    "nvlink_gbps": round(
                        float(g.get("nvlink_gbps") or perf.get("nvlink_gbps") or 0.0), 1
                    ),
                    "mig_profile": str(g.get("mig_profile", "")),
                    "allocated": bool(g.get("allocated", bool(g.get("pod_name")))),
                    "pod_name": str(g.get("pod_name", "")),
                    "team": str(g.get("team", "")),
                    "owner": str(g.get("owner", "")),
                    "idle_minutes": round(float(g.get("idle_minutes", 0.0)), 1),
                    "xid_errors": [int(x) for x in (g.get("xid_errors") or [])],
                    "ecc_dbe": int(g.get("ecc_dbe", 0)),
                }
                g_obj["health_state"] = _classify_gpu_health(g_obj)
                norm_gpus.append(g_obj)
            first_sku = str(norm_gpus[0]["gpu_sku"]) if norm_gpus else ""
            node_map[n_name] = {
                "node": n_name,
                "zone": str(raw_n.get("zone") or "zone-default"),
                "rack": str(raw_n.get("rack") or "rack-default"),
                "ready": bool(raw_n.get("ready", True)),
                "cordoned": bool(raw_n.get("cordoned", False)),
                "quarantined": bool(raw_n.get("quarantined", False)),
                "k8s_version": str(raw_n.get("k8s_version") or ""),
                "cpu_cores": round(float(raw_n.get("cpu_cores", 0.0)), 1),
                "memory_gib": round(float(raw_n.get("memory_gib", 0.0)), 1),
                "storage_total_gib": round(float(raw_n.get("storage_total_gib", 0.0) or 0.0), 1),
                "storage_available_gib": round(
                    float(raw_n.get("storage_available_gib", 0.0) or 0.0), 1
                ),
                "storage_schedulable_gib": round(
                    float(
                        raw_n.get(
                            "storage_schedulable_gib",
                            raw_n.get("storage_available_gib", 0.0) or 0.0,
                        )
                        or 0.0
                    ),
                    1,
                ),
                "disk_pressure": bool(raw_n.get("disk_pressure", False)),
                "disks": list(raw_n.get("disks") or []),
                "internal_ip": str(raw_n.get("internal_ip") or ""),
                "nvlink_fabric": str(
                    raw_n.get("nvlink_fabric") or _infer_nvlink_fabric(first_sku, len(norm_gpus))
                ),
                "intra_mode": str(raw_n.get("intra_mode") or ""),
                "observed_topo_matrix": raw_n.get("observed_topo_matrix"),
                "nic_affinity": raw_n.get("nic_affinity") or {},
                "interconnect": _infer_inter_node_fabric(
                    first_sku, len(norm_gpus), raw_n.get("interconnect")
                ),
                "cpu_util_pct": round(float(raw_n.get("cpu_util_pct", 0.0)), 1),
                "ram_util_pct": round(float(raw_n.get("ram_util_pct", 0.0)), 1),
                "pods": list(raw_n.get("pods") or [])[:40],
                "gpus": norm_gpus,
            }

        # Preserve active persisted Smart GPU Allocations on snapshot ingestion so live K8s syncs NEVER flap allocated_gpus to 0!
        if data_source != "simulated_demo":
            norm_ing_cid = self._normalize_cluster_id(cluster_id)
            active_slots: dict[tuple[str, int], dict[str, Any]] = {}
            for a_rec in self._store.list("v4_0_smart_allocations", tenant_id=tenant_id):
                if str(a_rec.get("status", "")).lower() != "active":
                    continue
                if self._normalize_cluster_id(a_rec.get("cluster_id")) != norm_ing_cid:
                    continue
                for pl in list(a_rec.get("placements") or []):
                    pn = str(pl.get("node") or a_rec.get("node") or "")
                    if pn:
                        active_slots[(pn, int(pl.get("gpu_index", 0)))] = a_rec
            if active_slots:
                for n_name, n_obj in node_map.items():
                    for g_obj in list(n_obj.get("gpus") or []):
                        s_rec = active_slots.get((n_name, int(g_obj.get("gpu_index", 0))))
                        if s_rec is not None:
                            g_obj["allocated"] = True
                            g_obj["pod_name"] = g_obj.get("pod_name") or str(
                                s_rec.get("pod_name") or s_rec.get("workload_name") or ""
                            )
                            g_obj["owner"] = g_obj.get("owner") or str(s_rec.get("owner") or "")
                            g_obj["team"] = g_obj.get("team") or str(s_rec.get("team") or "default")
                            if s_rec.get("mig_profile") and not g_obj.get("mig_profile"):
                                g_obj["mig_profile"] = str(s_rec["mig_profile"])
                            g_obj["health_state"] = _classify_gpu_health(g_obj)

        # Merge raw Prometheus dcgm-exporter metrics if supplied!
        if dcgm_metrics_text and dcgm_metrics_text.strip():
            parsed_dcgm = parse_dcgm_prometheus_text(dcgm_metrics_text)
            for host, snap in parsed_dcgm.items():
                if host not in node_map:
                    node_map[host] = {
                        "node": host,
                        "ready": True,
                        "cordoned": bool(snap.get("quarantine_required", False)),
                        "quarantined": bool(snap.get("quarantine_required", False)),
                        "cpu_util_pct": 0.0,
                        "ram_util_pct": 0.0,
                        "gpus": [],
                    }
                if snap.get("quarantine_required"):
                    node_map[host]["quarantined"] = True
                if not node_map[host]["gpus"]:
                    g_obj = {
                        "node": host,
                        "gpu_index": 0,
                        "gpu_sku": "NVIDIA-H100-80GB",
                        "temp_c": round(float(snap.get("max_temp_c", 0.0)), 1),
                        "power_w": 250.0,
                        "tdp_w": 700.0,
                        "sm_util_pct": round(float(snap.get("avg_gpu_util_pct", 0.0)), 1),
                        "vram_used_gib": 0.0,
                        "vram_total_gib": 80.0,
                        "nvlink_gbps": 0.0,
                        "mig_profile": "",
                        "allocated": float(snap.get("avg_gpu_util_pct", 0.0)) > 0.0,
                        "pod_name": "",
                        "team": "",
                        "owner": "",
                        "idle_minutes": 0.0,
                        "xid_errors": [int(x) for x in (snap.get("xid_errors") or [])],
                        "ecc_dbe": int(snap.get("ecc_dbe_total", 0)),
                    }
                    g_obj["health_state"] = _classify_gpu_health(g_obj)
                    node_map[host]["gpus"].append(g_obj)

        norm_events: list[dict[str, Any]] = []
        for ev in list(events or [])[:100]:
            norm_events.append(
                {
                    "type": str(ev.get("type", "Warning")),
                    "reason": str(ev.get("reason", "Unknown")),
                    "object": str(ev.get("object", "")),
                    "node": str(ev.get("node", "")),
                    "message": str(ev.get("message", "")),
                    "timestamp": str(ev.get("timestamp") or now_iso),
                }
            )

        norm_cid = self._normalize_cluster_id(cluster_id)
        state_key = self._state_key(tenant_id, norm_cid)
        state = {
            "tenant_id": tenant_id,
            "cluster_id": norm_cid,
            "data_source": data_source,
            "nodes": sorted(node_map.values(), key=lambda x: str(x["node"])),
            "events": norm_events,
            "pending_queue_depth": max(0, int(pending_queue_depth)),
            "updated_at": now_iso,
        }

        with self._lock:
            self._store.put(_NS_CLUSTER_STATE, state_key, state, tenant_id=tenant_id)
            new_alerts = self._evaluate_alerts_locked(
                tenant_id=tenant_id,
                state=state,
                now_iso=now_iso,
                notification_manager=notification_manager,
            )
            overview = self._compute_overview(tenant_id, state)
            # Append to ring-buffer time-series history (keep last 120 points)
            hist_rec = self._store.get(_NS_CLUSTER_HISTORY, state_key) or {"points": []}
            pts: list[dict[str, Any]] = list(hist_rec.get("points") or [])
            pts.append(
                {
                    "ts": now_iso,
                    "avg_sm_util_pct": overview["avg_sm_util_pct"],
                    "vram_util_pct": overview["vram_util_pct"],
                    "used_vram_gib": overview["used_vram_gib"],
                    "total_vram_gib": overview["total_vram_gib"],
                    "allocated_gpus": overview["allocated_gpus"],
                    "free_gpus": overview["free_gpus"],
                    "healthy_gpus": overview["healthy_gpus"],
                    "warning_gpus": overview["warning_gpus"],
                    "faulty_gpus": overview["faulty_gpus"],
                    "total_gpus": overview["total_gpus"],
                    "avg_temp_c": overview["avg_temp_c"],
                    "total_power_kw": overview["total_power_kw"],
                    "total_power_watts": overview["total_power_watts"],
                    "ib_tx_gbps": overview["ib_tx_gbps"],
                    "ib_rx_gbps": overview["ib_rx_gbps"],
                    "eth_gbps": overview["eth_gbps"],
                    "nvlink_agg_gbps": overview["nvlink_agg_gbps"],
                    "pending_queue_depth": overview["pending_queue_depth"],
                    "active_alerts": overview["active_alerts_count"],
                }
            )
            self._store.put(
                _NS_CLUSTER_HISTORY,
                state_key,
                {"tenant_id": tenant_id, "cluster_id": norm_cid, "points": pts[-240:]},
                tenant_id=tenant_id,
            )
            # Persist per-node & per-GPU time-series points for Grafana-style click-to-drill-down (v4.5.0+)
            nodes_list: list[dict[str, Any]] = list(state.get("nodes") or [])  # type: ignore[call-overload]
            for n_rec in nodes_list:
                n_key = (
                    f"{tenant_id}::{n_rec['node']}"
                    if norm_cid == "in-cluster-local"
                    else f"{tenant_id}::{norm_cid}::{n_rec['node']}"
                )
                nh = self._store.get(_NS_NODE_HISTORY, n_key) or {"points": []}
                n_pts: list[dict[str, Any]] = list(nh.get("points") or [])
                gpu_samples: list[dict[str, Any]] = []
                for g_rec in list(n_rec.get("gpus") or []):
                    vt = float(g_rec.get("vram_total_gib", 0.0) or 0.0)
                    vu = float(g_rec.get("vram_used_gib", 0.0) or 0.0)
                    gpu_samples.append(
                        {
                            "gpu_index": int(g_rec.get("gpu_index", 0)),
                            "gpu_sku": str(g_rec.get("gpu_sku", "")),
                            "sm_util_pct": float(g_rec.get("sm_util_pct", 0.0)),
                            "vram_used_gib": round(vu, 2),
                            "vram_total_gib": round(vt, 2),
                            "vram_util_pct": round((vu / vt) * 100.0, 1) if vt > 0 else 0.0,
                            "temp_c": float(g_rec.get("temp_c", 0.0)),
                            "power_w": float(g_rec.get("power_w", 0.0)),
                            "allocated": bool(g_rec.get("allocated", False)),
                        }
                    )
                n_pts.append(
                    {
                        "ts": now_iso,
                        "cpu_util_pct": float(n_rec.get("cpu_util_pct", 0.0)),
                        "ram_util_pct": float(n_rec.get("ram_util_pct", 0.0)),
                        "gpus": gpu_samples,
                    }
                )
                self._store.put(
                    _NS_NODE_HISTORY,
                    n_key,
                    {"tenant_id": tenant_id, "node": n_rec["node"], "points": n_pts[-240:]},
                    tenant_id=tenant_id,
                )

        if metrics_registry is not None and hasattr(metrics_registry, "set_cluster_monitor_gauges"):
            metrics_registry.set_cluster_monitor_gauges(
                total_gpus=overview["total_gpus"],
                allocated_gpus=overview["allocated_gpus"],
                avg_sm_util_pct=overview["avg_sm_util_pct"],
                total_power_watts=overview["total_power_watts"],
                active_alerts=overview["active_alerts_count"],
            )

        return {"overview": overview, "new_alerts": new_alerts}

    def _evaluate_alerts_locked(
        self,
        *,
        tenant_id: str,
        state: dict[str, Any],
        now_iso: str,
        notification_manager=None,
    ) -> list[dict[str, Any]]:
        created: list[dict[str, Any]] = []
        existing = self._store.list(_NS_CLUSTER_ALERTS, tenant_id=tenant_id)
        active_sigs = {
            f"{a.get('rule')}|{a.get('target')}"
            for a in existing
            if a.get("status") in {"Active", "Acknowledged"}
        }

        def _emit(rule: str, severity: str, target: str, message: str) -> None:
            sig = f"{rule}|{target}"
            if sig in active_sigs:
                return
            alert_id = f"alt_{uuid4().hex[:12]}"
            rec = {
                "id": alert_id,
                "tenant_id": tenant_id,
                "rule": rule,
                "severity": severity,
                "target": target,
                "message": message,
                "status": "Active",
                "acknowledged_by": None,
                "created_at": now_iso,
                "updated_at": now_iso,
            }
            self._store.put(_NS_CLUSTER_ALERTS, alert_id, rec, tenant_id=tenant_id)
            active_sigs.add(sig)
            created.append(rec)
            if notification_manager is not None and hasattr(notification_manager, "dispatch_event"):
                notification_manager.dispatch_event(
                    tenant_id=tenant_id,
                    event_type="job.failed",
                    message=f"[{severity.upper()}] {target}: {message}",
                )

        for n in state.get("nodes") or []:
            n_name = str(n["node"])
            if not n.get("ready", True):
                _emit("NodeNotReady", "critical", n_name, f"Node '{n_name}' is NotReady.")
            if bool(n.get("disk_pressure", False)):
                _emit(
                    "NodeDiskPressure",
                    "warning",
                    n_name,
                    f"Node '{n_name}' has DiskPressure (schedulable free={n.get('storage_schedulable_gib', 0.0)} GiB).",
                )
            for g in n.get("gpus") or []:
                tgt = f"{n_name}/gpu-{g['gpu_index']}"
                if g.get("xid_errors"):
                    _emit(
                        "GpuXidFatalError",
                        "critical",
                        tgt,
                        f"Fatal NVIDIA XID errors: {g['xid_errors']}",
                    )
                if int(g.get("ecc_dbe", 0)) > 0:
                    _emit(
                        "GpuEccDbeError",
                        "critical",
                        tgt,
                        f"Uncorrectable ECC DBE count={g['ecc_dbe']}",
                    )
                if float(g.get("temp_c", 0.0)) >= 85.0:
                    _emit(
                        "GpuHighTemperature",
                        "warning",
                        tgt,
                        f"GPU temperature reached {g['temp_c']}°C",
                    )
                if (
                    g.get("health_state") == "IdleWarning"
                    and float(g.get("idle_minutes", 0.0)) >= 30.0
                ):
                    _emit(
                        "GpuAllocatedIdleWaste",
                        "warning",
                        tgt,
                        f"Allocated pod '{g.get('pod_name') or 'unknown'}' idle for {g['idle_minutes']}m (SM={g['sm_util_pct']}%)",
                    )
        return created

    def _compute_overview(self, tenant_id: str, state: dict[str, Any]) -> dict[str, Any]:
        nodes = list(state.get("nodes") or [])
        all_gpus = [g for n in nodes for g in (n.get("gpus") or [])]
        total_gpus = len(all_gpus)
        allocated_gpus = sum(1 for g in all_gpus if g.get("allocated"))
        idle_alloc = sum(1 for g in all_gpus if g.get("health_state") == "IdleWarning")
        thermal_warn = sum(1 for g in all_gpus if g.get("health_state") == "ThermalWarning")
        faulty_gpus = sum(1 for g in all_gpus if g.get("health_state") == "CriticalFault")
        warning_gpus = idle_alloc + thermal_warn
        healthy_gpus = sum(1 for g in all_gpus if g.get("health_state") == "Healthy")
        total_vram_gib = round(sum(float(g.get("vram_total_gib", 0.0)) for g in all_gpus), 1)
        used_vram_gib = round(sum(float(g.get("vram_used_gib", 0.0)) for g in all_gpus), 1)
        vram_util_pct = (
            round((used_vram_gib / total_vram_gib) * 100.0, 1) if total_vram_gib > 0 else 0.0
        )
        avg_sm = round(
            sum(float(g.get("sm_util_pct", 0.0)) for g in all_gpus) / max(1, total_gpus), 1
        )
        avg_temp = round(sum(float(g.get("temp_c", 0.0)) for g in all_gpus) / max(1, total_gpus), 1)
        total_power_w = round(sum(float(g.get("power_w", 0.0)) for g in all_gpus), 1)
        ib_tx = 0.0
        ib_rx = 0.0
        eth_bw = 0.0
        rdma_nodes = 0
        for n in nodes:
            ic = n.get("interconnect") or {}
            if (
                ic.get("rdma_enabled")
                or "IB" in str(ic.get("protocol", "")).upper()
                or "INFINIBAND" in str(ic.get("protocol", "")).upper()
            ):
                rdma_nodes += 1
                ib_tx += float(ic.get("tx_gbps", 0.0))
                ib_rx += float(ic.get("rx_gbps", 0.0))
            else:
                eth_bw += float(ic.get("tx_gbps", 0.0)) + float(ic.get("rx_gbps", 0.0))
        nvlink_agg = round(sum(float(g.get("nvlink_gbps", 0.0)) for g in all_gpus), 1)
        alerts = self._store.list(_NS_CLUSTER_ALERTS, tenant_id=tenant_id)
        active_alerts = sum(1 for a in alerts if a.get("status") == "Active")

        return {
            "total_nodes": len(nodes),
            "ready_nodes": sum(1 for n in nodes if n.get("ready", True)),
            "cordoned_nodes": sum(1 for n in nodes if n.get("cordoned", False)),
            "quarantined_nodes": sum(1 for n in nodes if n.get("quarantined", False)),
            "rdma_nodes": rdma_nodes,
            "total_gpus": total_gpus,
            "allocated_gpus": allocated_gpus,
            "free_gpus": max(0, total_gpus - allocated_gpus),
            "healthy_gpus": healthy_gpus,
            "warning_gpus": warning_gpus,
            "idle_allocated_gpus": idle_alloc,
            "thermal_warning_gpus": thermal_warn,
            "faulty_gpus": faulty_gpus,
            "total_vram_gib": total_vram_gib,
            "used_vram_gib": used_vram_gib,
            "vram_util_pct": vram_util_pct,
            "avg_sm_util_pct": avg_sm,
            "avg_temp_c": avg_temp,
            "total_power_watts": total_power_w,
            "total_power_kw": round(total_power_w / 1000.0, 2),
            "ib_tx_gbps": round(ib_tx, 1),
            "ib_rx_gbps": round(ib_rx, 1),
            "eth_gbps": round(eth_bw, 1),
            "nvlink_agg_gbps": nvlink_agg,
            "pending_queue_depth": int(state.get("pending_queue_depth", 0)),
            "active_alerts_count": active_alerts,
            "recent_events_count": len(state.get("events") or []),
            "updated_at": state.get("updated_at"),
        }

    def overview(self, tenant_id: str, cluster_id: str | None = None) -> dict[str, Any]:
        raw = self.get_raw_state(tenant_id, cluster_id=cluster_id)
        norm_cid = self._normalize_cluster_id(cluster_id)
        active_slots: dict[tuple[str, int], dict[str, Any]] = {}
        for a_rec in self._store.list("v4_0_smart_allocations", tenant_id=tenant_id):
            if str(a_rec.get("status", "")).lower() != "active":
                continue
            if self._normalize_cluster_id(a_rec.get("cluster_id")) != norm_cid:
                continue
            for pl in list(a_rec.get("placements") or []):
                pn = str(pl.get("node") or a_rec.get("node") or "")
                if pn:
                    active_slots[(pn, int(pl.get("gpu_index", 0)))] = a_rec
        if active_slots and raw.get("nodes"):
            raw = dict(raw)
            merged_nodes: list[dict[str, Any]] = []
            for n in list(raw.get("nodes") or []):
                n_copy = dict(n)
                n_name = str(n_copy.get("node", ""))
                g_out: list[dict[str, Any]] = []
                for g in list(n_copy.get("gpus") or []):
                    g_copy = dict(g)
                    s_rec = active_slots.get((n_name, int(g_copy.get("gpu_index", 0))))
                    if s_rec is not None:
                        g_copy["allocated"] = True
                        g_copy["pod_name"] = g_copy.get("pod_name") or str(
                            s_rec.get("pod_name") or ""
                        )
                        g_copy["owner"] = g_copy.get("owner") or str(s_rec.get("owner") or "")
                        g_copy["health_state"] = _classify_gpu_health(g_copy)
                    g_out.append(g_copy)
                n_copy["gpus"] = g_out
                merged_nodes.append(n_copy)
            raw["nodes"] = merged_nodes
        return self._compute_overview(tenant_id, raw)

    def list_nodes(self, tenant_id: str, cluster_id: str | None = None) -> list[dict[str, Any]]:
        return list(self.get_raw_state(tenant_id, cluster_id=cluster_id).get("nodes") or [])

    def list_gpus(self, tenant_id: str, cluster_id: str | None = None) -> list[dict[str, Any]]:
        nodes = self.list_nodes(tenant_id, cluster_id=cluster_id)
        return [g for n in nodes for g in (n.get("gpus") or [])]

    def idle_gpu_radar(
        self,
        tenant_id: str,
        *,
        max_sm_util_pct: float = 5.0,
        min_idle_minutes: float = 15.0,
        cluster_id: str | None = None,
    ) -> dict[str, Any]:
        gpus = self.list_gpus(tenant_id, cluster_id=cluster_id)
        idle_items: list[dict[str, Any]] = []
        total_waste_uc_hr = 0
        for g in gpus:
            if (
                g.get("allocated")
                and float(g.get("sm_util_pct", 0.0)) <= max_sm_util_pct
                and float(g.get("idle_minutes", 0.0)) >= min_idle_minutes
            ):
                rate = _SKU_HOURLY_MICROCREDITS.get(str(g.get("gpu_sku", "")), 2000)
                total_waste_uc_hr += rate
                idle_items.append(
                    {
                        "node": g["node"],
                        "gpu_index": g["gpu_index"],
                        "gpu_sku": g["gpu_sku"],
                        "pod_name": g.get("pod_name", ""),
                        "team": g.get("team", "unassigned"),
                        "owner": g.get("owner", "unknown"),
                        "sm_util_pct": g["sm_util_pct"],
                        "vram_used_gib": g["vram_used_gib"],
                        "idle_minutes": g["idle_minutes"],
                        "estimated_waste_microcredits_per_hr": rate,
                    }
                )
        idle_items.sort(key=lambda x: float(x["idle_minutes"]), reverse=True)
        return {
            "idle_gpu_count": len(idle_items),
            "estimated_total_waste_microcredits_per_hr": total_waste_uc_hr,
            "items": idle_items,
        }

    def history(self, tenant_id: str, cluster_id: str | None = None) -> list[dict[str, Any]]:
        rec = self._store.get(_NS_CLUSTER_HISTORY, self._state_key(tenant_id, cluster_id)) or {}
        return list(rec.get("points") or [])

    def node_history(
        self,
        tenant_id: str,
        node_name: str,
        *,
        limit: int = 90,
        gpu_index: int | None = None,
        cluster_id: str | None = None,
    ) -> dict[str, Any]:
        """Return recent Prometheus/Grafana-style per-server & per-GPU time-series history."""
        norm_cid = self._normalize_cluster_id(cluster_id)
        n_key = (
            f"{tenant_id}::{node_name}"
            if norm_cid == "in-cluster-local"
            else f"{tenant_id}::{norm_cid}::{node_name}"
        )
        rec = self._store.get(_NS_NODE_HISTORY, n_key) or {}
        raw_pts: list[dict[str, Any]] = list(rec.get("points") or [])[-max(1, int(limit)) :]

        # Current live snapshot for this node (for hardware specs + fallback single point)
        state = self.get_raw_state(tenant_id, cluster_id=cluster_id)
        cur_node = next(
            (n for n in (state.get("nodes") or []) if str(n.get("node", "")) == node_name),
            None,
        )
        if not raw_pts and cur_node is not None:
            raw_pts = [
                {
                    "ts": str(state.get("updated_at") or datetime.now(UTC).isoformat()),
                    "cpu_util_pct": float(cur_node.get("cpu_util_pct", 0.0)),
                    "ram_util_pct": float(cur_node.get("ram_util_pct", 0.0)),
                    "gpus": [
                        {
                            "gpu_index": int(g.get("gpu_index", 0)),
                            "gpu_sku": str(g.get("gpu_sku", "")),
                            "sm_util_pct": float(g.get("sm_util_pct", 0.0)),
                            "vram_used_gib": float(g.get("vram_used_gib", 0.0)),
                            "vram_total_gib": float(g.get("vram_total_gib", 0.0)),
                            "vram_util_pct": round(
                                (
                                    float(g.get("vram_used_gib", 0.0))
                                    / max(0.1, float(g.get("vram_total_gib", 1.0)))
                                )
                                * 100.0,
                                1,
                            )
                            if float(g.get("vram_total_gib", 0.0)) > 0
                            else 0.0,
                            "temp_c": float(g.get("temp_c", 0.0)),
                            "power_w": float(g.get("power_w", 0.0)),
                            "allocated": bool(g.get("allocated", False)),
                        }
                        for g in list(cur_node.get("gpus") or [])
                    ],
                }
            ]

        # Pivot into per-GPU series for instant click-to-drill-down charts
        gpu_series: dict[str, list[dict[str, Any]]] = {}
        host_series: list[dict[str, Any]] = []
        for pt in raw_pts:
            ts = str(pt.get("ts") or "")
            host_series.append(
                {
                    "ts": ts,
                    "cpu_util_pct": float(pt.get("cpu_util_pct", 0.0)),
                    "ram_util_pct": float(pt.get("ram_util_pct", 0.0)),
                }
            )
            for gs in list(pt.get("gpus") or []):
                idx = int(gs.get("gpu_index", 0))
                if gpu_index is not None and idx != int(gpu_index):
                    continue
                gpu_series.setdefault(str(idx), []).append(
                    {
                        "ts": ts,
                        "gpu_index": idx,
                        "gpu_sku": str(gs.get("gpu_sku", "")),
                        "sm_util_pct": float(gs.get("sm_util_pct", 0.0)),
                        "vram_used_gib": float(gs.get("vram_used_gib", 0.0)),
                        "vram_total_gib": float(gs.get("vram_total_gib", 0.0)),
                        "vram_util_pct": float(gs.get("vram_util_pct", 0.0)),
                        "temp_c": float(gs.get("temp_c", 0.0)),
                        "power_w": float(gs.get("power_w", 0.0)),
                        "allocated": bool(gs.get("allocated", False)),
                    }
                )

        return {
            "node": node_name,
            "sample_count": len(raw_pts),
            "host_series": host_series,
            "gpu_series": gpu_series,
            "current_node": cur_node,
        }

    def save_node_probe(
        self, *, tenant_id: str, node: str, probe: dict[str, Any]
    ) -> dict[str, Any]:
        """Persist observed sysfs NIC / active IB port / nvidia-smi topo -m probe for a node."""
        n_name = str(node or probe.get("node") or "").strip()
        if not n_name:
            raise ValueError("node name is required")
        rec = {
            "node": n_name,
            "tenant_id": tenant_id,
            "interconnect": probe.get("interconnect"),
            "topo_matrix": probe.get("topo_matrix") or [],
            "nic_affinity": probe.get("nic_affinity") or {},
            "gpu_specs": probe.get("gpu_specs") or [],
            "observed": True,
            "probed_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_NODE_PROBES, f"{tenant_id}::{n_name}", rec, tenant_id=tenant_id)
        return rec

    def list_node_probes(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_NODE_PROBES, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("node", "")))
        return rows

    def list_events(self, tenant_id: str, cluster_id: str | None = None) -> list[dict[str, Any]]:
        return list(self.get_raw_state(tenant_id, cluster_id=cluster_id).get("events") or [])

    def list_alerts(self, tenant_id: str, *, status: str | None = None) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_CLUSTER_ALERTS, tenant_id=tenant_id)
        if status:
            rows = [r for r in rows if r.get("status") == status]
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows

    def update_alert_status(
        self, *, tenant_id: str, alert_id: str, actor: str, new_status: str
    ) -> dict[str, Any]:
        with self._lock:
            rec = self._store.get(_NS_CLUSTER_ALERTS, alert_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                raise KeyError(f"Alert '{alert_id}' not found")
            rec["status"] = new_status
            if new_status == "Acknowledged":
                rec["acknowledged_by"] = actor
            rec["updated_at"] = datetime.now(UTC).isoformat()
            self._store.put(_NS_CLUSTER_ALERTS, alert_id, rec, tenant_id=tenant_id)
            return rec

    def build_topology(
        self,
        tenant_id: str,
        *,
        cluster_id: str | None = None,
        cluster_meta: dict[str, Any] | None = None,
        smart_allocator_manager=None,
        include_k8s_live: bool = False,
    ) -> dict[str, Any]:
        """Build hierarchical Cluster -> Zone/Rack -> Node -> GPU/MIG/Pod topology map."""
        norm_cid = self._normalize_cluster_id(cluster_id)
        state = self.get_raw_state(tenant_id, cluster_id=cluster_id)
        stored_nodes = [dict(n) for n in list(state.get("nodes") or [])]
        k8s_info: dict[str, Any] = {"in_cluster": False, "ok": False, "nodes_discovered": 0}
        stored_src = str(
            state.get("data_source") or ("telemetry_live" if stored_nodes else "empty")
        )
        source = stored_src

        node_by_name: dict[str, dict[str, Any]] = {str(n["node"]): dict(n) for n in stored_nodes}

        if include_k8s_live and stored_src != "simulated_demo" and norm_cid == "in-cluster-local":
            polled = poll_in_cluster_k8s_nodes()
            k8s_info = {
                "in_cluster": bool(polled.get("in_cluster", False)),
                "ok": bool(polled.get("ok", False)),
                "dcgm_live": bool(polled.get("dcgm_live", False)),
                "dra_nodes": int(polled.get("dra_nodes", 0)),
                "nodes_discovered": int(polled.get("nodes_discovered", 0)),
                "reason": polled.get("reason", ""),
            }
            if polled.get("ok") and polled.get("nodes"):
                # Real K8s nodes are authoritative when running live inside a cluster!
                node_by_name = {str(kn["node"]): dict(kn) for kn in list(polled["nodes"])}
                source = "k8s_dra_dcgm_live" if polled.get("dcgm_live") else "k8s_live"

        # Merge any direct host probes persisted via POST /api/v1/cluster-monitor/nodes/probe
        saved_probes = {
            str(p.get("node", "")): p
            for p in self._store.list(_NS_NODE_PROBES, tenant_id=tenant_id)
            if p.get("node")
        }
        for n_name, p_rec in saved_probes.items():
            if n_name in node_by_name:
                cur_ic = node_by_name[n_name].get("interconnect") or {}
                if not cur_ic.get("observed") and isinstance(p_rec.get("interconnect"), dict):
                    node_by_name[n_name]["interconnect"] = dict(p_rec["interconnect"])
                if not node_by_name[n_name].get("observed_topo_matrix") and p_rec.get(
                    "topo_matrix"
                ):
                    node_by_name[n_name]["observed_topo_matrix"] = p_rec["topo_matrix"]
                if not node_by_name[n_name].get("nic_affinity") and p_rec.get("nic_affinity"):
                    node_by_name[n_name]["nic_affinity"] = p_rec["nic_affinity"]

        # Merge active Smart GPU Allocator reservations onto exact (node, gpu_index) slots for this cluster
        active_allocs: list[dict[str, Any]] = []
        alloc_by_slot: dict[tuple[str, int], dict[str, Any]] = {}
        if smart_allocator_manager is not None and hasattr(
            smart_allocator_manager, "list_allocations"
        ):
            all_active = smart_allocator_manager.list_allocations(tenant_id, status="Active")
            active_allocs = [
                a for a in all_active if self._normalize_cluster_id(a.get("cluster_id")) == norm_cid
            ]
            for a in active_allocs:
                for p in list(a.get("placements") or []):
                    alloc_by_slot[(str(p.get("node", "")), int(p.get("gpu_index", 0)))] = a

        zones_map: dict[str, dict[str, Any]] = {}
        all_nodes_out: list[dict[str, Any]] = []
        for n_name in sorted(node_by_name.keys()):
            n = dict(node_by_name[n_name])
            zone_name = str(n.get("zone") or "zone-default")
            rack_name = str(n.get("rack") or "rack-default")
            gpus_out: list[dict[str, Any]] = []
            for idx, raw_g in enumerate(list(n.get("gpus") or [])):
                g = dict(raw_g)
                g_idx = int(g.get("gpu_index", idx))
                slot_alloc = alloc_by_slot.get((n_name, g_idx))
                if slot_alloc is not None:
                    g["allocated"] = True
                    g["smart_allocation_id"] = slot_alloc.get("id", "")
                    g["pod_name"] = (
                        g.get("pod_name")
                        or slot_alloc.get("pod_name")
                        or slot_alloc.get("workload_name", "")
                    )
                    g["owner"] = g.get("owner") or slot_alloc.get("owner", "")
                    g["team"] = g.get("team") or slot_alloc.get("team", "")
                    if slot_alloc.get("mig_profile") and not g.get("mig_profile"):
                        g["mig_profile"] = str(slot_alloc["mig_profile"])
                v_tot = float(g.get("vram_total_gib", 80.0) or 80.0)
                v_used = float(g.get("vram_used_gib", 0.0) or 0.0)
                g["vram_util_pct"] = round((v_used / v_tot) * 100.0, 1) if v_tot > 0 else 0.0
                g["health_state"] = _classify_gpu_health(g)
                mig = str(g.get("mig_profile") or "")
                g["mig_slices"] = (
                    [{"profile": mig, "workload": g.get("pod_name", ""), "active": True}]
                    if mig
                    else []
                )
                gpus_out.append(g)

            gpu_cnt = len(gpus_out)
            alloc_cnt = sum(1 for g in gpus_out if g.get("allocated"))
            sku_summary = str(gpus_out[0]["gpu_sku"]) if gpus_out else "CPU-Only"
            nv_fab = str(n.get("nvlink_fabric") or _infer_nvlink_fabric(sku_summary, gpu_cnt))
            interconnect = _infer_inter_node_fabric(sku_summary, gpu_cnt, n.get("interconnect"))
            intra_topo = _build_intra_node_topology(
                gpus=gpus_out,
                nvlink_fabric=nv_fab,
                intra_mode=str(n.get("intra_mode") or "") or None,
                observed_topo_matrix=n.get("observed_topo_matrix"),
                nic_affinity=n.get("nic_affinity"),
            )
            node_out = {
                "node": n_name,
                "zone": zone_name,
                "rack": rack_name,
                "status": (
                    "Quarantined"
                    if n.get("quarantined")
                    else (
                        "Cordoned"
                        if n.get("cordoned")
                        else ("Ready" if n.get("ready", True) else "NotReady")
                    )
                ),
                "ready": bool(n.get("ready", True)),
                "cordoned": bool(n.get("cordoned", False)),
                "quarantined": bool(n.get("quarantined", False)),
                "k8s_version": str(n.get("k8s_version") or ""),
                "cpu_cores": float(n.get("cpu_cores", 0.0)),
                "memory_gib": float(n.get("memory_gib", 0.0)),
                "storage_total_gib": float(n.get("storage_total_gib", 0.0)),
                "storage_available_gib": float(n.get("storage_available_gib", 0.0)),
                "storage_schedulable_gib": float(n.get("storage_schedulable_gib", 0.0)),
                "disk_pressure": bool(n.get("disk_pressure", False)),
                "disks": list(n.get("disks") or []),
                "internal_ip": str(n.get("internal_ip") or ""),
                "nvlink_fabric": nv_fab,
                "intra_mode": intra_topo["mode"],
                "interconnect": interconnect,
                "intra_topology": intra_topo,
                "cpu_util_pct": float(n.get("cpu_util_pct", 0.0)),
                "ram_util_pct": float(n.get("ram_util_pct", 0.0)),
                "gpu_sku": sku_summary,
                "gpu_count": gpu_cnt,
                "allocated_gpus": alloc_cnt,
                "free_gpus": max(0, gpu_cnt - alloc_cnt),
                "avg_sm_util_pct": round(
                    sum(float(g.get("sm_util_pct", 0.0)) for g in gpus_out) / max(1, gpu_cnt), 1
                ),
                "avg_temp_c": round(
                    sum(float(g.get("temp_c", 0.0)) for g in gpus_out) / max(1, gpu_cnt), 1
                ),
                "total_power_watts": round(sum(float(g.get("power_w", 0.0)) for g in gpus_out), 1),
                "pods": list(n.get("pods") or []),
                "gpus": gpus_out,
            }
            all_nodes_out.append(node_out)
            z = zones_map.setdefault(
                zone_name,
                {
                    "zone": zone_name,
                    "node_count": 0,
                    "total_gpus": 0,
                    "allocated_gpus": 0,
                    "nodes": [],
                },
            )
            z["nodes"].append(node_out)
            z["node_count"] += 1
            z["total_gpus"] += gpu_cnt
            z["allocated_gpus"] += alloc_cnt

        # Build Inter-Node Spine/Leaf Switch & Link Graph (honest: IB/RDMA only if observed!)
        switches_map: dict[str, dict[str, Any]] = {}
        inter_links: list[dict[str, Any]] = []
        for n_out in all_nodes_out:
            ic = n_out["interconnect"]
            sw_id = str(ic.get("switch_id") or "sw-eth-lan-01")
            is_ib = (
                bool(ic.get("rdma_enabled")) or "INFINIBAND" in str(ic.get("protocol", "")).upper()
            )
            if sw_id not in switches_map:
                subnet = str(ic.get("subnet_cidr") or "")
                sw_name = str(ic.get("switch_name") or "").strip()
                if not sw_name:
                    if is_ib:
                        sw_name = f"InfiniBand / RDMA Switch ({ic['protocol']})"
                    elif subnet:
                        sw_name = f"Ethernet LAN ({subnet})"
                    elif not ic.get("observed", True) or float(ic.get("link_speed_gbps", 0.0)) <= 0:
                        sw_name = "Ethernet LAN (Speed Unprobed)"
                    else:
                        sw_name = "Ethernet Data Switch"
                switches_map[sw_id] = {
                    "id": sw_id,
                    "name": sw_name,
                    "protocol": ic["protocol"],
                    "max_port_gbps": ic["link_speed_gbps"],
                    "rdma_enabled": is_ib,
                    "observed": bool(ic.get("observed", True)),
                    "connected_nodes": 0,
                    "total_tx_gbps": 0.0,
                    "total_rx_gbps": 0.0,
                }
            switches_map[sw_id]["max_port_gbps"] = max(
                float(switches_map[sw_id]["max_port_gbps"]), float(ic.get("link_speed_gbps", 0.0))
            )
            switches_map[sw_id]["connected_nodes"] += 1
            switches_map[sw_id]["total_tx_gbps"] = round(
                switches_map[sw_id]["total_tx_gbps"] + float(ic.get("tx_gbps", 0.0)), 1
            )
            switches_map[sw_id]["total_rx_gbps"] = round(
                switches_map[sw_id]["total_rx_gbps"] + float(ic.get("rx_gbps", 0.0)), 1
            )
            inter_links.append(
                {
                    "id": f"link-{sw_id}-{n_out['node']}",
                    "source": sw_id,
                    "target": n_out["node"],
                    "protocol": ic["protocol"],
                    "interface": ic.get("interface", ""),
                    "subnet_cidr": ic.get("subnet_cidr", ""),
                    "bandwidth_gbps": ic["link_speed_gbps"],
                    "rails": ic["rails"],
                    "rdma_enabled": ic["rdma_enabled"],
                    "observed": bool(ic.get("observed", True)),
                    "tx_gbps": ic["tx_gbps"],
                    "rx_gbps": ic["rx_gbps"],
                    "util_pct": ic["util_pct"],
                    "status": "Active" if n_out["ready"] else "Degraded",
                }
            )

        overview = self._compute_overview(
            tenant_id,
            {
                "nodes": all_nodes_out,
                "events": state.get("events") or [],
                "pending_queue_depth": state.get("pending_queue_depth", 0),
                "updated_at": state.get("updated_at") or datetime.now(UTC).isoformat(),
            },
        )
        cls_id = (cluster_meta or {}).get("id") or (cluster_id or "")
        cls_name = (cluster_meta or {}).get("name") or (
            str(cluster_id)
            if cluster_id
            else os.environ.get("GPU_PLATFORM_CLUSTER_NAME", "kube-gpu-cloud")
        )
        return {
            "cluster": {
                "id": cls_id,
                "name": cls_name,
                "server": (cluster_meta or {}).get("server", ""),
                "source": source,
                "is_simulated": source == "simulated_demo",
                "synced_at": datetime.now(UTC).isoformat(),
                "active_smart_allocations": len(active_allocs),
                **overview,
            },
            "fabric_switches": list(switches_map.values()),
            "inter_node_links": inter_links,
            "zones": [zones_map[k] for k in sorted(zones_map.keys())],
            "k8s_sync": k8s_info,
            "history": self.history(tenant_id, cluster_id=cluster_id)[-60:],
        }

    def sample_live_tick(
        self,
        tenant_id: str,
        *,
        auto_bootstrap: bool = False,
        prefer_k8s_live: bool = True,
        metrics_registry=None,
    ) -> dict[str, Any]:
        """Poll real K8s+DRA+Metrics+DCGM hardware telemetry when in-cluster, or advance demo/local telemetry."""
        state = self.get_raw_state(tenant_id)
        stored_src = str(state.get("data_source") or "")
        nodes = list(state.get("nodes") or [])
        hist = self.history(tenant_id)

        # 1) REAL-HARDWARE-FIRST: Always poll real live Kubernetes + DRA + Metrics-Server + DCGM when in-cluster
        #    (unless the user explicitly switched to simulated_demo sandbox mode!)
        if prefer_k8s_live and stored_src != "simulated_demo":
            polled = poll_in_cluster_k8s_nodes()
            if polled.get("ok") and polled.get("nodes"):
                live_src = "k8s_dra_dcgm_live" if polled.get("dcgm_live") else "k8s_live"
                # If switching from old stale demo nodes to real K8s nodes, reset stale demo history
                if nodes and any(
                    str(n.get("node", "")).startswith("gpu-node-h100-") for n in nodes
                ):
                    with self._lock:
                        self._store.put(
                            _NS_CLUSTER_HISTORY,
                            tenant_id,
                            {"tenant_id": tenant_id, "points": []},
                            tenant_id=tenant_id,
                        )
                ing = self.ingest_snapshot(
                    tenant_id=tenant_id,
                    nodes=polled["nodes"],
                    data_source=live_src,
                    metrics_registry=metrics_registry,
                )
                return ing["overview"]

        if not nodes and auto_bootstrap:
            # Outside K8s (e.g., Zero-GPU local demo / tests): backfill 12 demo samples clearly tagged simulated_demo
            now = datetime.now(UTC)
            pts: list[dict[str, Any]] = []
            last_nodes: list[dict[str, Any]] = []
            for step in range(12):
                ts = (now - timedelta(seconds=(11 - step) * 15)).isoformat()
                sample_nodes = build_sample_topology_nodes(tick=step)
                last_nodes = sample_nodes
                ov = self._compute_overview(
                    tenant_id,
                    {
                        "nodes": sample_nodes,
                        "events": [],
                        "pending_queue_depth": max(0, 3 - (step % 3)),
                        "updated_at": ts,
                    },
                )
                pts.append(
                    {
                        "ts": ts,
                        "avg_sm_util_pct": ov["avg_sm_util_pct"],
                        "vram_util_pct": ov["vram_util_pct"],
                        "used_vram_gib": ov["used_vram_gib"],
                        "total_vram_gib": ov["total_vram_gib"],
                        "allocated_gpus": ov["allocated_gpus"],
                        "free_gpus": ov["free_gpus"],
                        "healthy_gpus": ov["healthy_gpus"],
                        "warning_gpus": ov["warning_gpus"],
                        "faulty_gpus": ov["faulty_gpus"],
                        "total_gpus": ov["total_gpus"],
                        "avg_temp_c": ov["avg_temp_c"],
                        "total_power_kw": ov["total_power_kw"],
                        "total_power_watts": ov["total_power_watts"],
                        "ib_tx_gbps": ov["ib_tx_gbps"],
                        "ib_rx_gbps": ov["ib_rx_gbps"],
                        "eth_gbps": ov["eth_gbps"],
                        "nvlink_agg_gbps": ov["nvlink_agg_gbps"],
                        "pending_queue_depth": ov["pending_queue_depth"],
                        "active_alerts": ov["active_alerts_count"],
                    }
                )
            with self._lock:
                self._store.put(
                    _NS_CLUSTER_HISTORY,
                    tenant_id,
                    {"tenant_id": tenant_id, "points": pts[-120:]},
                    tenant_id=tenant_id,
                )
            ing = self.ingest_snapshot(
                tenant_id=tenant_id,
                nodes=last_nodes,
                pending_queue_depth=2,
                data_source="simulated_demo",
                metrics_registry=metrics_registry,
            )
            return ing["overview"]

        if not nodes:
            return self.overview(tenant_id)

        # Smooth live jitter tick on active GPUs & fabric links so streaming curves flow realistically
        tick = len(hist) + 1
        wave = math.sin(tick * 0.6) * 2.4 + math.cos(tick * 0.35) * 1.1
        updated_nodes: list[dict[str, Any]] = []
        for n in nodes:
            nc = dict(n)
            ic = dict(nc.get("interconnect") or {})
            if ic:
                bw = float(ic.get("link_speed_gbps", 100.0))
                if float(ic.get("tx_gbps", 0.0)) > 0:
                    ic["tx_gbps"] = round(
                        max(4.0, min(bw * 0.94, float(ic["tx_gbps"]) + wave * 3.5)), 1
                    )
                if float(ic.get("rx_gbps", 0.0)) > 0:
                    ic["rx_gbps"] = round(
                        max(4.0, min(bw * 0.94, float(ic["rx_gbps"]) - wave * 2.8)), 1
                    )
                nc["interconnect"] = ic
            new_gpus = []
            for g in list(nc.get("gpus") or []):
                gc = dict(g)
                if gc.get("allocated") and gc.get("health_state") != "IdleWarning":
                    gc["sm_util_pct"] = round(
                        min(99.5, max(15.0, float(gc.get("sm_util_pct", 50.0)) + wave * 0.9)), 1
                    )
                    gc["temp_c"] = round(
                        min(86.0, max(35.0, float(gc.get("temp_c", 55.0)) + wave * 0.25)), 1
                    )
                    tdp = float(gc.get("tdp_w", 700.0))
                    gc["power_w"] = round(
                        min(tdp, max(60.0, float(gc.get("power_w", 250.0)) + wave * 4.5)), 1
                    )
                    if float(gc.get("nvlink_gbps", 0.0)) > 0:
                        gc["nvlink_gbps"] = round(
                            max(40.0, min(890.0, float(gc["nvlink_gbps"]) + wave * 8.0)), 1
                        )
                new_gpus.append(gc)
            nc["gpus"] = new_gpus
            updated_nodes.append(nc)

        ing = self.ingest_snapshot(
            tenant_id=tenant_id,
            nodes=updated_nodes,
            events=list(state.get("events") or []),
            pending_queue_depth=int(state.get("pending_queue_depth", 0)),
            metrics_registry=metrics_registry,
        )
        return ing["overview"]


def register_cluster_monitor_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    state_store: PlatformStateStore | None = None,
    metrics_registry=None,
) -> ClusterMonitorManager:
    mgr = ClusterMonitorManager(state_store=state_store)
    app.state.cluster_monitor_manager = mgr

    @app.post("/api/v1/cluster-monitor/ingest", include_in_schema=False)
    async def cluster_monitor_ingest_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        body = await request.json()
        res = mgr.ingest_snapshot(
            tenant_id=tid,
            cluster_id=body.get("cluster_id"),
            nodes=body.get("nodes"),
            dcgm_metrics_text=body.get("dcgm_metrics_text"),
            events=body.get("events"),
            pending_queue_depth=int(body.get("pending_queue_depth", 0)),
            metrics_registry=metrics_registry,
            notification_manager=getattr(app.state, "notification_preference_manager", None),
        )
        return JSONResponse(res, status_code=201)

    @app.post("/api/v1/cluster-monitor/poll-k8s", include_in_schema=False)
    def cluster_monitor_poll_k8s_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        polled = poll_in_cluster_k8s_nodes()
        if polled.get("ok") and polled.get("nodes"):
            ing = mgr.ingest_snapshot(
                tenant_id=tid,
                nodes=polled["nodes"],
                metrics_registry=metrics_registry,
            )
            polled["overview"] = ing["overview"]
        return polled

    def _permitted_registered_clusters(tid: str, owner: str) -> list[dict[str, Any]]:
        reg = getattr(app.state, "cluster_registry", None)
        if reg is None or not hasattr(reg, "list_clusters"):
            return []
        items = list(reg.list_clusters(tid))
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        if gr_mgr is not None and hasattr(gr_mgr, "filter_allowed_clusters"):
            items = gr_mgr.filter_allowed_clusters(
                tenant_id=tid,
                owner_id=owner,
                clusters=items,
                user_account_manager=getattr(app.state, "user_account_manager", None),
                team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
            )
        return items

    def _resolve_cluster_context(
        tid: str, owner: str, cluster_id: str | None
    ) -> tuple[str | None, dict[str, Any] | None, dict[str, Any] | None, bool]:
        """Resolve (effective_cluster_id, decrypted_kubeconfig_conn, public_meta, is_empty_registry)."""
        reg = getattr(app.state, "cluster_registry", None)
        all_reg = (
            list(reg.list_clusters(tid))
            if (reg is not None and hasattr(reg, "list_clusters"))
            else []
        )
        req = (cluster_id or "").strip()
        if req:
            meta = next((c for c in all_reg if str(c.get("id")) == req), None)
            conn = (
                reg.get_decrypted_connection(tid, req)
                if (reg is not None and hasattr(reg, "get_decrypted_connection"))
                else None
            )
            return req, conn, meta, (len(all_reg) == 0)
        permitted = _permitted_registered_clusters(tid, owner)
        if permitted:
            chosen = next((c for c in permitted if c.get("is_default")), permitted[0])
            cid = str(chosen["id"])
            conn = (
                reg.get_decrypted_connection(tid, cid)
                if (reg is not None and hasattr(reg, "get_decrypted_connection"))
                else None
            )
            return cid, conn, chosen, False
        return None, None, None, (len(all_reg) == 0)

    def _empty_topology_payload(window: str) -> dict[str, Any]:
        return {
            "empty_cluster_registry": True,
            "cluster": {
                "id": "",
                "name": "No Cluster Registered",
                "server": "",
                "source": "no_cluster_registered",
                "is_simulated": False,
                "total_nodes": 0,
                "ready_nodes": 0,
                "cordoned_nodes": 0,
                "quarantined_nodes": 0,
                "rdma_nodes": 0,
                "total_gpus": 0,
                "allocated_gpus": 0,
                "free_gpus": 0,
                "healthy_gpus": 0,
                "warning_gpus": 0,
                "faulty_gpus": 0,
                "total_vram_gib": 0.0,
                "used_vram_gib": 0.0,
                "vram_util_pct": 0.0,
                "avg_sm_util_pct": 0.0,
                "avg_temp_c": 0.0,
                "total_power_watts": 0.0,
                "total_power_kw": 0.0,
                "ib_tx_gbps": 0.0,
                "ib_rx_gbps": 0.0,
                "eth_gbps": 0.0,
                "nvlink_agg_gbps": 0.0,
                "pending_queue_depth": 0,
                "active_alerts_count": 0,
                "active_smart_allocations": 0,
            },
            "fabric_switches": [],
            "inter_node_links": [],
            "zones": [],
            "history": [],
            "window": window,
        }

    def _check_cluster_read(tid: str, owner: str, cluster_id: str | None) -> JSONResponse | None:
        if not cluster_id:
            return None
        gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
        if gr_mgr is None or not hasattr(gr_mgr, "check_cluster_access"):
            return None
        ok_cls, viol = gr_mgr.check_cluster_access(
            tenant_id=tid,
            owner_id=owner,
            cluster_id=cluster_id,
            action="read",
            user_account_manager=getattr(app.state, "user_account_manager", None),
            team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
        )
        if not ok_cls and viol is not None:
            return JSONResponse({"error": viol}, status_code=int(viol.get("status_code", 403)))
        return None

    @app.get("/api/v1/cluster-monitor/overview", include_in_schema=False)
    def cluster_monitor_overview_route(
        cluster_id: str | None = None,
        authorization: str | None = Header(default=None),
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        eff_cid, _conn, _meta, _empty = _resolve_cluster_context(tid, owner, cluster_id)
        denied = _check_cluster_read(tid, owner, eff_cid)
        if denied is not None:
            return denied
        return mgr.overview(tid, cluster_id=eff_cid)

    @app.get("/api/v1/cluster-monitor/nodes", include_in_schema=False)
    def cluster_monitor_nodes_route(
        cluster_id: str | None = None,
        authorization: str | None = Header(default=None),
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        eff_cid, _conn, _meta, _empty = _resolve_cluster_context(tid, owner, cluster_id)
        denied = _check_cluster_read(tid, owner, eff_cid)
        if denied is not None:
            return denied
        return {"items": mgr.list_nodes(tid, cluster_id=eff_cid), "cluster_id": eff_cid or ""}

    @app.get("/api/v1/cluster-monitor/gpus", include_in_schema=False)
    def cluster_monitor_gpus_route(
        cluster_id: str | None = None,
        authorization: str | None = Header(default=None),
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        eff_cid, _conn, _meta, _empty = _resolve_cluster_context(tid, owner, cluster_id)
        denied = _check_cluster_read(tid, owner, eff_cid)
        if denied is not None:
            return denied
        return {"items": mgr.list_gpus(tid, cluster_id=eff_cid), "cluster_id": eff_cid or ""}

    @app.get("/api/v1/cluster-monitor/idle-radar", include_in_schema=False)
    def cluster_monitor_idle_radar_route(
        max_sm_util_pct: float = 5.0,
        min_idle_minutes: float = 15.0,
        cluster_id: str | None = None,
        authorization: str | None = Header(default=None),
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        eff_cid, _conn, _meta, _empty = _resolve_cluster_context(tid, owner, cluster_id)
        denied = _check_cluster_read(tid, owner, eff_cid)
        if denied is not None:
            return denied
        return mgr.idle_gpu_radar(
            tid,
            max_sm_util_pct=max_sm_util_pct,
            min_idle_minutes=min_idle_minutes,
            cluster_id=eff_cid,
        )

    @app.get("/api/v1/cluster-monitor/history", include_in_schema=False)
    def cluster_monitor_history_route(
        cluster_id: str | None = None,
        authorization: str | None = Header(default=None),
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        eff_cid, _conn, _meta, _empty = _resolve_cluster_context(tid, owner, cluster_id)
        denied = _check_cluster_read(tid, owner, eff_cid)
        if denied is not None:
            return denied
        return {"points": mgr.history(tid, cluster_id=eff_cid), "cluster_id": eff_cid or ""}

    @app.get("/api/v1/cluster-monitor/events", include_in_schema=False)
    def cluster_monitor_events_route(
        cluster_id: str | None = None,
        authorization: str | None = Header(default=None),
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        eff_cid, _conn, _meta, _empty = _resolve_cluster_context(tid, owner, cluster_id)
        denied = _check_cluster_read(tid, owner, eff_cid)
        if denied is not None:
            return denied
        return {"items": mgr.list_events(tid, cluster_id=eff_cid), "cluster_id": eff_cid or ""}

    @app.get("/api/v1/cluster-monitor/alerts", include_in_schema=False)
    def cluster_monitor_alerts_route(
        status: str | None = None, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return {"items": mgr.list_alerts(tid, status=status)}

    @app.post("/api/v1/cluster-monitor/alerts/{alert_id}/ack", include_in_schema=False)
    def cluster_monitor_ack_alert_route(
        alert_id: str, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        try:
            return mgr.update_alert_status(
                tenant_id=tid, alert_id=alert_id, actor=owner, new_status="Acknowledged"
            )
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )

    @app.post("/api/v1/cluster-monitor/alerts/{alert_id}/resolve", include_in_schema=False)
    def cluster_monitor_resolve_alert_route(
        alert_id: str, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        try:
            return mgr.update_alert_status(
                tenant_id=tid, alert_id=alert_id, actor=owner, new_status="Resolved"
            )
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )

    @app.get("/api/v1/cluster-monitor/clusters", include_in_schema=False)
    def cluster_monitor_clusters_route(authorization: str | None = Header(default=None)):
        """Return ONLY permitted Admin-registered clusters (zero hardcoded built-in local cluster)."""
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        items: list[dict[str, Any]] = []
        active_cid = ""
        for rc in _permitted_registered_clusters(tid, owner):
            cid = str(rc.get("id") or "")
            if not cid:
                continue
            ov = mgr.overview(tid, cluster_id=cid)
            tot_nodes = ov["total_nodes"] or int(rc.get("node_count") or 0)
            tot_gpus = ov["total_gpus"] or int(rc.get("gpu_count") or 0)
            items.append(
                {
                    "id": cid,
                    "name": str(rc.get("name") or cid),
                    "role": "Kubeconfig",
                    "region": str(rc.get("context") or "default"),
                    "server": str(rc.get("server") or ""),
                    "is_default": bool(rc.get("is_default", False)),
                    "total_nodes": tot_nodes,
                    "total_gpus": tot_gpus,
                    "allocated_gpus": ov["allocated_gpus"],
                    "free_gpus": max(0, tot_gpus - ov["allocated_gpus"]),
                    "rdma_nodes": ov.get("rdma_nodes", 0),
                    "status": str(rc.get("status") or "Registered"),
                    "last_error": rc.get("last_error"),
                }
            )
            if rc.get("is_default") and not active_cid:
                active_cid = cid

        # Include explicitly ingested snapshot clusters (e.g. API simulation / unit tests) if non-empty,
        # never resurrecting legacy 'in-cluster-local' when Admin has registered clusters!
        has_registered = len(items) > 0
        for cid in mgr.list_ingested_cluster_ids(tid):
            if cid == "in-cluster-local" and has_registered:
                continue
            if cid and all(x["id"] != cid for x in items):
                if _check_cluster_read(tid, owner, cid) is not None:
                    continue
                ov = mgr.overview(tid, cluster_id=cid)
                items.append(
                    {
                        "id": cid,
                        "name": cid,
                        "role": "Ingested",
                        "region": "snapshot",
                        "server": "snapshot://ingested",
                        "is_default": False,
                        "total_nodes": ov["total_nodes"],
                        "total_gpus": ov["total_gpus"],
                        "allocated_gpus": ov["allocated_gpus"],
                        "free_gpus": ov["free_gpus"],
                        "rdma_nodes": ov.get("rdma_nodes", 0),
                        "status": "Healthy" if ov["faulty_gpus"] == 0 else "Degraded",
                    }
                )

        fed = getattr(app.state, "multi_cluster_federation_manager", None)
        if fed is not None and hasattr(fed, "list_clusters"):
            for fc in fed.list_clusters(tid):
                cid = str(fc.get("name") or fc.get("id") or "")
                if cid and all(x["id"] != cid for x in items):
                    items.append(
                        {
                            "id": cid,
                            "name": cid,
                            "role": "Federated",
                            "region": str(fc.get("region") or "remote"),
                            "is_default": False,
                            "total_nodes": int(fc.get("nodes", 1)),
                            "total_gpus": int(fc.get("available_gpus", 0)),
                            "allocated_gpus": 0,
                            "free_gpus": int(fc.get("available_gpus", 0)),
                            "rdma_nodes": 0,
                            "status": str(fc.get("status") or "Healthy"),
                        }
                    )
        if not active_cid and items:
            active_cid = str(items[0]["id"])
        return {"items": items, "active_cluster": active_cid}

    def _poll_and_cache_registered_topology(
        tid: str,
        cid: str,
        remote_conn: dict[str, Any],
        reg_meta: dict[str, Any] | None,
        *,
        window: str,
    ) -> dict[str, Any]:
        from gpu_platform.application.cluster_registry import poll_remote_cluster_topology

        win_limits = {"5m": 20, "15m": 45, "1h": 90, "6h": 120, "24h": 240}
        lim = win_limits.get(window.strip().lower(), 60)
        polled = poll_remote_cluster_topology(remote_conn)
        if polled.get("unreachable"):
            polled["window"] = window
            polled.setdefault("fabric_switches", [])
            polled.setdefault("inter_node_links", [])
            return polled

        meta = dict(
            reg_meta
            or {
                "id": cid,
                "name": remote_conn.get("name") or cid,
                "server": remote_conn.get("server") or "",
            }
        )
        if polled.get("_local_enriched_nodes"):
            live_src = (
                "kubeconfig_dcgm_live" if polled.get("_local_dcgm_live") else "kubeconfig_k8s_live"
            )
            mgr.ingest_snapshot(
                tenant_id=tid,
                cluster_id=cid,
                nodes=polled["_local_enriched_nodes"],
                data_source=live_src,
                metrics_registry=metrics_registry,
                notification_manager=getattr(app.state, "notification_preference_manager", None),
            )
        else:
            flat_nodes: list[dict[str, Any]] = []
            for z in list(polled.get("zones") or []):
                for n in list(z.get("nodes") or []):
                    flat_nodes.append(
                        {
                            "node": n.get("node"),
                            "zone": n.get("zone") or z.get("zone") or "default-zone",
                            "rack": n.get("rack") or "rack-01",
                            "ready": n.get("status") == "Ready",
                            "internal_ip": n.get("ip") or "",
                            "k8s_version": n.get("kubelet_version") or "",
                            "cpu_cores": float(n.get("cpu_cores") or 0.0),
                            "memory_gib": float(n.get("ram_gib") or 0.0),
                            "cpu_util_pct": float(n.get("cpu_util_pct") or 0.0),
                            "ram_util_pct": float(n.get("ram_util_pct") or 0.0),
                            "storage_total_gib": float(n.get("storage_total_gib") or 0.0),
                            "storage_available_gib": float(n.get("storage_available_gib") or 0.0),
                            "storage_schedulable_gib": float(
                                n.get("storage_schedulable_gib") or 0.0
                            ),
                            "disk_pressure": bool(n.get("disk_pressure", False)),
                            "pods": list(n.get("running_pods") or []),
                            "gpus": list(n.get("gpus") or []),
                        }
                    )
            if flat_nodes:
                mgr.ingest_snapshot(
                    tenant_id=tid,
                    cluster_id=cid,
                    nodes=flat_nodes,
                    data_source="kubeconfig_remote_live",
                    metrics_registry=metrics_registry,
                    notification_manager=getattr(
                        app.state, "notification_preference_manager", None
                    ),
                )
        topo = mgr.build_topology(
            tid,
            cluster_id=cid,
            cluster_meta=meta,
            smart_allocator_manager=getattr(app.state, "smart_gpu_allocator_manager", None),
            include_k8s_live=False,
        )
        topo["history"] = mgr.history(tid, cluster_id=cid)[-lim:]
        topo["window"] = window
        return topo

    @app.get("/api/v1/cluster-monitor/stream/telemetry", include_in_schema=False)
    async def cluster_monitor_stream_telemetry_route(
        interval_s: float = 3.0,
        max_events: int = 120,
        auto_bootstrap: bool = False,
        live_tick: bool = True,
        cluster_id: str | None = None,
        authorization: str | None = Header(default=None),
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        eff_cid, remote_conn, reg_meta, empty_reg = _resolve_cluster_context(tid, owner, cluster_id)
        denied = _check_cluster_read(tid, owner, eff_cid or cluster_id)
        if denied is not None:
            return denied
        interval = max(1.0, min(30.0, float(interval_s)))
        limit = max(1, min(300, int(max_events)))

        async def _event_gen():
            for seq in range(1, limit + 1):
                if remote_conn is not None and eff_cid is not None:
                    topo = _poll_and_cache_registered_topology(
                        tid, eff_cid, remote_conn, reg_meta, window="15m"
                    )
                elif (
                    empty_reg and not mgr.list_nodes(tid, cluster_id=eff_cid) and not auto_bootstrap
                ):
                    topo = _empty_topology_payload("15m")
                else:
                    if live_tick:
                        mgr.sample_live_tick(
                            tid,
                            auto_bootstrap=(auto_bootstrap and seq == 1),
                            prefer_k8s_live=False,
                            metrics_registry=metrics_registry,
                        )
                    topo = mgr.build_topology(
                        tid,
                        cluster_id=eff_cid,
                        cluster_meta=reg_meta,
                        smart_allocator_manager=getattr(
                            app.state, "smart_gpu_allocator_manager", None
                        ),
                        include_k8s_live=False,
                    )
                hist = topo.get("history") or []
                latest_pt = hist[-1] if hist else None
                payload = {
                    "seq": seq,
                    "ts": datetime.now(UTC).isoformat(),
                    "cluster": topo["cluster"],
                    "point": latest_pt,
                    "history": hist[-60:] if seq == 1 else None,
                    "fabric_switches": topo.get("fabric_switches") or [],
                    "inter_node_links": topo.get("inter_node_links") or [],
                    "zones": topo.get("zones") or [],
                }
                yield f"data: {json.dumps(payload, separators=(',', ':'))}\n\n"
                if seq < limit:
                    await asyncio.sleep(interval)

        return StreamingResponse(
            _event_gen(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.get("/api/v1/cluster-monitor/topology", include_in_schema=False)
    def cluster_monitor_topology_route(
        include_k8s: bool = True,
        auto_bootstrap: bool = False,
        window: str = "15m",
        cluster_id: str | None = None,
        authorization: str | None = Header(default=None),
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        eff_cid, remote_conn, reg_meta, empty_reg = _resolve_cluster_context(tid, owner, cluster_id)
        denied = _check_cluster_read(tid, owner, eff_cid or cluster_id)
        if denied is not None:
            return denied
        if remote_conn is not None and eff_cid is not None:
            return _poll_and_cache_registered_topology(
                tid, eff_cid, remote_conn, reg_meta, window=window
            )
        win_limits = {"5m": 20, "15m": 45, "1h": 90, "6h": 120, "24h": 240}
        lim = win_limits.get(window.strip().lower(), 60)
        has_ingested = bool(mgr.list_nodes(tid, cluster_id=eff_cid))
        if empty_reg and not has_ingested:
            if auto_bootstrap and not include_k8s:
                mgr.sample_live_tick(
                    tid,
                    auto_bootstrap=True,
                    prefer_k8s_live=False,
                    metrics_registry=metrics_registry,
                )
            else:
                return _empty_topology_payload(window)
        topo = mgr.build_topology(
            tid,
            cluster_id=eff_cid,
            cluster_meta=reg_meta,
            smart_allocator_manager=getattr(app.state, "smart_gpu_allocator_manager", None),
            include_k8s_live=False,
        )
        topo["history"] = mgr.history(tid, cluster_id=eff_cid)[-lim:]
        topo["window"] = window
        return topo

    @app.post("/api/v1/cluster-monitor/topology/sync", include_in_schema=False)
    async def cluster_monitor_topology_sync_route(
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        body: dict[str, Any] = {}
        try:
            raw = await request.body()
            if raw:
                body = json.loads(raw.decode("utf-8"))
        except Exception:
            body = {}
        mode = str(body.get("mode") or "auto").strip().lower()
        seed_demo_if_empty = bool(body.get("seed_demo_if_empty", False))
        synced_source = "none"
        k8s_res: dict[str, Any] = {"in_cluster": False, "ok": False}

        if mode in {"auto", "k8s"}:
            k8s_res = poll_in_cluster_k8s_nodes()
            if k8s_res.get("ok") and k8s_res.get("nodes"):
                has_gpu_nodes = any(len(n.get("gpus") or []) > 0 for n in k8s_res["nodes"])
                if has_gpu_nodes or mode == "k8s" or not seed_demo_if_empty:
                    live_src = "k8s_dra_dcgm_live" if k8s_res.get("dcgm_live") else "k8s_live"
                    with mgr._lock:
                        mgr._store.put(
                            _NS_CLUSTER_HISTORY,
                            tid,
                            {"tenant_id": tid, "points": []},
                            tenant_id=tid,
                        )
                    mgr.ingest_snapshot(
                        tenant_id=tid,
                        nodes=k8s_res["nodes"],
                        data_source=live_src,
                        metrics_registry=metrics_registry,
                        notification_manager=getattr(
                            app.state, "notification_preference_manager", None
                        ),
                    )
                    synced_source = live_src

        if mode == "demo" or (seed_demo_if_empty and synced_source == "none"):
            tick = len(mgr.history(tid))
            mgr.ingest_snapshot(
                tenant_id=tid,
                nodes=build_sample_topology_nodes(tick=tick),
                pending_queue_depth=max(0, 3 - (tick % 3)),
                data_source="simulated_demo",
                metrics_registry=metrics_registry,
                notification_manager=getattr(app.state, "notification_preference_manager", None),
            )
            synced_source = "demo_topology"

        topo = mgr.build_topology(
            tid,
            smart_allocator_manager=getattr(app.state, "smart_gpu_allocator_manager", None),
            include_k8s_live=(mode != "demo"),
        )
        topo["sync_result"] = {"mode": mode, "synced_source": synced_source, "k8s": k8s_res}
        return topo

    @app.get("/api/v1/cluster-monitor/nodes/{node_name}/history", include_in_schema=False)
    def cluster_monitor_node_history_route(
        node_name: str,
        window: str = "1h",
        gpu_index: int | None = None,
        cluster_id: str | None = None,
        authorization: str | None = Header(default=None),
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        eff_cid, _conn, _meta, _empty = _resolve_cluster_context(tid, owner, cluster_id)
        denied = _check_cluster_read(tid, owner, eff_cid)
        if denied is not None:
            return denied
        win_limits = {"15m": 30, "1h": 90, "6h": 180, "24h": 240}
        lim = win_limits.get(window.strip().lower(), 90)
        return mgr.node_history(tid, node_name, limit=lim, gpu_index=gpu_index, cluster_id=eff_cid)

    @app.post("/api/v1/cluster-monitor/nodes/probe", include_in_schema=False)
    async def cluster_monitor_save_node_probe_route(
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        body = await request.json()
        node_name = str(body.get("node") or body.get("hostname") or "").strip()
        try:
            rec = mgr.save_node_probe(tenant_id=tid, node=node_name, probe=body)
        except ValueError as exc:
            return JSONResponse(
                status_code=400, content={"error": {"code": "BadRequest", "message": str(exc)}}
            )
        return JSONResponse(status_code=201, content=rec)

    @app.get("/api/v1/cluster-monitor/nodes/probes", include_in_schema=False)
    def cluster_monitor_list_node_probes_route(
        authorization: str | None = Header(default=None),
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        items = mgr.list_node_probes(tid)
        return {"items": items, "count": len(items)}

    @app.get("/api/v1/cluster-monitor/services", include_in_schema=False)
    def cluster_monitor_services_route(
        category: str | None = None,
        node: str | None = None,
        q: str | None = None,
        cluster_id: str | None = None,
        authorization: str | None = Header(default=None),
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        eff_cid, remote_conn, _meta, empty_reg = _resolve_cluster_context(tid, owner, cluster_id)
        denied = _check_cluster_read(tid, owner, eff_cid or cluster_id)
        if denied is not None:
            return denied
        if remote_conn is not None:
            from gpu_platform.application.cluster_registry import poll_remote_cluster_services

            inv = poll_remote_cluster_services(remote_conn)
        elif empty_reg:
            from gpu_platform.application.cluster_services_storage import build_services_inventory

            inv = build_services_inventory(
                pods=[],
                services=[],
                deployments=[],
                statefulsets=[],
                daemonsets=[],
                source="no_cluster_registered",
            )
            inv["empty_cluster_registry"] = True
        else:
            from gpu_platform.application.cluster_services_storage import poll_in_cluster_services

            inv = poll_in_cluster_services()
        items = list(inv.get("items") or [])
        if category and category.strip().lower() not in {"all", ""}:
            cat_f = category.strip().lower()
            items = [i for i in items if i.get("category") == cat_f]
        if node and node.strip().lower() not in {"all", ""}:
            node_f = node.strip()
            items = [i for i in items if node_f in (i.get("nodes") or [])]
        if q and q.strip():
            ql = q.strip().lower()
            items = [
                i
                for i in items
                if ql in str(i.get("name", "")).lower()
                or ql in str(i.get("namespace", "")).lower()
                or ql in " ".join(i.get("images") or []).lower()
            ]
        inv["items"] = items
        inv["filtered_count"] = len(items)
        return inv

    @app.get("/api/v1/cluster-monitor/storage", include_in_schema=False)
    def cluster_monitor_storage_route(
        cluster_id: str | None = None,
        authorization: str | None = Header(default=None),
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        eff_cid, remote_conn, _meta, empty_reg = _resolve_cluster_context(tid, owner, cluster_id)
        denied = _check_cluster_read(tid, owner, eff_cid or cluster_id)
        if denied is not None:
            return denied
        if remote_conn is not None:
            from gpu_platform.application.cluster_registry import poll_remote_cluster_storage

            return poll_remote_cluster_storage(remote_conn)
        if empty_reg:
            from gpu_platform.application.cluster_services_storage import build_storage_inventory

            inv = build_storage_inventory(
                longhorn_nodes=[],
                pvcs=[],
                pvs=[],
                storage_classes=[],
                k8s_nodes=[],
                source="no_cluster_registered",
            )
            inv["empty_cluster_registry"] = True
            return inv
        from gpu_platform.application.cluster_services_storage import poll_in_cluster_storage

        return poll_in_cluster_storage()

    @app.get("/api/v1/cluster-monitor/pods/{namespace}/{pod_name}/logs", include_in_schema=False)
    def cluster_monitor_pod_logs_route(
        namespace: str,
        pod_name: str,
        container: str | None = None,
        tail_lines: int = 120,
        cluster_id: str | None = None,
        authorization: str | None = Header(default=None),
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        eff_cid, remote_conn, _meta, empty_reg = _resolve_cluster_context(tid, owner, cluster_id)
        denied = _check_cluster_read(tid, owner, eff_cid or cluster_id)
        if denied is not None:
            return denied
        try:
            if remote_conn is not None:
                from gpu_platform.application.cluster_registry import poll_remote_cluster_pod_logs

                return poll_remote_cluster_pod_logs(
                    remote_conn,
                    namespace=namespace,
                    pod_name=pod_name,
                    container=container,
                    tail_lines=tail_lines,
                )
            if empty_reg:
                return JSONResponse(
                    {
                        "ok": False,
                        "empty_cluster_registry": True,
                        "error": "No Kubernetes cluster registered. Register a cluster via kubeconfig first.",
                        "logs": "",
                        "line_count": 0,
                    },
                    status_code=400,
                )
            from gpu_platform.application.cluster_services_storage import poll_in_cluster_pod_logs

            return poll_in_cluster_pod_logs(
                namespace=namespace,
                pod_name=pod_name,
                container=container,
                tail_lines=tail_lines,
            )
        except ValueError as exc:
            return JSONResponse(
                status_code=400, content={"error": {"code": "BadRequest", "message": str(exc)}}
            )

    return mgr
