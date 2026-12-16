"""v4.31.0 Tests: Kubernetes DRA v1 (`resource.k8s.io/v1`) Auto-Detection & ResourceClaimTemplate GPU Job Launch."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient
from gpu_platform.application.scheduling_policy import PluggableSchedulerEngine
from gpu_platform.application.state_store import MemoryStateStore, init_platform_extensions
from gpu_platform.transport.api import create_app


def test_v431_dra_detection_and_resource_claim_template_synthesis() -> None:
    """Verify DRA v1 auto-detection vs legacy fallback and ResourceClaimTemplate + Job manifest synthesis."""
    eng = PluggableSchedulerEngine(state_store=MemoryStateStore())
    j_gpu = eng.submit_job(
        tenant_id="t1",
        owner_id="alice",
        name="blackwell-train",
        gpus=2,
        cpus=8,
        memory_gib=32,
        storage_gib=20,
    )
    j_cpu = eng.submit_job(
        tenant_id="t1", owner_id="alice", name="cpu-etl", gpus=0, cpus=4, memory_gib=8
    )

    # Mock DRA cluster (returns 200 on DeviceClass gpu.nvidia.com) vs legacy cluster (404)
    def fake_k8s(cid: str, method: str, path: str, payload: dict | None):
        if cid == "cls-dra" and path.endswith("/deviceclasses/gpu.nvidia.com"):
            return 200, {"kind": "DeviceClass", "metadata": {"name": "gpu.nvidia.com"}}
        return 404, {"message": "not found"}

    assert (
        eng.detect_cluster_gpu_mode(tenant_id="t1", cluster_id="cls-dra", k8s_executor=fake_k8s)
        == "dra"
    )
    assert (
        eng.detect_cluster_gpu_mode(tenant_id="t1", cluster_id="cls-legacy", k8s_executor=fake_k8s)
        == "device_plugin"
    )

    # Build DRA ResourceClaimTemplate + Job manifest
    tpl = eng.build_dra_claim_template(
        j_gpu["id"], tenant_id="t1", namespace="ml-prod", dra_device_class="gpu.nvidia.com"
    )
    assert tpl is not None
    assert tpl["apiVersion"] == "resource.k8s.io/v1"
    assert tpl["kind"] == "ResourceClaimTemplate"
    req0 = tpl["spec"]["spec"]["devices"]["requests"][0]
    assert req0["exactly"]["deviceClassName"] == "gpu.nvidia.com"
    assert req0["exactly"]["allocationMode"] == "ExactCount"
    assert req0["exactly"]["count"] == 2

    # CPU-only job needs no ResourceClaimTemplate
    assert eng.build_dra_claim_template(j_cpu["id"], tenant_id="t1", namespace="ml-prod") is None

    # Job manifest in DRA mode uses pod.resourceClaims + container.resources.claims (NO legacy nvidia.com/gpu!)
    mf_dra = eng.build_k8s_job_manifest(
        j_gpu["id"],
        tenant_id="t1",
        namespace="ml-prod",
        gpu_allocation_mode="dra",
        dra_claim_template_name=tpl["metadata"]["name"],
    )
    pod_spec = mf_dra["spec"]["template"]["spec"]
    c0 = pod_spec["containers"][0]
    assert pod_spec["resourceClaims"] == [
        {"name": "gpu", "resourceClaimTemplateName": tpl["metadata"]["name"]}
    ]
    assert c0["resources"]["claims"] == [{"name": "gpu"}]
    assert "nvidia.com/gpu" not in c0["resources"]["limits"]
    assert "nvidia.com/gpu" not in c0["resources"]["requests"]
    assert c0["resources"]["requests"]["ephemeral-storage"] == "20Gi"

    # Job manifest in legacy mode keeps nvidia.com/gpu
    mf_leg = eng.build_k8s_job_manifest(
        j_gpu["id"], tenant_id="t1", namespace="ml-prod", gpu_allocation_mode="device_plugin"
    )
    c_leg = mf_leg["spec"]["template"]["spec"]["containers"][0]
    assert c_leg["resources"]["limits"]["nvidia.com/gpu"] == "2"
    assert "resourceClaims" not in mf_leg["spec"]["template"]["spec"]


def test_v431_rest_mcp_dra_manifest_and_version(h) -> None:
    """E2E REST + MCP gpu_job_k8s_manifest with gpu_allocation_mode='dra' and /version == 4.31.0."""
    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, "test-secret-v431-dra-gpu-launch-32ch!", profile="local")
    client = TestClient(app)
    assert client.get("/version").json()["version"] == "4.36.0"

    r_boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin", "password": "AdminPassword123!", "display_name": "Admin"},
    )
    assert r_boot.status_code in (200, 201), r_boot.text
    hdr = {"Authorization": f"Bearer {r_boot.json()['access_token']}"}

    r_job = client.post(
        "/api/v1/scheduler/jobs",
        headers=hdr,
        json={"name": "dra-smi", "gpus": 1, "cpus": 2, "memory_gib": 4},
    )
    assert r_job.status_code in (200, 201), r_job.text
    jid = r_job.json()["id"]

    # REST GET /k8s-manifest?gpu_allocation_mode=dra&dra_device_class=mig.nvidia.com
    r_mf = client.get(
        f"/api/v1/scheduler/jobs/{jid}/k8s-manifest?namespace=ml&gpu_allocation_mode=dra&dra_device_class=mig.nvidia.com",
        headers=hdr,
    )
    assert r_mf.status_code == 200, r_mf.text
    data = r_mf.json()
    assert data["gpu_allocation_mode"] == "dra"
    assert data["dra_claim_template"]["kind"] == "ResourceClaimTemplate"
    assert (
        data["dra_claim_template"]["spec"]["spec"]["devices"]["requests"][0]["exactly"][
            "deviceClassName"
        ]
        == "mig.nvidia.com"
    )
    assert (
        "nvidia.com/gpu"
        not in data["manifest"]["spec"]["template"]["spec"]["containers"][0]["resources"]["limits"]
    )

    # MCP gpu_job_k8s_manifest launch dry_run=true with DRA mode
    r_mcp = client.post(
        "/mcp",
        headers=hdr,
        json={
            "jsonrpc": "2.0",
            "id": 1,
            "method": "tools/call",
            "params": {
                "name": "gpu_job_k8s_manifest",
                "arguments": {
                    "job_id": jid,
                    "launch": True,
                    "dry_run": True,
                    "gpu_allocation_mode": "dra",
                },
            },
        },
    )
    assert r_mcp.status_code == 200, r_mcp.text
    mcp_payload = json.loads(r_mcp.json()["result"]["content"][0]["text"])
    assert mcp_payload["dry_run"] is True
    assert mcp_payload["gpu_allocation_mode"] == "dra"
    assert mcp_payload["dra_claim_template"]["apiVersion"] == "resource.k8s.io/v1"
