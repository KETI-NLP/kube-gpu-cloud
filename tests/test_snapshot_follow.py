"""Current DB authority, actual TLS/CLI, and connected-stream revocation."""

# ruff: noqa: F811
import json
import socket
import ssl
import subprocess
import sys
import threading
import time
from types import SimpleNamespace
from uuid import uuid4

import pytest
import uvicorn
from gpu_platform.adapters.cluster_reader import read_cluster_snapshot
from gpu_platform.adapters.gateway_tls import GatewayTLS
from gpu_platform.transport.api import create_app
from gpu_platform_client.client import ApiError, Client
from test_access_leases import change
from test_cluster_sessions import c  # noqa: F401
from test_cpu_jobs import cpu  # noqa: F401
from test_execution_objects import o  # noqa: F401
from test_inventory_control import managed, unchanged  # noqa: F401
from test_kubernetes_gateway import g  # noqa: F401
from test_reader_provider_https import tls  # noqa: F401
from test_reader_providers import p  # noqa: F401


def follow_path(c, o):
    return f"/api/v1/cluster-reader/{c.lease['id']}/attempts/{o.attempt}/pods/follow"


def test_follow_finite_frames_capability_no_cache_and_accounting(h, c, o, g):
    before = unchanged(h)
    response = g.client.get(follow_path(c, o), params={"seconds": 1}, headers=g.headers)
    assert response.status_code == 200, response.text
    frames = [json.loads(line) for line in response.text.splitlines()]
    assert frames[0]["type"] == "snapshot" and len(frames[0]["items"]) == 1
    assert frames[-1]["type"] == "end"
    assert frames[0]["items"][0]["metadata"]["uid"] == o.m.cpu[4].pods[0]["metadata"]["uid"]
    assert not any(
        s in response.text for s in ["private-secret", "hostIP", "ownerReferences", '"spec"']
    )
    assert response.headers["cache-control"] == "no-store"
    caps = g.client.get("/api/v1/capabilities", headers=h.headers).json()
    assert caps["cluster_snapshot_follow"] == "experimental-sampled-ndjson-v1"
    assert caps["kubernetes_watch"] is False and caps["pod_logs"] is False
    assert unchanged(h) == before
    assert g.client.app.state.follow_slots.active == {}


@pytest.mark.parametrize(
    "query,extra,status",
    [
        ("?seconds=0", {}, 422),
        ("?seconds=31", {}, 422),
        ("?seconds=1&seconds=2", {}, 400),
        ("?watch=true", {}, 400),
        ("?resourceVersion=1", {}, 400),
        ("", {"Accept": "application/json"}, 406),
        ("", {"Impersonate-User": "other"}, 400),
    ],
)
def test_follow_rejects_unsupported_before_upstream(c, o, g, query, extra, status):
    response = g.client.get(follow_path(c, o) + query, headers={**g.headers, **extra})
    assert response.status_code == status
    assert not g.upstream.calls
    assert g.client.app.state.follow_slots.active == {}


def test_follow_denies_login_other_attempt_and_missing_gateway(h, c, o, g):
    path = follow_path(c, o)
    assert g.client.get(path, headers=h.headers).status_code == 401
    assert (
        g.client.get(path.replace(str(o.attempt), str(uuid4())), headers=g.headers).status_code
        == 404
    )
    assert h.client.get(path, headers=g.headers).status_code == 503
    change(h, c.lease, "revoke")
    assert g.client.get(path, headers=g.headers).status_code == 403
    assert not g.upstream.calls
    assert g.client.app.state.follow_slots.active == {}


@pytest.fixture
def network(h, c, g):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    url = f"https://127.0.0.1:{port}"
    gateway = GatewayTLS.load({**g.values, "origin": url})
    app = create_app(
        h.service,
        h.db.run,
        "follow-network-cursor-secret-32-bytes",
        reader_provider=c.p.provider,
        cluster_signer=c.signer,
        cluster_reader=read_cluster_snapshot,
        gateway_tls=gateway,
        watch_factory=getattr(g, "watch_factory", None),
        log_provider=getattr(g, "log_provider", None),
        log_factory=getattr(g, "log_factory", None),
    )
    config = uvicorn.Config(
        app,
        host="127.0.0.1",
        port=port,
        log_level="error",
        access_log=False,
        ssl_certfile=g.values["cert_file"],
        ssl_keyfile=g.values["key_file"],
        timeout_graceful_shutdown=1,
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    verify = ssl.create_default_context(cafile=g.values["ca_file"])
    try:
        until = time.monotonic() + 10
        while not server.started:
            assert thread.is_alive() and time.monotonic() < until
            time.sleep(0.02)
        yield SimpleNamespace(
            url=url, verify=verify, ca=g.values["ca_file"], app=app, server=server
        )
    finally:
        server.should_exit = True
        thread.join(6)
        assert not thread.is_alive()


def test_actual_tls_cli_follow_finishes_and_keeps_token_private(h, c, o, g, network, tmp_path):
    token = tmp_path / "login.token"
    token.write_text(h.token)
    token.chmod(0o600)
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "gpu_platform_cli.main",
            "--url",
            network.url,
            "--ca-file",
            network.ca,
            "--token-file",
            str(token),
            "cluster",
            "access",
            "follow",
            c.lease["id"],
            str(o.attempt),
            "pods",
            "--seconds",
            "2",
        ],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 0, result.stderr
    values = [json.loads(v) for v in result.stdout.splitlines()]
    assert len(values) >= 2 and values[-1]["type"] == "end"
    assert (
        h.token not in result.stdout + result.stderr
        and "gpc1." not in result.stdout + result.stderr
    )
    assert network.app.state.follow_slots.active == {}


@pytest.mark.parametrize("fault", ["revoke", "database", "uid", "expiry", "gateway"])
def test_actual_connected_tls_failure_closes_without_completion(h, c, o, g, network, fault):
    started, finished = threading.Event(), threading.Event()
    outcome = []

    def consume():
        try:
            with Client(network.url, h.token, verify=network.verify) as client:
                for value in client.follow_cluster_objects(
                    c.lease["id"], str(o.attempt), "pods", 30
                ):
                    outcome.append(value)
                    started.set()
        except ApiError as error:
            outcome.append(error.code)
        finally:
            finished.set()

    thread = threading.Thread(target=consume, daemon=True)
    thread.start()
    try:
        assert started.wait(8)
        if fault == "revoke":
            change(h, c.lease, "revoke")
        elif fault == "database":
            h.db.close()
        elif fault == "uid":
            # Replaced UID is excluded on subsequent samples, not inherited.
            g.upstream.fault = "replacement"
            with Client(network.url, h.token, verify=network.verify) as client:
                # Stop the stream via authority after proving replacement on a new snapshot.
                assert (
                    client.read_cluster_objects(c.lease["id"], str(o.attempt), "pods")["items"]
                    == []
                )
            change(h, c.lease, "revoke")
        elif fault == "expiry":
            with h.db.uow() as u:
                u.conn.execute(
                    "UPDATE control.cluster_sessions SET expires_at=started_at+interval '1 microsecond' WHERE lease_id=%s",
                    (c.lease["id"],),
                )
                u.commit()
        else:
            from pathlib import Path

            Path(g.values["key_file"]).chmod(0o644)
        begin = time.monotonic()
        assert finished.wait(2), "connected stream failed to close within local 2s gate"
        assert time.monotonic() - begin <= 2
        assert outcome[-1] == "StreamInterrupted"
        assert not any(isinstance(v, dict) and v["type"] == "end" for v in outcome)
        assert network.app.state.follow_slots.active == {}
    finally:
        network.server.should_exit = True
        thread.join(6)
