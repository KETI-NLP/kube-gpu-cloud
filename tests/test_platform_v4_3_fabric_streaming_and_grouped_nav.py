"""End-to-end tests for v4.3.0 Live Streaming Telemetry (Grafana/Prometheus UX), Visual SVG Fabric Topology
(Inter-Node IB NDR / Ethernet + Intra-Node NVSwitch / Pairwise NVLink / PCIe + topo -m Matrix) & Collapsible Grouped Sidebar:
1) GET /api/v1/cluster-monitor/clusters returns selectable cluster inventory,
2) GET /api/v1/cluster-monitor/topology?auto_bootstrap=true returns 12-point historical curve (no lonely 1-dot chart),
   fabric_switches (IB NDR 400G + Ethernet 100G), inter_node_links, and per-node intra_topology (nvswitch_full_mesh,
   nvlink_pairwise, pcie_dual_socket + nvidia-smi topo -m affinity matrix),
3) GET /api/v1/cluster-monitor/stream/telemetry emits live SSE frames with ib_tx_gbps, ib_rx_gbps, nvlink_agg_gbps,
4) /ui contains collapsible accordion nav groups, 11 separated sub-pages, global cluster selector, visual SVG fabric graph,
   topo -m matrix tab, and auto-streaming 2x2 + network telemetry charts,
5) Python SDK (`list_monitored_clusters`) & CLI (`gpuctl monitor clusters`) parity."""

from __future__ import annotations

import json
import socket
import threading

import uvicorn
from fastapi.testclient import TestClient
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app
from gpu_platform_cli.main import app as cli_app
from gpu_platform_client import GpuCloud
from typer.testing import CliRunner


def test_v43_fabric_topology_live_sse_stream_and_grouped_console(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v43-fabric-stream-cursor-secret-32bytes", profile="local"
    )
    client = TestClient(app)

    assert client.get("/version").json()["version"].startswith("4.")

    boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "fabric_admin", "password": "StrongAdminPassword1!"},
    )
    assert boot.status_code == 201
    tok = boot.json()["access_token"]
    hdr = {"Authorization": f"Bearer {tok}"}

    # 1) Multi-cluster selector endpoint (v4.15.0: pure registered/ingested clusters, zero hardcoded built-in)
    cl = client.get("/api/v1/cluster-monitor/clusters", headers=hdr)
    assert cl.status_code == 200
    cl_data = cl.json()
    assert isinstance(cl_data["items"], list)

    # 2) Auto-bootstrap topology returns rich 12+ point history & IB/Ethernet + NVSwitch/NVLink/PCIe fabric
    topo_res = client.get(
        "/api/v1/cluster-monitor/topology?include_k8s=false&auto_bootstrap=true&window=15m",
        headers=hdr,
    )
    assert topo_res.status_code == 200
    topo = topo_res.json()
    assert len(topo["history"]) >= 12
    assert len(topo["fabric_switches"]) >= 2
    assert len(topo["inter_node_links"]) == 3

    protocols = {lk["protocol"] for lk in topo["inter_node_links"]}
    assert "InfiniBand NDR" in protocols
    assert "Ethernet" in protocols

    all_nodes = {n["node"]: n for z in topo["zones"] for n in z["nodes"]}
    assert all_nodes["gpu-node-h100-01"]["intra_topology"]["mode"] == "nvswitch_full_mesh"
    assert all_nodes["gpu-node-h100-01"]["intra_topology"]["topo_matrix"][0][1] == "NV18"
    assert all_nodes["gpu-node-h100-02"]["intra_topology"]["mode"] == "nvlink_pairwise"
    assert all_nodes["gpu-node-h100-02"]["intra_topology"]["topo_matrix"][0][1] == "NV4"
    assert all_nodes["gpu-node-h100-02"]["intra_topology"]["topo_matrix"][0][2] == "PXB"
    assert all_nodes["gpu-node-l40s-01"]["intra_topology"]["mode"] == "pcie_dual_socket"
    assert all_nodes["gpu-node-l40s-01"]["intra_topology"]["topo_matrix"][0][1] == "PIX"
    assert all_nodes["gpu-node-l40s-01"]["intra_topology"]["topo_matrix"][0][2] == "SYS"

    # 3) Live SSE telemetry stream emits real-time frames with IB & NVLink metrics
    with client.stream(
        "GET",
        "/api/v1/cluster-monitor/stream/telemetry?interval_s=1&max_events=2&auto_bootstrap=false&live_tick=true",
        headers=hdr,
    ) as resp:
        assert resp.status_code == 200
        assert "text/event-stream" in resp.headers.get("content-type", "")
        frames = []
        for raw_line in resp.iter_lines():
            if raw_line.startswith("data: "):
                frames.append(json.loads(raw_line[6:]))
        assert len(frames) == 2
        assert frames[0]["seq"] == 1 and frames[1]["seq"] == 2
        assert frames[1]["point"]["ib_tx_gbps"] > 0
        assert frames[1]["point"]["nvlink_agg_gbps"] > 0
        assert len(frames[0]["fabric_switches"]) >= 2

    # 4) Verify v4.3.0 /ui HTML markers (grouped accordion nav, split pages, visual SVG fabric & auto-streaming)
    ui = client.get("/ui").text
    for marker in (
        'id="globalClusterSelect"',
        'data-toggle-group="observability"',
        'data-toggle-group="compute"',
        'data-toggle-group="scheduling"',
        'data-toggle-group="admin"',
        'id="page-telemetry"',
        'id="page-topology"',
        'id="page-jobs"',
        'id="page-users"',
        'id="fabricSvgWrap"',
        'id="topoViewTabs"',
        'id="topoMatrixWrap"',
        'id="chartNetSvg"',
        'id="telemetryNodesBody"',
        "startTelemetryStream",
        "renderVisualFabricSvg",
        "renderTopoMatrix",
    ):
        assert marker in ui, f"Missing v4.3.0 UI marker: {marker}"

    # 5) SDK & CLI parity for `clusters`
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
    th = threading.Thread(target=server.run, daemon=True)
    th.start()
    while not server.started:
        pass
    try:
        base_url = f"http://127.0.0.1:{port}"
        with GpuCloud(url=base_url, api_key=tok) as sdk:
            cl_sdk = sdk.list_monitored_clusters()
            assert len(cl_sdk) >= 1
        runner = CliRunner()
        res_cli = runner.invoke(
            cli_app, ["--url", base_url, "--api-key", tok, "monitor", "clusters"]
        )
        assert res_cli.exit_code == 0, res_cli.output
        assert '"active_cluster"' in res_cli.output
        assert '"items"' in res_cli.output
    finally:
        server.should_exit = True
        th.join(timeout=5)
