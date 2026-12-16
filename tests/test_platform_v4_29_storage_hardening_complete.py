"""v4.29.0 Tests: Complete Production Storage Hardening (7 P0/P1 Gaps Closed)
- P0-1: Volume Ownership RBAC (403) + Active-Job In-Use Delete Guard (409) & Admin Force Bypass
- P0-2: SmartGpuAllocator Atomic Ephemeral Storage Reservation (_active_reserved_storage_by_node)
- P0-3: dispatch_tick free_storage_gib Restoration on Preemption & Thermal Evacuation
- P1-4: RWO Multi-Node & Concurrent Write Multi-Attach Guard + Native K8s envFrom.secretRef on S3 initContainers
- P1-5: Online PVC Resize (K8s PATCH + Quota Delta), TTL Expired Volume GC (In-Use Safe), Team Persistent Storage Quota
- P1-6: End-to-End Job-to-K8s batch/v1 Job Synthesizer (GET /k8s-manifest + POST /launch-k8s dry_run & live)
- P1-7: New MCP Tools (gpu_resize_volume, gpu_gc_expired_volumes, gpu_job_k8s_manifest) + Dashboard UI + /version == 4.29.0
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from gpu_platform.application.cluster_monitor import ClusterMonitorManager
from gpu_platform.application.dx_volumes_secrets import VolumeManager
from gpu_platform.application.scheduling_policy import PluggableSchedulerEngine
from gpu_platform.application.smart_gpu_allocator import SmartGpuAllocatorManager
from gpu_platform.application.state_store import MemoryStateStore, init_platform_extensions
from gpu_platform.transport.api import create_app


def test_v429_rwo_multi_attach_guard_and_s3_envfrom_secretref() -> None:
    """P1-4: RWO multi-node / concurrent RW conflicts raise ValueError while :ro succeeds; S3 uses envFrom.secretRef."""
    vm = VolumeManager(state_store=MemoryStateStore())
    v_rwo = vm.create_volume(
        tenant_id="t1",
        owner="alice",
        name="rwo-ckpt",
        tier="pvc_managed",
        cluster_id="cls-a",
        size_gib=100,
        access_mode="RWO",
    )
    vm.create_volume(
        tenant_id="t1",
        owner="alice",
        name="s3-data",
        tier="object_s3",
        cluster_id="all",
        size_gib=50,
        bucket_uri="s3://my-bucket/ds",
        endpoint_url="https://minio.local:9000",
        secret_name="S3_CREDS_PROD",
    )

    # 1) Multi-node RW mount of RWO volume MUST be rejected
    with pytest.raises(ValueError, match="multi-node"):
        vm.resolve_volume_mounts(
            tenant_id="t1",
            mounts=["rwo-ckpt:/ckpt:rw"],
            cluster_id="cls-a",
            gpus=16,
            multi_node=True,
        )

    # 2) Concurrent RW mount while active job holds RW MUST be rejected
    active_jobs = [
        {
            "id": "job-100",
            "state": "Running",
            "volume_mounts": [{"volume_id": v_rwo["id"], "name": "rwo-ckpt", "read_only": False}],
        }
    ]
    with pytest.raises(ValueError, match="Multi-Attach"):
        vm.resolve_volume_mounts(
            tenant_id="t1",
            mounts=["rwo-ckpt:/ckpt:rw"],
            cluster_id="cls-a",
            gpus=1,
            active_jobs=active_jobs,
        )

    # 3) Concurrent :ro mount succeeds, and S3 initContainer uses native envFrom.secretRef
    spec = vm.resolve_volume_mounts(
        tenant_id="t1",
        mounts=["rwo-ckpt:/ckpt:ro", "s3-data:/data:ro"],
        cluster_id="cls-a",
        gpus=1,
        active_jobs=active_jobs,
    )
    assert len(spec["k8s_init_containers"]) == 1
    init_c = spec["k8s_init_containers"][0]
    assert init_c.get("envFrom") == [{"secretRef": {"name": "s3-creds-prod"}}]
    assert any(e["name"] == "RCLONE_CONFIG_S3_ENDPOINT" for e in init_c["env"])


def test_v429_online_resize_and_ttl_gc_in_use_safety() -> None:
    """P1-5: Online PVC resize issues K8s PATCH and rejects shrinks; TTL GC skips in-use expired volumes."""
    patch_calls: list[tuple[str, str, dict]] = []

    def fake_k8s(cid: str, method: str, path: str, payload: dict | None):
        if method == "PATCH":
            assert payload is not None
            patch_calls.append((cid, path, payload))
            return 200, {"status": {"phase": "Bound"}}
        if method == "POST":
            return 201, {"status": {"phase": "Bound"}}
        if method == "DELETE":
            return 200, {"status": "Success"}
        return 200, {}

    vm = VolumeManager(state_store=MemoryStateStore(), k8s_executor=fake_k8s)
    v_live = vm.create_volume(
        tenant_id="t1",
        owner="alice",
        name="expandable-vol",
        tier="pvc_managed",
        cluster_id="cls-a",
        namespace="ml",
        size_gib=100,
        provision_k8s=True,
    )

    # Reject shrink
    with pytest.raises(ValueError, match="greater than current size"):
        vm.resize_volume(tenant_id="t1", volume_id=v_live["id"], new_size_gib=80)

    # Expand online 100 -> 250 GiB -> K8s PATCH fired
    resized = vm.resize_volume(
        tenant_id="t1", volume_id=v_live["id"], new_size_gib=250, apply_k8s=True
    )
    assert resized["size_gib"] == 250
    assert resized["previous_size_gib"] == 100
    assert resized["k8s_patched"] is True
    assert len(patch_calls) == 1
    assert patch_calls[0][2]["spec"]["resources"]["requests"]["storage"] == "250Gi"

    # TTL GC: create 2 expired volumes — one mounted by active job, one unused
    v_exp_used = vm.create_volume(
        tenant_id="t1", owner="alice", name="exp-inuse", size_gib=40, ttl_days=1
    )
    v_exp_free = vm.create_volume(
        tenant_id="t1", owner="alice", name="exp-free", size_gib=60, ttl_days=1
    )
    future_now = datetime.now(UTC) + timedelta(days=3)
    active_jobs = [
        {
            "id": "job-live-1",
            "state": "Running",
            "volume_mounts": [
                {"volume_id": v_exp_used["id"], "name": "exp-inuse", "read_only": False}
            ],
        }
    ]

    # Dry-run preview
    dry = vm.gc_expired_volumes(
        tenant_id="t1", dry_run=True, active_jobs=active_jobs, now_dt=future_now
    )
    assert dry["expired_count"] == 1
    assert dry["deleted_ids"] == []
    assert dry["reclaimable_or_reclaimed_gib"] == 60
    assert len(dry["skipped_in_use"]) == 1
    assert dry["skipped_in_use"][0]["volume_id"] == v_exp_used["id"]

    # Execute GC -> deletes exp-free ONLY, protects exp-inuse
    exec_res = vm.gc_expired_volumes(
        tenant_id="t1", dry_run=False, active_jobs=active_jobs, now_dt=future_now
    )
    assert exec_res["deleted_ids"] == [v_exp_free["id"]]
    assert vm.get_volume("t1", v_exp_free["id"]) is None
    assert vm.get_volume("t1", v_exp_used["id"]) is not None


def test_v429_smart_allocator_atomic_ephemeral_storage_reservation() -> None:
    """P0-2: Concurrent SmartGpuAllocatorManager allocations deduct ephemeral storage atomically and release restores it."""
    store = MemoryStateStore()
    cm = ClusterMonitorManager(state_store=store)
    alloc = SmartGpuAllocatorManager(state_store=store)
    cm.ingest_snapshot(
        tenant_id="t1",
        cluster_id="cls-bw",
        nodes=[
            {
                "node": "blackwell-1",
                "ready": True,
                "storage_schedulable_gib": 180.0,
                "storage_available_gib": 180.0,
                "disk_pressure": False,
                "gpus": [
                    {
                        "gpu_index": 0,
                        "gpu_sku": "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
                        "vram_total_gib": 96.0,
                    },
                    {
                        "gpu_index": 1,
                        "gpu_sku": "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
                        "vram_total_gib": 96.0,
                    },
                ],
            }
        ],
        data_source="kubeconfig_remote_live",
    )

    # First allocation claims 1 GPU + 120 GiB -> succeeds (60 GiB left on node)
    r1 = alloc.allocate(
        tenant_id="t1",
        owner="alice",
        cluster_monitor_manager=cm,
        cluster_id="cls-bw",
        workload_name="train-1",
        model_params_b=7.0,
        required_storage_gib=120.0,
    )
    assert r1["allocated"] is True
    assert r1["allocation"]["required_storage_gib"] == 120.0

    # Second concurrent allocation needs 1 GPU + 120 GiB -> MUST be rejected (only 60 GiB remaining!)
    r2 = alloc.allocate(
        tenant_id="t1",
        owner="bob",
        cluster_monitor_manager=cm,
        cluster_id="cls-bw",
        workload_name="train-2",
        model_params_b=7.0,
        required_storage_gib=120.0,
    )
    assert r2["allocated"] is False

    # Smaller 50 GiB allocation fits in remaining 60 GiB -> succeeds!
    r3 = alloc.allocate(
        tenant_id="t1",
        owner="bob",
        cluster_monitor_manager=cm,
        cluster_id="cls-bw",
        workload_name="train-small",
        model_params_b=7.0,
        required_storage_gib=50.0,
    )
    assert r3["allocated"] is True

    # Release first allocation -> 120 GiB restored -> another 120 GiB allocation succeeds!
    alloc.release(tenant_id="t1", allocation_id=r1["allocation"]["id"], cluster_monitor_manager=cm)
    r4 = alloc.allocate(
        tenant_id="t1",
        owner="carol",
        cluster_monitor_manager=cm,
        cluster_id="cls-bw",
        workload_name="train-4",
        model_params_b=7.0,
        required_storage_gib=120.0,
    )
    assert r4["allocated"] is True


def test_v429_dispatch_tick_restores_storage_on_preemption_and_thermal_evacuation() -> None:
    """P0-3: Preemption and thermal/ECC evacuation restore free_storage_gib cleanly without disk leaks."""
    eng = PluggableSchedulerEngine(state_store=MemoryStateStore())
    now_ts = 1_760_000_000.0

    # Submit a low-priority spot job using 1 GPU + 100 GiB scratch storage
    j_spot = eng.submit_job(
        tenant_id="t1",
        owner_id="dave",
        name="spot-big-scratch",
        gpus=1,
        cpus=4,
        memory_gib=16.0,
        storage_gib=100.0,
        priority_tier="spot",
        estimated_minutes=120.0,
        now_ts=now_ts - 600.0,
    )
    nodes = [
        {
            "node": "gpu-1",
            "total_gpus": 1,
            "free_gpus": 1,
            "gpu_sku": "NVIDIA-H100-80GB",
            "total_cpus": 32,
            "free_cpus": 32,
            "total_memory_gib": 128.0,
            "free_memory_gib": 128.0,
            "total_storage_gib": 150.0,
            "free_storage_gib": 150.0,
        }
    ]
    d1 = eng.dispatch_tick("t1", cluster_nodes=nodes, now_ts=now_ts)
    assert len(d1["dispatched"]) == 1
    assert d1["remaining_nodes"][0]["free_storage_gib"] == 50.0

    # Now an emergency job arrives requiring 1 GPU + 130 GiB scratch storage -> MUST preempt spot AND reclaim its 100 GiB!
    j_emerg = eng.submit_job(
        tenant_id="t1",
        owner_id="alice",
        name="emerg-130g",
        gpus=1,
        cpus=8,
        memory_gib=32.0,
        storage_gib=130.0,
        priority_tier="emergency",
        estimated_minutes=120.0,
        now_ts=now_ts + 60.0,
    )
    d2 = eng.dispatch_tick("t1", cluster_nodes=d1["remaining_nodes"], now_ts=now_ts + 60.0)
    assert len(d2["preempted"]) == 1
    assert d2["preempted"][0]["victim_job_id"] == j_spot["id"]
    assert len(d2["dispatched"]) == 1
    assert d2["dispatched"][0]["job_id"] == j_emerg["id"]
    # 150 - 130 = 20.0 GiB remaining (NOT negative or leaked!)
    assert d2["remaining_nodes"][0]["free_storage_gib"] == 20.0

    # Now simulate thermal fault on gpu-1 while gpu-2 is healthy -> evacuates j_emerg and restores gpu-1 storage to 150 GiB!
    evac_nodes = [
        {**d2["remaining_nodes"][0], "temp_c": 92.0, "ecc_sbe_count": 2},
        {
            "node": "gpu-2",
            "total_gpus": 1,
            "free_gpus": 1,
            "gpu_sku": "NVIDIA-H100-80GB",
            "total_cpus": 32,
            "free_cpus": 32,
            "total_memory_gib": 128.0,
            "free_memory_gib": 128.0,
            "total_storage_gib": 200.0,
            "free_storage_gib": 200.0,
            "temp_c": 45.0,
            "ecc_sbe_count": 0,
        },
    ]
    d3 = eng.dispatch_tick("t1", cluster_nodes=evac_nodes, now_ts=now_ts + 120.0)
    assert len(d3["health_evacuated_jobs"]) == 1
    rem_by_node = {n["node"]: n for n in d3["remaining_nodes"]}
    # gpu-1 restored +130 GiB (20 -> 150) upon evacuation, then resumed preempted j_spot (-100 GiB -> 50.0)!
    assert any(d["job_id"] == j_spot["id"] for d in d3["dispatched"])
    assert rem_by_node["gpu-1"]["free_storage_gib"] == 50.0
    assert rem_by_node["gpu-2"]["free_storage_gib"] == 70.0


def test_v429_end_to_end_rbac_in_use_team_quota_k8s_manifest_mcp_and_ui(h) -> None:
    """E2E REST + RBAC + In-Use Delete Guard + Team Quota + Resize + GC + K8s Job Manifest + MCP + UI + /version."""
    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, "test-secret-v429-storage-hardening-32!", profile="local")
    client = TestClient(app)

    assert client.get("/version").json()["version"] == "4.36.0"
    ui_html = client.get("/ui").text
    assert "btnGcExpiredVols" in ui_html
    assert "grMaxTeamPersistStorage" in ui_html
    assert "schedJobVolumes" in ui_html

    # Bootstrap admin
    r_boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin", "password": "AdminPassword123!", "display_name": "Admin"},
    )
    assert r_boot.status_code in (200, 201), r_boot.text
    admin_hdr = {"Authorization": f"Bearer {r_boot.json()['access_token']}"}

    # Create guardrail with team persistent storage quota = 150 GiB
    r_gr = client.post(
        "/api/v1/guardrails/profiles",
        headers=admin_hdr,
        json={
            "name": "NLP Team Storage Cap",
            "max_gpus_per_job": 4,
            "max_concurrent_gpus": 8,
            "max_persistent_storage_gib": 200,
            "max_team_persistent_storage_gib": 150,
            "max_ephemeral_storage_gib": 200,
        },
    )
    assert r_gr.status_code in (200, 201), r_gr.text
    gr_id = r_gr.json()["id"]

    # Create two researchers (alice & bob) in the SAME team "nlp-team" with that guardrail
    def _mk_user(uname: str) -> dict[str, str]:
        ru = client.post(
            "/api/v1/users",
            headers=admin_hdr,
            json={
                "username": uname,
                "password": "UserPassword123!",
                "display_name": uname.title(),
                "role": "Researcher",
                "team_id": "nlp-team",
                "guardrail_id": gr_id,
            },
        )
        assert ru.status_code in (200, 201), ru.text
        rl = client.post(
            "/api/v1/auth/login", json={"username": uname, "password": "UserPassword123!"}
        )
        assert rl.status_code == 200, rl.text
        return {"Authorization": f"Bearer {rl.json()['access_token']}"}

    alice_hdr = _mk_user("alice")
    bob_hdr = _mk_user("bob")

    # Alice creates a 100 GiB RWO volume in nlp-team -> OK (team usage 100/150)
    r_v1 = client.post(
        "/api/v1/volumes",
        headers=alice_hdr,
        json={
            "name": "alice-rwo",
            "tier": "pvc_managed",
            "team_id": "nlp-team",
            "size_gib": 100,
            "access_mode": "RWO",
        },
    )
    assert r_v1.status_code == 201, r_v1.text
    vid1 = r_v1.json()["id"]

    # P1-5 Team Quota: Bob requests 80 GiB in nlp-team -> 100 + 80 = 180 > 150 -> 403 StorageQuotaExceeded!
    r_v2_deny = client.post(
        "/api/v1/volumes",
        headers=bob_hdr,
        json={
            "name": "bob-over-team",
            "tier": "pvc_managed",
            "team_id": "nlp-team",
            "size_gib": 80,
        },
    )
    assert r_v2_deny.status_code == 403
    assert r_v2_deny.json()["error"]["rule"] == "max_team_persistent_storage_gib"

    # P0-1 Ownership RBAC: Bob MUST NOT delete or resize Alice's volume -> 403 VolumeAccessDenied!
    r_bob_del = client.delete(f"/api/v1/volumes/{vid1}", headers=bob_hdr)
    assert r_bob_del.status_code == 403
    assert r_bob_del.json()["error"]["code"] == "VolumeAccessDenied"

    r_bob_rsz = client.post(
        f"/api/v1/volumes/{vid1}/resize",
        headers=bob_hdr,
        json={"new_size_gib": 120, "patch_k8s": False},
    )
    assert r_bob_rsz.status_code == 403
    assert r_bob_rsz.json()["error"]["code"] == "VolumeAccessDenied"

    # P1-5 Online Resize quota delta check: Alice tries 100 -> 180 (+80 > 150 team cap) -> 403!
    r_rsz_over = client.post(
        f"/api/v1/volumes/{vid1}/resize",
        headers=alice_hdr,
        json={"new_size_gib": 180, "patch_k8s": False},
    )
    assert r_rsz_over.status_code == 403
    assert r_rsz_over.json()["error"]["code"] == "StorageQuotaExceeded"

    # Alice resizes 100 -> 130 (+30 <= 150 team cap) -> 200 OK!
    r_rsz_ok = client.post(
        f"/api/v1/volumes/{vid1}/resize",
        headers=alice_hdr,
        json={"new_size_gib": 130, "patch_k8s": False},
    )
    assert r_rsz_ok.status_code == 200, r_rsz_ok.text
    assert r_rsz_ok.json()["size_gib"] == 130

    # Register a Harbor registry so job image attaches imagePullSecrets cleanly
    r_reg = client.post(
        "/api/v1/registries",
        headers=admin_hdr,
        json={
            "name": "team-harbor",
            "provider": "harbor",
            "endpoint": "harbor.internal.local",
            "username": "bot",
            "password": "secret",
        },
    )
    assert r_reg.status_code == 201, r_reg.text

    # Alice also registers an S3 dataset
    r_s3 = client.post(
        "/api/v1/volumes",
        headers=alice_hdr,
        json={
            "name": "nlp-s3",
            "tier": "object_s3",
            "cluster_id": "all",
            "size_gib": 10,
            "bucket_uri": "s3://nlp/corpus",
            "endpoint_url": "https://minio.local:9000",
            "secret_name": "NLP_S3_KEY",
        },
    )
    assert r_s3.status_code == 201, r_s3.text

    # Submit a job mounting alice-rwo:rw + nlp-s3:ro + 40 GiB ephemeral + Harbor image
    r_job = client.post(
        "/api/v1/scheduler/jobs",
        headers=alice_hdr,
        json={
            "name": "llm-train-v429",
            "gpus": 1,
            "cpus": 8,
            "memory_gib": 32,
            "storage_gib": 40,
            "volume_mounts": ["alice-rwo:/ckpt:rw", "nlp-s3:/data:ro"],
            "image": "harbor.internal.local/ml/trainer:v429",
        },
    )
    assert r_job.status_code in (200, 201), r_job.text
    job_id = r_job.json()["id"]

    # P1-4 Concurrent RWO Multi-Attach Conflict via REST: second job mounting alice-rwo:rw -> 422!
    r_job_conflict = client.post(
        "/api/v1/scheduler/jobs",
        headers=alice_hdr,
        json={"name": "rwo-clash", "gpus": 1, "volume_mounts": ["alice-rwo:/ckpt:rw"]},
    )
    assert r_job_conflict.status_code == 422
    assert "Multi-Attach" in r_job_conflict.text

    # P0-1 In-Use Delete Guard: Alice (and even Admin without force=true) gets 409 VolumeInUse!
    r_inuse = client.delete(f"/api/v1/volumes/{vid1}", headers=alice_hdr)
    assert r_inuse.status_code == 409
    assert r_inuse.json()["error"]["code"] == "VolumeInUse"
    assert job_id in r_inuse.json()["error"]["active_job_ids"]

    # P1-6 End-to-End K8s batch/v1 Job Synthesizer (GET /k8s-manifest + POST /launch-k8s dry_run=true)
    r_mf = client.get(
        f"/api/v1/scheduler/jobs/{job_id}/k8s-manifest?namespace=ml-prod", headers=alice_hdr
    )
    assert r_mf.status_code == 200, r_mf.text
    mf = r_mf.json()["manifest"]
    assert mf["apiVersion"] == "batch/v1"
    assert mf["kind"] == "Job"
    assert mf["metadata"]["namespace"] == "ml-prod"
    pod_spec = mf["spec"]["template"]["spec"]
    main_c = pod_spec["containers"][0]
    assert main_c["image"] == "harbor.internal.local/ml/trainer:v429"
    assert main_c["resources"]["requests"]["ephemeral-storage"] == "40Gi"
    assert main_c["resources"]["limits"]["nvidia.com/gpu"] == "1"
    assert len(pod_spec["volumes"]) == 2
    assert len(pod_spec["initContainers"]) == 1
    assert pod_spec["initContainers"][0]["envFrom"] == [{"secretRef": {"name": "nlp-s3-key"}}]
    assert len(pod_spec.get("imagePullSecrets") or []) >= 1

    r_launch = client.post(
        f"/api/v1/scheduler/jobs/{job_id}/launch-k8s",
        headers=admin_hdr,
        json={"namespace": "ml-prod", "dry_run": True, "command": ["torchrun", "train.py"]},
    )
    assert r_launch.status_code == 200, r_launch.text
    assert r_launch.json()["dry_run"] is True
    assert r_launch.json()["manifest"]["spec"]["template"]["spec"]["containers"][0]["command"] == [
        "torchrun",
        "train.py",
    ]

    # P1-7 MCP tools verification (gpu_resize_volume, gpu_gc_expired_volumes, gpu_job_k8s_manifest)
    r_tools = client.post(
        "/mcp", headers=admin_hdr, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    )
    tool_names = {t["name"] for t in r_tools.json()["result"]["tools"]}
    assert {"gpu_resize_volume", "gpu_gc_expired_volumes", "gpu_job_k8s_manifest"}.issubset(
        tool_names
    )

    r_mcp_mf = client.post(
        "/mcp",
        headers=admin_hdr,
        json={
            "jsonrpc": "2.0",
            "id": 2,
            "method": "tools/call",
            "params": {
                "name": "gpu_job_k8s_manifest",
                "arguments": {"job_id": job_id, "namespace": "ml-prod"},
            },
        },
    )
    assert r_mcp_mf.status_code == 200
    mcp_mf_payload = json.loads(r_mcp_mf.json()["result"]["content"][0]["text"])
    assert mcp_mf_payload["manifest"]["kind"] == "Job"

    r_mcp_gc = client.post(
        "/mcp",
        headers=admin_hdr,
        json={
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "gpu_gc_expired_volumes", "arguments": {"dry_run": True}},
        },
    )
    assert r_mcp_gc.status_code == 200
    assert json.loads(r_mcp_gc.json()["result"]["content"][0]["text"])["dry_run"] is True

    # Admin force=true bypasses in-use guard when explicitly requested
    r_force = client.delete(f"/api/v1/volumes/{vid1}?force=true", headers=admin_hdr)
    assert r_force.status_code == 200, r_force.text
