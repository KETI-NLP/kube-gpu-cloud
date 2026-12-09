"""v3.5.0 Zero-SSH Live Telemetry Collector sidecar/CronJob entrypoint.

Scrapes in-cluster Kubernetes Node inventory (via ServiceAccount) and optional
NVIDIA dcgm-exporter Prometheus metrics, then pushes snapshots directly to
`POST /api/v1/cluster-monitor/ingest`.
"""

from __future__ import annotations

import json
import os
import ssl
import time
import urllib.request
from typing import Any

from gpu_platform.application.cluster_monitor import poll_in_cluster_k8s_nodes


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
