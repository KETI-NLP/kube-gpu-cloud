from concurrent.futures import ThreadPoolExecutor
from uuid import UUID

import psycopg
import pytest
from conftest import assert_all_migrations_applied, query
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.bootstrap import ALICE, BOB
from gpu_platform.adapters.postgres.database import Database, migrate
from gpu_platform.application.request_credential import request_credential
from gpu_platform.application.service import Service
from gpu_platform.domain.models import Problem
from gpu_platform.entrypoints.identity import bind
from gpu_platform.entrypoints.main import build
from gpu_platform.transport.api import create_app
from test_administration import membership, principal
from test_agent_transport import register
from test_oidc_verifier import ISSUER, access_token, jwk, signing_keys, verifier

OPERATOR = UUID("11111111-1111-4111-8111-111111111115")
signing_keys = signing_keys  # re-export fixture


@pytest.fixture
def oidc(h, signing_keys):
    v = verifier([jwk(signing_keys[0])])
    for subject, pid in [("external-alice", ALICE), ("external-bob", BOB), ("admin", OPERATOR)]:
        bind(h.dsn, ISSUER, subject, pid, OPERATOR, "acceptance binding")
    db = Database(h.dsn, identity_verifier=v)
    service = Service(db.uow)
    app = create_app(service, db.run, "oidc-acceptance-cursor-secret-over-32")
    with TestClient(app) as client:
        yield client, service
    db.close()


def auth(signing_keys, subject="external-alice", **claims):
    return {
        "Authorization": "Bearer "
        + access_token(signing_keys[0], overrides={"sub": subject, **claims})
    }


def test_oidc_me_project_and_no_local_fallback(h, oidc, signing_keys):
    client, service = oidc
    headers = auth(signing_keys)
    me = client.get("/api/v1/me", headers=headers)
    assert me.status_code == 200, me.text
    assert me.json()["id"] == str(ALICE) and me.json()["auth_mode"] == "oidc-access-token"
    caps = client.get("/api/v1/capabilities", headers=headers).json()
    assert caps["oidc"] and caps["auth_mode"] == "oidc-access-token"
    assert [p["id"] for p in client.get("/api/v1/projects", headers=headers).json()["items"]] == [
        h.project
    ]
    for bad in (h.headers, auth(signing_keys, "unbound"), {}):
        response = client.get("/api/v1/me", headers=bad)
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "Bearer"
    assert client.get("/health/live").status_code == 200
    assert request_credential.get() is None
    with pytest.raises(Problem):
        service.me(headers["Authorization"][7:])  # no out-of-request credential reuse


def test_database_permissions_and_replay_revalidated(h, oidc, signing_keys):
    client, _ = oidc
    headers = {
        **auth(signing_keys, roles=["admin"], policy_admin=True),
        "Idempotency-Key": "oidc-job",
    }
    body = {"project_id": h.project}
    result = client.post("/api/v1/workloads", json=body, headers=headers)
    assert result.status_code == 202, result.text
    assert client.post("/api/v1/workloads", json=body, headers=headers).json() == result.json()
    workload = result.json()["workload_id"]
    assert (
        client.get(
            f"/api/v1/workloads/{workload}", headers=auth(signing_keys, "external-bob")
        ).status_code
        == 404
    )
    assert client.get("/api/v1/principals", headers=headers).status_code == 403
    assert membership(h).status_code == 200
    assert client.post("/api/v1/workloads", json=body, headers=headers).status_code == 404
    assert principal(h).status_code == 200
    assert client.get("/api/v1/me", headers=headers).status_code == 401


def test_oidc_operator_can_revoke_and_machine_audiences_stay_separate(
    h, oidc, signing_keys, tmp_path
):
    client, _ = oidc
    _, identity, credential, _ = register(h, tmp_path)
    path = "/api/v1/agents/" + identity["agent_id"] + "/commands"
    machine = {"Authorization": "Bearer " + credential}
    assert client.get(path, headers=machine).status_code == 200
    assert client.get("/api/v1/me", headers=machine).status_code == 401
    assert client.get(path, headers=auth(signing_keys)).status_code == 401
    response = client.patch(
        f"/api/v1/principals/{ALICE}",
        json={"disabled": True, "policy_admin": False, "reason": "OIDC admin revoke"},
        headers={**auth(signing_keys, "admin"), "Idempotency-Key": "disable", "If-Match": '"1"'},
    )
    assert response.status_code == 200, response.text
    assert client.get("/api/v1/me", headers=auth(signing_keys)).status_code == 401


def test_concurrent_requests_never_share_identity(h, oidc, signing_keys):
    client, _ = oidc

    def read(index):
        subject, expected = ("external-alice", ALICE) if index % 2 else ("external-bob", BOB)
        result = client.get("/api/v1/me", headers=auth(signing_keys, subject))
        assert result.status_code == 200 and result.json()["id"] == str(expected)

    with ThreadPoolExecutor(max_workers=8) as executor:
        list(executor.map(read, range(32)))
    assert client.get("/api/v1/me").status_code == 401
    assert request_credential.get() is None


def test_binding_is_atomic_immutable_audited_and_upgrade_idempotent(h):
    assert bind(h.dsn, ISSUER, "alice", ALICE, OPERATOR, "approved")["created"]
    assert not bind(h.dsn, ISSUER, "alice", ALICE, OPERATOR, "repeat")["created"]
    with pytest.raises(ValueError):
        bind(h.dsn, ISSUER, "alice", BOB, OPERATOR, "cannot reassign")
    with pytest.raises(ValueError):
        bind(h.dsn, ISSUER, "self-admin", ALICE, ALICE, "cannot self provision")
    events = query(
        h, "SELECT detail FROM control.audit WHERE action='identity.external.bind.offline'"
    )
    assert len(events) == 1 and events[0]["detail"]["reason"] == "approved"
    with pytest.raises(psycopg.errors.RaiseException), psycopg.connect(h.dsn) as conn:
        conn.execute("DELETE FROM control.external_identities")
    migrate(h.dsn)
    with psycopg.connect(h.dsn) as conn:
        assert_all_migrations_applied(conn)


@pytest.mark.parametrize(
    "config",
    [
        {"auth_mode": "unknown"},
        {"auth_mode": "oidc-access-token"},
        {"oidc": {"issuer": ISSUER}},
        {"profile": "production", "auth_mode": "oidc-access-token"},
    ],
)
def test_entrypoint_cannot_silently_fall_back(config):
    with pytest.raises((ValueError, RuntimeError)):
        build({"profile": "local", **config})


def test_duplicate_authorization_headers_rejected(oidc, signing_keys):
    client, _ = oidc
    raw = auth(signing_keys)["Authorization"]
    assert (
        client.get(
            "/api/v1/me", headers=[("Authorization", raw), ("Authorization", raw)]
        ).status_code
        == 401
    )


def test_configured_entrypoint_selects_oidc_adapter(h, signing_keys, monkeypatch):
    import gpu_platform.entrypoints.main as entrypoint
    from test_oidc_verifier import AUDIENCE

    bind(h.dsn, ISSUER, "external-alice", ALICE, OPERATOR, "entrypoint test")
    monkeypatch.setattr(entrypoint, "OidcVerifier", lambda config: verifier([jwk(signing_keys[0])]))
    db, app = build(
        {
            "profile": "local",
            "database_url": h.dsn,
            "cursor_secret": "test-entrypoint-key-at-least-32-bytes",
            "auth_mode": "oidc-access-token",
            "oidc": {"issuer": ISSUER, "audience": AUDIENCE, "jwks_url": ISSUER + "/keys"},
        }
    )
    try:
        with TestClient(app) as client:
            assert (
                client.get("/api/v1/me", headers=auth(signing_keys)).json()["auth_mode"]
                == "oidc-access-token"
            )
            assert client.get("/api/v1/me", headers=h.headers).status_code == 401
    finally:
        db.close()
