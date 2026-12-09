"""End-to-end production hardening tests for v1.5.0:
1) Optional/Toggleable Browser UI (Headless API/CLI-only mode vs Full UI mode),
2) Durable PostgreSQL (`platform_ext`) & SQLite WAL persistence across simulated API restarts while keeping schema_version == 68,
3) Enforcing security middleware (Operator CIDR Allowlist, Image Supply-Chain Admission Gate), unified `gp_sk_...` auth, and maintenance-window placement exclusion,
4) Webhook exponential retry + Dead-Letter Queue (DLQ) + HMAC replay + `/metrics` DLQ gauge,
5) First-class `gpuctl` CLI parity & `--api-key` auth + Helm v1.5.0 headless rendering."""

from __future__ import annotations

import hashlib
import hmac
import http.server
import json
import shutil
import subprocess
import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path

import uvicorn
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.bootstrap import PROJECT, TENANT
from gpu_platform.adapters.postgres.database import verify_schema
from gpu_platform.application.api_keys import ScopedApiKeyStore
from gpu_platform.application.state_store import SqliteStateStore, init_platform_extensions
from gpu_platform.transport.api import create_app
from gpu_platform.transport.openai_gateway import ModelBackend, ScaleToZeroTracker
from gpu_platform_cli.main import app as cli_app
from typer.testing import CliRunner

REPO = Path(__file__).resolve().parents[1]


def _find_helm() -> str | None:
    helm = shutil.which("helm")
    if helm:
        return helm
    local = REPO / ".local/regression-evidence/helm-lws-acceptance.ds5NrtF5/linux-amd64/helm"
    return str(local) if local.exists() else None


def test_optional_headless_ui_toggle_and_helm_render(h):
    # 1) Headless mode (CLI/API-only): /ui & /ui/auth/config return 404, /version reports headless
    headless_app = create_app(
        h.service,
        h.db.run,
        "test-cursor-secret-that-is-over-32-bytes",
        ui_enabled=False,
    )
    with TestClient(headless_app) as client:
        assert client.get("/ui").status_code == 404
        assert client.get("/ui/auth/config").status_code == 404
        ver = client.get("/version").json()
        assert ver["version"].startswith(("1.5.", "2.", "3.", "4."))
        assert ver["mode"] == "headless"
        assert ver["ui_enabled"] is False
        assert "interactive_ui_oidc_sso" not in ver["features"]
        assert "optional_headless_ui" in ver["features"]
        # Core APIs stay 100% functional in headless mode
        assert client.get("/api/v1/blueprints", headers=h.headers).status_code == 200
        assert client.get("/api/v1/monitoring/slo", headers=h.headers).status_code == 200

    # 2) Full mode: /ui returns 200 and /version reports full
    full_app = create_app(
        h.service,
        h.db.run,
        "test-cursor-secret-that-is-over-32-bytes",
        ui_enabled=True,
    )
    with TestClient(full_app) as client:
        assert client.get("/ui").status_code == 200
        ver = client.get("/version").json()
        assert ver["mode"] == "full"
        assert ver["ui_enabled"] is True
        assert "interactive_ui_oidc_sso" in ver["features"]

    # 3) Helm chart v1.5.0 renders headless flag & enforcing env vars cleanly
    helm = _find_helm()
    if helm:
        rendered = subprocess.run(
            [
                helm,
                "template",
                "gp-headless",
                str(REPO / "deploy/gpu-platform"),
                "--set",
                "controlPlane.api.ui.enabled=false",
                "--set",
                "controlPlane.api.security.enforceImagePolicy=true",
            ],
            check=True,
            capture_output=True,
            text=True,
        ).stdout
        assert 'name: GPU_PLATFORM_UI_ENABLED\n              value: "false"' in rendered
        assert 'name: GPU_PLATFORM_ENFORCE_IMAGE_POLICY\n              value: "true"' in rendered


def test_postgres_extension_store_durability_across_restart_and_schema68_intact(h):
    # Initialize `platform_ext.kv_records` on the real test PostgreSQL database
    init_res = init_platform_extensions(h.dsn)
    assert init_res["initialized"] is True
    # Core schema migrations MUST remain untouched at exact 68!
    assert verify_schema(h.dsn) == 68

    # Boot API replica #1 (auto-detects PostgreSQL platform_ext!)
    app1 = create_app(h.service, h.db.run, "test-cursor-secret-that-is-over-32-bytes")
    with TestClient(app1) as c1:
        ver1 = c1.get("/version").json()
        assert ver1["state_store_backend"] == "postgres"

        # Create API key, workspace, maintenance window, model cache, and webhook subscription
        k_resp = c1.post(
            "/api/v1/api-keys",
            json={"name": "durable-key", "scopes": ["blueprints:read", "monitoring:read"]},
            headers=h.headers,
        )
        assert k_resp.status_code == 201
        raw_key = k_resp.json()["api_key"]

        ws_resp = c1.post(
            "/api/v1/workspaces",
            json={"project_id": str(PROJECT), "ide": "jupyterlab", "gpus": 1},
            headers=h.headers,
        )
        assert ws_resp.status_code == 201
        ws_id = ws_resp.json()["id"]

        op_hdr = {"Authorization": f"Bearer {h.operator}"}
        mw_resp = c1.post(
            "/api/v1/ops/maintenance-windows",
            json={
                "node": "gpu-node-maint",
                "start_at": "2026-12-08T00:00:00+00:00",
                "end_at": "2026-12-09T00:00:00+00:00",
                "reason": "nvlink-upgrade",
            },
            headers=op_hdr,
        )
        assert mw_resp.status_code == 201

        wh_resp = c1.post(
            "/api/v1/ops/webhooks",
            json={
                "url": "http://127.0.0.1:9/dead",
                "topics": ["budget.warning"],
                "hmac_secret": "s1",
            },
            headers=op_hdr,
        )
        assert wh_resp.status_code == 201

        cache_resp = c1.post(
            "/api/v1/cache/warm",
            json={"model_uri": "hf://meta-llama/Llama-3-8B", "nodes": ["gpu-node-a"]},
            headers=h.headers,
        )
        assert cache_resp.status_code == 201

    # Simulate Pod restart / second HPA replica: brand-new FastAPI app against SAME PostgreSQL DB!
    app2 = create_app(h.service, h.db.run, "test-cursor-secret-that-is-over-32-bytes")
    with TestClient(app2) as c2:
        assert c2.get("/version").json()["state_store_backend"] == "postgres"
        # Scoped API key STILL authenticates on replica #2!
        assert (
            c2.get("/api/v1/blueprints", headers={"Authorization": f"Bearer {raw_key}"}).status_code
            == 200
        )
        # Workspace, maintenance window, webhook, and model cache ALL survived restart!
        ws_ids = [w["id"] for w in c2.get("/api/v1/workspaces", headers=h.headers).json()["items"]]
        assert ws_id in ws_ids
        mw_nodes = [
            m["node"]
            for m in c2.get("/api/v1/ops/maintenance-windows", headers=op_hdr).json()["items"]
        ]
        assert "gpu-node-maint" in mw_nodes
        assert len(c2.get("/api/v1/ops/webhooks", headers=op_hdr).json()["items"]) == 1
        assert "gpu-node-a" in [
            e["node_name"]
            for e in c2.get("/api/v1/cache/status", headers=h.headers).json()["items"]
        ]


def test_sqlite_wal_store_durability_across_restart(tmp_path: Path):
    db_file = tmp_path / "state.db"
    store1 = SqliteStateStore(db_file)
    ks1 = ScopedApiKeyStore(state_store=store1)
    rec, secret = ks1.create(
        tenant_id="t1", owner_id="u1", name="sqlite-key", scopes=["inference:only"]
    )
    store1.close()

    store2 = SqliteStateStore(db_file)
    ks2 = ScopedApiKeyStore(state_store=store2)
    verified = ks2.verify(secret, required_scope="inference:only")
    assert verified is not None and verified.id == rec.id
    store2.close()


def test_enforcing_middleware_unified_api_key_auth_and_maintenance_exclusion(h):
    op_hdr = {"Authorization": f"Bearer {h.operator}"}
    # 1) Operator CIDR Allowlist middleware blocks non-matching IPs across ALL operator routes
    cidr_app = create_app(
        h.service,
        h.db.run,
        "test-cursor-secret-that-is-over-32-bytes",
        operator_allowed_cidrs="10.99.0.0/16",
    )
    with TestClient(cidr_app) as client:
        for path in ("/api/v1/ops/webhooks", "/api/v1/audit/export", "/api/v1/autopilot/status"):
            res = client.get(path, headers=op_hdr)
            assert res.status_code == 403
            assert res.json()["error"]["code"] == "IpNotAllowed"

    # 2) Enforcing Container Image Supply-Chain Gate + Unified Scoped API Key + Maintenance Exclusion
    enforced_app = create_app(
        h.service,
        h.db.run,
        "test-cursor-secret-that-is-over-32-bytes",
        enforce_image_policy=True,
    )
    with TestClient(enforced_app) as client:
        # Bad image (:latest from untrusted registry) is rejected with 403 ImagePolicyViolation
        bad_ws = client.post(
            "/api/v1/workspaces",
            json={
                "project_id": str(PROJECT),
                "ide": "jupyterlab",
                "gpus": 1,
                "image": "evil.example.com/crypto-miner:latest",
            },
            headers=h.headers,
        )
        assert bad_ws.status_code == 403
        assert bad_ws.json()["error"]["code"] == "ImagePolicyViolation"

        # Compliant pinned-digest image from allowed registry passes admission gate!
        good_ws = client.post(
            "/api/v1/workspaces",
            json={
                "project_id": str(PROJECT),
                "ide": "jupyterlab",
                "gpus": 1,
                "image": "ghcr.io/gpu-platform/workspace-jupyterlab@sha256:" + ("a" * 64),
            },
            headers=h.headers,
        )
        assert good_ws.status_code == 201

        # Unified `gp_sk_...` Scoped API Key works on blueprints/SLO/billing and is denied on out-of-scope workspaces
        k = client.post(
            "/api/v1/api-keys",
            json={
                "name": "readonly-finops",
                "scopes": ["blueprints:read", "monitoring:read", "billing:read"],
            },
            headers=h.headers,
        ).json()["api_key"]
        kh = {"Authorization": f"Bearer {k}"}
        assert client.get("/api/v1/blueprints", headers=kh).status_code == 200
        assert client.get("/api/v1/monitoring/slo", headers=kh).status_code == 200
        assert client.get("/api/v1/billing/rate-card", headers=kh).status_code == 200
        assert client.get("/api/v1/billing/report", headers=kh).status_code == 200
        assert client.get("/api/v1/workspaces", headers=kh).status_code == 403

        # Active Maintenance Window automatically excludes node from Gang placement planner!
        now = datetime.now(UTC)
        assert (
            client.post(
                "/api/v1/ops/maintenance-windows",
                json={
                    "node": "h100-maint",
                    "start_at": (now - timedelta(minutes=10)).isoformat(),
                    "end_at": (now + timedelta(hours=2)).isoformat(),
                    "reason": "firmware-update",
                },
                headers=op_hdr,
            ).status_code
            == 201
        )
        plan = client.post(
            "/api/v1/placement/plan",
            json={
                "needed_gpus": 8,
                "gpus_per_node": 8,
                "nodes": [
                    {"name": "h100-maint", "free_gpus": 8, "nvlink_domain": "nv0"},
                    {"name": "h100-healthy", "free_gpus": 8, "nvlink_domain": "nv1"},
                ],
            },
            headers=h.headers,
        ).json()
        assert plan["schedulable"] is True
        assert plan["selected_nodes"] == ["h100-healthy"]
        assert plan["excluded_maintenance_nodes"] == ["h100-maint"]


def test_webhook_retry_dlq_replay_and_metrics(h):
    state = {"fail": True, "hits": 0, "sigs": []}

    class FlakyWebhook(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length)
            state["hits"] += 1
            if state["fail"]:
                self.send_response(503)
                self.end_headers()
                return
            state["sigs"].append((self.headers.get("X-GPU-Platform-Signature-256"), raw))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b'{"ok":true}')

        def log_message(self, format, *args):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), FlakyWebhook)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()

    try:
        op_hdr = {"Authorization": f"Bearer {h.operator}"}
        app = create_app(h.service, h.db.run, "test-cursor-secret-that-is-over-32-bytes")
        with TestClient(app) as client:
            secret = "dlq-hmac-secret"
            sub = client.post(
                "/api/v1/ops/webhooks",
                json={
                    "url": f"http://127.0.0.1:{port}/hook",
                    "topics": ["slo.burn"],
                    "hmac_secret": secret,
                },
                headers=op_hdr,
            )
            assert sub.status_code == 201

            # Publish while downstream returns 503 -> retries 2 times and lands in DLQ
            pub = client.post(
                "/api/v1/ops/webhooks/publish",
                json={"topic": "slo.burn", "payload": {"burn_rate": 4.2}, "max_retries": 2},
                headers=op_hdr,
            ).json()
            assert pub["delivered"] == 0
            assert len(pub["dlq_ids"]) == 1
            assert state["hits"] == 2

            # DLQ endpoint & Prometheus gauge reflect 1 pending item
            dlq = client.get("/api/v1/ops/webhooks/dlq", headers=op_hdr).json()
            assert dlq["pending"] == 1
            assert "gpu_platform_webhook_dlq_pending 1" in client.get("/metrics").text

            # Downstream recovers -> replay delivers with valid HMAC-SHA256 & clears pending count
            state["fail"] = False
            dlq_id = pub["dlq_ids"][0]
            rep = client.post(f"/api/v1/ops/webhooks/dlq/{dlq_id}/replay", headers=op_hdr).json()
            assert rep["replayed"] is True
            assert rep["entry"]["status"] == "replayed"
            assert "gpu_platform_webhook_dlq_pending 0" in client.get("/metrics").text

            sig_header, body_bytes = state["sigs"][0]
            expected = "sha256=" + hmac.new(secret.encode(), body_bytes, hashlib.sha256).hexdigest()
            assert sig_header == expected
    finally:
        srv.shutdown()
        srv.server_close()


def test_gpuctl_headless_cli_parity_with_scoped_api_key(h):
    tracker = ScaleToZeroTracker(
        {"qwen-7b": ModelBackend(model_id="qwen-7b", upstream_url="http://127.0.0.1:9", replicas=1)}
    )
    app = create_app(
        h.service,
        h.db.run,
        "test-cursor-secret-that-is-over-32-bytes",
        openai_tracker=tracker,
        ui_enabled=False,
    )
    # Create a scoped API key directly in the app's store
    _, scoped_key = app.state.api_key_store.create(
        tenant_id=str(TENANT),
        owner_id="00000000-0000-0000-0000-000000000001",
        name="cli-headless-key",
        scopes=["blueprints:read", "monitoring:read", "billing:read"],
    )

    config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="error")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    while not server.started:
        pass
    port = server.servers[0].sockets[0].getsockname()[1]
    base_url = f"http://127.0.0.1:{port}"

    runner = CliRunner()
    try:
        # 1) `gpuctl --api-key gp_sk_... version` works completely headless (no token file, no browser!)
        r_ver = runner.invoke(cli_app, ["--url", base_url, "--api-key", scoped_key, "version"])
        assert r_ver.exit_code == 0, r_ver.stdout + r_ver.stderr
        ver = json.loads(r_ver.stdout)
        assert ver["mode"] == "headless" and ver["ui_enabled"] is False

        # 2) `gpuctl --api-key ... blueprints list` & `slo` & `billing report --csv`
        r_bp = runner.invoke(
            cli_app, ["--url", base_url, "--api-key", scoped_key, "blueprints", "list"]
        )
        assert r_bp.exit_code == 0 and len(json.loads(r_bp.stdout)["items"]) >= 4

        r_slo = runner.invoke(cli_app, ["--url", base_url, "--api-key", scoped_key, "slo"])
        assert r_slo.exit_code == 0 and "slo_healthy" in json.loads(r_slo.stdout)

        r_csv = runner.invoke(
            cli_app, ["--url", base_url, "--api-key", scoped_key, "billing", "report", "--csv"]
        )
        assert r_csv.exit_code == 0 and "project_id" in r_csv.stdout

        # 3) Admin token via `--api-key` option works for `keys list` & `webhooks dlq`
        r_keys = runner.invoke(
            cli_app, ["--url", base_url, "--api-key", h.operator, "keys", "list"]
        )
        assert r_keys.exit_code == 0 and len(json.loads(r_keys.stdout)["items"]) == 1

        r_dlq = runner.invoke(
            cli_app, ["--url", base_url, "--api-key", h.operator, "webhooks", "dlq"]
        )
        assert r_dlq.exit_code == 0 and json.loads(r_dlq.stdout)["pending"] == 0
    finally:
        server.should_exit = True
        thread.join(timeout=5)
