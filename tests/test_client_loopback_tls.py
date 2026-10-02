"""Native local TLS and official CLI; no pilot credentials or cluster acceptance."""

import hashlib
import json
import os
import ssl
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
import typer
from cli_tls_helpers import tls_files
from gpu_platform_client.client import Client
from test_cli_tls import IDENTITY, ROOT, TOKEN, cli, endpoint

HOST = "gpu-platform-api.fixture.test"


def routed_cli(server, files, *command, **options):
    args = [
        sys.executable,
        "-m",
        "gpu_platform_cli.main",
        "--url",
        server.url.replace("127.0.0.1", HOST),
        "--token-file",
        str(server.token_file),
        "--ca-file",
        files["ca_file"],
        "--ca-sha256",
        hashlib.sha256(Path(files["ca_file"]).read_bytes()).hexdigest(),
        "--connect-address",
        "127.0.0.1",
    ]
    for key, value in options.items():
        args[args.index("--" + key.replace("_", "-")) + 1] = str(value)
    env = dict(os.environ)
    env.update(
        GPU_PLATFORM_CREDENTIAL_CONTEXT="",
        HTTPS_PROXY="http://127.0.0.1:1",
        ALL_PROXY="http://127.0.0.1:1",
    )
    result = subprocess.run(
        [*args, *command], cwd=ROOT, capture_output=True, text=True, timeout=15, env=env
    )
    assert TOKEN not in result.stdout + result.stderr
    assert "PRIVATE KEY" not in result.stdout + result.stderr
    return result


def test_official_cli_loopback_preserves_origin_host_and_certificate_name(tmp_path):
    files = tls_files(tmp_path / "new", hostname=HOST, loopback_ip=False)
    with endpoint(tmp_path, files) as server:
        result = routed_cli(server, files, "whoami")
        assert result.returncode == 0, result.stderr
        assert json.loads(result.stdout) == IDENTITY
        assert server.calls == [
            ("/api/v1/me", "Bearer " + TOKEN, server.url.replace("127.0.0.1", HOST)[8:])
        ]
        assert server.sni == [HOST]


def test_existing_cli_loopback_ip_url_cannot_validate_service_dns_certificate(tmp_path):
    files = tls_files(tmp_path / "new", hostname=HOST, loopback_ip=False)
    with endpoint(tmp_path, files) as server:
        assert cli(server, files["ca_file"]).returncode == 5
        assert server.calls == []


@pytest.mark.parametrize("status", [301, 302, 303, 307, 308])
def test_loopback_mutation_redirect_never_retries_or_changes_key(tmp_path, status):
    files = tls_files(tmp_path / "new", hostname=HOST, loopback_ip=False)
    with endpoint(tmp_path, files, redirect=status) as server:
        for attempt in range(2):
            result = routed_cli(
                server,
                files,
                "observation",
                "archive",
                "change",
                "11111111-1111-4111-8111-111111111111",
                "1",
                "intent",
                "--reason",
                "bounded fixture",
                "--key",
                "persisted-intent-key",
            )
            assert result.returncode == 5
            assert not result.stdout
            assert len(server.posts) == attempt + 1
        assert server.calls == []
        assert {call[2] for call in server.posts} == {"persisted-intent-key"}


@pytest.mark.parametrize("fault", ["hash", "wrong-host", "foreign-ca", "public-token"])
def test_cli_loopback_failures_send_no_http_credentials(tmp_path, fault):
    files = tls_files(tmp_path / "new", hostname=HOST, loopback_ip=False)
    foreign = tls_files(tmp_path / "foreign")
    with endpoint(tmp_path, files) as server:
        options = {}
        if fault == "hash":
            options["ca_sha256"] = "0" * 64
        elif fault == "wrong-host":
            options["url"] = server.url.replace("127.0.0.1", "wrong.fixture.test")
        elif fault == "foreign-ca":
            options.update(
                ca_file=foreign["ca_file"],
                ca_sha256=hashlib.sha256(Path(foreign["ca_file"]).read_bytes()).hexdigest(),
            )
        else:
            server.token_file.chmod(0o644)
        result = routed_cli(server, files, "whoami", **options)
        assert result.returncode == (5 if fault in {"wrong-host", "foreign-ca"} else 2)
        assert not result.stdout and server.calls == []


def test_client_loopback_checks_scope_without_mutating_caller_request(tmp_path):
    from gpu_platform_client.loopback_tls import LoopbackTLSTransport, pinned_context

    files = tls_files(tmp_path / "new", hostname=HOST, loopback_ip=False)
    digest = hashlib.sha256(Path(files["ca_file"]).read_bytes()).hexdigest()
    with endpoint(tmp_path, files) as server:
        origin = server.url.replace("127.0.0.1", HOST)
        context = pinned_context(files["ca_file"], digest)
        with LoopbackTLSTransport(origin, "127.0.0.1", context) as transport:
            with Client(origin, TOKEN, transport=transport) as client:
                assert client.me() == IDENTITY
                for url in (server.url + "/api/v1/me", "https://foreign.invalid/api/v1/me"):
                    with pytest.raises(ValueError, match="FixedTLSOriginRequired"):
                        client.request("GET", url)
                with pytest.raises(ValueError, match="FixedTLSOriginRequired"):
                    client.request("GET", "/api/v1/me", headers={"Host": "foreign.invalid"})
                with pytest.raises(ValueError, match="FixedTLSOriginRequired"):
                    client.request(
                        "GET", "/api/v1/me", extensions={"sni_hostname": "foreign.invalid"}
                    )
        assert len(server.calls) == 1


@pytest.mark.parametrize(
    "origin,address",
    [
        ("http://api.fixture.test", "127.0.0.1"),
        ("https://u:p@api.fixture.test", "127.0.0.1"),
        ("https://api.fixture.test/path", "127.0.0.1"),
        ("https://api.fixture.test?q=a", "127.0.0.1"),
        ("https://api.fixture.test#frag", "127.0.0.1"),
        ("https://api.fixture.test:0", "127.0.0.1"),
        ("https://api.fixture.test:bad", "127.0.0.1"),
        ("https://api.fixture.test", "10.1.92.1"),
        ("https://api.fixture.test", "localhost"),
        ("https://api.fixture.test", "::ffff:127.0.0.1"),
    ],
)
def test_loopback_rejects_unsafe_origin_or_non_literal_loopback(origin, address):
    from gpu_platform_client.loopback_tls import LoopbackTLSTransport

    with pytest.raises(ValueError):
        LoopbackTLSTransport(origin, address, ssl.create_default_context())


@pytest.mark.parametrize("fault", ["hash", "symlink", "hardlink", "large", "invalid-pem"])
def test_pinned_ca_is_bounded_exact_regular_single_link(tmp_path, fault):
    from gpu_platform_client.loopback_tls import pinned_context

    files = tls_files(tmp_path / "new")
    ca = Path(files["ca_file"])
    if fault == "symlink":
        link = tmp_path / "link.pem"
        link.symlink_to(ca)
        ca = link
    elif fault == "hardlink":
        os.link(ca, tmp_path / "linked.pem")
    elif fault == "large":
        ca.write_bytes(b"x" * (1024 * 1024 + 1))
    elif fault == "invalid-pem":
        ca.write_bytes(b"not a certificate")
    digest = "0" * 64 if fault == "hash" else hashlib.sha256(ca.read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="PinnedTLSCAInvalid"):
        pinned_context(ca, digest)


def test_transport_requires_verifying_tls_context():
    from gpu_platform_client.loopback_tls import LoopbackTLSTransport

    insecure = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    insecure.check_hostname = False
    insecure.verify_mode = ssl.CERT_NONE
    with pytest.raises(ValueError, match="VerifiedTLSContextRequired"):
        LoopbackTLSTransport("https://api.fixture.test", "127.0.0.1", insecure)


def test_transport_keeps_original_request_url_and_extensions(tmp_path):
    from gpu_platform_client.loopback_tls import LoopbackTLSTransport, pinned_context

    files = tls_files(tmp_path / "new", hostname=HOST, loopback_ip=False)
    digest = hashlib.sha256(Path(files["ca_file"]).read_bytes()).hexdigest()
    with endpoint(tmp_path, files) as server:
        origin = server.url.replace("127.0.0.1", HOST)
        with LoopbackTLSTransport(
            origin, "127.0.0.1", pinned_context(files["ca_file"], digest)
        ) as transport:
            request = httpx.Request(
                "GET", origin + "/api/v1/me", headers={"Authorization": "Bearer " + TOKEN}
            )
            response = transport.handle_request(request)
            response.read()
            response.close()
            assert str(request.url) == origin + "/api/v1/me"
            assert request.extensions == {}


def test_loopback_lost_mutation_response_requires_explicit_same_key_retry(tmp_path):
    files = tls_files(tmp_path / "new", hostname=HOST, loopback_ip=False)
    command = (
        "observation",
        "archive",
        "change",
        "11111111-1111-4111-8111-111111111111",
        "1",
        "verify",
        "--reason",
        "bounded fixture",
        "--key",
        "immutable-verify-key",
    )
    with endpoint(tmp_path, files, lose_post=True) as server:
        first = routed_cli(server, files, *command)
        assert first.returncode == 5 and not first.stdout
        assert len(server.posts) == 1
        second = routed_cli(server, files, *command)
        assert second.returncode == 0
        assert server.posts[0] == server.posts[1]
        assert len(server.posts) == 2 and not server.calls


@pytest.mark.parametrize("fault", ["no-ca", "no-pin", "pin-without-ca", "http", "non-loopback"])
def test_official_cli_rejects_incomplete_or_unsafe_tunnel_options_before_network(tmp_path, fault):
    files = tls_files(tmp_path / "new", hostname=HOST, loopback_ip=False)
    token = tmp_path / "token"
    token.write_text(TOKEN)
    token.chmod(0o600)
    args = [
        sys.executable,
        "-m",
        "gpu_platform_cli.main",
        "--url",
        "https://api.invalid",
        "--token-file",
        str(token),
    ]
    if fault != "no-ca" and fault != "pin-without-ca":
        args += ["--ca-file", files["ca_file"]]
    if fault != "no-pin":
        args += ["--ca-sha256", hashlib.sha256(Path(files["ca_file"]).read_bytes()).hexdigest()]
    if fault != "pin-without-ca":
        args += ["--connect-address", "10.1.92.1" if fault == "non-loopback" else "127.0.0.1"]
    if fault == "http":
        args[args.index("--url") + 1] = "http://127.0.0.1:1"
    env = dict(os.environ, GPU_PLATFORM_CREDENTIAL_CONTEXT="")
    result = subprocess.run(
        [*args, "whoami"], cwd=ROOT, capture_output=True, text=True, timeout=15, env=env
    )
    assert result.returncode == 2 and not result.stdout
    assert TOKEN not in result.stderr


def test_official_cli_new_process_rereads_ca_bytes_and_rejects_stale_pin(tmp_path):
    files = tls_files(tmp_path / "new", hostname=HOST, loopback_ip=False)
    old = tls_files(tmp_path / "old", hostname=HOST, loopback_ip=False)
    ca = tmp_path / "client-ca.pem"
    ca.write_bytes(Path(old["ca_file"]).read_bytes())
    old_hash = hashlib.sha256(ca.read_bytes()).hexdigest()
    selected = {**files, "ca_file": str(ca)}
    with endpoint(tmp_path, files) as server:
        assert routed_cli(server, selected, "whoami").returncode == 5
        assert not server.calls
        replacement = tmp_path / "replacement.pem"
        replacement.write_bytes(Path(files["ca_file"]).read_bytes())
        replacement.replace(ca)
        assert routed_cli(server, selected, "whoami", ca_sha256=old_hash).returncode == 2
        assert not server.calls
        assert routed_cli(server, selected, "whoami").returncode == 0
        assert len(server.calls) == 1


def test_pinned_ca_in_place_change_while_reading_is_rejected(tmp_path, monkeypatch):
    from gpu_platform_client.loopback_tls import pinned_context

    files = tls_files(tmp_path / "new")
    ca = Path(files["ca_file"])
    before = ca.read_bytes()
    read = os.read

    def racing_read(fd, size):
        raw = read(fd, size)
        ca.write_bytes(before + b"\n")
        return raw

    monkeypatch.setattr(os, "read", racing_read)
    with pytest.raises(ValueError, match="PinnedTLSCAInvalid"):
        pinned_context(ca, hashlib.sha256(before).hexdigest())


def test_connection_refuses_unsafe_tunnel_before_credential_refresh(tmp_path, monkeypatch):
    from gpu_platform_cli import main

    files = tls_files(tmp_path / "new")
    ctx = SimpleNamespace(
        obj={
            "url": "https://api.fixture.test",
            "ca_file": files["ca_file"],
            "ca_sha256": hashlib.sha256(Path(files["ca_file"]).read_bytes()).hexdigest(),
            "connect_address": "10.1.92.1",
            "credential_context": tmp_path / "context",
        }
    )

    def forbidden_refresh(_path):
        pytest.fail("unsafe transport must be refused before any credential refresh")

    monkeypatch.setattr(main, "CredentialManager", forbidden_refresh)
    with pytest.raises(typer.Exit) as error:
        with main.connection(ctx):
            pytest.fail("unsafe tunnel accepted")
    assert error.value.exit_code == 2


def test_connection_closes_transport_when_private_token_is_unavailable(tmp_path, monkeypatch):
    from gpu_platform_cli import main
    from gpu_platform_client.loopback_tls import LoopbackTLSTransport, pinned_context

    files = tls_files(tmp_path / "new")
    digest = hashlib.sha256(Path(files["ca_file"]).read_bytes()).hexdigest()
    transport = LoopbackTLSTransport(
        "https://api.fixture.test", "127.0.0.1", pinned_context(files["ca_file"], digest)
    )
    closed = []
    close = transport.close

    def tracked_close():
        closed.append(True)
        close()

    monkeypatch.setattr(transport, "close", tracked_close)
    monkeypatch.setattr(main, "LoopbackTLSTransport", lambda *_args: transport)
    ctx = SimpleNamespace(
        obj={
            "url": "https://api.fixture.test",
            "ca_file": files["ca_file"],
            "ca_sha256": digest,
            "connect_address": "127.0.0.1",
            "token_file": tmp_path / "missing.token",
        }
    )
    with pytest.raises(typer.Exit) as error:
        with main.connection(ctx):
            pytest.fail("missing token accepted")
    assert error.value.exit_code == 2 and closed == [True]
