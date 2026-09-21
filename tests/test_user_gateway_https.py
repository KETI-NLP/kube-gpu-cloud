"""Actual loopback TLS: arbitrary JSON, no credential forwarding, strict response bounds."""

import hashlib
import json
import ssl
import subprocess
import threading
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform.adapters.user_gateway import UserHTTPSBackend
from gpu_platform_contracts.user_invocations import UserInvocationInput
from pydantic import ValidationError
from test_user_lws_runtime import sample


@pytest.fixture
def engine_tls(tmp_path):
    ca, key = tmp_path / "ca.pem", tmp_path / "key.pem"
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
            "subjectAltName=IP:127.0.0.1,DNS:engine.unit.internal",
            "-keyout",
            str(key),
            "-out",
            str(ca),
        ],
        capture_output=True,
        check=True,
        timeout=15,
    )
    state = SimpleNamespace(calls=[], fault=None)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            state.calls.append(
                {"path": self.path, "headers": dict(self.headers), "body": json.loads(body)}
            )
            raw = json.dumps({"echo": json.loads(body)}).encode()
            status = 200
            if state.fault == "large":
                raw = b"x" * 65537
            elif state.fault == "duplicate":
                raw = b'{"value":1,"value":2}'
            elif state.fault == "nan":
                raw = b'{"value":NaN}'
            elif state.fault == "invalid":
                raw = b"private invalid error"
            elif state.fault == "redirect":
                status = 302
            self.send_response(status)
            self.send_header(
                "Content-Type", "text/html" if state.fault == "html" else "application/json"
            )
            self.send_header("Content-Encoding", "gzip" if state.fault == "gzip" else "identity")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Set-Cookie", "injected=untrusted")
            if state.fault == "redirect":
                self.send_header("Location", "https://outside.invalid/leak")
            self.end_headers()
            try:
                self.wfile.write(raw)
            except (BrokenPipeError, ConnectionResetError):
                pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(ca, key)
    server.socket = ctx.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    group, _, _ = sample()
    group["lws_uid"] = str(uuid4())
    group["deadline"] = datetime.now(UTC) + timedelta(seconds=90)
    group["compiled_manifest"]["spec"]["leaderWorkerTemplate"]["leaderTemplate"]["spec"][
        "containers"
    ][0]["readinessProbe"]["tcpSocket"]["port"] = server.server_port
    pods = [str(uuid4()), str(uuid4())]
    witness = {
        "contract": "user-serving-json-witness-v1",
        "group_id": str(group["id"]),
        "lws_uid": group["lws_uid"],
        "pod_uids": pods,
        "leader_uid": pods[0],
        "leader_ip": "127.0.0.1",
        "observed_at": datetime.now(UTC).isoformat(),
    }
    config = {
        "profile_id": str(uuid4()),
        "group_id": str(group["id"]),
        "lws_uid": group["lws_uid"],
        "server": f"https://127.0.0.1:{server.server_port}",
        "path": "/custom/infer",
        "ca_file": str(ca),
        "ca_sha256": hashlib.sha256(ca.read_bytes()).hexdigest(),
    }
    backend = UserHTTPSBackend(config, lambda _: dict(witness))
    try:
        yield state, group, witness, config, backend
    finally:
        backend.close()
        server.shutdown()
        server.server_close()
        thread.join()


def invoke(v, payload=None):
    _, g, w, _, backend = v
    return backend.complete(
        g, str(uuid4()), payload or {"custom": [1, 2]}, datetime.now(UTC) + timedelta(seconds=10), w
    )


def test_tls_fixed_path_no_tokens_cookies_redirect_or_ambient_proxy(engine_tls, monkeypatch):
    state, _, _, _, _ = engine_tls
    monkeypatch.setenv("HTTPS_PROXY", "http://outside.invalid:1")
    assert invoke(engine_tls) == {"echo": {"custom": [1, 2]}}
    assert invoke(engine_tls, {"another": True}) == {"echo": {"another": True}}
    for call in state.calls:
        assert call["path"] == "/custom/infer"
        assert not any(k.lower() in ("authorization", "cookie") for k in call["headers"])
        assert call["headers"]["X-Request-Id"]


@pytest.mark.parametrize(
    "fault", ["large", "duplicate", "nan", "invalid", "redirect", "html", "gzip"]
)
def test_bad_engine_responses_do_not_retry(engine_tls, fault):
    state, *_ = engine_tls
    state.fault = fault
    with pytest.raises(ValueError):
        invoke(engine_tls)
    assert len(state.calls) == 1


def test_leader_change_before_send_has_no_io(engine_tls):
    state, _, w, _, _ = engine_tls
    expected = dict(w)
    w["leader_uid"] = str(uuid4())
    with pytest.raises(ValueError, match="leader changed"):
        engine_tls[-1].complete(
            engine_tls[1], str(uuid4()), {}, datetime.now(UTC) + timedelta(seconds=10), expected
        )
    assert not state.calls


@pytest.mark.parametrize(
    "payload", [{"x": float("inf")}, {"x": "a" * 32769}, {"x": set()}, {"x": {1: "bad"}}]
)
def test_non_json_or_unbounded_payload(payload):
    with pytest.raises((ValidationError, ValueError)):
        UserInvocationInput(payload=payload)


def test_private_catalog_accepts_engine_config_and_rejects_cache_drift(
    engine_tls, tmp_path, monkeypatch
):
    from gpu_platform.adapters import user_gateway
    from gpu_platform.adapters.user_serving_catalog import UserServingCatalog

    _, g, w, config, _ = engine_tls
    path = tmp_path / "catalog.json"
    path.write_text(
        json.dumps({"contract": "user-serving-transports-v1", "clusters": [], "engines": [config]})
    )
    path.chmod(0o600)
    catalog = UserServingCatalog.load(path)
    catalog.transports[g["binding"]["cluster_uid"]] = type(
        "Transport", (), {"close": lambda _: None}
    )()
    monkeypatch.setattr(user_gateway, "UserLeaderWitness", lambda _: lambda g: w)
    try:
        descriptor, backend = catalog.engine(config["profile_id"], g)
        assert descriptor["configuration_sha256"]
        assert "ca_file" not in descriptor and "server" not in descriptor
        assert backend.witness(g) == w
        catalog.engine_configs[config["profile_id"]]["path"] = "/changed"
        with pytest.raises(ValueError, match="cached engine configuration changed"):
            catalog.engine(config["profile_id"], g)
    finally:
        catalog.close()
    path.chmod(0o644)
    with pytest.raises(ValueError):
        UserServingCatalog.load(path)


@pytest.mark.parametrize("wrong_name", [False, True])
def test_pinned_ip_with_separate_tls_dns_identity(engine_tls, wrong_name):
    state, g, w, config, _ = engine_tls
    name = "wrong.unit.internal" if wrong_name else "engine.unit.internal"
    g["binding"]["user_gateway"] = {
        "contract": "user-serving-gateway-binding-v1",
        "tls_server_name": name,
        "ca_sha256": config["ca_sha256"],
    }
    backend = UserHTTPSBackend({**config, "tls_server_name": name}, lambda _: dict(w))
    try:
        if wrong_name:
            import httpx

            with pytest.raises(httpx.ConnectError):
                backend.complete(g, str(uuid4()), {}, datetime.now(UTC) + timedelta(seconds=10), w)
            assert not state.calls
        else:
            assert backend.complete(
                g, str(uuid4()), {"dns": True}, datetime.now(UTC) + timedelta(seconds=10), w
            ) == {"echo": {"dns": True}}
            assert len(state.calls) == 1
    finally:
        backend.close()


def test_catalog_requires_live_route_check_for_gateway_calls(engine_tls, monkeypatch):
    from contextlib import contextmanager

    from gpu_platform.adapters import user_gateway
    from gpu_platform.adapters.user_serving_catalog import UserServingCatalog

    state, g, w, config, _ = engine_tls
    name = "engine.unit.internal"
    g["binding"]["user_gateway"] = {
        "contract": "user-serving-gateway-binding-v1",
        "tls_server_name": name,
        "ca_sha256": config["ca_sha256"],
    }
    config = {**config, "tls_server_name": name}
    checks = []
    monkeypatch.setattr(user_gateway, "UserLeaderWitness", lambda _: lambda _: dict(w))
    catalog = UserServingCatalog(
        {g["binding"]["cluster_uid"]: SimpleNamespace(close=lambda: None)},
        {config["profile_id"]: config},
    )

    @contextmanager
    def uow():
        yield SimpleNamespace(
            serving_placements=SimpleNamespace(active_for_group=lambda *args: None),
            user_serving_routes=SimpleNamespace(
                latest=lambda *args: {"route": "registered"},
                active=lambda *args: checks.append("active"),
            ),
            credit_management=SimpleNamespace(now=lambda: datetime.now(UTC)),
        )

    try:
        _, backend = catalog.engine(config["profile_id"], g)
        with pytest.raises(ValueError, match="registered route reader"):
            backend.witness(g)
        catalog.uow = uow
        catalog.resolve = lambda route, group: SimpleNamespace(
            check_current=lambda group: checks.append("current dependencies")
        )
        assert backend.complete(
            g, str(uuid4()), {}, datetime.now(UTC) + timedelta(seconds=10), w
        ) == {"echo": {}}
        assert checks == ["active", "current dependencies"] and len(state.calls) == 1

        def unavailable(*args):
            raise ValueError("policy drift")

        catalog.resolve = unavailable
        with pytest.raises(ValueError, match="policy drift"):
            backend.complete(g, str(uuid4()), {}, datetime.now(UTC) + timedelta(seconds=10), w)
        assert len(state.calls) == 1
    finally:
        catalog.close()


@pytest.mark.parametrize("host_skew_seconds", [-3600, 3600])
@pytest.mark.parametrize("read_delay_seconds", [1, 6])
def test_catalog_witness_uses_db_read_start_and_preserves_staleness(
    engine_tls, monkeypatch, host_skew_seconds, read_delay_seconds
):
    from contextlib import contextmanager
    from types import SimpleNamespace

    from gpu_platform.adapters import user_gateway
    from gpu_platform.adapters.user_serving_catalog import UserServingCatalog
    from gpu_platform.application.user_invocations import witness
    from gpu_platform.domain.models import Problem

    _, g, w, config, _ = engine_tls
    now = datetime.now(UTC)
    state = {"transaction": False, "now": now}

    @contextmanager
    def uow():
        state["transaction"] = True
        try:
            yield SimpleNamespace(
                credit_management=SimpleNamespace(now=lambda: state["now"]),
                serving_placements=SimpleNamespace(active_for_group=lambda *args: None),
                serving_engine_profiles=SimpleNamespace(any_latest=lambda *args: None),
            )
        finally:
            state["transaction"] = False

    def read_graph(group):
        assert not state["transaction"]
        state["now"] += timedelta(seconds=read_delay_seconds)
        return {**w, "observed_at": (now + timedelta(seconds=host_skew_seconds)).isoformat()}

    monkeypatch.setattr(user_gateway, "UserLeaderWitness", lambda _: read_graph)
    catalog = UserServingCatalog(
        {g["binding"]["cluster_uid"]: SimpleNamespace(close=lambda: None)},
        {config["profile_id"]: config},
        uow=uow,
    )
    try:
        _, backend = catalog.engine(config["profile_id"], g)
        proof = backend.witness(g)
        assert proof["observed_at"] == now.isoformat()
        if read_delay_seconds > 5:
            with pytest.raises(Problem, match="UserServingWitnessChanged"):
                witness(proof, g, state["now"])
        else:
            assert witness(proof, g, state["now"])["group_id"] == str(g["id"])
    finally:
        catalog.close()
