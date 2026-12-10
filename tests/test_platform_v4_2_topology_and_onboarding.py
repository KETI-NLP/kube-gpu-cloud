"""End-to-end tests for v4.2.0 Auto-Onboarding Auth Gate, Interactive Cluster Topology Map & Real-Time 4-Chart Monitoring:
1) Hierarchical Cluster -> Zone/Rack -> Node -> GPU/NVLink/MIG/Pod topology API (`/api/v1/cluster-monitor/topology` & `/sync`),
2) 4-metric time-series history fields (SM%, VRAM%, Temp/Power, Allocation/Warnings/Queue),
3) Live Smart GPU Allocator reservation merge onto exact `(node, gpu_index)` topology slots,
4) RBAC parity: Researcher can read topology (`monitoring:read`), blocked with 403 on `topology/sync` (`ops:admin`),
5) `/ui` auto-onboarding first-time admin setup gate, confirm password, topology map & 4 SVG monitoring charts,
6) Python SDK (`cluster_topology`, `sync_cluster_topology`) & CLI (`gpuctl monitor topology`) parity."""

from __future__ import annotations

import socket
import threading

import uvicorn
from fastapi.testclient import TestClient
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app
from gpu_platform_cli.main import app as cli_app
from gpu_platform_client import GpuCloud
from typer.testing import CliRunner


def test_cluster_topology_smart_merge_rbac_and_v42_console(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v42-topology-cursor-secret-over-32-bytes", profile="local"
    )
    client = TestClient(app)

    # 0) Version check
    ver = client.get("/version").json()
    assert ver["version"].startswith("4.")

    # 1) Bootstrap PlatformSuperAdmin & create Researcher user
    boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={
            "username": "topo_admin",
            "password": "AdminPassword123!",
            "display_name": "Topology Admin",
        },
    )
    assert boot.status_code == 201
    admin_tok = boot.json()["access_token"]
    hdr_admin = {"Authorization": f"Bearer {admin_tok}"}

    u_res = client.post(
        "/api/v1/users",
        headers=hdr_admin,
        json={
            "username": "topo_researcher",
            "password": "ResearcherPassword123!",
            "role": "Researcher",
            "team_id": "nlp-core",
        },
    )
    assert u_res.status_code == 201
    r_login = client.post(
        "/api/v1/auth/login",
        json={"username": "topo_researcher", "password": "ResearcherPassword123!"},
    )
    assert r_login.status_code == 200
    hdr_res = {"Authorization": f"Bearer {r_login.json()['access_token']}"}

    # 2) Initial topology is empty, Researcher can read (200) but cannot sync (403)
    t0 = client.get("/api/v1/cluster-monitor/topology?include_k8s=false", headers=hdr_res)
    assert t0.status_code == 200
    assert t0.json()["cluster"]["total_nodes"] == 0

    sync_denied = client.post(
        "/api/v1/cluster-monitor/topology/sync",
        headers=hdr_res,
        json={"mode": "demo"},
    )
    assert sync_denied.status_code == 403

    # 3) Admin syncs multi-rack demo topology twice to build multi-point 4-metric time-series
    s1 = client.post(
        "/api/v1/cluster-monitor/topology/sync",
        headers=hdr_admin,
        json={"mode": "demo"},
    )
    assert s1.status_code == 200
    s2 = client.post(
        "/api/v1/cluster-monitor/topology/sync",
        headers=hdr_admin,
        json={"mode": "demo"},
    )
    assert s2.status_code == 200
    topo = s2.json()
    assert topo["sync_result"]["synced_source"] == "demo_topology"
    assert topo["cluster"]["total_nodes"] == 3
    assert topo["cluster"]["total_gpus"] == 12
    assert topo["cluster"]["total_vram_gib"] > 0
    assert topo["cluster"]["used_vram_gib"] > 0
    assert topo["cluster"]["vram_util_pct"] > 0
    assert len(topo["zones"]) == 2
    assert len(topo["history"]) >= 2

    # Verify 4-chart telemetry fields in history points
    pt = topo["history"][-1]
    for field in (
        "avg_sm_util_pct",
        "vram_util_pct",
        "used_vram_gib",
        "total_vram_gib",
        "avg_temp_c",
        "total_power_kw",
        "allocated_gpus",
        "free_gpus",
        "warning_gpus",
        "pending_queue_depth",
    ):
        assert field in pt

    # Verify NVSwitch / MIG / Pod metadata in zone nodes
    all_nodes = [n for z in topo["zones"] for n in z["nodes"]]
    h100_node = next(n for n in all_nodes if n["node"] == "gpu-node-h100-01")
    assert "NVSwitch" in h100_node["nvlink_fabric"]
    assert len(h100_node["pods"]) >= 2
    mig_gpu = next(g for g in h100_node["gpus"] if g["gpu_index"] == 2)
    assert mig_gpu["mig_profile"] == "3g.40gb"
    assert len(mig_gpu["mig_slices"]) == 1

    # 4) Allocate a live GPU via Smart GPU Allocator and verify it merges into Topology Map!
    alloc = client.post(
        "/api/v1/allocator/allocate",
        headers=hdr_admin,
        json={
            "workload_name": "v42-topo-smoke",
            "workload_type": "finetuning_lora",
            "model_params_b": 14,
            "objective": "balanced",
        },
    )
    assert alloc.status_code == 201
    alloc_rec = alloc.json()["allocation"]
    assert alloc_rec["status"] == "Active"

    topo_after = client.get(
        "/api/v1/cluster-monitor/topology?include_k8s=false", headers=hdr_admin
    ).json()
    assert topo_after["cluster"]["active_smart_allocations"] >= 1
    placed_slots = [
        g
        for z in topo_after["zones"]
        for n in z["nodes"]
        for g in n["gpus"]
        if g.get("smart_allocation_id") == alloc_rec["id"]
    ]
    assert len(placed_slots) >= 1
    assert placed_slots[0]["allocated"] is True

    # 5) Verify v4.2.0 /ui HTML markers (Auto-Onboarding Gate, Topology Map & 4 SVG Charts)
    ui = client.get("/ui")
    assert ui.status_code == 200
    for marker in (
        "bootAuthGate",
        "loginPasswordConfirm",
        "continueGuestBtn",
        "Create First Admin",
        "overviewTopologySummary",
        "v42TopologyPanel",
        "topoDiagram",
        "topoInspector",
        "syncK8sTopoBtn",
        "syncDemoTopoBtn",
        "v42MonitoringCharts",
        "chartSmSvg",
        "chartVramSvg",
        "chartThermalSvg",
        "chartAllocSvg",
        "nocRefreshInterval",
    ):
        assert marker in ui.text, f"Missing v4.2.0 UI marker: {marker}"

    # 6) Verify Python SDK & CLI (`gpuctl monitor topology`) against live uvicorn thread
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    cfg = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
    srv = uvicorn.Server(cfg)
    th = threading.Thread(target=srv.run, daemon=True)
    th.start()
    while not srv.started:
        pass
    try:
        base_url = f"http://127.0.0.1:{port}"
        with GpuCloud(url=base_url, api_key=admin_tok) as sdk:
            sdk_topo = sdk.cluster_topology(include_k8s=False)
            assert sdk_topo["cluster"]["total_nodes"] == 3
            sdk_sync = sdk.sync_cluster_topology(mode="demo")
            assert sdk_sync["sync_result"]["synced_source"] == "demo_topology"

        runner = CliRunner()
        res_cli = runner.invoke(
            cli_app,
            ["--url", base_url, "--api-key", admin_tok, "monitor", "topology", "--no-k8s"],
        )
        assert res_cli.exit_code == 0, res_cli.output
        assert "gpu-node-h100-01" in res_cli.output
    finally:
        srv.should_exit = True
        th.join(timeout=3)
