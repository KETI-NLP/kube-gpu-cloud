"""v4.23.0 Tests: Core 4 Precision Streamlining (Queue Algorithms 12 -> 4, Allocator Objectives 6 -> 4,
Default Promotion to `apex_throughput_flow`, Safe DB Auto-Migration & Hard Legacy Pruning).
"""

from __future__ import annotations

import json
import re

import pytest
from fastapi.testclient import TestClient
from gpu_platform.application.advanced_scheduler import DEFAULT_PARTITIONS
from gpu_platform.application.scheduling_policy import (
    _NS_POLICY,
    DEFAULT_POLICY,
    SUPPORTED_ALGORITHMS,
    PluggableSchedulerEngine,
)
from gpu_platform.application.smart_gpu_allocator import (
    _OBJECTIVE_WEIGHTS,
    SmartGpuAllocatorManager,
)
from gpu_platform.application.state_store import MemoryStateStore, init_platform_extensions
from gpu_platform.transport.api import create_app


def test_v423_core4_queue_algorithms_and_safe_db_migration() -> None:
    """Strictly Core 4 queue algorithms remain; legacy DB records auto-migrate safely on read."""
    assert SUPPORTED_ALGORITHMS == frozenset(
        {"apex_throughput_flow", "drf", "deadline_edf", "fifo"}
    )
    assert DEFAULT_POLICY["algorithm"] == "apex_throughput_flow"

    # All built-in partitions use strictly Core 4 algorithms
    for pname, pdoc in DEFAULT_PARTITIONS.items():
        assert pdoc["algorithm"] in SUPPORTED_ALGORITHMS, (
            f"Partition {pname} uses retired {pdoc['algorithm']}"
        )

    # Legacy DB rows persisted before v4.23.0 auto-upgrade cleanly without crashing
    store = MemoryStateStore()
    store.put(
        _NS_POLICY, "tenant-legacy-prio", {"algorithm": "priority"}, tenant_id="tenant-legacy-prio"
    )
    store.put(
        _NS_POLICY,
        "tenant-legacy-fs",
        {"algorithm": "fair_share_decay"},
        tenant_id="tenant-legacy-fs",
    )
    store.put(
        _NS_POLICY, "tenant-legacy-mf", {"algorithm": "multifactor"}, tenant_id="tenant-legacy-mf"
    )

    eng = PluggableSchedulerEngine(state_store=store)
    assert eng.get_policy("tenant-legacy-prio")["algorithm"] == "apex_throughput_flow"
    assert eng.get_policy("tenant-legacy-fs")["algorithm"] == "drf"
    assert eng.get_policy("tenant-legacy-mf")["algorithm"] == "apex_throughput_flow"

    # Explicit set_policy rejects retired redundant algorithms cleanly
    for retired in (
        "priority",
        "sjf_fast_lane",
        "tiresias_las",
        "easy_backfill",
        "multifactor",
        "efficiency_rightsize",
    ):
        with pytest.raises(ValueError, match="Unsupported algorithm"):
            eng.set_policy("t1", {"algorithm": retired})

    # All 4 core algorithms work cleanly in What-If simulate_policies
    eng.submit_job(tenant_id="t1", owner_id="u1", name="j1", gpus=1, estimated_minutes=30.0)
    sim = eng.simulate_policies(
        "t1",
        algorithms=["apex_throughput_flow", "drf", "deadline_edf", "fifo"],
        cluster_nodes=[{"node": "n0", "total_gpus": 4, "free_gpus": 4}],
    )
    assert [c["algorithm"] for c in sim["comparisons"]] == [
        "apex_throughput_flow",
        "drf",
        "deadline_edf",
        "fifo",
    ]


def test_v423_core4_allocator_objectives_and_ui_mcp_surface(h) -> None:
    """Strictly Core 4 allocator objectives remain, defaulting to apex_throughput_flow with safe aliases."""
    assert set(_OBJECTIVE_WEIGHTS.keys()) == {
        "apex_throughput_flow",
        "max_performance",
        "min_cost",
        "min_fragmentation",
    }

    # Legacy aliases ('balanced', 'efficiency_rightsize') seamlessly resolve to apex_throughput_flow
    from gpu_platform.application.cluster_monitor import ClusterMonitorManager

    store = MemoryStateStore()
    cm = ClusterMonitorManager(state_store=store)
    alloc = SmartGpuAllocatorManager(state_store=store)
    cm.ingest_snapshot(
        tenant_id="t1",
        cluster_id="cls-bw",
        nodes=[
            {
                "node": "blackwell",
                "ready": True,
                "gpus": [
                    {
                        "gpu_index": 0,
                        "gpu_sku": "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
                        "vram_total_gib": 95.6,
                    }
                ],
            }
        ],
        data_source="kubeconfig_remote_live",
    )
    cands = [{"id": "cls-bw", "name": "blackwell6000", "status": "Connected"}]
    r_default = alloc.allocate_across_clusters(
        tenant_id="t1",
        owner="user:dev",
        candidate_clusters=cands,
        cluster_monitor_manager=cm,
        workload_type="inference",
        model_params_b=7,
        dry_run=True,
    )
    assert r_default["matched"] is True
    assert r_default["objective"] == "apex_throughput_flow"
    r_legacy = alloc.allocate_across_clusters(
        tenant_id="t1",
        owner="user:dev",
        candidate_clusters=cands,
        cluster_monitor_manager=cm,
        workload_type="inference",
        model_params_b=7,
        objective="balanced",
        dry_run=True,
    )
    assert r_legacy["matched"] is True
    assert r_legacy["objective"] == "apex_throughput_flow"

    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, "test-secret-v423-core4-clean-32ch!", profile="local")
    client = TestClient(app)
    boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin-v423", "password": "SuperSecretPassword123!"},
    )
    assert boot.status_code == 201
    tok = boot.json()["access_token"]
    assert client.get("/version").json()["version"] == "4.36.0"

    # UI #v40Objective dropdown has strictly 4 options and defaults to apex_throughput_flow
    ui = client.get("/ui").text
    m = re.search(r'<select id="v40Objective">(.*?)</select>', ui, re.S)
    assert m is not None
    opts = re.findall(r'value="([^"]+)"', m.group(1))
    assert opts == ["apex_throughput_flow", "max_performance", "min_cost", "min_fragmentation"]
    assert "4 Core Algorithms + Partitions" in ui

    # MCP tools/list defaults objective to apex_throughput_flow and advertises only Core 4
    mcp_res = client.post(
        "/mcp",
        headers={"Authorization": f"Bearer {tok}", "Accept": "application/json"},
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
    )
    assert mcp_res.status_code == 200
    tools = {t["name"]: t for t in mcp_res.json()["result"]["tools"]}
    assert (
        tools["gpu_smart_allocate_gpu"]["inputSchema"]["properties"]["objective"]["default"]
        == "apex_throughput_flow"
    )
    assert "sjf_fast_lane" not in json.dumps(tools["gpu_scheduler_simulate"])
