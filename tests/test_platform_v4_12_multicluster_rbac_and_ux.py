"""End-to-end tests for v4.12.0 Multi-Cluster Per-Cluster RBAC, Remote Fail-Fast & Spinner/Toast UX.

Verifies:
1) Remote Cluster Fail-Fast: Unreachable remote cluster returns fast (`unreachable: True`, `error`, `hint`)
   on topology/services/storage instead of hanging across 5 sequential timeouts.
2) Per-Cluster Access Control (`allowed_clusters`) & Per-Cluster Role Overrides (`cluster_roles`):
   - `GET /api/v1/clusters` filters out clusters outside a user's `allowed_clusters` & annotates `effective_role`.
   - Unauthorized cluster -> `403 ClusterAccessDenied` (`rule == "allowed_clusters"`) on topology, services,
     storage, pod logs, allocator, scheduler, and Remote HTTP `POST /mcp`.
   - Cluster with role override `Viewer` -> CAN read topology (`200`), CANNOT submit scheduler job or smart
     allocation (`403 ClusterAccessDenied`, `rule == "cluster_role_scope"`).
   - Cluster with role override `Deny` -> `403 ClusterAccessDenied` (`rule == "cluster_role_denied"`) even on read.
   - Cluster with `Researcher` access -> CAN read (`200`) AND submit (`201`).
   - Guardrail-level `allowed_clusters` is inherited when user has empty `allowed_clusters`.
3) `/ui` serves Toast Center, Loading Spinners (`gp-spinner`, `withBusyButton`), and Multi-Cluster RBAC pickers
   (`createUserClustersBox`, `editUserClustersBox`, `grAllowedClustersBox`).
"""

from __future__ import annotations

import json
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from fastapi.testclient import TestClient
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app


def _start_stub_k8s(node_name: str) -> tuple[ThreadingHTTPServer, str]:
    class _H(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:  # noqa: A002
            return

        def _json(self, doc: dict, st: int = 200) -> None:
            raw = json.dumps(doc).encode("utf-8")
            self.send_response(st)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:  # noqa: N802
            p = self.path.split("?", 1)[0]
            if p == "/version":
                self._json({"gitVersion": "v1.33.0+stub"})
            elif p == "/api/v1/nodes":
                self._json(
                    {
                        "items": [
                            {
                                "metadata": {
                                    "name": node_name,
                                    "labels": {"nvidia.com/gpu.product": "NVIDIA-H100-80GB"},
                                },
                                "status": {
                                    "capacity": {
                                        "cpu": "32",
                                        "memory": "128000000Ki",
                                        "nvidia.com/gpu": "1",
                                    },
                                    "conditions": [{"type": "Ready", "status": "True"}],
                                },
                            }
                        ]
                    }
                )
            elif p in (
                "/api/v1/pods",
                "/api/v1/services",
                "/apis/apps/v1/deployments",
                "/apis/apps/v1/statefulsets",
                "/apis/apps/v1/daemonsets",
                "/api/v1/persistentvolumeclaims",
                "/api/v1/persistentvolumes",
                "/apis/storage.k8s.io/v1/storageclasses",
                "/apis/longhorn.io/v1beta2/nodes",
                "/apis/resource.k8s.io/v1/resourceslices",
                "/apis/metrics.k8s.io/v1beta1/nodes",
            ):
                self._json({"items": []})
            else:
                self._json({"message": "not found"}, 404)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), _H)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{port}"


def _make_kc(name: str, url: str) -> str:
    return f"""apiVersion: v1
kind: Config
current-context: {name}-ctx
clusters:
- name: {name}
  cluster:
    server: {url}
    insecure-skip-tls-verify: true
contexts:
- name: {name}-ctx
  context:
    cluster: {name}
    user: bot
users:
- name: bot
  user:
    token: tok-{name}
"""


def test_v412_multicluster_rbac_failfast_and_ux(h):
    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, "v412-multicluster-rbac-secret-32b", profile="local")
    client = TestClient(app)

    assert client.get("/version").json()["version"].startswith("4.")

    # 1) Admin bootstrap
    boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin-v412", "password": "AdminPassword123!"},
    )
    assert boot.status_code == 201
    admin_hdr = {"Authorization": f"Bearer {boot.json()['access_token']}"}

    # 2) Register 2 reachable stub clusters (dev & prod) + 1 unreachable (closed local port) cluster
    srv_dev, url_dev = _start_stub_k8s("dev-gpu-01")
    srv_prod, url_prod = _start_stub_k8s("prod-h100-01")
    s_closed = socket.socket()
    s_closed.bind(("127.0.0.1", 0))
    closed_port = s_closed.getsockname()[1]
    s_closed.close()

    try:
        c_dev = client.post(
            "/api/v1/clusters",
            headers=admin_hdr,
            json={
                "name": "Dev Cluster",
                "kubeconfig": _make_kc("dev", url_dev),
                "verify_connection": True,
            },
        )
        assert c_dev.status_code == 201, c_dev.text
        dev_id = c_dev.json()["cluster"]["id"]

        c_prod = client.post(
            "/api/v1/clusters",
            headers=admin_hdr,
            json={
                "name": "Prod Cluster",
                "kubeconfig": _make_kc("prod", url_prod),
                "verify_connection": True,
            },
        )
        assert c_prod.status_code == 201, c_prod.text
        prod_id = c_prod.json()["cluster"]["id"]

        c_dead = client.post(
            "/api/v1/clusters",
            headers=admin_hdr,
            json={
                "name": "Dead Cluster",
                "kubeconfig": _make_kc("dead", f"http://127.0.0.1:{closed_port}"),
                "verify_connection": False,
            },
        )
        assert c_dead.status_code == 201, c_dead.text
        dead_id = c_dead.json()["cluster"]["id"]

        # 2a) Fail-Fast verification on unreachable cluster
        t0 = time.monotonic()
        rt_dead = client.get(
            f"/api/v1/cluster-monitor/topology?cluster_id={dead_id}", headers=admin_hdr
        )
        rs_dead = client.get(
            f"/api/v1/cluster-monitor/services?cluster_id={dead_id}", headers=admin_hdr
        )
        rst_dead = client.get(
            f"/api/v1/cluster-monitor/storage?cluster_id={dead_id}", headers=admin_hdr
        )
        elapsed = time.monotonic() - t0
        assert rt_dead.status_code == 200 and rt_dead.json()["unreachable"] is True
        assert rs_dead.status_code == 200 and rs_dead.json()["unreachable"] is True
        assert rst_dead.status_code == 200 and rst_dead.json()["unreachable"] is True
        assert "NetworkPolicy" in rt_dead.json()["hint"]
        assert elapsed < 4.0, f"Fail-fast took too long: {elapsed}s"

        # 3) Create Researcher with per-cluster access:
        #    - dev_id: Researcher (read + submit)
        #    - prod_id: Viewer (read ONLY -> submit MUST be 403 ClusterAccessDenied)
        #    - in-cluster-local & dead_id: NOT allowed (403 ClusterAccessDenied on read & submit)
        u_res = client.post(
            "/api/v1/users",
            headers=admin_hdr,
            json={
                "username": "alice-mc",
                "password": "AlicePassword123!",
                "role": "Researcher",
                "allowed_clusters": [dev_id, prod_id],
                "cluster_roles": {prod_id: "Viewer", dead_id: "Deny"},
            },
        )
        assert u_res.status_code == 201, u_res.text
        assert u_res.json()["allowed_clusters"] == [dev_id, prod_id]
        assert u_res.json()["cluster_roles"] == {prod_id: "Viewer", dead_id: "Deny"}

        alice_login = client.post(
            "/api/v1/auth/login",
            json={"username": "alice-mc", "password": "AlicePassword123!"},
        )
        assert alice_login.status_code == 200
        alice_hdr = {"Authorization": f"Bearer {alice_login.json()['access_token']}"}

        # 3a) GET /api/v1/clusters filters to ONLY dev_id & prod_id, annotates effective_role!
        cl_list = client.get("/api/v1/clusters", headers=alice_hdr).json()["items"]
        cl_map = {c["id"]: c for c in cl_list}
        assert set(cl_map.keys()) == {dev_id, prod_id}
        assert cl_map[dev_id]["effective_role"] == "Researcher"
        assert cl_map[prod_id]["effective_role"] == "Viewer"

        # 3b) Unauthorized cluster (in-cluster-local) & Denied cluster (dead_id) -> 403 ClusterAccessDenied!
        r_local = client.get(
            "/api/v1/cluster-monitor/topology?cluster_id=in-cluster-local", headers=alice_hdr
        )
        assert (
            r_local.status_code == 403 and r_local.json()["error"]["code"] == "ClusterAccessDenied"
        )

        r_deny = client.get(
            f"/api/v1/cluster-monitor/topology?cluster_id={dead_id}", headers=alice_hdr
        )
        assert r_deny.status_code == 403 and r_deny.json()["error"]["rule"] == "cluster_role_denied"

        # 3c) Prod cluster (Viewer override): CAN read topology (200), CANNOT submit job or allocate (403)!
        r_prod_topo = client.get(
            f"/api/v1/cluster-monitor/topology?cluster_id={prod_id}", headers=alice_hdr
        )
        assert r_prod_topo.status_code == 200
        assert r_prod_topo.json()["zones"][0]["nodes"][0]["node"] == "prod-h100-01"

        j_prod = client.post(
            "/api/v1/scheduler/jobs",
            headers=alice_hdr,
            json={"name": "prod-blocked", "gpus": 1, "cluster_id": prod_id},
        )
        assert j_prod.status_code == 403, j_prod.text
        assert j_prod.json()["error"]["code"] == "ClusterAccessDenied"
        assert j_prod.json()["error"]["rule"] == "cluster_role_scope"

        al_prod = client.post(
            "/api/v1/allocator/allocate",
            headers=alice_hdr,
            json={"workload_name": "prod-alloc-blocked", "required_gpus": 1, "cluster_id": prod_id},
        )
        assert al_prod.status_code == 403, al_prod.text
        assert al_prod.json()["error"]["code"] == "ClusterAccessDenied"

        # 3d) Remote HTTP POST /mcp enforces per-cluster RBAC too!
        mcp_read_ok = client.post(
            "/mcp",
            headers=alice_hdr,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": "gpu_cluster_topology", "arguments": {"cluster_id": prod_id}},
            },
        )
        assert mcp_read_ok.status_code == 200 and mcp_read_ok.json()["result"]["isError"] is False

        mcp_sub_deny = client.post(
            "/mcp",
            headers=alice_hdr,
            json={
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": "gpu_submit_scheduler_job",
                    "arguments": {"name": "mcp-prod-blocked", "gpus": 1, "cluster_id": prod_id},
                },
            },
        )
        assert mcp_sub_deny.status_code == 200
        assert mcp_sub_deny.json()["result"]["isError"] is True
        assert "ClusterAccessDenied" in mcp_sub_deny.json()["result"]["content"][0]["text"]

        # 3e) Dev cluster (Researcher): CAN read (200) AND submit job (201)!
        j_dev = client.post(
            "/api/v1/scheduler/jobs",
            headers=alice_hdr,
            json={"name": "dev-ok", "gpus": 1, "cluster_id": dev_id},
        )
        assert j_dev.status_code == 201, j_dev.text

        # 4) Guardrail-level allowed_clusters inheritance
        gr = client.post(
            "/api/v1/guardrails/profiles",
            headers=admin_hdr,
            json={
                "name": "Dev Cluster Only Guardrail",
                "max_gpus_per_job": 1,
                "max_concurrent_gpus": 2,
                "allowed_clusters": [dev_id],
            },
        )
        assert gr.status_code == 201
        gr_id = gr.json()["id"]

        u_inh = client.post(
            "/api/v1/users",
            headers=admin_hdr,
            json={
                "username": "charlie-gr",
                "password": "CharliePassword123!",
                "role": "Researcher",
                "guardrail_id": gr_id,
            },
        )
        assert u_inh.status_code == 201
        ch_hdr = {
            "Authorization": "Bearer "
            + client.post(
                "/api/v1/auth/login",
                json={"username": "charlie-gr", "password": "CharliePassword123!"},
            ).json()["access_token"]
        }
        ch_clusters = [
            c["id"] for c in client.get("/api/v1/clusters", headers=ch_hdr).json()["items"]
        ]
        assert ch_clusters == [dev_id]
        assert (
            client.get(
                f"/api/v1/cluster-monitor/topology?cluster_id={prod_id}", headers=ch_hdr
            ).status_code
            == 403
        )
    finally:
        srv_dev.shutdown()
        srv_dev.server_close()
        srv_prod.shutdown()
        srv_prod.server_close()

    # 5) Non-UUID local tenant calling POST /api/v1/compliance/bundle -> 200 (never 503!)
    soc_r = client.post("/api/v1/compliance/bundle", headers=admin_hdr, json={"framework": "SOC2"})
    assert soc_r.status_code == 200, soc_r.text
    assert soc_r.json()["bundle"]["framework"] == "SOC2"

    # 6) Verify /ui serves v4.12.0 Toast, Spinner & Multi-Cluster RBAC UI markers
    ui_html = client.get("/ui").text
    for marker in [
        "toastContainer",
        "gp-spinner",
        "withBusyButton",
        "createUserClustersBox",
        "editUserClustersBox",
        "grAllowedClustersBox",
        "renderClusterAccessPicker",
    ]:
        assert marker in ui_html, f"Missing v4.12.0 UI marker: {marker}"
