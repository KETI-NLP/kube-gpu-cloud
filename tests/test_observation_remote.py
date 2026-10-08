"""Pinned TLS observation transport preserves durable outbox retry boundaries."""

import hashlib
import http.client
import json
import socket
import ssl
import threading
import urllib.error
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from uuid import uuid4

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_agent.observation_remote import ObservationRemote
from gpu_platform_evidence import canonical, digest
from test_observation_ingest import batches, registration


@pytest.fixture
def tls_origin(tmp_path):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "observation.pilot.test")])
    now = datetime.now(UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=1))
        .not_valid_after(now + timedelta(hours=1))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .add_extension(
            x509.SubjectAlternativeName([x509.DNSName("observation.pilot.test")]), critical=False
        )
        .sign(key, hashes.SHA256())
    )
    ca = tmp_path / "ca.pem"
    ca.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    ca.chmod(0o600)
    private = tmp_path / "tls.key"
    private.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    private.chmod(0o600)
    state = {
        "requests": [],
        "sni": [],
        "receipt": None,
        "envelope": None,
        "lose_post": False,
        "status": 200,
    }

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def do_GET(self):
            self.handle_request()

        def do_POST(self):
            self.handle_request()

        def handle_request(self):
            state["requests"].append((self.command, self.path, self.headers.get("Host")))
            # TEST-only exact per-route credentials for admin/source separation.
            # Historical observation tests keep their original single token.
            expected_token = state.get("TEST_credentials", {}).get(
                (self.command, self.path), "scoped-token"
            )
            assert self.headers["Authorization"] == "Bearer " + expected_token
            status = state["status"]
            body = {"items": []}
            if "TEST_protocol" in state:
                payload = (
                    json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                    if self.command == "POST"
                    else None
                )
                status, body = state["TEST_protocol"](self.command, self.path, payload)
                if status == 0:  # TEST server lost ACK, never a native/fence grant.
                    self.connection.shutdown(socket.SHUT_RDWR)
                    self.connection.close()
                    return
            elif self.command == "POST":
                envelope = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                state["envelope"] = envelope
                b = envelope["body"]
                state["receipt"] = {
                    **{
                        k: b[k]
                        for k in (
                            "source_id",
                            "epoch",
                            "registration_revision",
                            "registration_digest",
                            "batch_hash",
                        )
                    },
                    "session_id": b["batch"]["session_id"],
                    "sequence": b["batch"]["sequence"],
                    "id": str(uuid4()),
                    "envelope_hash": digest(envelope),
                    "decision": "Accepted",
                    "head_sequence": b["batch"]["sequence"],
                    "head_hash": digest(b["batch"]),
                    "accounting_eligible": False,
                    "execution_enabled": False,
                }
                if state["lose_post"]:
                    state["lose_post"] = False
                    self.connection.shutdown(socket.SHUT_RDWR)
                    self.connection.close()
                    return
                body = state["receipt"]
            elif self.path.endswith("/receipts/1"):
                body = state["receipt"]
                if body is None:
                    status = 404
            elif self.path == "/internal/v1/observation-sessions":
                if state["envelope"]:
                    b = state["envelope"]["body"]
                    body = {
                        "items": [{"session_id": b["batch"]["session_id"], "maximum_sequence": 1}]
                    }
            else:
                if state["envelope"]:
                    b = state["envelope"]["body"]
                    body = {
                        "source_id": b["source_id"],
                        "epoch": b["epoch"],
                        "current_registration": True,
                        "state": "Observing",
                        "maximum_sequence": 1,
                        "head_sequence": 1,
                        "head_hash": digest(b["batch"]),
                    }
                else:
                    status = 404
            self.send_response(status)
            if status == 302:
                self.send_header("Location", "https://credential-leak.invalid/")
            raw = canonical(body)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(ca, private)
    context.set_servername_callback(lambda _sock, hostname, _context: state["sni"].append(hostname))
    server.socket = context.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"https://observation.pilot.test:{server.server_port}", ca, state
    finally:
        server.shutdown()
        server.server_close()
        thread.join(5)


def remote(origin, **kwargs):
    url, ca, _state = origin
    return ObservationRemote(
        url,
        "scoped-token",
        ca_file=ca,
        ca_sha256=hashlib.sha256(ca.read_bytes()).hexdigest(),
        connect_address="127.0.0.1",
        **kwargs,
    )


def test_tls_loopback_preserves_origin_sni_and_outbox_lost_ack_restart(tls_origin, tmp_path):
    url, _ca, state = tls_origin
    key, registered = registration()
    directory = tmp_path / "outbox"
    box = ObservationOutbox(directory, registered, key)
    body = batches(registered)[0]
    box.append({"body": body, "head": digest(body)})
    state["lose_post"] = True
    with pytest.raises(http.client.RemoteDisconnected):
        box.flush(remote(tls_origin))
    assert box.status()["acknowledged"] == 0
    assert state["receipt"] is not None
    box.close()
    box = ObservationOutbox(directory, registered)
    try:
        assert box.flush(remote(tls_origin))["delivered"] == 1
        assert box.flush(remote(tls_origin))["delivered"] == 0
        assert box.status() == {
            "retained": 1,
            "acknowledged": 1,
            "quarantined": False,
            "accounting_eligible": False,
            "execution_enabled": False,
        }
    finally:
        box.close()
    assert sum(method == "POST" for method, _path, _host in state["requests"]) == 1
    assert set(state["sni"]) == {"observation.pilot.test"}
    assert all(host == url.removeprefix("https://") for _method, _path, host in state["requests"])


def test_pinned_ca_mismatch_prevents_any_network_or_outbox_change(tls_origin):
    url, ca, state = tls_origin
    with pytest.raises(ValueError, match="InvalidPinnedObservationCA"):
        ObservationRemote(
            url, "scoped-token", ca_file=ca, ca_sha256="0" * 64, connect_address="127.0.0.1"
        )
    assert state["requests"] == [] and state["sni"] == []


def test_loopback_does_not_bypass_tls_hostname_validation(tls_origin):
    url, ca, state = tls_origin
    bad = ObservationRemote(
        url.replace("observation.pilot.test", "wrong.pilot.test"),
        "scoped-token",
        ca_file=ca,
        ca_sha256=hashlib.sha256(ca.read_bytes()).hexdigest(),
        connect_address="127.0.0.1",
    )
    with pytest.raises(urllib.error.URLError):
        bad.list_sessions()
    assert state["requests"] == []
    assert state["sni"] == ["wrong.pilot.test"]


@pytest.mark.parametrize("status", [302, 403, 404, 500])
def test_catalog_errors_and_redirect_never_become_missing_session(tls_origin, status):
    _url, _ca, state = tls_origin
    state["status"] = status
    with pytest.raises(RuntimeError, match=f"Observation HTTP {status}"):
        remote(tls_origin).list_sessions()
    assert len(state["requests"]) == 1


def test_only_expected_session_or_receipt_404_is_missing(tls_origin):
    sid = str(uuid4())
    transport = remote(tls_origin)
    assert transport.get_session(sid) is None
    assert transport.get_receipt(sid, 1) is None


@pytest.mark.parametrize(
    "server,kwargs",
    [
        ("http://remote.invalid", {}),
        ("https://user:password@pilot.test", {}),
        ("https://pilot.test/path", {}),
        ("https://pilot.test?query=1", {}),
        ("https://pilot.test#fragment", {}),
        ("https://pilot.test:0", {}),
        ("https://pilot.test:99999", {}),
        ("http://127.0.0.1", {"ca_file": "ignored", "ca_sha256": "0" * 64}),
        ("https://pilot.test", {"ca_file": "ignored"}),
        ("https://pilot.test", {"connect_address": "127.0.0.1"}),
    ],
)
def test_relay_rejects_ambiguous_origin_or_incomplete_tls_pins(server, kwargs):
    with pytest.raises(ValueError):
        ObservationRemote(server, "token", **kwargs)


@pytest.mark.parametrize("address", ["10.1.92.11", "example.test", "127.0.0.1:8443"])
def test_connect_address_is_only_an_explicit_loopback_ip(tls_origin, address):
    url, ca, state = tls_origin
    with pytest.raises(ValueError, match="ObservationLoopbackAddressRequired"):
        ObservationRemote(
            url,
            "scoped-token",
            ca_file=ca,
            ca_sha256=hashlib.sha256(ca.read_bytes()).hexdigest(),
            connect_address=address,
        )
    assert state["requests"] == []


def test_path_components_and_bounded_strict_response_are_checked():
    class Opener:
        def open(self, *_args, **_kwargs):
            return BytesIO(b'{"items":[],"items":[]}')

    transport = ObservationRemote("http://127.0.0.1:8765", "token", opener=Opener())
    with pytest.raises(ValueError):
        transport.get_session("../../token")
    with pytest.raises(ValueError):
        transport.get_receipt(str(uuid4()), True)
    with pytest.raises(ProtocolError, match="duplicate field"):
        transport.list_sessions()
