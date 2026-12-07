"""Real loopback TLS/HTTP with synthetic rank partials: no CUDA or cluster authority."""

import hashlib
import http.client
import json
import socket
import ssl
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from gpu_platform.adapters.user_gateway import UserHTTPSBackend
from test_user_lws_runtime import sample

from scripts import pilot_user_lws_program as app


@pytest.fixture(scope="module")
def tls_material(tmp_path_factory):
    root = tmp_path_factory.mktemp("pilot-program-tls")
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "engine.unit.internal")])
    now = datetime.now(UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=1))
        .not_valid_after(now + timedelta(days=1))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .add_extension(
            x509.SubjectAlternativeName([x509.DNSName("engine.unit.internal")]), critical=False
        )
        .sign(key, hashes.SHA256())
    )
    cert_file, key_file = root / "tls.crt", root / "tls.key"
    cert_file.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_file.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        )
    )
    key_file.chmod(0o600)
    return {
        "GPU_PLATFORM_TLS_CERT": str(cert_file),
        "GPU_PLATFORM_TLS_KEY": str(key_file),
        "GPU_PLATFORM_TLS_CA": str(cert_file),
        "GPU_PLATFORM_TLS_SERVER_NAME": "engine.unit.internal",
    }


@contextmanager
def running(rank, tls_material):
    server, peer = app.servers(rank, address="127.0.0.1", port=0, peer_port=0, environ=tls_material)
    threads = []
    try:
        for listener in (server, peer):
            if listener is not None:
                thread = threading.Thread(
                    target=lambda item=listener: item.serve_forever(poll_interval=0.01),
                    daemon=True,
                )
                thread.start()
                threads.append((listener, thread))
        yield server, peer
    finally:
        for listener, thread in threads:
            listener.shutdown()
            listener.server_close()
            thread.join(timeout=5)
            assert not thread.is_alive()


def wire(port, path, value=None, *, context=None):
    if context is None:
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    else:
        connection = http.client.HTTPSConnection("127.0.0.1", port, context=context, timeout=5)
        connection.sock = context.wrap_socket(
            socket.create_connection(("127.0.0.1", port), timeout=5),
            server_hostname="engine.unit.internal",
        )
    try:
        connection.request(
            "GET" if value is None else "POST",
            path,
            body=None if value is None else json.dumps(value).encode(),
            headers={"Content-Type": "application/json"},
        )
        response = connection.getresponse()
        return response.status, json.loads(response.read(app.MAX_BODY + 1))
    finally:
        connection.close()


@pytest.fixture
def pair(tls_material, monkeypatch):
    calls = []

    def partial(rank):
        calls.append(rank)
        return 3.5 if rank == 0 else 5.5

    monkeypatch.setattr(app, "gpu_partial", partial)
    original_post = app.post
    with running(1, {}) as (worker, _), running(0, tls_material) as (leader, peer):
        monkeypatch.setattr(
            app, "post", lambda a, p, v: original_post(a, p, v, port=worker.server_port)
        )
        context = ssl.create_default_context(cafile=tls_material["GPU_PLATFORM_TLS_CA"])
        yield SimpleNamespace(
            leader=leader,
            peer=peer,
            worker=worker,
            calls=calls,
            context=context,
            request=lambda p, v=None: wire(leader.server_port, p, v, context=context),
            register=lambda: wire(peer.server_port, "/register", {"rank": 1}),
        )


@pytest.mark.parametrize("name", ("CERT", "KEY", "CA", "SERVER_NAME"))
@pytest.mark.parametrize("value", (None, "", " "))
def test_incomplete_tls_rejected_before_binding(tls_material, monkeypatch, name, value):
    env = dict(tls_material)
    if value is None:
        del env["GPU_PLATFORM_TLS_" + name]
    else:
        env["GPU_PLATFORM_TLS_" + name] = value

    def forbidden(*args, **kwargs):
        pytest.fail("TLS configuration failure must precede any listening socket")

    monkeypatch.setattr(app.TLSServer, "__init__", forbidden)
    with pytest.raises(ValueError, match="CompleteLeaderTLSRequired"):
        app.servers(0, port=0, peer_port=0, environ=env)


@pytest.mark.parametrize("name", ("CERT", "KEY", "CA"))
def test_unreadable_tls_material_does_not_fall_back_to_http(tls_material, tmp_path, name):
    env = {**tls_material, "GPU_PLATFORM_TLS_" + name: str(tmp_path / "absent")}
    with pytest.raises(OSError):
        app.servers(0, port=0, peer_port=0, environ=env)


@pytest.mark.parametrize("name", ("CERT", "KEY", "CA"))
def test_malformed_tls_material_fails_closed(tls_material, tmp_path, name):
    broken = tmp_path / "invalid.pem"
    broken.write_bytes(b"not a certificate or private key")
    env = {**tls_material, "GPU_PLATFORM_TLS_" + name: str(broken)}
    with pytest.raises(ssl.SSLError):
        app.servers(0, port=0, peer_port=0, environ=env)


@pytest.mark.parametrize("rank", (-1, 2, 99))
def test_extra_rank_is_not_accepted(tls_material, rank):
    with pytest.raises(ValueError, match="TwoRanksRequired"):
        app.servers(rank, port=0, peer_port=0, environ=tls_material)


def test_tls_floor_and_no_peer_client_certificate_requirement(tls_material):
    context = app.leader_tls(tls_material)
    assert context.minimum_version == ssl.TLSVersion.TLSv1_2
    assert context.verify_mode == ssl.CERT_NONE


def test_https_inference_needs_both_synthetic_partials_and_never_echoes_prompt(pair):
    assert pair.request("/health/ready")[0] == 503
    assert pair.request("/v1/completions", {"prompt": "private", "max_tokens": 2})[0] == 503
    assert pair.calls == []
    assert pair.register() == (200, {"registered": True})
    assert pair.request("/health/ready") == (200, {"ready": True, "rank": 0})
    status, value = pair.request("/v1/completions", {"prompt": "private", "max_tokens": 2})
    assert status == 200
    assert value["choices"][0]["text"] == "two-rank-gpu-result=9.0"
    assert "private" not in json.dumps(value)
    assert pair.calls == [1, 0]


def test_concurrent_https_calls_each_obtain_both_partials(pair):
    assert pair.register()[0] == 200
    with ThreadPoolExecutor(max_workers=4) as executor:
        results = list(
            executor.map(
                lambda _: pair.request("/v1/completions", {"prompt": "x", "max_tokens": 1}),
                range(8),
            )
        )
    assert all(status == 200 for status, _ in results)
    assert pair.calls.count(0) == pair.calls.count(1) == 8


@pytest.mark.parametrize("path", ("/register", "/partial"))
def test_public_tls_listener_has_no_peer_control_routes(pair, path):
    assert pair.request(path, {"rank": 1} if path == "/register" else {})[0] == 404
    assert pair.calls == []


@pytest.mark.parametrize("path", ("/v1/completions", "/partial", "/health/ready"))
def test_internal_registration_port_cannot_serve_inference(pair, path):
    assert wire(pair.peer.server_port, path, {"prompt": "x", "max_tokens": 1})[0] == 404
    assert pair.calls == []


def test_plaintext_on_public_tls_port_is_rejected_and_server_survives(pair):
    with pytest.raises((OSError, http.client.HTTPException)):
        wire(pair.leader.server_port, "/v1/completions", {"prompt": "x", "max_tokens": 1})
    assert pair.calls == []
    assert pair.request("/health/ready")[0] == 503


@pytest.mark.parametrize(
    "value", ("not-an-object", {"prompt": "x", "max_tokens": True}, {"prompt": "x" * 4097})
)
def test_invalid_or_oversized_https_request_does_not_compute(pair, value):
    assert pair.register()[0] == 200
    assert pair.request("/v1/completions", value)[0] == 503
    assert pair.calls == []


@pytest.mark.parametrize("fault", ("trust", "hostname"))
def test_bad_trust_or_hostname_cannot_reach_handler(pair, fault):
    context = ssl.create_default_context() if fault == "trust" else pair.context
    with socket.create_connection(("127.0.0.1", pair.leader.server_port), timeout=5) as raw:
        with pytest.raises(ssl.SSLCertVerificationError):
            context.wrap_socket(
                raw, server_hostname="engine.unit.internal" if fault == "trust" else "wrong.invalid"
            )
    assert pair.calls == []
    assert pair.request("/health/ready")[0] == 503


def test_failed_partial_cannot_be_replaced_with_a_success(pair, monkeypatch):
    assert pair.register()[0] == 200

    def failed(*_):
        raise OSError("synthetic peer loss")

    monkeypatch.setattr(app, "post", failed)
    assert pair.request("/v1/completions", {"prompt": "x", "max_tokens": 1}) == (
        503,
        {"error": "inference_unavailable"},
    )
    assert pair.calls == []


def test_restart_has_no_retained_registration_or_cached_partial(tls_material, monkeypatch):
    monkeypatch.setattr(app, "gpu_partial", lambda _: pytest.fail("no CUDA in this test"))
    for _ in range(2):
        with running(0, tls_material) as (leader, peer):
            context = ssl.create_default_context(cafile=tls_material["GPU_PLATFORM_TLS_CA"])
            assert wire(leader.server_port, "/health/ready", context=context)[0] == 503
            assert wire(peer.server_port, "/register", {"rank": 1})[0] == 200
            assert wire(leader.server_port, "/health/ready", context=context)[0] == 200


def test_failed_gpu_startup_never_opens_listener(tls_material, monkeypatch):
    for name, value in tls_material.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("LWS_WORKER_INDEX", "0")

    def failed(_):
        raise ValueError("synthetic CUDA startup failure")

    monkeypatch.setattr(app, "gpu_partial", failed)
    monkeypatch.setattr(app, "servers", lambda *_: pytest.fail("must not bind before CUDA"))
    with pytest.raises(ValueError, match="synthetic CUDA"):
        app.main()


def test_worker_registers_only_on_internal_port_after_cuda_startup(monkeypatch):
    events = []
    monkeypatch.setenv("LWS_WORKER_INDEX", "1")
    monkeypatch.setenv("LWS_LEADER_ADDRESS", "leader.unit.internal")
    monkeypatch.setattr(app, "gpu_partial", lambda r: events.append(("cuda", r)))

    class Server:
        def serve_forever(self, **_):
            raise KeyboardInterrupt

        def server_close(self):
            events.append("closed")

    def servers(rank):
        events.append(("bind", rank))
        return Server(), None

    def post(address, path, value, *, port):
        events.append((address, path, value, port))
        return {"registered": True}

    monkeypatch.setattr(app, "servers", servers)
    monkeypatch.setattr(app, "post", post)
    monkeypatch.setattr(
        app.threading,
        "Thread",
        lambda target, args=(), **_: SimpleNamespace(start=lambda: target(*args)),
    )
    with pytest.raises(KeyboardInterrupt):
        app.main()
    assert events == [
        ("cuda", 1),
        ("bind", 1),
        ("leader.unit.internal", "/register", {"rank": 1}, 8081),
        "closed",
    ]


def test_peer_bind_failure_closes_already_created_tls_listener(tls_material, monkeypatch):
    original = app.TLSServer.server_close
    closed = []

    def close(server):
        closed.append(server)
        original(server)

    monkeypatch.setattr(app.TLSServer, "server_close", close)
    with socket.socket() as occupied:
        occupied.bind(("127.0.0.1", 0))
        occupied.listen()
        with pytest.raises(OSError):
            app.servers(
                0,
                address="127.0.0.1",
                port=0,
                peer_port=occupied.getsockname()[1],
                environ=tls_material,
            )
    assert len(closed) == 1
    assert closed[0].socket.fileno() == -1


def test_existing_product_https_backend_can_call_validation_program(pair, tls_material):
    group, _, _ = sample()
    group.update(lws_uid=str(uuid4()), deadline=datetime.now(UTC) + timedelta(seconds=60))
    group["compiled_manifest"]["spec"]["leaderWorkerTemplate"]["leaderTemplate"]["spec"][
        "containers"
    ][0]["readinessProbe"]["tcpSocket"]["port"] = pair.leader.server_port
    ca = Path(tls_material["GPU_PLATFORM_TLS_CA"])
    ca_hash = hashlib.sha256(ca.read_bytes()).hexdigest()
    group["binding"]["user_gateway"] = {
        "tls_server_name": "engine.unit.internal",
        "ca_sha256": ca_hash,
    }
    pods = [str(uuid4()), str(uuid4())]
    witness = {
        "group_id": str(group["id"]),
        "lws_uid": group["lws_uid"],
        "pod_uids": pods,
        "leader_uid": pods[0],
        "leader_ip": "127.0.0.1",
    }
    backend = UserHTTPSBackend(
        {
            "profile_id": str(uuid4()),
            "group_id": str(group["id"]),
            "lws_uid": group["lws_uid"],
            "server": f"https://127.0.0.1:{pair.leader.server_port}",
            "path": "/v1/completions",
            "ca_file": str(ca),
            "ca_sha256": ca_hash,
            "tls_server_name": "engine.unit.internal",
            "readiness_path": "/health/ready",
        },
        lambda _: dict(witness),
    )
    try:
        with pytest.raises(ValueError, match="not ready"):
            backend.invocation_witness(group)
        assert pair.calls == []
        assert pair.register()[0] == 200
        assert backend.invocation_witness(group) == witness
        assert pair.calls == []
        value = backend.complete(
            group,
            str(uuid4()),
            {"prompt": "x", "max_tokens": 1},
            datetime.now(UTC) + timedelta(seconds=5),
            witness,
        )
        assert value["choices"][0]["text"] == "two-rank-gpu-result=9.0"
    finally:
        backend.close()


def test_program_remains_inside_existing_immutable_argv_budget():
    from gpu_platform_contracts.workloads import Text
    from pydantic import TypeAdapter

    source = Path(app.__file__).read_text()
    assert len(source.encode()) <= 8192
    assert TypeAdapter(Text).validate_python(source) == source
