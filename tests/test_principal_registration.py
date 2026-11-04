"""Real API/PG/OIDC and immutable administration; no pilot identity is created."""

import copy
import hashlib
import json
import socket
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from uuid import UUID, uuid4

import psycopg
import pytest
import uvicorn
from conftest import query
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.database import Database, PgUnitOfWork
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.administration import Administration
from gpu_platform.application.service import Service
from gpu_platform.entrypoints.identity import bind
from gpu_platform.transport.api import create_app
from gpu_platform_cli.main import app
from gpu_platform_client.client import Client
from test_administration import OPERATOR, headers, principal
from test_incident_driver_source_read import delegate, setup_native
from test_incident_driver_source_read import delegated as delegated
from test_incident_maintenance import maintenance_case as maintenance_case
from test_oidc_identity import oidc as oidc
from test_oidc_verifier import ISSUER, access_token, jwk, verifier
from test_oidc_verifier import signing_keys as signing_keys
from test_pilot_deployment import pilot_role_database as pilot_role_database
from test_serving_incidents import accounting
from test_serving_incidents import incident_case as incident_case
from test_user_serving_routes import route_case as route_case
from typer.testing import CliRunner


def register(h, subject="new-engineer", key="registration", **changes):
    body = dict(subject=subject, reason="TEST explicit registration")
    body.update(changes)
    return h.client.post(
        "/api/v1/principals", json=body, headers={**headers(h, key=key), "If-None-Match": "*"}
    )


def state(h):
    return {
        table: query(h, "SELECT * FROM control." + table + " ORDER BY 1")
        for table in ("principals", "memberships", "admin_commands", "audit", "external_identities")
    }


def test_registration_absence_CAS_replay_public_fields_and_no_automatic_grants(h):
    response = register(h)
    assert response.status_code == 201, response.text
    value = response.json()
    assert response.headers["etag"] == '"1"'
    assert response.headers["cache-control"] == "no-store"
    assert set(value) == {"id", "tenant_id", "subject", "disabled", "policy_admin", "revision"}
    assert value["subject"] == "new-engineer" and value["revision"] == 1
    assert not value["disabled"] and not value["policy_admin"]
    assert register(h).json() == value
    assert register(h, subject="different").status_code == 409
    assert register(h, key="another-key").status_code == 409
    pid = value["id"]
    assert query(h, "SELECT * FROM control.memberships WHERE principal_id=%s", (pid,)) == []
    assert query(h, "SELECT * FROM control.external_identities WHERE principal_id=%s", (pid,)) == []
    row = query(h, "SELECT token_hash FROM control.principals WHERE id=%s", (pid,))[0]
    assert row["token_hash"] == "unbound:" + pid and len(row["token_hash"]) != 64
    for token in (pid, row["token_hash"], "new-engineer"):
        assert (
            h.client.get("/api/v1/me", headers={"Authorization": "Bearer " + token}).status_code
            == 401
        )
    assert "token" not in response.text and "unbound:" not in response.text
    events = query(h, "SELECT * FROM control.audit WHERE action='principal.create'")
    assert len(events) == 1 and events[0]["target_id"] == UUID(pid)
    assert not events[0]["detail"]["credentials_issued"]
    with pytest.raises(psycopg.Error), psycopg.connect(h.dsn) as conn:
        conn.execute("DELETE FROM control.audit WHERE action='principal.create'")


@pytest.mark.parametrize(
    "subject", ["", " ", " leading", "trailing ", "a\nb", "a\x00b", "a" * 129, 42]
)
def test_registration_subject_validation_no_writes(h, subject):
    before = state(h)
    assert register(h, subject=subject).status_code == 422
    assert state(h) == before


@pytest.mark.parametrize("reason", ["", " ", "invalid\x00reason", "a" * 501, 42])
def test_registration_reason_validation_no_writes(h, reason):
    before = state(h)
    response = register(h, reason=reason)
    assert response.status_code == 422
    assert response.headers["cache-control"] == "no-store"
    assert state(h) == before


@pytest.mark.parametrize(
    "extra",
    [
        {"tenant_id": str(uuid4())},
        {"policy_admin": True},
        {"disabled": False},
        {"token": "TEST"},
        {"issuer": ISSUER},
        {"project_id": str(uuid4())},
    ],
)
def test_registration_rejects_caller_selected_authority_or_credentials(h, extra):
    before = state(h)
    assert register(h, **extra).status_code == 422
    assert state(h) == before


@pytest.mark.parametrize("condition,status", [(None, 428), ('"0"', 400), ('"1"', 400), ("* ", 400)])
def test_registration_requires_explicit_absence_precondition(h, condition, status):
    before = state(h)
    auth = headers(h)
    if condition is not None:
        auth["If-None-Match"] = condition
    response = h.client.post(
        "/api/v1/principals", json=dict(subject="test", reason="test"), headers=auth
    )
    assert response.status_code == status and state(h) == before


def test_registration_current_admin_and_replay_after_permission_revocation(h):
    request = dict(subject="ordinary-cannot-create", reason="TEST")
    auth = {**headers(h, token=h.token), "If-None-Match": "*"}
    assert h.client.post("/api/v1/principals", json=request, headers=auth).status_code == 403
    assert principal(h, disabled=False, admin=True).status_code == 200
    response = h.client.post("/api/v1/principals", json=request, headers=auth)
    assert response.status_code == 201
    assert principal(h, disabled=False, revision=2, key="demote").status_code == 200
    before = state(h)
    assert h.client.post("/api/v1/principals", json=request, headers=auth).status_code == 403
    assert state(h) == before


@pytest.mark.parametrize("same_key", [True, False])
def test_registration_concurrent_subject_and_key_do_not_duplicate_or_leave_orphans(h, same_key):
    def create(i):
        return register(h, key="same" if same_key else "separate-" + str(i))

    with ThreadPoolExecutor(max_workers=8) as pool:
        responses = list(pool.map(create, range(8)))
    if same_key:
        assert all(r.status_code == 201 for r in responses)
        assert all(r.json() == responses[0].json() for r in responses)
    else:
        assert sorted(r.status_code for r in responses) == [201] + [409] * 7
    assert len(query(h, "SELECT id FROM control.principals WHERE subject='new-engineer'")) == 1
    assert (
        len(query(h, "SELECT * FROM control.admin_commands WHERE action='principal.create'")) == 1
    )
    assert len(query(h, "SELECT * FROM control.audit WHERE action='principal.create'")) == 1


def test_registration_audit_failure_rolls_back_all_state(h, monkeypatch):
    before = state(h)
    original = Operations.audit

    def fail(self, *args, **kwargs):
        original(self, *args, **kwargs)
        raise RuntimeError("TEST audit transaction failure")

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError):
        register(h)
    assert state(h) == before
    monkeypatch.setattr(Operations, "audit", original)
    assert register(h).status_code == 201


def test_registration_commit_reply_loss_restart_reads_original_result(h, monkeypatch):
    original = PgUnitOfWork.commit

    def lose(self):
        original(self)
        raise RuntimeError("TEST commit reply lost")

    monkeypatch.setattr(PgUnitOfWork, "commit", lose)
    with pytest.raises(RuntimeError):
        register(h)
    committed = state(h)
    monkeypatch.setattr(PgUnitOfWork, "commit", original)
    result = Administration(h.db.uow).create_principal(
        h.operator,
        dict(subject="new-engineer", reason="TEST explicit registration"),
        "registration",
    )
    assert result["id"] == str(
        next(p for p in committed["principals"] if p["subject"] == "new-engineer")["id"]
    )
    assert state(h) == committed


def test_registration_same_subject_other_tenant_does_not_leak_or_adopt_identity(h):
    tenant, foreign = uuid4(), uuid4()
    credential = "TEST-foreign-admin"
    with psycopg.connect(h.dsn) as conn:
        conn.execute("INSERT INTO control.tenants(id) VALUES (%s)", (tenant,))
        conn.execute(
            "INSERT INTO control.principals(id,tenant_id,subject,token_hash,policy_admin) VALUES (%s,%s,'foreign',%s,true)",
            (foreign, tenant, hashlib.sha256(credential.encode()).hexdigest()),
        )
    own = register(h).json()
    result = h.client.post(
        "/api/v1/principals",
        json=dict(subject="new-engineer", reason="foreign"),
        headers={**headers(h, token=credential), "If-None-Match": "*"},
    )
    assert (
        result.status_code == 201
        and result.json()["tenant_id"] == str(tenant)
        and result.json()["id"] != own["id"]
    )
    assert (
        h.client.get("/api/v1/principals/" + result.json()["id"], headers=headers(h)).status_code
        == 404
    )


def test_official_registration_client_CLI_and_closed_contract(h, monkeypatch):
    import gpu_platform_cli.main as cli

    calls = []
    client = Client("http://testserver", h.operator)

    def request(method, path, **kwargs):
        calls.append((method, path, copy.deepcopy(kwargs)))
        response = h.client.request(
            method,
            path,
            headers={"Authorization": "Bearer " + h.operator, **kwargs.pop("headers", {})},
            **kwargs,
        )
        response.raise_for_status()
        return response.json()

    monkeypatch.setattr(client, "request", request)

    @contextmanager
    def connection(_):
        yield client

    monkeypatch.setattr(cli, "connection", connection)
    response = CliRunner().invoke(
        app,
        [
            "principal",
            "create",
            "--subject",
            "cli-user",
            "--reason",
            "TEST CLI",
            "--key",
            "cli-create",
        ],
    )
    assert response.exit_code == 0, response.output
    value = json.loads(response.stdout)
    assert value["subject"] == "cli-user" and calls[0][2]["headers"] == {
        "If-None-Match": "*",
        "Idempotency-Key": "cli-create",
    }
    with pytest.raises(ValueError):
        client.create_principal(dict(subject="bad", reason="TEST", policy_admin=True), "bad")
    assert len(calls) == 1


def test_registration_works_with_separated_API_role_but_binding_requires_database_owner(
    pilot_role_database,
):
    admin, owner, names = pilot_role_database
    tenant, actor = uuid4(), uuid4()
    token = "TEST-separated-api-role-registration"
    with psycopg.connect(owner) as conn:
        conn.execute("INSERT INTO control.tenants(id) VALUES (%s)", (tenant,))
        conn.execute(
            "INSERT INTO control.principals(id,tenant_id,subject,token_hash,policy_admin) "
            "VALUES (%s,%s,'TEST-owner-provisioned-admin',%s,true)",
            (actor, tenant, hashlib.sha256(token.encode()).hexdigest()),
        )
    api = admin + " user=" + names["api"]
    db = Database(api)
    try:
        manager = Administration(db.uow)
        result = manager.create_principal(
            token, dict(subject="등록사용자", reason="TEST separated roles"), "new-principal"
        )
        assert result["tenant_id"] == str(tenant) and not result["policy_admin"]
        with pytest.raises(ValueError, match="requires the database owner"):
            bind(api, ISSUER, "external-registered-user", UUID(result["id"]), actor, "TEST denied")
        assert bind(
            owner, ISSUER, "external-registered-user", UUID(result["id"]), actor, "TEST owner"
        )["created"]
        assert (
            manager.create_principal(
                token, dict(subject="등록사용자", reason="TEST separated roles"), "new-principal"
            )
            == result
        )
    finally:
        db.close()


def test_actual_CLI_HTTP_OIDC_registration_and_replay_no_token_output(
    h, oidc, signing_keys, tmp_path
):
    client, _ = oidc
    raw = access_token(signing_keys[0], overrides=dict(sub="admin"))
    token = tmp_path / "operator.token"
    token.write_text(raw)
    token.chmod(0o600)
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(client.app, access_log=False, log_level="error"))
        thread = threading.Thread(target=server.run, kwargs=dict(sockets=[listener]), daemon=True)
        thread.start()
        try:
            end = time.monotonic() + 5
            while not server.started and time.monotonic() < end:
                time.sleep(0.01)
            assert server.started
            argv = [
                sys.executable,
                "-m",
                "gpu_platform_cli.main",
                "--url",
                "http://127.0.0.1:" + str(listener.getsockname()[1]),
                "--token-file",
                str(token),
                "principal",
                "create",
                "--subject",
                "actual-cli-user",
                "--key",
                "actual-cli",
                "--reason",
                "TEST actual CLI registration",
            ]
            results = []
            for _ in range(2):
                result = subprocess.run(argv, capture_output=True, text=True, timeout=20)
                assert result.returncode == 0, result.stderr
                assert raw not in result.stdout + result.stderr
                results.append(json.loads(result.stdout))
            assert results[0] == results[1] and results[0]["subject"] == "actual-cli-user"
            assert not results[0]["policy_admin"]
            assert (
                len(query(h, "SELECT id FROM control.audit WHERE action='principal.create'")) == 1
            )
        finally:
            server.should_exit = True
            thread.join(timeout=5)
            assert not thread.is_alive()


def test_registered_principal_needs_owner_binding_and_explicit_role_for_independent_review(
    h, delegated, monkeypatch, signing_keys
):
    from gpu_platform_agent import incident_driver as native
    from gpu_platform_evidence import digest

    f = delegated
    before = accounting(h)
    for i in range(2):
        delegate(h, f, i)
    params = setup_native(h, f, monkeypatch)
    journals = []
    for path, binding, key, remote in params:
        journals.append(native.probe(path, binding, key, remote, create=True))
    receipt = f["driver"].retain(
        h.operator,
        f["case"]["row"]["id"],
        dict(journals=journals, reason="TEST source-only retention"),
        f["case"]["revision"],
        "retain-for-registered-reviewer",
    )
    response = register(h, subject="independent-reviewer")
    assert response.status_code == 201
    pid = UUID(response.json()["id"])
    v = verifier([jwk(signing_keys[0])])
    db = Database(h.dsn, identity_verifier=v)
    service = Service(db.uow)
    request = dict(
        probe_id=receipt["id"],
        receipt_sha256=digest(receipt),
        reason="TEST separate current reviewer",
    )
    path = f"/api/v1/user-serving-deployments/{f['case']['row']['id']}/incident/driver-probe:review"
    auth = {
        "Authorization": "Bearer "
        + access_token(
            signing_keys[0],
            overrides=dict(sub="external-reviewer", policy_admin=True, roles=["admin"]),
        ),
        "If-Match": '"' + str(f["case"]["revision"]) + '"',
        "Idempotency-Key": "independent-review",
    }
    try:
        with TestClient(
            create_app(service, db.run, "TEST-registration-cursor-at-least-32-bytes")
        ) as client:
            assert client.post(path, json=request, headers=auth).status_code == 401
            assert bind(h.dsn, ISSUER, "external-reviewer", pid, OPERATOR, "TEST owner binding")[
                "created"
            ]
            assert client.get("/api/v1/me", headers=auth).status_code == 200
            assert client.post(path, json=request, headers=auth).status_code == 403
            assert (
                principal(
                    h, target=pid, disabled=False, admin=True, key="reviewer-role"
                ).status_code
                == 200
            )
            reviewed = client.post(path, json=request, headers=auth)
            assert reviewed.status_code == 200, reviewed.text
            assert reviewed.json()["state"] == "DriverProbeReviewed" and reviewed.json()[
                "reviewer_id"
            ] == str(pid)
            assert client.post(path, json=request, headers=auth).json() == reviewed.json()
            assert (
                principal(
                    h, target=pid, disabled=False, admin=False, revision=2, key="reviewer-demotion"
                ).status_code
                == 200
            )
            assert client.post(path, json=request, headers=auth).status_code == 403
        # The registering/contributing administrator still cannot review itself.
        assert (
            h.client.post(
                path,
                json=request,
                headers={**headers(h, key="self-review", revision=f["case"]["revision"])},
            ).status_code
            == 409
        )
    finally:
        db.close()
    assert accounting(h) == before
