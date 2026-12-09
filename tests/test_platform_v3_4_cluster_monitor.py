"""End-to-end tests for v3.4.0 Live Cluster Monitoring & Observability Console Edition:
1) Live Cluster Telemetry Ingest + DCGM Prometheus Merge + Overview / Nodes / GPUs / Events + Time-Series History + Prometheus Gauges,
2) Allocated-but-Idle GPU Zombie Radar (`/api/v1/cluster-monitor/idle-radar`) + Waste Microcredits/hr,
3) Built-in Alert Center (`Active -> Acknowledged -> Resolved`) + Notification Dispatch + 404 handling,
4) In-Cluster K8s Node Poller (`/api/v1/cluster-monitor/poll-k8s`) graceful off-cluster + mocked in-cluster ingest,
5) Cross-Tenant Isolation across Cluster Monitor state, history, and alerts,
6) Optional `/ui` Live Cluster Monitoring Console (`v34ClusterMonitor`) + strict headless (`GPU_PLATFORM_UI_ENABLED=false`) 404 preservation,
7) Consistent Scoped API Key (`gp_sk_...`) parity across legacy v1.1-v1.3 modules (`fair-share`, `gpu-health`, `autopilot`, `gpu/profiles`, `cache/status`, `fleet/route`),
8) Python SDK, MCP Tools (`gpu_cluster_monitor_overview`, `gpu_idle_gpu_radar`, `gpu_cluster_alerts`), and CLI (`gpuctl monitor`) parity."""

from __future__ import annotations

import socket
import threading
from uuid import uuid4

import uvicorn
from fastapi.testclient import TestClient
from gpu_platform.application import cluster_monitor as cm_mod
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app
from gpu_platform_cli.main import app as cli_app
from gpu_platform_client import GpuCloud, GpuCloudMcpServer
from typer.testing import CliRunner


def _sample_cluster_payload() -> dict:
    return {
        "pending_queue_depth": 4,
        "nodes": [
            {
                "node": "gpu-node-01",
                "ready": True,
                "cordoned": False,
                "cpu_util_pct": 48.5,
                "ram_util_pct": 62.0,
                "gpus": [
                    {
                        "gpu_index": 0,
                        "gpu_sku": "NVIDIA-H100-80GB",
                        "temp_c": 66.0,
                        "power_w": 540.0,
                        "tdp_w": 700.0,
                        "sm_util_pct": 93.0,
                        "vram_used_gib": 71.5,
                        "vram_total_gib": 80.0,
                        "nvlink_gbps": 410.0,
                        "allocated": True,
                        "pod_name": "train-llama3-8b-0",
                        "team": "ml-core",
                        "owner": "alice",
                        "idle_minutes": 0.0,
                    },
                    {
                        "gpu_index": 1,
                        "gpu_sku": "NVIDIA-H100-80GB",
                        "temp_c": 41.0,
                        "power_w": 88.0,
                        "tdp_w": 700.0,
                        "sm_util_pct": 0.5,
                        "vram_used_gib": 4.0,
                        "vram_total_gib": 80.0,
                        "allocated": True,
                        "pod_name": "zombie-notebook-01",
                        "team": "research",
                        "owner": "bob",
                        "idle_minutes": 45.0,
                    },
                ],
            },
            {
                "node": "gpu-node-02",
                "ready": True,
                "cordoned": True,
                "cpu_util_pct": 21.0,
                "ram_util_pct": 35.0,
                "gpus": [
                    {
                        "gpu_index": 0,
                        "gpu_sku": "NVIDIA-A100-80GB",
                        "temp_c": 89.0,
                        "power_w": 395.0,
                        "tdp_w": 400.0,
                        "sm_util_pct": 12.0,
                        "vram_used_gib": 32.0,
                        "vram_total_gib": 80.0,
                        "allocated": True,
                        "pod_name": "faulty-eval-job",
                        "team": "evals",
                        "owner": "carol",
                        "idle_minutes": 0.0,
                        "xid_errors": [79],
                        "ecc_dbe": 2,
                    },
                ],
            },
        ],
        "dcgm_metrics_text": (
            'DCGM_FI_DEV_GPU_TEMP{Hostname="gpu-node-03",gpu="0"} 52\n'
            'DCGM_FI_DEV_GPU_UTIL{Hostname="gpu-node-03",gpu="0"} 74\n'
            'DCGM_FI_DEV_XID_ERRORS{Hostname="gpu-node-03",gpu="0"} 0\n'
        ),
        "events": [
            {
                "type": "Warning",
                "reason": "GpuXidError",
                "object": "pod/faulty-eval-job",
                "node": "gpu-node-02",
                "message": "XID 79 fallen off the bus on GPU 0",
            }
        ],
    }


def test_cluster_monitor_ingest_idle_radar_alerts_history_and_metrics(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v34-mon-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    # 1) Configure notification channel to verify alert dispatch integration
    pref = client.post(
        "/api/v1/notifications/subscriptions",
        headers=op_hdr,
        json={
            "channel": "webhook",
            "target": "https://hooks.example.test/ops",
            "events": ["job.failed"],
        },
    )
    assert pref.status_code == 201

    # 2) Ingest telemetry snapshot + DCGM Prometheus text + K8s Warning events
    res_ing = client.post(
        "/api/v1/cluster-monitor/ingest",
        headers=op_hdr,
        json=_sample_cluster_payload(),
    )
    assert res_ing.status_code == 201, res_ing.text
    ing_body = res_ing.json()
    ov = ing_body["overview"]
    assert ov["total_nodes"] == 3
    assert ov["ready_nodes"] == 3
    assert ov["cordoned_nodes"] == 1
    assert ov["total_gpus"] == 4
    assert ov["allocated_gpus"] == 4
    assert ov["idle_allocated_gpus"] == 1
    assert ov["faulty_gpus"] == 1
    assert ov["pending_queue_depth"] == 4
    assert ov["recent_events_count"] == 1
    assert ov["active_alerts_count"] >= 4  # XID, ECC DBE, HighTemp, IdleWaste
    assert len(ing_body["new_alerts"]) >= 4

    # 3) Overview, nodes, gpus, events, and time-series history endpoints
    assert client.get("/api/v1/cluster-monitor/overview", headers=op_hdr).json()["total_gpus"] == 4
    nodes = client.get("/api/v1/cluster-monitor/nodes", headers=op_hdr).json()["items"]
    assert [n["node"] for n in nodes] == ["gpu-node-01", "gpu-node-02", "gpu-node-03"]
    gpus = client.get("/api/v1/cluster-monitor/gpus", headers=op_hdr).json()["items"]
    assert len(gpus) == 4
    events = client.get("/api/v1/cluster-monitor/events", headers=op_hdr).json()["items"]
    assert len(events) == 1 and events[0]["reason"] == "GpuXidError"

    # Second ingest appends to history ring buffer without duplicating active alerts
    res_ing2 = client.post(
        "/api/v1/cluster-monitor/ingest",
        headers=op_hdr,
        json=_sample_cluster_payload(),
    )
    assert res_ing2.status_code == 201
    assert res_ing2.json()["new_alerts"] == []
    hist = client.get("/api/v1/cluster-monitor/history", headers=op_hdr).json()["points"]
    assert len(hist) == 2

    # 4) Allocated-but-Idle GPU Zombie Radar
    radar = client.get("/api/v1/cluster-monitor/idle-radar", headers=op_hdr).json()
    assert radar["idle_gpu_count"] == 1
    assert radar["estimated_total_waste_microcredits_per_hr"] == 3100
    assert radar["items"][0]["pod_name"] == "zombie-notebook-01"
    assert radar["items"][0]["idle_minutes"] == 45.0
    radar_strict = client.get(
        "/api/v1/cluster-monitor/idle-radar?min_idle_minutes=60", headers=op_hdr
    ).json()
    assert radar_strict["idle_gpu_count"] == 0

    # 5) Built-in Alert Center lifecycle: Active -> Acknowledged -> Resolved + 404
    alerts = client.get("/api/v1/cluster-monitor/alerts?status=Active", headers=op_hdr).json()[
        "items"
    ]
    assert len(alerts) >= 4
    target_id = alerts[0]["id"]
    ack = client.post(f"/api/v1/cluster-monitor/alerts/{target_id}/ack", headers=op_hdr)
    assert ack.status_code == 200
    assert ack.json()["status"] == "Acknowledged"
    assert ack.json()["acknowledged_by"]

    res_resolved = client.post(
        f"/api/v1/cluster-monitor/alerts/{target_id}/resolve", headers=op_hdr
    )
    assert res_resolved.status_code == 200
    assert res_resolved.json()["status"] == "Resolved"
    assert (
        client.post(
            "/api/v1/cluster-monitor/alerts/alt_nonexistent/ack", headers=op_hdr
        ).status_code
        == 404
    )

    # 6) Prometheus Cluster Monitor Gauges exported on /metrics
    metrics = client.get("/metrics").text
    assert "gpu_platform_cluster_monitor_gpus_total 4" in metrics
    assert "gpu_platform_cluster_monitor_gpus_allocated 4" in metrics
    assert "gpu_platform_cluster_monitor_avg_sm_util_pct" in metrics
    assert "gpu_platform_cluster_monitor_power_watts" in metrics
    assert "gpu_platform_cluster_monitor_active_alerts" in metrics


def test_cluster_monitor_poll_k8s_cross_tenant_and_ui_headless(h, monkeypatch):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v34-k8s-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)

    # 1) Cross-tenant isolation with distinct Scoped API Keys
    tenant_a = str(uuid4())
    tenant_b = str(uuid4())
    _, key_a = app.state.api_key_store.create(
        tenant_id=tenant_a, owner_id="alice", name="mon-a", scopes=["*"]
    )
    _, key_b = app.state.api_key_store.create(
        tenant_id=tenant_b, owner_id="mallory", name="mon-b", scopes=["*"]
    )
    hdr_a = {"Authorization": f"Bearer {key_a}"}
    hdr_b = {"Authorization": f"Bearer {key_b}"}

    ing_a = client.post(
        "/api/v1/cluster-monitor/ingest", headers=hdr_a, json=_sample_cluster_payload()
    )
    assert ing_a.status_code == 201
    alert_a_id = ing_a.json()["new_alerts"][0]["id"]

    # Tenant B MUST see empty overview/nodes/gpus/alerts/history and get 404 on Tenant A's alert
    assert client.get("/api/v1/cluster-monitor/overview", headers=hdr_b).json()["total_gpus"] == 0
    assert client.get("/api/v1/cluster-monitor/nodes", headers=hdr_b).json()["items"] == []
    assert client.get("/api/v1/cluster-monitor/alerts", headers=hdr_b).json()["items"] == []
    assert client.get("/api/v1/cluster-monitor/history", headers=hdr_b).json()["points"] == []
    assert (
        client.post(f"/api/v1/cluster-monitor/alerts/{alert_a_id}/ack", headers=hdr_b).status_code
        == 404
    )

    # 2) poll-k8s graceful off-cluster fallback
    monkeypatch.delenv("KUBERNETES_SERVICE_HOST", raising=False)
    off = client.post("/api/v1/cluster-monitor/poll-k8s", headers=hdr_b)
    assert off.status_code == 200
    assert off.json()["in_cluster"] is False
    assert off.json()["ok"] is False

    # 3) poll-k8s mocked in-cluster live discovery & ingest
    monkeypatch.setattr(
        cm_mod,
        "poll_in_cluster_k8s_nodes",
        lambda **kwargs: {
            "in_cluster": True,
            "ok": True,
            "nodes_discovered": 1,
            "nodes": [
                {
                    "node": "workstation2",
                    "ready": True,
                    "cordoned": False,
                    "cpu_util_pct": 12.0,
                    "ram_util_pct": 25.0,
                    "gpus": [
                        {
                            "gpu_index": 0,
                            "gpu_sku": "NVIDIA-RTX-4090-24GB",
                            "temp_c": 45.0,
                            "power_w": 120.0,
                            "tdp_w": 450.0,
                            "sm_util_pct": 30.0,
                            "vram_used_gib": 6.0,
                            "vram_total_gib": 24.0,
                            "allocated": True,
                        }
                    ],
                }
            ],
        },
    )
    polled = client.post("/api/v1/cluster-monitor/poll-k8s", headers=hdr_b)
    assert polled.status_code == 200
    assert polled.json()["ok"] is True
    assert polled.json()["overview"]["total_nodes"] == 1
    assert polled.json()["overview"]["total_gpus"] == 1

    # 4) /ui includes v34ClusterMonitor heatmap & sparkline; headless mode still returns 404
    ui = client.get("/ui")
    assert ui.status_code == 200
    assert "v34ClusterMonitor" in ui.text
    assert "v34GpuGrid" in ui.text
    assert "v34SparklineSvg" in ui.text

    monkeypatch.setenv("GPU_PLATFORM_UI_ENABLED", "false")
    headless_app = create_app(
        h.service, h.db.run, "v34-headless-cursor-secret-over-32-bytes", profile="local"
    )
    headless_client = TestClient(headless_app)
    assert headless_client.get("/ui").status_code == 404


def test_legacy_v1_1_to_v1_3_scoped_api_key_parity(h):
    """Verify legacy v1.1-v1.3 endpoints seamlessly accept Scoped API Keys (gp_sk_...)."""
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v34-legacy-key-cursor-secret-over-32-bytes", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    created = client.post(
        "/api/v1/api-keys",
        headers=op_hdr,
        json={"name": "legacy-full-key", "scopes": ["*"]},
    )
    assert created.status_code == 201
    sk_hdr = {"Authorization": f"Bearer {created.json()['api_key']}"}

    # v1.1 fair-share, gpu-health, autopilot
    assert client.get("/api/v1/fair-share", headers=sk_hdr).status_code == 200
    r_hlth = client.post(
        "/api/v1/gpu-health/evaluate",
        headers=sk_hdr,
        json={"metrics_text": 'DCGM_FI_DEV_GPU_TEMP{Hostname="node-sk-1",gpu="0"} 62\n'},
    )
    assert r_hlth.status_code == 200
    assert client.get("/api/v1/autopilot/status", headers=sk_hdr).status_code == 200

    # v1.2 mig/fractional profiles + topology cache
    assert client.get("/api/v1/gpu/profiles", headers=sk_hdr).status_code == 200
    assert client.get("/api/v1/cache/status", headers=sk_hdr).status_code == 200

    # v1.3 multi-cluster fleet broker
    r_route = client.post(
        "/api/v1/fleet/route",
        headers=sk_hdr,
        json={
            "needed_gpus": 2,
            "clusters": [
                {
                    "cluster_id": "sk-cluster-kr",
                    "tier": "onprem",
                    "region": "ap-northeast-2",
                    "available_gpus": 8,
                    "microcredits_per_gpu_hour": 2900,
                }
            ],
        },
    )
    assert r_route.status_code == 200
    assert r_route.json()["selected_cluster"] == "sk-cluster-kr"


def test_v3_4_sdk_mcp_and_cli_parity(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v34-sdk-cursor-secret-over-32-bytes-long", profile="local"
    )
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        threading.Event().wait(0.05)

    try:
        base_url = f"http://127.0.0.1:{port}"
        with GpuCloud(url=base_url, api_key=h.operator) as sdk:
            ver = sdk.version()
            assert ver["version"].startswith(("3.", "4."))
            for feat in (
                "live_cluster_node_gpu_monitor_and_k8s_poller",
                "allocated_but_idle_gpu_zombie_radar",
                "cluster_timeseries_history_and_alert_center",
                "ui_v34_live_cluster_monitor_svg_console",
            ):
                assert feat in ver["features"]

            # SDK ingest & query methods
            ing = sdk.ingest_cluster_telemetry(_sample_cluster_payload())
            assert ing["overview"]["total_gpus"] == 4
            assert sdk.cluster_monitor_overview()["total_nodes"] == 3
            assert len(sdk.cluster_monitor_nodes()) == 3
            assert len(sdk.cluster_monitor_gpus()) == 4
            assert sdk.cluster_idle_radar()["idle_gpu_count"] == 1
            assert len(sdk.cluster_monitor_history()) == 1
            alerts = sdk.cluster_monitor_alerts()
            assert len(alerts) >= 4
            acked = sdk.ack_cluster_alert(alerts[0]["id"])
            assert acked["status"] == "Acknowledged"

            # MCP Server tools
            mcp = GpuCloudMcpServer(sdk)
            r_ov = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": "gpu_cluster_monitor_overview", "arguments": {}},
                }
            )
            assert r_ov is not None and r_ov["result"]["isError"] is False
            r_rad = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {"name": "gpu_idle_gpu_radar", "arguments": {}},
                }
            )
            assert r_rad is not None and r_rad["result"]["isError"] is False
            r_al = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {"name": "gpu_cluster_alerts", "arguments": {}},
                }
            )
            assert r_al is not None and r_al["result"]["isError"] is False

        # CLI gpuctl monitor subcommands
        runner = CliRunner()
        r_cli_ov = runner.invoke(
            cli_app, ["--url", base_url, "--api-key", h.operator, "monitor", "overview"]
        )
        assert r_cli_ov.exit_code == 0 and '"total_gpus": 4' in r_cli_ov.output
        r_cli_rad = runner.invoke(
            cli_app, ["--url", base_url, "--api-key", h.operator, "monitor", "idle-radar"]
        )
        assert r_cli_rad.exit_code == 0 and '"idle_gpu_count": 1' in r_cli_rad.output
        r_cli_al = runner.invoke(
            cli_app, ["--url", base_url, "--api-key", h.operator, "monitor", "alerts"]
        )
        assert r_cli_al.exit_code == 0 and '"items":' in r_cli_al.output
    finally:
        server.should_exit = True
        thread.join(timeout=5)
