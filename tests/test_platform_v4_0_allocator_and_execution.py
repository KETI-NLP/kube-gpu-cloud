"""End-to-end tests for v4.0.0 Intelligent Auto-Allocator & Real Execution Engine:
1) Workload Physics Estimator (VRAM breakdown, TFLOPS, HBM bandwidth, MIG vs Full vs NVLink gang),
2) Live Cluster-Aware Best-Fit Matcher & Atomic Allocator (rejects NotReady/cordoned/XID/overheated/allocated GPUs,
   claims & releases live ClusterMonitorManager inventory, cross-tenant isolation, QuickRun submit),
3) Real Kubernetes Execution Actuator (dry-run + durable journal + mocked live apply/409-patch/evict),
4) Real Upstream Inference Proxy Bridge (real local ThreadingHTTPServer backend for /v1/messages, /v1/rerank,
   /v1/audio/transcriptions, /v1/images/generations, /api/v1/evals/runs + probe),
5) Operational Hardening (`platform_ext` index `idx_platform_ext_kv_ns_updated`, storage stats, retention GC,
   150-request concurrent stress test with 0 errors),
6) Air-Gapped Copilot KO/EN smart GPU allocation intent, `/ui` `#v40SmartAllocator`, Prometheus counters,
   Python SDK, 4 new MCP tools (`gpu_smart_allocate_gpu`, etc.) & CLI parity."""

from __future__ import annotations

import json
import socket
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from uuid import uuid4

import uvicorn
from fastapi.testclient import TestClient
from gpu_platform.application.smart_gpu_allocator import estimate_workload_requirements
from gpu_platform.application.state_store import (
    MemoryStateStore,
    SqliteStateStore,
    init_platform_extensions,
)
from gpu_platform.transport.api import create_app
from gpu_platform.transport.observability import TokenBucketRateLimiter
from gpu_platform_cli.main import app as cli_app
from gpu_platform_client import GpuCloud, GpuCloudMcpServer
from typer.testing import CliRunner


def _sample_heterogeneous_cluster() -> dict:
    """Cluster mixing H100 (with 1 fault + 1 busy + 2 free NVLink), L40S (2 free), T4 (1 free) & cordoned node."""
    return {
        "pending_queue_depth": 1,
        "nodes": [
            {
                "node": "node-h100-nvlink-01",
                "ready": True,
                "cordoned": False,
                "gpus": [
                    {
                        "gpu_index": 0,
                        "gpu_sku": "NVIDIA-H100-80GB",
                        "temp_c": 46.0,
                        "vram_total_gib": 80.0,
                        "nvlink_gbps": 900.0,
                        "allocated": False,
                    },
                    {
                        "gpu_index": 1,
                        "gpu_sku": "NVIDIA-H100-80GB",
                        "temp_c": 48.0,
                        "vram_total_gib": 80.0,
                        "nvlink_gbps": 900.0,
                        "allocated": False,
                    },
                    {
                        "gpu_index": 2,
                        "gpu_sku": "NVIDIA-H100-80GB",
                        "temp_c": 91.0,
                        "vram_total_gib": 80.0,
                        "xid_errors": [79],
                        "allocated": False,
                    },
                    {
                        "gpu_index": 3,
                        "gpu_sku": "NVIDIA-H100-80GB",
                        "temp_c": 66.0,
                        "vram_total_gib": 80.0,
                        "allocated": True,
                        "pod_name": "existing-train-pod",
                    },
                ],
            },
            {
                "node": "node-l40s-01",
                "ready": True,
                "cordoned": False,
                "gpus": [
                    {
                        "gpu_index": 0,
                        "gpu_sku": "NVIDIA-L40S-48GB",
                        "temp_c": 42.0,
                        "vram_total_gib": 48.0,
                        "allocated": False,
                    },
                    {
                        "gpu_index": 1,
                        "gpu_sku": "NVIDIA-L40S-48GB",
                        "temp_c": 44.0,
                        "vram_total_gib": 48.0,
                        "allocated": False,
                    },
                ],
            },
            {
                "node": "node-t4-edge-01",
                "ready": True,
                "cordoned": False,
                "gpus": [
                    {
                        "gpu_index": 0,
                        "gpu_sku": "NVIDIA-T4-16GB",
                        "temp_c": 38.0,
                        "vram_total_gib": 16.0,
                        "allocated": False,
                    }
                ],
            },
            {
                "node": "node-maint-cordoned",
                "ready": True,
                "cordoned": True,
                "gpus": [
                    {
                        "gpu_index": 0,
                        "gpu_sku": "NVIDIA-H200-141GB",
                        "temp_c": 35.0,
                        "vram_total_gib": 141.0,
                        "allocated": False,
                    }
                ],
            },
        ],
    }


def test_smart_gpu_allocator_physics_matching_atomic_claim_and_release(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v40-alloc-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)

    tenant_a = str(uuid4())
    tenant_b = str(uuid4())
    _, key_a = app.state.api_key_store.create(
        tenant_id=tenant_a, owner_id="alice", name="v40-a", scopes=["*"]
    )
    _, key_b = app.state.api_key_store.create(
        tenant_id=tenant_b, owner_id="bob", name="v40-b", scopes=["*"]
    )
    hdr_a = {"Authorization": f"Bearer {key_a}"}
    hdr_b = {"Authorization": f"Bearer {key_b}"}

    # 1) Physics estimator unit check across lightweight vs LoRA vs heavy multi-GPU training
    est_embed = estimate_workload_requirements(
        workload_type="embedding", model_params_b=1.0, precision="fp16", batch_size=8, seq_len=512
    )
    assert est_embed["mig_eligible"] is True
    assert est_embed["required_vram_gib"] < 10.0

    est_train = estimate_workload_requirements(
        workload_type="training", model_params_b=14.0, precision="bf16", batch_size=2, seq_len=4096
    )
    assert est_train["required_vram_gib"] > 120.0
    assert est_train["recommended_gpus"] >= 2
    assert est_train["require_nvlink"] is True

    # 2) Ingest heterogeneous live cluster inventory for tenant_a
    ing = client.post(
        "/api/v1/cluster-monitor/ingest", headers=hdr_a, json=_sample_heterogeneous_cluster()
    )
    assert ing.status_code == 201

    # 3) Lightweight embedding workload (min_cost) -> should NOT waste 80GB H100 full GPU; picks T4 or MIG!
    m_small = client.post(
        "/api/v1/allocator/match",
        headers=hdr_a,
        json={
            "workload_type": "embedding",
            "model_params_b": 1.0,
            "precision": "fp16",
            "objective": "min_cost",
        },
    ).json()
    assert m_small["matched"] is True
    assert m_small["best_match"]["gpu_sku"] in {"NVIDIA-T4-16GB", "NVIDIA-H100-80GB"}
    if m_small["best_match"]["gpu_sku"] == "NVIDIA-H100-80GB":
        assert m_small["best_match"]["allocation_mode"] == "mig_slice"
    # Verify unhealthy (XID 79 / 91C), already allocated, and cordoned H200 were all rejected!
    reasons = [r["reason"] for r in m_small["rejected_candidates"]]
    assert any("node_cordoned" in r for r in reasons)
    assert any("already_allocated" in r for r in reasons)
    assert any("unhealthy_gpu" in r for r in reasons)

    # 4) Medium LoRA fine-tuning (14B bf16 ~40 GiB) -> best fits L40S-48GB (not wasting H100!) under min_cost/balanced
    m_lora = client.post(
        "/api/v1/allocator/match",
        headers=hdr_a,
        json={
            "workload_type": "finetuning_lora",
            "model_params_b": 14.0,
            "precision": "bf16",
            "objective": "min_cost",
        },
    ).json()
    assert m_lora["matched"] is True
    assert m_lora["best_match"]["node"] == "node-l40s-01"
    assert m_lora["best_match"]["gpu_sku"] == "NVIDIA-L40S-48GB"

    # 5) Heavy 2-GPU NVLink training (explicit 120 GiB VRAM, max_performance) -> selects 2x H100 NVLink gang!
    alloc = client.post(
        "/api/v1/allocator/allocate",
        headers=hdr_a,
        json={
            "workload_name": "qwen-pretrain-nvlink",
            "team": "nlp-core",
            "workload_type": "training",
            "required_vram_gib": 120.0,
            "gpus": 2,
            "require_nvlink": True,
            "objective": "max_performance",
            "auto_submit": True,
            "command": ["torchrun", "--nproc_per_node=2", "train.py"],
        },
    )
    assert alloc.status_code == 201
    alloc_body = alloc.json()
    assert alloc_body["allocated"] is True
    rec = alloc_body["allocation"]
    assert rec["node"] == "node-h100-nvlink-01"
    assert rec["gpu_indices"] == [0, 1]
    assert rec["allocation_mode"] == "same_node_gang"
    assert rec["submitted_run"] is not None

    # Live ClusterMonitorManager now reflects the 2 newly claimed H100 GPUs!
    ov_after = client.get("/api/v1/cluster-monitor/overview", headers=hdr_a).json()
    assert ov_after["allocated_gpus"] == 3  # 1 existing + 2 newly allocated

    # Second 2x H100 NVLink claim should now fail with 409 (no 2 free healthy H100 left)
    alloc_conflict = client.post(
        "/api/v1/allocator/allocate",
        headers=hdr_a,
        json={
            "workload_type": "training",
            "required_vram_gib": 120.0,
            "gpus": 2,
            "preferred_sku": "H100",
        },
    )
    assert alloc_conflict.status_code == 409

    # Cross-tenant isolation: tenant_b cannot see or release tenant_a's allocation
    assert client.get("/api/v1/allocator/allocations", headers=hdr_b).json()["items"] == []
    assert client.post(f"/api/v1/allocator/release/{rec['id']}", headers=hdr_b).status_code == 404

    # Release allocation -> frees the 2 H100 GPUs back to live cluster pool
    rel = client.post(f"/api/v1/allocator/release/{rec['id']}", headers=hdr_a)
    assert rel.status_code == 200
    assert rel.json()["status"] == "Released"
    assert rel.json()["freed_live_gpus"] == 2
    ov_released = client.get("/api/v1/cluster-monitor/overview", headers=hdr_a).json()
    assert ov_released["allocated_gpus"] == 1

    # Air-Gapped Copilot KO/EN natural language smart GPU matching
    cop = client.post(
        "/api/v1/copilot/query",
        headers=hdr_a,
        json={"query": "Qwen 14B LoRA 학습할 가장 적절한 GPU 할당해줘"},
    )
    assert cop.status_code == 200
    assert cop.json()["intent"] == "smart_gpu_allocator"
    assert cop.json()["data"]["matched"] is True


def test_real_k8s_actuator_upstream_proxy_and_storage_gc(h, tmp_path):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v40-exec-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)

    tenant_id = str(uuid4())
    _, api_key = app.state.api_key_store.create(
        tenant_id=tenant_id, owner_id="ops-admin", name="v40-exec", scopes=["*"]
    )
    hdr = {"Authorization": f"Bearer {api_key}"}

    # 1) K8s Actuator dry-run (off-cluster safe default) + durable journal
    manifest = {
        "apiVersion": "batch/v1",
        "kind": "Job",
        "metadata": {"name": "v40-smoke-job"},
        "spec": {"template": {"spec": {"restartPolicy": "Never", "containers": []}}},
    }
    ap_dry = client.post(
        "/api/v1/execution/k8s/apply",
        headers=hdr,
        json={"manifest": manifest, "namespace": "gpu-workloads"},
    )
    assert ap_dry.status_code == 200
    assert ap_dry.json()["mode"] == "dry_run"
    assert ap_dry.json()["api_path"] == "/apis/batch/v1/namespaces/gpu-workloads/jobs"

    ev_dry = client.post(
        "/api/v1/execution/k8s/evict-pod",
        headers=hdr,
        json={"pod_name": "zombie-pod-1", "namespace": "gpu-workloads", "grace_period_seconds": 15},
    )
    assert ev_dry.status_code == 200
    assert ev_dry.json()["mode"] == "dry_run"

    # Inject mocked live HTTP executor to verify live apply + 409 idempotent PATCH + DELETE eviction
    calls: list[tuple[str, str]] = []

    def _fake_k8s_http(method: str, path: str, payload):
        calls.append((method, path))
        if method == "POST":
            return 409, {"message": "already exists"}
        if method == "PATCH":
            return 200, {"metadata": {"uid": "k8s-uid-409-patched"}}
        if method == "DELETE":
            return 200, {"status": "Success"}
        return 200, {}

    app.state.real_k8s_actuator._http_executor = _fake_k8s_http
    ap_live = client.post(
        "/api/v1/execution/k8s/apply",
        headers=hdr,
        json={"manifest": manifest, "namespace": "gpu-workloads", "dry_run": False},
    )
    assert ap_live.status_code == 200
    assert ap_live.json()["mode"] == "live"
    assert ap_live.json()["response"]["uid"] == "k8s-uid-409-patched"
    assert ("POST", "/apis/batch/v1/namespaces/gpu-workloads/jobs") in calls
    assert ("PATCH", "/apis/batch/v1/namespaces/gpu-workloads/jobs/v40-smoke-job") in calls

    ev_live = client.post(
        "/api/v1/execution/k8s/evict-pod",
        headers=hdr,
        json={"pod_name": "zombie-pod-1", "namespace": "gpu-workloads", "dry_run": False},
    )
    assert ev_live.status_code == 200
    assert ev_live.json()["mode"] == "live"

    journal = client.get("/api/v1/execution/k8s/journal", headers=hdr).json()
    assert len(journal["items"]) >= 4

    # 2) Real Upstream Inference Proxy Bridge using a real local HTTP server!
    class _UpstreamMockHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"status":"healthy"}')

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length else "{}"
            req_data = json.loads(raw)
            if self.path == "/v1/messages":
                out = {
                    "id": "msg_upstream_real",
                    "type": "message",
                    "role": "assistant",
                    "model": req_data.get("model", "real-vllm"),
                    "content": [{"type": "text", "text": "REAL_UPSTREAM_ANTHROPIC_OK"}],
                }
            elif self.path == "/v1/rerank":
                out = {
                    "id": "rrk_upstream_real",
                    "results": [{"index": 0, "relevance_score": 0.999}],
                }
            elif self.path == "/v1/audio/transcriptions":
                out = {"id": "tr_upstream_real", "text": "REAL_UPSTREAM_WHISPER_OK"}
            elif self.path == "/v1/images/generations":
                out = {"created": 123456, "data": [{"url": "https://real.flux/img.png"}]}
            elif self.path == "/v1/eval":
                out = {"output": "REAL_UPSTREAM_EVAL_ANSWER dra ok"}
            else:
                out = {"ok": True}
            payload = json.dumps(out).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format, *args):  # noqa: A002
            return

    upstream_srv = ThreadingHTTPServer(("127.0.0.1", 0), _UpstreamMockHandler)
    up_port = upstream_srv.server_address[1]
    up_thread = threading.Thread(target=upstream_srv.serve_forever, daemon=True)
    up_thread.start()
    try:
        base_up = f"http://127.0.0.1:{up_port}"
        cfg_res = client.put(
            "/api/v1/execution/upstreams",
            headers=hdr,
            json={
                "upstreams": {
                    "anthropic": {"url": f"{base_up}/v1/messages", "api_key": "sk-test-secret"},
                    "rerank": {"url": f"{base_up}/v1/rerank"},
                    "whisper": {"url": f"{base_up}/v1/audio/transcriptions"},
                    "image": {"url": f"{base_up}/v1/images/generations"},
                    "eval": {"url": f"{base_up}/v1/eval"},
                }
            },
        )
        assert cfg_res.status_code == 200
        assert cfg_res.json()["upstreams"]["anthropic"]["configured"] is True
        assert cfg_res.json()["upstreams"]["anthropic"]["has_api_key"] is True
        assert "sk-test-secret" not in json.dumps(cfg_res.json())

        probe = client.post("/api/v1/execution/upstreams/probe", headers=hdr, json={}).json()
        assert probe["probes"]["anthropic"]["reachable"] is True

        # Verify all 5 gateways forward to the real HTTP upstream!
        m_resp = client.post(
            "/v1/messages",
            headers=hdr,
            json={"model": "qwen2.5-72b", "messages": [{"role": "user", "content": "hi"}]},
        ).json()
        assert m_resp["content"][0]["text"] == "REAL_UPSTREAM_ANTHROPIC_OK"
        assert m_resp["meta"]["upstream_proxy"]["proxied"] is True

        r_resp = client.post(
            "/v1/rerank",
            headers=hdr,
            json={"query": "gpu", "documents": ["doc1", "doc2"]},
        ).json()
        assert r_resp["id"] == "rrk_upstream_real"
        assert r_resp["meta"]["upstream_proxy"]["proxied"] is True

        w_resp = client.post(
            "/v1/audio/transcriptions",
            headers=hdr,
            json={"model": "whisper-large-v3-turbo", "file_name": "test.wav"},
        ).json()
        assert w_resp["text"] == "REAL_UPSTREAM_WHISPER_OK"

        i_resp = client.post(
            "/v1/images/generations",
            headers=hdr,
            json={"prompt": "gpu cluster art"},
        ).json()
        assert i_resp["data"][0]["url"] == "https://real.flux/img.png"

        ev_run = client.post(
            "/api/v1/evals/runs",
            headers=hdr,
            json={
                "name": "upstream-eval",
                "candidates": [{"name": "c1", "model": "qwen2.5-72b"}],
                "cases": [{"id": "q1", "prompt": "Explain DRA", "required_keywords": ["dra"]}],
            },
        )
        assert ev_run.status_code == 201
        assert ev_run.json()["winner_quality_score"] == 1.0
    finally:
        upstream_srv.shutdown()
        upstream_srv.server_close()

    # 3) Storage stats & Retention GC (Memory + SQLite + PostgreSQL API endpoint)
    mem = MemoryStateStore()
    mem.put("v4_0_k8s_execution_journal", "old1", {"id": "old1"})
    mem.set_updated_at_for_test(
        "v4_0_k8s_execution_journal",
        "old1",
        (datetime.now(UTC) - timedelta(days=45)).isoformat(),
    )
    mem.put("v4_0_k8s_execution_journal", "new1", {"id": "new1"})
    cutoff = (datetime.now(UTC) - timedelta(days=30)).isoformat()
    assert mem.prune_older_than("v4_0_k8s_execution_journal", cutoff, dry_run=True) == 1
    assert mem.prune_older_than("v4_0_k8s_execution_journal", cutoff, dry_run=False) == 1
    assert len(mem.list("v4_0_k8s_execution_journal")) == 1

    sq = SqliteStateStore(tmp_path / "ext_gc.db")
    sq.put("v4_0_k8s_execution_journal", "sq1", {"id": "sq1"})
    assert sq.namespace_stats()[0]["records"] == 1
    assert (
        sq.prune_older_than(
            "v4_0_k8s_execution_journal", "9999-01-01T00:00:00+00:00", dry_run=False
        )
        == 1
    )
    sq.close()

    st = client.get("/api/v1/ops/storage/stats", headers=hdr)
    assert st.status_code == 200
    assert "(namespace, updated_at)" in st.json()["indexed_on"]
    gc_dry = client.post(
        "/api/v1/ops/storage/gc", headers=hdr, json={"retention_days": 30, "dry_run": True}
    )
    assert gc_dry.status_code == 200
    assert gc_dry.json()["dry_run"] is True

    # 4) Verify Prometheus metrics & `/ui` panel
    prom = client.get("/metrics").text
    assert "gpu_platform_smart_allocations_total" in prom
    assert "gpu_platform_k8s_actuations_total" in prom
    assert "gpu_platform_upstream_proxy_calls_total" in prom
    assert "gpu_platform_storage_gc_pruned_total" in prom

    ui_resp = client.get("/ui")
    ui_html = ui_resp.text
    assert 'id="v40SmartAllocator"' in ui_html
    assert 'id="v40MatchGpuBtn"' in ui_html
    # v4.0.1 UI/UX polish assertions: responsive mobile CSS, title consistency, toolbar button parity, auto-blueprint preview, inline favicon + CSP
    assert "@media (max-width: 768px)" in ui_html
    assert "<title>Kube GPU Cloud Console</title>" in ui_html
    assert ".row-form button.okbtn" in ui_html
    assert 'if (id === "v35OpsMigration") return ["noc", "researcher"];' in ui_html
    assert 'await apiReq("GET", "/api/v1/blueprints", tok)' in ui_html
    assert "img-src 'self' data:;" in ui_resp.headers.get("content-security-policy", "")

    # v4.0.1 Scoped API Key (ops:admin) parity on /api/v1/api-keys + 403 enforcement for non-admin key
    r_child_key = client.post(
        "/api/v1/api-keys",
        headers=hdr,
        json={"name": "v401-scoped-created", "scopes": ["inference:only"]},
    )
    assert r_child_key.status_code == 201
    child_secret = r_child_key.json()["api_key"]
    child_id = r_child_key.json()["id"]
    assert client.get("/api/v1/api-keys", headers=hdr).status_code == 200
    assert (
        client.post(
            "/api/v1/api-keys",
            headers={"Authorization": f"Bearer {child_secret}"},
            json={"name": "should-fail", "scopes": ["*"]},
        ).status_code
        == 403
    )
    assert client.post(f"/api/v1/api-keys/{child_id}/revoke", headers=hdr).status_code == 200


def test_v40_concurrent_stress_and_sdk_mcp_cli_parity(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service,
        h.db.run,
        "v40-sdk-cursor-secret-over-32-bytes-long",
        profile="local",
        rate_limiter=TokenBucketRateLimiter(requests_per_minute=6000, burst=500),
    )
    tenant_id = str(uuid4())
    _, api_key = app.state.api_key_store.create(
        tenant_id=tenant_id, owner_id="v40-user", name="v40-sdk", scopes=["*"]
    )

    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(50):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                break
        except OSError:
            threading.Event().wait(0.05)

    try:
        base_url = f"http://127.0.0.1:{port}"
        with GpuCloud(url=base_url, api_key=api_key) as sdk:
            ver = sdk.version()
            assert ver["version"].startswith("4.0.")
            assert "intelligent_workload_aware_smart_gpu_allocator" in ver["features"]
            assert "real_k8s_zero_ssh_execution_actuator" in ver["features"]
            assert "real_upstream_inference_proxy_bridge" in ver["features"]
            assert "platform_ext_storage_index_and_retention_gc" in ver["features"]

            # Seed live cluster inventory via SDK
            sdk.ingest_cluster_telemetry(_sample_heterogeneous_cluster())

            # 150-request concurrent stress test across Smart Allocator match + storage stats + k8s journal
            def _worker(idx: int) -> bool:
                with GpuCloud(url=base_url, api_key=api_key) as w_sdk:
                    if idx % 3 == 0:
                        res = w_sdk.match_gpu(
                            {
                                "workload_type": "inference",
                                "model_params_b": 7.0,
                                "objective": "balanced",
                            }
                        )
                        return bool(res.get("matched"))
                    if idx % 3 == 1:
                        return "namespaces" in w_sdk.storage_stats()
                    return "items" in w_sdk.k8s_execution_journal(limit=5)

            with ThreadPoolExecutor(max_workers=15) as pool:
                outcomes = list(pool.map(_worker, range(150)))
            assert len(outcomes) == 150
            assert all(outcomes), f"Stress test failures: {outcomes.count(False)}"

            # MCP Server v4.0.0 (4 new tools, including gpu_smart_allocate_gpu)
            mcp = GpuCloudMcpServer(sdk)
            init_resp = mcp.handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
            assert init_resp is not None
            assert init_resp["result"]["serverInfo"]["version"].startswith("4.0.")

            tools_resp = mcp.handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
            assert tools_resp is not None
            names = {t["name"] for t in tools_resp["result"]["tools"]}
            assert {
                "gpu_smart_allocate_gpu",
                "gpu_k8s_apply_manifest",
                "gpu_upstream_probe",
                "gpu_storage_gc",
            }.issubset(names)

            alloc_call = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "gpu_smart_allocate_gpu",
                        "arguments": {
                            "workload_type": "finetuning_lora",
                            "model_params_b": 14.0,
                            "objective": "min_cost",
                            "claim": True,
                        },
                    },
                }
            )
            assert alloc_call is not None and alloc_call["result"]["isError"] is False
            alloc_data = json.loads(alloc_call["result"]["content"][0]["text"])
            assert alloc_data["allocated"] is True
            alloc_id = alloc_data["allocation"]["id"]
            sdk.release_gpu_allocation(alloc_id)

        # CLI parity (`gpuctl allocate`, `gpuctl execution`, `gpuctl storage`)
        runner = CliRunner()
        r_alloc = runner.invoke(
            cli_app,
            [
                "--url",
                base_url,
                "--api-key",
                api_key,
                "allocate",
                "--workload-type",
                "inference",
                "--params-b",
                "7",
                "--dry-run",
            ],
        )
        assert r_alloc.exit_code == 0, r_alloc.output
        assert '"matched": true' in r_alloc.output

        r_exec = runner.invoke(
            cli_app, ["--url", base_url, "--api-key", api_key, "execution", "journal"]
        )
        assert r_exec.exit_code == 0, r_exec.output

        r_st = runner.invoke(cli_app, ["--url", base_url, "--api-key", api_key, "storage", "stats"])
        assert r_st.exit_code == 0, r_st.output
    finally:
        server.should_exit = True
        thread.join(timeout=5)
