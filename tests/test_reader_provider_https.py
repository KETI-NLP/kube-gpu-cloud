"""Actual local TLS sockets; no execution cluster or administrator credential."""

import copy
import hashlib
import json
import ssl
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform.adapters import object_provider as module
from gpu_platform.adapters.object_provider import (
    KubernetesObjectProvider,
    ProviderConfig,
    permissions,
)
from gpu_platform.domain.models import Problem


@pytest.fixture
def tls(tmp_path):
    ca, key, token = [tmp_path / n for n in ("ca.pem", "key.pem", "reader.token")]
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
            str(ca),
        ],
        capture_output=True,
        check=True,
        timeout=15,
    )
    token.write_text("fixture-dedicated-reader-secret")
    token.chmod(0o600)
    values = {
        k: str(uuid4())
        for k in (
            "id",
            "epoch",
            "agent_id",
            "source_id",
            "cluster_uid",
            "namespace_uid",
            "service_account_uid",
        )
    }
    values.update(
        namespace="gpu-platform-dev-p-reader-test",
        ca_file=str(ca),
        token_file=str(token),
        ca_sha256=hashlib.sha256(ca.read_bytes()).hexdigest(),
    )
    state = SimpleNamespace(fault=None, calls=[], values=values, token=token)

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def handle(self):
            try:
                super().handle()
            except (ConnectionResetError, BrokenPipeError, ssl.SSLError):
                pass

        def log_message(self, *args):
            pass

        def handle_request(self):
            state.calls.append((self.command, self.path, self.headers.get("Authorization")))
            assert self.headers.get("Authorization") == "Bearer fixture-dedicated-reader-secret"
            body = json.loads(
                self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}"
            )
            if state.fault == "delay-each":
                time.sleep(0.15)
            if "/log?" in self.path and hasattr(state, "log_raw"):
                state.log_accept = self.headers.get("Accept")
                # Kubernetes negotiates an API serializer before serving plaintext logs.
                if state.log_accept == "text/plain":
                    self.send_response(406)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                self.send_response(getattr(state, "log_status", 200))
                self.send_header("Content-Type", getattr(state, "log_type", "text/plain"))
                self.send_header("Content-Encoding", getattr(state, "log_encoding", "identity"))
                self.send_header("Content-Length", str(len(state.log_raw)))
                self.end_headers()
                self.wfile.write(state.log_raw)
                return
            if "watch=true" in self.path and hasattr(state, "watch_raw"):
                self.send_response(getattr(state, "watch_status", 200))
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Encoding", getattr(state, "watch_encoding", "identity"))
                self.send_header("Content-Length", str(len(state.watch_raw)))
                self.end_headers()
                self.wfile.write(state.watch_raw)
                return
            ns = values["namespace"]
            data = {"items": [], "metadata": {}}
            if self.path == module.SSR:
                data = {
                    "status": {
                        "userInfo": {
                            "username": f"system:serviceaccount:{ns}:"
                            + {
                                "restricted-watch-v2": "access-watcher",
                                "restricted-log-v1": "access-logger",
                            }.get(values.get("contract"), "access-reader"),
                            "uid": values["service_account_uid"],
                            "groups": [
                                "system:authenticated",
                                "system:serviceaccounts",
                                f"system:serviceaccounts:{ns}",
                            ],
                        }
                    }
                }
                if state.fault == "identity":
                    data["status"]["userInfo"]["username"] = "system:admin"
                if state.fault == "sa-uid":
                    data["status"]["userInfo"]["uid"] = str(uuid4())
                if state.fault == "group":
                    data["status"]["userInfo"]["groups"].append("system:masters")
            elif self.path == module.SSAR:
                attrs = body["spec"]["resourceAttributes"]
                allowed = dict(
                    (json.dumps(a, sort_keys=True), v)
                    for a, v in permissions(ns, values.get("contract", "restricted-reader-v1"))
                )[json.dumps(attrs, sort_keys=True)]
                data = {"status": {"allowed": allowed}}
                if state.fault == "log-allowed" and attrs.get("subresource") == "log":
                    data["status"]["allowed"] = True
                if state.fault == "watch-missing" and attrs.get("verb") == "watch":
                    data["status"]["allowed"] = False
                if state.fault == "overprivileged":
                    data["status"]["allowed"] = True
                if state.fault == "missing-permission":
                    data["status"]["allowed"] = False
                if state.fault == "evaluation":
                    data["status"]["evaluationError"] = "sensitive upstream details"
                if state.fault == "boolean":
                    data["status"]["allowed"] = "true"
            elif getattr(state, "snapshot_all", None):
                data = state.snapshot_all(self.path)
            elif self.path.endswith("/kube-system"):
                data = {"metadata": {"uid": values["cluster_uid"]}}
                if state.fault == "scope":
                    data["metadata"]["uid"] = str(uuid4())
            elif self.path.endswith("/" + ns):
                data = {"metadata": {"uid": values["namespace_uid"]}}
            elif getattr(state, "snapshot", None):
                data = state.snapshot(self.path)
            if state.fault == "redirect":
                self.send_response(302)
                self.send_header("Location", "https://outside.invalid/leak")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            if state.fault == "denied":
                self.send_response(403)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            raw = json.dumps(data).encode()
            if state.fault == "invalid-json":
                raw = b"private-not-json"
            if state.fault == "array":
                raw = b"[]"
            if state.fault == "large":
                raw = json.dumps({"payload": "x" * (module.MAX_BYTES + 1)}).encode()
            self.send_response(200)
            self.send_header(
                "Content-Type", "text/html" if state.fault == "html" else "application/json"
            )
            if state.fault == "gzip":
                self.send_header("Content-Encoding", "gzip")
            if state.fault == "slow-header":
                self.wfile.flush()
                time.sleep(1)
            if state.fault in ("slow-body", "chunked-large"):
                self.send_header("Transfer-Encoding", "chunked")
                self.end_headers()
                for _ in range(100 if state.fault == "slow-body" else 40):
                    chunk = b"x" if state.fault == "slow-body" else b"x" * 65536
                    self.wfile.write(f"{len(chunk):x}\r\n".encode() + chunk + b"\r\n")
                    self.wfile.flush()
                    if state.fault == "slow-body":
                        time.sleep(0.05)
                self.wfile.write(b"0\r\n\r\n")
                return
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def request(self):
            try:
                self.handle_request()
            except (OSError, ssl.SSLError):
                pass

        do_GET = do_POST = request

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(ca, key)
    server.socket = ctx.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=lambda: server.serve_forever(poll_interval=0.02), daemon=True)
    thread.start()
    values["server"] = f"https://127.0.0.1:{server.server_port}"
    state.provider = KubernetesObjectProvider(ProviderConfig.load(values))
    try:
        yield state
    finally:
        server.shutdown()
        server.server_close()
        thread.join(3)


def test_real_tls_explicit_identity_scoped_permissions_no_ambient_proxy(tls, monkeypatch):
    monkeypatch.setenv("HTTPS_PROXY", "http://unreachable.invalid:1")
    monkeypatch.setenv("SSL_CERT_FILE", "/missing")
    proof = tls.provider.verify()
    assert proof["permission_checks"] == 19 and not proof["actual_negative_requests"]
    assert len(tls.calls) == 22
    path = f"/api/v1/namespaces/{tls.values['namespace']}/pods?limit=1000"
    assert tls.provider.get(path)["items"] == []
    assert "fixture-dedicated-reader-secret" not in repr(tls.provider) + json.dumps(
        tls.provider.descriptor()
    )


@pytest.mark.parametrize(
    "fault",
    [
        "identity",
        "sa-uid",
        "group",
        "scope",
        "overprivileged",
        "missing-permission",
        "evaluation",
        "boolean",
    ],
)
def test_preflight_rejects_wrong_identity_scope_or_permissions(tls, fault):
    tls.fault = fault
    with pytest.raises(Problem) as e:
        tls.provider.verify()
    assert e.value.status == 503
    assert "sensitive" not in str(e.value)


@pytest.mark.parametrize(
    "fault",
    [
        "redirect",
        "denied",
        "html",
        "gzip",
        "invalid-json",
        "array",
        "large",
        "chunked-large",
        "slow-header",
        "slow-body",
    ],
)
def test_transport_rejects_unbounded_or_wrong_response(tls, monkeypatch, fault):
    tls.fault = fault
    monkeypatch.setattr(module, "REQUEST_SECONDS", 0.25 if fault.startswith("slow") else 5)
    started = time.monotonic()
    with pytest.raises(Problem, match="ProviderUpstreamUnavailable"):
        tls.provider.get("/api/v1/namespaces/kube-system")
    assert time.monotonic() - started < 3
    assert len(tls.calls) == 1


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/secrets",
        "https://other.invalid",
        "/api/v1/namespaces/kube-system?watch=true",
        "/api/v1/namespaces/../pods",
        module.SSAR,
    ],
)
def test_read_port_refuses_arbitrary_paths_before_network(tls, path):
    with pytest.raises(Problem, match="UnsupportedProviderPath"):
        tls.provider.get(path)
    assert not tls.calls


@pytest.mark.parametrize("fault", ["mode", "symlink", "changed", "missing", "newline", "ca"])
def test_file_and_rotation_boundaries(tls, fault):
    if fault == "mode":
        tls.token.chmod(0o644)
    elif fault == "symlink":
        other = tls.token.with_suffix(".other")
        tls.token.rename(other)
        tls.token.symlink_to(other)
    elif fault == "missing":
        tls.token.unlink()
    elif fault == "ca":
        from pathlib import Path

        Path(tls.values["ca_file"]).write_text("changed")
    else:
        tls.token.write_text("changed" if fault == "changed" else "secret\nInjected: bad")
    with pytest.raises(Problem, match="ProviderConfigurationChanged"):
        tls.provider.get("/api/v1/namespaces/kube-system")
    assert not tls.calls


@pytest.mark.parametrize(
    "server",
    [
        "http://127.0.0.1",
        "https://user:secret@127.0.0.1",
        "https://127.0.0.1/",
        "https://127.0.0.1?x=1",
        "https://127.0.0.1#x",
        "https://localhost",
        "https://127.0.0.1:0",
    ],
)
def test_endpoint_configuration_is_literal_pinned_origin(tls, server):
    with pytest.raises(ValueError):
        ProviderConfig.load({**tls.values, "server": server})


def test_tls_verification_not_disabled(tls):
    provider = copy.copy(tls.provider)
    provider._context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    with pytest.raises(Problem, match="ProviderUpstreamUnavailable"):
        provider.get("/api/v1/namespaces/kube-system")
    assert not tls.calls


def test_verification_has_aggregate_deadline(tls, monkeypatch):
    monkeypatch.setattr(module, "VERIFY_SECONDS", 0.25)
    tls.fault = "delay-each"
    start = time.monotonic()
    with pytest.raises(Problem, match="ProviderVerificationFailed"):
        tls.provider.verify()
    assert time.monotonic() - start < 1
    assert len(tls.calls) < 22


@pytest.mark.parametrize(
    "method,path,body",
    [
        ("DELETE", "/api/v1/namespaces/kube-system", None),
        ("POST", module.SSR, {"user": "admin"}),
        (
            "POST",
            module.SSAR,
            {
                "apiVersion": "authorization.k8s.io/v1",
                "kind": "SelfSubjectAccessReview",
                "spec": {"resourceAttributes": {"resource": "secrets", "verb": "delete"}},
            },
        ),
    ],
)
def test_transport_boundary_rejects_arbitrary_method_and_review_body(tls, method, path, body):
    import asyncio

    with pytest.raises(Problem, match="UnsupportedProviderPath"):
        asyncio.run(tls.provider.exchange(method, path, body))
    assert tls.calls == []
