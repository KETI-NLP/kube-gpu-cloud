"""End-to-end tests for v1.4.0 5-axis complete upgrade:
1) Auth: Scoped API Keys (gp_sk_...) create/verify/rotate/revoke + OpenAI key auth + Operator CIDR guard,
2) Security: Container image supply-chain policy gate + OpenAI PII/secret guardrail (redact & block),
3) Monitoring/FinOps: GPU efficiency right-sizing (MIG savings) advisor + live SLO/Error Budget report,
4) Operations: Maintenance Window graceful checkpoint drain + HMAC-signed Outbound Event Webhook Hub,
5) Usability: Verified Blueprint App Store cost simulator + upgraded All-in-One /ui Console + Helm v1.4.0."""

from __future__ import annotations

import hashlib
import hmac
import http.server
import json
import shutil
import subprocess
import threading
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.bootstrap import PROJECT, TENANT
from gpu_platform.application.api_keys import is_ip_in_allowlist
from gpu_platform.application.ops_hub import MaintenanceWindowManager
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


def test_scoped_api_keys_rotation_revocation_openai_auth_and_cidr_guard(h):
    # CIDR allowlist unit verification
    assert is_ip_in_allowlist("10.24.0.5", cidrs_csv="10.0.0.0/8,127.0.0.1/32") is True
    assert is_ip_in_allowlist("203.0.113.9", cidrs_csv="10.0.0.0/8,127.0.0.1/32") is False

    tracker = ScaleToZeroTracker(
        {"qwen-7b": ModelBackend(model_id="qwen-7b", upstream_url="http://127.0.0.1:9", replicas=1)}
    )
    app = create_app(
        h.service,
        h.db.run,
        "test-cursor-secret-that-is-over-32-bytes",
        openai_tracker=tracker,
    )
    with TestClient(app) as client:
        # 1) Create an inference:only scoped API key
        r_new = client.post(
            "/api/v1/api-keys",
            json={"name": "chatbot-backend", "scopes": ["inference:only"], "ttl_days": 14},
            headers=h.headers,
        )
        assert r_new.status_code == 201
        created = r_new.json()
        raw_key = created["api_key"]
        assert raw_key.startswith("gp_sk_")

        # 2) Listing never leaks plaintext secret
        listed = client.get("/api/v1/api-keys", headers=h.headers).json()["items"]
        assert len(listed) == 1 and "api_key" not in listed[0]

        # 3) Scoped key authenticates directly on /v1/models without user OIDC token!
        key_hdr = {"Authorization": f"Bearer {raw_key}"}
        assert client.get("/v1/models", headers=key_hdr).status_code == 200

        # 4) Rotate key -> old key immediately returns 401, new key returns 200
        r_rot = client.post(f"/api/v1/api-keys/{created['id']}/rotate", headers=h.headers)
        assert r_rot.status_code == 200
        new_key = r_rot.json()["api_key"]
        assert client.get("/v1/models", headers=key_hdr).status_code == 401
        assert (
            client.get("/v1/models", headers={"Authorization": f"Bearer {new_key}"}).status_code
            == 200
        )

        # 5) Revoke rotated key -> 401
        assert (
            client.post(
                f"/api/v1/api-keys/{r_rot.json()['id']}/revoke", headers=h.headers
            ).status_code
            == 200
        )
        assert (
            client.get("/v1/models", headers={"Authorization": f"Bearer {new_key}"}).status_code
            == 401
        )


def test_image_supply_chain_policy_and_openai_pii_secret_guardrail(h):
    # 1) Container image supply-chain policy checks
    r_ok = h.client.post(
        "/api/v1/security/image-policy/evaluate",
        json={
            "image": "ghcr.io/gpu-platform/pytorch@sha256:" + "a" * 64,
            "require_digest": True,
        },
        headers=h.headers,
    )
    assert r_ok.status_code == 200 and r_ok.json()["allowed"] is True

    r_bad = h.client.post(
        "/api/v1/security/image-policy/evaluate",
        json={"image": "docker.io/untrusted/miner:latest", "require_digest": True},
        headers=h.headers,
    )
    assert r_bad.status_code == 200
    bad = r_bad.json()
    assert bad["allowed"] is False
    assert "RegistryNotAllowed" in bad["violations"]
    assert "MutableLatestTagForbidden" in bad["violations"]
    assert "ImmutableDigestRequired" in bad["violations"]

    # 2) OpenAI PII/Secret Guardrail: redact mode masks secrets before forwarding to upstream LLM!
    seen_prompt: list[str] = []

    class _EchoLlm(http.server.BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802
            n = int(self.headers.get("Content-Length", "0"))
            req = json.loads(self.rfile.read(n).decode())
            seen_prompt.append(req["messages"][0]["content"])
            out = {
                "id": "cmpl-guard",
                "object": "chat.completion",
                "choices": [{"index": 0, "message": {"role": "assistant", "content": "ok"}}],
                "usage": {"prompt_tokens": 20, "completion_tokens": 5, "total_tokens": 25},
            }
            raw = json.dumps(out).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def log_message(self, _fmt, *_args):
            return

    srv = http.server.HTTPServer(("127.0.0.1", 0), _EchoLlm)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        tracker = ScaleToZeroTracker(
            {
                "safe-llm": ModelBackend(
                    model_id="safe-llm", upstream_url=f"http://127.0.0.1:{port}", replicas=1
                )
            }
        )
        leaky_msg = "My AWS key is AKIA1234567890ABCDEF and email is alice@corp.example.com"

        # Redact mode masks both AWS key and email before upstream ever sees them!
        app_redact = create_app(
            h.service,
            h.db.run,
            "test-cursor-secret-that-is-over-32-bytes",
            openai_tracker=tracker,
            pii_guardrail_mode="redact",
        )
        with TestClient(app_redact) as client:
            r = client.post(
                "/v1/chat/completions",
                json={"model": "safe-llm", "messages": [{"role": "user", "content": leaky_msg}]},
                headers=h.headers,
            )
            assert r.status_code == 200
            assert "aws_access_key" in r.headers["x-gpu-platform-guardrail-findings"]
            assert "email" in r.headers["x-gpu-platform-guardrail-findings"]
            assert "AKIA1234567890ABCDEF" not in seen_prompt[0]
            assert "[REDACTED:AWS_KEY]" in seen_prompt[0]
            assert "[REDACTED:EMAIL]" in seen_prompt[0]
            assert "gpu_platform_guardrail_redactions_total 1" in client.get("/metrics").text

        # Block mode rejects prompt outright with HTTP 400
        app_block = create_app(
            h.service,
            h.db.run,
            "test-cursor-secret-that-is-over-32-bytes",
            openai_tracker=tracker,
            pii_guardrail_mode="block",
        )
        with TestClient(app_block) as client:
            r_blk = client.post(
                "/v1/chat/completions",
                json={"model": "safe-llm", "messages": [{"role": "user", "content": leaky_msg}]},
                headers=h.headers,
            )
            assert r_blk.status_code == 400
            assert r_blk.json()["error"]["code"] == "pii_secret_blocked"
    finally:
        srv.shutdown()
        srv.server_close()


def test_finops_gpu_efficiency_advisor_and_live_slo_error_budget_report(h):
    # 1) FinOps advisor spots H100 using only 6 GiB VRAM & 12% SM -> recommends MIG 1g.10gb!
    r_fin = h.client.post(
        "/api/v1/finops/efficiency",
        json={
            "samples": [
                {
                    "workload_id": "w-underused",
                    "project_id": str(PROJECT),
                    "gpu_sku": "NVIDIA-H100-80GB",
                    "allocated_gpus": 1,
                    "avg_sm_util_pct": 12.0,
                    "peak_vram_gib": 6.5,
                    "duration_hours": 10.0,
                },
                {
                    "workload_id": "w-healthy",
                    "project_id": str(PROJECT),
                    "gpu_sku": "NVIDIA-H100-80GB",
                    "allocated_gpus": 2,
                    "avg_sm_util_pct": 91.0,
                    "peak_vram_gib": 72.0,
                    "duration_hours": 10.0,
                },
            ]
        },
        headers=h.headers,
    )
    assert r_fin.status_code == 200
    fin = r_fin.json()
    assert len(fin["recommendations"]) == 1
    rec = fin["recommendations"][0]
    assert rec["workload_id"] == "w-underused"
    assert "MIG 1g.10gb" in rec["recommendation"]
    assert rec["estimated_savings_microcredits"] > 100_000

    # 2) Live SLO & Error Budget report reflects clean 100% availability
    r_slo = h.client.get("/api/v1/monitoring/slo", headers=h.headers)
    assert r_slo.status_code == 200
    slo = r_slo.json()
    assert slo["slo_healthy"] is True
    assert slo["availability_observed"] == 1.0
    assert slo["error_budget_remaining_pct"] == 100.0


def test_maintenance_window_graceful_drain_and_event_webhook_hub(h):
    op_hdr = {"Authorization": f"Bearer {h.operator}"}

    # 1) Schedule maintenance window (non-admin denied 403)
    assert (
        h.client.post(
            "/api/v1/ops/maintenance-windows",
            json={
                "node": "workstation1",
                "start_at": "2026-12-09T02:00:00Z",
                "end_at": "2026-12-09T04:00:00Z",
            },
            headers=h.headers,
        ).status_code
        == 403
    )
    r_win = h.client.post(
        "/api/v1/ops/maintenance-windows",
        json={
            "node": "workstation1",
            "start_at": "2026-12-09T02:00:00Z",
            "end_at": "2026-12-09T04:00:00Z",
            "reason": "CUDA driver upgrade",
        },
        headers=op_hdr,
    )
    assert r_win.status_code == 201
    win_id = r_win.json()["id"]

    # Submit + admit + checkpoint a workload, then execute graceful maintenance drain!
    wid = h.client.post(
        "/api/v1/workloads",
        json={"project_id": str(PROJECT)},
        headers={**h.headers, "Idempotency-Key": "maint-drain-1"},
    ).json()["workload_id"]
    while h.worker.once():
        pass
    Scheduler(h.db.uow, h.runtime).tick()
    while h.worker.once():
        pass
    with psycopg.connect(h.dsn, autocommit=True) as conn:
        att = conn.execute(
            "SELECT id FROM control.attempts WHERE workload_id=%s", (wid,)
        ).fetchone()[0]
        body = json.dumps({"step": 2, "uri": "pvc://maint-ckpt"})
        bhash = hashlib.sha256(body.encode()).hexdigest()
        conn.execute(
            "INSERT INTO control.checkpoints(id, workload_id, state, body, body_hash, completed_at) "
            "VALUES (%s, %s, 'Complete', %s::jsonb, %s, clock_timestamp())",
            (att, wid, body, bhash),
        )

    mm: MaintenanceWindowManager = h.app.state.maintenance_manager
    cordoned: list[str] = []
    drain = mm.execute_graceful_drain(
        win_id,
        uow_factory=h.db.uow,
        runtime=h.runtime,
        tenant_id=TENANT,
        cordon_fn=lambda node, _r: cordoned.append(node) or True,
    )
    assert drain["cordoned"] is True and cordoned == ["workstation1"]
    assert drain["evacuated_gpus"] == 1
    assert drain["window"]["state"] == "Completed"

    # 2) Outbound Event Webhook Hub with topic filtering + HMAC-SHA256 verification
    events_rx: list[tuple[bytes, str, str]] = []

    class _Rx(http.server.BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802
            n = int(self.headers.get("Content-Length", "0"))
            events_rx.append(
                (
                    self.rfile.read(n),
                    self.headers.get("X-GPU-Platform-Event", ""),
                    self.headers.get("X-GPU-Platform-Signature-256", ""),
                )
            )
            self.send_response(200)
            self.end_headers()

        def log_message(self, _fmt, *_args):
            return

    srv = http.server.HTTPServer(("127.0.0.1", 0), _Rx)
    port = srv.server_address[1]
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        r_sub = h.client.post(
            "/api/v1/ops/webhooks",
            json={
                "url": f"http://127.0.0.1:{port}/hook",
                "topics": ["maintenance.drain", "gpu.xid_fault"],
                "hmac_secret": "hub-secret-1",
            },
            headers=op_hdr,
        )
        assert r_sub.status_code == 201
        r_pub = h.client.post(
            "/api/v1/ops/webhooks/publish",
            json={"topic": "maintenance.drain", "payload": {"node": "workstation1"}},
            headers=op_hdr,
        )
        assert r_pub.status_code == 200
        assert r_pub.json()["delivered"] == 1
        raw, topic_hdr, sig_hdr = events_rx[0]
        assert topic_hdr == "maintenance.drain"
        assert sig_hdr == "sha256=" + hmac.new(b"hub-secret-1", raw, hashlib.sha256).hexdigest()
    finally:
        srv.shutdown()
        srv.server_close()


def test_blueprint_app_store_all_in_one_ui_and_helm_v1_4(h, tmp_path):
    # 1) Blueprint catalog & Peak vs Off-Peak/Spot cost simulation
    r_bps = h.client.get("/api/v1/blueprints", headers=h.headers)
    assert r_bps.status_code == 200
    ids = {b["id"] for b in r_bps.json()["items"]}
    assert {"pytorch-ddp-lora", "vllm-qwen-72b-serving", "jupyterlab-mig-dev"}.issubset(ids)

    r_prev = h.client.post(
        "/api/v1/blueprints/pytorch-ddp-lora/preview", json={}, headers=h.headers
    )
    assert r_prev.status_code == 200
    cmp = r_prev.json()["cost_comparison"]
    assert cmp["off_peak_spot_microcredits"] < cmp["weekday_peak_microcredits"]
    assert cmp["savings_pct"] > 50.0

    # 2) All-in-One /ui Console exposes all v1.1-v1.4 interactive widgets
    r_ui = h.client.get("/ui")
    assert r_ui.status_code == 200
    for widget_id in [
        "launchWsBtn",
        "downloadCsvBtn",
        "quoteMigBtn",
        "createKeyBtn",
        "previewBpBtn",
        "sloBadge",
        "oidcLoginBtn",
        "loadAuditBtn",
    ]:
        assert widget_id in r_ui.text

    # 3) Helm v1.4.0 chart lint + render security env vars
    helm = _find_helm()
    if helm is None:
        pytest.skip("helm binary unavailable")
    lint = subprocess.run(
        [helm, "lint", str(REPO / "deploy/gpu-platform")], capture_output=True, text=True
    )
    assert lint.returncode == 0, lint.stdout + lint.stderr
    vals = tmp_path / "v14.json"
    vals.write_text(
        json.dumps(
            {
                "controlPlane": {
                    "api": {
                        "security": {
                            "allowedRegistries": "ghcr.io/my-org/,nvcr.io/nvidia/",
                            "piiGuardrailMode": "block",
                            "adminAllowedCidrs": "10.0.0.0/8",
                        }
                    }
                }
            }
        )
    )
    rendered = subprocess.check_output(
        [helm, "template", "gp-v14", str(REPO / "deploy/gpu-platform"), "-f", str(vals)],
        text=True,
    )
    assert "name: GPU_PLATFORM_ALLOWED_REGISTRIES" in rendered
    assert "name: GPU_PLATFORM_PII_GUARDRAIL_MODE" in rendered
    assert 'value: "block"' in rendered
    assert "name: GPU_PLATFORM_ADMIN_ALLOWED_CIDRS" in rendered
