"""End-to-end & unit tests for v4.8.0:
1) Zero-dependency kubeconfig YAML/JSON parser & encrypted Cluster Registry (`/api/v1/clusters/*`),
   guaranteeing zero credential/key leakage in API responses.
2) Non-admin user self-service personal API key minting with strict anti-privilege-escalation
   (`403 PrivilegeEscalationDenied` when requesting `*` or `ops:admin`, own-key-only visibility/revocation).
3) Server-native Remote Streamable HTTP MCP (`GET /mcp/info`, `POST /mcp` JSON-RPC 2.0:
   `401` without Bearer auth, `initialize` with workflow `instructions`, `tools/list`,
   `tools/call` for `gpu_list_clusters` / `gpu_smart_match_gpu` / `gpu_cluster_storage`, `resources/read`).
4) `/ui` v4.8.0 markers (`page-clusters`, `kubeconfigInput`, `testKubeconfigBtn`, `registerClusterBtn`,
   `page-connect`, `createMcpKeyBtn`, `mcpConfigCode`, `downloadMcpConfigBtn`, `testLiveMcpBtn`).
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from gpu_platform.application import cluster_registry as creg_mod
from gpu_platform.application.cluster_registry import (
    BUILTIN_CLUSTER_ID,
    extract_kubeconfig_connection,
)
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app

_SAMPLE_KUBECONFIG_YAML = """
apiVersion: v1
kind: Config
current-context: prod-h100-ctx
clusters:
- name: prod-h100
  cluster:
    server: https://10.99.0.10:6443
    certificate-authority-data: LS0tLS1CRUdJTiBDRVJUSUZJQ0FURS0tLS0tCg==
contexts:
- name: prod-h100-ctx
  context:
    cluster: prod-h100
    user: admin-user
    namespace: gpu-workloads
users:
- name: admin-user
  user:
    token: super-secret-k8s-bearer-token-9999
"""


def _setup_app(h, secret: str) -> tuple[TestClient, dict[str, str]]:
    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, secret, profile="local")
    client = TestClient(app)
    boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin-v48", "password": "SuperSecretPassword123!"},
    )
    assert boot.status_code == 201
    return client, {"Authorization": f"Bearer {boot.json()['access_token']}"}


def test_kubeconfig_parser_extracts_server_context_and_auth():
    conn = extract_kubeconfig_connection(_SAMPLE_KUBECONFIG_YAML)
    assert conn["server"] == "https://10.99.0.10:6443"
    assert conn["context"] == "prod-h100-ctx"
    assert conn["default_namespace"] == "gpu-workloads"
    assert conn["auth_mode"] == "bearer-token"
    assert conn["token"] == "super-secret-k8s-bearer-token-9999"
    assert "prod-h100-ctx" in conn["available_contexts"]

    # Also verify Rancher / Go YAML multi-line backslash-continued quoted base64 values
    rancher_yaml = (
        'apiVersion: v1\nkind: Config\ncurrent-context: "local"\nclusters:\n'
        '- name: "local"\n  cluster:\n    server: "https://10.1.92.12:6443"\n'
        '    certificate-authority-data: "LS0tLS1CRUdJTi\\\n'
        '      BDRVJUSUZJQ0FURS0tLS0tCg=="\n'
        'contexts:\n- name: "local"\n  context:\n    cluster: "local"\n    user: "u1"\n'
        'users:\n- name: "u1"\n  user:\n    token: "tok-123"\n'
    )
    rconn = extract_kubeconfig_connection(rancher_yaml)
    assert rconn["ca_data"] == "LS0tLS1CRUdJTiBDRVJUSUZJQ0FURS0tLS0tCg=="
    assert rconn["token"] == "tok-123"

    with pytest.raises(ValueError):
        extract_kubeconfig_connection("apiVersion: v1\nkind: Config\nclusters: []")


def test_cluster_registry_kubeconfig_test_register_list_delete_no_secret_leak(h, monkeypatch):
    client, admin_hdr = _setup_app(h, "v48-clusters-secret-32bytes-0001")
    assert client.get("/version").json()["version"].startswith("4.")

    def _fake_probe(conn, *, timeout: float = 6.0):
        return {
            "ok": True,
            "status": "Connected",
            "server": conn["server"],
            "context": conn["context"],
            "available_contexts": conn["available_contexts"],
            "auth_mode": conn["auth_mode"],
            "k8s_version": "v1.34.2+rke2r1",
            "node_count": 4,
            "gpu_count": 16,
            "node_names": ["gpu-01", "gpu-02", "gpu-03", "gpu-04"],
            "latency_ms": 12.4,
            "checked_at": "2026-12-11T04:00:00Z",
        }

    monkeypatch.setattr(creg_mod, "test_kubeconfig_connection", _fake_probe)

    # 1) Pre-save connectivity test
    t_res = client.post(
        "/api/v1/clusters/test",
        headers=admin_hdr,
        json={"kubeconfig": _SAMPLE_KUBECONFIG_YAML},
    )
    assert t_res.status_code == 200
    assert t_res.json()["ok"] is True
    assert t_res.json()["gpu_count"] == 16

    # 2) Register cluster via kubeconfig
    reg = client.post(
        "/api/v1/clusters",
        headers=admin_hdr,
        json={
            "name": "Seoul H100 Prod",
            "kubeconfig": _SAMPLE_KUBECONFIG_YAML,
            "description": "Main training cluster",
            "set_default": True,
        },
    )
    assert reg.status_code == 201
    reg_body = reg.json()
    cid = reg_body["cluster"]["id"]
    assert reg_body["cluster"]["name"] == "Seoul H100 Prod"
    assert reg_body["cluster"]["gpu_count"] == 16
    # Secret must NEVER leak in API response
    assert "super-secret-k8s-bearer-token-9999" not in reg.text
    assert "encrypted_credentials" not in reg.text

    # 3) Appears in /api/v1/clusters AND /api/v1/cluster-monitor/clusters (v4.15.0: zero hardcoded built-in cluster!)
    lst = client.get("/api/v1/clusters", headers=admin_hdr).json()["items"]
    assert all(not c.get("is_builtin") for c in lst)
    assert all(c["id"] != BUILTIN_CLUSTER_ID for c in lst)
    assert any(c["id"] == cid and c["is_default"] is True for c in lst)
    mon_cls = client.get("/api/v1/cluster-monitor/clusters", headers=admin_hdr).json()["items"]
    assert any(c["id"] == cid and c["role"] == "Kubeconfig" for c in mon_cls)

    # 4) Every registered cluster can be deleted cleanly (no synthetic undeletable built-in)
    assert (
        client.delete(f"/api/v1/clusters/{BUILTIN_CLUSTER_ID}", headers=admin_hdr).status_code
        == 404
    )
    assert client.delete(f"/api/v1/clusters/{cid}", headers=admin_hdr).status_code == 200


def test_self_service_user_api_keys_with_anti_privilege_escalation(h):
    client, admin_hdr = _setup_app(h, "v48-selfservice-keys-32bytes-002")

    # Admin creates a normal Researcher user
    u = client.post(
        "/api/v1/users",
        headers=admin_hdr,
        json={
            "username": "alice_res",
            "password": "AlicePassword123!",
            "role": "Researcher",
            "team_id": "nlp-core",
        },
    )
    assert u.status_code == 201

    # Researcher logs in
    login = client.post(
        "/api/v1/auth/login",
        json={"username": "alice_res", "password": "AlicePassword123!"},
    )
    assert login.status_code == 200
    alice_hdr = {"Authorization": f"Bearer {login.json()['access_token']}"}

    # Researcher CAN self-issue a personal AI Agent API key within their own role scopes
    ok_key = client.post(
        "/api/v1/api-keys",
        headers=alice_hdr,
        json={"name": "alice-cursor-mcp", "scopes": ["monitoring:read", "inference:only"]},
    )
    assert ok_key.status_code == 201
    alice_key_secret = ok_key.json()["api_key"]
    alice_key_id = ok_key.json()["id"]
    assert alice_key_secret.startswith("gp_sk_")

    # Researcher CANNOT escalate to ops:admin or * (403 PrivilegeEscalationDenied)
    esc = client.post(
        "/api/v1/api-keys",
        headers=alice_hdr,
        json={"name": "evil-admin-key", "scopes": ["ops:admin"]},
    )
    assert esc.status_code == 403
    assert esc.json()["error"]["code"] == "PrivilegeEscalationDenied"

    esc_star = client.post(
        "/api/v1/api-keys",
        headers=alice_hdr,
        json={"name": "evil-star-key", "scopes": ["*"]},
    )
    assert esc_star.status_code == 403

    # Researcher's machine API key CANNOT mint another key (preserves v4.0.1 security boundary)
    sub_mint = client.post(
        "/api/v1/api-keys",
        headers={"Authorization": f"Bearer {alice_key_secret}"},
        json={"name": "sub-key", "scopes": ["monitoring:read"]},
    )
    assert sub_mint.status_code == 403

    # Researcher sees and can revoke their own key
    my_keys = client.get("/api/v1/api-keys", headers=alice_hdr).json()["items"]
    assert any(k["id"] == alice_key_id for k in my_keys)
    assert (
        client.post(f"/api/v1/api-keys/{alice_key_id}/revoke", headers=alice_hdr).status_code == 200
    )


def test_remote_streamable_http_mcp_endpoint_and_ui_markers(h):
    client, admin_hdr = _setup_app(h, "v48-remote-mcp-32bytes-000000003")

    # 1) Public discovery /mcp/info
    info = client.get("/mcp/info")
    assert info.status_code == 200
    ib = info.json()
    assert ib["name"] == "kube-gpu-cloud-mcp"
    assert ib["version"].startswith("4.")
    assert ib["tool_count"] >= 30
    assert "streamable-http" in ib["transports"]

    # 2) Unauthenticated POST /mcp returns 401
    unauth = client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert unauth.status_code == 401

    # 3) Authenticated initialize + tools/list + tools/call + resources/read
    init_r = client.post(
        "/mcp",
        headers=admin_hdr,
        json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
    )
    assert init_r.status_code == 200
    init_res = init_r.json()["result"]
    assert init_res["serverInfo"]["version"].startswith("4.")
    assert "gpu_list_clusters" in init_res["instructions"]

    tl = client.post(
        "/mcp",
        headers=admin_hdr,
        json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    )
    assert tl.status_code == 200
    tool_names = {t["name"] for t in tl.json()["result"]["tools"]}
    for required in (
        "gpu_list_clusters",
        "gpu_cluster_topology",
        "gpu_cluster_services",
        "gpu_cluster_storage",
        "gpu_get_pod_logs",
        "gpu_smart_match_gpu",
        "gpu_smart_allocate_gpu",
        "gpu_release_gpu_allocation",
        "gpu_submit_scheduler_job",
    ):
        assert required in tool_names

    # Call gpu_list_clusters over Remote HTTP MCP
    call_r = client.post(
        "/mcp",
        headers=admin_hdr,
        json={
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "gpu_list_clusters", "arguments": {}},
        },
    )
    assert call_r.status_code == 200
    c_res = call_r.json()["result"]
    assert c_res["isError"] is False
    assert '"items"' in c_res["content"][0]["text"]
    assert BUILTIN_CLUSTER_ID not in c_res["content"][0]["text"]

    # Read MCP resource gpu://workflow-guide
    res_r = client.post(
        "/mcp",
        headers=admin_hdr,
        json={
            "jsonrpc": "2.0",
            "id": 4,
            "method": "resources/read",
            "params": {"uri": "gpu://workflow-guide"},
        },
    )
    assert res_r.status_code == 200
    assert "gpu_smart_allocate_gpu" in res_r.json()["result"]["contents"][0]["text"]

    # 4) Verify /ui v4.8.0 markers
    ui = client.get("/ui").text
    for marker in [
        "page-clusters",
        "kubeconfigRegisterPanel",
        "kubeconfigFileInput",
        "kubeconfigInput",
        "testKubeconfigBtn",
        "registerClusterBtn",
        "clustersTableBody",
        "page-connect",
        "mcpKeySection",
        "createMcpKeyBtn",
        "mcpRemoteUrlText",
        "mcpClientTabs",
        "mcpConfigCode",
        "downloadMcpConfigBtn",
        "testLiveMcpBtn",
        "mcpToolsTableBody",
    ]:
        assert marker in ui, f"Missing v4.8.0 UI marker: {marker}"
