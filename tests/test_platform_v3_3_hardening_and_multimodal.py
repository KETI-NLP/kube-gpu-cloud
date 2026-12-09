"""End-to-end tests for v3.3.0 Multimodal Streaming, Background Reconciler & Enterprise Hardening:
1) Native Anthropic `/v1/messages` SSE streaming (`event: message_start`, `content_block_delta`, `message_stop`),
2) Multimodal Whisper `/v1/audio/transcriptions` & Flux/SDXL `/v1/images/generations` (with Hard Budget Cap & Secret Redaction),
3) Autonomous `BackgroundReconcilerDaemon` (auto-expiring quota requests + triggering due `* * * * *` GPU CronJobs + `/api/v1/reconciler/status`),
4) Enterprise Cross-Tenant Security Penetration Hardening Suite (strict isolation between Tenant A & Tenant B across all v3.x stores + CSP headers),
5) Concurrent Load Benchmark (80 concurrent API requests with 0 errors and bounded latency),
6) Upgraded Helm Grafana v3.3 Dashboard + PrometheusRule sanity, SDK, MCP & CLI parity."""

from __future__ import annotations

import base64
import concurrent.futures
import socket
import threading
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import uvicorn
from fastapi.testclient import TestClient
from gpu_platform.application.state_store import init_platform_extensions
from gpu_platform.transport.api import create_app
from gpu_platform_cli.main import app as cli_app
from gpu_platform_client import GpuCloud, GpuCloudMcpServer
from typer.testing import CliRunner

REPO = Path(__file__).resolve().parents[1]


def test_anthropic_native_sse_streaming_and_multimodal_gateway(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v33-mm-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    # 1) Anthropic `/v1/messages` Native SSE Streaming
    res_sse = client.post(
        "/v1/messages",
        headers=op_hdr,
        json={
            "model": "qwen2.5-72b-instruct",
            "max_tokens": 64,
            "stream": True,
            "messages": [{"role": "user", "content": "Stream GPU scheduling summary."}],
        },
    )
    assert res_sse.status_code == 200
    assert "text/event-stream" in res_sse.headers["content-type"]
    sse_text = res_sse.text
    assert "event: message_start" in sse_text
    assert "event: content_block_delta" in sse_text
    assert "event: message_stop" in sse_text

    # 2) Store a secret to verify multimodal image prompt redaction
    sec_val = "sk_secret_prompt_leak_999888"
    client.post("/api/v1/secrets", headers=op_hdr, json={"name": "IMG_SECRET", "value": sec_val})

    # 3) Whisper `/v1/audio/transcriptions`
    dummy_wav = base64.b64encode(b"\x00" * 32000).decode("ascii")
    res_aud = client.post(
        "/v1/audio/transcriptions",
        headers=op_hdr,
        json={
            "model": "whisper-large-v3-turbo",
            "language": "ko",
            "file_name": "meeting.wav",
            "audio_base64": dummy_wav,
        },
    )
    assert res_aud.status_code == 200, res_aud.text
    aud_body = res_aud.json()
    assert aud_body["duration_seconds"] == 2.0
    assert "whisper-large-v3-turbo" in aud_body["text"]

    # 4) Flux/SDXL `/v1/images/generations` (valid PNG b64 + secret redacted from revised_prompt!)
    res_img = client.post(
        "/v1/images/generations",
        headers=op_hdr,
        json={
            "model": "flux-1-schnell",
            "prompt": f"Render datacenter rack with key {sec_val}",
            "size": "1024x1024",
            "n": 2,
        },
    )
    assert res_img.status_code == 200, res_img.text
    img_body = res_img.json()
    assert len(img_body["data"]) == 2
    assert sec_val not in img_body["data"][0]["revised_prompt"]
    assert "[REDACTED:IMG_SECRET]" in img_body["data"][0]["revised_prompt"]
    raw_png = base64.b64decode(img_body["data"][0]["b64_json"])
    assert raw_png[:8] == b"\x89PNG\r\n\x1a\n"

    # 5) Enforce Hard Budget Cap (402) on multimodal image generation too!
    k = client.post(
        "/api/v1/api-keys",
        headers=op_hdr,
        json={"name": "mm-cap-key", "scopes": ["inference:only"]},
    ).json()
    client.put(
        f"/api/v1/api-keys/{k['id']}/budget",
        headers=op_hdr,
        json={"budget_limit_microcredits": 20},
    )
    blocked = client.post(
        "/v1/images/generations",
        headers={"x-api-key": k["api_key"]},
        json={"prompt": "Exceed budget"},
    )
    assert blocked.status_code == 402

    metrics = client.get("/metrics").text
    assert "gpu_platform_multimodal_requests_total 2" in metrics


def test_autonomous_background_reconciler_and_helm_observability_v3(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v33-rec-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    # 1) Create an approved temporary quota request + an every-minute CronJob (`* * * * *`)
    qr = client.post(
        "/api/v1/quota-requests",
        headers=op_hdr,
        json={
            "requester": "researcher-1",
            "team_id": "nlp",
            "extra_gpus": 4,
            "duration_hours": 1,
            "justification": "Short burst",
        },
    ).json()
    client.post(
        f"/api/v1/quota-requests/{qr['id']}/decide",
        headers=op_hdr,
        json={"approver": "manager-1", "decision": "approve"},
    )
    client.post(
        "/api/v1/cronjobs",
        headers=op_hdr,
        json={"name": "every-min-eval", "schedule": "* * * * *", "command": ["python", "eval.py"]},
    )

    # 2) Trigger BackgroundReconcilerDaemon one cycle 3 hours in the future -> auto-expires quota & dispatches CronJob!
    future_iso = (datetime.now(UTC) + timedelta(hours=3)).isoformat()
    rec_res = client.post(
        "/api/v1/reconciler/run-once", headers=op_hdr, json={"now_iso": future_iso}
    )
    assert rec_res.status_code == 200, rec_res.text
    st = rec_res.json()
    assert st["cycles_total"] == 1
    assert st["last_actions"]["expired_quota_requests"] == 1
    assert st["last_actions"]["cronjobs_triggered"] == 1
    assert st["last_error"] is None

    status_get = client.get("/api/v1/reconciler/status", headers=op_hdr).json()
    assert status_get["cycles_total"] == 1
    assert "gpu_platform_reconciler_cycles_total 1" in client.get("/metrics").text

    # 3) Verify upgraded Helm v3.3 Grafana dashboard & PrometheusRule alerts exist
    obs_yaml = (REPO / "deploy/gpu-platform/templates/ha-observability.yaml").read_text(
        encoding="utf-8"
    )
    for expected in (
        "GpuPlatformPrefailureDriftDetected",
        "GpuPlatformAgentToolGuardrailBlocks",
        "GpuPlatformKeyHardBudgetCapTriggered",
        "gpu_platform_multimodal_requests_total",
        "gpu_platform_reconciler_cycles_total",
        "gpu_platform_flywheel_exports_total",
    ):
        assert expected in obs_yaml


def test_cross_tenant_security_penetration_and_concurrent_load_benchmark(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v33-sec-cursor-secret-over-32-bytes-long", profile="local"
    )
    client = TestClient(app)

    # Provision two COMPLETELY DISTINCT tenants via ScopedApiKeyStore directly
    tenant_a = str(uuid4())
    tenant_b = str(uuid4())
    _, key_a = app.state.api_key_store.create(
        tenant_id=tenant_a, owner_id="alice", name="tenant-a-admin", scopes=["*"]
    )
    _, key_b = app.state.api_key_store.create(
        tenant_id=tenant_b, owner_id="mallory", name="tenant-b-admin", scopes=["*"]
    )
    hdr_a = {"Authorization": f"Bearer {key_a}"}
    hdr_b = {"Authorization": f"Bearer {key_b}"}

    # Tenant A creates sensitive resources across v3.1 & v3.2 stores
    secret_a = "hf_tenant_a_only_top_secret_55555"
    assert (
        client.post(
            "/api/v1/secrets", headers=hdr_a, json={"name": "HF_TOKEN", "value": secret_a}
        ).status_code
        == 201
    )
    vol_a = client.post(
        "/api/v1/volumes", headers=hdr_a, json={"name": "vol-a", "size_gib": 50}
    ).json()
    run_a = client.post(
        "/api/v1/quick/run", headers=hdr_a, json={"command": ["python", "a.py"]}
    ).json()
    exp_a = client.post(
        "/api/v1/experiments/runs", headers=hdr_a, json={"experiment_name": "secret-exp"}
    ).json()
    tr_a = client.post(
        "/api/v1/llmops/traces",
        headers=hdr_a,
        json={"model": "m", "prompt_text": "confidential A", "output_text": "secret A"},
    ).json()
    cj_a = client.post(
        "/api/v1/cronjobs",
        headers=hdr_a,
        json={"name": "cj-a", "schedule": "0 2 * * *", "command": ["echo", "a"]},
    ).json()

    # Tenant B penetration attempts MUST ALL FAIL / RETURN EMPTY!
    assert client.get("/api/v1/secrets", headers=hdr_b).json()["items"] == []
    assert (
        client.post("/api/v1/secrets/redact", headers=hdr_b, json={"text": secret_a}).json()[
            "redaction_count"
        ]
        == 0
    )
    assert client.delete("/api/v1/secrets/HF_TOKEN", headers=hdr_b).status_code == 404
    assert client.get("/api/v1/volumes", headers=hdr_b).json()["items"] == []
    assert (
        client.post(f"/api/v1/volumes/{vol_a['id']}/snapshot", headers=hdr_b, json={}).status_code
        == 404
    )
    assert client.delete(f"/api/v1/volumes/{vol_a['id']}", headers=hdr_b).status_code == 404
    assert (
        client.post(f"/api/v1/quick/runs/{run_a['id']}/clone", headers=hdr_b, json={}).status_code
        == 404
    )
    assert client.get("/api/v1/experiments/runs", headers=hdr_b).json()["items"] == []
    assert (
        client.post(
            f"/api/v1/experiments/runs/{exp_a['id']}/metrics",
            headers=hdr_b,
            json={"step": 1, "values": {"loss": 1.0}},
        ).status_code
        == 404
    )
    assert client.get("/api/v1/llmops/traces", headers=hdr_b).json()["items"] == []
    assert (
        client.post(
            f"/api/v1/llmops/traces/{tr_a['id']}/feedback", headers=hdr_b, json={"rating": "down"}
        ).status_code
        == 404
    )
    assert client.post(f"/api/v1/cronjobs/{cj_a['id']}/trigger", headers=hdr_b).status_code == 404
    assert client.post("/api/v1/dr/export", headers=hdr_b).json()["bundle"]["record_count"] == 0

    # Strict CSP headers verified on all public HTML surfaces
    for html_path in ("/ui", "/status", "/api/v1/extensions/docs"):
        resp = client.get(html_path)
        assert resp.status_code == 200
        assert "frame-ancestors 'none'" in resp.headers.get("content-security-policy", "")

    # Concurrent Load Benchmark: 80 concurrent requests with 0 errors
    latencies: list[float] = []

    def _hit(idx: int) -> int:
        t0 = time.perf_counter()
        if idx % 3 == 0:
            r = client.get("/version")
        elif idx % 3 == 1:
            r = client.post(
                "/api/v1/capacity/roi-plan",
                headers=hdr_a,
                json={
                    "gpu_sku": "NVIDIA-H100-80GB",
                    "gpu_count": 8,
                    "expected_utilization_pct": 80.0,
                },
            )
        else:
            r = client.post(
                "/api/v1/guardrails/tools/evaluate",
                headers=hdr_a,
                json={"tool_name": "search_docs", "arguments": {"q": f"query-{idx}"}},
            )
        latencies.append((time.perf_counter() - t0) * 1000.0)
        return r.status_code

    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
        statuses = list(pool.map(_hit, range(80)))
    assert all(s == 200 for s in statuses), statuses
    latencies.sort()
    p95_ms = latencies[int(len(latencies) * 0.95)]
    assert p95_ms < 2500.0, f"P95 latency too high: {p95_ms:.1f}ms"


def test_v3_3_sdk_mcp_and_cli_parity(h):
    init_platform_extensions(h.dsn)
    app = create_app(
        h.service, h.db.run, "v33-sdk-cursor-secret-over-32-bytes-long", profile="local"
    )
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="error"))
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
            assert ver["version"].startswith(("3.", "4."))
            for feat in (
                "anthropic_native_sse_streaming",
                "multimodal_audio_whisper_and_image_flux_gateway",
                "autonomous_background_reconciler_daemon",
                "enterprise_grafana_v3_observability_and_cross_tenant_hardening",
            ):
                assert feat in ver["features"]

            mcp = GpuCloudMcpServer(sdk)
            r_rec = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": "gpu_reconciler_status", "arguments": {}},
                }
            )
            assert r_rec is not None and r_rec["result"]["isError"] is False
            r_img = mcp.handle_request(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "gpu_generate_image",
                        "arguments": {"prompt": "H100 cluster"},
                    },
                }
            )
            assert r_img is not None and r_img["result"]["isError"] is False

        runner = CliRunner()
        r_cli = runner.invoke(
            cli_app, ["--url", base_url, "--api-key", h.operator, "reconciler", "run-once"]
        )
        assert r_cli.exit_code == 0 and '"cycles_total": 1' in r_cli.output
    finally:
        server.should_exit = True
        thread.join(timeout=5)
