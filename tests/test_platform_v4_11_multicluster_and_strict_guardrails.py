"""End-to-end tests for v4.11.0 Multi-Cluster Remote Kubeconfig Polling & Strict Guardrails.

Verifies:
1) True Multi-Cluster Remote Kubeconfig Polling (`?cluster_id=<id>`) via real HTTP transport:
   - `GET /api/v1/cluster-monitor/topology?cluster_id=<id>` returns `source == "kubeconfig_remote_live"`
   - `GET /api/v1/cluster-monitor/services?cluster_id=<id>` returns remote Deployments/Pods
   - `GET /api/v1/cluster-monitor/storage?cluster_id=<id>` returns remote PVCs/PVs
   - `GET /api/v1/cluster-monitor/pods/{ns}/{pod}/logs?cluster_id=<id>` returns remote pod logs
   - Remote HTTP `POST /mcp` forwards `cluster_id` for `gpu_cluster_topology`, `gpu_cluster_services`,
     `gpu_cluster_storage`, and `gpu_get_pod_logs`.
2) `max_concurrent_gpus` strict enforcement across Scheduler + Smart GPU Allocator:
   - Blocks 3rd concurrent 1-GPU job when `max_concurrent_gpus=2` (`403 GuardrailViolation`,
     `rule == "max_concurrent_gpus"`).
   - Cross-checks active scheduler jobs inside `POST /api/v1/allocator/allocate` too.
3) `personal_budget_microcredits` strict enforcement + automatic spend recording:
   - Tracks monthly spend automatically on job submission / allocation.
   - Blocks over-budget requests (`402 BudgetCapExceeded`, `rule == "personal_monthly_budget"`).
   - Blocks exhausted-budget bypass attempts even when `estimated_microcredits=0`.
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from fastapi.testclient import TestClient
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app


def _start_stub_remote_k8s_server() -> tuple[ThreadingHTTPServer, str]:
    """Start a real local HTTP server speaking Kubernetes API JSON for remote kubeconfig tests."""

    class _Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args) -> None:  # noqa: A002
            return

        def _send_json(self, payload: dict, status: int = 200) -> None:
            raw = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self) -> None:  # noqa: N802
            path = self.path.split("?", 1)[0]
            if path == "/version":
                self._send_json({"gitVersion": "v1.32.4+remote-k3s"})
            elif path == "/api/v1/nodes":
                self._send_json(
                    {
                        "items": [
                            {
                                "metadata": {
                                    "name": "remote-h100-01",
                                    "labels": {
                                        "kubernetes.io/arch": "amd64",
                                        "nvidia.com/gpu.product": "NVIDIA-H100-80GB-HBM3",
                                        "nvidia.com/gpu.memory": "81920",
                                        "topology.kubernetes.io/zone": "remote-az-1",
                                    },
                                },
                                "status": {
                                    "addresses": [{"type": "InternalIP", "address": "10.99.0.11"}],
                                    "capacity": {
                                        "cpu": "64",
                                        "memory": "524288000Ki",
                                        "nvidia.com/gpu": "2",
                                    },
                                    "allocatable": {
                                        "cpu": "62",
                                        "memory": "512000000Ki",
                                        "nvidia.com/gpu": "2",
                                    },
                                    "conditions": [{"type": "Ready", "status": "True"}],
                                    "nodeInfo": {
                                        "kubeletVersion": "v1.32.4+remote-k3s",
                                        "osImage": "Ubuntu 24.04",
                                    },
                                },
                            }
                        ]
                    }
                )
            elif path == "/api/v1/pods":
                self._send_json(
                    {
                        "items": [
                            {
                                "metadata": {
                                    "name": "train-0",
                                    "namespace": "ml-workloads",
                                    "labels": {"app": "llm-trainer"},
                                },
                                "spec": {
                                    "nodeName": "remote-h100-01",
                                    "containers": [
                                        {
                                            "name": "trainer",
                                            "image": "nvcr.io/nvidia/pytorch:25.01",
                                            "resources": {"limits": {"nvidia.com/gpu": "1"}},
                                        }
                                    ],
                                },
                                "status": {"phase": "Running"},
                            }
                        ]
                    }
                )
            elif path == "/api/v1/services":
                self._send_json(
                    {
                        "items": [
                            {
                                "metadata": {
                                    "name": "prometheus-remote",
                                    "namespace": "monitoring",
                                },
                                "spec": {
                                    "type": "ClusterIP",
                                    "clusterIP": "10.96.0.55",
                                    "ports": [{"port": 9090, "targetPort": 9090}],
                                },
                            }
                        ]
                    }
                )
            elif path == "/apis/apps/v1/deployments":
                self._send_json(
                    {
                        "items": [
                            {
                                "metadata": {"name": "vllm-gateway", "namespace": "ml-workloads"},
                                "spec": {"replicas": 1},
                                "status": {"readyReplicas": 1, "availableReplicas": 1},
                            }
                        ]
                    }
                )
            elif path in ("/apis/apps/v1/statefulsets", "/apis/apps/v1/daemonsets"):
                self._send_json({"items": []})
            elif path == "/api/v1/persistentvolumeclaims":
                self._send_json(
                    {
                        "items": [
                            {
                                "metadata": {
                                    "name": "checkpoints-pvc",
                                    "namespace": "ml-workloads",
                                },
                                "spec": {
                                    "storageClassName": "longhorn-fast",
                                    "resources": {"requests": {"storage": "500Gi"}},
                                    "volumeName": "pv-ckpt-01",
                                },
                                "status": {"phase": "Bound", "capacity": {"storage": "500Gi"}},
                            }
                        ]
                    }
                )
            elif path == "/api/v1/persistentvolumes":
                self._send_json(
                    {
                        "items": [
                            {
                                "metadata": {"name": "pv-ckpt-01"},
                                "spec": {
                                    "storageClassName": "longhorn-fast",
                                    "capacity": {"storage": "500Gi"},
                                    "claimRef": {
                                        "namespace": "ml-workloads",
                                        "name": "checkpoints-pvc",
                                    },
                                },
                                "status": {"phase": "Bound"},
                            }
                        ]
                    }
                )
            elif path == "/api/v1/namespaces/ml-workloads/pods/train-0/log":
                raw = b"step=100 loss=0.412 gpu_util=98%\nstep=200 loss=0.301 gpu_util=99%\n"
                self.send_response(200)
                self.send_header("Content-Type", "text/plain")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
            else:
                self._send_json({"message": "not found"}, status=404)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    return srv, f"http://127.0.0.1:{port}"


def test_v411_multicluster_remote_polling_and_strict_guardrails(h):
    init_platform_extensions(h.dsn)
    app = create_app(h.service, h.db.run, "v411-multicluster-strict-secret-32b", profile="local")
    client = TestClient(app)

    assert client.get("/version").json()["version"].startswith("4.")

    # 1) Bootstrap Admin
    boot = client.post(
        "/api/v1/auth/bootstrap-admin",
        json={"username": "admin-v411", "password": "AdminPassword123!"},
    )
    assert boot.status_code == 201
    admin_hdr = {"Authorization": f"Bearer {boot.json()['access_token']}"}

    # 2) Start real remote HTTP stub cluster & register its kubeconfig
    srv, remote_url = _start_stub_remote_k8s_server()
    try:
        remote_kc = f"""apiVersion: v1
kind: Config
current-context: remote-h100-ctx
clusters:
- name: remote-h100
  cluster:
    server: {remote_url}
    insecure-skip-tls-verify: true
contexts:
- name: remote-h100-ctx
  context:
    cluster: remote-h100
    user: remote-bot
users:
- name: remote-bot
  user:
    token: remote-test-token-v411
"""
        reg = client.post(
            "/api/v1/clusters",
            headers=admin_hdr,
            json={
                "name": "Remote H100 Cluster",
                "region": "kr-seoul-2",
                "provider": "k3s",
                "kubeconfig": remote_kc,
                "verify_connection": True,
            },
        )
        assert reg.status_code == 201, reg.text
        c_rec = reg.json().get("cluster") or reg.json()
        cid = c_rec["id"]
        assert str(c_rec["status"]).lower() == "connected"
        assert c_rec["node_count"] == 1
        assert c_rec["gpu_count"] == 2

        # 2a) Topology ?cluster_id=cid
        topo = client.get(f"/api/v1/cluster-monitor/topology?cluster_id={cid}", headers=admin_hdr)
        assert topo.status_code == 200, topo.text
        td = topo.json()
        assert td["cluster"]["source"] == "kubeconfig_remote_live"
        assert td["cluster"]["id"] == cid
        assert td["cluster"]["total_nodes"] == 1
        assert td["cluster"]["total_gpus"] == 2
        assert td["zones"][0]["nodes"][0]["node"] == "remote-h100-01"

        # 2b) Services ?cluster_id=cid
        svcs = client.get(f"/api/v1/cluster-monitor/services?cluster_id={cid}", headers=admin_hdr)
        assert svcs.status_code == 200, svcs.text
        sd = svcs.json()
        assert str(sd["source"]).startswith("kubeconfig_remote:")
        assert sd["cluster_id"] == cid
        assert any(
            w.get("name") == "vllm-gateway" or w.get("name") == "train-0"
            for w in (sd.get("workloads") or sd.get("services") or [])
        ) or "vllm-gateway" in json.dumps(sd)

        # 2c) Storage ?cluster_id=cid
        stor = client.get(f"/api/v1/cluster-monitor/storage?cluster_id={cid}", headers=admin_hdr)
        assert stor.status_code == 200, stor.text
        std = stor.json()
        assert str(std["source"]).startswith("kubeconfig_remote:")
        assert std["cluster_id"] == cid
        assert any(p.get("name") == "checkpoints-pvc" for p in (std.get("pvcs") or []))

        # 2d) Pod Logs ?cluster_id=cid
        logs = client.get(
            f"/api/v1/cluster-monitor/pods/ml-workloads/train-0/logs?cluster_id={cid}&tail=50",
            headers=admin_hdr,
        )
        assert logs.status_code == 200, logs.text
        ld = logs.json()
        assert ld["ok"] is True
        assert str(ld["source"]).startswith("kubeconfig_remote:")
        assert "loss=0.301" in ld["logs"]

        # 2e) Remote HTTP MCP forwarding cluster_id
        for tool_name, targs, check_key in [
            ("gpu_cluster_topology", {"cluster_id": cid}, "remote-h100-01"),
            ("gpu_cluster_services", {"cluster_id": cid}, "vllm-gateway"),
            ("gpu_cluster_storage", {"cluster_id": cid}, "checkpoints-pvc"),
            (
                "gpu_get_pod_logs",
                {"namespace": "ml-workloads", "pod_name": "train-0", "cluster_id": cid, "tail": 20},
                "loss=0.301",
            ),
        ]:
            mcp_r = client.post(
                "/mcp",
                headers=admin_hdr,
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": tool_name, "arguments": targs},
                },
            )
            assert mcp_r.status_code == 200, mcp_r.text
            res = mcp_r.json()["result"]
            assert res["isError"] is False, res
            assert check_key in res["content"][0]["text"]
    finally:
        srv.shutdown()
        srv.server_close()

    # 3) Strict Guardrail enforcement: max_concurrent_gpus + personal_budget_microcredits
    gr = client.post(
        "/api/v1/guardrails/profiles",
        headers=admin_hdr,
        json={
            "name": "Strict Concurrent & Personal Budget",
            "badge": "🔒 Strict",
            "max_gpus_per_job": 1,
            "max_concurrent_gpus": 2,
            "max_duration_hours": 8,
            "monthly_budget_microcredits": 10000,
            "allowed_skus": [],
            "blocked_mcp_tools": [],
            "allow_urgent_expedite": False,
        },
    )
    assert gr.status_code == 201, gr.text
    gr_id = gr.json()["id"]

    u = client.post(
        "/api/v1/users",
        headers=admin_hdr,
        json={
            "username": "bob-strict",
            "password": "BobPassword123!",
            "role": "Researcher",
            "guardrail_id": gr_id,
            "personal_budget_microcredits": 5000,
        },
    )
    assert u.status_code == 201, u.text

    bob_login = client.post(
        "/api/v1/auth/login",
        json={"username": "bob-strict", "password": "BobPassword123!"},
    )
    assert bob_login.status_code == 200
    bob_hdr = {"Authorization": f"Bearer {bob_login.json()['access_token']}"}

    # Job 1 (1 GPU, 1000 uC) -> 201
    j1 = client.post(
        "/api/v1/scheduler/jobs",
        headers=bob_hdr,
        json={"name": "job-1", "gpus": 1, "estimated_microcredits": 1000},
    )
    assert j1.status_code == 201, j1.text
    j1_id = j1.json()["id"]

    # Job 2 (1 GPU, 1000 uC) -> 201 (now active_gpus=2 == max_concurrent_gpus)
    j2 = client.post(
        "/api/v1/scheduler/jobs",
        headers=bob_hdr,
        json={"name": "job-2", "gpus": 1, "estimated_microcredits": 1000},
    )
    assert j2.status_code == 201, j2.text
    j2_id = j2.json()["id"]

    # Effective guardrail shows live active_gpus=2 & personal_spent=2000
    eff = client.get("/api/v1/guardrails/effective", headers=bob_hdr).json()
    assert eff["active_gpus"] == 2
    assert eff["personal_spent_microcredits"] == 2000

    # Job 3 (1 GPU) -> BLOCKED by max_concurrent_gpus (2 + 1 > 2)
    j3 = client.post(
        "/api/v1/scheduler/jobs",
        headers=bob_hdr,
        json={"name": "job-3-blocked", "gpus": 1, "estimated_microcredits": 500},
    )
    assert j3.status_code == 403, j3.text
    assert j3.json()["error"]["rule"] == "max_concurrent_gpus"
    assert j3.json()["error"]["active_gpus"] == 2

    # Smart GPU Allocator ALSO sees Bob's 2 active scheduler GPUs and blocks with max_concurrent_gpus!
    alloc_blocked = client.post(
        "/api/v1/allocator/allocate",
        headers=bob_hdr,
        json={"workload_name": "alloc-blocked", "required_gpus": 1},
    )
    assert alloc_blocked.status_code == 403, alloc_blocked.text
    assert alloc_blocked.json()["error"]["rule"] == "max_concurrent_gpus"

    # Complete jobs 1 & 2 to free concurrent GPU slots
    assert (
        client.post(f"/api/v1/scheduler/jobs/{j1_id}/complete", headers=admin_hdr).status_code
        == 200
    )
    assert (
        client.post(f"/api/v1/scheduler/jobs/{j2_id}/complete", headers=admin_hdr).status_code
        == 200
    )

    # Personal budget check: spent=2000, limit=5000 -> 3500 uC blocked with 402!
    over_budget = client.post(
        "/api/v1/scheduler/jobs",
        headers=bob_hdr,
        json={"name": "job-over-budget", "gpus": 1, "estimated_microcredits": 3500},
    )
    assert over_budget.status_code == 402, over_budget.text
    assert over_budget.json()["error"]["code"] == "BudgetCapExceeded"
    assert over_budget.json()["error"]["rule"] == "personal_monthly_budget"

    # Exactly 3000 uC succeeds (2000 + 3000 == 5000)
    j4 = client.post(
        "/api/v1/scheduler/jobs",
        headers=bob_hdr,
        json={"name": "job-exact-cap", "gpus": 1, "estimated_microcredits": 3000},
    )
    assert j4.status_code == 201, j4.text
    j4_id = j4.json()["id"]
    assert (
        client.post(f"/api/v1/scheduler/jobs/{j4_id}/complete", headers=admin_hdr).status_code
        == 200
    )

    # Now personal_spent == 5000 == limit -> even estimated_microcredits=0 MUST be blocked (no bypass)!
    bypass_attempt = client.post(
        "/api/v1/scheduler/jobs",
        headers=bob_hdr,
        json={"name": "job-bypass-0", "gpus": 1, "estimated_microcredits": 0},
    )
    assert bypass_attempt.status_code == 402, bypass_attempt.text
    assert bypass_attempt.json()["error"]["rule"] == "personal_monthly_budget"

    # 4) Non-UUID local tenant admin calling /api/v1/fair-share & /api/v1/billing/chargeback -> 200 (never 500!)
    fs_r = client.get("/api/v1/fair-share", headers=admin_hdr)
    assert fs_r.status_code == 200, fs_r.text
    assert "projects" in fs_r.json()
    cb_r = client.get("/api/v1/billing/report", headers=admin_hdr)
    assert cb_r.status_code == 200, cb_r.text
    assert "totals" in cb_r.json()
