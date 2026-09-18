"""Local probe credentials only; all databases disposable, no cluster access."""

# ruff: noqa: F811
import hashlib
import json
import secrets
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from types import SimpleNamespace
from uuid import uuid4

import psycopg
import pytest
from conftest import query
from fastapi.testclient import TestClient
from gpu_platform.adapters.access_signer import AUDIENCE, LocalAccessSigner
from gpu_platform.adapters.postgres.bootstrap import ALICE
from gpu_platform.application.access_credentials import AccessCredentialService
from gpu_platform.transport.api import create_app
from test_access_leases import change, create
from test_cpu_jobs import cpu  # noqa: F401
from test_inventory_control import headers, managed, unchanged  # noqa: F401


def client(h, signer):
    return TestClient(
        create_app(
            h.service, h.db.run, "access-credential-test-secret-at-least-32", access_signer=signer
        )
    )


@pytest.fixture
def g(h, managed):
    signer = LocalAccessSigner(uuid4(), uuid4(), secrets.token_bytes(32))
    lease = change(h, create(h, managed).json(), "approve").json()
    with client(h, signer) as c:
        r = activate(h, c)
        assert r.status_code == 200, r.text
        yield SimpleNamespace(c=c, signer=signer, lease=lease)


def activate(h, c, revision=0, key="activate", token=None):
    return c.post(
        "/api/v1/access-issuer:activate",
        json={"reason": "local issuer reviewed"},
        headers=headers(h, key, revision, token),
    )


def issue(h, g, token=None, audience=AUDIENCE, extra=None):
    return g.c.post(
        f"/api/v1/cluster-access-leases/{g.lease['id']}:credential",
        json={"audience": audience, **(extra or {})},
        headers={"Authorization": "Bearer " + (token or h.token)},
    )


def probe(g, token, **kw):
    return g.c.get("/api/v1/access-probe", headers={"Authorization": "Bearer " + token}, **kw)


def test_issued_credential_current_gate_no_cache_or_accounting_side_effects(h, g):
    before = unchanged(h)
    r = issue(h, g)
    assert r.status_code == 200, r.text
    first = r.json()
    assert r.headers["cache-control"] == "no-store"
    assert first["audience"] == AUDIENCE
    second = issue(h, g).json()
    assert second["token"] != first["token"]
    result = probe(g, first["token"])
    assert result.status_code == 200, result.text
    assert result.headers["cache-control"] == "no-store"
    assert result.json()["principal_id"] == str(ALICE)
    assert result.json()["lease_id"] == g.lease["id"]
    assert unchanged(h) == before
    metadata = query(h, "SELECT * FROM control.access_credentials ORDER BY issued_at")
    assert len(metadata) == 2
    assert 0 < (metadata[0]["expires_at"] - metadata[0]["issued_at"]).total_seconds() <= 60
    history = (
        query(h, "SELECT row_to_json(a) AS body FROM control.audit a")
        + query(h, "SELECT row_to_json(a) AS body FROM control.admin_commands a")
        + metadata
    )
    text = json.dumps(history, default=str)
    assert first["token"] not in text and second["token"] not in text
    assert (
        len(
            query(h, "SELECT * FROM control.admin_commands WHERE action LIKE 'access.credential%%'")
        )
        == 0
    )
    assert not g.c.get("/api/v1/capabilities", headers=h.headers).json()["cluster_access"]
    assert (
        g.c.get("/api/v1/me", headers={"Authorization": "Bearer " + first["token"]}).status_code
        == 401
    )
    assert probe(g, h.token).status_code == 401


@pytest.mark.parametrize(
    "fault",
    ["mac", "key", "nonce", "oversize", "unicode", "other-epoch", "other-issuer", "unrecorded"],
)
def test_invalid_or_unrecorded_tokens_never_reach_consumer(h, g, fault):
    token = issue(h, g).json()["token"]
    parts = token.split(".")
    if fault == "mac":
        parts[3] = "0" * 64
        token = ".".join(parts)
    if fault == "key":
        parts[1] = "0" * 64
        token = ".".join(parts)
    if fault == "nonce":
        parts[2] = "*" * 43
        token = ".".join(parts)
    if fault == "oversize":
        token += "x" * 4096
    if fault == "unicode":
        parts[3] = "한" * 64
        token = ".".join(parts)
    if fault == "other-epoch":
        token = replace(g.signer, epoch=uuid4()).issue()
    if fault == "other-issuer":
        token = replace(g.signer, issuer_id=uuid4()).issue()
    if fault == "unrecorded":
        token = g.signer.issue()
    if fault == "unicode":
        # HTTP field values are ASCII; exercise verifier directly for malformed input.
        with pytest.raises(Exception, match="InvalidAccessCredential"):
            AccessCredentialService(h.db.uow, g.signer).authorize(
                token, lambda _: pytest.fail("consumer called")
            )
    else:
        assert probe(g, token).status_code == 401


@pytest.mark.parametrize(
    "target",
    [
        "principal",
        "membership",
        "agent",
        "approver",
        "source",
        "namespace",
        "lease-expiry",
        "revoke",
        "renew",
    ],
)
def test_current_authority_and_generation_invalidate_bearer(h, g, target):
    token = issue(h, g).json()["token"]
    if target in {"principal", "approver"}:
        subject = "alice" if target == "principal" else "local-operator"
        query(
            h,
            "UPDATE control.principals SET revision=revision+2 WHERE subject=%s RETURNING id",
            (subject,),
        )
    elif target == "membership":
        query(
            h,
            "UPDATE control.memberships SET revision=revision+2 WHERE principal_id=%s RETURNING principal_id",
            (ALICE,),
        )
    elif target == "agent":
        query(h, "UPDATE control.agents SET revision=revision+2 RETURNING id")
    elif target == "source":
        query(h, "UPDATE control.agents SET source_id=%s RETURNING id", (uuid4(),))
    elif target == "namespace":
        query(
            h,
            "UPDATE control.inventory_scopes SET namespace_uid=%s RETURNING agent_id",
            (str(uuid4()),),
        )
    elif target == "lease-expiry":
        query(
            h,
            "UPDATE control.access_leases SET expires_at=clock_timestamp()-interval '1 second' RETURNING id",
        )
    elif target == "revoke":
        assert change(h, g.lease, "revoke").status_code == 200
    else:
        new = change(h, g.lease, "renew", ttl_seconds=600).json()
        assert change(h, new, "approve", key="reapprove").status_code == 200
    assert probe(g, token).status_code in {401, 403}


def test_owner_only_current_auth_and_no_impersonation(h, g):
    assert issue(h, g, token=h.bob).status_code == 404
    assert issue(h, g, token=h.operator).status_code == 403
    assert issue(h, g, audience="kubernetes").status_code == 422
    assert issue(h, g, extra={"ttl_seconds": 3600}).status_code == 422
    token = issue(h, g).json()["token"]
    for params in ({"watch": "true"}, {"namespace": "other"}, {"selector": "all"}):
        assert probe(g, token, params=params).status_code == 400
    assert (
        g.c.get(
            "/api/v1/access-probe",
            headers={"Authorization": "Bearer " + token, "Impersonate-User": "admin"},
        ).status_code
        == 400
    )
    assert (
        g.c.get("/api/v1/secrets", headers={"Authorization": "Bearer " + token}).status_code == 404
    )
    assert (
        g.c.post(
            f"/api/v1/cluster-access-leases/{g.lease['id']}:credential",
            json={"audience": AUDIENCE},
            headers=headers(h, "no-replay", token=h.token),
        ).status_code
        == 400
    )


def test_rate_limit_is_atomic_under_concurrency(h, g):
    with ThreadPoolExecutor(max_workers=6) as pool:
        replies = list(pool.map(lambda _: issue(h, g), range(15)))
    assert sum(r.status_code == 200 for r in replies) == 10
    assert sum(r.status_code == 429 for r in replies) == 5
    assert len(query(h, "SELECT * FROM control.access_credentials")) == 10


def test_epoch_key_rotation_stale_process_restore_mismatch_and_no_reuse(h, g):
    old = issue(h, g).json()["token"]
    rotated = replace(g.signer, epoch=uuid4(), secret=secrets.token_bytes(32))
    with client(h, rotated) as c:
        newer = SimpleNamespace(c=c, signer=rotated, lease=g.lease)
        assert issue(h, newer).status_code == 503
        assert activate(h, c, 1, "rotate").status_code == 200
        assert issue(h, g).status_code == 503  # old process is fenced by current DB binding
        assert probe(g, old).status_code == 503
        assert probe(newer, old).status_code == 401
        token = issue(h, newer).json()["token"]
        assert probe(newer, token).status_code == 200
        assert activate(h, c, 1, "rotate").status_code == 200
        assert activate(h, c, 2, "same-epoch").status_code == 409
        # Restore-like DB issuer rollback while the external epoch remains current.
        query(
            h,
            "UPDATE control.access_issuers SET epoch=%s,key_id=%s RETURNING id",
            (g.signer.epoch, g.signer.key_id),
        )
        assert probe(newer, token).status_code == 503
        assert issue(h, newer).status_code == 503
    assert activate(h, g.c, 2, "old-epoch").status_code == 409


def test_expired_and_future_credential_rows_rejected(h, g):
    token = issue(h, g).json()["token"]
    for offset in (-120, 120):
        minted = g.signer.issue()
        query(
            h,
            "INSERT INTO control.access_credentials SELECT %s,lease_id,tenant_id,issuer_id,epoch,key_id,audience,lease_revision,revocation_generation,clock_timestamp()+make_interval(secs=>%s),clock_timestamp()+make_interval(secs=>%s) FROM control.access_credentials WHERE token_hash=%s RETURNING token_hash",
            (
                hashlib.sha256(minted.encode()).hexdigest(),
                offset,
                offset + 30,
                hashlib.sha256(token.encode()).hexdigest(),
            ),
        )
        assert probe(g, minted).status_code == 401
    for statement in (
        "DELETE FROM control.access_credentials",
        "UPDATE control.access_credentials SET audience='other'",
        "DELETE FROM control.access_issuer_epochs",
    ):
        with pytest.raises(psycopg.errors.RaiseException), psycopg.connect(h.dsn) as c:
            c.execute(statement)


def test_audit_failure_rolls_back_issuance_and_retry_is_new(h, g, monkeypatch):
    from gpu_platform.adapters.postgres.repositories import Operations

    original = Operations.audit

    def fail(*args, **kwargs):
        raise RuntimeError("audit unavailable")

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError, match="audit unavailable"):
        issue(h, g)
    assert not query(h, "SELECT * FROM control.access_credentials")
    monkeypatch.setattr(Operations, "audit", original)
    assert issue(h, g).status_code == 200


def test_db_failure_does_not_grant_access_or_cache_token(h, g, monkeypatch):
    from gpu_platform.adapters.postgres.access_credentials import AccessCredentials

    token = issue(h, g).json()["token"]

    def fail(*args, **kwargs):
        raise psycopg.OperationalError("injected DB outage")

    monkeypatch.setattr(AccessCredentials, "credential", fail)
    response = probe(g, token)
    assert response.status_code == 503
    assert response.headers["cache-control"] == "no-store"
    assert token not in response.text


def test_disabled_configuration_and_activation_authority(h, managed):
    lease = change(h, create(h, managed).json(), "approve").json()
    r = h.client.post(
        f"/api/v1/cluster-access-leases/{lease['id']}:credential",
        json={"audience": AUDIENCE},
        headers=h.headers,
    )
    assert r.status_code == 503 and r.headers["cache-control"] == "no-store"
    signer = LocalAccessSigner(uuid4(), uuid4(), secrets.token_bytes(32))
    with client(h, signer) as c:
        assert activate(h, c, token=h.token).status_code == 403
        assert c.get("/api/v1/access-issuer", headers=headers(h)).json()["revision"] == 0
        assert activate(h, c).status_code == 200
        query(
            h,
            "UPDATE control.principals SET policy_admin=false,revision=revision+1 WHERE subject='local-operator' RETURNING id",
        )
        assert activate(h, c).status_code == 403


def test_private_key_files_and_domain_configuration(tmp_path):
    path = tmp_path / "issuer.key"
    path.write_bytes(secrets.token_bytes(32))
    config = {"issuer_id": str(uuid4()), "epoch": str(uuid4()), "key_file": str(path)}
    path.chmod(0o600)
    signer = LocalAccessSigner.load(config)
    assert signer.verify(signer.issue())
    assert repr(signer.secret) not in repr(signer)
    path.chmod(0o644)
    with pytest.raises(ValueError):
        LocalAccessSigner.load(config)
    path.chmod(0o600)
    link = tmp_path / "link"
    link.symlink_to(path)
    with pytest.raises(OSError):
        LocalAccessSigner.load({**config, "key_file": str(link)})
    path.write_bytes(b"short")
    with pytest.raises(ValueError):
        LocalAccessSigner.load(config)
    with pytest.raises(ValueError):
        replace(signer, audience="kubernetes")


def test_activation_audit_rollback_and_same_key_concurrency(h, managed, monkeypatch):
    from gpu_platform.adapters.postgres.repositories import Operations

    signer = LocalAccessSigner(uuid4(), uuid4(), secrets.token_bytes(32))
    original = Operations.audit

    def fail(*args, **kwargs):
        raise RuntimeError("activation audit failure")

    with client(h, signer) as c:
        monkeypatch.setattr(Operations, "audit", fail)
        with pytest.raises(RuntimeError, match="activation audit failure"):
            activate(h, c)
        assert not query(h, "SELECT * FROM control.access_issuers")
        assert not query(h, "SELECT * FROM control.access_issuer_epochs")
        monkeypatch.setattr(Operations, "audit", original)
        with ThreadPoolExecutor(max_workers=4) as pool:
            replies = list(pool.map(lambda _: activate(h, c), range(4)))
        assert all(r.status_code == 200 for r in replies)
        assert len(query(h, "SELECT * FROM control.access_issuer_epochs")) == 1
        assert activate(h, c, 0, "stale").status_code == 412


def test_real_http_cli_probe_restart_and_epoch_activation(h, managed, tmp_path):
    import socket
    import subprocess
    import sys
    import time

    import httpx
    from gpu_platform_client.client import ApiError, Client

    lease = change(h, create(h, managed).json(), "approve").json()
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    keyfile = tmp_path / "issuer.key"
    keyfile.write_bytes(secrets.token_bytes(32))
    keyfile.chmod(0o600)
    issuer = {"issuer_id": str(uuid4()), "epoch": str(uuid4()), "key_file": str(keyfile)}
    config = tmp_path / "config.json"

    def configure():
        config.write_text(
            json.dumps(
                {
                    "profile": "local",
                    "database_url": h.dsn,
                    "cursor_secret": "issuer-probe-restart-secret-at-least-32",
                    "access_issuer": issuer,
                }
            )
        )

    configure()
    alice, operator = tmp_path / "alice.token", tmp_path / "operator.token"
    for path, value in ((alice, h.token), (operator, h.operator)):
        path.write_text(value)
        path.chmod(0o600)

    def start():
        server = subprocess.Popen(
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
                        return server
                except httpx.HTTPError:
                    pass
                assert server.poll() is None
                time.sleep(0.05)
            raise AssertionError("API not ready")
        except BaseException:
            server.terminate()
            server.wait(10)
            raise

    def cli(*args, admin=False):
        r = subprocess.run(
            [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                url,
                "--token-file",
                str(operator if admin else alice),
                "cluster",
                "access",
                *args,
            ],
            capture_output=True,
            text=True,
            timeout=20,
        )
        assert r.returncode == 0, r.stderr
        assert "gpa1." not in r.stdout + r.stderr
        return json.loads(r.stdout)

    server = start()
    try:
        assert not cli("issuer-show", admin=True)["active"]
        assert cli(
            "issuer-activate",
            "--revision",
            "0",
            "--reason",
            "review",
            "--key",
            "activate",
            admin=True,
        )["active"]
        grant = cli("probe", lease["id"])
        assert grant["lease_id"] == lease["id"]
        with Client(url, h.token) as api:
            issued = api.issue_access_credential(lease["id"])
            assert api.probe_access(issued["token"])["principal_id"] == str(ALICE)
            server.terminate()
            server.wait(10)
            server = start()
            assert api.probe_access(issued["token"])["lease_id"] == lease["id"]
            # Separate process with new external epoch blocks issuance before activation.
            server.terminate()
            server.wait(10)
            issuer["epoch"] = str(uuid4())
            configure()
            server = start()
            assert not cli("issuer-show", admin=True)["active"]
            with pytest.raises(ApiError) as unavailable:
                api.issue_access_credential(lease["id"])
            assert unavailable.value.status == 503
            cli(
                "issuer-activate",
                "--revision",
                "1",
                "--reason",
                "rotate",
                "--key",
                "rotate",
                admin=True,
            )
            with pytest.raises(ApiError) as stale:
                api.probe_access(issued["token"])
            assert stale.value.status == 401
            assert cli("probe", lease["id"])["lease_id"] == lease["id"]
            api.change_access_lease(
                lease["id"], "revoke", {"reason": "done"}, lease["revision"], "revoke-http"
            )
            with pytest.raises(ApiError):
                api.probe_access_lease(lease["id"])
    finally:
        server.terminate()
        server.wait(10)


@pytest.mark.parametrize("state", ["Requested", "Denied", "Revoked"])
def test_no_credential_without_current_approval(h, managed, state):
    lease = create(h, managed).json()
    if state == "Denied":
        lease = change(h, lease, "deny").json()
    elif state == "Revoked":
        lease = change(h, lease, "revoke").json()
    signer = LocalAccessSigner(uuid4(), uuid4(), secrets.token_bytes(32))
    with client(h, signer) as c:
        assert activate(h, c).status_code == 200
        scope = SimpleNamespace(c=c, signer=signer, lease=lease)
        assert issue(h, scope).status_code == 403
        assert not query(h, "SELECT * FROM control.access_credentials")


def test_credential_ttl_never_outlives_remaining_lease(h, g):
    query(
        h,
        "UPDATE control.access_leases SET expires_at=clock_timestamp()+interval '10 seconds' RETURNING id",
    )
    r = issue(h, g)
    assert r.status_code == 200, r.text
    rows = query(
        h,
        "SELECT c.issued_at,c.expires_at,l.expires_at AS lease_expiry FROM control.access_credentials c JOIN control.access_leases l ON l.id=c.lease_id",
    )
    assert rows[0]["expires_at"] == rows[0]["lease_expiry"]
    assert 0 < (rows[0]["expires_at"] - rows[0]["issued_at"]).total_seconds() <= 10


def test_authorization_and_revocation_share_authority_boundary(h, g):
    import threading
    import time

    from gpu_platform.domain.models import Problem

    token = issue(h, g).json()["token"]
    issuer = AccessCredentialService(h.db.uow, g.signer)
    entered, release, revoking = threading.Event(), threading.Event(), threading.Event()

    def consume(grant):
        entered.set()
        assert release.wait(2)
        return grant.lease_id

    def revoke():
        revoking.set()
        return change(h, g.lease, "revoke")

    with ThreadPoolExecutor(max_workers=2) as pool:
        checked = pool.submit(issuer.authorize, token, consume)
        assert entered.wait(2)
        pending = pool.submit(revoke)
        try:
            assert revoking.wait(1)
            time.sleep(0.05)
            assert not pending.done()
        finally:
            release.set()
        assert str(checked.result(5)) == g.lease["id"]
        assert pending.result(5).status_code == 200
    with pytest.raises(Problem):
        issuer.authorize(token, lambda _: pytest.fail("revoked consumer called"))
