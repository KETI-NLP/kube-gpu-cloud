"""Local TLS upstream and new tmp DB; no actual cluster or GPU authority."""

import copy
import hashlib
import json
import secrets
import socket
import ssl
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID, uuid4

import httpx
import pytest
from cli_tls_helpers import tls_files
from fastapi.testclient import TestClient
from gpu_platform.adapters.cluster_reader import read_cluster_snapshot
from gpu_platform.adapters.cluster_signer import LocalClusterSigner
from gpu_platform.adapters.gateway_tls import GatewayTLS
from gpu_platform.adapters.object_provider import SSAR, SSR, load_reader_provider
from gpu_platform.adapters.serving_access_provider import ACCOUNT, CONTRACT, GROUP, permissions
from gpu_platform.application.cluster_sessions import ClusterSessionService
from gpu_platform.application.reader_providers import ReaderProviderService
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_execution import group_name
from gpu_platform.entrypoints.restore_database_audit import _table_state
from gpu_platform.transport.api import create_app
from gpu_platform_client.client import Client
from test_inventory_control import headers
from test_quota_accounting import query
from test_serving_access_targets import approve, snapshot
from test_serving_access_targets import serving as serving
from test_user_serving_routes import route_case as route_case


@pytest.fixture
def upstream(serving, tmp_path):
    group = serving[0]
    files = tls_files(tmp_path / "tls")
    token = tmp_path / "reader.token"
    token.write_text("test-serving-reader-private")
    token.chmod(0o600)
    values = dict(
        contract=CONTRACT,
        id=str(uuid4()),
        epoch=str(uuid4()),
        project_id=str(group["project_id"]),
        serving_group_id=str(group["id"]),
        serving_lws_uid=str(group["lws_uid"]),
        **{k: group["binding"][k] for k in ("cluster_uid", "namespace", "namespace_uid")},
        service_account_uid=str(uuid4()),
        ca_file=files["ca_file"],
        token_file=str(token),
        ca_sha256=hashlib.sha256(Path(files["ca_file"]).read_bytes()).hexdigest(),
    )
    ns = values["namespace"]

    def obj(version, kind, name, uid=None, parent=None):
        meta = dict(name=name, uid=uid or str(uuid4()), resourceVersion="1")
        if kind != "Namespace":
            meta["namespace"] = ns
        if parent:
            meta["labels"] = {"leaderworkerset.sigs.k8s.io/name": group_name(group["id"])}
            meta["ownerReferences"] = [
                dict(
                    apiVersion=parent["apiVersion"],
                    kind=parent["kind"],
                    name=parent["metadata"]["name"],
                    uid=parent["metadata"]["uid"],
                    controller=True,
                )
            ]
        return dict(
            apiVersion=version,
            kind=kind,
            metadata=meta,
            spec=dict(private="never-return-user-program"),
            status={},
        )

    lws = obj(GROUP + "/v1", "LeaderWorkerSet", group_name(group["id"]), values["serving_lws_uid"])
    sts = obj("apps/v1", "StatefulSet", "rank-set", parent=lws)
    pod = obj("v1", "Pod", "rank-0", parent=sts)
    pod["status"] = {
        "phase": "Pending",
        "containerStatuses": [{"private": "never-return-user-program"}],
    }
    unrelated = obj("v1", "Pod", "other-user")
    lws_path = f"/apis/{GROUP}/v1/namespaces/{ns}/leaderworkersets/{group_name(group['id'])}"
    sts_path = f"/apis/apps/v1/namespaces/{ns}/statefulsets?limit=128"
    pod_path = f"/api/v1/namespaces/{ns}/pods?limit=128"
    objects = {
        "/api/v1/namespaces/kube-system": obj(
            "v1", "Namespace", "kube-system", values["cluster_uid"]
        ),
        "/api/v1/namespaces/" + ns: obj("v1", "Namespace", ns, values["namespace_uid"]),
        lws_path: lws,
        sts_path: dict(apiVersion="apps/v1", kind="StatefulSetList", metadata={}, items=[sts]),
        pod_path: dict(apiVersion="v1", kind="PodList", metadata={}, items=[pod, unrelated]),
    }
    state = SimpleNamespace(
        values=values,
        files=files,
        token=token,
        calls=[],
        fault=None,
        objects=objects,
        lws=lws,
        sts=sts,
        pod=pod,
        unrelated=unrelated,
        lws_path=lws_path,
        sts_path=sts_path,
        pod_path=pod_path,
        hook=lambda method, path: None,
    )

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def reply(self):
            state.calls.append((self.command, self.path))
            assert self.headers.get("Authorization") == "Bearer test-serving-reader-private"
            state.hook(self.command, self.path)
            body = json.loads(
                self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}"
            )
            if self.path == SSR:
                data = dict(
                    status=dict(
                        userInfo=dict(
                            username=f"system:serviceaccount:{ns}:{ACCOUNT}",
                            uid=values["service_account_uid"],
                            groups=[
                                "system:authenticated",
                                "system:serviceaccounts",
                                "system:serviceaccounts:" + ns,
                            ],
                        )
                    )
                )
                if state.fault == "identity":
                    data["status"]["userInfo"]["username"] = "system:admin"
            elif self.path == SSAR:
                checks = permissions(state.provider.config.binding)
                allowed = next(v for a, v in checks if a == body["spec"]["resourceAttributes"])
                data = dict(
                    status=dict(allowed=True if state.fault == "overprivileged" else allowed)
                )
            else:
                data = copy.deepcopy(objects[self.path])
            raw = json.dumps(data).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        do_GET = reply
        do_POST = reply

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(files["cert_file"], files["key_file"])
    server.socket = context.wrap_socket(server.socket, server_side=True)
    values["server"] = f"https://127.0.0.1:{server.server_address[1]}"
    state.provider = load_reader_provider(values)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield state
    finally:
        server.shutdown()
        server.server_close()
        thread.join(5)
        assert not thread.is_alive()


def application(h, u, signer):
    gateway = GatewayTLS.load(dict(origin="https://127.0.0.1:18443", **u.files))
    return create_app(
        h.service,
        h.db.run,
        "serving-reader-test-secret-over32bytes",
        reader_provider=u.provider,
        cluster_signer=signer,
        cluster_reader=read_cluster_snapshot,
        gateway_tls=gateway,
    )


@pytest.fixture
def session(h, serving, upstream):
    u = upstream
    signer = LocalClusterSigner(uuid4(), uuid4(), secrets.token_bytes(32))
    lease = approve(h, serving[1])
    client = TestClient(application(h, u, signer))
    with client:
        for action, revision in (("verify", 0), ("activate", 2)):
            result = client.post(
                "/api/v1/reader-provider:" + action,
                json=dict(reason="test"),
                headers=headers(h, action, revision),
            )
            assert result.status_code == 200, result.text
            assert result.json()["state"] == ("Verified" if action == "verify" else "Active"), (
                result.text
            )
        result = client.post(
            "/api/v1/cluster-issuer:activate",
            json=dict(reason="issuer"),
            headers=headers(h, "issuer", 0),
        )
        assert result.status_code == 200, result.text
        base = f"/api/v1/cluster-access-leases/{lease['id']}"
        result = client.post(
            base + "/session:provision",
            json=dict(lease_revision=lease["revision"], reason="owner"),
            headers=headers(h, "session", 0, h.token),
        )
        assert result.status_code == 200 and result.json()["active"], result.text
        result = client.post(
            base + ":cluster-credential", json=dict(audience=signer.audience), headers=h.headers
        )
        assert result.status_code == 200, result.text
        credential = result.json()["token"]
        yield SimpleNamespace(
            u=u,
            client=client,
            signer=signer,
            lease=lease,
            credential=credential,
            headers=dict(Authorization="Bearer " + credential),
            path=f"/kubernetes/{lease['id']}/attempts/{serving[0]['attempt_id']}",
            manager=ClusterSessionService(h.db.uow, signer, u.provider),
        )


def test_TLS_verified_provider_existing_session_gateway_pending_and_restart(h, serving, session):
    s = session
    before = snapshot(h)
    assert len(permissions(s.u.provider.config.binding)) == 34
    assert s.u.provider.descriptor()["agent_id"] is s.u.provider.descriptor()["source_id"] is None
    for path, kind in (
        ("api", "APIVersions"),
        ("apis", "APIGroupList"),
        ("apis/apps", "APIGroup"),
        ("apis/apps/v1", "APIResourceList"),
        ("apis/leaderworkerset.x-k8s.io/v1", "APIResourceList"),
    ):
        result = s.client.get(s.path + "/" + path, headers=s.headers)
        assert result.status_code == 200 and result.json()["kind"] == kind, result.text
        assert "watch" not in result.text
    for prefix, resource, size in (
        ("api/v1", "pods", 1),
        ("apis/apps/v1", "statefulsets", 1),
        ("apis/" + GROUP + "/v1", "leaderworkersets", 1),
    ):
        path = s.path + f"/{prefix}/namespaces/{s.u.values['namespace']}/{resource}"
        result = s.client.get(path, headers=s.headers)
        assert result.status_code == 200 and len(result.json()["items"]) == size, result.text
        assert (
            "private" not in result.text
            and "spec" not in result.text
            and "other-user" not in result.text
        )
    rebuilt = ClusterSessionService(h.db.uow, s.signer, load_reader_provider(s.u.values))
    assert read_cluster_snapshot(
        rebuilt, s.credential, UUID(s.lease["id"]), serving[0]["attempt_id"], "pods"
    )["items"][0]["status"] == dict(phase="Pending")
    assert snapshot(h) == before
    with h.db.uow() as u:
        with pytest.raises(ValueError, match="new access targets"):
            _table_state(u.conn, legacy_access_targets=True)


@pytest.mark.parametrize(
    "fault",
    [
        "lws-uid",
        "namespace-uid",
        "owner-uid",
        "owner-name",
        "cycle",
        "duplicate",
        "pagination",
        "item-type",
        "status",
        "drift",
    ],
)
def test_changed_or_ambiguous_graph_never_leaks_a_snapshot(session, fault):
    s = session
    if fault == "lws-uid":
        s.u.lws["metadata"]["uid"] = str(uuid4())
    elif fault == "namespace-uid":
        s.u.objects["/api/v1/namespaces/" + s.u.values["namespace"]]["metadata"]["uid"] = str(
            uuid4()
        )
    elif fault.startswith("owner"):
        s.u.pod["metadata"]["ownerReferences"][0]["uid" if fault == "owner-uid" else "name"] = str(
            uuid4()
        )
    elif fault == "cycle":
        s.u.sts["metadata"]["ownerReferences"][0].update(
            uid=s.u.pod["metadata"]["uid"], name="rank-0", apiVersion="v1", kind="Pod"
        )
    elif fault == "duplicate":
        s.u.objects[s.u.pod_path]["items"].append(copy.deepcopy(s.u.pod))
    elif fault == "pagination":
        s.u.objects[s.u.sts_path]["metadata"]["continue"] = "next"
    elif fault == "item-type":
        s.u.pod["kind"] = "Secret"
    elif fault == "status":
        s.u.pod["status"]["phase"] = "unverified"
    elif fault == "drift":

        def change(method, path):
            if path == s.u.pod_path:
                s.u.pod["metadata"]["resourceVersion"] = str(
                    int(s.u.pod["metadata"]["resourceVersion"]) + 1
                )

        s.u.hook = change
    response = s.client.get(
        s.path + f"/api/v1/namespaces/{s.u.values['namespace']}/pods", headers=s.headers
    )
    assert response.status_code in (502, 503), response.text
    assert "never-return" not in response.text


@pytest.mark.parametrize(
    "suffix,method",
    [("?watch=true", "GET"), ("?labelSelector=x=y", "GET"), ("/rank-0/log", "GET"), ("", "DELETE")],
)
def test_no_watch_selector_log_or_mutation_reaches_upstream(session, suffix, method):
    s = session
    before = len(s.u.calls)
    response = s.client.request(
        method,
        s.path + f"/api/v1/namespaces/{s.u.values['namespace']}/pods" + suffix,
        headers=s.headers,
    )
    assert response.status_code in (400, 404, 405) and len(s.u.calls) == before


@pytest.mark.parametrize(
    "fault", ["identity", "overprivileged", "revoke-during-verify", "false-proof"]
)
def test_provider_verification_rejects_current_identity_permission_or_revocation(
    h, upstream, fault
):
    u = upstream
    service = ReaderProviderService(h.db.uow, u.provider)
    u.fault = fault
    if fault == "false-proof":
        u.provider.verify = lambda: dict(identity="Matched")
    if fault == "revoke-during-verify":

        def hook(method, path):
            if path == SSR:
                service.change(h.operator, "Revoked", 1, "revoked", "revoke")

        u.hook = hook
        with pytest.raises(Problem, match="ProviderVerificationSuperseded"):
            service.verify(h.operator, 0, "verify", "verify")
    else:
        result = service.verify(h.operator, 0, "verify", "verify")
        assert result["state"] == "Failed" and not result["active"]
    assert not query(h, "SELECT 1 FROM control.reader_providers WHERE state='Active'")


@pytest.mark.parametrize(
    "fault", ["lease", "provider", "token", "membership", "permission", "identity"]
)
def test_revocation_or_file_drift_during_IO_never_returns_response(h, session, fault):
    s = session
    done = False

    def hook(method, path):
        nonlocal done
        if done or path != s.u.pod_path:
            return
        done = True
        if fault == "lease":
            from test_access_leases import change

            assert change(h, s.lease, "revoke").status_code == 200
        elif fault == "provider":
            ReaderProviderService(h.db.uow, s.u.provider).change(
                h.operator, "Revoked", 3, "revoke", "revoke"
            )
        elif fault == "token":
            s.u.token.write_text("changed-private-token")
        elif fault == "membership":
            query(
                h,
                "UPDATE control.memberships SET revision=revision+1 WHERE principal_id=(SELECT principal_id FROM control.access_leases WHERE id=%s)",
                (s.lease["id"],),
            )
        else:
            s.u.fault = "overprivileged" if fault == "permission" else "identity"

    s.u.hook = hook
    response = s.client.get(
        s.path + f"/api/v1/namespaces/{s.u.values['namespace']}/pods", headers=s.headers
    )
    assert done and response.status_code in (401, 403, 503), response.text


@pytest.mark.parametrize(
    "extra",
    [
        dict(agent_id=str(uuid4())),
        dict(source_id=str(uuid4())),
        dict(server="http://127.0.0.1:6443"),
        dict(server="https://cluster.invalid:6443"),
        dict(namespace="kube-system"),
        dict(serving_lws_uid="not-a-uid"),
    ],
)
def test_provider_configuration_cannot_mix_agent_or_ambient_target(upstream, extra):
    before = len(upstream.calls)
    with pytest.raises((ValueError, TypeError)):
        load_reader_provider(upstream.values | extra)
    assert len(upstream.calls) == before


def test_role_proposal_and_epoch_CAS_replay_do_not_create_cluster_resources(h, upstream):
    from gpu_platform.adapters.serving_access_provider import rbac
    from gpu_platform.application.reader_providers import ReaderProviderService

    service = ReaderProviderService(h.db.uow, upstream.provider)
    proposed = rbac(upstream.provider.config.binding)
    assert len(proposed["items"]) == 5
    for obj in proposed["items"]:
        for rule in obj.get("rules", []):
            assert set(rule["verbs"]) <= {"get", "list"}
            assert "nodes" not in rule["resources"] and "secrets" not in rule["resources"]
    first = service.verify(h.operator, 0, "verify", "verify")
    assert first["state"] == "Verified"
    count = len(upstream.calls)
    assert service.verify(h.operator, 0, "verify", "verify") == first
    assert len(upstream.calls) == count
    with pytest.raises(Problem, match="RevisionMismatch"):
        service.change(h.operator, "Active", 0, "activate", "wrong")
    assert service.change(h.operator, "Active", 2, "activate", "active")["active"]
    assert service.change(h.operator, "Revoked", 3, "revoke", "revoke")["state"] == "Revoked"
    with pytest.raises(Problem, match="ProviderEpochReused"):
        service.verify(h.operator, 4, "revoked epoch", "again")
    assert all(method == "GET" or path in {SSR, SSAR} for method, path in upstream.calls)


def test_real_local_TLS_API_CLI_native_kubeconfig_restart_and_revoke(
    h, serving, upstream, tmp_path
):
    u = upstream
    before = snapshot(h)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    url = f"https://127.0.0.1:{port}"
    verify = ssl.create_default_context(cafile=u.files["ca_file"])
    key = tmp_path / "issuer.key"
    key.write_bytes(secrets.token_bytes(32))
    key.chmod(0o600)
    settings = dict(
        profile="local",
        database_url=h.dsn,
        cursor_secret="central-reader-CLI-test-secret-over32bytes",
        reader_provider=u.values,
        cluster_issuer=dict(issuer_id=str(uuid4()), epoch=str(uuid4()), key_file=str(key)),
        gateway_tls=dict(origin=url, **u.files),
    )
    config = tmp_path / "api.json"
    config.write_text(json.dumps(settings))
    config.chmod(0o600)
    user = tmp_path / "user.token"
    user.write_text(h.token)
    user.chmod(0o600)
    operator = tmp_path / "admin.token"
    operator.write_text(h.operator)
    operator.chmod(0o600)
    request = tmp_path / "request.json"
    request.write_text(json.dumps(serving[1]))
    kubeconfig = tmp_path / "kubeconfig.yaml"

    def start():
        process = subprocess.Popen(
            [
                sys.executable,
                "-B",
                "-m",
                "gpu_platform.entrypoints.main",
                "api",
                "--config",
                str(config),
                "--port",
                str(port),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            with httpx.Client(verify=verify, trust_env=False, timeout=0.3) as client:
                for _ in range(200):
                    assert process.poll() is None, "local API process exited"
                    try:
                        if client.get(url + "/health/live").status_code == 200:
                            return process
                    except httpx.HTTPError:
                        pass
                    time.sleep(0.02)
            raise AssertionError("local API startup deadline")
        except BaseException:
            process.terminate()
            process.wait(10)
            raise

    def cli(*args, admin=False, succeeds=True):
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
                "--ca-file",
                u.files["ca_file"],
                "--token-file",
                str(operator if admin else user),
                "cluster",
                "access",
                *map(str, args),
            ],
            capture_output=True,
            text=True,
            timeout=90,
        )
        assert (result.returncode == 0) == succeeds, result.stderr
        assert all(
            secret not in result.stdout + result.stderr
            for secret in (h.token, h.operator, "gpc1.", "test-serving-reader-private")
        )
        return json.loads(result.stdout) if result.returncode == 0 else None

    process = start()
    try:
        with Client(url, h.operator, verify=verify) as admin:
            assert (
                admin.change_reader_provider("verify", 0, "verify", "verify")["state"] == "Verified"
            )
            assert admin.change_reader_provider("activate", 2, "activate", "active")["active"]
            assert admin.activate_cluster_issuer(0, "issuer", "issuer")["active"]
        lease = cli("request", request, "--key", "request")
        lease = cli(
            "approve",
            lease["id"],
            "--revision",
            lease["revision"],
            "--reason",
            "approved",
            "--key",
            "approve",
            admin=True,
        )
        assert cli(
            "session-provision",
            lease["id"],
            "--revision",
            0,
            "--lease-revision",
            lease["revision"],
            "--reason",
            "owner",
            "--key",
            "session",
        )["active"]
        attempt = serving[0]["attempt_id"]
        for resource in ("leaderworkersets", "statefulsets", "pods"):
            assert len(cli("read", lease["id"], attempt, resource)["items"]) == 1
        exported = cli("kubeconfig", lease["id"], attempt, "--file", kubeconfig)
        assert not exported["credentials_embedded"]
        assert all(
            secret not in kubeconfig.read_text()
            for secret in (h.token, h.operator, "gpc1.", "test-serving-reader-private")
        )
        result = subprocess.run(
            [
                "kubectl",
                "--kubeconfig",
                str(kubeconfig),
                "--cache-dir",
                str(tmp_path / "kubectl-cache"),
                "--request-timeout=30s",
                "get",
                "statefulsets.apps",
                "-o",
                "json",
            ],
            capture_output=True,
            text=True,
            timeout=90,
        )
        assert result.returncode == 0, result.stderr
        assert len(json.loads(result.stdout)["items"]) == 1
        process.terminate()
        assert process.wait(10) in (0, -15)
        process = start()
        assert len(cli("read", lease["id"], attempt, "pods")["items"]) == 1
        cli(
            "revoke",
            lease["id"],
            "--revision",
            lease["revision"],
            "--reason",
            "done",
            "--key",
            "revoke",
        )
        cli("read", lease["id"], attempt, "pods", succeeds=False)
        assert snapshot(h) == before
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(10)


def test_native_owner_attempt_namespace_and_gateway_CA_boundaries(h, serving, session):
    s = session
    base = f"/api/v1/cluster-access-leases/{s.lease['id']}"
    gateway = base + f"/attempts/{serving[0]['attempt_id']}/gateway"
    before = len(s.u.calls)
    assert (
        s.client.get(gateway, headers=dict(Authorization="Bearer " + h.operator)).status_code == 403
    )
    assert (
        s.client.post(
            base + ":cluster-credential",
            json=dict(audience=s.signer.audience),
            headers=dict(Authorization="Bearer " + h.operator),
        ).status_code
        == 403
    )
    descriptor = s.client.get(gateway, headers=h.headers).json()
    for field in ("server", "certificate_authority_data"):
        body = {k: descriptor[k] for k in ("server", "certificate_authority_data")}
        body[field] += "changed"
        assert (
            s.client.post(gateway + ":credential", json=body, headers=h.headers).status_code == 403
        )
    for path in (
        "/api/v1/namespaces/default/pods",
        f"/apis/batch/v1/namespaces/{s.u.values['namespace']}/jobs",
    ):
        assert s.client.get(s.path + path, headers=s.headers).status_code == 404
    assert (
        s.client.get(
            s.path.replace(str(serving[0]["attempt_id"]), str(uuid4())) + "/api", headers=s.headers
        ).status_code
        == 404
    )
    assert len(s.u.calls) == before


def test_provider_rotation_fences_persisted_session_and_stale_process(h, serving, session):
    s = session
    new_provider = load_reader_provider(s.u.values | dict(epoch=str(uuid4())))
    service = ReaderProviderService(h.db.uow, new_provider)
    assert service.verify(h.operator, 3, "rotate", "rotate")["state"] == "Verified"
    assert service.change(h.operator, "Active", 5, "activate", "new-active")["active"]
    with pytest.raises(Problem):
        s.manager.authorize(s.credential, UUID(s.lease["id"]))
    current = ClusterSessionService(h.db.uow, s.signer, new_provider)
    renewed = current.provision(
        h.token, UUID(s.lease["id"]), 2, s.lease["revision"], "new provider", "new-session"
    )
    assert renewed["active"]
    token = current.issue(h.token, UUID(s.lease["id"]), s.signer.audience)["token"]
    assert read_cluster_snapshot(
        current, token, UUID(s.lease["id"]), serving[0]["attempt_id"], "pods"
    )["items"]
    with pytest.raises(Problem):
        current.authorize(s.credential, UUID(s.lease["id"]))
