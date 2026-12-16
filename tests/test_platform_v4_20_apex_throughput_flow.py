"""v4.20.0 Tests: `apex_throughput_flow` Global Comparative-Advantage Bipartite Scheduling & Allocation."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from gpu_platform.application.advanced_scheduler import (
    compute_apex_throughput_flow_score,
    match_apex_bipartite_batch,
)
from gpu_platform.application.cluster_monitor import ClusterMonitorManager
from gpu_platform.application.scheduling_policy import (
    SUPPORTED_ALGORITHMS,
    PluggableSchedulerEngine,
)
from gpu_platform.application.smart_gpu_allocator import SmartGpuAllocatorManager
from gpu_platform.application.state_store import MemoryStateStore, init_platform_extensions
from gpu_platform.transport.api import create_app


def test_v420_apex_bipartite_comparative_advantage_matching() -> None:
    """Ricardo's Comparative Advantage: simultaneously route heavy FP8 -> Blackwell and short embedding -> TITAN-RTX."""
    now_ts = datetime.now(UTC).timestamp()
    queued_jobs = [
        {
            "id": "job-embed",
            "team_id": "rag",
            "gpus": 1,
            "workload_profile": "embedding_eval",
            "estimated_minutes": 15.0,
            "expected_sm_util_pct": 25.0,
            "priority_tier": "normal",
            "submitted_at_ts": now_ts - 60.0,
        },
        {
            "id": "job-fp8-train",
            "team_id": "llm",
            "gpus": 1,
            "workload_profile": "llm_fp8",
            "estimated_minutes": 240.0,
            "expected_sm_util_pct": 90.0,
            "priority_tier": "normal",
            "submitted_at_ts": now_ts - 60.0,
        },
    ]
    cluster_nodes = [
        {
            "node": "blackwell",
            "total_gpus": 1,
            "free_gpus": 1,
            "gpu_sku": "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
        },
        {"node": "workstation1", "total_gpus": 1, "free_gpus": 1, "gpu_sku": "NVIDIA-TITAN-RTX"},
    ]

    matches = match_apex_bipartite_batch(queued_jobs, cluster_nodes, now_ts=now_ts)
    assert len(matches) == 2
    by_job = {j["id"]: nd["node"] for j, nd, _ in matches}
    assert by_job["job-fp8-train"] == "blackwell"
    assert by_job["job-embed"] == "workstation1"


def test_v420_apex_deadline_shield_and_lossless_downshift() -> None:
    now_dt = datetime.now(UTC)
    tight_dl = (now_dt + timedelta(minutes=55)).isoformat()
    now_ts = now_dt.timestamp()

    s_deadline = compute_apex_throughput_flow_score(
        workload_profile="llm_bf16",
        target_gpu_sku="NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
        estimated_minutes=60.0,
        expected_sm_util_pct=75.0,
        deadline_iso=tight_dl,
        now_ts=now_ts,
    )
    s_normal = compute_apex_throughput_flow_score(
        workload_profile="llm_bf16",
        target_gpu_sku="NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
        estimated_minutes=60.0,
        expected_sm_util_pct=75.0,
        now_ts=now_ts,
    )
    assert s_deadline["deadline_shield"] >= 2000.0
    assert s_deadline["bipartite_utility"] > s_normal["bipartite_utility"] + 2000.0

    # Cross-cluster SmartGpuAllocator with objective="apex" alias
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
            }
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
                    }
                ],
            }
        ],
        data_source="kubeconfig_remote_live",
    )
    cands = [
        {"id": "cls-local", "name": "local (4)", "status": "Connected"},
        {"id": "cls-bw", "name": "blackwell6000", "status": "Connected"},
    ]

    # Short 12m low-util embedding -> lossless downshift to TITAN-RTX!
    r_short = alloc.allocate_across_clusters(
        tenant_id="t1",
        owner="user:dev",
        candidate_clusters=cands,
        cluster_monitor_manager=cm,
        workload_type="embedding",
        model_params_b=1,
        objective="apex",
        estimated_minutes=12.0,
        expected_sm_util_pct=25.0,
        dry_run=True,
    )
    assert r_short["matched"] is True
    assert r_short["cluster_id"] == "cls-local"

    # Heavy 300m FP8 LoRA -> straight to Blackwell!
    r_heavy = alloc.allocate_across_clusters(
        tenant_id="t1",
        owner="user:lead",
        candidate_clusters=cands,
        cluster_monitor_manager=cm,
        workload_type="finetuning_lora",
        model_params_b=14,
        precision="fp8",
        objective="apex_throughput_flow",
        estimated_minutes=300.0,
        expected_sm_util_pct=90.0,
        dry_run=True,
    )
    assert r_heavy["matched"] is True
    assert r_heavy["cluster_id"] == "cls-bw"
    assert "BLACKWELL" in r_heavy["best_match"]["gpu_sku"].upper()


def test_v420_scheduler_engine_ui_and_mcp_e2e(h) -> None:
    assert "apex_throughput_flow" in SUPPORTED_ALGORITHMS
    assert len(SUPPORTED_ALGORITHMS) == 4

    eng = PluggableSchedulerEngine(state_store=MemoryStateStore())
    eng.set_policy("t1", {"algorithm": "apex_throughput_flow"})
    j1 = eng.submit_job(
        tenant_id="t1",
        owner_id="user:a",
        name="spot-long",
        gpus=1,
        gpu_sku="NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
        priority_tier="spot",
        estimated_minutes=300.0,
    )
    j2 = eng.submit_job(
        tenant_id="t1",
        owner_id="user:b",
        name="urgent-dl",
        gpus=1,
        gpu_sku="NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
        priority_tier="emergency",
        estimated_minutes=45.0,
        deadline_at=(datetime.now(UTC) + timedelta(minutes=60)).isoformat(),
    )
    ranked = eng.rank_queue("t1")
    assert ranked[0]["job_id"] == j2["id"]
    assert ranked[1]["job_id"] == j1["id"]

    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, "test-secret-v420-apex-flow-32chars!", profile="local")
    client = TestClient(app)
    boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin-v420", "password": "SuperSecretPassword123!"},
    )
    assert boot.status_code == 201
    tok = boot.json()["access_token"]
    assert client.get("/version").json()["version"] == "4.36.0"
    ui = client.get("/ui").text
    assert 'value="apex_throughput_flow"' in ui
    assert "4 Core Algorithms + Partitions" in ui

    mcp_res = client.post(
        "/mcp",
        headers={"Authorization": f"Bearer {tok}", "Accept": "application/json"},
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
    )
    assert mcp_res.status_code == 200
    assert "apex_throughput_flow" in json.dumps(mcp_res.json())
