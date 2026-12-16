"""v4.21.0 Tests: APEX v2 (Deadline-Safe Regret Bipartite, Relative Fair-Share Deficit,
Soft Gang Anti-Fragmentation, Speculative Anti-Mismatch Deferral, Blended SRPT-LAS).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from gpu_platform.application.advanced_scheduler import (
    compute_apex_throughput_flow_score,
    match_apex_bipartite_batch,
)
from gpu_platform.application.scheduling_policy import PluggableSchedulerEngine
from gpu_platform.application.state_store import MemoryStateStore, init_platform_extensions
from gpu_platform.transport.api import create_app


def test_v421_deadline_slack_inversion_fix() -> None:
    """Deadline-Safe Shield MUST prefer fast Blackwell (meets deadline) over slow TITAN-RTX (misses deadline)."""
    now_dt = datetime.now(UTC)
    now_ts = now_dt.timestamp()
    # 120m baseline FP8 job with 95m deadline: meets on Blackwell (~45m), misses on TITAN-RTX (~105m)!
    dl = (now_dt + timedelta(minutes=95)).isoformat()
    skus = ["NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition", "NVIDIA-TITAN-RTX"]

    s_fast = compute_apex_throughput_flow_score(
        workload_profile="llm_fp8",
        target_gpu_sku="NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
        estimated_minutes=120.0,
        expected_sm_util_pct=85.0,
        deadline_iso=dl,
        now_ts=now_ts,
        available_skus=skus,
    )
    s_slow = compute_apex_throughput_flow_score(
        workload_profile="llm_fp8",
        target_gpu_sku="NVIDIA-TITAN-RTX",
        estimated_minutes=120.0,
        expected_sm_util_pct=85.0,
        deadline_iso=dl,
        now_ts=now_ts,
        available_skus=skus,
    )
    assert s_fast["apex_version"] in {"v2", "v3", "v4", "v5"}
    assert s_fast["slack_minutes"] > 0.0
    assert s_slow["slack_minutes"] < 0.0
    # Fast Blackwell must massively beat slow TITAN-RTX (no deadline-slack inversion!)
    assert s_fast["deadline_shield"] > s_slow["deadline_shield"] + 1000.0
    assert s_fast["bipartite_utility"] > s_slow["bipartite_utility"] + 1500.0


def test_v421_whale_fair_share_deficit_protection() -> None:
    """Relative Sliding-Window Fair-Share Deficit protects small teams under heavy whale load."""
    eng = PluggableSchedulerEngine(state_store=MemoryStateStore())
    eng.set_policy("t1", {"algorithm": "apex_throughput_flow"})
    now_ts = datetime.now(UTC).timestamp()

    # Whale team consumed 120 GPU-hours recently; small-lab consumed 0
    eng.record_team_usage(tenant_id="t1", team_id="whale-team", gpu_hours=120.0, now_ts=now_ts)
    j_whale = eng.submit_job(
        tenant_id="t1",
        owner_id="user:whale",
        name="whale-lora",
        team_id="whale-team",
        gpus=1,
        gpu_sku="NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
        workload_profile="llm_fp8",
        estimated_minutes=90.0,
        now_ts=now_ts,
    )
    j_small = eng.submit_job(
        tenant_id="t1",
        owner_id="user:researcher",
        name="small-lab-lora",
        team_id="small-lab",
        gpus=1,
        gpu_sku="NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
        workload_profile="llm_fp8",
        estimated_minutes=90.0,
        now_ts=now_ts,
    )
    ranked = eng.rank_queue("t1", now_ts=now_ts)
    assert ranked[0]["job_id"] == j_small["id"]
    assert ranked[1]["job_id"] == j_whale["id"]
    assert ranked[0]["score_breakdown"]["team_fair_share_deficit"] > 0.0
    assert ranked[1]["score_breakdown"]["team_fair_share_deficit"] < 0.0


def test_v421_gang_antifrag_speculative_defer_and_las_noise_resilience() -> None:
    """Verify soft gang anti-fragmentation, queue-bounded speculative deferral, and LAS blending."""
    now_ts = datetime.now(UTC).timestamp()

    # 1) Soft Gang Anti-Fragmentation: waiting 4-GPU gang on dgx-v1 (2/8 free) steers 1-GPU job to workstation1!
    gang_jobs = [
        {
            "id": "gang-4gpu",
            "team_id": "llm",
            "gpus": 4,
            "workload_profile": "llm_bf16",
            "estimated_minutes": 180.0,
            "priority_tier": "normal",
            "submitted_at_ts": now_ts - 30.0 * 60.0,
        },
        {
            "id": "small-1gpu",
            "team_id": "rag",
            "gpus": 1,
            "workload_profile": "embedding_eval",
            "estimated_minutes": 20.0,
            "expected_sm_util_pct": 30.0,
            "priority_tier": "normal",
            "submitted_at_ts": now_ts - 60.0,
        },
    ]
    nodes_gang = [
        {
            "node": "dgx-v1",
            "total_gpus": 8,
            "free_gpus": 2,
            "gpu_sku": "Tesla-V100-SXM2-32GB",
            "nvlink_enabled": True,
        },
        {"node": "workstation1", "total_gpus": 1, "free_gpus": 1, "gpu_sku": "NVIDIA-TITAN-RTX"},
    ]
    matches = match_apex_bipartite_batch(gang_jobs, nodes_gang, now_ts=now_ts)
    assert len(matches) == 1
    assert matches[0][0]["id"] == "small-1gpu"
    assert matches[0][1]["node"] == "workstation1"

    # 2) Queue-Bounded Speculative Anti-Mismatch Deferral:
    # Heavy 240m FP8 job sees TITAN-RTX free, while Blackwell frees in 10m -> defer instead of trapping on TITAN-RTX!
    defer_jobs = [
        {
            "id": "heavy-fp8",
            "team_id": "llm",
            "gpus": 1,
            "workload_profile": "llm_fp8",
            "estimated_minutes": 240.0,
            "expected_sm_util_pct": 90.0,
            "priority_tier": "normal",
            "submitted_at_ts": now_ts - 120.0,
        }
    ]
    nodes_defer = [
        {
            "node": "blackwell",
            "total_gpus": 1,
            "free_gpus": 0,
            "gpu_sku": "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
            "eta_free_minutes": 10.0,
        },
        {"node": "workstation1", "total_gpus": 1, "free_gpus": 1, "gpu_sku": "NVIDIA-TITAN-RTX"},
    ]
    deferred_matches = match_apex_bipartite_batch(
        defer_jobs, nodes_defer, now_ts=now_ts, enable_speculative_defer=True
    )
    assert (
        deferred_matches == []
    )  # Deferred so it grabs Blackwell in 10m instead of running 200m+ on TITAN-RTX!

    # 3) Blended SRPT-LAS Noise Resilience: a misestimated "15m" job that already burned 60m GPU time
    #    must rank LOWER than a fresh 15m job!
    fresh_15m = compute_apex_throughput_flow_score(
        workload_profile="llm_bf16",
        target_gpu_sku="NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
        estimated_minutes=15.0,
        attained_gpu_minutes=0.0,
    )
    bogus_15m = compute_apex_throughput_flow_score(
        workload_profile="llm_bf16",
        target_gpu_sku="NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
        estimated_minutes=15.0,
        attained_gpu_minutes=60.0,
    )
    assert fresh_15m["srpt_component"] > bogus_15m["srpt_component"]


def test_v421_heterogeneous_bipartite_dispatch_and_version(h) -> None:
    """PluggableSchedulerEngine.dispatch_tick runs APEX v2 bipartite matching on heterogeneous nodes."""
    eng = PluggableSchedulerEngine(state_store=MemoryStateStore())
    eng.set_policy("t1", {"algorithm": "apex_throughput_flow"})
    now_ts = datetime.now(UTC).timestamp()

    j_embed = eng.submit_job(
        tenant_id="t1",
        owner_id="user:rag",
        name="rag-embed",
        team_id="rag",
        gpus=1,
        workload_profile="embedding_eval",
        estimated_minutes=12.0,
        expected_sm_util_pct=25.0,
        now_ts=now_ts,
    )
    j_fp8 = eng.submit_job(
        tenant_id="t1",
        owner_id="user:llm",
        name="fp8-lora",
        team_id="llm",
        gpus=1,
        workload_profile="llm_fp8",
        estimated_minutes=240.0,
        expected_sm_util_pct=90.0,
        now_ts=now_ts,
    )
    res = eng.dispatch_tick(
        "t1",
        cluster_nodes=[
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
    assert len(res["dispatched"]) == 2
    by_id = {d["job_id"]: d for d in res["dispatched"]}
    assert by_id[j_fp8["id"]]["assigned_nodes"][0]["node"] == "blackwell"
    assert by_id[j_embed["id"]]["assigned_nodes"][0]["node"] == "workstation1"
    assert by_id[j_fp8["id"]]["apex_version"] in {"v2", "v3", "v4", "v5"}

    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, "test-secret-v421-apex-v2-32chars!", profile="local")
    client = TestClient(app)
    assert client.get("/version").json()["version"] == "4.36.0"
