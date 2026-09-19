"""Three independent loopback TLS origins; disposable credentials/keys, no actual GPU observer."""

import asyncio
import copy
import hashlib
import json
import ssl
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace

import pytest
from gpu_platform.adapters.object_provider import SSAR, SSR
from gpu_platform.adapters.serving_provider import OBSERVER_PATH, ServingWitnessProvider
from gpu_platform.adapters.serving_reader_policy import ACCOUNT, permissions, rbac
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_invocations import validate_witness
from gpu_platform.domain.serving_provider import ServingProviderConfiguration
from gpu_platform_evidence import canonical, digest
from test_serving_catalog import write_private
from test_serving_invocations import answer
from test_serving_witness import graph_material, uid, witness_material


@pytest.fixture
def network(tmp_path):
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
            "subjectAltName=IP:127.0.0.1",
            "-keyout",
            str(key),
            "-out",
            str(ca),
        ],
        capture_output=True,
        check=True,
        timeout=15,
    )
    state = SimpleNamespace(
        calls=[], faults={}, endpoints={}, handlers={}, after=lambda role, path: None
    )
    servers = []
    for role in ("reader", "observer", "engine"):
        token = tmp_path / (role + ".token")
        write_private(token, ("fixture-" + role + "-dedicated-secret").encode())

        def handler_class(role, credential):
            class Handler(BaseHTTPRequestHandler):
                protocol_version = "HTTP/1.0"

                def log_message(self, *args):
                    pass

                def request(self):
                    try:
                        auth = self.headers.get("Authorization")
                        state.calls.append((role, self.command, self.path, auth))
                        if auth != "Bearer " + credential:
                            self.send_response(401)
                            self.end_headers()
                            return
                        raw = self.rfile.read(int(self.headers.get("Content-Length", "0")))
                        body = json.loads(raw or b"null")
                        fault = state.faults.get(role)
                        if fault == "slow-header":
                            time.sleep(2.5)
                        value = state.handlers[role](self.command, self.path, body)
                        state.after(role, self.path)
                        if fault in {"redirect", "denied"}:
                            self.send_response(302 if fault == "redirect" else 403)
                            self.send_header("Location", "https://outside.invalid/leak")
                            self.end_headers()
                            return
                        encoded = canonical(value)
                        if fault == "duplicate-json":
                            encoded = b'{"private":1,"private":2}'
                        if fault == "invalid-json":
                            encoded = b"private-invalid-body"
                        if fault == "array":
                            encoded = b"[]"
                        if fault == "large":
                            encoded = b"x" * (2**20 + 1)
                        self.send_response(200)
                        self.send_header(
                            "Content-Type", "text/html" if fault == "html" else "application/json"
                        )
                        if fault == "gzip":
                            self.send_header("Content-Encoding", "gzip")
                        if fault != "trickle":
                            self.send_header("Content-Length", str(len(encoded)))
                        self.end_headers()
                        if fault == "trickle":
                            for _ in range(30):
                                self.wfile.write(b" ")
                                self.wfile.flush()
                                time.sleep(0.1)
                        else:
                            self.wfile.write(encoded)
                    except (OSError, ssl.SSLError):
                        pass

                do_GET = do_POST = do_DELETE = request

            return Handler

        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(ca, key)

        class TLSHTTPServer(ThreadingHTTPServer):
            # Cancelled parallel clients can leave an unfinished TLS handshake in accept().
            def get_request(self):
                raw, address = super().get_request()
                raw.settimeout(2)
                try:
                    return self.tls_context.wrap_socket(raw, server_side=True), address
                except Exception:
                    raw.close()
                    raise

        server = TLSHTTPServer(("127.0.0.1", 0), handler_class(role, token.read_text()))
        server.daemon_threads = True
        server.tls_context = context
        thread = threading.Thread(
            target=lambda server=server: server.serve_forever(poll_interval=0.02), daemon=True
        )
        thread.start()
        servers.append((server, thread))
        state.endpoints[role] = {
            "server": f"https://127.0.0.1:{server.server_port}",
            "ca_file": str(ca),
            "ca_sha256": hashlib.sha256(ca.read_bytes()).hexdigest(),
            "token_file": str(token),
            "credential_sha256": hashlib.sha256(token.read_bytes()).hexdigest(),
        }
    try:
        yield state
    finally:
        for server, thread in servers:
            server.shutdown()
            server.server_close()
            thread.join(3)


def provider_material(tmp_path, network, group=None, configuration=None):
    if group is None:
        group = graph_material().group
        group["binding"]["namespace"] = "gp-serving-provider-fixture"
    f = graph_material(group, configuration)
    if configuration is None:
        for key in ("server", "ca_sha256", "credential_sha256"):
            f.c[key] = network.endpoints["engine"][key]
    f = witness_material(tmp_path, f)
    b = group["binding"]
    config = {
        "contract": "serving-witness-provider-v1",
        "profile_id": f.c["profile_id"],
        "configuration_sha256": digest(f.c),
        "group_id": str(group["id"]),
        "lws_uid": str(group["lws_uid"]),
        "cluster_uid": b["cluster_uid"],
        "namespace": b["namespace"],
        "namespace_uid": b["namespace_uid"],
        "scope_id": b["scope_id"],
        "nodes": [{"name": n["node_name"], "uid": n["node_uid"]} for n in b["ranks"]],
        "service_account_uid": uid(),
        "authority_file": str(f.path),
        "reader": network.endpoints["reader"],
        "observer": network.endpoints["observer"],
    }
    f.provider_config = config
    f.provider_path = tmp_path / "provider.json"
    write_private(f.provider_path, canonical(config))
    f.permission_fault = None
    f.identity_fault = None
    f.observer_after = lambda: None
    c = ServingProviderConfiguration.model_validate(config)

    def reader(method, path, body):
        if path == SSR:
            user = {
                "username": f"system:serviceaccount:{c.namespace}:{ACCOUNT}",
                "uid": str(c.service_account_uid),
                "groups": [
                    "system:authenticated",
                    "system:serviceaccounts",
                    "system:serviceaccounts:" + c.namespace,
                ],
            }
            if f.identity_fault == "name":
                user["username"] = "system:admin"
            if f.identity_fault == "uid":
                user["uid"] = uid()
            if f.identity_fault == "groups":
                user["groups"].append("system:masters")
            return {"status": {"userInfo": user}}
        if path == SSAR:
            attrs = body["spec"]["resourceAttributes"]
            allowed = dict((canonical(a), v) for a, v in permissions(c))[canonical(attrs)]
            status = {"allowed": allowed}
            if f.permission_fault == "missing" and allowed:
                status["allowed"] = False
            if f.permission_fault == "excess" and not allowed:
                status["allowed"] = True
            if f.permission_fault == "boolean":
                status["allowed"] = "true" if allowed else "false"
            if f.permission_fault == "evaluation":
                status["evaluationError"] = "private-provider-error"
            if f.permission_fault == "denied" and allowed:
                status["denied"] = True
            return {"status": status}
        return copy.deepcopy(f.objects[path])

    def observer(method, path, body):
        assert method == "POST" and path == OBSERVER_PATH
        result = f.attest(body)
        f.observer_after()
        return result

    network.handlers.update(
        reader=reader, observer=observer, engine=lambda method, path, body: answer()
    )
    f.provider = ServingWitnessProvider(f.provider_path)
    return f


@pytest.fixture
def configured(tmp_path, network):
    f = provider_material(tmp_path, network)
    try:
        yield f
    finally:
        f.provider.close()


def test_separate_tls_origins_permission_reviews_and_signed_measurement(
    configured, network, monkeypatch
):
    f = configured
    monkeypatch.setenv("HTTPS_PROXY", "http://outside.invalid:1")
    monkeypatch.setenv("SSL_CERT_FILE", "/missing")
    proof = f.provider(f.c, f.group)
    assert validate_witness(proof, f.group, datetime.now(UTC)) == proof
    assert sum(path == SSR for _, _, path, _ in network.calls) == 2
    assert sum(path == SSAR for _, _, path, _ in network.calls) == 2 * len(
        permissions(f.provider.config)
    )
    assert sum(role == "observer" for role, *_ in network.calls) == 1
    assert not any(role == "engine" for role, *_ in network.calls)
    assert all(
        auth == "Bearer fixture-" + role + "-dedicated-secret" for role, _, _, auth in network.calls
    )


@pytest.mark.parametrize("fault", ["missing", "excess", "boolean", "evaluation", "denied"])
def test_permissions_are_verified_not_inferred_from_successful_reads(configured, network, fault):
    f = configured
    f.permission_fault = fault
    with pytest.raises(Problem):
        f.provider(f.c, f.group)
    assert not any(role == "observer" for role, *_ in network.calls)


@pytest.mark.parametrize("fault", ["name", "uid", "groups"])
def test_dedicated_service_account_identity_required(configured, network, fault):
    f = configured
    f.identity_fault = fault
    with pytest.raises(Problem):
        f.provider(f.c, f.group)
    assert len(network.calls) == 1


@pytest.mark.parametrize("role", ["reader", "observer"])
@pytest.mark.parametrize(
    "fault",
    [
        "redirect",
        "denied",
        "duplicate-json",
        "invalid-json",
        "array",
        "large",
        "html",
        "gzip",
        "slow-header",
        "trickle",
    ],
)
def test_tls_representation_origin_size_and_total_timeout(configured, network, role, fault):
    f = configured
    network.faults[role] = fault
    started = time.monotonic()
    with pytest.raises(Problem) as error:
        if role == "reader":
            f.provider.get("/api/v1/namespaces/kube-system")
        else:
            f.provider.attest(
                {
                    "contract": "serving-live-challenge-v1",
                    "nonce": "a" * 64,
                    "configuration_sha256": digest(f.c),
                    "graph_sha256": "b" * 64,
                }
            )
    assert time.monotonic() - started < 2.8
    assert "private-" not in str(error.value)
    assert len(network.calls) == 1


@pytest.mark.parametrize(
    "method,path,body",
    [
        ("GET", "/api/v1/secrets", None),
        ("DELETE", "/api/v1/namespaces/kube-system", None),
        ("GET", "/api/v1/namespaces/kube-system?watch=true", None),
        ("GET", "https://outside.invalid/", None),
        ("POST", SSR, {"extra": "private"}),
        ("POST", SSAR, {"spec": {"resourceAttributes": {"resource": "secrets"}}}),
    ],
)
def test_reader_rejects_unlisted_routes_before_io(configured, network, method, path, body):
    with pytest.raises(Problem):
        asyncio.run(configured.provider.reader.exchange(method, path, body))
    assert not network.calls


@pytest.mark.parametrize("target", ["config", "authority", "reader-token", "observer-token", "ca"])
def test_file_changes_latch_and_cannot_be_repaired_by_rollback(configured, network, target):
    from pathlib import Path

    f = configured
    path = {
        "config": f.provider_path,
        "authority": f.path,
        "reader-token": Path(network.endpoints["reader"]["token_file"]),
        "observer-token": Path(network.endpoints["observer"]["token_file"]),
        "ca": Path(network.endpoints["reader"]["ca_file"]),
    }[target]
    original = path.read_bytes()
    path.write_bytes(original + b" ")
    with pytest.raises(Problem):
        f.provider(f.c, f.group)
    path.write_bytes(original)
    with pytest.raises(Problem):
        f.provider(f.c, f.group)
    assert not network.calls


@pytest.mark.parametrize("fault", ["rbac", "sa", "model", "root", "scope"])
def test_change_during_observer_invalidates_result(configured, fault):
    f = configured
    if fault == "rbac":
        f.observer_after = lambda: setattr(f, "permission_fault", "missing")
    elif fault == "sa":
        f.observer_after = lambda: setattr(f, "identity_fault", "uid")
    elif fault == "model":
        f.mutate = lambda body: body["ranks"][0].update(model_sha256="0" * 64)
    elif fault == "root":
        f.observer_after = f.path.unlink
    elif fault == "scope":
        f.observer_after = lambda: f.objects["/api/v1/namespaces/" + f.provider.config.namespace][
            "metadata"
        ].update(uid=uid())
    with pytest.raises(Problem):
        f.provider(f.c, f.group)


@pytest.mark.parametrize(
    "field",
    [
        "profile_id",
        "configuration_sha256",
        "group_id",
        "lws_uid",
        "cluster_uid",
        "namespace_uid",
        "scope_id",
    ],
)
def test_fixed_provider_scope_checked_before_any_network(configured, network, field):
    f = configured
    f.provider_config[field] = "0" * 64 if field == "configuration_sha256" else uid()
    write_private(f.provider_path, canonical(f.provider_config))
    with pytest.raises((ValueError, Problem)):
        provider = ServingWitnessProvider(f.provider_path)
        try:
            provider(f.c, f.group)
        finally:
            provider.close()
    assert not network.calls


def test_offline_rbac_exact_resource_scope_and_no_credentials(configured):
    c = configured.provider.config
    plan = rbac(c)
    assert len(plan["items"]) == 5
    assert {v["kind"] for v in plan["items"]} == {
        "ServiceAccount",
        "Role",
        "RoleBinding",
        "ClusterRole",
        "ClusterRoleBinding",
    }
    rules = [r for item in plan["items"] for r in item.get("rules", [])]
    assert all(
        set(r["verbs"]) <= {"get", "list"} and "*" not in canonical(r).decode() for r in rules
    )
    assert next(r for r in rules if r["resources"] == ["nodes"])["resourceNames"] == [
        n.name for n in c.nodes
    ]
    assert "secret" not in canonical(plan).decode() and "token" not in canonical(plan).decode()


def test_operator_cli_offline_and_explicit_reader_probe(configured, network):
    f = configured
    argv = [sys.executable, "-m", "gpu_platform.entrypoints.serving_provider"]
    for command in ("schema", "rbac", "inspect"):
        result = subprocess.run(
            [*argv, command, "--config", str(f.provider_path)],
            capture_output=True,
            text=True,
            check=True,
        )
        assert isinstance(json.loads(result.stdout), dict)
    assert not network.calls
    result = subprocess.run(
        [*argv, "probe", "--config", str(f.provider_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    proof = json.loads(result.stdout)
    assert proof["runtime_measurement_verified"] is proof["launch_authority"] is False
    assert all(role == "reader" for role, *_ in network.calls)
    f.provider_path.write_text("private-secret-invalid-config")
    result = subprocess.run(
        [*argv, "inspect", "--config", str(f.provider_path)], capture_output=True, text=True
    )
    assert result.returncode == 1 and "private-secret" not in result.stdout + result.stderr


def test_concurrent_witness_requests_and_closed_provider(configured, network):
    f = configured
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: f.provider(f.c, f.group), range(2)))
    assert len(results) == len({p["body"]["nonce"] for p in f.proofs}) == 2
    f.provider.close()
    before = len(network.calls)
    with pytest.raises(Problem):
        f.provider(f.c, f.group)
    assert len(network.calls) == before


@pytest.mark.parametrize(
    "fault",
    [
        "http",
        "dns",
        "path",
        "implicit-port",
        "shared-origin",
        "shared-credential",
        "relative-file",
        "duplicate-node",
    ],
)
def test_configuration_rejects_ambient_routing_and_shared_identity(configured, fault):
    value = copy.deepcopy(configured.provider_config)
    if fault in {"http", "dns", "path", "implicit-port"}:
        value["reader"]["server"] = {
            "http": "http://127.0.0.1:443",
            "dns": "https://example.invalid:443",
            "path": "https://127.0.0.1:443/api",
            "implicit-port": "https://127.0.0.1",
        }[fault]
    elif fault == "shared-origin":
        value["observer"]["server"] = value["reader"]["server"]
    elif fault == "shared-credential":
        value["observer"]["credential_sha256"] = value["reader"]["credential_sha256"]
    elif fault == "relative-file":
        value["reader"]["token_file"] = "relative.token"
    elif fault == "duplicate-node":
        value["nodes"][1] = value["nodes"][0]
    with pytest.raises(ValueError):
        ServingProviderConfiguration.model_validate(value)


def test_observer_replay_and_unapproved_challenge_cannot_escape_binding(configured, network):
    f = configured
    f.provider(f.c, f.group)
    previous = f.proofs[0]
    network.handlers["observer"] = lambda *args: previous
    with pytest.raises(Problem):
        f.provider(f.c, f.group)
    calls = len(network.calls)
    with pytest.raises(Problem):
        f.provider.attest(
            {
                "contract": "serving-live-challenge-v1",
                "nonce": "a" * 64,
                "configuration_sha256": "0" * 64,
                "graph_sha256": "b" * 64,
            }
        )
    assert len(network.calls) == calls


@pytest.mark.parametrize("fault", ["unbound-node", "unbound-lws", "other-namespace"])
def test_overbroad_read_grants_are_detected(configured, network, fault):
    original = network.handlers["reader"]

    def extra(method, path, body):
        result = original(method, path, body)
        if path == SSAR:
            attrs = body["spec"]["resourceAttributes"]
            resource = {
                "unbound-node": "nodes",
                "unbound-lws": "leaderworkersets",
                "other-namespace": "namespaces",
            }[fault]
            if attrs["resource"] == resource and attrs["verb"] == "get":
                result["status"]["allowed"] = True
        return result

    network.handlers["reader"] = extra
    with pytest.raises(Problem):
        configured.provider(configured.c, configured.group)
