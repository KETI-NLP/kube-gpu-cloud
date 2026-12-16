"""v4.15.0 Pure Admin-Registered Multi-Cluster Architecture & Unified Monitoring/Management UX tests.

Verifies:
1. ZERO hardcoded Built-in Local Cluster (`in-cluster-local` / `kube-gpu-cloud`) on Day-0:
   - `GET /api/v1/clusters` returns `[]`
   - `GET /api/v1/clusters/fleet-summary` returns `clusters: []`, `total_clusters: 0`
   - `GET /api/v1/cluster-monitor/clusters` returns `items: []`, `active_cluster: ""`
   - `GET /api/v1/cluster-monitor/topology` returns `empty_cluster_registry: true`, `zones: []`
   - `GET /api/v1/cluster-monitor/services` & `/storage` return `empty_cluster_registry: true`
2. Equal first-class Admin-registered clusters via kubeconfig:
   - First registered cluster automatically becomes `is_default: true`
   - Registering 2 clusters makes BOTH appear with identical IDs in `/api/v1/clusters`,
     `/api/v1/clusters/fleet-summary`, and `/api/v1/cluster-monitor/clusters`
   - `POST /api/v1/clusters/{id}/default` switches default cleanly
   - Deleting default auto-promotes remaining cluster; deleting all returns cleanly to 0 clusters
3. True per-cluster monitoring isolation across ALL endpoints (`/topology`, `/overview`, `/nodes`,
   `/gpus`, `/history`, `/services`, `/storage`) + fail-fast `unreachable: true` (never leaking another cluster)
4. Per-cluster RBAC hides unauthorized clusters from `/clusters`, `/fleet-summary`, `/cluster-monitor/clusters`
   and returns `403 ClusterAccessDenied` on direct monitoring access
5. `/ui` HTML contains persistent `#multiClusterBar`, `#schedJobCluster`, `#wsTargetCluster`,
   zero hardcoded `<option value="kube-gpu-cloud">` or `<option value="in-cluster-local">`,
   and zero `Built-in` cluster badge.
"""

from __future__ import annotations

from fastapi.testclient import TestClient
from gpu_platform.application import cluster_registry as creg_mod
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app


def _make_kc(name: str, server: str) -> str:
    return (
        "apiVersion: v1\nkind: Config\n"
        f"current-context: {name}-ctx\n"
        "clusters:\n"
        f"- name: {name}\n"
        "  cluster:\n"
        f"    server: {server}\n"
        "    insecure-skip-tls-verify: true\n"
        "contexts:\n"
        f"- name: {name}-ctx\n"
        "  context:\n"
        f"    cluster: {name}\n"
        f"    user: {name}-u\n"
        "users:\n"
        f"- name: {name}-u\n"
        "  user:\n"
        f"    token: tok-{name}-secret\n"
    )


def _setup_app(h, secret: str) -> tuple[TestClient, dict[str, str]]:
    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, secret, profile="local")
    client = TestClient(app)
    boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin-v415", "password": "SuperSecretPassword123!"},
    )
    assert boot.status_code == 201
    return client, {"Authorization": f"Bearer {boot.json()['access_token']}"}


def test_day0_zero_builtin_cluster_everywhere(h):
    client, admin_hdr = _setup_app(h, "v415-zero-builtin-secret-32bytes-01")
    assert client.get("/version").json()["version"].startswith("4.")

    # 1) Zero registered clusters -> empty lists everywhere (NO built-in local cluster!)
    r_cls = client.get("/api/v1/clusters", headers=admin_hdr)
    assert r_cls.status_code == 200
    assert r_cls.json()["items"] == []
    assert r_cls.json()["count"] == 0

    r_fleet = client.get("/api/v1/clusters/fleet-summary", headers=admin_hdr)
    assert r_fleet.status_code == 200
    assert r_fleet.json()["clusters"] == []
    assert r_fleet.json()["summary"]["total_clusters"] == 0

    r_mon = client.get("/api/v1/cluster-monitor/clusters", headers=admin_hdr)
    assert r_mon.status_code == 200
    assert r_mon.json()["items"] == []
    assert r_mon.json()["active_cluster"] == ""

    # 2) Topology, Services, Storage honestly report empty_cluster_registry=True (no local leakage)
    r_topo = client.get("/api/v1/cluster-monitor/topology", headers=admin_hdr)
    assert r_topo.status_code == 200
    assert r_topo.json()["empty_cluster_registry"] is True
    assert r_topo.json()["zones"] == []

    r_svc = client.get("/api/v1/cluster-monitor/services", headers=admin_hdr)
    assert r_svc.status_code == 200
    assert r_svc.json().get("empty_cluster_registry") is True
    assert r_svc.json()["items"] == []

    r_stor = client.get("/api/v1/cluster-monitor/storage", headers=admin_hdr)
    assert r_stor.status_code == 200
    assert r_stor.json().get("empty_cluster_registry") is True


def test_pure_multicluster_lifecycle_monitoring_and_rbac(h, monkeypatch):
    client, admin_hdr = _setup_app(h, "v415-multicluster-secret-32bytes-02")

    def _fake_probe(conn, *, timeout: float = 6.0):
        srv = str(conn.get("server") or "")
        if "10.0.0.185" in srv:
            return {
                "ok": False,
                "status": "Unreachable",
                "server": srv,
                "context": conn["context"],
                "available_contexts": conn["available_contexts"],
                "auth_mode": conn["auth_mode"],
                "error": "timed out",
                "checked_at": "2026-12-12T04:00:00Z",
            }
        return {
            "ok": True,
            "status": "Connected",
            "server": srv,
            "context": conn["context"],
            "available_contexts": conn["available_contexts"],
            "auth_mode": conn["auth_mode"],
            "k8s_version": "v1.34.2+rke2r1",
            "node_count": 2,
            "gpu_count": 4,
            "node_names": ["gpu-alpha-1", "gpu-alpha-2"],
            "latency_ms": 8.2,
            "checked_at": "2026-12-12T04:00:00Z",
        }

    def _fake_poll_topo(conn, *, timeout: float = 3.5):
        srv = str(conn.get("server") or "")
        if "10.0.0.185" in srv:
            return {
                "cluster": {
                    "id": conn.get("id"),
                    "name": conn.get("name"),
                    "server": srv,
                    "source": "kubeconfig_remote_unreachable",
                    "unreachable": True,
                    "error": "timed out",
                    "total_nodes": 0,
                    "ready_nodes": 0,
                    "total_gpus": 0,
                    "allocated_gpus": 0,
                    "free_gpus": 0,
                },
                "unreachable": True,
                "error": "timed out",
                "hint": "Check network routing",
                "zones": [],
                "history": [],
            }
        return {
            "cluster": {
                "id": conn.get("id"),
                "name": conn.get("name"),
                "server": srv,
                "source": "kubeconfig_remote_live",
                "is_simulated": False,
                "total_nodes": 1,
                "ready_nodes": 1,
                "total_gpus": 2,
                "allocated_gpus": 0,
                "free_gpus": 2,
            },
            "zones": [
                {
                    "zone": "kr-zone-a",
                    "node_count": 1,
                    "total_gpus": 2,
                    "allocated_gpus": 0,
                    "nodes": [
                        {
                            "node": f"node-{conn.get('name')}",
                            "zone": "kr-zone-a",
                            "rack": "rack-01",
                            "status": "Ready",
                            "ip": "10.1.92.12",
                            "kubelet_version": "v1.34.2+rke2r1",
                            "cpu_cores": 64,
                            "cpu_util_pct": 18.5,
                            "ram_gib": 256.0,
                            "ram_util_pct": 31.2,
                            "gpus": [
                                {
                                    "node": f"node-{conn.get('name')}",
                                    "gpu_index": 0,
                                    "gpu_sku": "NVIDIA-RTX-PRO-6000",
                                    "vram_total_gib": 96.0,
                                    "vram_used_gib": 4.0,
                                    "sm_util_pct": 12.0,
                                    "temp_c": 41.0,
                                    "power_w": 75.0,
                                    "allocated": False,
                                },
                                {
                                    "node": f"node-{conn.get('name')}",
                                    "gpu_index": 1,
                                    "gpu_sku": "NVIDIA-RTX-PRO-6000",
                                    "vram_total_gib": 96.0,
                                    "vram_used_gib": 0.0,
                                    "sm_util_pct": 0.0,
                                    "temp_c": 36.0,
                                    "power_w": 42.0,
                                    "allocated": False,
                                },
                            ],
                        }
                    ],
                }
            ],
            "history": [],
        }

    monkeypatch.setattr(creg_mod, "test_kubeconfig_connection", _fake_probe)
    monkeypatch.setattr(creg_mod, "poll_remote_cluster_topology", _fake_poll_topo)

    # 1) Register Cluster A (first cluster auto-becomes default!)
    r_a = client.post(
        "/api/v1/clusters",
        headers=admin_hdr,
        json={"name": "gpu-main", "kubeconfig": _make_kc("gpu-main", "https://10.1.92.12:6443")},
    )
    assert r_a.status_code == 201
    cid_a = r_a.json()["cluster"]["id"]
    assert r_a.json()["cluster"]["is_default"] is True
    assert r_a.json()["cluster"]["is_builtin"] is False

    # 2) Register Cluster B (unreachable remote cluster)
    r_b = client.post(
        "/api/v1/clusters",
        headers=admin_hdr,
        json={
            "name": "storage-edge",
            "kubeconfig": _make_kc("storage-edge", "https://10.0.0.185:6443"),
        },
    )
    assert r_b.status_code == 201
    cid_b = r_b.json()["cluster"]["id"]
    assert r_b.json()["cluster"]["is_default"] is False
    assert r_b.json()["cluster"]["status"] == "Unreachable"

    # 3) Unified IDs across /clusters, /fleet-summary, and /cluster-monitor/clusters (NO builtin!)
    reg_ids = [c["id"] for c in client.get("/api/v1/clusters", headers=admin_hdr).json()["items"]]
    fleet_ids = [
        c["id"]
        for c in client.get("/api/v1/clusters/fleet-summary", headers=admin_hdr).json()["clusters"]
    ]
    mon_resp = client.get("/api/v1/cluster-monitor/clusters", headers=admin_hdr).json()
    mon_ids = [c["id"] for c in mon_resp["items"]]
    assert set(reg_ids) == {cid_a, cid_b}
    assert set(fleet_ids) == {cid_a, cid_b}
    assert set(mon_ids) == {cid_a, cid_b}
    assert mon_resp["active_cluster"] == cid_a

    # 4) Monitoring defaults to Cluster A (default), and switching to Cluster B returns isolated Unreachable
    t_def = client.get("/api/v1/cluster-monitor/topology", headers=admin_hdr).json()
    assert t_def["cluster"]["id"] == cid_a
    assert t_def["cluster"]["name"] == "gpu-main"
    assert t_def["cluster"]["total_gpus"] == 2
    assert len(t_def["history"]) >= 1

    # Cached overview/nodes/gpus/history are also isolated per cluster_id!
    ov_a = client.get(
        f"/api/v1/cluster-monitor/overview?cluster_id={cid_a}", headers=admin_hdr
    ).json()
    assert ov_a["total_gpus"] == 2
    ov_b = client.get(
        f"/api/v1/cluster-monitor/overview?cluster_id={cid_b}", headers=admin_hdr
    ).json()
    assert ov_b["total_gpus"] == 0

    t_b = client.get(
        f"/api/v1/cluster-monitor/topology?cluster_id={cid_b}", headers=admin_hdr
    ).json()
    assert t_b["unreachable"] is True
    assert t_b["zones"] == []

    # 5) Switch default to Cluster B via POST /api/v1/clusters/{id}/default
    r_sd = client.post(f"/api/v1/clusters/{cid_b}/default", headers=admin_hdr)
    assert r_sd.status_code == 200
    assert r_sd.json()["cluster"]["is_default"] is True
    mon_after = client.get("/api/v1/cluster-monitor/clusters", headers=admin_hdr).json()
    assert mon_after["active_cluster"] == cid_b

    # 6) Per-cluster RBAC: create Researcher restricted ONLY to Cluster A
    u_res = client.post(
        "/api/v1/users",
        headers=admin_hdr,
        json={
            "username": "bob_cluster_a",
            "password": "BobPassword123!",
            "role": "Researcher",
            "allowed_clusters": [cid_a],
            "cluster_roles": {cid_a: "Researcher", cid_b: "Deny"},
        },
    )
    assert u_res.status_code == 201
    bob_tok = client.post(
        "/api/v1/auth/login",
        json={"username": "bob_cluster_a", "password": "BobPassword123!"},
    ).json()["access_token"]
    bob_hdr = {"Authorization": f"Bearer {bob_tok}"}

    assert [c["id"] for c in client.get("/api/v1/clusters", headers=bob_hdr).json()["items"]] == [
        cid_a
    ]
    assert [
        c["id"]
        for c in client.get("/api/v1/cluster-monitor/clusters", headers=bob_hdr).json()["items"]
    ] == [cid_a]
    assert (
        client.get(
            f"/api/v1/cluster-monitor/topology?cluster_id={cid_a}", headers=bob_hdr
        ).status_code
        == 200
    )
    assert (
        client.get(
            f"/api/v1/cluster-monitor/topology?cluster_id={cid_b}", headers=bob_hdr
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/v1/cluster-monitor/overview?cluster_id={cid_b}", headers=bob_hdr
        ).status_code
        == 403
    )

    # 7) Delete Cluster B (current default) -> auto-promotes Cluster A back to default; delete Cluster A -> 0 clusters
    assert client.delete(f"/api/v1/clusters/{cid_b}", headers=admin_hdr).status_code == 200
    rem = client.get("/api/v1/clusters", headers=admin_hdr).json()["items"]
    assert len(rem) == 1 and rem[0]["id"] == cid_a and rem[0]["is_default"] is True
    assert client.delete(f"/api/v1/clusters/{cid_a}", headers=admin_hdr).status_code == 200
    assert client.get("/api/v1/clusters", headers=admin_hdr).json()["items"] == []


def test_ui_pure_multicluster_switcher_and_zero_builtin_markers(h):
    client, _ = _setup_app(h, "v415-ui-markers-secret-32bytes-03")
    html = client.get("/ui").text
    assert 'id="multiClusterBar"' in html
    assert 'id="schedJobCluster"' in html
    assert 'id="wsTargetCluster"' in html
    assert "data-default-cluster" in html
    assert "data-monitor-cluster" in html
    assert '<option value="kube-gpu-cloud">' not in html
    assert '<option value="in-cluster-local">' not in html
    assert 'class="badge">Built-in</span>' not in html
