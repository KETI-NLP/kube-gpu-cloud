"""v4.25.0 Tests: APEX v4 Mixed CPU+GPU Anti-Stranding Co-Scheduler & 5-Axis Cluster Efficiency Scorecard."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient
from gpu_platform.application.advanced_scheduler import (
    compute_cluster_efficiency_scorecard,
    plan_gpu_priority_cpu_reclaims,
    select_mixed_cpu_node,
)
from gpu_platform.application.scheduling_policy import PluggableSchedulerEngine
from gpu_platform.application.state_store import MemoryStateStore, init_platform_extensions
from gpu_platform.transport.api import create_app


def _real_6node_cluster() -> list[dict]:
    """Mirror the live 6-node dual-cluster fleet (4 GPU nodes + 2 CPU-only nodes)."""
    return [
        {
            "node": "storage",
            "total_gpus": 0,
            "free_gpus": 0,
            "gpu_sku": "CPU-ONLY",
            "total_cpus": 48,
            "free_cpus": 48,
            "total_memory_gib": 256.0,
            "free_memory_gib": 256.0,
        },
        {
            "node": "workstation2",
            "total_gpus": 0,
            "free_gpus": 0,
            "gpu_sku": "CPU-ONLY",
            "total_cpus": 16,
            "free_cpus": 16,
            "total_memory_gib": 64.0,
            "free_memory_gib": 64.0,
        },
        {
            "node": "blackwell",
            "total_gpus": 6,
            "free_gpus": 6,
            "gpu_sku": "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
            "total_cpus": 128,
            "free_cpus": 128,
            "total_memory_gib": 512.0,
            "free_memory_gib": 512.0,
        },
        {
            "node": "dgx-v1",
            "total_gpus": 8,
            "free_gpus": 8,
            "gpu_sku": "Tesla-V100-SXM2-32GB",
            "nvlink_enabled": True,
            "total_cpus": 80,
            "free_cpus": 80,
            "total_memory_gib": 512.0,
            "free_memory_gib": 512.0,
        },
    ]


def test_v425_cpu_only_nodes_preferred_before_gpu_nodes() -> None:
    """CPU-only jobs (`gpus == 0`) must bin-pack onto dedicated CPU-only nodes before touching GPU hosts."""
    nodes = _real_6node_cluster()
    # workstation2 (16c) is smaller than storage (48c) -> bin-packs onto workstation2 first, NEVER blackwell (128c)!
    chosen, spilled, reason = select_mixed_cpu_node(
        {"cpus": 8, "memory_gib": 32.0, "preemptible": True},
        nodes,
    )
    assert chosen is not None
    assert chosen["node"] == "workstation2"
    assert spilled is False
    assert reason == "cpu_only_binpack"


def test_v425_two_tier_gpu_node_spillover_respects_dataloader_cap_and_reserve() -> None:
    """When CPU-only nodes are full:
    - Preemptible CPU spills onto GPU node up to 84% active DataLoader CPU cap.
    - Non-preemptible CPU must ALSO preserve free_gpus * host_reserve so GPU jobs are never stranded.
    """
    nodes = [
        {
            "node": "storage",
            "total_gpus": 0,
            "free_gpus": 0,
            "total_cpus": 48,
            "free_cpus": 2,  # full
            "total_memory_gib": 256.0,
            "free_memory_gib": 8.0,
        },
        {
            "node": "blackwell",
            "total_gpus": 6,
            "free_gpus": 4,  # 2 GPUs busy -> 84% DataLoader CPU cap (=107.5c max used)
            "total_cpus": 128,
            "free_cpus": 50,  # 78c currently used; 4 free GPUs need 4*10=40c reserve!
            "total_memory_gib": 512.0,
            "free_memory_gib": 240.0,  # 4 free GPUs need 4*44=176 GiB reserve
        },
    ]
    # 16-core non-preemptible CPU would leave 34c < 40c reserve -> blocked!
    nd_nonp, _, _ = select_mixed_cpu_node(
        {"cpus": 16, "memory_gib": 32.0, "preemptible": False}, nodes
    )
    assert nd_nonp is None

    # 16-core preemptible CPU: used_after = 78+16 = 94/128 = 73.4% <= 84% -> ALLOWED as reclaimable spillover!
    nd_p, spilled, reason = select_mixed_cpu_node(
        {"cpus": 16, "memory_gib": 32.0, "preemptible": True}, nodes
    )
    assert nd_p is not None and nd_p["node"] == "blackwell"
    assert spilled is True
    assert reason == "reclaimable_gpu_spillover"

    # 36-core preemptible CPU: used_after = 78+36 = 114/128 = 89.1% > 84% DataLoader cap -> BLOCKED!
    nd_over, _, _ = select_mixed_cpu_node(
        {"cpus": 36, "memory_gib": 32.0, "preemptible": True}, nodes
    )
    assert nd_over is None


def test_v425_gpu_priority_cpu_reclaim_unblocks_stranded_gpu_and_guards_dataloader() -> None:
    """Instant reclaim of spilled CPU jobs unblocks CPU/RAM-stranded GPU jobs AND keeps active GPU nodes <=85% CPU."""
    now_ts = 1_760_000_000.0
    # Case 1: Blackwell has 2 free GPUs, but spilled CPU jobs consumed host RAM/CPU -> GPU job is stranded!
    nodes = [
        {
            "node": "blackwell",
            "total_gpus": 6,
            "free_gpus": 2,
            "total_cpus": 128,
            "free_cpus": 4,
            "total_memory_gib": 512.0,
            "free_memory_gib": 24.0,
        }
    ]
    running = [
        {
            "id": "cpu_spill_1",
            "gpus": 0,
            "cpus": 24,
            "memory_gib": 96.0,
            "preemptible": True,
            "spilled_on_gpu_node": True,
            "started_at_ts": now_ts - 120.0,
            "assigned_nodes": [{"node": "blackwell", "gpus": 0}],
        }
    ]
    queued_gpu = [
        {
            "id": "gpu_train_1",
            "gpus": 2,
            "cpus": 16,
            "memory_gib": 64.0,
            "priority_tier": "normal",
            "submitted_at_ts": now_ts - 60.0,
        }
    ]
    acts = plan_gpu_priority_cpu_reclaims(
        queued_gpu_jobs=queued_gpu,
        running_jobs=running,
        cluster_nodes=nodes,
        now_ts=now_ts,
    )
    assert len(acts) == 1
    assert acts[0]["victim_job_id"] == "cpu_spill_1"
    assert acts[0]["reason"] == "gpu_anti_stranding_cpu_reclaim"

    # Case 2: No GPU job waiting, but active GPU node is at 92% host CPU -> DataLoader anti-throttling guard!
    nodes_hot = [
        {
            "node": "dgx-v1",
            "total_gpus": 8,
            "free_gpus": 4,
            "total_cpus": 80,
            "free_cpus": 6,  # 74/80 = 92.5% > 85%
            "total_memory_gib": 512.0,
            "free_memory_gib": 180.0,
        }
    ]
    running_hot = [
        {
            "id": "cpu_spill_hot",
            "gpus": 0,
            "cpus": 16,
            "memory_gib": 32.0,
            "preemptible": True,
            "spilled_on_gpu_node": True,
            "started_at_ts": now_ts - 60.0,
            "assigned_nodes": [{"node": "dgx-v1", "gpus": 0}],
        }
    ]
    acts_hot = plan_gpu_priority_cpu_reclaims(
        queued_gpu_jobs=[],
        running_jobs=running_hot,
        cluster_nodes=nodes_hot,
        now_ts=now_ts,
    )
    assert len(acts_hot) == 1
    assert acts_hot[0]["reason"] == "dataloader_cpu_anti_throttling"


def test_v425_end_to_end_mixed_dispatch_reclaim_scorecard_and_mcp_gpus_zero(h) -> None:
    """Full end-to-end SchedulingPolicyEngine + REST + MCP verification for Mixed CPU+GPU (`gpus=0`) & Scorecard."""
    eng = PluggableSchedulerEngine(state_store=MemoryStateStore())
    now_ts = 1_760_000_000.0

    # 1) Submit a CPU-only ETL job when CPU-only node is full -> spills onto blackwell
    j_cpu = eng.submit_job(
        tenant_id="t1",
        owner_id="user:etl",
        name="parquet-preprocess",
        gpus=0,
        cpus=32,
        memory_gib=128.0,
        priority_tier="spot",
        preemptible=True,
        estimated_minutes=45.0,
        now_ts=now_ts - 300.0,
    )
    assert j_cpu["gpus"] == 0
    assert j_cpu["gpu_sku"] == "CPU-ONLY"
    assert j_cpu["workload_profile"] == "cpu_batch"

    d1 = eng.dispatch_tick(
        "t1",
        cluster_nodes=[
            {
                "node": "blackwell",
                "total_gpus": 2,
                "free_gpus": 2,
                "gpu_sku": "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
                "total_cpus": 40,
                "free_cpus": 40,
                "total_memory_gib": 160.0,
                "free_memory_gib": 160.0,
            }
        ],
        now_ts=now_ts - 300.0,
    )
    assert len(d1["mixed_cpu_dispatched"]) == 1
    assert d1["mixed_cpu_dispatched"][0]["spilled_on_gpu_node"] is True
    assert d1["remaining_nodes"][0]["free_cpus"] == 8

    # 2) Incoming 2-GPU job needs 24 CPUs & 100 GiB RAM -> currently stranded (only 8c / 32G left on blackwell!)
    # dispatch_tick MUST reclaim spilled CPU job and immediately launch the GPU job!
    j_gpu = eng.submit_job(
        tenant_id="t1",
        owner_id="user:ml",
        name="llama-fp8-train",
        gpus=2,
        cpus=24,
        memory_gib=100.0,
        priority_tier="normal",
        workload_profile="llm_fp8",
        estimated_minutes=60.0,
        now_ts=now_ts,
    )
    d2 = eng.dispatch_tick(
        "t1",
        cluster_nodes=[
            {
                "node": "blackwell",
                "total_gpus": 2,
                "free_gpus": 2,
                "gpu_sku": "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
                "total_cpus": 40,
                "free_cpus": 8,
                "total_memory_gib": 160.0,
                "free_memory_gib": 32.0,
            }
        ],
        now_ts=now_ts,
    )
    assert len(d2["reclaimed_spilled_cpu_jobs"]) == 1
    assert d2["reclaimed_spilled_cpu_jobs"][0]["victim_job_id"] == j_cpu["id"]
    assert any(x["job_id"] == j_gpu["id"] for x in d2["dispatched"])

    # 3) Unit check 5-axis scorecard
    sc_opt = compute_cluster_efficiency_scorecard(
        goodput_pct=92.0,
        avg_wait_minutes=5.0,
        avg_run_minutes=60.0,
        gpu_stranding_pct=0.08,
        dataloader_throttling_pct=7.2,
        deadline_hit_pct=94.3,
    )
    assert sc_opt["efficiency_index"] >= 90.0
    assert sc_opt["grade"] == "S"

    # 4) FastAPI + MCP live endpoint checks: version 4.25.0, gpus=0 via MCP, efficiency scorecard REST
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "test-secret-v425-mixed-cpu-gpu-32chars!", profile="local"
    )
    client = TestClient(app)
    assert client.get("/version").json()["version"] == "4.36.0"
    assert "Mixed CPU+GPU" in client.get("/ui").text

    r_boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin", "password": "AdminPassword123!", "display_name": "Admin"},
    )
    assert r_boot.status_code in (200, 201), r_boot.text
    tok = r_boot.json()["access_token"]
    hdr = {"Authorization": f"Bearer {tok}", "Accept": "application/json"}

    # Submit CPU-only (`gpus=0`) job via MCP Streamable HTTP
    r_mcp = client.post(
        "/mcp",
        headers=hdr,
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "gpu_submit_scheduler_job",
                "arguments": {
                    "name": "mcp-cpu-etl-job",
                    "gpus": 0,
                    "cpus": 8,
                    "memory_gib": 32.0,
                    "estimated_minutes": 20,
                    "priority_tier": "spot",
                },
            },
        },
    )
    assert r_mcp.status_code == 200, r_mcp.text
    mcp_res = r_mcp.json()["result"]
    assert not mcp_res.get("isError"), mcp_res
    submitted = json.loads(mcp_res["content"][0]["text"])
    assert submitted["gpus"] == 0
    assert submitted["gpu_sku"] == "CPU-ONLY"
    assert submitted["workload_profile"] == "cpu_batch"

    # Query 5-Axis Cluster Efficiency Scorecard REST endpoint
    r_sc = client.get("/api/v1/scheduler/efficiency-scorecard", headers=hdr)
    assert r_sc.status_code == 200, r_sc.text
    sc_body = r_sc.json()
    assert sc_body["policy_algorithm"] == "apex_throughput_flow"
    assert 0.0 <= sc_body["scorecard"]["efficiency_index"] <= 100.0
    assert set(sc_body["scorecard"]["axes"].keys()) == {
        "goodput_score",
        "flow_responsiveness_score",
        "anti_stranding_score",
        "dataloader_health_score",
        "deadline_sla_score",
    }
