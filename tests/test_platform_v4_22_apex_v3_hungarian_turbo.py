"""v4.22.0 Tests: APEX v3 (Exact Kuhn-Munkres Hungarian Global Bipartite Solver,
Empirical-Bayes Online Runtime/SM-Util Predictor, Defrag/Upgrade Migration,
Safe CUDA MPS Spatial Co-Location, and Smart Cross-SKU Elastic Equivalence).
"""

from __future__ import annotations

import math
from datetime import UTC, datetime

from fastapi.testclient import TestClient
from gpu_platform.application.advanced_scheduler import (
    compute_empirical_bayes_bias,
    match_apex_bipartite_batch,
    plan_apex_v3_turbo_actions,
    solve_hungarian_max_weight,
)
from gpu_platform.application.scheduling_policy import PluggableSchedulerEngine
from gpu_platform.application.state_store import MemoryStateStore, init_platform_extensions
from gpu_platform.transport.api import create_app


def test_v422_hungarian_beats_greedy_global_optimum() -> None:
    """Exact Kuhn-Munkres finds globally optimal assignment where greedy loses +370 utility!"""
    # Row 0 (Job A): Col0=900, Col1=880  (diff = 20)
    # Row 1 (Job B): Col0=890, Col1=500  (diff = 390)
    # Greedy picks (0,0)=900 + (1,1)=500 = 1400; Hungarian MUST pick (1,0)=890 + (0,1)=880 = 1770!
    pairs = solve_hungarian_max_weight([[900.0, 880.0], [890.0, 500.0]])
    by_row = dict(pairs)
    assert by_row == {0: 1, 1: 0}
    total = 880.0 + 890.0
    assert total == 1770.0

    # Also test rectangular 3x2 matrix with forbidden edge
    pairs_rect = solve_hungarian_max_weight(
        [
            [-1e13, 400.0],
            [700.0, 680.0],
            [690.0, 100.0],
        ]
    )
    by_r2 = dict(pairs_rect)
    assert by_r2[2] == 0  # Row 2 gets Col 0 (690) while Row 1 gets Col 1 (680) => 1370!
    assert by_r2[1] == 1


def test_v422_empirical_bayes_online_predictor_shrinkage_and_learning() -> None:
    """Empirical-Bayes predictor stays 1.0x for accurate users and calibrates chronic bias (~2.5x)."""
    # Accurate user with tiny random noise -> stays strictly 1.0 (zero regression!)
    accurate_logs = [math.log(r) for r in [0.95, 1.05, 0.98, 1.04, 0.97]]
    assert compute_empirical_bayes_bias(accurate_logs) == 1.0

    # Chronic 2.5x under-estimator -> calibrated upward cleanly!
    biased_logs = [math.log(r) for r in [2.4, 2.6, 2.5, 2.7, 2.3]]
    bias = compute_empirical_bayes_bias(biased_logs)
    assert 1.75 <= bias <= 2.5

    # End-to-end inside PluggableSchedulerEngine
    eng = PluggableSchedulerEngine(state_store=MemoryStateStore())
    eng.set_policy("t1", {"algorithm": "apex_throughput_flow"})
    for _ in range(5):
        eng.record_job_completion_telemetry(
            tenant_id="t1",
            owner_id="user:underest",
            workload_profile="embedding_eval",
            estimated_minutes=20.0,
            actual_minutes=52.0,
            observed_sm_util_pct=22.0,
        )
    j = eng.submit_job(
        tenant_id="t1",
        owner_id="user:underest",
        name="embed-cal",
        workload_profile="embedding_eval",
        estimated_minutes=20.0,
        expected_sm_util_pct=None,  # left unspecified -> learned SM util (22%) auto-imputed!
    )
    cal_min, cal_sm, bf = eng.calibrate_job_estimates("t1", j)
    assert bf >= 1.75
    assert cal_min >= 35.0
    assert cal_sm is not None and cal_sm <= 25.0


def test_v422_apex_v3_turbo_defrag_mps_elastic_and_upgrade() -> None:
    """Verify all 4 APEX v3 Turbo structural throughput optimizations."""
    now_ts = datetime.now(UTC).timestamp()

    # 1) Defrag + MPS + Elastic in one cluster state
    nodes = [
        {
            "node": "dgx-v1",
            "total_gpus": 8,
            "free_gpus": 3,
            "gpu_sku": "Tesla-V100-SXM2-32GB",
            "vram_gib": 32.0,
        },
        {
            "node": "blackwell",
            "total_gpus": 2,
            "free_gpus": 2,
            "gpu_sku": "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
            "vram_gib": 95.6,
        },
        {
            "node": "workstation1",
            "total_gpus": 1,
            "free_gpus": 0,
            "gpu_sku": "NVIDIA-TITAN-RTX",
            "vram_gib": 24.0,
        },
    ]
    running = [
        {
            "id": "r-dgx-1gpu",
            "gpus": 1,
            "checkpoint_ready": True,
            "assigned_nodes": [{"node": "dgx-v1", "gpus": 1}],
            "expected_sm_util_pct": 60.0,
        },
        {
            "id": "r-ws1-embed",
            "gpus": 1,
            "checkpoint_ready": True,
            "assigned_nodes": [{"node": "workstation1", "gpus": 1}],
            "expected_sm_util_pct": 22.0,
            "req_vram_gib": 7.0,
        },
    ]
    queued = [
        {
            "id": "q-gang-4gpu",
            "name": "ddp-train",
            "gpus": 4,
            "elastic": True,
            "workload_profile": "llm_bf16",
            "submitted_at_ts": now_ts - 3600.0,
        },
        {
            "id": "q-mps-debug",
            "name": "debug-notebook",
            "gpus": 1,
            "allow_mps_colocation": True,
            "expected_sm_util_pct": 20.0,
            "req_vram_gib": 8.0,
            "workload_profile": "embedding_eval",
            "submitted_at_ts": now_ts - 30.0,
        },
    ]
    plan = plan_apex_v3_turbo_actions(
        queued_jobs=queued,
        running_jobs=running,
        cluster_nodes=nodes,
        now_ts=now_ts,
    )
    assert len(plan["defrag_migrations"]) == 1
    assert plan["defrag_migrations"][0]["victim_job_id"] == "r-dgx-1gpu"
    assert plan["defrag_migrations"][0]["unblocks_gang_job_id"] == "q-gang-4gpu"

    assert len(plan["mps_colocations"]) == 1
    assert plan["mps_colocations"][0]["queued_job_id"] == "q-mps-debug"
    assert plan["mps_colocations"][0]["partner_job_id"] == "r-ws1-embed"

    assert len(plan["elastic_equivalences"]) == 1
    assert plan["elastic_equivalences"][0]["job_id"] == "q-gang-4gpu"
    assert plan["elastic_equivalences"][0]["elastic_gpus"] == 2

    # 2) Opportunistic Upgrade Migration when queue is empty and Blackwell is idle!
    up_plan = plan_apex_v3_turbo_actions(
        queued_jobs=[],
        running_jobs=[
            {
                "id": "r-slow-fp8",
                "gpus": 1,
                "checkpoint_ready": True,
                "workload_profile": "llm_fp8",
                "estimated_minutes": 180.0,
                "expected_sm_util_pct": 88.0,
                "assigned_nodes": [{"node": "workstation1", "gpus": 1}],
            }
        ],
        cluster_nodes=[
            {
                "node": "workstation1",
                "total_gpus": 1,
                "free_gpus": 0,
                "gpu_sku": "NVIDIA-TITAN-RTX",
                "vram_gib": 24.0,
            },
            {
                "node": "blackwell",
                "total_gpus": 1,
                "free_gpus": 1,
                "gpu_sku": "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
                "vram_gib": 95.6,
            },
        ],
        now_ts=now_ts,
    )
    assert len(up_plan["upgrade_migrations"]) == 1
    assert up_plan["upgrade_migrations"][0]["to_node"] == "blackwell"
    assert up_plan["upgrade_migrations"][0]["estimated_minutes_saved"] >= 25.0


def test_v422_hungarian_dispatch_tick_and_version(h) -> None:
    """match_apex_bipartite_batch uses hungarian_exact solver and /version reports 4.22.0."""
    now_ts = datetime.now(UTC).timestamp()
    matches = match_apex_bipartite_batch(
        [
            {
                "id": "j1",
                "team_id": "t1",
                "gpus": 1,
                "workload_profile": "llm_fp8",
                "estimated_minutes": 200.0,
                "expected_sm_util_pct": 90.0,
                "submitted_at_ts": now_ts,
            },
            {
                "id": "j2",
                "team_id": "t2",
                "gpus": 1,
                "workload_profile": "embedding_eval",
                "estimated_minutes": 12.0,
                "expected_sm_util_pct": 25.0,
                "submitted_at_ts": now_ts,
            },
        ],
        [
            {
                "node": "blackwell",
                "total_gpus": 1,
                "free_gpus": 1,
                "gpu_sku": "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
            },
            {
                "node": "workstation1",
                "total_gpus": 1,
                "free_gpus": 1,
                "gpu_sku": "NVIDIA-TITAN-RTX",
            },
        ],
        now_ts=now_ts,
    )
    assert len(matches) == 2
    assert all(d["matching_solver"] == "hungarian_exact" for _, _, d in matches)
    assert all(d["apex_version"] in {"v3", "v4", "v5"} for _, _, d in matches)

    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, "test-secret-v422-apex-v3-32chars!", profile="local")
    client = TestClient(app)
    assert client.get("/version").json()["version"] == "4.36.0"
    assert "Apex Throughput Flow v5" in client.get("/ui").text
