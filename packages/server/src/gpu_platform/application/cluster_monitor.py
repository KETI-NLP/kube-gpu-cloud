"""v3.4.0 Live Cluster Monitoring: Node/GPU Heatmap, K8s Live Poller, Idle-GPU Zombie Radar, Time-Series History & Alert Center."""

from __future__ import annotations

import json
import os
import ssl
import threading
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.k8s_actuation import parse_dcgm_prometheus_text
from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_CLUSTER_STATE = "v3_4_cluster_monitor_state"
_NS_CLUSTER_HISTORY = "v3_4_cluster_monitor_history"
_NS_CLUSTER_ALERTS = "v3_4_cluster_monitor_alerts"

_SKU_HOURLY_MICROCREDITS: dict[str, int] = {
    "NVIDIA-H200-141GB": 4200,
    "NVIDIA-H100-80GB": 3100,
    "NVIDIA-A100-80GB": 1850,
    "NVIDIA-L40S-48GB": 1150,
    "NVIDIA-RTX-4090-24GB": 650,
}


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
        if s.endswith("m"):
            return round(float(s[:-1]) / 1000.0, 1)
        return round(float(s), 1)
    except ValueError:
        return 0.0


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


def poll_in_cluster_k8s_pods(*, namespace: str | None = None, timeout_s: float = 3.0) -> dict[str, Any]:
    """Read live Kubernetes Pods grouped by node via in-cluster ServiceAccount (Zero-SSH, read-only)."""
    host = os.environ.get("KUBERNETES_SERVICE_HOST", "").strip()
    port = os.environ.get("KUBERNETES_SERVICE_PORT", "443").strip()
    token_path = Path("/var/run/secrets/kubernetes.io/serviceaccount/token")
    ca_path = Path("/var/run/secrets/kubernetes.io/serviceaccount/ca.crt")
    ns_path = Path("/var/run/secrets/kubernetes.io/serviceaccount/namespace")
    if not host or not token_path.is_file():
        return {"in_cluster": False, "ok": False, "pods_by_node": {}}

    target_ns = namespace or (ns_path.read_text(encoding="utf-8").strip() if ns_path.is_file() else "")
    token = token_path.read_text(encoding="utf-8").strip()
    ctx = (
        ssl.create_default_context(cafile=str(ca_path))
        if ca_path.is_file()
        else ssl.create_default_context()
    )
    path = f"/api/v1/namespaces/{target_ns}/pods" if target_ns else "/api/v1/pods"
    req = urllib.request.Request(
        f"https://{host}:{port}{path}",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=timeout_s) as resp:
            data = json.loads(resp.read().decode("utf-8"))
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


def build_sample_topology_nodes(*, tick: int = 0) -> list[dict[str, Any]]:
    """Build a realistic multi-rack GPU cluster snapshot for pilot environments lacking DCGM exporters."""
    delta = ((tick % 5) - 2) * 1.4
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
            "cpu_util_pct": round(46.0 + delta, 1),
            "ram_util_pct": round(58.0 + delta * 0.5, 1),
            "pods": [
                {"name": "llama3-70b-fsdp-0", "namespace": "ml-training", "phase": "Running", "gpus_requested": 2},
                {"name": "qwen2-5-vllm-mig", "namespace": "ml-serving", "phase": "Running", "gpus_requested": 1},
            ],
            "gpus": [
                {
                    "gpu_index": 0,
                    "gpu_sku": "NVIDIA-H100-80GB",
                    "temp_c": round(68.0 + delta, 1),
                    "power_w": round(540.0 + delta * 8, 1),
                    "tdp_w": 700.0,
                    "sm_util_pct": round(min(99.0, 91.5 + delta), 1),
                    "vram_used_gib": 72.4,
                    "vram_total_gib": 80.0,
                    "nvlink_gbps": 780.0,
                    "allocated": True,
                    "pod_name": "llama3-70b-fsdp-0",
                    "team": "nlp-core",
                    "owner": "alice",
                },
                {
                    "gpu_index": 1,
                    "gpu_sku": "NVIDIA-H100-80GB",
                    "temp_c": round(67.2 + delta, 1),
                    "power_w": round(532.0 + delta * 8, 1),
                    "tdp_w": 700.0,
                    "sm_util_pct": round(min(99.0, 90.2 + delta), 1),
                    "vram_used_gib": 71.8,
                    "vram_total_gib": 80.0,
                    "nvlink_gbps": 775.0,
                    "allocated": True,
                    "pod_name": "llama3-70b-fsdp-0",
                    "team": "nlp-core",
                    "owner": "alice",
                },
                {
                    "gpu_index": 2,
                    "gpu_sku": "NVIDIA-H100-80GB",
                    "temp_c": round(56.0 + delta * 0.6, 1),
                    "power_w": round(315.0 + delta * 5, 1),
                    "tdp_w": 700.0,
                    "sm_util_pct": round(64.0 + delta, 1),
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
            "nvlink_fabric": "NVSwitch 900GB/s",
            "cpu_util_pct": round(39.0 + delta, 1),
            "ram_util_pct": round(49.5 + delta * 0.5, 1),
            "pods": [
                {"name": "vllm-deepseek-r1-0", "namespace": "ml-serving", "phase": "Running", "gpus_requested": 1},
                {"name": "jupyter-forgot-idle", "namespace": "notebooks", "phase": "Running", "gpus_requested": 1},
                {"name": "grpo-rlhf-worker-0", "namespace": "ml-training", "phase": "Running", "gpus_requested": 1},
            ],
            "gpus": [
                {
                    "gpu_index": 0,
                    "gpu_sku": "NVIDIA-H100-80GB",
                    "temp_c": round(64.5 + delta, 1),
                    "power_w": round(465.0 + delta * 7, 1),
                    "tdp_w": 700.0,
                    "sm_util_pct": round(78.5 + delta, 1),
                    "vram_used_gib": 66.0,
                    "vram_total_gib": 80.0,
                    "nvlink_gbps": 410.0,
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
                    "temp_c": round(83.5 + max(0.0, delta * 0.5), 1),
                    "power_w": round(678.0 + delta * 3, 1),
                    "tdp_w": 700.0,
                    "sm_util_pct": round(min(99.0, 95.0 + delta), 1),
                    "vram_used_gib": 76.2,
                    "vram_total_gib": 80.0,
                    "nvlink_gbps": 520.0,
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
            "nvlink_fabric": "PCIe Gen5 x16",
            "cpu_util_pct": round(31.0 + delta, 1),
            "ram_util_pct": round(41.0 + delta * 0.5, 1),
            "pods": [
                {"name": "reranker-bge-m3", "namespace": "ml-serving", "phase": "Running", "gpus_requested": 1},
                {"name": "lora-finetune-8b", "namespace": "ml-training", "phase": "Running", "gpus_requested": 1},
            ],
            "gpus": [
                {
                    "gpu_index": 0,
                    "gpu_sku": "NVIDIA-L40S-48GB",
                    "temp_c": round(59.0 + delta, 1),
                    "power_w": round(245.0 + delta * 5, 1),
                    "tdp_w": 350.0,
                    "sm_util_pct": round(68.0 + delta, 1),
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
                    "temp_c": round(63.0 + delta, 1),
                    "power_w": round(288.0 + delta * 5, 1),
                    "tdp_w": 350.0,
                    "sm_util_pct": round(82.0 + delta, 1),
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


def poll_in_cluster_k8s_nodes(*, timeout_s: float = 3.0) -> dict[str, Any]:
    """Read live Kubernetes Node inventory via in-cluster ServiceAccount (Zero-SSH, read-only)."""
    host = os.environ.get("KUBERNETES_SERVICE_HOST", "").strip()
    port = os.environ.get("KUBERNETES_SERVICE_PORT", "443").strip()
    token_path = Path("/var/run/secrets/kubernetes.io/serviceaccount/token")
    ca_path = Path("/var/run/secrets/kubernetes.io/serviceaccount/ca.crt")
    if not host or not token_path.is_file():
        return {
            "in_cluster": False,
            "ok": False,
            "reason": "Not running inside a Kubernetes Pod with mounted ServiceAccount token.",
            "nodes": [],
        }

    token = token_path.read_text(encoding="utf-8").strip()
    ctx = (
        ssl.create_default_context(cafile=str(ca_path))
        if ca_path.is_file()
        else ssl.create_default_context()
    )
    url = f"https://{host}:{port}/api/v1/nodes"
    req = urllib.request.Request(
        url,
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=timeout_s) as resp:
            data = json.loads(resp.read().decode("utf-8"))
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

    pods_res = poll_in_cluster_k8s_pods(timeout_s=timeout_s)
    pods_by_node = pods_res.get("pods_by_node") or {}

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
        gpu_cap = int(alloc.get("nvidia.com/gpu", 0) or 0)
        labels = meta.get("labels") or {}
        node_name = str(meta.get("name", "unknown"))
        sku = str(labels.get("nvidia.com/gpu.product") or "NVIDIA-GPU")
        vram_gib = _infer_vram_gib(sku)
        zone = str(
            labels.get("topology.kubernetes.io/zone")
            or labels.get("failure-domain.beta.kubernetes.io/zone")
            or "zone-default"
        )
        rack = str(labels.get("topology.kubernetes.io/rack") or labels.get("rack") or "rack-default")
        node_info = status.get("nodeInfo") or {}
        internal_ip = ""
        for addr in list(status.get("addresses") or []):
            if isinstance(addr, dict) and addr.get("type") == "InternalIP":
                internal_ip = str(addr.get("address", ""))
                break
        node_pods = list(pods_by_node.get(node_name) or [])
        gpu_pods = [p for p in node_pods if int(p.get("gpus_requested", 0)) > 0]
        gpus_list = []
        pod_cursor = 0
        for i in range(gpu_cap):
            pod_name = ""
            if pod_cursor < len(gpu_pods):
                pod_name = str(gpu_pods[pod_cursor].get("name", ""))
                pod_cursor += 1
            gpus_list.append(
                {
                    "gpu_index": i,
                    "gpu_sku": sku,
                    "temp_c": 0.0,
                    "power_w": 0.0,
                    "tdp_w": 350.0,
                    "sm_util_pct": 0.0,
                    "vram_used_gib": 0.0,
                    "vram_total_gib": vram_gib,
                    "allocated": bool(pod_name),
                    "pod_name": pod_name,
                    "xid_errors": [],
                    "ecc_dbe": 0,
                }
            )
        parsed_nodes.append(
            {
                "node": node_name,
                "zone": zone,
                "rack": rack,
                "ready": conds.get("Ready") == "True",
                "cordoned": bool(spec.get("unschedulable", False)),
                "k8s_version": str(node_info.get("kubeletVersion", "")),
                "cpu_cores": _parse_k8s_cpu_cores(alloc.get("cpu")),
                "memory_gib": _parse_k8s_memory_gib(alloc.get("memory")),
                "internal_ip": internal_ip,
                "nvlink_fabric": _infer_nvlink_fabric(sku, gpu_cap),
                "cpu_util_pct": 0.0,
                "ram_util_pct": 0.0,
                "pods": node_pods[:30],
                "gpus": gpus_list,
            }
        )
    return {
        "in_cluster": True,
        "ok": True,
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

    def _default_state(self, tenant_id: str) -> dict[str, Any]:
        return {
            "tenant_id": tenant_id,
            "nodes": [],
            "events": [],
            "pending_queue_depth": 0,
            "updated_at": None,
        }

    def get_raw_state(self, tenant_id: str) -> dict[str, Any]:
        saved = self._store.get(_NS_CLUSTER_STATE, tenant_id)
        return saved if saved is not None else self._default_state(tenant_id)

    def ingest_snapshot(
        self,
        *,
        tenant_id: str,
        nodes: list[dict[str, Any]] | None = None,
        dcgm_metrics_text: str | None = None,
        events: list[dict[str, Any]] | None = None,
        pending_queue_depth: int = 0,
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
                g_obj: dict[str, Any] = {
                    "node": n_name,
                    "gpu_index": int(g.get("gpu_index", idx)),
                    "gpu_sku": str(g.get("gpu_sku", "NVIDIA-H100-80GB")),
                    "temp_c": round(float(g.get("temp_c", 0.0)), 1),
                    "power_w": round(float(g.get("power_w", 0.0)), 1),
                    "tdp_w": round(float(g.get("tdp_w", 700.0)), 1),
                    "sm_util_pct": round(float(g.get("sm_util_pct", 0.0)), 1),
                    "vram_used_gib": round(float(g.get("vram_used_gib", 0.0)), 2),
                    "vram_total_gib": round(float(g.get("vram_total_gib", 80.0)), 2),
                    "nvlink_gbps": round(float(g.get("nvlink_gbps", 0.0)), 1),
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
                "internal_ip": str(raw_n.get("internal_ip") or ""),
                "nvlink_fabric": str(
                    raw_n.get("nvlink_fabric") or _infer_nvlink_fabric(first_sku, len(norm_gpus))
                ),
                "cpu_util_pct": round(float(raw_n.get("cpu_util_pct", 0.0)), 1),
                "ram_util_pct": round(float(raw_n.get("ram_util_pct", 0.0)), 1),
                "pods": list(raw_n.get("pods") or [])[:40],
                "gpus": norm_gpus,
            }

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

        state = {
            "tenant_id": tenant_id,
            "nodes": sorted(node_map.values(), key=lambda x: str(x["node"])),
            "events": norm_events,
            "pending_queue_depth": max(0, int(pending_queue_depth)),
            "updated_at": now_iso,
        }

        with self._lock:
            self._store.put(_NS_CLUSTER_STATE, tenant_id, state, tenant_id=tenant_id)
            new_alerts = self._evaluate_alerts_locked(
                tenant_id=tenant_id,
                state=state,
                now_iso=now_iso,
                notification_manager=notification_manager,
            )
            overview = self._compute_overview(tenant_id, state)
            # Append to ring-buffer time-series history (keep last 120 points)
            hist_rec = self._store.get(_NS_CLUSTER_HISTORY, tenant_id) or {"points": []}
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
                    "pending_queue_depth": overview["pending_queue_depth"],
                    "active_alerts": overview["active_alerts_count"],
                }
            )
            self._store.put(
                _NS_CLUSTER_HISTORY,
                tenant_id,
                {"tenant_id": tenant_id, "points": pts[-120:]},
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
        alerts = self._store.list(_NS_CLUSTER_ALERTS, tenant_id=tenant_id)
        active_alerts = sum(1 for a in alerts if a.get("status") == "Active")

        return {
            "total_nodes": len(nodes),
            "ready_nodes": sum(1 for n in nodes if n.get("ready", True)),
            "cordoned_nodes": sum(1 for n in nodes if n.get("cordoned", False)),
            "quarantined_nodes": sum(1 for n in nodes if n.get("quarantined", False)),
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
            "pending_queue_depth": int(state.get("pending_queue_depth", 0)),
            "active_alerts_count": active_alerts,
            "recent_events_count": len(state.get("events") or []),
            "updated_at": state.get("updated_at"),
        }

    def overview(self, tenant_id: str) -> dict[str, Any]:
        return self._compute_overview(tenant_id, self.get_raw_state(tenant_id))

    def list_nodes(self, tenant_id: str) -> list[dict[str, Any]]:
        return list(self.get_raw_state(tenant_id).get("nodes") or [])

    def list_gpus(self, tenant_id: str) -> list[dict[str, Any]]:
        nodes = self.list_nodes(tenant_id)
        return [g for n in nodes for g in (n.get("gpus") or [])]

    def idle_gpu_radar(
        self,
        tenant_id: str,
        *,
        max_sm_util_pct: float = 5.0,
        min_idle_minutes: float = 15.0,
    ) -> dict[str, Any]:
        gpus = self.list_gpus(tenant_id)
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

    def history(self, tenant_id: str) -> list[dict[str, Any]]:
        rec = self._store.get(_NS_CLUSTER_HISTORY, tenant_id) or {}
        return list(rec.get("points") or [])

    def list_events(self, tenant_id: str) -> list[dict[str, Any]]:
        return list(self.get_raw_state(tenant_id).get("events") or [])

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
        smart_allocator_manager=None,
        include_k8s_live: bool = False,
    ) -> dict[str, Any]:
        """Build hierarchical Cluster -> Zone/Rack -> Node -> GPU/MIG/Pod topology map."""
        state = self.get_raw_state(tenant_id)
        stored_nodes = [dict(n) for n in list(state.get("nodes") or [])]
        k8s_info: dict[str, Any] = {"in_cluster": False, "ok": False, "nodes_discovered": 0}
        source = "telemetry_live" if stored_nodes else "empty"

        node_by_name: dict[str, dict[str, Any]] = {str(n["node"]): dict(n) for n in stored_nodes}

        if include_k8s_live:
            polled = poll_in_cluster_k8s_nodes()
            k8s_info = {
                "in_cluster": bool(polled.get("in_cluster", False)),
                "ok": bool(polled.get("ok", False)),
                "nodes_discovered": int(polled.get("nodes_discovered", 0)),
                "reason": polled.get("reason", ""),
            }
            if polled.get("ok") and polled.get("nodes"):
                for kn in list(polled["nodes"]):
                    kname = str(kn["node"])
                    if kname not in node_by_name:
                        node_by_name[kname] = dict(kn)
                    else:
                        existing = node_by_name[kname]
                        existing["k8s_version"] = existing.get("k8s_version") or kn.get("k8s_version", "")
                        existing["cpu_cores"] = existing.get("cpu_cores") or kn.get("cpu_cores", 0.0)
                        existing["memory_gib"] = existing.get("memory_gib") or kn.get("memory_gib", 0.0)
                        existing["internal_ip"] = existing.get("internal_ip") or kn.get("internal_ip", "")
                        if not existing.get("pods") and kn.get("pods"):
                            existing["pods"] = kn["pods"]
                source = "hybrid" if stored_nodes else "k8s_live"

        # Merge active Smart GPU Allocator reservations onto exact (node, gpu_index) slots
        active_allocs: list[dict[str, Any]] = []
        alloc_by_slot: dict[tuple[str, int], dict[str, Any]] = {}
        if smart_allocator_manager is not None and hasattr(smart_allocator_manager, "list_allocations"):
            active_allocs = smart_allocator_manager.list_allocations(tenant_id, status="Active")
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
                    g["pod_name"] = g.get("pod_name") or slot_alloc.get("pod_name") or slot_alloc.get("workload_name", "")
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
            node_out = {
                "node": n_name,
                "zone": zone_name,
                "rack": rack_name,
                "status": (
                    "Quarantined"
                    if n.get("quarantined")
                    else ("Cordoned" if n.get("cordoned") else ("Ready" if n.get("ready", True) else "NotReady"))
                ),
                "ready": bool(n.get("ready", True)),
                "cordoned": bool(n.get("cordoned", False)),
                "quarantined": bool(n.get("quarantined", False)),
                "k8s_version": str(n.get("k8s_version") or ""),
                "cpu_cores": float(n.get("cpu_cores", 0.0)),
                "memory_gib": float(n.get("memory_gib", 0.0)),
                "internal_ip": str(n.get("internal_ip") or ""),
                "nvlink_fabric": str(
                    n.get("nvlink_fabric") or _infer_nvlink_fabric(sku_summary, gpu_cnt)
                ),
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

        overview = self._compute_overview(
            tenant_id,
            {
                "nodes": all_nodes_out,
                "events": state.get("events") or [],
                "pending_queue_depth": state.get("pending_queue_depth", 0),
                "updated_at": state.get("updated_at") or datetime.now(UTC).isoformat(),
            },
        )
        return {
            "cluster": {
                "name": os.environ.get("GPU_PLATFORM_CLUSTER_NAME", "kube-gpu-cloud"),
                "source": source,
                "synced_at": datetime.now(UTC).isoformat(),
                "active_smart_allocations": len(active_allocs),
                **overview,
            },
            "zones": [zones_map[k] for k in sorted(zones_map.keys())],
            "k8s_sync": k8s_info,
            "history": self.history(tenant_id)[-60:],
        }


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

    @app.get("/api/v1/cluster-monitor/overview", include_in_schema=False)
    def cluster_monitor_overview_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return mgr.overview(tid)

    @app.get("/api/v1/cluster-monitor/nodes", include_in_schema=False)
    def cluster_monitor_nodes_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return {"items": mgr.list_nodes(tid)}

    @app.get("/api/v1/cluster-monitor/gpus", include_in_schema=False)
    def cluster_monitor_gpus_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return {"items": mgr.list_gpus(tid)}

    @app.get("/api/v1/cluster-monitor/idle-radar", include_in_schema=False)
    def cluster_monitor_idle_radar_route(
        max_sm_util_pct: float = 5.0,
        min_idle_minutes: float = 15.0,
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
        return mgr.idle_gpu_radar(
            tid, max_sm_util_pct=max_sm_util_pct, min_idle_minutes=min_idle_minutes
        )

    @app.get("/api/v1/cluster-monitor/history", include_in_schema=False)
    def cluster_monitor_history_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return {"points": mgr.history(tid)}

    @app.get("/api/v1/cluster-monitor/events", include_in_schema=False)
    def cluster_monitor_events_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return {"items": mgr.list_events(tid)}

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

    @app.get("/api/v1/cluster-monitor/topology", include_in_schema=False)
    def cluster_monitor_topology_route(
        include_k8s: bool = True,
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
        return mgr.build_topology(
            tid,
            smart_allocator_manager=getattr(app.state, "smart_gpu_allocator_manager", None),
            include_k8s_live=include_k8s,
        )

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
                    mgr.ingest_snapshot(
                        tenant_id=tid,
                        nodes=k8s_res["nodes"],
                        metrics_registry=metrics_registry,
                        notification_manager=getattr(
                            app.state, "notification_preference_manager", None
                        ),
                    )
                    synced_source = "k8s_live"

        if mode == "demo" or (seed_demo_if_empty and synced_source == "none"):
            tick = len(mgr.history(tid))
            mgr.ingest_snapshot(
                tenant_id=tid,
                nodes=build_sample_topology_nodes(tick=tick),
                pending_queue_depth=max(0, 3 - (tick % 3)),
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

    return mgr
