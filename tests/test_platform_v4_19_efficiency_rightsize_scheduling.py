"""v4.19.0 Tests: efficiency_rightsize (Amdahl's Law Duration x Utilization x Diminishing-Returns Opportunity-Cost Scheduling)."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient
from gpu_platform.application.advanced_scheduler import compute_rightsize_efficiency
from gpu_platform.application.cluster_monitor import ClusterMonitorManager
from gpu_platform.application.scheduling_policy import (
    SUPPORTED_ALGORITHMS,
    PluggableSchedulerEngine,
)
from gpu_platform.application.smart_gpu_allocator import SmartGpuAllocatorManager
from gpu_platform.application.state_store import MemoryStateStore, init_platform_extensions
from gpu_platform.transport.api import create_app


def test_v419_amdahl_rightsize_downshifts_short_low_util_and_reserves_flagship_for_heavy() -> None:
    fleet = [
        "NVIDIA-TITAN-RTX",
        "NVIDIA-GB10",
        "Tesla-V100-SXM2-32GB",
        "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
    ]

    # 1) Short, low-utilization embedding job (15 min, 25% SM util):
    #    TITAN-RTX vs Blackwell has negligible real-time difference -> TITAN MUST outscore Blackwell!
    rs_titan_short = compute_rightsize_efficiency(
        workload_profile="embedding_eval",
        target_gpu_sku="NVIDIA-TITAN-RTX",
        estimated_minutes=15.0,
        expected_sm_util_pct=25.0,
        available_skus=fleet,
    )
    rs_bw_short = compute_rightsize_efficiency(
        workload_profile="embedding_eval",
        target_gpu_sku="NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
        estimated_minutes=15.0,
        expected_sm_util_pct=25.0,
        available_skus=fleet,
    )
    assert rs_titan_short["downshift_recommended"] is True
    assert rs_titan_short["rightsize_score"] > rs_bw_short["rightsize_score"] + 30.0
    assert rs_titan_short["time_diff_vs_fastest_min"] < 5.0

    # 2) Long, high-utilization FP8 training job (360 min, 88% SM util):
    #    Blackwell saves hours over TITAN/V100 -> Blackwell MUST dramatically outscore TITAN!
    rs_titan_heavy = compute_rightsize_efficiency(
        workload_profile="llm_fp8",
        target_gpu_sku="NVIDIA-TITAN-RTX",
        estimated_minutes=360.0,
        expected_sm_util_pct=88.0,
        available_skus=fleet,
    )
    rs_bw_heavy = compute_rightsize_efficiency(
        workload_profile="llm_fp8",
        target_gpu_sku="NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
        estimated_minutes=360.0,
        expected_sm_util_pct=88.0,
        available_skus=fleet,
    )
    assert rs_bw_heavy["downshift_recommended"] is False
    assert rs_bw_heavy["time_saved_over_cheapest_min"] >= 150.0
    assert rs_bw_heavy["rightsize_score"] > rs_titan_heavy["rightsize_score"] + 40.0


def test_v419_cross_cluster_allocator_rightsizing_local_vs_blackwell() -> None:
    store = MemoryStateStore()
    cm = ClusterMonitorManager(state_store=store)
    alloc = SmartGpuAllocatorManager(state_store=store)

    cm.ingest_snapshot(
        tenant_id="t1",
        cluster_id="cls-local",
        nodes=[
            {
                "node": "workstation1",
                "ready": True,
                "gpus": [{"gpu_index": 0, "gpu_sku": "NVIDIA-TITAN-RTX", "vram_total_gib": 24.0}],
            },
            {
                "node": "spark-6bd6",
                "ready": True,
                "gpus": [{"gpu_index": 0, "gpu_sku": "NVIDIA-GB10", "vram_total_gib": 24.0}],
            },
        ],
        data_source="kubeconfig_remote_live",
    )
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
                    },
                    {
                        "gpu_index": 1,
                        "gpu_sku": "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
                        "vram_total_gib": 95.6,
                    },
                ],
            },
            {
                "node": "dgx-v1",
                "ready": True,
                "gpus": [
                    {"gpu_index": 0, "gpu_sku": "Tesla-V100-SXM2-32GB", "vram_total_gib": 32.0}
                ],
            },
        ],
        data_source="kubeconfig_remote_live",
    )
    candidates = [
        {"id": "cls-local", "name": "local (4)", "status": "Connected"},
        {"id": "cls-bw", "name": "blackwell6000", "status": "Connected"},
    ]

    # 1) Short, low-util 3B inference (12 min, 25% SM util) -> MUST downshift to cls-local (TITAN-RTX or GB10), preserving Blackwell!
    short_res = alloc.allocate_across_clusters(
        tenant_id="t1",
        owner="user:dev",
        candidate_clusters=candidates,
        cluster_monitor_manager=cm,
        workload_name="short-low-util-inf",
        workload_type="inference",
        model_params_b=3,
        precision="bf16",
        objective="efficiency_rightsize",
        estimated_minutes=12.0,
        expected_sm_util_pct=25.0,
        dry_run=True,
    )
    assert short_res["matched"] is True
    assert short_res["cluster_id"] == "cls-local"
    assert short_res["best_match"]["rightsize_analysis"]["downshift_recommended"] is True

    # 2) Long, high-util 14B FP8 training/finetuning (360 min, 90% SM util) -> MUST pick cls-bw Blackwell!
    heavy_res = alloc.allocate_across_clusters(
        tenant_id="t1",
        owner="user:lead",
        candidate_clusters=candidates,
        cluster_monitor_manager=cm,
        workload_name="long-heavy-fp8-train",
        workload_type="finetuning_lora",
        model_params_b=14,
        precision="fp8",
        objective="rightsize",  # verify alias!
        estimated_minutes=360.0,
        expected_sm_util_pct=90.0,
        dry_run=True,
    )
    assert heavy_res["matched"] is True
    assert heavy_res["cluster_id"] == "cls-bw"
    assert "BLACKWELL" in heavy_res["best_match"]["gpu_sku"].upper()
    assert heavy_res["best_match"]["rightsize_analysis"]["downshift_recommended"] is False


def test_v419_scheduler_queue_ranking_and_mcp_e2e(h) -> None:
    # Since v4.23.0, efficiency_rightsize is absorbed into the default apex_throughput_flow (Core 4)!
    assert "apex_throughput_flow" in SUPPORTED_ALGORITHMS
    assert len(SUPPORTED_ALGORITHMS) == 4

    # Queue ranking under apex_throughput_flow: on flagship Blackwell SKU, heavy FP8 job outranks short IO embed!
    eng = PluggableSchedulerEngine(state_store=MemoryStateStore())
    eng.set_policy("t1", {"algorithm": "apex_throughput_flow"})
    j_short = eng.submit_job(
        tenant_id="t1",
        owner_id="user:intern",
        name="short-embed",
        gpus=1,
        gpu_sku="NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
        workload_profile="embedding_eval",
        estimated_minutes=10.0,
        expected_sm_util_pct=20.0,
    )
    j_heavy = eng.submit_job(
        tenant_id="t1",
        owner_id="user:lead",
        name="heavy-fp8-train",
        gpus=1,
        gpu_sku="NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
        workload_profile="llm_fp8",
        estimated_minutes=300.0,
        expected_sm_util_pct=90.0,
    )
    ranked = eng.rank_queue("t1")
    assert ranked[0]["job_id"] == j_heavy["id"]
    assert ranked[1]["job_id"] == j_short["id"]

    # End-to-end API + UI + MCP version & objective check
    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, "test-secret-v419-rightsize-32chars!!", profile="local")
    client = TestClient(app)
    boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin-v419", "password": "SuperSecretPassword123!"},
    )
    assert boot.status_code == 201
    tok = boot.json()["access_token"]
    assert client.get("/version").json()["version"] == "4.36.0"
    ui = client.get("/ui").text
    assert 'value="apex_throughput_flow"' in ui
    assert "4 Core Algorithms + Partitions" in ui

    # Verify MCP tools/list advertises apex_throughput_flow & expected_sm_util_pct
    mcp_res = client.post(
        "/mcp",
        headers={"Authorization": f"Bearer {tok}", "Accept": "application/json"},
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
    )
    assert mcp_res.status_code == 200
    tools_text = json.dumps(mcp_res.json())
    assert "apex_throughput_flow" in tools_text
    assert "expected_sm_util_pct" in tools_text
    assert "expected_sm_util_pct" in tools_text
