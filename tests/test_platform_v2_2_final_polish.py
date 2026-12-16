"""Tests for v2.2 polish: W3C traceparent + OTLP export, tamper-evident SIEM audit chain,
browser OIDC SSO /ui config, checkpoint-safe preemption, and multi-cluster gpuctl cluster fleet."""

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
from uuid import UUID

import psycopg
import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.bootstrap import PROJECT, TENANT
from gpu_platform.application.preemption import preempt_for_capacity, select_preemption_victims
from gpu_platform.application.scheduler import Scheduler
from gpu_platform.transport.api import create_app
from gpu_platform.transport.audit_sink import (
    canonical_audit_chain,
    deliver_siem_batch,
    verify_audit_chain,
)
from gpu_platform.transport.tracing import OtlpSpanExporter
from gpu_platform_cli.cluster_preflight import analyze_cluster
from gpu_platform_cli.main import app as cli_app
from typer.testing import CliRunner

REPO = Path(__file__).resolve().parents[1]


def _find_helm() -> str | None:
    helm = shutil.which("helm")
    if helm:
        return helm
    local = REPO / ".local/regression-evidence/helm-lws-acceptance.ds5NrtF5/linux-amd64/helm"
    return str(local) if local.exists() else None


def test_w3c_traceparent_propagation_and_otlp_export(h):
    received_otlp: list[dict] = []
    got_span = threading.Event()

    class _OtlpHandler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802
            n = int(self.headers.get("Content-Length", "0"))
            received_otlp.append(json.loads(self.rfile.read(n).decode()))
            got_span.set()
            self.send_response(200)
            self.end_headers()

        def log_message(self, _fmt, *_args):
            return

    server = http.server.HTTPServer(("127.0.0.1", 0), _OtlpHandler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        exporter = OtlpSpanExporter(endpoint=f"http://127.0.0.1:{port}/v1/traces")
        app = create_app(
            h.service,
            h.db.run,
            "test-cursor-secret-that-is-over-32-bytes",
            span_exporter=exporter,
        )
        incoming_tid = "4bf92f3577b34da6a3ce929d0e0e4736"
        incoming_parent = "00f067aa0ba902b7"
        with TestClient(app) as client:
            r_ok = client.get(
                "/api/v1/me",
                headers={**h.headers, "traceparent": f"00-{incoming_tid}-{incoming_parent}-01"},
            )
            assert r_ok.status_code == 200
            assert r_ok.headers["x-trace-id"] == incoming_tid
            assert r_ok.headers["traceparent"].startswith(f"00-{incoming_tid}-")

            # Error correlation_id must match the W3C trace UUID 1-to-1
            r_err = client.get(
                "/api/v1/me",
                headers={"traceparent": f"00-{incoming_tid}-{incoming_parent}-01"},
            )
            assert r_err.status_code == 401
            assert r_err.json()["error"]["correlation_id"] == str(UUID(hex=incoming_tid))

        assert got_span.wait(timeout=5.0), "OTLP collector did not receive exported span"
        spans = received_otlp[0]["resourceSpans"][0]["scopeSpans"][0]["spans"]
        assert any(
            s["traceId"] == incoming_tid and s["parentSpanId"] == incoming_parent for s in spans
        )
    finally:
        server.shutdown()
        server.server_close()


def test_tamper_evident_audit_chain_export_and_siem_delivery(h, tmp_path):
    # Generate at least one audit row by submitting a workload
    r_sub = h.client.post(
        "/api/v1/workloads",
        json={"project_id": str(PROJECT)},
        headers={**h.headers, "Idempotency-Key": "audit-chain-seed-01"},
    )
    assert r_sub.status_code in {200, 201, 202}

    # Regular non-admin user (alice) must be denied 403
    r_denied = h.client.get("/api/v1/audit/export", headers=h.headers)
    assert r_denied.status_code == 403

    # Operator gets a cryptographically verifiable hash chain
    op_headers = {"Authorization": f"Bearer {h.operator}"}
    r_exp = h.client.get("/api/v1/audit/export?limit=100", headers=op_headers)
    assert r_exp.status_code == 200
    body = r_exp.json()
    assert body["count"] >= 1
    assert r_exp.headers["x-audit-chain-head"] == body["chain_head_sha256"]
    ok, head = verify_audit_chain(body["records"])
    assert ok is True and head == body["chain_head_sha256"]

    # Tampering with a single field invalidates chain verification
    tampered = json.loads(json.dumps(body["records"]))
    tampered[0]["event"]["action"] = "tampered.action"
    ok_bad, _msg = verify_audit_chain(tampered)
    assert ok_bad is False

    # NDJSON format works cleanly too
    r_nd = h.client.get("/api/v1/audit/export?fmt=ndjson", headers=op_headers)
    assert r_nd.status_code == 200
    assert "application/x-ndjson" in r_nd.headers["content-type"]

    # Deliver signed SIEM batch to both webhook and append-only NDJSON file
    captured: dict[str, bytes | str] = {}

    class _SiemHandler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):  # noqa: N802
            n = int(self.headers.get("Content-Length", "0"))
            captured["body"] = self.rfile.read(n)
            captured["sig"] = self.headers.get("X-GPU-Platform-Signature-256", "")
            captured["auth"] = self.headers.get("Authorization", "")
            self.send_response(202)
            self.end_headers()

        def log_message(self, _fmt, *_args):
            return

    server = http.server.HTTPServer(("127.0.0.1", 0), _SiemHandler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        sink_file = tmp_path / "audit.ndjson"
        chained, _ = canonical_audit_chain([r["event"] for r in body["records"]])
        res = deliver_siem_batch(
            chained,
            sink_url=f"http://127.0.0.1:{port}/ingest",
            sink_token="siem-bearer-99",
            hmac_secret="siem-hmac-key",
            sink_file=str(sink_file),
        )
        assert res["delivered_webhook"] is True
        assert res["webhook_status"] == 202
        assert res["delivered_file"] is True
        assert sink_file.read_bytes() == captured["body"]
        expected_sig = (
            "sha256=" + hmac.new(b"siem-hmac-key", captured["body"], hashlib.sha256).hexdigest()
        )
        assert captured["sig"] == expected_sig
        assert captured["auth"] == "Bearer siem-bearer-99"
    finally:
        server.shutdown()
        server.server_close()


def test_ui_browser_oidc_sso_config_and_dynamic_csp(h, monkeypatch):
    # Disabled by default
    r_off = h.client.get("/ui/auth/config")
    assert r_off.status_code == 200
    assert r_off.json() == {"enabled": False}

    # Enabled via env vars -> exposed without secrets + dynamic CSP permits exact issuer origin
    monkeypatch.setenv("GPU_PLATFORM_UI_OIDC_ISSUER", "https://idp.example.com/realms/gpu")
    monkeypatch.setenv("GPU_PLATFORM_UI_OIDC_CLIENT_ID", "gpu-platform-web")
    r_on = h.client.get("/ui/auth/config")
    assert r_on.status_code == 200
    assert r_on.json() == {
        "enabled": True,
        "issuer": "https://idp.example.com/realms/gpu",
        "client_id": "gpu-platform-web",
        "scope": "openid profile email",
    }
    r_ui = h.client.get("/ui")
    assert r_ui.status_code == 200
    assert (
        "connect-src 'self' ws: wss: https://idp.example.com;"
        in r_ui.headers["content-security-policy"]
    )
    assert "oidcLoginBtn" in r_ui.text
    assert "loadAuditBtn" in r_ui.text

    r_ver = h.client.get("/version")
    assert r_ver.status_code == 200
    ver = r_ver.json()
    assert ver["version"].startswith(("1.", "2.", "3.", "4."))
    assert "w3c_tracing_otlp" in ver["features"]
    assert "checkpoint_safe_preemption" in ver["features"]


def test_checkpoint_safe_preemption_protects_uncheckpointed_workloads(h):
    # Submit two 1-GPU workloads and bring both to Bound/Running
    w_ids: list[str] = []
    for idx in range(2):
        r = h.client.post(
            "/api/v1/workloads",
            json={"project_id": str(PROJECT)},
            headers={**h.headers, "Idempotency-Key": f"preempt-w-{idx}"},
        )
        assert r.status_code in {200, 201, 202}
        w_ids.append(r.json()["workload_id"])
        time.sleep(0.01)

    while h.worker.once():
        pass
    Scheduler(h.db.uow, h.runtime).tick()
    while h.worker.once():
        pass

    # Neither has a Complete checkpoint yet -> require_checkpoint=True selects ZERO victims!
    none_eligible = select_preemption_victims(
        h.db.uow, tenant_id=TENANT, needed_gpus=1, require_checkpoint=True
    )
    assert none_eligible == []

    # Record a verified Complete checkpoint ONLY for workload 0
    with psycopg.connect(h.dsn, autocommit=True) as conn:
        att0 = conn.execute(
            "SELECT id FROM control.attempts WHERE workload_id=%s", (w_ids[0],)
        ).fetchone()[0]
        body = json.dumps({"step": 2, "epoch": 1, "uri": "pvc://ckpt-0/step-2"})
        body_hash = hashlib.sha256(body.encode()).hexdigest()
        conn.execute(
            """
            INSERT INTO control.checkpoints(id, workload_id, state, body, body_hash, completed_at)
            VALUES (%s, %s, 'Complete', %s::jsonb, %s, clock_timestamp())
            """,
            (att0, w_ids[0], body, body_hash),
        )

    # Now preemption selects ONLY workload 0, stops it via standard fenced Scheduler.stop()
    result = preempt_for_capacity(
        h.db.uow,
        h.runtime,
        tenant_id=TENANT,
        needed_gpus=1,
        require_checkpoint=True,
    )
    assert result["satisfied"] is True
    assert result["freed_gpus"] == 1
    assert len(result["preempted"]) == 1
    victim = result["preempted"][0]
    assert victim["workload_id"] == w_ids[0]
    assert victim["resume_ready"] is True
    assert victim["checkpoint_hash"] == body_hash

    # Drain Stop delivery -> workload 0's GPU reservation is cleanly Released while workload 1 stays Bound!
    while h.worker.once():
        pass
    with psycopg.connect(h.dsn) as conn:
        states = dict(
            conn.execute(
                """
                SELECT a.workload_id::text, r.state
                FROM control.attempts a JOIN control.reservations r ON r.attempt_id = a.id
                """
            ).fetchall()
        )
    assert states[w_ids[0]] == "Released"
    assert states[w_ids[1]] == "Bound"


def test_multi_cluster_fleet_cli_and_helm_v2_2_env_render(tmp_path, monkeypatch):
    from test_universal_cluster_bootstrap import _eks_8gpu_snapshot

    kc1 = tmp_path / "eks.kubeconfig"
    kc2 = tmp_path / "rke2.kubeconfig"
    kc3 = tmp_path / "broken.kubeconfig"
    for p in (kc1, kc2, kc3):
        p.write_text("apiVersion: v1\nkind: Config\n")

    eks_rep = analyze_cluster(_eks_8gpu_snapshot())
    rke2_snap = _eks_8gpu_snapshot()
    rke2_snap["nodes"] = rke2_snap["nodes"][:1]
    rke2_snap["nodes"][0]["status"]["allocatable"]["nvidia.com/gpu"] = "2"
    rke2_rep = analyze_cluster(rke2_snap)

    def fake_preflight(kc: Path, context=None):
        if kc.name == "eks.kubeconfig":
            return eks_rep
        if kc.name == "rke2.kubeconfig":
            return rke2_rep
        raise RuntimeError("cluster unreachable")

    monkeypatch.setattr("gpu_platform_cli.cluster_bootstrap.run_preflight", fake_preflight)
    runner = CliRunner()
    res = runner.invoke(
        cli_app,
        [
            "cluster",
            "fleet",
            "--target",
            f"{kc1}::prod-eks",
            "--target",
            f"{kc2}::lab-rke2",
            "--target",
            str(kc3),
        ],
    )
    assert res.exit_code == 0, res.output
    data = json.loads(res.output)
    assert data["total_clusters"] == 3
    assert data["ready_clusters"] == 2
    assert data["total_gpus"] == 18
    assert data["ready_gpus"] == 18
    assert data["recommended_cluster"] == "eks.kubeconfig:prod-eks"

    # Also verify table output
    res_tbl = runner.invoke(
        cli_app,
        ["--output", "table", "cluster", "fleet", "--target", f"{kc1}::prod-eks"],
    )
    assert res_tbl.exit_code == 0, res_tbl.output
    assert "eks.kubeconfig:prod-eks" in res_tbl.output

    # Verify Helm chart lints & renders tracing + uiOidc env vars cleanly
    helm = _find_helm()
    if helm is None:
        pytest.skip("helm binary unavailable")
    vals = tmp_path / "v22.json"
    vals.write_text(
        json.dumps(
            {
                "controlPlane": {
                    "api": {
                        "tracing": {
                            "otlpEndpoint": "http://otel-collector.monitoring:4318/v1/traces",
                            "structuredLogs": True,
                        },
                        "uiOidc": {
                            "issuer": "https://idp.example.com/realms/gpu",
                            "clientId": "gpu-platform-web",
                        },
                    }
                }
            }
        )
    )
    rendered = subprocess.check_output(
        [helm, "template", "gp-v22", str(REPO / "deploy/gpu-platform"), "-f", str(vals)],
        text=True,
    )
    assert "name: OTEL_EXPORTER_OTLP_ENDPOINT" in rendered
    assert "name: GPU_PLATFORM_STRUCTURED_LOGS" in rendered
    assert "name: GPU_PLATFORM_UI_OIDC_ISSUER" in rendered
    assert "name: GPU_PLATFORM_UI_OIDC_CLIENT_ID" in rendered
