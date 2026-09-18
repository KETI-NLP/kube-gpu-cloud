"""Explicit log approval, immutable profiles, UID/container quarantine, and TLS CLI."""

# ruff: noqa: F811
import asyncio
import json
import subprocess
import sys
import threading
import time
from types import SimpleNamespace
from uuid import uuid4

import psycopg
import pytest
from conftest import query
from fastapi.testclient import TestClient
from gpu_platform.adapters.cluster_reader import read_cluster_snapshot
from gpu_platform.adapters.pod_logs import PodLogs
from gpu_platform.transport.api import create_app
from gpu_platform_client.client import ApiError, Client
from test_access_leases import change, create, values
from test_cluster_sessions import c, ready  # noqa: F401
from test_cpu_jobs import cpu  # noqa: F401
from test_execution_objects import o  # noqa: F401
from test_inventory_control import headers, managed, unchanged  # noqa: F401
from test_kubernetes_gateway import g  # noqa: F401
from test_reader_provider_https import tls  # noqa: F401
from test_reader_providers import Provider, p  # noqa: F401
from test_snapshot_follow import network  # noqa: F401


@pytest.fixture
def lg(h, c, o, g, monkeypatch):
    provider = Provider(c.p.m)
    provider.binding.update(
        contract="restricted-log-v1", service_account_name="access-logger", token_sha256="c" * 64
    )
    provider.verify = lambda: {
        "identity": "Matched",
        "scope": "Matched",
        "permission_checks": 23,
        "permission_contract": "restricted-log-v1",
        "actual_negative_requests": False,
    }
    state = SimpleNamespace(
        chunks=["hello\n\x1b[31m비밀\u202e\n".encode()],
        calls=0,
        hook=None,
        hold=False,
        closed=False,
    )

    def get(path):
        result = g.upstream.get(path)
        if "items" in result:
            for pod in result["items"]:
                pod["spec"] = {"restartPolicy": "Never", "containers": [{"name": "cpu"}]}
                pod["status"]["containerStatuses"] = [
                    {"name": "cpu", "restartCount": 0, "containerID": "containerd://pinned"}
                ]
        return result

    provider.get = get

    async def chunks(self, follow, tail):
        state.calls += 1
        try:
            for part in state.chunks:
                if state.hook:
                    await asyncio.to_thread(state.hook)
                yield part
            if state.hold:
                await asyncio.sleep(60)
        finally:
            state.closed = True

    monkeypatch.setattr(PodLogs, "chunks", chunks)
    app = create_app(
        h.service,
        h.db.run,
        "pod-log-fixture-secret-at-least-32",
        reader_provider=c.p.provider,
        cluster_signer=c.signer,
        cluster_reader=read_cluster_snapshot,
        gateway_tls=g.gateway,
        log_provider=provider,
        log_factory=PodLogs,
    )
    g.log_provider, g.log_factory = provider, PodLogs
    app.state.log_test_key = g.values["key_file"]
    with TestClient(app) as client:
        r = client.post(
            "/api/v1/log-provider:verify",
            json={"reason": "dedicated logger"},
            headers=headers(h, "log-verify", 0),
        )
        assert r.status_code == 200 and r.json()["state"] == "Verified", r.text
        r = client.post(
            "/api/v1/log-provider:activate",
            json={"reason": "dedicated logger"},
            headers=headers(h, "log-active", 2),
        )
        assert r.status_code == 200 and r.json()["active"], r.text
        row = create(
            h, c.p.m, {**values(h, c.p.m), "profile": "workload-log-reader"}, key="logs"
        ).json()
        lease = change(h, row, "approve", key="approve-logs").json()
        bound = SimpleNamespace(client=c.client, lease=lease)
        credential = ready(h, bound)
        state.uid = g.upstream.api.pods[0]["metadata"]["uid"]
        state.path = (
            f"/api/v1/cluster-reader/{lease['id']}/attempts/{o.attempt}/pods/{state.uid}/logs"
        )
        state.headers = {"Authorization": "Bearer " + credential}
        state.client, state.provider, state.lease, state.app = client, provider, lease, app
        yield state


def frames(r):
    assert r.status_code == 200, r.text
    return [json.loads(line) for line in r.text.splitlines()]


def test_log_content_escaped_audit_and_accounting(h, lg):
    before = unchanged(h)
    r = lg.client.get(lg.path, headers=lg.headers)
    result = frames(r)
    assert [v["type"] for v in result] == ["chunk", "end"]
    assert result[0]["text"] == "hello\n\x1b[31m비밀\u202e\n"
    assert "\x1b" not in r.text and "\u202e" not in r.text and "\\u001b" in r.text
    assert result[-1]["reason"] == "SourceClosed" and r.headers["cache-control"] == "no-store"
    audit = query(h, "SELECT detail FROM control.audit WHERE action='cluster.logs.open'")
    assert len(audit) == 1 and audit[0]["detail"]["profile"] == "workload-log-reader"
    assert "hello" not in json.dumps(audit) and "gpc1." not in json.dumps(audit)
    assert unchanged(h) == before and lg.closed and not lg.app.state.follow_slots.active


def test_existing_observer_denied_before_log_io_and_profile_immutable(h, c, lg, g):
    observer = lg.path.replace(lg.lease["id"], c.lease["id"])
    r = lg.client.get(observer, headers=g.headers)
    assert r.status_code == 403 and r.json()["error"]["code"] == "LogPermissionRequired"
    assert lg.calls == 0
    with pytest.raises(psycopg.errors.RaiseException), psycopg.connect(h.dsn) as db:
        db.execute(
            "UPDATE control.access_leases SET profile='workload-log-reader' WHERE id=%s",
            (c.lease["id"],),
        )
    events = query(
        h, "SELECT body FROM control.access_lease_events WHERE lease_id=%s", (lg.lease["id"],)
    )
    assert all(v["body"]["profile"] == "workload-log-reader" for v in events)


@pytest.mark.parametrize(
    "query",
    [
        {"container": "other"},
        {"previous": "true"},
        {"sinceSeconds": 1},
        {"follow": "1"},
        {"tail": 0},
        {"seconds": 31},
    ],
)
def test_unsupported_log_requests(lg, query):
    assert lg.client.get(lg.path, headers=lg.headers, params=query).status_code in {400, 422}
    assert lg.calls == 0


@pytest.mark.parametrize(
    "fault", ["uid", "controller", "container", "restart", "provider", "revoke"]
)
def test_quarantined_chunk_never_escapes_after_change(h, c, lg, g, fault):
    def alter():
        if fault == "provider":
            lg.provider.changed = True
        elif fault == "revoke":
            change(h, lg.lease, "revoke", key="revoke-logs")
        elif fault in {"uid", "controller"}:
            g.upstream.fault = "replacement" if fault == "uid" else "owner"
        else:
            get = lg.provider.get

            def changed(path):
                result = get(path)
                for pod in result.get("items", []):
                    if fault == "container":
                        pod["status"]["containerStatuses"][0]["containerID"] = "containerd://new"
                    else:
                        pod["status"]["containerStatuses"][0]["restartCount"] = 1
                return result

            lg.provider.get = changed

    lg.hook = alter
    assert frames(lg.client.get(lg.path, headers=lg.headers)) == []
    assert lg.closed and not lg.app.state.follow_slots.active


def test_other_uid_attempt_login_and_provider_revocation(h, lg):
    assert (
        lg.client.get(lg.path.replace(lg.uid, str(uuid4())), headers=lg.headers).status_code == 404
    )
    assert lg.client.get(lg.path, headers=h.headers).status_code == 401
    r = lg.client.post(
        "/api/v1/log-provider:revoke",
        json={"reason": "stop"},
        headers=headers(h, "revoke-provider", 3),
    )
    assert r.status_code == 200
    assert lg.client.get(lg.path, headers=lg.headers).status_code == 503 and lg.calls == 0


def test_actual_tls_cli_logs_escaped(h, lg, c, o, network, tmp_path):
    token = tmp_path / "login.token"
    token.write_text(h.token)
    token.chmod(0o600)
    run = subprocess.run(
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
            "logs",
            lg.lease["id"],
            str(o.attempt),
            lg.uid,
        ],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert run.returncode == 0, run.stderr
    data = [json.loads(line) for line in run.stdout.splitlines()]
    assert data[-1]["type"] == "end" and data[0]["text"].startswith("hello")
    assert "\x1b" not in run.stdout and "\u202e" not in run.stdout and "gpc1." not in run.stdout


@pytest.mark.parametrize("fault", ["revoke", "database", "expiry", "gateway", "provider"])
def test_connected_tls_revoke_closes_without_end(h, lg, o, network, fault):
    lg.hold = True
    opened, finished = threading.Event(), threading.Event()
    seen, errors = [], []

    def consume():
        try:
            with Client(network.url, h.token, verify=network.verify) as client:
                for value in client.pod_logs(lg.lease["id"], str(o.attempt), lg.uid, follow=True):
                    seen.append(value)
                    opened.set()
        except ApiError as error:
            errors.append(error.code)
        finally:
            finished.set()

    thread = threading.Thread(target=consume)
    thread.start()
    try:
        assert opened.wait(5)
        if fault == "revoke":
            change(h, lg.lease, "revoke", key="live-log-revoke")
        elif fault == "database":
            h.db.close()
        elif fault == "expiry":
            with psycopg.connect(h.dsn) as conn:
                conn.execute(
                    "UPDATE control.cluster_sessions SET expires_at=started_at+interval '1 microsecond'"
                )
        elif fault == "gateway":
            from pathlib import Path

            Path(lg.client.app.state.log_test_key).chmod(0o644)
        else:
            lg.provider.changed = True
        start = time.monotonic()
        assert finished.wait(2)
        assert time.monotonic() - start < 2 and errors == ["LogInterrupted"]
        assert all(v["type"] != "end" for v in seen)
    finally:
        thread.join(35)
        assert not thread.is_alive()
