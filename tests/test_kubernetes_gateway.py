"""Restricted Kubernetes wire contract and credential-free exec export."""

# ruff: noqa: F811
import copy
import json
from types import SimpleNamespace
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.cluster_reader import read_cluster_snapshot
from gpu_platform.adapters.gateway_tls import GatewayTLS
from gpu_platform.transport.api import create_app
from gpu_platform_cli.cluster_config import EXEC_VERSION, private_token, validate_exec, write_config
from test_access_leases import change
from test_cluster_sessions import c, issue, provision, ready  # noqa: F401
from test_cpu_jobs import cpu  # noqa: F401
from test_execution_objects import Upstream, o  # noqa: F401
from test_inventory_control import managed, unchanged  # noqa: F401
from test_reader_provider_https import tls  # noqa: F401
from test_reader_providers import p  # noqa: F401


@pytest.fixture
def g(h, c, o, tls):
    values = {
        "origin": "https://127.0.0.1:18443",
        "ca_file": tls.values["ca_file"],
        "cert_file": tls.values["ca_file"],
        "key_file": str(tls.token.parent / "key.pem"),
    }
    gateway = GatewayTLS.load(values)
    credential = ready(h, c)
    upstream = Upstream(o)

    def get(path):
        if path.startswith("/apis/batch/v1/"):
            job = copy.deepcopy(upstream.api.job)
            job.update(kind="Job", apiVersion="batch/v1")
            job["metadata"]["namespace"] = upstream.cfg["namespace"]
            job["status"] = {"active": 1}
            return {"kind": "JobList", "apiVersion": "batch/v1", "items": [job], "metadata": {}}
        return upstream.get(path)

    c.p.provider.get = get
    app = create_app(
        h.service,
        h.db.run,
        "gateway-test-secret-at-least-32-bytes",
        reader_provider=c.p.provider,
        cluster_signer=c.signer,
        cluster_reader=read_cluster_snapshot,
        gateway_tls=gateway,
    )
    with TestClient(app) as client:
        yield SimpleNamespace(
            client=client,
            values=values,
            gateway=gateway,
            upstream=upstream,
            headers={"Authorization": "Bearer " + credential},
            base=f"/kubernetes/{c.lease['id']}/attempts/{o.attempt}",
            path=f"/api/v1/cluster-access-leases/{c.lease['id']}/attempts/{o.attempt}/gateway",
            ns=upstream.cfg["namespace"],
        )


def test_discovery_and_named_uid_filtered_objects(h, c, o, g):
    before = unchanged(h)
    for path, kind in [
        ("api", "APIVersions"),
        ("apis", "APIGroupList"),
        ("apis/batch", "APIGroup"),
        ("api/v1", "APIResourceList"),
        ("apis/batch/v1", "APIResourceList"),
    ]:
        response = g.client.get(g.base + "/" + path + "?timeout=32s", headers=g.headers)
        assert response.status_code == 200, response.text
        assert response.json()["kind"] == kind
        assert response.headers["Cache-Control"] == "no-store"
    assert not g.upstream.calls
    for prefix, resource, kind in [("api/v1", "pods", "Pod"), ("apis/batch/v1", "jobs", "Job")]:
        path = f"{g.base}/{prefix}/namespaces/{g.ns}/{resource}"
        response = g.client.get(path + "?limit=500", headers=g.headers)
        assert response.status_code == 200, response.text
        assert response.json()["kind"] == kind + "List"
        (item,) = response.json()["items"]
        assert "spec" not in item
        named = g.client.get(path + "/" + item["metadata"]["name"], headers=g.headers)
        assert named.json() == item
        missing = g.client.get(path + "/another-user", headers=g.headers)
        assert missing.status_code == 404 and missing.json()["kind"] == "Status"
    assert unchanged(h) == before


@pytest.mark.parametrize(
    "suffix,method,extra,status",
    [
        ("?watch=true", "GET", {}, 400),
        ("?labelSelector=a=b", "GET", {}, 400),
        ("?fieldSelector=metadata.name=x", "GET", {}, 400),
        ("?continue=abc", "GET", {}, 400),
        ("?resourceVersion=0", "GET", {}, 400),
        ("?limit=1&limit=2", "GET", {}, 400),
        ("?limit=1001", "GET", {}, 400),
        ("?timeout=100s", "GET", {}, 400),
        ("", "POST", {}, 405),
        ("", "DELETE", {}, 405),
        ("", "GET", {"Impersonate-User": "admin"}, 400),
        ("", "GET", {"Accept": "application/vnd.kubernetes.protobuf"}, 406),
        ("", "GET", {"Accept": "application/json;as=Table;g=meta.k8s.io;v=v1"}, 406),
        ("/pod/log", "GET", {}, 404),
        ("/pod/exec", "POST", {}, 405),
    ],
)
def test_unsupported_requests_never_reach_upstream(g, suffix, method, extra, status):
    r = g.client.request(
        method, f"{g.base}/api/v1/namespaces/{g.ns}/pods" + suffix, headers={**g.headers, **extra}
    )
    assert r.status_code == status, r.text
    assert r.json()["kind"] == "Status"
    assert not g.upstream.calls


def test_owner_binding_expiry_and_revoke(h, c, o, g):
    assert g.client.get(g.path, headers={"Authorization": "Bearer " + h.bob}).status_code == 404
    assert (
        g.client.get(g.path, headers={"Authorization": "Bearer " + h.operator}).status_code == 403
    )
    view = g.client.get(g.path, headers=h.headers)
    assert view.status_code == 200, view.text
    binding = {k: view.json()[k] for k in ("server", "certificate_authority_data")}
    for key in binding:
        r = g.client.post(g.path + ":credential", headers=h.headers, json={**binding, key: "bad"})
        assert r.status_code == 403
    issued = g.client.post(g.path + ":credential", headers=h.headers, json=binding)
    assert issued.status_code == 200 and issued.headers["Cache-Control"] == "no-store"
    assert g.client.get(g.base + "/api", headers=h.headers).status_code == 401
    assert (
        g.client.get(
            g.base.replace(str(o.attempt), str(uuid4())) + "/api", headers=g.headers
        ).status_code
        == 404
    )
    change(h, c.lease, "revoke")
    for path in (g.base + "/api", f"{g.base}/api/v1/namespaces/{g.ns}/pods"):
        assert g.client.get(path, headers=g.headers).status_code == 403
    assert g.client.post(g.path + ":credential", headers=h.headers, json=binding).status_code == 403


def test_expired_token_and_tls_change_deny_discovery(h, c, g):
    with psycopg.connect(h.dsn) as conn:
        conn.execute(
            "UPDATE control.cluster_sessions SET expires_at=clock_timestamp()-interval '1 second', started_at=clock_timestamp()-interval '2 seconds'"
        )
    assert g.client.get(g.base + "/api", headers=g.headers).status_code == 403
    from pathlib import Path

    Path(g.values["key_file"]).chmod(0o644)
    assert g.client.get(g.base + "/api", headers=g.headers).status_code == 503


def test_revoked_during_snapshot_and_uid_replacement(h, c, g):
    path = f"{g.base}/api/v1/namespaces/{g.ns}/pods"
    g.upstream.fault = "replacement"
    assert g.client.get(path, headers=g.headers).json()["items"] == []
    g.upstream.fault = None
    g.upstream.callback = lambda: change(h, c.lease, "revoke")
    r = g.client.get(path, headers=g.headers)
    assert r.status_code in {403, 503} and "items" not in r.json()


@pytest.mark.parametrize(
    "fault", ["server", "ca", "insecure", "proxy", "sni", "version", "interactive", "malformed"]
)
def test_exec_rejects_modified_cluster_before_credential_acquisition(fault):
    expected = {
        "server": "https://127.0.0.1:18443/kubernetes/lease",
        "certificate_authority_data": "Y2E=",
    }
    info = {
        "kind": "ExecCredential",
        "apiVersion": EXEC_VERSION,
        "spec": {
            "interactive": False,
            "cluster": {"server": expected["server"], "certificate-authority-data": "Y2E="},
        },
    }
    if fault == "version":
        info["apiVersion"] = "client.authentication.k8s.io/v1beta1"
    elif fault == "interactive":
        info["spec"]["interactive"] = True
    elif fault != "malformed":
        key = {
            "server": "server",
            "ca": "certificate-authority-data",
            "insecure": "insecure-skip-tls-verify",
            "proxy": "proxy-url",
            "sni": "tls-server-name",
        }[fault]
        info["spec"]["cluster"][key] = "changed"
    with pytest.raises(ValueError):
        validate_exec("not-json" if fault == "malformed" else json.dumps(info), expected)


def test_atomic_private_export_and_no_symlink_credential(tmp_path):
    path = tmp_path / "kubeconfig.yaml"
    write_config(path, {"kind": "Config"}, False)
    assert path.stat().st_mode & 0o777 == 0o600
    with pytest.raises(FileExistsError):
        write_config(path, {"new": True}, False)
    assert json.loads(path.read_text()) == {"kind": "Config"}
    write_config(path, {"new": True}, True)
    linked = tmp_path / "link"
    linked.symlink_to(path)
    with pytest.raises((OSError, ValueError)):
        private_token(linked)
    with pytest.raises(ValueError):
        write_config(linked, {"bad": True}, True)
    path.chmod(0o644)
    with pytest.raises(ValueError):
        private_token(path)
    assert not list(tmp_path.glob(".gpuctl-kubeconfig-*"))


def test_real_kubectl_exec_tls_restart_and_revocation(h, o, tmp_path, tls):
    import os
    import socket
    import ssl
    import subprocess
    import sys
    import time

    import httpx
    from gpu_platform_client.client import ApiError, Client

    tls.values.update({k: o.m.cfg[k] for k in ("cluster_uid", "namespace", "namespace_uid")})
    tls.values.update(agent_id=o.m.identity["agent_id"], source_id=o.m.identity["source_id"])
    upstream = Upstream(o)

    def snapshot(path):
        if path.startswith("/apis/batch/v1/"):
            job = copy.deepcopy(upstream.api.job)
            job.update(kind="Job", apiVersion="batch/v1")
            job["metadata"]["namespace"] = upstream.cfg["namespace"]
            job["status"] = {"active": 1}
            return {"kind": "JobList", "apiVersion": "batch/v1", "items": [job], "metadata": {}}
        return upstream.get(path)

    tls.snapshot = snapshot
    import secrets

    keyfile = tmp_path / "cluster.key"
    keyfile.write_bytes(secrets.token_bytes(32))
    keyfile.chmod(0o600)
    cluster = {"issuer_id": str(uuid4()), "epoch": str(uuid4()), "key_file": str(keyfile)}
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    url = f"https://127.0.0.1:{port}"
    ca = tls.values["ca_file"]
    verify = ssl.create_default_context(cafile=ca)
    gateway_values = {
        "origin": url,
        "ca_file": ca,
        "cert_file": ca,
        "key_file": str(tmp_path / "key.pem"),
    }
    kubeconfig = tmp_path / "user-kubeconfig.yaml"
    config = tmp_path / "server.json"
    config.write_text(
        json.dumps(
            {
                "profile": "local",
                "database_url": h.dsn,
                "cursor_secret": "cluster-http-secret-at-least-32-bytes",
                "reader_provider": tls.values,
                "cluster_issuer": cluster,
                "gateway_tls": gateway_values,
            }
        )
    )
    tokenfile = tmp_path / "alice.token"
    tokenfile.write_text(h.token)
    tokenfile.chmod(0o600)

    def start():
        proc = subprocess.Popen(
            [
                sys.executable,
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
            for _ in range(150):
                try:
                    if (
                        httpx.get(
                            url + "/health/live", timeout=0.2, verify=verify, trust_env=False
                        ).status_code
                        == 200
                    ):
                        return proc
                except httpx.HTTPError:
                    pass
                assert proc.poll() is None
                time.sleep(0.05)
            raise AssertionError("API not ready")
        except BaseException:
            proc.terminate()
            proc.wait(10)
            raise

    def cli(*args):
        r = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
                "--ca-file",
                ca,
                "--token-file",
                str(tokenfile),
                "cluster",
                "access",
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert r.returncode == 0, r.stderr
        assert (
            "gpc1." not in r.stdout + r.stderr
            and "fixture-dedicated-reader-secret" not in r.stdout + r.stderr
        )
        return json.loads(r.stdout)

    def kubectl(*args, success=True):
        result = subprocess.run(
            [
                "kubectl",
                "--kubeconfig",
                str(kubeconfig),
                "--cache-dir",
                str(tmp_path / "cache"),
                "--request-timeout=10s",
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=45,
            env={
                **os.environ,
                "HTTP_PROXY": "http://127.0.0.1:1",
                "HTTPS_PROXY": "http://127.0.0.1:1",
                "NO_PROXY": "127.0.0.1",
            },
        )
        assert (result.returncode == 0) == success, result.stderr
        assert (
            "gpc1." not in result.stdout + result.stderr
            and h.token not in result.stdout + result.stderr
        )
        return result

    proc = start()
    try:
        with (
            Client(url, h.operator, verify=verify) as admin,
            Client(url, h.token, verify=verify) as user,
        ):
            assert (
                admin.change_reader_provider("verify", 0, "verify", "verify")["state"] == "Verified"
            )
            assert admin.change_reader_provider("activate", 2, "activate", "activate")["active"]
            assert admin.activate_cluster_issuer(0, "issuer", "issuer")["active"]
            assert cli(
                "session-provision",
                o.lease["id"],
                "--revision",
                "0",
                "--lease-revision",
                str(o.lease["revision"]),
                "--reason",
                "provision",
                "--key",
                "provision",
            )["active"]
            exported = cli("kubeconfig", o.lease["id"], str(o.attempt), "--file", str(kubeconfig))
            assert not exported["credentials_embedded"]
            assert kubeconfig.stat().st_mode & 0o777 == 0o600
            saved = kubeconfig.read_text()
            assert (
                h.token not in saved
                and "gpc1." not in saved
                and "fixture-dedicated-reader-secret" not in saved
            )
            pod_list = json.loads(kubectl("get", "pods", "-o", "json").stdout)
            assert len(pod_list["items"]) == 1
            name = pod_list["items"][0]["metadata"]["name"]
            assert (
                json.loads(kubectl("get", "pod", name, "-o", "json").stdout)["metadata"]["name"]
                == name
            )
            assert len(json.loads(kubectl("get", "jobs", "-o", "json").stdout)["items"]) == 1
            # Default kubectl Table preference must fall back to JSON successfully.
            assert name in kubectl("get", "pods").stdout
            kubectl("get", "secrets", success=False)
            assert kubeconfig.read_text() == saved
            credential = user.issue_cluster_credential(o.lease["id"])["token"]
            assert (
                len(
                    user.cluster_snapshot(credential, o.lease["id"], str(o.attempt), "pods")[
                        "items"
                    ]
                )
                == 1
            )
            assert cli("session-show", o.lease["id"])["active"]
            assert len(cli("read", o.lease["id"], str(o.attempt), "pods")["items"]) == 1
            proc.terminate()
            proc.wait(10)
            proc = start()
            assert user.cluster_snapshot(credential, o.lease["id"], str(o.attempt), "pods")[
                "live_observation"
            ]
            assert len(json.loads(kubectl("get", "pods", "-o", "json").stdout)["items"]) == 1
            admin.change_access_lease(
                o.lease["id"], "revoke", {"reason": "revoke"}, o.lease["revision"], "revoke"
            )
            with pytest.raises(ApiError) as exc:
                user.cluster_snapshot(credential, o.lease["id"], str(o.attempt), "pods")
            assert exc.value.status == 403
            assert not cli("session-show", o.lease["id"])["active"]
            kubectl("get", "pods", "-o", "json", success=False)
            assert all(
                header == "Bearer fixture-dedicated-reader-secret" for _, _, header in tls.calls
            )
    finally:
        proc.terminate()
        proc.wait(10)


def test_database_failure_is_kubernetes_status_without_cached_discovery(g, monkeypatch):
    from gpu_platform.application.cluster_sessions import ClusterSessionService

    def unavailable(*args):
        raise psycopg.OperationalError("private connection information")

    monkeypatch.setattr(ClusterSessionService, "objects", unavailable)
    response = g.client.get(g.base + "/api", headers=g.headers)
    assert response.status_code == 503
    assert response.json()["kind"] == "Status" and "private" not in response.text
    assert response.headers["Cache-Control"] == "no-store"
    assert not g.upstream.calls


@pytest.mark.parametrize(
    "origin",
    [
        "http://127.0.0.1:443",
        "https://example.test:443",
        "https://127.0.0.1:443/path",
        "https://user@127.0.0.1:443",
        "https://127.0.0.1:443?x=1",
    ],
)
def test_tls_gateway_never_advertises_arbitrary_origin(origin):
    with pytest.raises(ValueError):
        GatewayTLS.load(
            {
                "origin": origin,
                "ca_file": "/missing",
                "cert_file": "/missing",
                "key_file": "/missing",
            }
        )
