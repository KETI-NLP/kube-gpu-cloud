"""End-to-end tests for v1.1.0 milestones:
1) Fair-Share elastic borrowing/reclaim + budget 80%/95% webhook alerts,
2) OpenAI-compatible inference gateway (/v1/models, /v1/chat/completions, /v1/embeddings) + token metering + Scale-to-Zero,
3) DCGM GPU Health/XID detector + self-healing checkpoint evacuation,
4) Helm v1.1.0 chart lint & render."""

from __future__ import annotations

import hashlib
import hmac
import http.server
import json
import shutil
import subprocess
import threading
import time
from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.bootstrap import OTHER_PROJECT, PROJECT, TENANT
from gpu_platform.application.fair_share import (
    compute_fair_share,
    deliver_budget_alerts,
    evaluate_budget_alerts,
    reclaim_borrowed_gpus,
    reset_alert_dedup_cache,
)
from gpu_platform.application.gpu_health import evaluate_dcgm_health, heal_unhealthy_nodes
from gpu_platform.application.scheduler import Scheduler
from gpu_platform.transport.api import create_app
from gpu_platform.transport.openai_gateway import ModelBackend, ScaleToZeroTracker

REPO = Path(__file__).resolve().parents[1]


def _find_helm() -> str | None:
    helm = shutil.which("helm")
    if helm:
        return helm
    local = REPO / ".local/regression-evidence/helm-lws-acceptance.ds5NrtF5/linux-amd64/helm"
    return str(local) if local.exists() else None


def test_fair_share_borrow_reclaim_and_budget_webhook_alerts(h):
    reset_alert_dedup_cache()

    # Configure guaranteed quotas: tenant cap=4, PROJECT=1 (will borrow 2nd GPU!), OTHER_PROJECT=2
    with psycopg.connect(h.dsn, autocommit=True) as conn:
        conn.execute(
            "UPDATE control.quota_buckets SET gpu_cap=4 WHERE scope_type IN ('physical','tenant','pool','principal')"
        )
        conn.execute(
            "UPDATE control.quota_buckets SET gpu_cap=2 WHERE scope_type='project' AND scope_id=%s",
            (str(PROJECT),),
        )
        conn.execute(
            "UPDATE control.quota_buckets SET gpu_cap=2 WHERE scope_type='project' AND scope_id=%s",
            (str(OTHER_PROJECT),),
        )

    # Submit two 1-GPU workloads in PROJECT and admit both to Bound/Running
    w_ids: list[str] = []
    for idx in range(2):
        r = h.client.post(
            "/api/v1/workloads",
            json={"project_id": str(PROJECT)},
            headers={**h.headers, "Idempotency-Key": f"fs-borrow-{idx}"},
        )
        assert r.status_code in {200, 201, 202}
        w_ids.append(r.json()["workload_id"])
        time.sleep(0.01)

    while h.worker.once():
        pass
    Scheduler(h.db.uow, h.runtime).tick()
    while h.worker.once():
        pass

    # Lower PROJECT guaranteed cap to 1 so PROJECT is now borrowing 1 GPU over-quota while OTHER_PROJECT has 2 idle
    with psycopg.connect(h.dsn, autocommit=True) as conn:
        conn.execute(
            "UPDATE control.quota_buckets SET gpu_cap=1 WHERE scope_type='project' AND scope_id=%s",
            (str(PROJECT),),
        )
        att0 = conn.execute(
            "SELECT id FROM control.attempts WHERE workload_id=%s", (w_ids[0],)
        ).fetchone()[0]
        body = json.dumps({"step": 2, "uri": "pvc://fs-ckpt-0"})
        body_hash = hashlib.sha256(body.encode()).hexdigest()
        conn.execute(
            """
            INSERT INTO control.checkpoints(id, workload_id, state, body, body_hash, completed_at)
            VALUES (%s, %s, 'Complete', %s::jsonb, %s, clock_timestamp())
            """,
            (att0, w_ids[0], body, body_hash),
        )

    # API endpoint GET /api/v1/fair-share reports exact borrowed=1, idle_guaranteed=2
    r_fs = h.client.get("/api/v1/fair-share", headers=h.headers)
    assert r_fs.status_code == 200
    fs = r_fs.json()
    by_proj = {p["project_id"]: p for p in fs["projects"]}
    assert by_proj[str(PROJECT)]["used_gpu"] == 2
    assert by_proj[str(PROJECT)]["borrowed_gpu"] == 1
    assert by_proj[str(OTHER_PROJECT)]["idle_guaranteed_gpu"] == 2
    assert fs["cluster_borrowable_gpus"] == 2

    # OTHER_PROJECT reclaims 1 guaranteed GPU from borrowing donor PROJECT (checkpoint-safe!)
    reclaim = reclaim_borrowed_gpus(
        h.db.uow,
        h.runtime,
        tenant_id=TENANT,
        requesting_project_id=OTHER_PROJECT,
        needed_gpus=1,
        require_checkpoint=True,
    )
    assert reclaim["satisfied"] is True
    assert reclaim["reclaimed_gpus"] == 1
    assert reclaim["donor_projects"] == [str(PROJECT)]
    assert reclaim["preempted"][0]["workload_id"] == w_ids[0]
    assert reclaim["preempted"][0]["resume_ready"] is True

    # Drain Stop -> PROJECT drops cleanly from 2 GPUs to 1 GPU (no longer borrowing!)
    while h.worker.once():
        pass
    after = compute_fair_share(h.db.uow, tenant_id=TENANT)
    after_proj = {p["project_id"]: p for p in after["projects"]}
    assert after_proj[str(PROJECT)]["used_gpu"] == 1
    assert after_proj[str(PROJECT)]["borrowed_gpu"] == 0

    # Budget alert webhook delivery + HMAC signature + deduplication
    captured: list[tuple[bytes, str]] = []

    class _Hook(http.server.BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802
            n = int(self.headers.get("Content-Length", "0"))
            captured.append(
                (self.rfile.read(n), self.headers.get("X-GPU-Platform-Signature-256", ""))
            )
            self.send_response(200)
            self.end_headers()

        def log_message(self, _fmt, *_args):
            return

    server = http.server.HTTPServer(("127.0.0.1", 0), _Hook)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        sample_alerts = [
            {
                "project_id": str(PROJECT),
                "severity": "critical",
                "threshold_pct": 95,
                "utilization_pct": 96.4,
                "charged_microcredits": 9640,
                "granted_microcredits": 10000,
                "remaining_microcredits": 360,
            }
        ]
        res1 = deliver_budget_alerts(
            sample_alerts,
            webhook_url=f"http://127.0.0.1:{port}/slack",
            hmac_secret="budget-secret",
        )
        assert res1["dispatched"] == 1 and res1["webhook_status"] == 200
        assert len(captured) == 1
        raw_body, sig = captured[0]
        expected = "sha256=" + hmac.new(b"budget-secret", raw_body, hashlib.sha256).hexdigest()
        assert sig == expected
        # Second delivery for same (project, threshold) is deduplicated
        res2 = deliver_budget_alerts(
            sample_alerts,
            webhook_url=f"http://127.0.0.1:{port}/slack",
            hmac_secret="budget-secret",
        )
        assert res2["dispatched"] == 0
        # Live DB query executes cleanly without schema errors
        assert isinstance(evaluate_budget_alerts(h.db.uow, tenant_id=TENANT), list)
    finally:
        server.shutdown()
        server.server_close()


def test_openai_gateway_chat_streaming_embeddings_and_scale_to_zero(h):
    class _MockLlmHandler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802
            n = int(self.headers.get("Content-Length", "0"))
            req = json.loads(self.rfile.read(n).decode())
            if self.path == "/v1/chat/completions" and req.get("stream"):
                chunks = [
                    'data: {"id":"cmpl-1","object":"chat.completion.chunk","choices":[{"delta":{"content":"Hello "}}]}\n\n',
                    'data: {"id":"cmpl-1","object":"chat.completion.chunk","choices":[{"delta":{"content":"GPU"}}],"usage":{"prompt_tokens":12,"completion_tokens":4}}\n\n',
                    "data: [DONE]\n\n",
                ]
                raw = "".join(chunks).encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
            elif self.path == "/v1/chat/completions":
                out = {
                    "id": "chatcmpl-test-1",
                    "object": "chat.completion",
                    "model": req["model"],
                    "choices": [{"index": 0, "message": {"role": "assistant", "content": "9.0"}}],
                    "usage": {"prompt_tokens": 500, "completion_tokens": 200, "total_tokens": 700},
                }
                raw = json.dumps(out).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)
            elif self.path == "/v1/embeddings":
                out = {
                    "object": "list",
                    "data": [{"object": "embedding", "index": 0, "embedding": [0.1, 0.2, 0.3]}],
                    "model": req["model"],
                    "usage": {"prompt_tokens": 1000, "total_tokens": 1000},
                }
                raw = json.dumps(out).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

        def log_message(self, _fmt, *_args):
            return

    server = http.server.HTTPServer(("127.0.0.1", 0), _MockLlmHandler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()

    woken: list[str] = []
    scaled_down: list[str] = []
    tracker = ScaleToZeroTracker(
        {
            "qwen-72b": ModelBackend(
                model_id="qwen-72b",
                upstream_url=f"http://127.0.0.1:{port}",
                microcredits_per_1k_prompt=20,
                microcredits_per_1k_completion=60,
                replicas=0,  # Starts Scaled-to-Zero!
            )
        },
        idle_timeout_seconds=60.0,
        wake_hook=lambda b: woken.append(b.model_id) or True,
        scale_down_hook=lambda b: scaled_down.append(b.model_id) or True,
    )
    app = create_app(
        h.service,
        h.db.run,
        "test-cursor-secret-that-is-over-32-bytes",
        openai_tracker=tracker,
    )
    try:
        with TestClient(app) as client:
            # 1) Unauthenticated rejected
            assert client.get("/v1/models").status_code == 401
            # 2) Authenticated model list shows replicas=0
            r_models = client.get("/v1/models", headers=h.headers)
            assert r_models.status_code == 200
            assert r_models.json()["data"][0]["id"] == "qwen-72b"
            assert r_models.json()["data"][0]["gpu_platform"]["replicas"] == 0

            # 3) First chat completion wakes model 0 -> 1 and meters tokens + microcredits
            r_chat = client.post(
                "/v1/chat/completions",
                json={"model": "qwen-72b", "messages": [{"role": "user", "content": "3*3?"}]},
                headers=h.headers,
            )
            assert r_chat.status_code == 200
            assert woken == ["qwen-72b"]
            assert r_chat.json()["choices"][0]["message"]["content"] == "9.0"
            assert r_chat.headers["x-gpu-platform-prompt-tokens"] == "500"
            assert r_chat.headers["x-gpu-platform-completion-tokens"] == "200"
            assert int(r_chat.headers["x-gpu-platform-estimated-microcredits"]) == 22

            # 4) Streaming chat completion (SSE passthrough + token counting)
            r_stream = client.post(
                "/v1/chat/completions",
                json={
                    "model": "qwen-72b",
                    "stream": True,
                    "messages": [{"role": "user", "content": "hi"}],
                },
                headers=h.headers,
            )
            assert r_stream.status_code == 200
            assert "text/event-stream" in r_stream.headers["content-type"]
            assert "data: [DONE]" in r_stream.text

            # 5) Embeddings endpoint
            r_emb = client.post(
                "/v1/embeddings",
                json={"model": "qwen-72b", "input": "gpu platform"},
                headers=h.headers,
            )
            assert r_emb.status_code == 200
            assert r_emb.headers["x-gpu-platform-prompt-tokens"] == "1000"
            assert r_emb.headers["x-gpu-platform-estimated-microcredits"] == "20"

            # 6) Prometheus /metrics exposes OpenAI request + prompt/completion token counters
            r_m = client.get("/metrics")
            assert "gpu_platform_openai_requests_total 3" in r_m.text
            assert 'gpu_platform_openai_tokens_total{type="prompt"} 1512' in r_m.text
            assert 'gpu_platform_openai_tokens_total{type="completion"} 204' in r_m.text

            # 7) Idle timeout triggers automatic Scale-to-Zero (1 -> 0)
            reclaimed = tracker.reconcile_idle(now=time.monotonic() + 120.0)
            assert reclaimed == ["qwen-72b"]
            assert scaled_down == ["qwen-72b"]
            assert tracker.stats()["scaled_to_zero_models"] == 1
    finally:
        server.shutdown()
        server.server_close()


def test_dcgm_xid_health_detection_and_self_healing_evacuation(h):
    healthy_metrics = (
        'DCGM_FI_DEV_XID_ERRORS{gpu="0",UUID="GPU-aaa",Hostname="workstation1"} 0\n'
        'DCGM_FI_DEV_ECC_DBE_VOL_TOTAL{gpu="0",UUID="GPU-aaa",Hostname="workstation1"} 0\n'
        'DCGM_FI_DEV_GPU_TEMP{gpu="0",UUID="GPU-aaa",Hostname="workstation1"} 62\n'
    )
    ok = evaluate_dcgm_health(healthy_metrics)
    assert ok["healthy"] is True and ok["cordon_recommended"] is False

    faulty_metrics = (
        'DCGM_FI_DEV_XID_ERRORS{gpu="0",UUID="GPU-aaa",Hostname="gpu-node-01"} 79\n'
        'DCGM_FI_DEV_ECC_DBE_VOL_TOTAL{gpu="1",UUID="GPU-bbb",Hostname="gpu-node-02"} 2\n'
        'DCGM_FI_DEV_GPU_TEMP{gpu="1",UUID="GPU-bbb",Hostname="gpu-node-02"} 95\n'
    )
    bad = evaluate_dcgm_health(faulty_metrics)
    assert bad["healthy"] is False
    assert bad["unhealthy_nodes"] == ["gpu-node-01", "gpu-node-02"]
    assert {i["code"] for i in bad["issues"]} == {"XID_79", "ECC_DBE", "THERMAL_EMERGENCY"}

    # Operator API enforces admin RBAC
    assert (
        h.client.post(
            "/api/v1/gpu-health/evaluate",
            json={"metrics_text": faulty_metrics},
            headers=h.headers,
        ).status_code
        == 403
    )
    r_op = h.client.post(
        "/api/v1/gpu-health/evaluate",
        json={"metrics_text": faulty_metrics},
        headers={"Authorization": f"Bearer {h.operator}"},
    )
    assert r_op.status_code == 200
    assert r_op.json()["cordon_recommended"] is True

    # End-to-end Self-Healing: submit + admit + checkpoint workload, then trigger heal_unhealthy_nodes
    r_sub = h.client.post(
        "/api/v1/workloads",
        json={"project_id": str(PROJECT)},
        headers={**h.headers, "Idempotency-Key": f"heal-{uuid4().hex[:8]}"},
    )
    wid = r_sub.json()["workload_id"]
    while h.worker.once():
        pass
    Scheduler(h.db.uow, h.runtime).tick()
    while h.worker.once():
        pass
    with psycopg.connect(h.dsn, autocommit=True) as conn:
        att = conn.execute(
            "SELECT id FROM control.attempts WHERE workload_id=%s", (wid,)
        ).fetchone()[0]
        body = json.dumps({"step": 2, "uri": "pvc://heal-ckpt"})
        bhash = hashlib.sha256(body.encode()).hexdigest()
        conn.execute(
            "INSERT INTO control.checkpoints(id, workload_id, state, body, body_hash, completed_at) "
            "VALUES (%s, %s, 'Complete', %s::jsonb, %s, clock_timestamp())",
            (att, wid, body, bhash),
        )

    cordoned: list[tuple[str, str]] = []
    heal = heal_unhealthy_nodes(
        h.db.uow,
        h.runtime,
        tenant_id=TENANT,
        metrics_text=faulty_metrics,
        cordon_fn=lambda node, reason: cordoned.append((node, reason)) or True,
        evacuate_gpus=1,
        require_checkpoint=True,
    )
    assert heal["actions_taken"] is True
    assert set(heal["cordoned_nodes"]) == {"gpu-node-01", "gpu-node-02"}
    assert heal["evacuated_gpus"] == 1
    assert heal["resume_manifest"][0]["workload_id"] == wid
    assert heal["resume_manifest"][0]["checkpoint_hash"] == bhash
    assert heal["resume_manifest"][0]["resume_ready"] is True

    while h.worker.once():
        pass
    with psycopg.connect(h.dsn) as conn:
        state = conn.execute(
            "SELECT r.state FROM control.reservations r JOIN control.attempts a ON a.id=r.attempt_id WHERE a.workload_id=%s",
            (wid,),
        ).fetchone()[0]
    assert state == "Released"


def test_v1_1_helm_chart_renders_openai_gateway_and_budget_alert_env(tmp_path):
    helm = _find_helm()
    if helm is None:
        pytest.skip("helm binary unavailable")
    lint = subprocess.run(
        [helm, "lint", str(REPO / "deploy/gpu-platform")], capture_output=True, text=True
    )
    assert lint.returncode == 0, lint.stdout + lint.stderr

    vals = tmp_path / "v11.json"
    vals.write_text(
        json.dumps(
            {
                "controlPlane": {
                    "api": {
                        "openaiGateway": {
                            "backendsJson": '[{"model_id":"llama-3","upstream_url":"http://vllm:8000"}]',
                            "scaleToZeroIdleSeconds": 600,
                        },
                        "budgetAlerts": {"webhookUrl": "https://hooks.slack.com/services/T/B/X"},
                    }
                }
            }
        )
    )
    rendered = subprocess.check_output(
        [helm, "template", "gp-v11", str(REPO / "deploy/gpu-platform"), "-f", str(vals)],
        text=True,
    )
    assert "name: GPU_PLATFORM_OPENAI_BACKENDS_JSON" in rendered
    assert "name: GPU_PLATFORM_SCALE_TO_ZERO_IDLE_S" in rendered
    assert 'value: "600"' in rendered
    assert "name: GPU_PLATFORM_BUDGET_WEBHOOK_URL" in rendered
