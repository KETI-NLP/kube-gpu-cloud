"""LOCAL pilot configuration/TLS and TEST authority; never actual GPU evidence."""

# ruff: noqa: F811
import base64
import hashlib
import json
import ssl
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.cluster_reader import read_cluster_snapshot
from gpu_platform.adapters.gateway_tls import GatewayTLS
from gpu_platform.adapters.object_provider import private_read
from gpu_platform.domain.models import Problem
from gpu_platform.entrypoints import main as entry
from gpu_platform.entrypoints.deployment_accounts import _Projection
from gpu_platform.entrypoints.deployment_config import load
from gpu_platform.transport.api import create_app
from gpu_platform_cli.cluster_config import options, validate_exec
from gpu_platform_contracts.access_gateway import gateway_origin
from test_access_leases import change
from test_kubernetes_gateway import c, cpu, g, managed, o, p, tls  # noqa: F401
from test_pilot_deployment import deployment


def settings(tmp_path):
    config, raw = deployment(tmp_path)
    raw["gateway_tls"] = dict(
        origin="https://localhost:8443",
        ca_file=raw["database"]["ca_file"],
        cert_file=raw["api_tls"]["certificate_file"],
        key_file=raw["api_tls"]["private_key_file"],
    )
    config.write_text(json.dumps(raw))
    return config, raw


@pytest.mark.parametrize("process", ["api", "check", "openapi"])
def test_pilot_accepts_same_api_tls_and_does_not_change_issuer_authority(tmp_path, process):
    config, raw = settings(tmp_path)
    loaded = load(config, process)
    gateway = GatewayTLS.load(loaded["gateway_tls"], pilot_api_tls=loaded["api_tls"])
    assert gateway.origin == raw["gateway_tls"]["origin"]
    assert gateway.pilot_binding[2] == raw["api_tls"]["certificate_sha256"]
    assert loaded["serving_authority"] == "postgres-current-head-v1"
    assert not any(k in loaded for k in ("access_issuer", "cluster_issuer", "reader_provider"))
    gateway.current()
    assert GatewayTLS.load(loaded["gateway_tls"], pilot_api_tls=loaded["api_tls"]) == gateway


@pytest.mark.parametrize(
    "process", ["migration", "worker", "user-serving-worker", "serving-scope-worker"]
)
def test_non_api_process_never_reads_or_retains_gateway_private_inputs(tmp_path, process):
    config, raw = settings(tmp_path)
    Path(raw["gateway_tls"]["key_file"]).unlink()
    assert "gateway_tls" not in load(config, process)


@pytest.mark.parametrize(
    "fault", ["port", "certificate", "key", "hash", "origin", "extra", "null-origin", "boolean"]
)
def test_invalid_gateway_cannot_override_pilot_listener_or_tls(tmp_path, fault):
    config, raw = settings(tmp_path)
    if fault == "port":
        raw["gateway_tls"]["origin"] = "https://localhost:9443"
    elif fault == "certificate":
        raw["gateway_tls"]["cert_file"] = raw["database"]["ca_file"]
    elif fault == "key":
        other = tmp_path / "another.key"
        other.write_bytes(Path(raw["gateway_tls"]["key_file"]).read_bytes())
        other.chmod(0o600)
        raw["gateway_tls"]["key_file"] = str(other)
    elif fault == "hash":
        raw["api_tls"]["certificate_sha256"] = "0" * 64
    elif fault == "origin":
        raw["gateway_tls"]["origin"] = "https://user@localhost:8443"
    elif fault == "extra":
        raw["gateway_tls"]["insecure"] = True
    elif fault == "null-origin":
        raw["gateway_tls"]["origin"] = None
    else:
        raw["gateway_tls"] = False
    config.write_text(json.dumps(raw))
    with pytest.raises(ValueError):
        load(config, "api")


@pytest.mark.parametrize(
    "origin",
    [
        "https://api.team.example:8443",
        "https://127.0.0.1:8443",
        "https://[::1]:8443",
    ],
)
def test_canonical_fixed_origin(origin):
    assert gateway_origin(origin) == origin


@pytest.mark.parametrize(
    "origin",
    [
        None,
        True,
        "http://api.team.example:8443",
        "https://api.team.example",
        "https://API.team.example:8443",
        "https://api.team.example:08443",
        "https://api.team.example:0",
        "https://api.team.example:65536",
        "https://api.team.example:8443/",
        "https://user@api.team.example:8443",
        "https://api.team.example:8443?x=1",
        "https://api.team.example:8443#fragment",
        "https://api.team.example.:8443",
        "https://bad_label.example:8443",
        "https://127.1:8443",
        "https://[fe80::1%25eth0]:8443",
        "https://0.0.0.0:8443",
        "https://api.team.example:8443\n",
        "https://*.team.example:8443",
    ],
)
def test_noncanonical_or_unbounded_origin_rejected(origin):
    with pytest.raises(ValueError):
        gateway_origin(origin)


def test_direct_build_checks_gateway_before_issuer_or_DB_construction(tmp_path, monkeypatch):
    config, _ = settings(tmp_path)
    loaded = load(config, "api")
    loaded["gateway_tls"]["key_file"] = "/not-the-API-key"

    def forbidden(*_args, **_kwargs):
        pytest.fail("invalid gateway reached an external constructor")

    monkeypatch.setattr(entry, "OidcVerifier", forbidden)
    monkeypatch.setattr(entry, "Database", forbidden)
    with pytest.raises(ValueError, match="pinned API"):
        entry.build(loaded)


def test_direct_build_passes_pinned_gateway_to_existing_app(tmp_path, monkeypatch):
    config, _ = settings(tmp_path)
    loaded = load(config, "api")
    captured = {}
    database = SimpleNamespace(uow=object(), run=object(), ready=object())
    monkeypatch.setattr(entry, "OidcVerifier", lambda _: object())
    monkeypatch.setattr(entry, "Database", lambda *_a, **_kw: database)
    monkeypatch.setattr(entry, "UserServingCatalog", SimpleNamespace(load=lambda _: None))

    def app(*_a, **kw):
        captured.update(kw)
        return SimpleNamespace(state=SimpleNamespace())

    monkeypatch.setattr(entry, "create_app", app)
    entry.build(loaded)
    assert captured["gateway_tls"].pilot_binding is not None
    assert captured["serving_usage_candidates"] is not None
    assert captured["access_signer"] is captured["cluster_signer"] is None


def test_pilot_main_keeps_API_listener_and_never_uses_legacy_TLS_override(tmp_path, monkeypatch):
    config, _ = settings(tmp_path)
    loaded = load(config, "api")
    app = SimpleNamespace(
        state=SimpleNamespace(serving_control_tls=None, user_serving_catalog=None)
    )
    closed = []
    captured = {}
    monkeypatch.setattr(entry, "load", lambda *_: loaded)
    monkeypatch.setattr(
        entry, "build", lambda *_a, **_kw: (SimpleNamespace(close=lambda: closed.append(True)), app)
    )
    monkeypatch.setattr(entry.uvicorn, "run", lambda application, **kw: captured.update(kw))
    monkeypatch.setattr(sys, "argv", ["gpu-platform-server", "api", "--config", str(config)])
    entry.main()
    assert captured["host"] == loaded["api_tls"]["listen_host"]
    assert captured["port"] == 8443
    assert captured["ssl_certfile"] == loaded["api_tls"]["cert_file"]
    assert captured["ssl_keyfile"] == loaded["api_tls"]["key_file"]
    assert closed == [True]


def test_pilot_TLS_uses_same_certificate_with_normal_hostname_verification(tmp_path, monkeypatch):
    config, raw = settings(tmp_path)
    loaded = load(config, "api")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            pass

        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"LOCAL-TLS")

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(loaded["api_tls"]["cert_file"], loaded["api_tls"]["key_file"])
    server.socket = context.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        api = {**loaded["api_tls"], "listen_port": server.server_port}
        values = {**loaded["gateway_tls"], "origin": f"https://localhost:{server.server_port}"}
        gateway = GatewayTLS.load(values, pilot_api_tls=api)
        monkeypatch.setenv("HTTPS_PROXY", "http://outside.invalid:1")
        with httpx.Client(
            verify=ssl.create_default_context(cafile=values["ca_file"]), trust_env=False
        ) as client:
            assert client.get(gateway.origin).text == "LOCAL-TLS"
        # A wrong hostname is not fixed by a different SNI or disabled verification.
        from gpu_platform_client.loopback_tls import LoopbackTLSTransport

        wrong = f"https://another.invalid:{server.server_port}"
        with httpx.Client(
            transport=LoopbackTLSTransport(
                wrong, "127.0.0.1", ssl.create_default_context(cafile=values["ca_file"])
            ),
            trust_env=False,
        ) as client:
            with pytest.raises(httpx.ConnectError):
                client.get(wrong)
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def test_root_owned_pinned_public_CA_does_not_relax_private_key_or_provider_tokens(
    tmp_path, monkeypatch
):
    path = tmp_path / "CA.pem"
    path.write_bytes(b"TEST-public")
    path.chmod(0o644)
    real = __import__("os").fstat

    def root_stat(fd):
        info = real(fd)
        return SimpleNamespace(st_mode=info.st_mode, st_uid=0, st_size=info.st_size)

    monkeypatch.setattr("os.fstat", root_stat)
    assert private_read(path, 32, private=False, pinned_public=True) == b"TEST-public"
    with pytest.raises(ValueError):
        private_read(path, 32, private=False)
    with pytest.raises(ValueError):
        private_read(path, 32, pinned_public=True)
    path.chmod(0o666)
    with pytest.raises(ValueError):
        private_read(path, 32, private=False, pinned_public=True)


def test_isolated_projection_reuses_only_API_key_and_omits_gateway_from_workers(tmp_path):
    _, raw = settings(tmp_path)
    for role in ("api", "worker", "user-serving-worker", "serving-scope-worker"):
        projection = _Projection(
            raw["deployment_id"], role, "gpu-platform-" + role + ".service", raw
        )
        projection.build()
        if role == "api":
            assert (
                projection.value["gateway_tls"]["key_file"]
                == projection.value["api_tls"]["private_key_file"]
            )
            assert [key for key in projection.credentials if key == "api-private-key"] == [
                "api-private-key"
            ]
        else:
            assert "gateway_tls" not in projection.value
            assert "api-private-key" not in projection.credentials
        assert raw["gateway_tls"]["key_file"] == raw["api_tls"]["private_key_file"]


def test_cli_fixed_origin_and_exec_binding_without_embedded_or_forwarded_credentials(tmp_path):
    _, raw = settings(tmp_path)
    token = tmp_path / "user.token"
    token.write_text("TEST-owner-token")
    token.chmod(0o600)
    ctx = SimpleNamespace(
        obj=dict(
            url="https://api.team.example:8443",
            ca_file=Path(raw["gateway_tls"]["ca_file"]),
            token_file=token,
        )
    )
    expected = options(
        ctx, "11111111-1111-4111-8111-111111111111", "22222222-2222-4222-8222-222222222222"
    )
    assert expected["server"].startswith("https://api.team.example:8443/kubernetes/")
    assert (
        base64.b64decode(expected["certificate_authority_data"])
        == Path(raw["gateway_tls"]["ca_file"]).read_bytes()
    )
    for extra in (
        {},
        {"tls-server-name": "another.example"},
        {"proxy-url": "http://outside.invalid"},
    ):
        info = dict(
            kind="ExecCredential",
            apiVersion="client.authentication.k8s.io/v1",
            spec=dict(
                interactive=False,
                cluster={
                    "server": expected["server"],
                    "certificate-authority-data": expected["certificate_authority_data"],
                    **extra,
                },
            ),
        )
        if extra:
            with pytest.raises(ValueError):
                validate_exec(json.dumps(info), expected)
        else:
            validate_exec(json.dumps(info), expected)
    ctx.obj["connect_address"] = "127.0.0.1"
    with pytest.raises(ValueError, match="client-go"):
        options(ctx, "11111111-1111-4111-8111-111111111111", "22222222-2222-4222-8222-222222222222")


def test_pilot_binding_concurrent_current_restart_and_tamper_fail_closed(tmp_path):
    config, raw = settings(tmp_path)
    loaded = load(config, "api")
    gateway = GatewayTLS.load(loaded["gateway_tls"], pilot_api_tls=loaded["api_tls"])
    with ThreadPoolExecutor(max_workers=8) as pool:
        assert list(pool.map(lambda _: gateway.current(), range(16))) == [None] * 16
    rebuilt = GatewayTLS.load(
        load(config, "api")["gateway_tls"], pilot_api_tls=load(config, "api")["api_tls"]
    )
    assert rebuilt == gateway
    Path(raw["gateway_tls"]["ca_file"]).write_text("changed")
    with pytest.raises(Problem) as error:
        gateway.current()
    assert error.value.code == "GatewayTLSChanged"


def test_pilot_gateway_keeps_existing_owner_scope_current_revoke_and_restart(h, c, o, g):
    values = {**g.values, "origin": "https://localhost:18443"}
    api = dict(
        listen_host="0.0.0.0",
        listen_port=18443,
        cert_file=values["cert_file"],
        key_file=values["key_file"],
        certificate_sha256=hashlib.sha256(Path(values["cert_file"]).read_bytes()).hexdigest(),
    )

    def app():
        return create_app(
            h.service,
            h.db.run,
            "TEST-pilot-gateway-at-least32-characters",
            cluster_signer=c.signer,
            cluster_reader=read_cluster_snapshot,
            reader_provider=c.p.provider,
            gateway_tls=GatewayTLS.load(values, pilot_api_tls=api),
        )

    with TestClient(app()) as client:
        view = client.get(g.path, headers=h.headers)
        assert view.status_code == 200
        descriptor = view.json()
        assert descriptor["server"].startswith(values["origin"] + "/kubernetes/")
        binding = {k: descriptor[k] for k in ("server", "certificate_authority_data")}
        assert (
            client.post(
                g.path + ":credential",
                headers={"Authorization": "Bearer " + h.operator},
                json=binding,
            ).status_code
            == 403
        )
        assert (
            client.post(
                g.path + ":credential",
                headers=h.headers,
                json={**binding, "server": "https://another.example:18443"},
            ).status_code
            == 403
        )
        issued = client.post(g.path + ":credential", headers=h.headers, json=binding)
        assert issued.status_code == 200
        headers = {"Authorization": "Bearer " + issued.json()["token"]}
        assert client.get(g.base + "/api", headers=headers).status_code == 200
    with TestClient(app()) as client:
        assert client.get(g.base + "/api", headers=headers).status_code == 200
        change(h, c.lease, "revoke")
        assert client.get(g.base + "/api", headers=headers).status_code == 403
        assert (
            client.post(g.path + ":credential", headers=h.headers, json=binding).status_code == 403
        )
