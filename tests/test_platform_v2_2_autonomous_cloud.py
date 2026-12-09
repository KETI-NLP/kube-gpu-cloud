"""End-to-end tests for v2.2.0 Autonomous AI Cloud Edition across all 8 capabilities:
1) Lightweight Kubernetes GitOps CRD Reconciler (GpuWorkspace, GpuReservation, ModelArtifact),
2) Distributed RESP2 Redis-backed OpenAI Prompt Cache & Per-Key RPM/TPM Limiter (with local fallback),
3) OpenAI Batch API (/v1/batches, 50% off-peak discount) & Canary/Shadow A-B Model Routing,
4) GPU Micro-Profiling & Bottleneck Auto-Diagnostics (DataLoader I/O vs NCCL vs VRAM vs Compute),
5) Native Zero-Dependency JSON-RPC 2.0 MCP Server (GpuCloudMcpServer) & gpuctl CLI parity,
6) Workspace Pod Provisioner Hook & Authenticated HTTP Reverse Proxy Bridge (/workspaces/{id}/proxy/),
7) Ecosystem Adapters (GpuCloudLangChainAdapter & GpuCloudExperimentTracker),
8) 3-Minute Zero-GPU Local Sandbox Demo & GitHub Actions Quality CI verification."""

from __future__ import annotations

import http.server
import json
import socket
import threading
from pathlib import Path

import uvicorn
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.bootstrap import PROJECT
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.application.workspaces import WorkspaceManager
from gpu_platform.transport.api import create_app
from gpu_platform.transport.openai_gateway import (
    ModelBackend,
    PerKeyQuotaLimiter,
    PromptResponseCache,
    ScaleToZeroTracker,
)
from gpu_platform_cli.main import app as cli_app
from gpu_platform_client import (
    GpuCloud,
    GpuCloudExperimentTracker,
    GpuCloudLangChainAdapter,
    GpuCloudMcpServer,
)
from typer.testing import CliRunner

REPO = Path(__file__).resolve().parents[1]


class _MiniResp2Server:
    """Minimal in-process RESP2 TCP server supporting GET, SETEX, INCR, INCRBY, EXPIRE."""

    def __init__(self) -> None:
        self.kv: dict[str, str] = {}
        self.commands: list[list[str]] = []
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind(("127.0.0.1", 0))
        self.port = self._sock.getsockname()[1]
        self._sock.listen(16)
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    @property
    def url(self) -> str:
        return f"redis://127.0.0.1:{self.port}/0"

    def close(self) -> None:
        self._stop.set()
        try:
            self._sock.close()
        except OSError:
            pass
        self._thread.join(timeout=2)

    def _serve(self) -> None:
        self._sock.settimeout(0.2)
        while not self._stop.is_set():
            try:
                conn, _ = self._sock.accept()
            except OSError:
                continue
            threading.Thread(target=self._handle, args=(conn,), daemon=True).start()

    @staticmethod
    def _readline(f) -> bytes:
        line = f.readline()
        if not line:
            raise EOFError
        return line.rstrip(b"\r\n")

    def _handle(self, conn: socket.socket) -> None:
        with conn:
            f = conn.makefile("rb")
            try:
                while True:
                    head = self._readline(f)
                    if not head.startswith(b"*"):
                        break
                    argc = int(head[1:])
                    args: list[str] = []
                    for _ in range(argc):
                        bulk_hdr = self._readline(f)
                        n = int(bulk_hdr[1:])
                        data = f.read(n)
                        f.read(2)  # CRLF
                        args.append(data.decode("utf-8"))
                    self.commands.append(args)
                    cmd = args[0].upper()
                    if cmd == "GET":
                        val = self.kv.get(args[1])
                        if val is None:
                            conn.sendall(b"$-1\r\n")
                        else:
                            bval = val.encode("utf-8")
                            conn.sendall(f"${len(bval)}\r\n".encode() + bval + b"\r\n")
                    elif cmd == "SETEX":
                        self.kv[args[1]] = args[3]
                        conn.sendall(b"+OK\r\n")
                    elif cmd == "INCR":
                        cur = int(self.kv.get(args[1], "0")) + 1
                        self.kv[args[1]] = str(cur)
                        conn.sendall(f":{cur}\r\n".encode())
                    elif cmd == "INCRBY":
                        cur = int(self.kv.get(args[1], "0")) + int(args[2])
                        self.kv[args[1]] = str(cur)
                        conn.sendall(f":{cur}\r\n".encode())
                    elif cmd == "EXPIRE":
                        conn.sendall(b":1\r\n")
                    else:
                        conn.sendall(b"+OK\r\n")
            except (EOFError, OSError, ValueError):
                pass


def test_gitops_crd_operator_reconciles_all_three_crds(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v22-gitops-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    manifests = [
        {
            "apiVersion": "platform.keti-nlp.io/v1alpha1",
            "kind": "GpuWorkspace",
            "metadata": {"name": "llm-notebook-1", "generation": 2},
            "spec": {"projectId": "proj-gitops", "ide": "jupyterlab", "gpus": 1},
        },
        {
            "apiVersion": "platform.keti-nlp.io/v1alpha1",
            "kind": "GpuReservation",
            "metadata": {"name": "nightly-finetune", "generation": 1},
            "spec": {
                "title": "Nightly Llama Finetune",
                "gpuSku": "NVIDIA-H100-80GB",
                "gpuCount": 2,
                "startAt": "2027-01-10T00:00:00+00:00",
                "endAt": "2027-01-10T04:00:00+00:00",
            },
        },
        {
            "apiVersion": "platform.keti-nlp.io/v1alpha1",
            "kind": "ModelArtifact",
            "metadata": {"name": "llama3-70b-fp8", "generation": 3},
            "spec": {
                "kind": "model",
                "name": "llama3-70b-fp8",
                "version": "1.0.0",
                "sourceUri": "s3://models/llama3-70b-fp8",
                "sha256": "a" * 64,
                "sizeGib": 72.5,
                "syncNodes": ["gpu-node-01", "gpu-node-02"],
            },
        },
    ]

    r = client.post("/api/v1/gitops/reconcile", headers=op_hdr, json={"manifests": manifests})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["reconciled_count"] == 3
    assert body["total"] == 3
    by_kind = {item["kind"]: item for item in body["results"]}
    assert by_kind["GpuWorkspace"]["status"]["proxyUrl"].endswith("/proxy/")
    assert by_kind["GpuReservation"]["status"]["state"] == "Confirmed"
    assert by_kind["ModelArtifact"]["status"]["state"] == "Synced"
    assert by_kind["ModelArtifact"]["status"]["syncedNodes"] == ["gpu-node-01", "gpu-node-02"]

    # Idempotent re-reconciliation of the same ModelArtifact succeeds without 409 error
    r2 = client.post("/api/v1/gitops/reconcile", headers=op_hdr, json=manifests[2])
    assert r2.status_code == 200
    assert r2.json()["results"][0]["reconciled"] is True


def test_distributed_redis_prompt_cache_and_per_key_quota_with_fallback():
    redis = _MiniResp2Server()
    try:
        cache_replica_a = PromptResponseCache(ttl_seconds=120, redis_url=redis.url)
        cache_replica_b = PromptResponseCache(ttl_seconds=120, redis_url=redis.url)

        key = PromptResponseCache.make_key(
            "llama3-8b", {"messages": [{"role": "user", "content": "hi"}], "temperature": 0.0}
        )
        cache_replica_a.put(key, {"id": "chatcmpl-shared", "choices": [{"text": "hello"}]})
        # Replica B reads the exact cached entry written by Replica A via Redis!
        hit = cache_replica_b.get(key)
        assert hit is not None
        assert hit["id"] == "chatcmpl-shared"
        assert cache_replica_b.hits_total == 1

        # Cross-replica RPM & TPM counters share state in Redis
        lim_a = PerKeyQuotaLimiter(redis_url=redis.url)
        lim_b = PerKeyQuotaLimiter(redis_url=redis.url)
        ok1, _ = lim_a.check_and_record("key-1", rpm_limit=2, tpm_limit=500, estimated_tokens=200)
        ok2, _ = lim_b.check_and_record("key-1", rpm_limit=2, tpm_limit=500, estimated_tokens=200)
        ok3, reason3 = lim_a.check_and_record(
            "key-1", rpm_limit=2, tpm_limit=500, estimated_tokens=200
        )
        assert ok1 is True
        assert ok2 is True
        assert ok3 is False
        assert "RPM" in reason3 or "TPM" in reason3
    finally:
        redis.close()

    # Fallback works seamlessly when Redis is unreachable
    fallback_cache = PromptResponseCache(ttl_seconds=60, redis_url="redis://127.0.0.1:1/0")
    fallback_cache.put("local-k", {"ok": True})
    assert fallback_cache.get("local-k") == {"ok": True}
    fallback_lim = PerKeyQuotaLimiter(redis_url="redis://127.0.0.1:1/0")
    ok_fb, _ = fallback_lim.check_and_record("key-fb", rpm_limit=1, tpm_limit=0)
    ok_fb2, _ = fallback_lim.check_and_record("key-fb", rpm_limit=1, tpm_limit=0)
    assert ok_fb is True
    assert ok_fb2 is False


def test_openai_batches_discount_and_canary_shadow_routing(h):
    init_platform_extensions(h.dsn)

    class MockVllm(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            req = json.loads(self.rfile.read(length))
            resp = {
                "id": "chatcmpl-batch-item",
                "object": "chat.completion",
                "model": req.get("model"),
                "choices": [{"index": 0, "message": {"role": "assistant", "content": "ok"}}],
                "usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150},
            }
            raw = json.dumps(resp).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def log_message(self, *args):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), MockVllm)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        tracker = ScaleToZeroTracker()
        tracker.register(
            ModelBackend(
                model_id="llama3-70b",
                upstream_url=f"http://127.0.0.1:{srv.server_port}",
                microcredits_per_1k_prompt=200,
                microcredits_per_1k_completion=400,
            )
        )
        app = create_app(
            h.service,
            h.db.run,
            "v22-batch-cursor-secret-over-32-bytes-long",
            profile="local",
            openai_tracker=tracker,
        )
        client = TestClient(app)
        op_hdr = {"Authorization": f"Bearer {h.operator}"}

        # 1) Create & process batch with 50% off-peak discount
        cb = client.post(
            "/v1/batches",
            headers=op_hdr,
            json={
                "model": "llama3-70b",
                "requests": [
                    {"custom_id": "row-1", "messages": [{"role": "user", "content": "q1"}]},
                    {"custom_id": "row-2", "messages": [{"role": "user", "content": "q2"}]},
                ],
            },
        )
        assert cb.status_code == 201, cb.text
        batch_id = cb.json()["id"]
        assert cb.json()["discount_pct"] == 50

        pb = client.post(f"/v1/batches/{batch_id}/process", headers=op_hdr)
        assert pb.status_code == 200, pb.text
        done = pb.json()
        assert done["status"] == "completed"
        assert done["request_counts"] == {"total": 2, "completed": 2, "failed": 0}
        assert done["estimated_realtime_microcredits"] > 0
        assert done["discounted_batch_microcredits"] <= done["estimated_realtime_microcredits"]

        # 2) Canary A/B rule + routing + evaluate promote vs rollback
        cr = client.post(
            "/api/v1/openai/canary",
            headers=op_hdr,
            json={
                "primary_model": "llama3-70b",
                "canary_model": "llama3-70b-fp8",
                "canary_weight_pct": 100,
                "max_error_rate": 0.05,
            },
        )
        assert cr.status_code == 201
        rt = client.post(
            "/api/v1/openai/canary/route",
            headers=op_hdr,
            json={
                "primary_model": "llama3-70b",
                "routing_key": "user-42",
                "canary_latency_ms": 18.5,
                "canary_error": False,
            },
        )
        assert rt.status_code == 200
        assert rt.json()["selected_model"] == "llama3-70b-fp8"

        ev = client.post(
            "/api/v1/openai/canary/evaluate",
            headers=op_hdr,
            json={"primary_model": "llama3-70b"},
        )
        assert ev.status_code == 200
        assert ev.json()["decision"] == "promote"

        # Inject error -> rollback recommendation
        client.post(
            "/api/v1/openai/canary/route",
            headers=op_hdr,
            json={
                "primary_model": "llama3-70b",
                "routing_key": "user-99",
                "canary_latency_ms": 400.0,
                "canary_error": True,
            },
        )
        ev2 = client.post(
            "/api/v1/openai/canary/evaluate",
            headers=op_hdr,
            json={"primary_model": "llama3-70b"},
        )
        assert ev2.json()["decision"] == "rollback"
    finally:
        srv.shutdown()
        srv.server_close()


def test_gpu_bottleneck_auto_diagnostics_all_classes(h):
    app = create_app(
        h.service, h.db.run, "v22-prof-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    cases = [
        (
            {
                "workload_id": "w-io",
                "gpu_util_pct": 32.0,
                "vram_used_pct": 48.0,
                "dataloader_time_pct": 44.0,
            },
            "DataLoaderIoBottleneck",
        ),
        (
            {
                "workload_id": "w-nccl",
                "gpu_util_pct": 54.0,
                "vram_used_pct": 62.0,
                "nccl_wait_pct": 31.0,
            },
            "NcclCommunicationBottleneck",
        ),
        (
            {"workload_id": "w-oom", "gpu_util_pct": 88.0, "vram_used_pct": 96.5},
            "MemoryBoundOrOomRisk",
        ),
        (
            {"workload_id": "w-ok", "gpu_util_pct": 94.0, "vram_used_pct": 78.0},
            "HealthyComputeBound",
        ),
    ]
    for sample, expected in cases:
        resp = client.post("/api/v1/telemetry/diagnose-bottleneck", headers=op_hdr, json=sample)
        assert resp.status_code == 200
        data = resp.json()
        assert data["primary_bottleneck"] == expected
        assert data["findings"][0]["recommendations"]


def test_workspace_pod_provisioner_and_authenticated_http_proxy(h):
    init_platform_extensions(h.dsn)

    class UpstreamIde(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            payload = json.dumps(
                {"upstream_path": self.path, "ws_header": self.headers.get("X-GPU-Workspace-Id")}
            ).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *args):
            pass

    ide_srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), UpstreamIde)
    threading.Thread(target=ide_srv.serve_forever, daemon=True).start()
    try:
        provisioned: list[str] = []

        def hook(rec, manifest):
            assert manifest["kind"] == "Pod"
            provisioned.append(rec.id)
            return f"http://127.0.0.1:{ide_srv.server_port}"

        ws_mgr = WorkspaceManager(pod_provisioner=hook)
        app = create_app(
            h.service,
            h.db.run,
            "v22-proxy-cursor-secret-over-32-bytes-long",
            profile="local",
            workspace_manager=ws_mgr,
        )
        client = TestClient(app)
        op_hdr = {"Authorization": f"Bearer {h.operator}"}

        created = client.post(
            "/api/v1/workspaces",
            headers=op_hdr,
            json={"project_id": str(PROJECT), "ide": "vscode", "gpus": 1},
        )
        assert created.status_code == 201, created.text
        ws = created.json()
        assert ws["id"] in provisioned
        assert ws["proxy_url"] == f"/workspaces/{ws['id']}/proxy/"

        # Unauthenticated proxy access rejected (401/403)
        unauth = client.get(f"/workspaces/{ws['id']}/proxy/lab/api/status")
        assert unauth.status_code in {401, 403}

        # Authenticated proxy forwards cleanly to workspace pod upstream
        proxied = client.get(f"/workspaces/{ws['id']}/proxy/lab/api/status", headers=op_hdr)
        assert proxied.status_code == 200, proxied.text
        body = proxied.json()
        assert body["upstream_path"] == "/lab/api/status"
        assert body["ws_header"] == ws["id"]
    finally:
        ide_srv.shutdown()
        ide_srv.server_close()


def test_mcp_server_ecosystem_adapters_cli_and_demo_ci_assets(h):
    init_platform_extensions(h.dsn)

    class MockChat(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            req = json.loads(self.rfile.read(length))
            resp = {
                "id": "chatcmpl-lc",
                "object": "chat.completion",
                "model": req.get("model"),
                "choices": [
                    {"index": 0, "message": {"role": "assistant", "content": "langchain-ok"}}
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
            }
            raw = json.dumps(resp).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def log_message(self, *args):
            pass

    chat_srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), MockChat)
    threading.Thread(target=chat_srv.serve_forever, daemon=True).start()

    tracker = ScaleToZeroTracker()
    tracker.register(
        ModelBackend(model_id="demo-model", upstream_url=f"http://127.0.0.1:{chat_srv.server_port}")
    )
    app = create_app(
        h.service,
        h.db.run,
        "v22-mcp-cursor-secret-over-32-bytes-long",
        profile="local",
        openai_tracker=tracker,
    )

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()

    config = uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started:
            break
        threading.Event().wait(0.05)

    try:
        base_url = f"http://127.0.0.1:{port}"
        with GpuCloud(url=base_url, api_key=h.operator) as sdk:
            ver = sdk.version()
            assert ver["version"].startswith(("2.", "3.", "4."))
            for feat in (
                "gitops_crd_operator",
                "redis_openai_cache_tpm",
                "openai_batches_canary",
                "gpu_bottleneck_profiler",
                "mcp_agent_server",
                "workspace_http_proxy",
                "zero_gpu_demo_sandbox",
                "ecosystem_adapters",
            ):
                assert feat in ver["features"]

            # JSON-RPC 2.0 MCP Server checks
            mcp = GpuCloudMcpServer(sdk)
            init_resp = mcp.handle_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
            assert init_resp is not None
            assert init_resp["result"]["serverInfo"]["version"].startswith(("2.", "3.", "4."))

            tools_resp = mcp.handle_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
            assert tools_resp is not None
            tool_names = {t["name"] for t in tools_resp["result"]["tools"]}
            assert {
                "gpu_cluster_status",
                "gpu_diagnose_bottleneck",
                "gpu_chaos_drill",
            } <= tool_names

            call_resp = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "gpu_diagnose_bottleneck",
                        "arguments": {
                            "workload_id": "mcp-job",
                            "gpu_util_pct": 30.0,
                            "dataloader_time_pct": 40.0,
                        },
                    },
                }
            )
            assert call_resp is not None
            assert call_resp["result"]["isError"] is False
            parsed = json.loads(call_resp["result"]["content"][0]["text"])
            assert parsed["primary_bottleneck"] == "DataLoaderIoBottleneck"

        # Ecosystem adapters (LangChain + Experiment Tracker)
        lc = GpuCloudLangChainAdapter(model="demo-model", url=base_url, api_key=h.operator)
        try:
            lc_res = lc.invoke("Hello from LangChain")
            assert lc_res["content"] == "langchain-ok"
        finally:
            lc.close()

        exp = GpuCloudExperimentTracker(
            workload_id="train-v22", project_id="proj-1", url=base_url, api_key=h.operator
        )
        try:
            logged = exp.log_step(step=10, loss=0.42, gpu_util_pct=91.0)
            assert logged["ingested"] is True
            assert logged["sample"]["gpu_util_pct"] == 91.0
            diag = exp.diagnose(gpu_util_pct=91.0, vram_used_pct=70.0)
            assert diag["primary_bottleneck"] == "HealthyComputeBound"
        finally:
            exp.close()

        # gpuctl v2.2.0 CLI commands
        runner = CliRunner()
        cli_diag = runner.invoke(
            cli_app,
            [
                "--url",
                base_url,
                "--api-key",
                h.operator,
                "telemetry",
                "diagnose",
                "--workload-id",
                "cli-w1",
                "--gpu-util",
                "30",
                "--dataloader-pct",
                "45",
            ],
        )
        assert cli_diag.exit_code == 0, cli_diag.output
        assert "DataLoaderIoBottleneck" in cli_diag.output

        # Demo & CI files presence/sanity
        assert (REPO / "docker-compose.demo.yml").is_file()
        assert (REPO / "deploy/demo/Dockerfile.demo").is_file()
        assert (REPO / "deploy/demo/start_demo.py").is_file()
        assert (REPO / ".github/workflows/ci-quality.yml").is_file()
    finally:
        server.should_exit = True
        thread.join(timeout=5)
        chat_srv.shutdown()
        chat_srv.server_close()
