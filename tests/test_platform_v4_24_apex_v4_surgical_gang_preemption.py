"""v4.24.0 Tests: APEX v4 Surgical Spot-Only Preemption (Starving Gang Unlock,
Fast-Slot Deadline Upgrade, Short High-Tier Interactive Unblock — Zero Normal Interruptions).
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from gpu_platform.application.advanced_scheduler import (
    plan_apex_v4_surgical_spot_preemptions,
)
from gpu_platform.application.scheduling_policy import PluggableSchedulerEngine
from gpu_platform.application.state_store import MemoryStateStore, init_platform_extensions
from gpu_platform.transport.api import create_app


def test_v424_surgical_spot_preemption_for_gang_deadline_and_interactive() -> None:
    """Verify surgical spot preemption unlocks gangs, saves deadlines on fast GPUs, and never touches normal jobs."""
    now_dt = datetime.now(UTC)
    now_ts = now_dt.timestamp()

    # 1) Starving 4-GPU Gang unlock on dgx-v1 (2 free + 2 spot on dgx-v1 -> preempts spot only, NOT normal!)
    nodes_gang = [
        {"node": "dgx-v1", "total_gpus": 8, "free_gpus": 2, "gpu_sku": "Tesla-V100-SXM2-32GB"},
    ]
    running_gang = [
        {
            "id": "r-normal-protected",
            "priority_tier": "normal",
            "preemptible": False,
            "checkpoint_ready": True,
            "gpus": 4,
            "assigned_nodes": [{"node": "dgx-v1", "gpus": 4}],
        },
        {
            "id": "r-spot-victim",
            "priority_tier": "spot",
            "preemptible": True,
            "checkpoint_ready": True,
            "gpus": 2,
            "attained_gpu_minutes": 10.0,
            "assigned_nodes": [{"node": "dgx-v1", "gpus": 2}],
        },
    ]
    queued_gang = [
        {
            "id": "q-gang-4gpu",
            "priority_tier": "normal",
            "gpus": 4,
            "estimated_minutes": 180.0,
            "submitted_at_ts": now_ts - 35.0 * 60.0,
        }
    ]
    acts_gang = plan_apex_v4_surgical_spot_preemptions(
        queued_jobs=queued_gang,
        running_jobs=running_gang,
        cluster_nodes=nodes_gang,
        now_ts=now_ts,
    )
    assert len(acts_gang) == 1
    assert acts_gang[0]["victim_job_id"] == "r-spot-victim"
    assert acts_gang[0]["reason"] == "starving_gang_unlock"

    # 2) Fast-slot deadline upgrade: TITAN-RTX is free (slow -> misses deadline!), spot sits on Blackwell (meets!)
    nodes_dl = [
        {"node": "workstation1", "total_gpus": 1, "free_gpus": 1, "gpu_sku": "NVIDIA-TITAN-RTX"},
        {
            "node": "blackwell",
            "total_gpus": 1,
            "free_gpus": 0,
            "gpu_sku": "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
        },
    ]
    running_dl = [
        {
            "id": "r-spot-on-bw",
            "priority_tier": "spot",
            "preemptible": True,
            "checkpoint_ready": True,
            "gpus": 1,
            "attained_gpu_minutes": 15.0,
            "assigned_nodes": [{"node": "blackwell", "gpus": 1}],
        }
    ]
    queued_dl = [
        {
            "id": "q-dl-fp8",
            "priority_tier": "normal",
            "gpus": 1,
            "workload_profile": "llm_fp8",
            "estimated_minutes": 120.0,
            "expected_sm_util_pct": 88.0,
            "deadline_at": (now_dt + timedelta(minutes=80)).isoformat(),
            "submitted_at_ts": now_ts - 60.0,
        }
    ]
    acts_dl = plan_apex_v4_surgical_spot_preemptions(
        queued_jobs=queued_dl,
        running_jobs=running_dl,
        cluster_nodes=nodes_dl,
        now_ts=now_ts,
    )
    assert len(acts_dl) == 1
    assert acts_dl[0]["victim_job_id"] == "r-spot-on-bw"
    assert acts_dl[0]["reason"] == "fast_slot_deadline_save"

    # 3) Short high-tier interactive unblock against low-attained spot (<=35 GPU-min)
    acts_hi = plan_apex_v4_surgical_spot_preemptions(
        queued_jobs=[
            {
                "id": "q-debug-hi",
                "priority_tier": "high",
                "gpus": 1,
                "estimated_minutes": 12.0,
                "submitted_at_ts": now_ts - 6.0 * 60.0,
            }
        ],
        running_jobs=[
            {
                "id": "r-spot-low",
                "priority_tier": "spot",
                "preemptible": True,
                "checkpoint_ready": True,
                "gpus": 1,
                "attained_gpu_minutes": 12.0,
                "assigned_nodes": [{"node": "workstation1", "gpus": 1}],
            }
        ],
        cluster_nodes=[
            {"node": "workstation1", "total_gpus": 1, "free_gpus": 0, "gpu_sku": "NVIDIA-TITAN-RTX"}
        ],
        now_ts=now_ts,
    )
    assert len(acts_hi) == 1
    assert acts_hi[0]["reason"] == "high_interactive_unblock"


def test_v424_dispatch_tick_gang_unlock_and_version(h) -> None:
    """End-to-end PluggableSchedulerEngine.dispatch_tick unlocks starving 4-GPU gang via APEX v4."""
    eng = PluggableSchedulerEngine(state_store=MemoryStateStore())
    now_ts = datetime.now(UTC).timestamp()

    # Submit and dispatch a 2-GPU spot job on dgx-v1 (4 total GPUs)
    j_spot = eng.submit_job(
        tenant_id="t1",
        owner_id="user:intern",
        name="spot-hpo",
        gpus=2,
        priority_tier="spot",
        preemptible=True,
        checkpoint_ready=True,
        estimated_minutes=120.0,
        now_ts=now_ts - 2400.0,
    )
    d1 = eng.dispatch_tick(
        "t1",
        cluster_nodes=[
            {"node": "dgx-v1", "total_gpus": 4, "free_gpus": 4, "gpu_sku": "Tesla-V100-SXM2-32GB"}
        ],
        now_ts=now_ts - 2400.0,
    )
    assert len(d1["dispatched"]) == 1

    # Now a 4-GPU gang job has been waiting 30m -> dispatch_tick surgically pauses spot and launches gang!
    j_gang = eng.submit_job(
        tenant_id="t1",
        owner_id="user:lead",
        name="ddp-4gpu",
        gpus=4,
        priority_tier="normal",
        estimated_minutes=200.0,
        now_ts=now_ts - 30.0 * 60.0,
    )
    d2 = eng.dispatch_tick(
        "t1",
        cluster_nodes=[
            {"node": "dgx-v1", "total_gpus": 4, "free_gpus": 2, "gpu_sku": "Tesla-V100-SXM2-32GB"}
        ],
        now_ts=now_ts,
    )
    assert len(d2["preempted"]) == 1
    assert d2["preempted"][0]["victim_job_id"] == j_spot["id"]
    assert d2["preempted"][0]["preemption_reason"] == "starving_gang_unlock"
    assert any(
        x["job_id"] == j_gang["id"] and x["apex_version"] in {"v4", "v5"} for x in d2["dispatched"]
    )

    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, "test-secret-v424-apex-v4-32chars!", profile="local")
    client = TestClient(app)
    assert client.get("/version").json()["version"] == "4.36.0"
    assert "Apex Throughput Flow v5" in client.get("/ui").text
