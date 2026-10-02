"""Official CLI subprocesses over real local TLS; HTTP API replies are fixtures."""

import json
import os
import ssl
import subprocess
import sys
import threading
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

import pytest
from cli_tls_helpers import tls_files
from gpu_platform_client.client import ApiError, Client

ROOT = Path(__file__).resolve().parents[1]
TOKEN = "fixture-cli-api-access-token-not-a-pilot-credential"
IDENTITY = {"id": "fixture-alice", "subject": "alice"}


@contextmanager
def endpoint(tmp_path, files, *, redirect=None, lose_post=False):
    calls = []
    posts = []
    sni = []
    losses = [lose_post]

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *_args):
            pass

        def do_GET(self):
            calls.append((self.path, self.headers.get("Authorization"), self.headers.get("Host")))
            raw = json.dumps(IDENTITY).encode()
            self.send_response(redirect or 200)
            if redirect:
                self.send_header("Location", "/redirect-target")
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_POST(self):
            posts.append(
                (
                    self.path,
                    self.headers.get("Authorization"),
                    self.headers.get("Idempotency-Key"),
                    json.loads(self.rfile.read(int(self.headers["Content-Length"]))),
                )
            )
            if losses[0]:
                losses[0] = False
                self.connection.shutdown(2)
                self.connection.close()
                return
            raw = json.dumps(IDENTITY).encode()
            self.send_response(redirect or 200)
            if redirect:
                self.send_header("Location", "/redirect-target")
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_cert_chain(files["cert_file"], files["key_file"])
    context.set_servername_callback(lambda _sock, hostname, _context: sni.append(hostname))
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.socket = context.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(
        target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True
    )
    thread.start()
    token_file = tmp_path / "access.token"
    token_file.write_text(TOKEN)
    token_file.chmod(0o600)
    try:
        yield SimpleNamespace(
            url=f"https://127.0.0.1:{server.server_port}",
            calls=calls,
            posts=posts,
            sni=sni,
            token_file=token_file,
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(5)
        assert not thread.is_alive()


def cli(server, ca_file=None, *, env=None):
    args = [
        sys.executable,
        "-m",
        "gpu_platform_cli.main",
        "--url",
        server.url,
        "--token-file",
        str(server.token_file),
    ]
    if ca_file:
        args += ["--ca-file", str(ca_file)]
    result = subprocess.run(
        [*args, "whoami"], cwd=ROOT, capture_output=True, text=True, timeout=15, env=env
    )
    assert TOKEN not in result.stdout + result.stderr
    assert "PRIVATE KEY" not in result.stdout + result.stderr
    return result


def test_cli_native_tls_new_ca_ignores_proxy_and_ambient_ca(tmp_path):
    files = tls_files(tmp_path / "new")
    foreign = tls_files(tmp_path / "foreign")
    env = dict(os.environ)
    env.update(
        HTTPS_PROXY="http://127.0.0.1:1",
        https_proxy="http://127.0.0.1:1",
        ALL_PROXY="http://127.0.0.1:1",
        SSL_CERT_FILE=foreign["ca_file"],
        GPU_PLATFORM_CREDENTIAL_CONTEXT="",
    )
    with endpoint(tmp_path, files) as server:
        result = cli(server, files["ca_file"], env=env)
        assert result.returncode == 0, result.stderr
        assert json.loads(result.stdout) == IDENTITY
        assert server.calls == [
            ("/api/v1/me", "Bearer " + TOKEN, server.url.removeprefix("https://"))
        ]


@pytest.mark.parametrize("fault", ["old-ca", "default-ca", "wrong-host"])
def test_cli_native_tls_refuses_before_any_http_credential(tmp_path, fault):
    files = tls_files(
        tmp_path / "new",
        hostname="foreign.invalid" if fault == "wrong-host" else "localhost",
        loopback_ip=fault != "wrong-host",
    )
    old = tls_files(tmp_path / "old")
    ca = (
        old["ca_file"] if fault == "old-ca" else None if fault == "default-ca" else files["ca_file"]
    )
    with endpoint(tmp_path, files) as server:
        result = cli(server, ca)
        assert result.returncode == 5
        assert not result.stdout and "Server/network request failed" in result.stderr
        assert server.calls == []


@pytest.mark.parametrize("status", [301, 302, 303, 307, 308])
def test_cli_native_tls_redirect_json_never_becomes_success_or_follows(tmp_path, status):
    files = tls_files(tmp_path / "new")
    with endpoint(tmp_path, files, redirect=status) as server:
        result = cli(server, files["ca_file"])
        assert result.returncode == 5
        assert not result.stdout
        assert json.loads(result.stderr) == {
            "error": {"code": "HttpError", "message": "Request failed"}
        }
        assert [call[0] for call in server.calls] == ["/api/v1/me"]


def test_cli_native_tls_new_process_reopens_replaced_trust_file(tmp_path):
    files = tls_files(tmp_path / "new")
    old = tls_files(tmp_path / "old")
    client_ca = tmp_path / "client-ca.pem"
    client_ca.write_bytes(Path(old["ca_file"]).read_bytes())
    client_ca.chmod(0o600)
    with endpoint(tmp_path, files) as server:
        assert cli(server, client_ca).returncode == 5
        assert not server.calls
        replacement = tmp_path / "replacement-ca.pem"
        replacement.write_bytes(Path(files["ca_file"]).read_bytes())
        replacement.chmod(0o600)
        replacement.replace(client_ca)
        for _ in range(2):
            result = cli(server, client_ca)
            assert result.returncode == 0 and json.loads(result.stdout) == IDENTITY
        assert cli(server, old["ca_file"]).returncode == 5
        assert len(server.calls) == 2


@pytest.mark.parametrize("status", [301, 302, 303, 307, 308])
def test_native_tls_mutation_redirect_does_not_replay_or_change_idempotency_key(tmp_path, status):
    files = tls_files(tmp_path / "new")
    spec = {"project_id": "11111111-1111-4111-8111-111111111111"}
    with endpoint(tmp_path, files, redirect=status) as server:
        for attempt in range(2):
            with Client(
                server.url, TOKEN, verify=ssl.create_default_context(cafile=files["ca_file"])
            ) as client:
                with pytest.raises(ApiError) as error:
                    client.submit(spec, "persisted-caller-key")
                assert error.value.status == status and error.value.code == "HttpError"
                assert TOKEN not in str(error.value)
            assert len(server.posts) == attempt + 1
        assert server.calls == []
        assert (
            server.posts
            == [("/api/v1/workloads", "Bearer " + TOKEN, "persisted-caller-key", spec)] * 2
        )
