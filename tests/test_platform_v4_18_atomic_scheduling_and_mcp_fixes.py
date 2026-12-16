"""v4.18.0 Regression Suite: Atomic Zero-Double-Booking Allocation, Auto-RBAC, Hard required_gpus, Storage/Budget/FP8/MIG & MCP Contract Alignment."""

from __future__ import annotations

import json
import threading

from fastapi.testclient import TestClient
from gpu_platform.application.cluster_monitor import ClusterMonitorManager, lookup_gpu_perf
from gpu_platform.application.smart_gpu_allocator import SmartGpuAllocatorManager, resolve_gpu_spec
from gpu_platform.application.state_store import MemoryStateStore, init_platform_extensions
from gpu_platform.transport.api import create_app


def _make_app(h) -> TestClient:
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service,
        h.db.run,
        "test-secret-key-for-v418-regression-32chars!",
        profile="local",
    )
    return TestClient(app)


def _mcp(client: TestClient, token: str, tool: str, args: dict) -> tuple[bool, dict]:
    r = client.post(
        "/mcp",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {"name": tool, "arguments": args},
        },
    )
    assert r.status_code == 200, r.text
    res = r.json()["result"]
    text = res["content"][0]["text"]
    return bool(res.get("isError")), json.loads(text)


def test_v418_zero_double_booking_across_k8s_sync_and_concurrent_threads() -> None:
    """P0-1: Periodic K8s syncs MUST NOT wipe active allocations; concurrent allocators MUST NEVER double-book."""
    store = MemoryStateStore()
    cm = ClusterMonitorManager(state_store=store)
    alloc = SmartGpuAllocatorManager(state_store=store)

    def _raw_2gpu_nodes() -> list[dict]:
        return [
            {
                "node": "spark-6bd6",
                "ready": True,
                "storage_total_gib": 500.0,
                "storage_available_gib": 450.0,
                "storage_schedulable_gib": 450.0,
                "gpus": [
                    {
                        "gpu_index": 0,
                        "gpu_sku": "NVIDIA-GB10",
                        "vram_total_gib": 24.0,
                        "allocated": False,
                    }
                ],
            },
            {
                "node": "workstation1",
                "ready": True,
                "storage_total_gib": 500.0,
                "storage_available_gib": 450.0,
                "storage_schedulable_gib": 450.0,
                "gpus": [
                    {
                        "gpu_index": 0,
                        "gpu_sku": "NVIDIA-TITAN-RTX",
                        "vram_total_gib": 24.0,
                        "allocated": False,
                    }
                ],
            },
        ]

    cm.ingest_snapshot(
        tenant_id="t1",
        cluster_id="cls-local",
        nodes=_raw_2gpu_nodes(),
        data_source="kubeconfig_remote_live",
    )

    # 1) Claim GPU #1
    r1 = alloc.allocate(
        tenant_id="t1",
        owner="user:alice",
        cluster_monitor_manager=cm,
        cluster_id="cls-local",
        workload_name="job-1",
        workload_type="embedding",
        model_params_b=1,
    )
    assert r1["allocated"] is True
    slot1 = (r1["allocation"]["node"], r1["allocation"]["gpu_indices"][0])

    # 2) Simulate periodic remote K8s sync returning allocated=False (no physical pod yet)
    cm.ingest_snapshot(
        tenant_id="t1",
        cluster_id="cls-local",
        nodes=_raw_2gpu_nodes(),
        data_source="kubeconfig_remote_live",
    )

    # Overview MUST still report allocated_gpus == 1, free_gpus == 1!
    ov = cm.overview("t1", cluster_id="cls-local")
    assert ov["allocated_gpus"] == 1
    assert ov["free_gpus"] == 1

    # 3) Launch 4 concurrent allocators racing for the single remaining GPU -> ONLY ONE may succeed, ZERO overlap!
    results: list[dict] = []
    lock = threading.Lock()

    def _race(idx: int) -> None:
        res = alloc.allocate(
            tenant_id="t1",
            owner=f"user:racer-{idx}",
            cluster_monitor_manager=cm,
            cluster_id="cls-local",
            workload_name=f"race-{idx}",
            workload_type="embedding",
            model_params_b=1,
        )
        with lock:
            results.append(res)

    threads = [threading.Thread(target=_race, args=(i,)) for i in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    winners = [r for r in results if r.get("allocated")]
    assert len(winners) == 1, (
        f"Expected exactly 1 winner for 1 remaining GPU, got {len(winners)}: {results}"
    )
    slot2 = (winners[0]["allocation"]["node"], winners[0]["allocation"]["gpu_indices"][0])
    assert slot2 != slot1, f"Double-booked same GPU {slot1}!"

    # 4) Release slot1 -> freed_live_gpus MUST be >= 1 AND overview MUST immediately reflect 1 freed GPU!
    rel = alloc.release(
        tenant_id="t1", allocation_id=r1["allocation"]["id"], cluster_monitor_manager=cm
    )
    assert rel["status"] == "Released"
    assert rel["freed_live_gpus"] >= 1
    ov_after = cm.overview("t1", cluster_id="cls-local")
    assert ov_after["allocated_gpus"] == 1
    assert ov_after["free_gpus"] == 1


def test_v418_hard_required_gpus_fp8_blackwell_and_storage_filter() -> None:
    """P0-2, P1-4, P1-6: Hard required_gpus floor, native FP8 Blackwell > V100, heterogeneous MIG sum, and storage rejection."""
    assert resolve_gpu_spec("Tesla-V100-SXM2-32GB")["fp8_tflops"] == 0.0
    assert resolve_gpu_spec("Tesla-V100-SXM2-32GB")["tdp_w"] == 300.0
    assert resolve_gpu_spec("NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition")["fp8_tflops"] == 1000.0
    assert lookup_gpu_perf("Tesla-V100-SXM2-32GB")["fp8_tflops"] == 0.0

    store = MemoryStateStore()
    cm = ClusterMonitorManager(state_store=store)
    alloc = SmartGpuAllocatorManager(state_store=store)
    nodes = [
        {
            "node": "blackwell",
            "ready": True,
            "storage_total_gib": 6500.0,
            "storage_available_gib": 6333.9,
            "storage_schedulable_gib": 6333.9,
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
                {
                    "gpu_index": 2,
                    "gpu_sku": "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
                    "vram_total_gib": 95.6,
                },
                {
                    "gpu_index": 3,
                    "gpu_sku": "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
                    "vram_total_gib": 47.4,
                    "mig_profile": "2g.48gb",
                },
                {
                    "gpu_index": 4,
                    "gpu_sku": "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
                    "vram_total_gib": 23.6,
                    "mig_profile": "1g.24gb",
                },
                {
                    "gpu_index": 5,
                    "gpu_sku": "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
                    "vram_total_gib": 23.6,
                    "mig_profile": "1g.24gb",
                },
            ],
        },
        {
            "node": "dgx-v1",
            "ready": True,
            "storage_total_gib": 500.0,
            "storage_available_gib": 394.3,
            "storage_schedulable_gib": 394.3,
            "gpus": [
                {"gpu_index": i, "gpu_sku": "Tesla-V100-SXM2-32GB", "vram_total_gib": 32.0}
                for i in range(8)
            ],
        },
    ]
    cm.ingest_snapshot(
        tenant_id="t1", cluster_id="cls-bw", nodes=nodes, data_source="kubeconfig_remote_live"
    )

    # 1) FP8 14B inference with alias objective="pack_mig" -> MUST pick 1x Blackwell (native FP8) over 2x V100!
    m_fp8 = alloc.match(
        tenant_id="t1",
        cluster_monitor_manager=cm,
        cluster_id="cls-bw",
        workload_type="inference",
        model_params_b=14,
        precision="fp8",
        objective="pack_mig",
    )
    assert m_fp8["matched"] is True
    assert m_fp8["best_match"]["node"] == "blackwell"
    assert m_fp8["best_match"]["gpu_count"] == 1
    assert "BLACKWELL" in m_fp8["best_match"]["gpu_sku"].upper()

    # 2) Explicit gpus=2 floor on 14B LoRA -> MUST allocate 2 GPUs (NOT 1 GPU!)
    m_2g = alloc.match(
        tenant_id="t1",
        cluster_monitor_manager=cm,
        cluster_id="cls-bw",
        workload_type="finetuning_lora",
        model_params_b=14,
        gpus=2,
        objective="max_perf",
    )
    assert m_2g["matched"] is True
    assert m_2g["best_match"]["gpu_count"] == 2

    # 3) Explicit gpus=10 oversubscription -> MUST NOT allocate 2 GPUs; MUST return matched=False!
    m_10g = alloc.match(
        tenant_id="t1",
        cluster_monitor_manager=cm,
        cluster_id="cls-bw",
        workload_type="training",
        gpus=10,
    )
    assert m_10g["matched"] is False

    # 4) Huge storage request (999999 GiB) -> MUST reject BOTH nodes due to insufficient_storage!
    m_st = alloc.match(
        tenant_id="t1",
        cluster_monitor_manager=cm,
        cluster_id="cls-bw",
        workload_type="training",
        model_params_b=7,
        required_storage_gib=999999,
    )
    assert m_st["matched"] is False
    assert all(
        "insufficient_storage" in str(r.get("reason", "")) for r in m_st["rejected_candidates"]
    )


def test_v418_mcp_auto_rbac_budget_cap_defrag_simulate_and_calendar_read(h) -> None:
    """P0-3, P1-5, P1-7, P2-8/9/10: MCP auto-routing RBAC, allocator budget cap, defrag/simulate/find-slots."""
    client = _make_app(h)
    app = client.app

    # Bootstrap admin & seed 2 clusters
    r_boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin", "password": "AdminPassword123!", "display_name": "Admin"},
    )
    assert r_boot.status_code in (200, 201), r_boot.text
    admin_tok = r_boot.json()["access_token"]
    tid = r_boot.json()["user"]["tenant_id"]

    # Seed two cluster snapshots into ClusterMonitorManager
    cm = app.state.cluster_monitor_manager
    cm.ingest_snapshot(
        tenant_id=tid,
        cluster_id="cls-local",
        nodes=[
            {
                "node": "workstation1",
                "ready": True,
                "storage_total_gib": 500.0,
                "storage_available_gib": 400.0,
                "storage_schedulable_gib": 400.0,
                "gpus": [{"gpu_index": 0, "gpu_sku": "NVIDIA-TITAN-RTX", "vram_total_gib": 24.0}],
            }
        ],
        data_source="kubeconfig_remote_live",
    )
    cm.ingest_snapshot(
        tenant_id=tid,
        cluster_id="cls-bw",
        nodes=[
            {
                "node": "blackwell",
                "ready": True,
                "storage_total_gib": 6000.0,
                "storage_available_gib": 5500.0,
                "storage_schedulable_gib": 5500.0,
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
            }
        ],
        data_source="kubeconfig_remote_live",
    )

    # Create cluster-scoped user (ONLY cls-local!) + capped team user
    hdr_a = {"Authorization": f"Bearer {admin_tok}"}
    client.post(
        "/api/v1/teams/governance",
        headers=hdr_a,
        json={
            "team_id": "edge-team",
            "display_name": "Edge",
            "monthly_budget_microcredits": 500000,
            "overage_policy": "warn_only",
        },
    )
    client.post(
        "/api/v1/teams/governance",
        headers=hdr_a,
        json={
            "team_id": "tiny-cap",
            "display_name": "Tiny Cap",
            "monthly_budget_microcredits": 100,
            "overage_policy": "block",
        },
    )
    u_local = client.post(
        "/api/v1/users",
        headers=hdr_a,
        json={
            "username": "charlie",
            "display_name": "Charlie",
            "password": "UserPass123!",
            "role": "Researcher",
            "team_id": "edge-team",
            "allowed_clusters": ["cls-local"],
        },
    )
    assert u_local.status_code == 201, u_local.text
    c_jwt = client.post(
        "/api/v1/auth/login", json={"username": "charlie", "password": "UserPass123!"}
    ).json()["access_token"]
    c_key = client.post(
        "/api/v1/api-keys",
        headers={"Authorization": f"Bearer {c_jwt}"},
        json={"name": "c-mcp", "scopes": ["workloads:submit", "monitoring:read"]},
    ).json()["api_key"]

    # 1) P0-3: cluster_id="auto" MUST succeed for cluster-scoped user and route ONLY to cls-local, recording real team!
    is_err, d_auto = _mcp(
        client,
        c_key,
        "gpu_smart_allocate_gpu",
        {
            "workload_name": "charlie-auto",
            "cluster_id": "auto",
            "workload_type": "embedding",
            "model_params_b": 1,
            "objective": "min_cost",
        },
    )
    assert not is_err, d_auto
    assert d_auto["allocated"] is True
    assert d_auto["cluster_id"] == "cls-local"
    assert d_auto["allocation"]["team"] == "edge-team"

    # 2) P2-9: Read-only gpu_find_calendar_slots MUST work with monitoring:read (without calendar:book)!
    is_err_cal, d_cal = _mcp(
        client, c_key, "gpu_find_calendar_slots", {"gpus": 2, "duration_hours": 2}
    )
    assert not is_err_cal, d_cal
    assert "recommended_slots" in d_cal

    # 3) P1-7: gpu_defrag_plan {} and gpu_scheduler_simulate {} MUST work with empty args (no 404 / no 422)!
    is_err_df, d_df = _mcp(client, c_key, "gpu_defrag_plan", {})
    assert not is_err_df, d_df
    assert "defrag_recommended" in d_df

    is_err_sim, d_sim = _mcp(client, c_key, "gpu_scheduler_simulate", {})
    assert not is_err_sim, d_sim
    assert "recommended_algorithm" in d_sim

    # 4) P1-5: Team monthly hard budget cap (100 uC) MUST block gpu_smart_allocate_gpu with 402!
    u_cap = client.post(
        "/api/v1/users",
        headers=hdr_a,
        json={
            "username": "grace",
            "display_name": "Grace",
            "password": "UserPass123!",
            "role": "Researcher",
            "team_id": "tiny-cap",
            "personal_budget_microcredits": 100,
        },
    )
    assert u_cap.status_code == 201
    g_jwt = client.post(
        "/api/v1/auth/login", json={"username": "grace", "password": "UserPass123!"}
    ).json()["access_token"]
    g_key = client.post(
        "/api/v1/api-keys",
        headers={"Authorization": f"Bearer {g_jwt}"},
        json={"name": "g-mcp", "scopes": ["workloads:submit", "monitoring:read"]},
    ).json()["api_key"]
    is_err_cap, d_cap = _mcp(
        client,
        g_key,
        "gpu_smart_allocate_gpu",
        {
            "workload_name": "grace-over",
            "cluster_id": "cls-bw",
            "workload_type": "inference",
            "model_params_b": 3,
        },
    )
    assert is_err_cap is True
    assert (d_cap.get("error") or {}).get("status_code") == 402

    # 5) P2-8: priority_tier aliases ("urgent", "preemptible") accepted in gpu_submit_scheduler_job
    is_err_j, d_j = _mcp(
        client,
        c_key,
        "gpu_submit_scheduler_job",
        {
            "name": "charlie-spot",
            "cluster_id": "cls-local",
            "gpus": 1,
            "priority_tier": "preemptible",
        },
    )
    assert not is_err_j, d_j
    assert d_j["priority_tier"] == "spot"
    assert d_j["team_id"] == "edge-team"

    # 6) Version check
    ver = client.get("/version").json()
    assert ver["version"] == "4.36.0"
