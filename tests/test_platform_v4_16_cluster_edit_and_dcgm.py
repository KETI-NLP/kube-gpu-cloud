"""v4.16.0 Cluster URL Override, In-Place PATCH Edit (preserving cluster_id & RBAC), & DCGM Enrichment tests."""

from __future__ import annotations

from fastapi.testclient import TestClient
from gpu_platform.application import cluster_registry as creg_mod
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app

_SAMPLE_KC = """
apiVersion: v1
kind: Config
current-context: edge-ctx
clusters:
- name: edge
  cluster:
    server: https://10.0.0.185:6443
    certificate-authority-data: LS0tLS1CRUdJTiBDRVJUSUZJQ0FURS0tLS0tCg==
contexts:
- name: edge-ctx
  context:
    cluster: edge
    user: edge-admin
users:
- name: edge-admin
  user:
    token: super-secret-edge-token-7777
"""


def _setup_app(h, secret: str) -> tuple[TestClient, dict[str, str]]:
    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, secret, profile="local")
    client = TestClient(app)
    boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin-v416", "password": "SuperSecretPassword123!"},
    )
    assert boot.status_code == 201
    return client, {"Authorization": f"Bearer {boot.json()['access_token']}"}


def test_cluster_server_override_and_inplace_patch_preserves_id_and_rbac(h, monkeypatch):
    client, admin_hdr = _setup_app(h, "v416-cluster-edit-secret-32bytes-01")
    assert client.get("/version").json()["version"].startswith("4.")

    seen_conns: list[dict] = []

    def _fake_probe(conn, *, timeout: float = 6.0):
        seen_conns.append(dict(conn))
        srv = str(conn.get("server") or "")
        if "203.0.113.10:16443" in srv and conn.get("insecure_skip_tls_verify"):
            return {
                "ok": True,
                "status": "Connected",
                "server": srv,
                "context": conn["context"],
                "available_contexts": conn["available_contexts"],
                "auth_mode": conn["auth_mode"],
                "k8s_version": "v1.35.5+rke2r2",
                "node_count": 2,
                "gpu_count": 4,
                "node_names": ["edge-gpu-1", "edge-gpu-2"],
                "latency_ms": 14.3,
                "checked_at": "2026-12-12T04:45:00Z",
            }
        return {
            "ok": False,
            "status": "Unreachable",
            "server": srv,
            "context": conn["context"],
            "available_contexts": conn["available_contexts"],
            "auth_mode": conn["auth_mode"],
            "error": "timed out",
            "checked_at": "2026-12-12T04:45:00Z",
        }

    monkeypatch.setattr(creg_mod, "test_kubeconfig_connection", _fake_probe)

    # 1) Pre-save /test with server_override + insecure_skip_tls_verify
    t_ov = client.post(
        "/api/v1/clusters/test",
        headers=admin_hdr,
        json={
            "kubeconfig": _SAMPLE_KC,
            "server_override": "https://203.0.113.10:16443",
            "insecure_skip_tls_verify": True,
        },
    )
    assert t_ov.status_code == 200
    assert t_ov.json()["ok"] is True
    assert t_ov.json()["server"] == "https://203.0.113.10:16443"

    # 2) Register initially with private IP (Unreachable)
    reg = client.post(
        "/api/v1/clusters",
        headers=admin_hdr,
        json={"name": "storage-edge", "kubeconfig": _SAMPLE_KC, "verify_connection": True},
    )
    assert reg.status_code == 201
    cid = reg.json()["cluster"]["id"]
    assert reg.json()["cluster"]["status"] == "Unreachable"
    assert reg.json()["cluster"]["server"] == "https://10.0.0.185:6443"

    # Bind a Researcher user's RBAC specifically to this cluster_id
    u_r = client.post(
        "/api/v1/users",
        headers=admin_hdr,
        json={
            "username": "edge_user",
            "password": "EdgeUserPass123!",
            "role": "Researcher",
            "allowed_clusters": [cid],
            "cluster_roles": {cid: "Researcher"},
        },
    )
    assert u_r.status_code == 201
    u_tok = client.post(
        "/api/v1/auth/login",
        json={"username": "edge_user", "password": "EdgeUserPass123!"},
    ).json()["access_token"]
    u_hdr = {"Authorization": f"Bearer {u_tok}"}

    # Non-admin cannot PATCH cluster (403)
    assert (
        client.patch(
            f"/api/v1/clusters/{cid}",
            headers=u_hdr,
            json={"server": "https://203.0.113.10:16443"},
        ).status_code
        == 403
    )

    # Invalid URL rejected cleanly (422)
    assert (
        client.patch(
            f"/api/v1/clusters/{cid}",
            headers=admin_hdr,
            json={"server": "ftp://invalid-scheme"},
        ).status_code
        == 422
    )

    # 3) Admin edits server URL + enables Skip TLS Verify in-place via PATCH
    upd = client.patch(
        f"/api/v1/clusters/{cid}",
        headers=admin_hdr,
        json={
            "name": "storage-edge-nat",
            "description": "Port-forwarded via main router",
            "server": "https://203.0.113.10:16443/",
            "insecure_skip_tls_verify": True,
            "verify_connection": True,
        },
    )
    assert upd.status_code == 200
    body = upd.json()
    assert body["cluster"]["id"] == cid  # cluster_id preserved!
    assert body["cluster"]["name"] == "storage-edge-nat"
    assert body["cluster"]["server"] == "https://203.0.113.10:16443"
    assert body["cluster"]["insecure_skip_tls_verify"] is True
    assert body["cluster"]["status"] == "Connected"
    assert body["cluster"]["gpu_count"] == 4
    assert "super-secret-edge-token-7777" not in upd.text
    assert "encrypted_credentials" not in upd.text

    # 4) Researcher's existing RBAC mapping still seamlessly sees the updated cluster!
    u_list = client.get("/api/v1/clusters", headers=u_hdr).json()["items"]
    assert len(u_list) == 1
    assert u_list[0]["id"] == cid
    assert u_list[0]["status"] == "Connected"
    assert u_list[0]["server"] == "https://203.0.113.10:16443"


def test_v416_ui_cluster_edit_and_url_override_markers(h):
    client, _ = _setup_app(h, "v416-ui-markers-secret-32bytes-02")
    html = client.get("/ui").text
    for marker in (
        'id="clusterServerOverrideInput"',
        'id="clusterInsecureTlsChk"',
        'id="editClusterModal"',
        'id="editClusterName"',
        'id="editClusterServer"',
        'id="editClusterInsecureTls"',
        'id="editClusterDefault"',
        'id="editClusterKubeconfig"',
        'id="saveEditClusterBtn"',
        "data-edit-cluster",
        "openEditClusterModal",
    ):
        assert marker in html, f"Missing v4.16.0 UI marker: {marker}"
