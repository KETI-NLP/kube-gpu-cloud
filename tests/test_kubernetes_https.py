import hashlib
import io
import json
import os
import ssl
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from uuid import uuid4

import pytest
from gpu_platform_agent.cpu_jobs import CpuJobs
from gpu_platform_agent.cpu_journal import CpuJournal
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.kubernetes_http import (
    CpuConfig,
    KubernetesError,
    KubernetesHTTPS,
    read_private_token,
)
from test_cpu_jobs import cmd
from test_cpu_jobs import cpu as cpu_fixture

cpu = cpu_fixture


@pytest.mark.parametrize(
    "raw,reason",
    [
        (b'{"metadata":{"uid":"first","uid":"second"}}', "duplicate field"),
        (b'{"kind":"Node","kind":"Namespace"}', "duplicate field"),
        (b'{"status":{"value":NaN}}', "non-finite number"),
        (b'{"status":{"value":Infinity}}', "non-finite number"),
        (b'{"status":{"value":1e999}}', "non-finite number"),
        (b'{"status":', "invalid"),
        (b"\xff", "invalid"),
    ],
)
def test_kubernetes_json_response_rejects_ambiguous_identity_fields(tmp_path, raw, reason):
    token = tmp_path / "token"
    token.write_text("scoped-token")
    token.chmod(0o600)

    class Opener:
        def open(self, request, timeout):
            assert request.get_header("Authorization") == "Bearer scoped-token"
            assert timeout == 5
            return io.BytesIO(raw)

    transport = KubernetesHTTPS.__new__(KubernetesHTTPS)
    transport.config = {"server": "https://kubernetes.default.svc", "token_file": str(token)}
    transport.http = Opener()
    with pytest.raises(ProtocolError, match=reason):
        transport.request("GET", "/api/v1/nodes/workstation1")


def test_kubernetes_json_response_accepts_unambiguous_nested_object(tmp_path):
    token = tmp_path / "token"
    token.write_text("scoped-token")
    token.chmod(0o600)

    class Opener:
        def open(self, _request, timeout):
            assert timeout == 5
            return io.BytesIO(b'{"metadata":{"uid":"one"},"status":{"ready":true}}')

    transport = KubernetesHTTPS.__new__(KubernetesHTTPS)
    transport.config = {"server": "https://kubernetes.default.svc", "token_file": str(token)}
    transport.http = Opener()
    assert transport.request("GET", "/api/v1/nodes/workstation1") == {
        "metadata": {"uid": "one"},
        "status": {"ready": True},
    }


def test_private_projected_token_rotation_and_file_boundary(tmp_path, monkeypatch):
    from gpu_platform_agent import kubernetes_http

    first = tmp_path / "first"
    second = tmp_path / "second"
    alias = tmp_path / "token"
    first.write_text("first-token\n")
    second.write_text("second-token\n")
    first.chmod(0o600)
    second.chmod(0o600)
    alias.symlink_to(first)
    assert read_private_token(alias) == "first-token"
    alias.unlink()
    alias.symlink_to(second)
    assert read_private_token(alias) == "second-token"

    second.chmod(0o644)
    with pytest.raises(ProtocolError, match="owner-only"):
        read_private_token(alias)
    second.chmod(0o600)
    current_uid = os.geteuid()
    monkeypatch.setattr(kubernetes_http.os, "geteuid", lambda: current_uid + 1)
    with pytest.raises(ProtocolError, match="owner-only"):
        read_private_token(alias)
    monkeypatch.setattr(kubernetes_http.os, "geteuid", lambda: current_uid)
    hardlink = tmp_path / "hardlink"
    os.link(second, hardlink)
    with pytest.raises(ProtocolError, match="owner-only"):
        read_private_token(alias)
    hardlink.unlink()
    second.write_bytes(b"x" * 16385)
    with pytest.raises(ProtocolError, match="owner-only"):
        read_private_token(alias)
    second.write_bytes(b"")
    with pytest.raises(ProtocolError, match="owner-only"):
        read_private_token(alias)
    second.write_text("part1\npart2")
    with pytest.raises(ProtocolError, match="invalid"):
        read_private_token(alias)


def test_real_tls_http_transport_uses_explicit_credentials_and_no_redirects(
    cpu, tmp_path, monkeypatch
):
    directory, _, cfg, now, api, _ = cpu
    cert, key, token = [tmp_path / name for name in ("ca.pem", "key.pem", "kube.token")]
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-days",
            "1",
            "-subj",
            "/CN=localhost",
            "-addext",
            "subjectAltName=DNS:localhost,IP:127.0.0.1",
            "-keyout",
            str(key),
            "-out",
            str(cert),
        ],
        check=True,
        capture_output=True,
        timeout=15,
    )
    token.write_text("test-scoped-token")
    token.chmod(0o600)

    log_data = [b"bounded log text"]

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def request(self):
            if self.path == "/api/v1/redirect":
                self.send_response(302)
                self.send_header("Location", "https://outside.invalid/credential-leak")
                self.end_headers()
                return
            if self.headers.get("Authorization") != "Bearer test-scoped-token":
                self.send_response(401)
                self.end_headers()
                return
            if (
                self.path
                == f"/api/v1/namespaces/{cfg['namespace']}/pods/test-pod/log?container=main&limitBytes=262144"
            ):
                self.send_response(200)
                self.send_header("Content-Length", str(len(log_data[0])))
                self.end_headers()
                self.wfile.write(log_data[0])
                return
            body = (
                json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if self.headers.get("Content-Length")
                else None
            )
            try:
                response = api.request(
                    self.command,
                    self.path,
                    body,
                    patch=self.headers.get("Content-Type") == "application/json-patch+json",
                )
                data, status = json.dumps(response).encode(), 200
            except KubernetesError as error:
                data, status = b"{}", error.status
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        do_GET = do_POST = do_PATCH = do_DELETE = request

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(cert, key)
    server.socket = ctx.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever)
    thread.start()
    try:
        config = CpuConfig(
            {
                **cfg.values,
                "server": f"https://127.0.0.1:{server.server_port}",
                "ca_file": str(cert),
                "ca_sha256": hashlib.sha256(cert.read_bytes()).hexdigest(),
                "token_file": str(token),
            }
        )
        monkeypatch.setenv("HTTPS_PROXY", "http://unreachable.invalid:1")
        transport = KubernetesHTTPS(config)
        attempt = uuid4()
        with CpuJournal(directory, CpuJobs(transport, config), clock=lambda: now[0]) as journal:
            journal.apply(cmd(cpu, attempt))
            result = journal.apply(cmd(cpu, attempt, "Authorize"))
            assert result["result"]["allocations"][0]["gpu"] == 0
            journal.apply(cmd(cpu, attempt, "Stop", 2))
            assert api.job["spec"]["activeDeadlineSeconds"] == 1
            api.finish(False)
            now[0] += 2000
            journal.refresh()
            journal.cleanup(str(attempt))
        with pytest.raises(KubernetesError) as redirected:
            transport.request("GET", "/api/v1/redirect")
        assert redirected.value.status == 302
        assert transport.logs(cfg["namespace"], "test-pod") == "bounded log text"
        for size in (262144, 262145):
            log_data[0] = b"x" * size
            with pytest.raises(ProtocolError, match="limit"):
                transport.logs(cfg["namespace"], "test-pod")
        for namespace, pod, container in (
            ("other", "test-pod", "main"),
            (cfg["namespace"], "../pod", "main"),
            (cfg["namespace"], "test-pod", "main&follow=true"),
        ):
            with pytest.raises(ProtocolError, match="scoped"):
                transport.logs(namespace, pod, container)
        token.chmod(0o644)
        with pytest.raises(ProtocolError, match="owner-only"):
            transport.request("GET", "/api/v1/namespaces/kube-system")
        with pytest.raises(ProtocolError, match="CA"):
            KubernetesHTTPS(CpuConfig({**config.values, "ca_sha256": "b" * 64}))
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
