"""v4.26.0 Tests: APEX v5 Stability-Hardened Scheduler
(Proactive CPU Drain-Back, Gentle DataLoader GPU Tie-Break, Zero-Blocking Almost-Done Soft Victim Order,
and Speed-Safe Thermal/ECC Health-Aware Placement & Live Checkpoint Evacuation).
"""

from __future__ import annotations

from fastapi.testclient import TestClient
from gpu_platform.application.advanced_scheduler import (
    compute_apex_throughput_flow_score,
    plan_apex_v4_surgical_spot_preemptions,
    plan_proactive_cpu_drain_back,
    plan_thermal_ecc_evacuations,
)
from gpu_platform.application.scheduling_policy import PluggableSchedulerEngine
from gpu_platform.application.state_store import MemoryStateStore, init_platform_extensions
from gpu_platform.transport.api import create_app


def test_v426_zero_blocking_almost_done_and_preemption_count_soft_victim_order() -> None:
    """Spot jobs >=85% done or already preempted must be picked LAST, while never blocking urgent SLAs."""
    now_ts = 1_760_000_000.0
    nodes = [
        {"node": "dgx-v1", "total_gpus": 2, "free_gpus": 0, "gpu_sku": "Tesla-V100-SXM2-32GB"},
    ]
    running = [
        {
            "id": "spot_almost_done",
            "gpus": 1,
            "priority_tier": "spot",
            "preemptible": True,
            "checkpoint_ready": True,
            "estimated_minutes": 100.0,
            "attained_gpu_minutes": 90.0,  # 90% done!
            "preemption_count": 0,
            "assigned_nodes": [{"node": "dgx-v1", "gpus": 1}],
        },
        {
            "id": "spot_young_fresh",
            "gpus": 1,
            "priority_tier": "spot",
            "preemptible": True,
            "checkpoint_ready": True,
            "estimated_minutes": 100.0,
            "attained_gpu_minutes": 20.0,  # 20% done
            "preemption_count": 0,
            "assigned_nodes": [{"node": "dgx-v1", "gpus": 1}],
        },
    ]
    queued = [
        {
            "id": "em_1gpu",
            "gpus": 1,
            "priority_tier": "emergency",
            "estimated_minutes": 30.0,
            "submitted_at_ts": now_ts - 60.0,
        }
    ]
    acts = plan_apex_v4_surgical_spot_preemptions(
        queued_jobs=queued, running_jobs=running, cluster_nodes=nodes, now_ts=now_ts
    )
    assert len(acts) == 1
    assert acts[0]["victim_job_id"] == "spot_young_fresh"

    # When ONLY the almost-done spot job exists, emergency SLA is STILL unblocked (zero-blocking!)
    acts2 = plan_apex_v4_surgical_spot_preemptions(
        queued_jobs=queued, running_jobs=[running[0]], cluster_nodes=nodes, now_ts=now_ts
    )
    assert len(acts2) == 1
    assert acts2[0]["victim_job_id"] == "spot_almost_done"


def test_v426_gentle_dataloader_tiebreak_and_health_risk_scoring() -> None:
    """Gentle DataLoader tie-break shifts equal-speed GPU jobs off CPU-hot hosts; thermal/ECC penalizes long jobs."""
    cool = compute_apex_throughput_flow_score(
        workload_profile="llm_bf16",
        target_gpu_sku="Tesla-V100-SXM2-32GB",
        estimated_minutes=120.0,
        gpus=4,
        node_cpu_util_after_pct=60.0,
        node_temp_c=55.0,
        node_ecc_sbe_count=0,
    )
    cpu_hot = compute_apex_throughput_flow_score(
        workload_profile="llm_bf16",
        target_gpu_sku="Tesla-V100-SXM2-32GB",
        estimated_minutes=120.0,
        gpus=4,
        node_cpu_util_after_pct=96.0,
        node_temp_c=55.0,
        node_ecc_sbe_count=0,
    )
    thermal_ecc = compute_apex_throughput_flow_score(
        workload_profile="llm_bf16",
        target_gpu_sku="Tesla-V100-SXM2-32GB",
        estimated_minutes=120.0,
        gpus=4,
        node_cpu_util_after_pct=60.0,
        node_temp_c=83.0,
        node_ecc_sbe_count=2,
    )
    assert cool["apex_version"] == "v5"
    assert cpu_hot["dataloader_tiebreak_adjustment"] < 0.0
    assert cool["bipartite_utility"] > cpu_hot["bipartite_utility"]
    assert thermal_ecc["health_risk_adjustment"] < -300.0
    assert cool["bipartite_utility"] > thermal_ecc["bipartite_utility"]


def test_v426_proactive_cpu_drain_back_and_speed_safe_thermal_evacuation() -> None:
    """1) Spilled CPU job on busy GPU node (>72% CPU) drains back when CPU-only node frees up.
    2) Thermal/ECC live evacuation moves long job to equal/fast healthy node, NEVER downgrades Blackwell to slow V100.
    """
    nodes_drain = [
        {
            "node": "storage",
            "total_gpus": 0,
            "free_gpus": 0,
            "total_cpus": 48,
            "free_cpus": 32,
            "total_memory_gib": 256.0,
            "free_memory_gib": 192.0,
        },
        {
            "node": "blackwell",
            "total_gpus": 6,
            "free_gpus": 4,
            "total_cpus": 128,
            "free_cpus": 24,
            "total_memory_gib": 512.0,
            "free_memory_gib": 160.0,
        },
    ]
    running_spill = [
        {
            "id": "cpu_etl_1",
            "gpus": 0,
            "cpus": 16,
            "memory_gib": 64.0,
            "preemptible": True,
            "spilled_on_gpu_node": True,
            "assigned_nodes": [{"node": "blackwell", "gpus": 0}],
        }
    ]
    drains = plan_proactive_cpu_drain_back(running_jobs=running_spill, cluster_nodes=nodes_drain)
    assert len(drains) == 1
    assert drains[0]["from_node"] == "blackwell"
    assert drains[0]["to_node"] == "storage"

    # Speed-safe evacuation: Blackwell (hot 83C) -> V100 (3x slower for llm_fp8) MUST NOT evacuate!
    nodes_slow = [
        {
            "node": "blackwell",
            "total_gpus": 2,
            "free_gpus": 0,
            "gpu_sku": "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
            "temp_c": 83.0,
            "ecc_sbe_count": 2,
        },
        {
            "node": "dgx-v1",
            "total_gpus": 4,
            "free_gpus": 4,
            "gpu_sku": "Tesla-V100-SXM2-32GB",
            "temp_c": 52.0,
            "ecc_sbe_count": 0,
        },
    ]
    long_fp8 = [
        {
            "id": "fp8_long",
            "gpus": 2,
            "workload_profile": "llm_fp8",
            "expected_sm_util_pct": 85.0,
            "estimated_minutes": 180.0,
            "attained_gpu_minutes": 20.0,
            "checkpoint_ready": True,
            "assigned_nodes": [{"node": "blackwell", "gpus": 2}],
        }
    ]
    ev_slow = plan_thermal_ecc_evacuations(running_jobs=long_fp8, cluster_nodes=nodes_slow)
    assert ev_slow == []

    # Speed-safe evacuation: dgx-v1 (hot 83C, V100) -> blackwell (healthy, faster!) MUST evacuate!
    nodes_fast = [
        {
            "node": "dgx-v1",
            "total_gpus": 4,
            "free_gpus": 2,
            "gpu_sku": "Tesla-V100-SXM2-32GB",
            "temp_c": 83.0,
            "ecc_sbe_count": 1,
        },
        {
            "node": "blackwell",
            "total_gpus": 4,
            "free_gpus": 4,
            "gpu_sku": "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
            "temp_c": 54.0,
            "ecc_sbe_count": 0,
        },
    ]
    long_v100 = [
        {
            "id": "bf16_long",
            "gpus": 2,
            "workload_profile": "llm_bf16",
            "expected_sm_util_pct": 80.0,
            "estimated_minutes": 180.0,
            "attained_gpu_minutes": 20.0,
            "checkpoint_ready": True,
            "assigned_nodes": [{"node": "dgx-v1", "gpus": 2}],
        }
    ]
    ev_fast = plan_thermal_ecc_evacuations(running_jobs=long_v100, cluster_nodes=nodes_fast)
    assert len(ev_fast) == 1
    assert ev_fast[0]["from_node"] == "dgx-v1"
    assert ev_fast[0]["to_node"] == "blackwell"
    assert ev_fast[0]["speed_retention_ratio"] >= 1.0


def test_v426_end_to_end_dispatch_evacuation_drainback_and_version(h) -> None:
    """End-to-end PluggableSchedulerEngine executes live drain-back & thermal evacuation and reports v4.26.0."""
    eng = PluggableSchedulerEngine(state_store=MemoryStateStore())
    now_ts = 1_760_000_000.0

    # Launch a long 2-GPU job on dgx-v1 while healthy
    j_gpu = eng.submit_job(
        tenant_id="t1",
        owner_id="user:ml",
        name="ddp-long-train",
        gpus=2,
        cpus=16,
        memory_gib=64.0,
        workload_profile="llm_bf16",
        estimated_minutes=180.0,
        now_ts=now_ts - 600.0,
    )
    d1 = eng.dispatch_tick(
        "t1",
        cluster_nodes=[
            {
                "node": "dgx-v1",
                "total_gpus": 4,
                "free_gpus": 4,
                "gpu_sku": "Tesla-V100-SXM2-32GB",
                "total_cpus": 80,
                "free_cpus": 80,
                "temp_c": 55.0,
            },
        ],
        now_ts=now_ts - 600.0,
    )
    assert len(d1["dispatched"]) == 1
    assert d1["dispatched"][0]["apex_version"] == "v5"

    # Next tick: dgx-v1 hits 83C + ECC SBE, while healthy blackwell has 2 free GPUs -> live speed-safe evacuation!
    d2 = eng.dispatch_tick(
        "t1",
        cluster_nodes=[
            {
                "node": "dgx-v1",
                "total_gpus": 4,
                "free_gpus": 2,
                "gpu_sku": "Tesla-V100-SXM2-32GB",
                "total_cpus": 80,
                "free_cpus": 64,
                "temp_c": 83.0,
                "ecc_sbe_count": 2,
            },
            {
                "node": "blackwell",
                "total_gpus": 4,
                "free_gpus": 4,
                "gpu_sku": "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
                "total_cpus": 128,
                "free_cpus": 128,
                "temp_c": 54.0,
                "ecc_sbe_count": 0,
            },
        ],
        now_ts=now_ts,
    )
    assert len(d2["health_evacuated_jobs"]) == 1
    assert d2["health_evacuated_jobs"][0]["job_id"] == j_gpu["id"]
    assert d2["health_evacuated_jobs"][0]["to_node"] == "blackwell"
    updated = eng.get_job(j_gpu["id"], tenant_id="t1")
    assert updated is not None and updated["assigned_nodes"][0]["node"] == "blackwell"

    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, "test-secret-v426-apex-v5-32chars!", profile="local")
    client = TestClient(app)
    assert client.get("/version").json()["version"] == "4.36.0"
    assert "Apex Throughput Flow v5" in client.get("/ui").text
