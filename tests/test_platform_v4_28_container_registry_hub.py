"""v4.28.0 Tests: Universal Container Registry Hub
(AWS ECR SigV4 token sync, GCP Artifact Registry _json_key, encrypted credentials at rest,
multi-cluster K8s imagePullSecrets upsert, one-click In-Cluster OCI Registry + Pull-Through Cache,
dynamic image policy integration, scheduler imagePullSecrets injection, MCP tools & UI).
"""

from __future__ import annotations

import base64
import json

from fastapi.testclient import TestClient
from gpu_platform.application.container_registries import ContainerRegistryManager
from gpu_platform.application.state_store import MemoryStateStore, init_platform_extensions
from gpu_platform.transport.api import create_app


def test_v428_cloud_registries_ecr_gar_pull_secret_sync_and_in_cluster_provision() -> None:
    """Verify AWS ECR, GCP GAR, multi-cluster K8s Secret create+update upsert, and In-Cluster Registry deploy."""
    k8s_objects: dict[tuple[str, str], dict] = {}
    k8s_log: list[tuple[str, str, str]] = []

    def fake_k8s(cid: str, method: str, path: str, payload: dict | None):
        k8s_log.append((cid, method, path))
        if method == "POST":
            assert payload is not None
            name = payload["metadata"]["name"]
            obj_key = (cid, f"{path.rstrip('/')}/{name}")
            if obj_key in k8s_objects:
                return 409, {"message": "already exists"}
            k8s_objects[obj_key] = payload
            return 201, payload
        if method == "PUT":
            assert payload is not None
            k8s_objects[(cid, path)] = payload
            return 200, payload
        if method == "DELETE":
            k8s_objects.pop((cid, path), None)
            return 200, {"status": "Success"}
        return 404, {"message": "not found"}

    def fake_ecr(**kwargs):
        return "AWS", "ecr-ephemeral-token-12h", "2026-12-15T23:00:00+00:00"

    def fake_probe(**kwargs):
        return {"ok": True, "status": "Connected", "http_status": 200, "latency_ms": 14.2}

    crm = ContainerRegistryManager(
        state_store=MemoryStateStore(),
        master_secret="v428-test-master-secret-32chars!",
        k8s_executor=fake_k8s,
        probe_executor=fake_probe,
        ecr_token_fetcher=fake_ecr,
    )

    # 1) Register AWS ECR with encrypted credentials (zero plaintext leakage in public record)
    ecr = crm.register_registry(
        tenant_id="t1",
        owner="admin",
        name="prod-ecr",
        provider="aws_ecr",
        credentials={
            "aws_account_id": "123456789012",
            "aws_region": "ap-northeast-2",
            "aws_access_key_id": "AKIAFAKEEXAMPLEKEY12",
            "aws_secret_access_key": "super-secret-aws-key-value",
        },
        test_connection=True,
    )
    assert ecr["endpoint"] == "123456789012.dkr.ecr.ap-northeast-2.amazonaws.com"
    assert ecr["status"] == "Connected"
    assert "encrypted_credentials" not in ecr
    assert "super-secret-aws-key-value" not in json.dumps(ecr)

    # Sync imagePullSecret to cluster (first POST -> created, second POST 409 -> PUT updated!)
    s1 = crm.sync_pull_secret_to_cluster(
        tenant_id="t1", registry_id=ecr["id"], cluster_id="cls-bw", namespace="ml-train"
    )
    assert s1["action"] == "created"
    assert s1["token_expires_at"] == "2026-12-15T23:00:00+00:00"
    sec_obj = k8s_objects[
        ("cls-bw", f"/api/v1/namespaces/ml-train/secrets/{ecr['pull_secret_name']}")
    ]
    assert sec_obj["type"] == "kubernetes.io/dockerconfigjson"
    dcfg = json.loads(base64.b64decode(sec_obj["data"][".dockerconfigjson"]).decode())
    assert dcfg["auths"][ecr["endpoint"]]["password"] == "ecr-ephemeral-token-12h"

    s2 = crm.sync_pull_secret_to_cluster(
        tenant_id="t1", registry_id=ecr["id"], cluster_id="cls-bw", namespace="ml-train"
    )
    assert s2["action"] == "updated"

    # 2) Register GCP Artifact Registry with Service Account JSON
    sa_json = json.dumps(
        {
            "type": "service_account",
            "client_email": "ml-bot@my-proj.iam.gserviceaccount.com",
            "private_key": "FAKE",
        }
    )
    gar = crm.register_registry(
        tenant_id="t1",
        owner="admin",
        name="gcp-gar",
        provider="gcp_gar",
        credentials={"gcp_location": "asia-northeast3", "service_account_json": sa_json},
        test_connection=True,
    )
    assert gar["endpoint"] == "asia-northeast3-docker.pkg.dev"
    s_gar = crm.sync_pull_secret_to_cluster(
        tenant_id="t1", registry_id=gar["id"], cluster_id="cls-local", namespace="default"
    )
    gar_sec = k8s_objects[
        ("cls-local", f"/api/v1/namespaces/default/secrets/{gar['pull_secret_name']}")
    ]
    gar_cfg = json.loads(base64.b64decode(gar_sec["data"][".dockerconfigjson"]).decode())
    assert gar_cfg["auths"]["asia-northeast3-docker.pkg.dev"]["username"] == "_json_key"
    assert s_gar["action"] == "created"

    # 3) Provision In-Cluster OCI Registry with Pull-Through Cache mirror live onto cls-bw
    ic = crm.provision_in_cluster_registry(
        tenant_id="t1",
        owner="admin",
        name="lab-cache",
        cluster_id="cls-bw",
        namespace="gpu-platform-registry",
        engine="registry2",
        storage_class="longhorn",
        size_gib=300,
        service_type="NodePort",
        node_port=31555,
        pull_through_upstream="https://registry-1.docker.io",
        provision_k8s=True,
    )
    assert ic["provider"] == "in_cluster"
    assert ic["status"] == "Running"
    assert ic["endpoint"] == "127.0.0.1:31555"
    dep = ic["in_cluster_spec"]["manifests"]["deployment"]
    envs = {e["name"]: e["value"] for e in dep["spec"]["template"]["spec"]["containers"][0]["env"]}
    assert envs["REGISTRY_PROXY_REMOTEURL"] == "https://registry-1.docker.io"
    assert any(k[1].endswith("/deployments/gp-reg-lab-cache") for k in k8s_objects)

    # Clean decommission removes K8s Service + Deployment
    del_ic = crm.delete_registry(tenant_id="t1", registry_id=ic["id"], delete_k8s_resources=True)
    assert del_ic is not None and len(del_ic["k8s_deleted"]) == 2


def test_v428_dynamic_image_policy_scheduler_injection_mcp_and_ui(h) -> None:
    """End-to-end REST + Dynamic Image Policy + Scheduler imagePullSecrets + MCP + UI + /version == 4.28.0."""
    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, "test-secret-v428-registry-hub-32chars!", profile="local")
    client = TestClient(app)
    assert client.get("/version").json()["version"] == "4.36.0"
    assert "Universal Container Registry Hub" in client.get("/ui").text

    r_boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin", "password": "AdminPassword123!", "display_name": "Admin"},
    )
    assert r_boot.status_code in (200, 201), r_boot.text
    hdr = {"Authorization": f"Bearer {r_boot.json()['access_token']}", "Accept": "application/json"}

    ecr_img = "123456789012.dkr.ecr.ap-northeast-2.amazonaws.com/ml/trainer:v2.1"

    # Before registering AWS ECR -> scheduler MUST block disallowed image with 422 ImagePolicyViolation!
    r_blk = client.post(
        "/api/v1/scheduler/jobs",
        headers=hdr,
        json={"name": "unregistered-img-job", "gpus": 1, "image": ecr_img},
    )
    assert r_blk.status_code == 422
    assert r_blk.json()["error"]["code"] == "ImagePolicyViolation"

    # Register AWS ECR + Provision In-Cluster Registry via MCP tools!
    def _mcp(tool: str, args: dict):
        r = client.post(
            "/mcp",
            headers=hdr,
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

    reg_ecr = _mcp(
        "gpu_register_registry",
        {
            "name": "prod-ecr",
            "provider": "aws_ecr",
            "aws_account_id": "123456789012",
            "aws_region": "ap-northeast-2",
            "aws_access_key_id": "AKIAEXAMPLE123456789",
            "aws_secret_access_key": "secret-key-example",
        },
    )
    assert reg_ecr["provider"] == "aws_ecr"

    reg_ic = _mcp(
        "gpu_provision_in_cluster_registry",
        {
            "name": "edge-zot",
            "engine": "zot",
            "size_gib": 100,
            "node_port": 31560,
            "provision_k8s": False,
        },
    )
    assert reg_ic["provider"] == "in_cluster"
    assert reg_ic["endpoint"] == "127.0.0.1:31560"

    # Dynamic image policy now ALLOWS the AWS ECR image AND returns its pull secret!
    r_pol = client.post(
        "/api/v1/security/image-policy/evaluate", headers=hdr, json={"image": ecr_img}
    )
    assert r_pol.status_code == 200, r_pol.text
    pol = r_pol.json()
    assert pol["allowed"] is True
    assert pol["image_pull_secrets"] == [{"name": reg_ecr["pull_secret_name"]}]

    # Mutable :latest tag is STILL blocked even on a registered registry!
    r_lat = client.post(
        "/api/v1/scheduler/jobs",
        headers=hdr,
        json={
            "name": "latest-bad",
            "gpus": 1,
            "image": "123456789012.dkr.ecr.ap-northeast-2.amazonaws.com/ml/trainer:latest",
        },
    )
    assert r_lat.status_code == 422
    assert "MutableLatestTagForbidden" in r_lat.json()["error"]["violations"]

    # Submitting valid tagged AWS ECR image via MCP auto-attaches imagePullSecrets onto the job!
    job = _mcp(
        "gpu_submit_scheduler_job",
        {"name": "ecr-gpu-train", "gpus": 1, "image": ecr_img},
    )
    assert job["image"] == ecr_img
    assert job["image_pull_secrets"] == [{"name": reg_ecr["pull_secret_name"]}]

    # List registries via MCP confirms both AWS ECR & In-Cluster Zot appear
    rlist = _mcp("gpu_list_registries", {})
    names = {r["name"] for r in rlist["items"]}
    assert {"prod-ecr", "edge-zot"} <= names
