"""Provider control on disposable DBs; explicit fixtures for external verification."""

# ruff: noqa: F811
import hashlib
import json
from types import SimpleNamespace
from uuid import UUID, uuid4

import psycopg
import pytest
from conftest import query
from fastapi.testclient import TestClient
from gpu_platform.adapters.provider_reader import read_with_provider
from gpu_platform.application.reader_providers import ReaderProviderService
from gpu_platform.domain.models import Problem
from gpu_platform.transport.api import create_app
from test_access_leases import change, create
from test_cpu_jobs import cpu  # noqa: F401
from test_execution_objects import Upstream, o  # noqa: F401
from test_inventory_control import headers, managed, unchanged  # noqa: F401
from test_reader_provider_https import tls  # noqa: F401


class Provider:
    def __init__(self, m):
        self.binding = {
            **{k: m.cfg[k] for k in ("cluster_uid", "namespace", "namespace_uid")},
            "agent_id": m.identity["agent_id"],
            "source_id": m.identity["source_id"],
            "id": str(uuid4()),
            "epoch": str(uuid4()),
            "server": "https://127.0.0.1:6443",
            "ca_sha256": "a" * 64,
            "service_account_name": "access-reader",
            "service_account_uid": str(uuid4()),
            "token_sha256": "b" * 64,
            "contract": "restricted-reader-v1",
        }
        self.calls = 0
        self.hook = lambda: None
        self.changed = False

    def descriptor(self):
        return {
            **self.binding,
            "config_hash": hashlib.sha256(
                json.dumps(self.binding, sort_keys=True).encode()
            ).hexdigest(),
        }

    def current(self):
        if self.changed:
            raise Problem("ProviderConfigurationChanged", 503, "changed")

    def verify(self):
        self.calls += 1
        self.hook()
        return {
            "identity": "Matched",
            "scope": "Matched",
            "permission_checks": 19,
            "permission_contract": "restricted-reader-v1",
            "actual_negative_requests": False,
        }


@pytest.fixture
def p(h, managed):
    provider = Provider(managed)
    with TestClient(
        create_app(
            h.service, h.db.run, "provider-fixture-secret-at-least-32", reader_provider=provider
        )
    ) as c:
        yield SimpleNamespace(
            c=c, provider=provider, service=ReaderProviderService(h.db.uow, provider), m=managed
        )


def mutate(h, p, action, revision=0, key=None, token=None):
    return p.c.post(
        "/api/v1/reader-provider:" + action,
        json={"reason": "reviewed bounded provider"},
        headers=headers(h, key or action, revision, token),
    )


def active(h, p):
    response = mutate(h, p, "verify")
    assert response.status_code == 200, response.text
    assert response.json()["state"] == "Verified", response.text
    response = mutate(h, p, "activate", 2)
    assert response.status_code == 200, response.text
    assert response.json()["active"]
    return response.json()


def test_verified_then_active_replay_revoke_and_immutable_history(h, p):
    before = unchanged(h)
    assert p.c.get("/api/v1/reader-provider", headers=headers(h)).json()["state"] == "Unavailable"
    assert mutate(h, p, "activate").status_code == 412
    result = active(h, p)
    assert result["revision"] == 3
    assert mutate(h, p, "verify").json()["active"]
    assert p.provider.calls == 1
    assert mutate(h, p, "revoke", 3).json()["state"] == "Revoked"
    assert not mutate(h, p, "activate", 2).json()["active"]
    assert mutate(h, p, "verify", 4, "verify-again").status_code == 409
    assert unchanged(h) == before
    assert [
        r["state"]
        for r in query(h, "SELECT state FROM control.reader_provider_events ORDER BY revision")
    ] == ["Checking", "Verified", "Active", "Revoked"]
    with pytest.raises(psycopg.errors.RaiseException), psycopg.connect(h.dsn) as c:
        c.execute("DELETE FROM control.reader_provider_events")
    with pytest.raises(psycopg.errors.RaiseException), psycopg.connect(h.dsn) as c:
        c.execute("DELETE FROM control.reader_provider_epochs")


@pytest.mark.parametrize(
    "fault", ["network", "revoke-during-check", "actor-revision", "agent", "namespace", "files"]
)
def test_verification_failure_never_activates_and_network_does_not_hold_tenant_lock(h, p, fault):
    def during():
        assert p.service.status(h.operator)["state"] == "Checking"
        if fault == "network":
            raise RuntimeError("upstream secret must not persist")
        if fault == "revoke-during-check":
            assert mutate(h, p, "revoke", 1).status_code == 200
        elif fault == "actor-revision":
            query(
                h,
                "UPDATE control.principals SET revision=revision+1 WHERE subject='local-operator' RETURNING id",
            )
        elif fault == "agent":
            query(h, "UPDATE control.agents SET revision=revision+1 RETURNING id")
        elif fault == "namespace":
            query(
                h,
                "UPDATE control.inventory_scopes SET namespace_uid=%s RETURNING agent_id",
                (str(uuid4()),),
            )
        elif fault == "files":
            p.provider.changed = True

    p.provider.hook = during
    r = mutate(h, p, "verify")
    if fault == "revoke-during-check":
        assert r.status_code == 409
    else:
        assert r.status_code == 200 and r.json()["state"] == "Failed", r.text
    rows = query(h, "SELECT * FROM control.reader_providers")
    assert rows[0]["state"] in {"Failed", "Revoked"}
    history = json.dumps(
        rows + query(h, "SELECT row_to_json(a) FROM control.reader_provider_events a"), default=str
    )
    assert "upstream secret" not in history


@pytest.mark.parametrize("fault", ["expire", "agent", "namespace", "approver", "config"])
def test_active_provider_rechecks_current_authority(h, p, fault):
    active(h, p)
    lease = change(h, create(h, p.m).json(), "approve").json()
    if fault == "expire":
        query(
            h,
            "UPDATE control.reader_providers SET started_at=started_at-interval '301 seconds',expires_at=expires_at-interval '301 seconds' RETURNING id",
        )
    elif fault == "agent":
        query(h, "UPDATE control.agents SET revision=revision+1 RETURNING id")
    elif fault == "namespace":
        query(
            h,
            "UPDATE control.inventory_scopes SET namespace_uid=%s RETURNING agent_id",
            (str(uuid4()),),
        )
    elif fault == "approver":
        query(
            h,
            "UPDATE control.principals SET revision=revision+1 WHERE subject='local-operator' RETURNING id",
        )
    else:
        p.provider.binding["epoch"] = str(uuid4())
    assert not p.service.status(h.operator)["active"]
    with pytest.raises(Problem):
        p.service.require(h.token, UUID(lease["id"]))


def test_epoch_rotation_fences_stale_process_and_prevents_reactivation(h, p):
    active(h, p)
    old = Provider(p.m)
    old.binding = dict(p.provider.binding)
    stale = ReaderProviderService(h.db.uow, old)
    p.provider.binding["epoch"] = str(uuid4())
    assert not p.service.status(h.operator)["active"]
    assert mutate(h, p, "verify", 3, "rotate").json()["state"] == "Verified"
    assert mutate(h, p, "activate", 5, "activate-new").json()["active"]
    assert not stale.status(h.operator)["active"]
    with pytest.raises(Problem, match="ProviderEpochReused"):
        stale.verify(h.operator, 6, "old config", "old")


def test_revoke_still_works_if_credential_file_is_unavailable(h, p):
    active(h, p)
    p.provider.changed = True
    assert mutate(h, p, "revoke", 3).json()["state"] == "Revoked"
    assert not query(h, "SELECT 1 FROM control.reader_providers WHERE state='Active'")


def test_non_admin_cas_missing_config_and_payload_boundaries(h, p):
    assert mutate(h, p, "verify", token=h.token).status_code == 403
    assert p.provider.calls == 0
    r = h.client.get("/api/v1/reader-provider", headers=headers(h))
    assert r.status_code == 503 and r.headers["cache-control"] == "no-store"
    assert (
        p.c.post(
            "/api/v1/reader-provider:verify", json={"reason": "x"}, headers=headers(h)
        ).status_code
        == 428
    )
    assert (
        p.c.post(
            "/api/v1/reader-provider:verify",
            json={"reason": "x", "server": "https://other"},
            headers=headers(h, "extra", 0),
        ).status_code
        == 422
    )
    assert mutate(h, p, "verify", 99).status_code == 412


def test_audit_failure_rolls_back_check_before_upstream(h, p, monkeypatch):
    from gpu_platform.adapters.postgres.repositories import Operations

    def fail(*args, **kw):
        raise RuntimeError("audit unavailable")

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError):
        mutate(h, p, "verify")
    assert p.provider.calls == 0
    assert not query(h, "SELECT * FROM control.reader_providers")


def test_private_reader_requires_active_provider_and_discards_on_revoke(h, p, o):
    p.provider.get = Upstream(o).get
    with pytest.raises(Problem, match="ReaderProviderInactive"):
        read_with_provider(p.service, h.token, UUID(o.lease["id"]), o.attempt, "pods")
    active(h, p)
    before = unchanged(h)
    result = read_with_provider(p.service, h.token, UUID(o.lease["id"]), o.attempt, "pods")
    assert len(result["items"]) == 1
    upstream = Upstream(o)
    upstream.callback = lambda: mutate(h, p, "revoke", 3)
    p.provider.get = upstream.get
    with pytest.raises(Problem):
        read_with_provider(p.service, h.token, UUID(o.lease["id"]), o.attempt, "pods")
    assert unchanged(h) == before


def test_real_tls_provider_api_activation_and_restart(h, managed, tls, tmp_path):
    import socket
    import subprocess
    import sys
    import time

    import httpx
    from gpu_platform.adapters.object_provider import KubernetesObjectProvider, ProviderConfig
    from gpu_platform_client.client import Client

    tls.values.update({k: managed.cfg[k] for k in ("cluster_uid", "namespace", "namespace_uid")})
    tls.values.update(
        agent_id=managed.identity["agent_id"], source_id=managed.identity["source_id"]
    )
    provider = KubernetesObjectProvider(ProviderConfig.load(tls.values))
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    config = tmp_path / "server.json"
    config.write_text(
        json.dumps(
            {
                "profile": "local",
                "database_url": h.dsn,
                "cursor_secret": "reader-http-secret-at-least-32-bytes",
                "reader_provider": tls.values,
            }
        )
    )
    credential = tmp_path / "operator.token"
    credential.write_text(h.operator)
    credential.chmod(0o600)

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
                    if httpx.get(url + "/health/live", timeout=0.2).status_code == 200:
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

    proc = start()
    try:
        cmd = [
            sys.executable,
            "-m",
            "gpu_platform_cli.main",
            "--url",
            url,
            "--token-file",
            str(credential),
            "cluster",
            "access",
        ]
        r = subprocess.run(
            cmd + ["provider-verify", "--revision", "0", "--reason", "verified", "--key", "verify"],
            capture_output=True,
            text=True,
            timeout=40,
        )
        assert r.returncode == 0, r.stderr
        assert json.loads(r.stdout)["state"] == "Verified"
        with Client(url, h.operator) as client:
            assert client.change_reader_provider("activate", 2, "activate", "activate")["active"]
            proc.terminate()
            proc.wait(10)
            proc = start()
            assert client.reader_provider()["active"]
            assert (
                client.change_reader_provider("revoke", 3, "revoke", "revoke")["state"] == "Revoked"
            )
        assert "fixture-dedicated-reader-secret" not in r.stdout + r.stderr
        assert "fixture-dedicated-reader-secret" not in json.dumps(
            query(h, "SELECT row_to_json(p) FROM control.reader_providers p"), default=str
        )
        assert provider.verify()["identity"] == "Matched"
    finally:
        proc.terminate()
        proc.wait(10)


@pytest.mark.parametrize("fault", ["process-crash", "completion-audit"])
def test_crash_after_check_commit_cannot_restore_active_or_replay_network(h, p, monkeypatch, fault):
    from gpu_platform.adapters.postgres.repositories import Operations

    original = Operations.audit
    if fault == "process-crash":

        def crash():
            raise SystemExit(73)

        p.provider.hook = crash
        expected = SystemExit
    else:

        def fail(self, actor, project, action, target, body=None):
            if action.endswith(".complete"):
                raise RuntimeError("audit unavailable")
            return original(self, actor, project, action, target, body)

        monkeypatch.setattr(Operations, "audit", fail)
        expected = RuntimeError
    with pytest.raises(expected):
        p.service.verify(h.operator, 0, "reviewed bounded provider", "verify")
    assert p.service.status(h.operator)["state"] == "Checking"
    assert mutate(h, p, "activate", 1).status_code == 409
    assert mutate(h, p, "verify").json()["state"] == "Checking"
    assert p.provider.calls == 1
    p.provider.hook = lambda: None
    monkeypatch.setattr(Operations, "audit", original)
    assert mutate(h, p, "verify", 1, "resume").json()["state"] == "Verified"


def test_populated_execution_uids_survive_schema024_upgrade(h, o):
    from gpu_platform.adapters.postgres.database import migrate

    tables = ("execution_objects", "agent_commands", "agent_observations")
    before = {
        t: query(
            h, f"SELECT row_to_json(t) AS body FROM control.{t} t ORDER BY row_to_json(t)::text"
        )
        for t in tables
    }
    accounting = unchanged(h)
    with psycopg.connect(h.dsn) as c:
        c.execute(
            "DROP TABLE control.cluster_credentials,control.cluster_session_events,control.cluster_sessions,control.reader_provider_events,control.reader_provider_epochs,control.reader_providers"
        )
        c.execute(
            "DELETE FROM public.schema_migrations WHERE name IN ('025_reader_providers.sql','026_cluster_sessions.sql')"
        )
    migrate(h.dsn)
    migrate(h.dsn)
    after = {
        t: query(
            h, f"SELECT row_to_json(t) AS body FROM control.{t} t ORDER BY row_to_json(t)::text"
        )
        for t in tables
    }
    assert before == after
    assert unchanged(h) == accounting
    assert not query(h, "SELECT * FROM control.reader_providers")


def test_worker_build_does_not_load_reader_credentials(h):
    from gpu_platform.entrypoints.main import build

    db, app = build(
        {
            "profile": "local",
            "database_url": h.dsn,
            "cursor_secret": "worker-no-provider-read-secret-at-least-32",
            "reader_provider": {"token_file": "/must-not-be-opened"},
        },
        enable_access_issuer=False,
    )
    try:
        with TestClient(app) as client:
            assert client.get("/health/live").status_code == 200
            assert client.get("/api/v1/reader-provider", headers=headers(h)).status_code == 503
    finally:
        db.close()
