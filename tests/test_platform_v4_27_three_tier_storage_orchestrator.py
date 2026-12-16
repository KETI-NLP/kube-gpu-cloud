"""v4.27.0 Tests: 3-Tier Storage & Volume Orchestrator
(Managed K8s PVC Provision/Sync/Delete, Adopted Existing PVC Safety Guard, Multi-Cluster S3/NFS DataSources,
Tier-1 Ephemeral Scratch Storage Reservation in APEX v5 Scheduler, Storage Guardrail Quotas & MCP Tools).
"""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient
from gpu_platform.application.dx_volumes_secrets import VolumeManager
from gpu_platform.application.scheduling_policy import PluggableSchedulerEngine
from gpu_platform.application.state_store import MemoryStateStore, init_platform_extensions
from gpu_platform.transport.api import create_app


def test_v427_three_tier_volume_lifecycle_and_mount_resolution() -> None:
    """Verify Tier-2 managed PVC provision/sync/delete, Tier-2 adopted PVC delete safety, and Tier-3 S3/NFS mounts."""
    k8s_calls: list[tuple[str, str, str]] = []
    live_pvcs: dict[tuple[str, str, str], dict] = {
        ("cls-bw", "ml-data", "preexisting-imagenet"): {
            "status": {"phase": "Bound", "capacity": {"storage": "500Gi"}},
            "spec": {"storageClassName": "longhorn"},
        }
    }

    def fake_k8s(cid: str, method: str, path: str, payload: dict | None):
        k8s_calls.append((cid, method, path))
        parts = path.strip("/").split("/")
        ns = parts[3]
        if method == "POST":
            assert payload is not None
            pname = payload["metadata"]["name"]
            live_pvcs[(cid, ns, pname)] = {
                "status": {
                    "phase": "Pending",
                    "capacity": {"storage": payload["spec"]["resources"]["requests"]["storage"]},
                },
                "spec": payload["spec"],
            }
            return 201, live_pvcs[(cid, ns, pname)]
        pname = parts[5]
        if method == "GET":
            rec = live_pvcs.get((cid, ns, pname))
            if rec is None:
                return 404, {"message": "not found"}
            # Simulate binder transitioning Pending -> Bound
            rec["status"]["phase"] = "Bound"
            return 200, rec
        if method == "DELETE":
            live_pvcs.pop((cid, ns, pname), None)
            return 200, {"status": "Success"}
        return 400, {"message": "unsupported"}

    vm = VolumeManager(state_store=MemoryStateStore(), k8s_executor=fake_k8s)

    # 1) Tier 2: Managed PVC live provisioning + sync + delete
    v_mgr = vm.create_volume(
        tenant_id="t1",
        owner="alice",
        name="ckpt-store",
        tier="pvc_managed",
        cluster_id="cls-bw",
        namespace="ml-data",
        size_gib=200,
        access_mode="RWX",
        storage_class="longhorn",
        provision_k8s=True,
    )
    assert v_mgr["provisioned_live"] is True
    assert v_mgr["k8s_phase"] == "Pending"
    assert ("cls-bw", "POST", "/api/v1/namespaces/ml-data/persistentvolumeclaims") in k8s_calls

    synced = vm.sync_volume_status(tenant_id="t1", volume_id=v_mgr["id"])
    assert synced["k8s_phase"] == "Bound"

    # 2) Tier 2: Adopt Existing PVC (auto-discovers 500Gi capacity; delete_k8s_pvc=True MUST preserve K8s PVC!)
    v_ext = vm.create_volume(
        tenant_id="t1",
        owner="alice",
        name="imagenet",
        tier="pvc_existing",
        cluster_id="cls-bw",
        namespace="ml-data",
        existing_pvc_name="preexisting-imagenet",
        access_mode="ROX",
        provision_k8s=True,
    )
    assert v_ext["size_gib"] == 500
    assert v_ext["k8s_phase"] == "Bound"

    # 3) Tier 3: Multi-cluster Object Storage S3/MinIO + NFS
    v_s3 = vm.create_volume(
        tenant_id="t1",
        owner="alice",
        name="hf-datasets",
        tier="object_s3",
        cluster_id="all",
        size_gib=80,
        bucket_uri="s3://ml-bucket/datasets",
        endpoint_url="https://minio.internal:9000",
        secret_name="S3_CREDS",
    )
    assert v_s3["cluster_id"] == "all"

    # Resolve mounts onto cls-bw (PVC + multi-cluster S3 together!)
    spec = vm.resolve_volume_mounts(
        tenant_id="t1",
        mounts=["ckpt-store:/ckpt:rw", "imagenet:/data:rw", "hf-datasets:/cache:ro"],
        cluster_id="cls-bw",
    )
    assert len(spec["k8s_pod_volumes"]) == 3
    assert len(spec["k8s_init_containers"]) == 1
    assert spec["k8s_init_containers"][0]["image"] == "rclone/rclone:1.68"
    # ROX volume forced to readOnly=True even when ':rw' was requested!
    img_mount = next(m for m in spec["resolved_mounts"] if m["name"] == "imagenet")
    assert img_mount["read_only"] is True

    # Cross-cluster mount safety: cls-bw PVC MUST NOT mount onto cls-local!
    with pytest.raises(ValueError, match="belongs to cluster"):
        vm.resolve_volume_mounts(
            tenant_id="t1", mounts=["ckpt-store:/ckpt"], cluster_id="cls-local"
        )

    # Delete adopted PVC with delete_k8s_pvc=True -> K8s PVC MUST remain intact!
    del_ext = vm.delete_volume(tenant_id="t1", volume_id=v_ext["id"], delete_k8s_pvc=True)
    assert del_ext is not None and del_ext["k8s_pvc_deleted"] is False
    assert ("cls-bw", "ml-data", "preexisting-imagenet") in live_pvcs

    # Delete managed PVC with delete_k8s_pvc=True -> K8s PVC IS deleted!
    del_mgr = vm.delete_volume(tenant_id="t1", volume_id=v_mgr["id"], delete_k8s_pvc=True)
    assert del_mgr is not None and del_mgr["k8s_pvc_deleted"] is True
    assert ("cls-bw", "ml-data", "gp-vol-ckpt-store") not in live_pvcs


def test_v427_scheduler_ephemeral_storage_reservation_prevents_disk_oversubscription() -> None:
    """Concurrent GPU jobs requesting Tier-1 ephemeral scratch storage must deduct free_storage_gib atomically."""
    eng = PluggableSchedulerEngine(state_store=MemoryStateStore())
    now_ts = 1_760_000_000.0
    j1 = eng.submit_job(
        tenant_id="t1",
        owner_id="u1",
        name="scratch-job-1",
        gpus=1,
        storage_gib=120.0,
        estimated_minutes=60.0,
        now_ts=now_ts - 60.0,
    )
    j2 = eng.submit_job(
        tenant_id="t1",
        owner_id="u2",
        name="scratch-job-2",
        gpus=1,
        storage_gib=120.0,
        estimated_minutes=60.0,
        now_ts=now_ts,
    )
    # Node has 2 free GPUs, but ONLY 180 GiB free NVMe -> only ONE 120 GiB job may launch!
    res = eng.dispatch_tick(
        "t1",
        cluster_nodes=[
            {
                "node": "blackwell",
                "total_gpus": 2,
                "free_gpus": 2,
                "gpu_sku": "NVIDIA-RTX-PRO-6000-Blackwell-Server-Edition",
                "total_cpus": 64,
                "free_cpus": 64,
                "total_memory_gib": 256.0,
                "free_memory_gib": 256.0,
                "total_storage_gib": 200.0,
                "free_storage_gib": 180.0,
            }
        ],
        now_ts=now_ts,
    )
    assert len(res["dispatched"]) == 1
    assert res["dispatched"][0]["job_id"] == j1["id"]
    assert j2["id"] in res["still_waiting"]
    assert res["remaining_nodes"][0]["free_storage_gib"] == 60.0


def test_v427_rest_mcp_storage_quotas_volume_mounts_and_ui(h) -> None:
    """End-to-end REST + MCP + Guardrail storage quota enforcement + UI + /version == 4.27.0."""
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "test-secret-v427-3tier-storage-32chars!", profile="local"
    )
    client = TestClient(app)
    assert client.get("/version").json()["version"] == "4.36.0"
    assert "3-Tier Managed Volumes" in client.get("/ui").text

    r_boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin", "password": "AdminPassword123!", "display_name": "Admin"},
    )
    assert r_boot.status_code in (200, 201), r_boot.text
    admin_tok = r_boot.json()["access_token"]
    hdr_a = {"Authorization": f"Bearer {admin_tok}", "Accept": "application/json"}

    # Create a storage-capped guardrail (max 150 GiB persistent, max 100 GiB ephemeral) + non-admin user
    r_gr = client.post(
        "/api/v1/guardrails/profiles",
        headers=hdr_a,
        json={
            "id": "gr-storage-cap",
            "name": "Storage Capped",
            "max_gpus_per_job": 2,
            "max_concurrent_gpus": 2,
            "max_persistent_storage_gib": 150,
            "max_ephemeral_storage_gib": 100,
        },
    )
    assert r_gr.status_code == 201, r_gr.text
    r_u = client.post(
        "/api/v1/users",
        headers=hdr_a,
        json={
            "username": "intern",
            "password": "InternPassword123!",
            "display_name": "Intern",
            "role": "Researcher",
            "guardrail_id": "gr-storage-cap",
        },
    )
    assert r_u.status_code in (200, 201), r_u.text
    r_login = client.post(
        "/api/v1/auth/login", json={"username": "intern", "password": "InternPassword123!"}
    )
    assert r_login.status_code == 200, r_login.text
    hdr_u = {
        "Authorization": f"Bearer {r_login.json()['access_token']}",
        "Accept": "application/json",
    }

    # 1) Create 100 GiB PVC -> OK; second 100 GiB PVC -> 403 StorageQuotaExceeded!
    r_v1 = client.post(
        "/api/v1/volumes",
        headers=hdr_u,
        json={"name": "intern-vol-1", "tier": "pvc_managed", "size_gib": 100},
    )
    assert r_v1.status_code == 201, r_v1.text
    r_v2 = client.post(
        "/api/v1/volumes",
        headers=hdr_u,
        json={"name": "intern-vol-2", "tier": "pvc_managed", "size_gib": 100},
    )
    assert r_v2.status_code == 403
    assert r_v2.json()["error"]["code"] == "StorageQuotaExceeded"

    # 2) Submit job exceeding max_ephemeral_storage_gib (150 > 100) -> 403 StorageQuotaExceeded!
    r_j_over = client.post(
        "/api/v1/scheduler/jobs",
        headers=hdr_u,
        json={"name": "too-big-scratch", "gpus": 1, "storage_gib": 150.0},
    )
    assert r_j_over.status_code == 403
    assert r_j_over.json()["error"]["rule"] == "max_ephemeral_storage_gib"

    # 3) MCP tools: gpu_create_volume (S3), gpu_list_volumes, gpu_submit_scheduler_job with storage_gib + volume_mounts, gpu_delete_volume
    def _mcp(tool: str, args: dict):
        r = client.post(
            "/mcp",
            headers=hdr_a,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": tool, "arguments": args},
            },
        )
        assert r.status_code == 200, r.text
        res = r.json()["result"]
        assert not res.get("isError"), res
        return json.loads(res["content"][0]["text"])

    s3_vol = _mcp(
        "gpu_create_volume",
        {
            "name": "shared-s3-data",
            "tier": "object_s3",
            "bucket_uri": "s3://lab/corpus",
            "size_gib": 50,
        },
    )
    assert s3_vol["tier"] == "object_s3"
    vlist = _mcp("gpu_list_volumes", {})
    assert any(v["name"] == "shared-s3-data" for v in vlist["items"])

    job = _mcp(
        "gpu_submit_scheduler_job",
        {
            "name": "s3-mounted-train",
            "gpus": 1,
            "storage_gib": 40.0,
            "volume_mounts": ["shared-s3-data:/data:ro"],
        },
    )
    assert job["storage_gib"] == 40.0
    assert len(job["volume_mounts"]) == 1
    assert job["pod_storage_spec"]["k8s_init_containers"][0]["args"][1] == "s3://lab/corpus"

    del_res = _mcp("gpu_delete_volume", {"volume_id": s3_vol["id"], "force": True})
    assert del_res["deleted"] is True
