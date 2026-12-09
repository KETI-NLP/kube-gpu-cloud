"""Tests for v2.1 enterprise polish: /metrics TTL cache & auth, distributed Redis rate limiter,
authenticated SSE stream, interactive /ui console, gpuctl login (device + PKCE), and full Helm ops bundle."""

from __future__ import annotations

import base64
import hashlib
import http.server
import json
import shutil
import socket
import stat
import subprocess
import threading
import urllib.parse
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.bootstrap import PROJECT
from gpu_platform.transport.api import create_app
from gpu_platform.transport.observability import CachedDbMetricsScraper, RedisRateLimiter
from gpu_platform_cli.auth_login import login_pkce
from gpu_platform_cli.main import app as cli_app
from typer.testing import CliRunner

REPO = Path(__file__).resolve().parents[1]


def _find_helm() -> str | None:
    helm = shutil.which("helm")
    if helm:
        return helm
    local = REPO / ".local/regression-evidence/helm-lws-acceptance.ds5NrtF5/linux-amd64/helm"
    return str(local) if local.exists() else None


class _MiniRespServer:
    """Minimal in-process Redis RESP2 server supporting INCR, PEXPIRE, and PTTL."""

    def __init__(self) -> None:
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind(("127.0.0.1", 0))
        self._sock.listen(16)
        self.port = self._sock.getsockname()[1]
        self._counts: dict[str, int] = {}
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def _read_line(self, conn: socket.socket) -> bytes:
        buf = bytearray()
        while not buf.endswith(b"\r\n"):
            ch = conn.recv(1)
            if not ch:
                return b""
            buf.extend(ch)
        return bytes(buf[:-2])

    def _read_cmd(self, conn: socket.socket) -> list[str] | None:
        hdr = self._read_line(conn)
        if not hdr or not hdr.startswith(b"*"):
            return None
        n = int(hdr[1:])
        args: list[str] = []
        for _ in range(n):
            lh = self._read_line(conn)
            length = int(lh[1:])
            data = bytearray()
            while len(data) < length + 2:
                chunk = conn.recv(length + 2 - len(data))
                if not chunk:
                    return None
                data.extend(chunk)
            args.append(bytes(data[:-2]).decode("utf-8"))
        return args

    def _serve(self) -> None:
        self._sock.settimeout(0.1)
        while not self._stop.is_set():
            try:
                conn, _ = self._sock.accept()
            except TimeoutError:
                continue
            except OSError:
                break
            threading.Thread(target=self._handle, args=(conn,), daemon=True).start()

    def _handle(self, conn: socket.socket) -> None:
        with conn:
            conn.settimeout(1.0)
            while True:
                try:
                    cmd = self._read_cmd(conn)
                except OSError:
                    break
                if not cmd:
                    break
                op = cmd[0].upper()
                if op == "INCR":
                    with self._lock:
                        val = self._counts.get(cmd[1], 0) + 1
                        self._counts[cmd[1]] = val
                    conn.sendall(f":{val}\r\n".encode())
                elif op == "PEXPIRE":
                    conn.sendall(b":1\r\n")
                elif op == "PTTL":
                    conn.sendall(b":45000\r\n")
                else:
                    conn.sendall(b"+OK\r\n")

    def close(self) -> None:
        self._stop.set()
        self._sock.close()


def test_metrics_ttl_cache_and_optional_bearer_auth(h):
    calls = {"n": 0}

    def fake_scrape():
        calls["n"] += 1
        return {"ok": True, "active_reservations": calls["n"]}

    cache = CachedDbMetricsScraper(fake_scrape, ttl_seconds=10.0)
    first = cache.get(now=100.0)
    second = cache.get(now=104.0)
    third = cache.get(now=115.0)
    assert first == {"ok": True, "active_reservations": 1, "cached": False}
    assert second == {"ok": True, "active_reservations": 1, "cached": True}
    assert third == {"ok": True, "active_reservations": 2, "cached": False}
    assert calls["n"] == 2

    app = create_app(
        h.service,
        h.db.run,
        "test-cursor-secret-that-is-over-32-bytes",
        metrics_token="scrape-secret-xyz",
        metrics_cache_ttl_s=30.0,
    )
    with TestClient(app) as client:
        # Unauthenticated or wrong token rejected with 401
        r_no = client.get("/metrics")
        assert r_no.status_code == 401
        assert r_no.headers["www-authenticate"] == "Bearer"
        r_bad = client.get("/metrics", headers={"Authorization": "Bearer wrong"})
        assert r_bad.status_code == 401

        # Valid token succeeds; first hit is fresh (0), second hit is cached (1)
        ok_hdr = {"Authorization": "Bearer scrape-secret-xyz"}
        r1 = client.get("/metrics", headers=ok_hdr)
        assert r1.status_code == 200
        assert "gpu_platform_db_scrape_ok 1" in r1.text
        assert "gpu_platform_db_scrape_cached 0" in r1.text
        r2 = client.get("/metrics", headers=ok_hdr)
        assert r2.status_code == 200
        assert "gpu_platform_db_scrape_cached 1" in r2.text


def test_distributed_redis_rate_limiter_shares_quota_across_replicas_and_fails_open(h):
    srv = _MiniRespServer()
    try:
        redis_url = f"redis://127.0.0.1:{srv.port}/0"
        # Two completely separate API app instances sharing the same Redis counter (limit=3/min)
        limiter_a = RedisRateLimiter(redis_url, requests_per_minute=3, burst=3)
        limiter_b = RedisRateLimiter(redis_url, requests_per_minute=3, burst=3)
        app_a = create_app(
            h.service,
            h.db.run,
            "test-cursor-secret-that-is-over-32-bytes",
            rate_limiter=limiter_a,
        )
        app_b = create_app(
            h.service,
            h.db.run,
            "test-cursor-secret-that-is-over-32-bytes",
            rate_limiter=limiter_b,
        )
        with TestClient(app_a) as client_a, TestClient(app_b) as client_b:
            assert client_a.get("/api/v1/me", headers=h.headers).status_code == 200
            assert client_b.get("/api/v1/me", headers=h.headers).status_code == 200
            assert client_a.get("/api/v1/me", headers=h.headers).status_code == 200
            # 4th call on replica B hits the shared 3/min ceiling -> 429!
            r4 = client_b.get("/api/v1/me", headers=h.headers)
            assert r4.status_code == 429
            assert r4.json()["error"]["code"] == "RateLimited"
            assert int(r4.headers["retry-after"]) >= 1
    finally:
        srv.close()

    # Fail-open fallback when Redis is unreachable: local limiter still allows burst=2, denies 3rd
    dead_limiter = RedisRateLimiter(
        "redis://127.0.0.1:1/0", requests_per_minute=60, burst=2, timeout_seconds=0.05
    )
    assert dead_limiter.allow("tok:fallback")[0] is True
    assert dead_limiter.allow("tok:fallback")[0] is True
    assert dead_limiter.allow("tok:fallback")[0] is False


def test_authenticated_sse_stream_and_interactive_ui_console(h):
    # Unauthenticated SSE rejected with 401
    r_unauth = h.client.get("/api/v1/events/stream?max_events=1")
    assert r_unauth.status_code == 401

    # Authenticated SSE streams valid snapshot event with live metrics + project usage
    r_sse = h.client.get(
        f"/api/v1/events/stream?project_id={PROJECT}&interval_s=0.2&max_events=2",
        headers=h.headers,
    )
    assert r_sse.status_code == 200
    assert "text/event-stream" in r_sse.headers["content-type"]
    frames = [f for f in r_sse.text.strip().split("\n\n") if f.strip()]
    assert len(frames) == 2
    assert "event: snapshot" in frames[0]
    data_line = next(line for line in frames[0].splitlines() if line.startswith("data: "))
    payload = json.loads(data_line[6:])
    assert payload["seq"] == 1
    assert payload["metrics"]["db_scrape_ok"] is True
    assert "project_usage" in payload

    # Interactive /ui exposes submit/cancel workload, AccessLease controls, and SSE client
    r_ui = h.client.get("/ui")
    assert r_ui.status_code == 200
    assert "submitWorkloadBtn" in r_ui.text
    assert "data-cancel-workload" in r_ui.text
    assert "requestLeaseBtn" in r_ui.text
    assert "data-approve-lease" in r_ui.text
    assert "/api/v1/events/stream" in r_ui.text


def test_cli_oidc_login_device_code_and_pkce_flows(tmp_path):
    """Verify RFC 8628 device flow and S256 PKCE loopback flow against an in-process OIDC IdP."""
    state = {"device_polls": 0, "expected_challenge": ""}

    class _MockOidcHandler(http.server.BaseHTTPRequestHandler):
        def _send_json(self, code: int, obj: dict) -> None:
            raw = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):  # noqa: N802
            base = f"http://127.0.0.1:{self.server.server_address[1]}"
            if self.path == "/.well-known/openid-configuration":
                self._send_json(
                    200,
                    {
                        "issuer": base,
                        "authorization_endpoint": f"{base}/authorize",
                        "device_authorization_endpoint": f"{base}/device",
                        "token_endpoint": f"{base}/token",
                    },
                )
            else:
                self.send_response(404)
                self.end_headers()

        def do_POST(self):  # noqa: N802
            length = int(self.headers.get("Content-Length", "0"))
            form = urllib.parse.parse_qs(self.rfile.read(length).decode())
            if self.path == "/device":
                self._send_json(
                    200,
                    {
                        "device_code": "dev-code-123",
                        "user_code": "ABCD-1234",
                        "verification_uri_complete": "http://127.0.0.1/verify?code=ABCD-1234",
                        "interval": 0.05,
                        "expires_in": 60,
                    },
                )
            elif self.path == "/token":
                grant = (form.get("grant_type") or [""])[0]
                if grant == "urn:ietf:params:oauth:grant-type:device_code":
                    state["device_polls"] += 1
                    if state["device_polls"] == 1:
                        self._send_json(400, {"error": "authorization_pending"})
                    else:
                        self._send_json(
                            200,
                            {
                                "access_token": "oidc-device-access-token-xyz",
                                "token_type": "Bearer",
                                "expires_in": 3600,
                            },
                        )
                elif grant == "authorization_code":
                    verifier = (form.get("code_verifier") or [""])[0]
                    calc = (
                        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
                        .rstrip(b"=")
                        .decode()
                    )
                    assert calc == state["expected_challenge"]
                    self._send_json(
                        200,
                        {
                            "access_token": "oidc-pkce-access-token-abc",
                            "token_type": "Bearer",
                            "expires_in": 1800,
                        },
                    )
                else:
                    self._send_json(400, {"error": "unsupported_grant_type"})

        def log_message(self, _fmt, *_args):
            return

    server = http.server.HTTPServer(("127.0.0.1", 0), _MockOidcHandler)
    issuer = f"http://127.0.0.1:{server.server_address[1]}"
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        # 1) CLI Device-Code flow (polls authorization_pending -> saves 0600 token)
        tok_file = tmp_path / "device.token"
        runner = CliRunner()
        res = runner.invoke(
            cli_app,
            [
                "login",
                "--issuer",
                issuer,
                "--client-id",
                "gpuctl-cli",
                "--flow",
                "device",
                "--token-file",
                str(tok_file),
            ],
        )
        assert res.exit_code == 0, res.output
        assert tok_file.read_text().strip() == "oidc-device-access-token-xyz"
        assert stat.S_IMODE(tok_file.stat().st_mode) == 0o600
        assert state["device_polls"] == 2

        # 2) PKCE S256 loopback callback flow
        def simulate_browser(auth_url: str) -> None:
            parsed = urllib.parse.urlparse(auth_url)
            q = urllib.parse.parse_qs(parsed.query)
            state["expected_challenge"] = q["code_challenge"][0]
            assert q["code_challenge_method"][0] == "S256"
            cb = f"{q['redirect_uri'][0]}?code=auth-code-99&state={q['state'][0]}"
            threading.Thread(target=lambda: httpx.get(cb, timeout=5.0), daemon=True).start()

        pkce_tok = login_pkce(
            issuer_url=issuer,
            client_id="gpuctl-cli",
            open_browser=False,
            callback_timeout_seconds=10.0,
            notify=simulate_browser,
        )
        assert pkce_tok["access_token"] == "oidc-pkce-access-token-abc"
    finally:
        server.shutdown()
        server.server_close()


def test_full_enterprise_helm_bundle_lints_and_renders_all_resources(tmp_path):
    helm = _find_helm()
    if helm is None:
        pytest.skip("helm binary unavailable")

    lint = subprocess.run(
        [helm, "lint", str(REPO / "deploy/gpu-platform")],
        capture_output=True,
        text=True,
    )
    assert lint.returncode == 0, lint.stdout + lint.stderr

    vals = tmp_path / "enterprise.json"
    vals.write_text(
        json.dumps(
            {
                "global": {"storageClassName": "gp3"},
                "controlPlane": {
                    "api": {
                        "replicas": 2,
                        "rateLimit": {
                            "rpm": 900,
                            "burst": 180,
                            "redisUrl": "redis://redis-master:6379/0",
                        },
                        "metrics": {
                            "cacheTtlSeconds": 10,
                            "bearerTokenSecret": "gpu-platform-metrics-auth",
                        },
                    }
                },
                "database": {
                    "bundled": False,
                    "cnpg": {
                        "enabled": True,
                        "instances": 3,
                        "backup": {
                            "enabled": True,
                            "destinationPath": "s3://gpu-platform-backups/pg",
                            "s3CredentialsSecret": "pg-s3-creds",
                        },
                        "pooler": {"enabled": True, "instances": 2},
                    },
                },
                "tls": {
                    "certManager": {
                        "enabled": True,
                        "issuerRef": {"name": "letsencrypt-prod", "kind": "ClusterIssuer"},
                    }
                },
                "ha": {"pdb": {"enabled": True}, "hpa": {"enabled": True}},
                "observability": {
                    "serviceMonitor": {
                        "enabled": True,
                        "caSecret": "gpu-platform-private-inputs",
                        "bearerTokenSecret": "gpu-platform-metrics-auth",
                    },
                    "prometheusRule": {"enabled": True},
                    "grafanaDashboard": {"enabled": True},
                },
                "maintenance": {"retiredPvcCleanup": {"enabled": True}},
            }
        )
    )
    rendered = subprocess.check_output(
        [helm, "template", "gp-ent", str(REPO / "deploy/gpu-platform"), "-f", str(vals)],
        text=True,
    )
    # CNPG Cluster + ScheduledBackup + PgBouncer Pooler
    assert "kind: Cluster" in rendered
    assert "kind: ScheduledBackup" in rendered
    assert "kind: Pooler" in rendered
    assert "barmanObjectStore:" in rendered
    # cert-manager API + DB Certificates
    assert "name: gp-ent-api-tls" in rendered
    assert "name: gp-ent-db-tls" in rendered
    # ServiceMonitor with CA + bearerTokenSecret
    assert "bearerTokenSecret:" in rendered
    assert 'name: "gpu-platform-metrics-auth"' in rendered
    # Native PrometheusRule business alerts
    assert "alert: GpuPlatformDbMetricsScrapeFailing" in rendered
    assert "alert: GpuPlatformUnknownCreditHolds" in rendered
    assert "alert: GpuPlatformHighErrorRate" in rendered
    assert "alert: GpuPlatformHighRateLimiting" in rendered
    # Grafana dashboard ConfigMap containing valid JSON with 8 panels
    assert "name: gp-ent-grafana-dashboard" in rendered
    marker = "gpu-platform-overview.json: |\n"
    idx = rendered.index(marker) + len(marker)
    json_lines = []
    for line in rendered[idx:].splitlines():
        if line.startswith("    "):
            json_lines.append(line[4:])
        elif line.strip() == "":
            continue
        else:
            break
    dash = json.loads("\n".join(json_lines))
    assert len(dash["panels"]) >= 8
    # Retired PVC cleanup CronJob + least-privilege Role
    assert "kind: CronJob" in rendered
    assert "name: gp-ent-retired-pvc-cleanup" in rendered
    # API env wiring
    assert "name: GPU_PLATFORM_RATE_LIMIT_REDIS_URL" in rendered
    assert 'value: "redis://redis-master:6379/0"' in rendered
    assert "name: GPU_PLATFORM_METRICS_TOKEN" in rendered
    assert "name: GPU_PLATFORM_METRICS_CACHE_TTL_S" in rendered
