"""Actual loopback TLS transport and CLI; no execution-cluster calls."""

# ruff: noqa: F811
import json
import ssl
import subprocess
import sys
import threading
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace

import pytest
from gpu_platform_agent.journal import ProtocolError, initialize
from gpu_platform_agent.main import Transport
from test_reader_provider_https import tls  # noqa: F401


@pytest.fixture
def endpoint(tls, tmp_path):
    identity = initialize(tmp_path / "agent")
    credential = (tmp_path / "agent/agent.token").read_text().strip()
    state = SimpleNamespace(calls=[], redirect=False, identity=identity, token=credential)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            state.calls.append((self.path, self.headers.get("Authorization")))
            if state.redirect:
                self.send_response(302)
                self.send_header("Location", state.url + "/redirect-target")
                self.end_headers()
                return
            data = json.dumps(
                {"source_id": identity["source_id"], "ack_seq": 0, "items": []}
            ).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(tls.values["ca_file"], str(tmp_path / "key.pem"))
    server.socket = context.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    state.url = f"https://127.0.0.1:{server.server_port}"
    state.ca = tls.values["ca_file"]
    try:
        yield state
    finally:
        server.shutdown()
        server.server_close()
        thread.join(3)


def test_agent_tls_actual_cli_and_no_redirect(endpoint, tmp_path, monkeypatch):
    e = endpoint
    monkeypatch.setenv("https_proxy", "http://127.0.0.1:1")
    t = Transport(e.url, e.identity["agent_id"], e.token, e.ca)
    assert t.request("/commands")["source_id"] == e.identity["source_id"]
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "gpu_platform_agent.main",
            "run",
            "--once",
            "--directory",
            str(tmp_path / "agent"),
            "--url",
            e.url,
            "--ca-file",
            e.ca,
        ],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 0, result.stderr
    assert e.token not in result.stdout + result.stderr
    assert len(e.calls) == 2 and all(v == "Bearer " + e.token for _, v in e.calls)
    e.redirect = True
    with pytest.raises(urllib.error.HTTPError) as exc:
        t.request("/commands")
    assert exc.value.code == 302 and len(e.calls) == 3


def test_wrong_ca_never_sends_agent_credential(endpoint):
    e = endpoint
    t = Transport(e.url, e.identity["agent_id"], e.token, ssl.get_default_verify_paths().cafile)
    with pytest.raises(urllib.error.URLError):
        t.request("/commands")
    assert not e.calls


@pytest.mark.parametrize(
    "url,ca",
    [
        ("https://127.0.0.1:8443", None),
        ("http://127.0.0.1:8000", "/missing"),
        ("https://remote.invalid:443", "/missing"),
        ("https://user@127.0.0.1:8443", "/missing"),
        ("https://127.0.0.1:8443/path", "/missing"),
        ("https://127.0.0.1:8443?q=1", "/missing"),
    ],
)
def test_tls_configuration_fails_before_network(url, ca):
    with pytest.raises(ProtocolError):
        Transport(url, "agent", "credential", ca)
