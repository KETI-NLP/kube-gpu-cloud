"""v4.30.0 Tests: Complete Storage Lifecycle
- S3 Secrets Vault -> Kubernetes Opaque Secret Auto-Sync (envFrom.secretRef + RCLONE_CONFIG_S3_* mirroring + upsert)
- Real CSI VolumeSnapshot (snapshot.storage.k8s.io/v1) + Snapshot-to-PVC Restore (spec.dataSource + quotas)
- StorageClass Pre-Flight Validation (RWO-only RWX rejection + allowVolumeExpansion=false resize guard)
- BackgroundReconcilerDaemon Automatic TTL-Expired Volume GC (in-use safe) & K8s batch/v1 Job Status Back-Sync
- 4 New MCP Tools + Dashboard UI Controls (volTtlInput, Snap, Sync Secret) + /version == 4.30.0
"""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from gpu_platform.application.dx_volumes_secrets import SecretsVaultManager, VolumeManager
from gpu_platform.application.scheduling_policy import PluggableSchedulerEngine
from gpu_platform.application.state_store import MemoryStateStore, init_platform_extensions
from gpu_platform.transport.api import create_app


def test_v430_s3_secret_sync_csi_snapshot_restore_and_storageclass_preflight() -> None:
    """Verify S3 Secret sync upsert, CSI VolumeSnapshot + PVC restore, and StorageClass pre-flight checks."""
    k8s_calls: list[tuple[str, str, str, dict | None]] = []
    live_secrets: dict[tuple[str, str, str], dict] = {}
    live_storage_classes: dict[str, dict] = {
        "fixed-nvme": {
            "kind": "StorageClass",
            "metadata": {"name": "fixed-nvme"},
            "provisioner": "longhorn.io/driver",
            "allowVolumeExpansion": False,
        },
        "custom-rwo-csi": {
            "kind": "StorageClass",
            "metadata": {"name": "custom-rwo-csi"},
            "provisioner": "ebs.csi.aws.com",
            "allowVolumeExpansion": True,
        },
        "longhorn": {
            "kind": "StorageClass",
            "metadata": {"name": "longhorn"},
            "provisioner": "driver.longhorn.io",
            "allowVolumeExpansion": True,
        },
    }

    def fake_k8s(cid: str, method: str, path: str, payload: dict | None):
        k8s_calls.append((cid, method, path, payload))
        if path.startswith("/apis/storage.k8s.io/v1/storageclasses/"):
            sc_name = path.rsplit("/", 1)[-1]
            sc_obj = live_storage_classes.get(sc_name)
            return (200, sc_obj) if sc_obj else (404, {"message": "not found"})
        if "/secrets" in path:
            parts = path.strip("/").split("/")
            ns = parts[3]
            if method == "POST":
                assert payload is not None
                sname = payload["metadata"]["name"]
                if (cid, ns, sname) in live_secrets:
                    return 409, {"message": "already exists"}
                live_secrets[(cid, ns, sname)] = payload
                return 201, payload
            if method == "PUT":
                assert payload is not None
                sname = parts[5]
                live_secrets[(cid, ns, sname)] = payload
                return 200, payload
        if "/volumesnapshots" in path and method == "POST":
            return 201, {"status": {"readyToUse": True}}
        if "/persistentvolumeclaims" in path and method == "POST":
            return 201, {"status": {"phase": "Bound"}}
        if "/persistentvolumeclaims" in path and method == "PATCH":
            return 200, {"status": {"phase": "Bound"}}
        return 200, {}

    store = MemoryStateStore()
    vm = VolumeManager(state_store=store, k8s_executor=fake_k8s)
    vault = SecretsVaultManager(state_store=store, master_secret="v430-test-vault-secret-32chars!!")

    # 1) StorageClass pre-flight: local-path + RWX rejected statically BEFORE hitting K8s!
    with pytest.raises(ValueError, match="only supports ReadWriteOnce"):
        vm.create_volume(
            tenant_id="t1",
            owner="alice",
            name="bad-local-rwx",
            tier="pvc_managed",
            storage_class="local-path",
            access_mode="RWX",
        )

    # Live StorageClass provisioner pre-flight: custom-rwo-csi (ebs.csi.aws.com) + RWX rejected on live provision!
    with pytest.raises(ValueError, match="only supports RWO"):
        vm.create_volume(
            tenant_id="t1",
            owner="alice",
            name="bad-ebs-rwx",
            tier="pvc_managed",
            cluster_id="cls-a",
            storage_class="custom-rwo-csi",
            access_mode="RWX",
            provision_k8s=True,
        )

    # Live allowVolumeExpansion=false pre-flight blocks resize BEFORE sending PATCH!
    v_fixed = vm.create_volume(
        tenant_id="t1",
        owner="alice",
        name="fixed-vol",
        tier="pvc_managed",
        cluster_id="cls-a",
        storage_class="fixed-nvme",
        access_mode="RWO",
        size_gib=50,
        provision_k8s=True,
    )
    with pytest.raises(ValueError, match="allowVolumeExpansion=false"):
        vm.resize_volume(tenant_id="t1", volume_id=v_fixed["id"], new_size_gib=100, apply_k8s=True)
    assert not any(m == "PATCH" for _, m, _, _ in k8s_calls)

    # 2) S3 Secrets Vault -> K8s Secret Auto-Sync (POST create + PUT upsert + rclone mirroring)
    vault.set_secret(
        tenant_id="t1",
        owner="alice",
        name="MINIO_PROD_CREDS",
        value=json.dumps(
            {"AWS_ACCESS_KEY_ID": "AKIA_TEST", "AWS_SECRET_ACCESS_KEY": "SECRET_TEST"}
        ),
    )
    v_s3 = vm.create_volume(
        tenant_id="t1",
        owner="alice",
        name="dataset-s3",
        tier="object_s3",
        cluster_id="all",
        size_gib=40,
        bucket_uri="s3://ml-data/v430",
        endpoint_url="https://minio.local:9000",
        secret_name="MINIO_PROD_CREDS",
    )
    dry = vm.sync_s3_secret_to_k8s(
        tenant_id="t1",
        volume_id=v_s3["id"],
        cluster_id="cls-a",
        namespace="ml-prod",
        secrets_vault=vault,
        dry_run=True,
    )
    assert dry["dry_run"] is True
    assert dry["k8s_secret_name"] == "minio-prod-creds"
    assert dry["manifest_preview"]["stringData"]["AWS_SECRET_ACCESS_KEY"] == "[REDACTED]"

    s1 = vm.sync_s3_secret_to_k8s(
        tenant_id="t1",
        volume_id=v_s3["id"],
        cluster_id="cls-a",
        namespace="ml-prod",
        secrets_vault=vault,
    )
    assert s1["synced"] is True and s1["action"] == "created"
    saved_sec = live_secrets[("cls-a", "ml-prod", "minio-prod-creds")]
    assert saved_sec["stringData"]["RCLONE_CONFIG_S3_ACCESS_KEY_ID"] == "AKIA_TEST"
    assert saved_sec["stringData"]["RCLONE_CONFIG_S3_SECRET_ACCESS_KEY"] == "SECRET_TEST"
    assert saved_sec["stringData"]["RCLONE_CONFIG_S3_ENDPOINT"] == "https://minio.local:9000"

    # Second sync hits 409 -> seamlessly upserts via PUT!
    s2 = vm.sync_s3_secret_to_k8s(
        tenant_id="t1",
        volume_id=v_s3["id"],
        cluster_id="cls-a",
        namespace="ml-prod",
        secrets_vault=vault,
    )
    assert s2["synced"] is True and s2["action"] == "updated"

    # 3) Real CSI VolumeSnapshot + Snapshot-to-PVC Restore (spec.dataSource)
    v_lh = vm.create_volume(
        tenant_id="t1",
        owner="alice",
        name="train-ckpt",
        tier="pvc_managed",
        cluster_id="cls-a",
        namespace="ml-prod",
        storage_class="longhorn",
        size_gib=100,
        provision_k8s=True,
    )
    snap = vm.snapshot_volume(
        tenant_id="t1",
        volume_id=v_lh["id"],
        label="epoch-50",
        create_k8s_snapshot=True,
        snapshot_class="longhorn-snapclass",
    )
    assert snap["k8s_created"] is True
    assert snap["k8s_status"] == "ReadyToUse"
    assert snap["k8s_manifest"]["apiVersion"] == "snapshot.storage.k8s.io/v1"
    assert snap["k8s_manifest"]["spec"]["volumeSnapshotClassName"] == "longhorn-snapclass"

    # Restore smaller than snapshot size -> rejected!
    with pytest.raises(ValueError, match="must be >= snapshot size"):
        vm.restore_from_snapshot(
            tenant_id="t1",
            owner="alice",
            source_volume_id=v_lh["id"],
            snapshot_id=snap["snapshot_id"],
            new_name="ckpt-clone-small",
            size_gib=50,
        )

    # Restore valid size (120 GiB >= 100 GiB) live on K8s -> spec.dataSource points to VolumeSnapshot!
    restored = vm.restore_from_snapshot(
        tenant_id="t1",
        owner="alice",
        source_volume_id=v_lh["id"],
        snapshot_id=snap["snapshot_id"],
        new_name="ckpt-clone-e50",
        size_gib=120,
        provision_k8s=True,
    )
    assert restored["provisioned_live"] is True
    assert restored["k8s_pvc_manifest"]["spec"]["dataSource"] == {
        "apiGroup": "snapshot.storage.k8s.io",
        "kind": "VolumeSnapshot",
        "name": snap["k8s_snapshot_name"],
    }
    assert restored["restored_from"]["snapshot_id"] == snap["snapshot_id"]


def test_v430_k8s_job_status_backsync_releases_rwo_lock() -> None:
    """Polling a succeeded K8s batch/v1 Job auto-completes scheduler job and releases RWO volume lock."""
    store = MemoryStateStore()
    eng = PluggableSchedulerEngine(state_store=store)
    vm = VolumeManager(state_store=store)

    v_rwo = vm.create_volume(
        tenant_id="t1", owner="alice", name="rwo-lock-vol", access_mode="RWO", size_gib=50
    )
    j1 = eng.submit_job(
        tenant_id="t1",
        owner_id="alice",
        name="k8s-train-1",
        gpus=1,
        volume_mounts=[
            {
                "volume_id": v_rwo["id"],
                "name": v_rwo["name"],
                "mount_path": "/ckpt",
                "read_only": False,
            }
        ],
    )
    eng.record_k8s_job_launch(
        j1["id"],
        tenant_id="t1",
        cluster_id="cls-a",
        namespace="default",
        k8s_job_name="gp-job-k8s-train-1",
    )

    # While Running, RWO mount conflict MUST block a second RW job
    with pytest.raises(ValueError, match="Multi-Attach"):
        vm.resolve_volume_mounts(
            tenant_id="t1",
            mounts=["rwo-lock-vol:/ckpt:rw"],
            active_jobs=eng.list_jobs("t1"),
        )

    # Simulate K8s Job reporting succeeded=1 -> sync_k8s_job_status auto-completes job!
    def fake_k8s(cid: str, method: str, path: str, payload: dict | None):
        assert method == "GET" and path.endswith("/jobs/gp-job-k8s-train-1")
        return 200, {"status": {"succeeded": 1, "active": 0, "failed": 0}}

    sync_res = eng.sync_k8s_job_status(j1["id"], tenant_id="t1", k8s_executor=fake_k8s)
    assert sync_res["k8s_state"] == "Succeeded"
    assert sync_res["scheduler_state"] == "Completed"
    assert sync_res["transitioned"] is True

    # Now RWO lock is freed -> second RW job mounts cleanly!
    spec = vm.resolve_volume_mounts(
        tenant_id="t1",
        mounts=["rwo-lock-vol:/ckpt:rw"],
        active_jobs=eng.list_jobs("t1"),
    )
    assert len(spec["resolved_mounts"]) == 1


def test_v430_e2e_reconciler_auto_gc_rest_mcp_and_ui(h) -> None:
    """E2E REST + BackgroundReconciler TTL Auto-GC + MCP tools + Dashboard UI + /version == 4.30.0."""
    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, "test-secret-v430-storage-lifecycle-32!", profile="local")
    client = TestClient(app)

    assert client.get("/version").json()["version"] == "4.36.0"
    ui_html = client.get("/ui").text
    assert "volTtlInput" in ui_html
    assert "snapshotManagedVolume" in ui_html
    assert "syncVolumeS3Secret" in ui_html

    r_boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin", "password": "AdminPassword123!", "display_name": "Admin"},
    )
    assert r_boot.status_code in (200, 201), r_boot.text
    admin_hdr = {"Authorization": f"Bearer {r_boot.json()['access_token']}"}

    # Create a PVC volume, snapshot it via MCP, and restore it via MCP
    r_v = client.post(
        "/api/v1/volumes",
        headers=admin_hdr,
        json={
            "name": "prod-ckpt",
            "tier": "pvc_managed",
            "storage_class": "longhorn",
            "size_gib": 80,
        },
    )
    assert r_v.status_code == 201, r_v.text
    vid = r_v.json()["id"]

    # local-path + RWX rejected with 422 via REST
    r_bad_sc = client.post(
        "/api/v1/volumes",
        headers=admin_hdr,
        json={
            "name": "bad-sc-vol",
            "tier": "pvc_managed",
            "storage_class": "local-path",
            "access_mode": "RWX",
            "size_gib": 20,
        },
    )
    assert r_bad_sc.status_code == 422
    assert "ReadWriteOnce" in r_bad_sc.text

    def _mcp(tool: str, args: dict):
        r = client.post(
            "/mcp",
            headers=admin_hdr,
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

    # Verify all 4 new MCP tools are registered
    r_tools = client.post(
        "/mcp", headers=admin_hdr, json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
    )
    tnames = {t["name"] for t in r_tools.json()["result"]["tools"]}
    assert {
        "gpu_snapshot_volume",
        "gpu_restore_volume_snapshot",
        "gpu_sync_volume_s3_secret",
        "gpu_sync_k8s_job_status",
    }.issubset(tnames)

    snap = _mcp("gpu_snapshot_volume", {"volume_id": vid, "label": "pre-eval"})
    assert snap["k8s_manifest"]["kind"] == "VolumeSnapshot"

    restored = _mcp(
        "gpu_restore_volume_snapshot",
        {"volume_id": vid, "snapshot_id": snap["snapshot_id"], "new_name": "prod-ckpt-clone"},
    )
    assert restored["restored_from"]["snapshot_id"] == snap["snapshot_id"]

    # S3 Vault secret + dry-run sync via MCP
    r_sec = client.post(
        "/api/v1/secrets",
        headers=admin_hdr,
        json={
            "name": "TEAM_S3_KEY",
            "value": "AWS_ACCESS_KEY_ID=AKIA1\nAWS_SECRET_ACCESS_KEY=SEC1",
        },
    )
    assert r_sec.status_code in (200, 201), r_sec.text
    r_s3 = client.post(
        "/api/v1/volumes",
        headers=admin_hdr,
        json={
            "name": "s3-corpus",
            "tier": "object_s3",
            "bucket_uri": "s3://corp/data",
            "secret_name": "TEAM_S3_KEY",
        },
    )
    assert r_s3.status_code == 201, r_s3.text
    sync_dry = _mcp(
        "gpu_sync_volume_s3_secret",
        {
            "volume_id": r_s3.json()["id"],
            "cluster_id": "in-cluster-local",
            "namespace": "default",
            "dry_run": True,
        },
    )
    assert sync_dry["k8s_secret_name"] == "team-s3-key"
    assert "RCLONE_CONFIG_S3_ACCESS_KEY_ID" in sync_dry["keys"]

    # BackgroundReconcilerDaemon automatic TTL Volume GC (protects in-use, deletes unused)
    r_exp_free = client.post(
        "/api/v1/volumes",
        headers=admin_hdr,
        json={"name": "temp-scratch-free", "tier": "pvc_managed", "size_gib": 25, "ttl_days": 1},
    )
    assert r_exp_free.status_code == 201, r_exp_free.text
    r_exp_used = client.post(
        "/api/v1/volumes",
        headers=admin_hdr,
        json={"name": "temp-scratch-used", "tier": "pvc_managed", "size_gib": 25, "ttl_days": 1},
    )
    assert r_exp_used.status_code == 201, r_exp_used.text
    r_job = client.post(
        "/api/v1/scheduler/jobs",
        headers=admin_hdr,
        json={"name": "hold-temp-vol", "gpus": 1, "volume_mounts": ["temp-scratch-used:/work:rw"]},
    )
    assert r_job.status_code in (200, 201), r_job.text

    # Trigger BackgroundReconcilerDaemon 3 days in the future
    tid = r_exp_free.json()["tenant_id"]
    reconciler = app.state.background_reconciler
    st = reconciler.run_once(tenant_id=tid, now=datetime.now(UTC) + timedelta(days=3))
    assert st["last_actions"]["expired_volumes_cleaned"] == 1
    assert st["last_actions"]["expired_volumes_skipped_in_use"] == 1
    assert app.state.volume_manager.get_volume(tid, r_exp_free.json()["id"]) is None
    assert app.state.volume_manager.get_volume(tid, r_exp_used.json()["id"]) is not None
