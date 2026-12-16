"""v3.5.0 Zero-SSH Live Telemetry Collector sidecar/CronJob entrypoint.

Scrapes in-cluster Kubernetes Node inventory (via ServiceAccount) and optional
NVIDIA dcgm-exporter Prometheus metrics, then pushes snapshots directly to
`POST /api/v1/cluster-monitor/ingest`.
"""

from __future__ import annotations

import json
import os
import socket
import ssl
import subprocess
import time
import urllib.request
from pathlib import Path
from typing import Any

from gpu_platform.application.cluster_monitor import (
    parse_nvidia_smi_topo_matrix,
    poll_in_cluster_k8s_nodes,
)


def probe_local_gpu_topology(
    *,
    sys_net_root: Path | None = None,
    sys_ib_root: Path | None = None,
    run_nvidia_smi: bool = True,
) -> dict[str, Any]:
    """Probe real local host GPU interconnect (`nvidia-smi topo -m`) and ACTIVE NIC/RDMA speeds from sysfs.

    Strictly requires:
      - InfiniBand / RoCE RDMA ports: `state` contains `ACTIVE` AND `phys_state` contains `LinkUp`
      - Ethernet NICs: `operstate == "up"`, `carrier == "1"`, and `speed > 0`
    """
    topo: dict[str, Any] = {"observed": False, "topo_matrix": [], "nic_affinity": {}}
    if run_nvidia_smi:
        try:
            proc = subprocess.run(
                ["nvidia-smi", "topo", "-m"],
                capture_output=True,
                text=True,
                timeout=5.0,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                topo = parse_nvidia_smi_topo_matrix(proc.stdout)
        except Exception:
            pass

    # 1) Probe ONLY physically ACTIVE + LinkUp InfiniBand / RoCE RDMA ports
    ib_gbps = 0.0
    ib_ports = 0
    ib_layer = "InfiniBand"
    ib_iface = ""
    ib_root = sys_ib_root if sys_ib_root is not None else Path("/sys/class/infiniband")
    if ib_root.exists():
        for port_dir in sorted(ib_root.glob("*/ports/*")):
            try:
                state_txt = (
                    (port_dir / "state")
                    .read_text(encoding="utf-8", errors="ignore")
                    .strip()
                    .upper()
                )
                phys_txt = (
                    (port_dir / "phys_state")
                    .read_text(encoding="utf-8", errors="ignore")
                    .strip()
                    .upper()
                )
                if "ACTIVE" not in state_txt or "LINKUP" not in phys_txt:
                    continue
                rate_raw = (port_dir / "rate").read_text(encoding="utf-8", errors="ignore").strip()
                val = float(rate_raw.split()[0])
                if val > 0:
                    ib_gbps = max(ib_gbps, val)
                    ib_ports += 1
                    ib_iface = port_dir.parent.parent.name
                    layer_file = port_dir / "link_layer"
                    if layer_file.exists():
                        ly = layer_file.read_text(encoding="utf-8", errors="ignore").strip()
                        if ly:
                            ib_layer = ly
            except Exception:
                continue

    # 2) Probe ONLY physically UP + carrier=1 Ethernet NICs from /sys/class/net
    eth_gbps = 0.0
    eth_iface = ""
    net_root = sys_net_root if sys_net_root is not None else Path("/sys/class/net")
    if net_root.exists():
        for dev in sorted(net_root.iterdir()):
            if dev.name in {"lo"} or dev.name.startswith(
                ("veth", "cali", "flannel", "vxlan", "cni", "docker", "br-", "virbr")
            ):
                continue
            try:
                oper = (
                    (dev / "operstate").read_text(encoding="utf-8", errors="ignore").strip().lower()
                )
                if oper != "up":
                    continue
                carrier_f = dev / "carrier"
                if (
                    carrier_f.exists()
                    and carrier_f.read_text(encoding="utf-8", errors="ignore").strip() != "1"
                ):
                    continue
                spd_mbps = int((dev / "speed").read_text(encoding="utf-8", errors="ignore").strip())
                if spd_mbps > 0:
                    g = round(spd_mbps / 1000.0, 2)
                    if g > eth_gbps:
                        eth_gbps = g
                        eth_iface = dev.name
            except Exception:
                continue

    interconnect = None
    if ib_ports > 0 and ib_gbps > 0:
        proto = "InfiniBand" if "INFINIBAND" in ib_layer.upper() else "RoCEv2 RDMA"
        interconnect = {
            "protocol": proto,
            "interface": ib_iface,
            "link_speed_gbps": ib_gbps,
            "rails": ib_ports,
            "rdma_enabled": True,
            "observed": True,
        }
    elif eth_gbps > 0:
        interconnect = {
            "protocol": "Ethernet",
            "interface": eth_iface,
            "link_speed_gbps": eth_gbps,
            "rails": 1,
            "rdma_enabled": False,
            "observed": True,
        }

    return {
        "hostname": os.environ.get("NODE_NAME") or socket.gethostname(),
        "observed": bool(topo.get("observed")),
        "topo_matrix": topo.get("topo_matrix") or [],
        "nic_affinity": topo.get("nic_affinity") or {},
        "interconnect": interconnect,
    }


def scrape_dcgm_exporter(url: str, *, timeout_s: float = 5.0) -> str:
    """Fetch raw Prometheus text from an NVIDIA dcgm-exporter /metrics endpoint."""
    target = url.strip()
    if not target:
        return ""
    req = urllib.request.Request(target, headers={"Accept": "text/plain"}, method="GET")
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        return resp.read().decode("utf-8", errors="replace")


def collect_and_push_once(
    *,
    api_url: str,
    api_key: str,
    dcgm_exporter_url: str = "",
    verify_tls: bool = True,
    timeout_s: float = 10.0,
) -> dict[str, Any]:
    """Run a single telemetry collection and push cycle to the control plane."""
    polled = poll_in_cluster_k8s_nodes(timeout_s=min(5.0, timeout_s))
    nodes = list(polled.get("nodes") or [])
    local_probe = probe_local_gpu_topology()
    if local_probe.get("observed") or local_probe.get("interconnect"):
        host_match = str(local_probe.get("hostname") or "")
        for n in nodes:
            if str(n.get("node", "")) == host_match:
                if local_probe.get("observed"):
                    n["observed_topo_matrix"] = local_probe["topo_matrix"]
                    n["nic_affinity"] = local_probe["nic_affinity"]
                if local_probe.get("interconnect"):
                    n["interconnect"] = local_probe["interconnect"]
    dcgm_text = ""
    dcgm_error: str | None = None
    if dcgm_exporter_url.strip():
        try:
            dcgm_text = scrape_dcgm_exporter(dcgm_exporter_url, timeout_s=min(5.0, timeout_s))
        except Exception as exc:
            dcgm_error = str(exc)

    payload = {
        "nodes": nodes,
        "dcgm_metrics_text": dcgm_text,
        "pending_queue_depth": 0,
    }
    endpoint = api_url.rstrip("/") + "/api/v1/cluster-monitor/ingest"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        endpoint,
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    ctx = ssl.create_default_context() if verify_tls else ssl._create_unverified_context()
    with urllib.request.urlopen(req, context=ctx, timeout=timeout_s) as resp:
        body = json.loads(resp.read().decode("utf-8"))
        return {
            "pushed": True,
            "http_status": resp.status,
            "k8s_nodes_discovered": len(nodes),
            "dcgm_bytes": len(dcgm_text),
            "dcgm_error": dcgm_error,
            "overview": body.get("overview"),
        }


def main() -> None:
    api_url = os.environ.get("GPU_PLATFORM_URL", "https://gpu-platform-api:8443").strip()
    api_key = os.environ.get("GPU_PLATFORM_API_KEY", "").strip()
    dcgm_url = os.environ.get("GPU_PLATFORM_DCGM_EXPORTER_URL", "").strip()
    verify_tls = os.environ.get("GPU_PLATFORM_VERIFY_TLS", "true").strip().lower() not in {
        "0",
        "false",
        "no",
    }
    interval_s = float(os.environ.get("GPU_PLATFORM_COLLECTOR_INTERVAL_S", "0"))

    if not api_key:
        raise SystemExit("GPU_PLATFORM_API_KEY is required for telemetry collector.")

    while True:
        res = collect_and_push_once(
            api_url=api_url,
            api_key=api_key,
            dcgm_exporter_url=dcgm_url,
            verify_tls=verify_tls,
        )
        print(json.dumps(res, sort_keys=True), flush=True)
        if interval_s <= 0.0:
            break
        time.sleep(interval_s)


if __name__ == "__main__":
    main()
