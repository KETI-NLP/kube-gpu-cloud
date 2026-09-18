"""Separate cluster tokens, provisioning crash boundaries, and bounded reader API."""

# ruff: noqa: F811
import json
import secrets
from dataclasses import replace
from types import SimpleNamespace
from uuid import UUID, uuid4

import psycopg
import pytest
from conftest import query
from fastapi.testclient import TestClient
from gpu_platform.adapters.access_signer import LocalAccessSigner
from gpu_platform.adapters.cluster_reader import read_cluster_snapshot
from gpu_platform.adapters.cluster_signer import AUDIENCE, LocalClusterSigner
from gpu_platform.application.cluster_sessions import ClusterSessionService
from gpu_platform.domain.models import Problem
from gpu_platform.transport.api import create_app
from test_access_leases import change, create, values
from test_cpu_jobs import cpu  # noqa: F401
from test_execution_objects import Upstream, o  # noqa: F401
from test_inventory_control import headers, managed, unchanged  # noqa: F401
from test_reader_provider_https import tls  # noqa: F401
from test_reader_providers import active, p  # noqa: F401


def app(h, signer, provider, probe=None):
    return create_app(
        h.service,
        h.db.run,
        "cluster-session-secret-at-least-32",
        cluster_signer=signer,
        cluster_reader=read_cluster_snapshot,
        reader_provider=provider,
        access_signer=probe,
    )


@pytest.fixture
def c(h, p):
    active(h, p)
    signer = LocalClusterSigner(uuid4(), uuid4(), secrets.token_bytes(32))
    lease = change(h, create(h, p.m).json(), "approve").json()
    with TestClient(app(h, signer, p.provider)) as client:
        r = client.post(
            "/api/v1/cluster-issuer:activate",
            json={"reason": "separate issuer"},
            headers=headers(h, "cluster-issuer", 0),
        )
        assert r.status_code == 200, r.text
        yield SimpleNamespace(
            client=client,
            signer=signer,
            p=p,
            lease=lease,
            service=ClusterSessionService(h.db.uow, signer, p.provider),
        )


def provision(h, c, revision=0, key="provision", token=None, **body):
    return c.client.post(
        f"/api/v1/cluster-access-leases/{c.lease['id']}/session:provision",
        json={"lease_revision": c.lease["revision"], "reason": "owner requested", **body},
        headers=headers(h, key, revision, token or h.token),
    )


def issue(h, c, token=None, audience=AUDIENCE, **kw):
    return c.client.post(
        f"/api/v1/cluster-access-leases/{c.lease['id']}:cluster-credential",
        json={"audience": audience},
        headers={"Authorization": "Bearer " + (token or h.token)},
        **kw,
    )


def status(h, c, token=None):
    return c.client.get(
        f"/api/v1/cluster-access-leases/{c.lease['id']}/session",
        headers={"Authorization": "Bearer " + (token or h.token)},
    )


def snapshot(c, o, credential, resource="pods", **kw):
    return c.client.get(
        f"/api/v1/cluster-reader/{c.lease['id']}/attempts/{o.attempt}/{resource}",
        headers={"Authorization": "Bearer " + credential},
        **kw,
    )


def ready(h, c):
    r = provision(h, c)
    assert r.status_code == 200 and r.json()["active"], r.text
    return issue(h, c).json()["token"]


def test_owner_provisions_then_issues_bound_token_and_replay_has_no_io(h, c, o):
    before = unchanged(h)
    assert issue(h, c).status_code == 403
    c.p.provider.get = Upstream(o).get
    credential = ready(h, c)
    assert credential.startswith("gpc1.")
    assert provision(h, c).json()["active"] and c.p.provider.calls == 2
    data = snapshot(c, o, credential)
    assert data.status_code == 200 and len(data.json()["items"]) == 1, data.text
    assert data.headers["cache-control"] == "no-store"
    assert "private-" not in data.text and "spec" not in data.text
    detail = c.client.get(
        f"/api/v1/cluster-access-leases/{c.lease['id']}", headers=h.headers
    ).json()
    assert detail["credentials_available"] and detail["provisioning_state"] == "Active"
    assert not status(h, c, h.operator).json()["credentials_available"]
    assert (
        c.client.get("/api/v1/me", headers={"Authorization": "Bearer " + credential}).status_code
        == 401
    )
    assert c.client.get(
        "/api/v1/access-probe", headers={"Authorization": "Bearer " + credential}
    ).status_code in (401, 503)
    history = (
        query(h, "SELECT row_to_json(t) FROM control.cluster_credentials t")
        + query(h, "SELECT row_to_json(t) FROM control.audit t")
        + query(h, "SELECT row_to_json(t) FROM control.admin_commands t")
    )
    assert credential not in json.dumps(history, default=str)
    record = query(h, "SELECT * FROM control.cluster_credentials")[0]
    assert 0 < (record["expires_at"] - record["issued_at"]).total_seconds() <= 60
    assert unchanged(h) == before
    for table in ("cluster_credentials", "cluster_session_events"):
        with pytest.raises(psycopg.errors.RaiseException), psycopg.connect(h.dsn) as db:
            db.execute("DELETE FROM control." + table)
    assert change(h, c.lease, "revoke").status_code == 200
    assert snapshot(c, o, credential).status_code == 403
    assert not provision(h, c).json()["active"]


@pytest.mark.parametrize(
    "fault",
    ["network", "provider-revoke", "member", "lease-revoke", "issuer-rotate", "files", "proof"],
)
def test_provision_failure_never_activates_and_does_not_hold_authority_lock(h, c, fault):
    def during():
        assert status(h, c).json()["state"] == "Provisioning"
        if fault == "network":
            raise RuntimeError("private-upstream-secret")
        if fault == "provider-revoke":
            from test_reader_providers import mutate

            assert mutate(h, c.p, "revoke", 3).status_code == 200
        elif fault == "member":
            query(h, "UPDATE control.memberships SET revision=revision+1 RETURNING principal_id")
        elif fault == "lease-revoke":
            assert change(h, c.lease, "revoke").status_code == 200
        elif fault == "issuer-rotate":
            query(
                h,
                "UPDATE control.access_issuers SET epoch=%s WHERE audience=%s RETURNING id",
                (uuid4(), AUDIENCE),
            )
        elif fault == "files":
            c.p.provider.changed = True

    c.p.provider.hook = during
    if fault == "proof":
        c.p.provider.verify = lambda: {"identity": "Matched"}
    result = provision(h, c)
    assert result.status_code == 200 and not result.json()["active"], result.text
    assert query(h, "SELECT state FROM control.cluster_sessions")[0]["state"] == "Failed"
    assert issue(h, c).status_code in (403, 503)
    assert "private-upstream-secret" not in json.dumps(
        query(h, "SELECT row_to_json(t) FROM control.cluster_session_events t"), default=str
    )


@pytest.mark.parametrize("fault", ["crash", "audit"])
def test_crash_or_completion_audit_failure_leaves_provisioning_and_new_key_recovers(
    h, c, monkeypatch, fault
):
    from gpu_platform.adapters.postgres.repositories import Operations

    original = Operations.audit
    if fault == "crash":

        def crash():
            raise SystemExit("fixture crash")

        c.p.provider.hook = crash
    else:

        def audit(self, *args, **kwargs):
            if args[2].endswith(".complete"):
                raise RuntimeError("fixture audit failure")
            return original(self, *args, **kwargs)

        monkeypatch.setattr(Operations, "audit", audit)
    with pytest.raises(SystemExit if fault == "crash" else RuntimeError):
        c.service.provision(
            h.token, UUID(c.lease["id"]), 0, c.lease["revision"], "owner requested", "provision"
        )
    assert status(h, c).json()["state"] == "Provisioning"
    assert provision(h, c).json()["state"] == "Provisioning" and c.p.provider.calls == 2
    assert issue(h, c).status_code == 403
    monkeypatch.setattr(Operations, "audit", original)
    c.p.provider.hook = lambda: None
    assert provision(h, c, 1, "retry").json()["active"]


@pytest.mark.parametrize(
    "fault",
    [
        "expire",
        "member",
        "principal",
        "agent",
        "namespace",
        "approver",
        "provider",
        "issuer",
        "session",
        "credential",
    ],
)
def test_current_generation_and_authority_required_after_issue(h, c, fault):
    credential = ready(h, c)
    if fault == "expire":
        query(
            h,
            "UPDATE control.cluster_sessions SET started_at=started_at-interval '1 hour',expires_at=expires_at-interval '1 hour' RETURNING lease_id",
        )
    elif fault in ("member", "agent"):
        table = "memberships" if fault == "member" else "agents"
        query(h, "UPDATE control." + table + " SET revision=revision+1 RETURNING revision")
    elif fault in ("principal", "approver"):
        query(
            h,
            "UPDATE control.principals SET revision=revision+1 WHERE subject=%s RETURNING id",
            ("alice" if fault == "principal" else "local-operator",),
        )
    elif fault == "namespace":
        query(
            h,
            "UPDATE control.inventory_scopes SET namespace_uid=%s RETURNING agent_id",
            (str(uuid4()),),
        )
    elif fault == "provider":
        query(h, "UPDATE control.reader_providers SET revision=revision+1 RETURNING id")
    elif fault == "issuer":
        query(
            h,
            "UPDATE control.access_issuers SET epoch=%s WHERE audience=%s RETURNING id",
            (uuid4(), AUDIENCE),
        )
    elif fault == "session":
        assert provision(h, c, 2, "reprovision").json()["active"]
    else:
        # One statement timestamp keeps the fixture duration exactly 60 seconds.
        credential = c.signer.issue()
        query(
            h,
            "INSERT INTO control.cluster_credentials SELECT %s,tenant_id,lease_id,session_revision,statement_timestamp()-interval '120 seconds',statement_timestamp()-interval '60 seconds' FROM control.cluster_credentials LIMIT 1 RETURNING token_hash",
            (c.signer.verify(credential),),
        )

    with pytest.raises(Problem):
        c.service.authorize(credential, UUID(c.lease["id"]))


@pytest.mark.parametrize("fault", ["lease", "provider", "session"])
def test_revocation_or_reprovision_during_upstream_discards_buffer(h, c, o, fault):
    up = Upstream(o)
    c.p.provider.get = up.get
    credential = ready(h, c)

    def during():
        if fault == "lease":
            assert change(h, c.lease, "revoke").status_code == 200
        elif fault == "provider":
            from test_reader_providers import mutate

            assert mutate(h, c.p, "revoke", 3).status_code == 200
        else:
            assert provision(h, c, 2, "during").json()["active"]

    up.callback = during
    r = snapshot(c, o, credential)
    assert r.status_code in (401, 403, 503) and "items" not in r.json()


def test_owner_only_audiences_input_boundaries_and_missing_configuration(h, c, o):
    assert provision(h, c, token=h.operator).status_code == 403
    assert provision(h, c, token=h.bob).status_code == 404
    assert provision(h, c, lease_revision=1).status_code == 412
    credential = ready(h, c)
    c.p.provider.get = Upstream(o).get
    assert issue(h, c, token=h.operator).status_code == 403
    assert issue(h, c, token=h.bob).status_code == 404
    assert issue(h, c, audience="gpu-platform:access-probe:v1").status_code == 422
    assert snapshot(c, o, h.token).status_code == 401
    probe = LocalAccessSigner(uuid4(), uuid4(), secrets.token_bytes(32))
    assert snapshot(c, o, probe.issue()).status_code == 401
    for resource in ("secrets", "configmaps", "nodes"):
        assert snapshot(c, o, credential, resource).status_code == 422
    assert snapshot(c, o, credential, params={"watch": "true"}).status_code == 400
    r = c.client.get(
        f"/api/v1/cluster-reader/{c.lease['id']}/attempts/{o.attempt}/pods",
        headers={"Authorization": "Bearer " + credential, "Impersonate-User": "operator"},
    )
    assert r.status_code == 400
    with TestClient(app(h, None, None)) as empty:
        r = empty.post(
            f"/api/v1/cluster-access-leases/{c.lease['id']}:cluster-credential",
            json={"audience": AUDIENCE},
            headers=h.headers,
        )
        assert r.status_code == 503
    assert issue(h, c).headers["cache-control"] == "no-store"


def test_rate_limit_idempotency_and_cas(h, c):
    ready(h, c)
    for _ in range(9):
        assert issue(h, c).status_code == 200
    assert issue(h, c).status_code == 429
    assert provision(h, c, 0, "stale").status_code == 412
    for rev in (2, 4, 6, 8):
        assert provision(h, c, rev, "new-" + str(rev)).json()["active"]
    assert provision(h, c, 10, "limit").status_code == 429
    assert provision(h, c, 8, "new-8").json()["active"]


def test_signer_files_domain_separation_and_configuration(tmp_path, h):
    file = tmp_path / "cluster.key"
    file.write_bytes(secrets.token_bytes(32))
    file.chmod(0o600)
    values = {"issuer_id": str(uuid4()), "epoch": str(uuid4()), "key_file": str(file)}
    signer = LocalClusterSigner.load(values)
    token = signer.issue()
    assert signer.verify(token)
    assert str(file) not in repr(signer) and signer.secret.hex() not in repr(signer)
    probe = LocalAccessSigner(signer.issuer_id, signer.epoch, signer.secret)
    with pytest.raises(Problem):
        probe.verify(token)
    with pytest.raises(Problem):
        signer.verify(probe.issue())
    for cluster in (
        signer,
        replace(signer, issuer_id=uuid4()),
        replace(signer, epoch=uuid4()),
        replace(signer, secret=secrets.token_bytes(32)),
    ):
        with pytest.raises(ValueError):
            app(h, cluster, None, probe)
    file.write_bytes(secrets.token_bytes(32))
    with pytest.raises(Problem):
        signer.verify(token)
    file.unlink()
    with pytest.raises(Problem):
        signer.binding()


def test_same_project_owner_isolation_and_explicit_project_profile(h, c, o):
    from gpu_platform.adapters.postgres.bootstrap import BOB, TENANT

    query(
        h,
        "INSERT INTO control.memberships(tenant_id,project_id,principal_id,role) VALUES (%s,%s,%s,'researcher') RETURNING principal_id",
        (TENANT, h.project, BOB),
    )
    c.p.provider.get = Upstream(o).get
    alice = ready(h, c)
    for profile in ("workload-observer", "project-observer"):
        lease = change(
            h,
            create(
                h, c.p.m, key=profile, token=h.bob, body={**values(h, c.p.m), "profile": profile}
            ).json(),
            "approve",
            key=profile + "-approve",
        ).json()
        bob = SimpleNamespace(**{**vars(c), "lease": lease})
        assert provision(h, bob, key=profile + "-provision", token=h.bob).json()["active"]
        token = issue(h, bob, token=h.bob).json()["token"]
        assert snapshot(bob, o, alice).status_code == 403
        r = snapshot(bob, o, token)
        assert r.status_code == (404 if profile == "workload-observer" else 200), r.text


def test_concurrent_replay_and_cas_do_not_duplicate_provision_io(h, c):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    entered, finish = Event(), Event()

    def wait():
        entered.set()
        assert finish.wait(5)

    c.p.provider.hook = wait
    with ThreadPoolExecutor(max_workers=1) as pool:
        task = pool.submit(
            c.service.provision,
            h.token,
            UUID(c.lease["id"]),
            0,
            c.lease["revision"],
            "owner requested",
            "provision",
        )
        try:
            assert entered.wait(5)
            assert provision(h, c).json()["state"] == "Provisioning"
            assert provision(h, c, key="different").status_code == 412
            assert issue(h, c).status_code == 403
        finally:
            finish.set()
        assert task.result()["active"]
    assert c.p.provider.calls == 2


@pytest.mark.parametrize("reuse", ["id", "key", "epoch"])
def test_issuer_domains_cannot_share_historical_database_bindings(h, c, reuse):
    from gpu_platform.application.access_credentials import AccessCredentialService

    signer = LocalAccessSigner(
        c.signer.issuer_id if reuse == "id" else uuid4(),
        c.signer.epoch if reuse == "epoch" else uuid4(),
        c.signer.secret if reuse == "key" else secrets.token_bytes(32),
    )
    with pytest.raises(Problem, match="AccessIssuerDomainConflict"):
        AccessCredentialService(h.db.uow, signer).activate(
            h.operator, 1 if reuse == "id" else 0, "separate domains", "probe-conflict"
        )


def test_epoch_rotation_rejects_stale_tokens_and_requires_new_provision(h, c, o):
    from gpu_platform.application.access_credentials import AccessCredentialService

    c.p.provider.get = Upstream(o).get
    old = ready(h, c)
    signer = replace(c.signer, epoch=uuid4(), secret=secrets.token_bytes(32))
    AccessCredentialService(h.db.uow, signer).activate(h.operator, 1, "rotate", "rotate")
    assert not status(h, c).json()["active"]
    assert snapshot(c, o, old).status_code == 503
    with TestClient(app(h, signer, c.p.provider)) as client:
        new = SimpleNamespace(**{**vars(c), "client": client, "signer": signer})
        assert issue(h, new).status_code == 403
        assert provision(h, new, 2, "new-generation").json()["active"]
        fresh = issue(h, new).json()["token"]
        assert snapshot(new, o, old).status_code == 401
        assert snapshot(new, o, fresh).status_code == 200
        assert issue(h, c).status_code == 503
        with pytest.raises(Problem):
            AccessCredentialService(h.db.uow, c.signer).activate(
                h.operator, 2, "rollback", "rollback"
            )


def test_populated_schema025_provider_and_execution_history_survive_upgrade(h, c, o):
    from gpu_platform.adapters.postgres.database import migrate

    tables = (
        "reader_providers",
        "reader_provider_epochs",
        "reader_provider_events",
        "access_issuers",
        "access_issuer_epochs",
        "access_leases",
        "access_lease_events",
        "execution_objects",
        "agent_commands",
        "agent_observations",
    )
    before = {
        name: query(h, "SELECT row_to_json(t) AS row FROM control." + name + " t")
        for name in tables
    }
    accounting = unchanged(h)
    with psycopg.connect(h.dsn) as db:
        db.execute(
            "DROP TABLE control.cluster_credentials,control.cluster_session_events,control.cluster_sessions"
        )
        db.execute("DELETE FROM public.schema_migrations WHERE name='026_cluster_sessions.sql'")
    migrate(h.dsn)
    migrate(h.dsn)
    after = {
        name: query(h, "SELECT row_to_json(t) AS row FROM control." + name + " t")
        for name in tables
    }
    assert before == after and unchanged(h) == accounting
    assert query(h, "SELECT count(*) AS n FROM control.cluster_sessions")[0]["n"] == 0
    assert provision(h, c).json()["active"]


def test_db_failure_during_read_returns_no_buffer(h, c, o, monkeypatch):
    c.p.provider.get = Upstream(o).get
    credential = ready(h, c)

    def broken():
        raise psycopg.OperationalError("private database detail")

    monkeypatch.setattr(c.service, "uow", broken)
    with pytest.raises(psycopg.OperationalError):
        read_cluster_snapshot(c.service, credential, UUID(c.lease["id"]), o.attempt, "pods")


def test_worker_does_not_load_cluster_key(h):
    from gpu_platform.entrypoints.main import build

    db, _ = build(
        {
            "profile": "local",
            "database_url": h.dsn,
            "cursor_secret": "worker-local-secret-with-at-least-32-bytes",
            "cluster_issuer": {
                "issuer_id": str(uuid4()),
                "epoch": str(uuid4()),
                "key_file": "/missing/key",
            },
        },
        enable_access_issuer=False,
    )
    db.close()


def test_real_tls_api_cli_restart_and_revocation(h, o, tmp_path, tls):
    import socket
    import subprocess
    import sys
    import time

    import httpx
    from gpu_platform_client.client import ApiError, Client

    tls.values.update({k: o.m.cfg[k] for k in ("cluster_uid", "namespace", "namespace_uid")})
    tls.values.update(agent_id=o.m.identity["agent_id"], source_id=o.m.identity["source_id"])
    tls.snapshot = Upstream(o).get
    keyfile = tmp_path / "cluster.key"
    keyfile.write_bytes(secrets.token_bytes(32))
    keyfile.chmod(0o600)
    cluster = {"issuer_id": str(uuid4()), "epoch": str(uuid4()), "key_file": str(keyfile)}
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
                "cursor_secret": "cluster-http-secret-at-least-32-bytes",
                "reader_provider": tls.values,
                "cluster_issuer": cluster,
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

    def cli(*args):
        r = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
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

    proc = start()
    try:
        with Client(url, h.operator) as admin, Client(url, h.token) as user:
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
            admin.change_access_lease(
                o.lease["id"], "revoke", {"reason": "revoke"}, o.lease["revision"], "revoke"
            )
            with pytest.raises(ApiError) as exc:
                user.cluster_snapshot(credential, o.lease["id"], str(o.attempt), "pods")
            assert exc.value.status == 403
            assert not cli("session-show", o.lease["id"])["active"]
            assert all(
                header == "Bearer fixture-dedicated-reader-secret" for _, _, header in tls.calls
            )
    finally:
        proc.terminate()
        proc.wait(10)


def test_job_snapshot_and_unregistered_token(h, c, o):
    import copy

    up = Upstream(o)

    def get(path):
        if path.startswith("/apis/batch/v1/"):
            job = copy.deepcopy(up.api.job)
            job.update(kind="Job", apiVersion="batch/v1")
            job["metadata"]["namespace"] = up.cfg["namespace"]
            job["status"] = {"active": 1, "succeeded": 0, "private": "hidden"}
            return {"kind": "JobList", "apiVersion": "batch/v1", "items": [job], "metadata": {}}
        return up.get(path)

    c.p.provider.get = get
    token = ready(h, c)
    r = snapshot(c, o, token, "jobs")
    assert r.status_code == 200 and len(r.json()["items"]) == 1, r.text
    assert r.json()["items"][0]["status"] == {"active": 1, "succeeded": 0}
    assert "spec" not in r.text and "hidden" not in r.text
    assert snapshot(c, o, c.signer.issue()).status_code == 401
    response = c.client.post(
        f"/api/v1/cluster-access-leases/{c.lease['id']}:cluster-credential",
        json={"audience": AUDIENCE},
        headers={**h.headers, "Idempotency-Key": "no-cache"},
    )
    assert response.status_code == 400 and response.headers["cache-control"] == "no-store"


@pytest.mark.parametrize(
    "fault", ["prefix", "mac", "nonce", "unicode", "length", "issuer", "epoch"]
)
def test_cluster_token_crypto_boundary(fault):
    signer = LocalClusterSigner(uuid4(), uuid4(), secrets.token_bytes(32))
    token = signer.issue()
    if fault == "prefix":
        token = "gpa1" + token[4:]
    elif fault == "mac":
        token = token[:-1] + ("a" if token[-1] != "a" else "b")
    elif fault == "nonce":
        token = token[:70] + "!" + token[71:]
    elif fault == "unicode":
        token = "가" * 178
    elif fault == "length":
        token += "x"
    elif fault == "issuer":
        token = replace(signer, issuer_id=uuid4()).issue()
    else:
        token = replace(signer, epoch=uuid4()).issue()
    with pytest.raises(Problem):
        signer.verify(token)


def test_issuance_retains_original_binding_after_session_reprovision(h, c):
    first = ready(h, c)
    original = query(h, "SELECT body FROM control.cluster_session_events WHERE state='Active'")[0][
        "body"
    ]
    assert original["issuer"] == c.signer.binding()
    assert original["provider_id"] == c.p.provider.descriptor()["id"]
    assert original["provider_hash"] == c.p.provider.descriptor()["config_hash"]
    assert provision(h, c, 2, "next-session").json()["active"]
    assert (
        query(h, "SELECT body FROM control.cluster_session_events WHERE revision=2")[0]["body"]
        == original
    )
    rows = query(
        h,
        "SELECT e.body FROM control.cluster_credentials c JOIN control.cluster_session_events e ON e.tenant_id=c.tenant_id AND e.lease_id=c.lease_id AND e.revision=c.session_revision WHERE c.token_hash=%s",
        (c.signer.verify(first),),
    )
    assert rows[0]["body"] == original
