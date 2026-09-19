"""Synthetic accepted catalog, real DB/API, explicit separation from live GPU acceptance."""

import copy
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from gpu_platform.adapters.postgres.bootstrap import ALICE, BOB, TENANT
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.serving_backends import ServingBackendService
from gpu_platform.application.serving_invocations import ServingInvocationService
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_backends import BackendDescriptor, ResolvedBackend
from gpu_platform.transport.api import create_app
from test_quota_accounting import query
from test_serving_deployments import PATH, stop
from test_serving_groups import group_row, prepared_group, worker
from test_serving_invocations import Engine


class SyntheticCatalog:
    def __init__(self, group, engine=None):
        self.engine = engine or Engine()
        self.profile_id = str(uuid4())
        self.value = {
            "profile_id": self.profile_id,
            "group_id": str(group["id"]),
            "lws_uid": str(group["lws_uid"]),
            "cluster_uid": group["binding"]["cluster_uid"],
            "namespace_uid": group["binding"]["namespace_uid"],
            "node_uids": [r["node_uid"] for r in group["binding"]["ranks"]],
            "acceptance_sha256": "a" * 64,
            "configuration_sha256": "b" * 64,
            "credential_epoch": str(uuid4()),
            "audience": "gpu-platform:serving-invocation:v1",
            "model": "trial-model",
        }
        self.fail = False

    def resolve(self, profile_id, group):
        if self.fail or profile_id != self.profile_id:
            raise RuntimeError("private verifier failure must not leak")
        return ResolvedBackend(
            BackendDescriptor.model_validate(copy.deepcopy(self.value)), self.engine
        )


@pytest.fixture
def registered(h):
    row, binding, _ = prepared_group(h)
    w, _ = worker(h, binding)
    assert w.once()
    catalog = SyntheticCatalog(group_row(h, row))
    service = ServingBackendService(h.db.uow, catalog)
    app = create_app(
        h.service, h.db.run, "backend-tests-cursor-secret-over-32-bytes", completion_catalog=catalog
    )
    with TestClient(app) as client:
        yield SimpleNamespace(
            row=row, catalog=catalog, engine=catalog.engine, service=service, client=client
        )


def register(h, f, revision=0, key="register", token=None, extra=None):
    return f.client.post(
        f"{PATH}/{f.row['id']}/backend",
        json={
            "profile_id": f.catalog.profile_id,
            "revision": revision,
            "reason": "synthetic acceptance fixture",
            **(extra or {}),
        },
        headers={"Authorization": "Bearer " + (token or h.operator), "Idempotency-Key": key},
    )


def issue(h, f, token=None):
    return f.client.post(
        f"{PATH}/{f.row['id']}/invocation-credentials",
        headers={"Authorization": "Bearer " + (token or h.token)},
    )


def complete(h, f, token=None, key="call"):
    return f.client.post(
        f"{PATH}/{f.row['id']}/completions",
        json={"prompt": "private registration input"},
        headers={"Authorization": "Bearer " + (token or h.token), "Idempotency-Key": key},
    )


def revoke(h, f, revision=1, key="revoke"):
    return f.service.revoke(
        h.operator, f.row["id"], {"revision": revision, "reason": "withdraw fixture"}, key
    )


def snapshot(h):
    return {
        t: query(h, f"SELECT * FROM control.{t} ORDER BY 1")
        for t in ("ledger", "credit_holds", "credit_postings", "reservations", "serving_groups")
    }


def test_register_scope_complete_and_current_replay(h, registered):
    f = registered
    before = snapshot(h)
    assert complete(h, f).status_code == 503
    response = register(h, f)
    assert response.status_code == 200, response.text
    registration = response.json()
    assert registration["revision"] == 1 and registration["state"] == "Active"
    assert registration["launch_authority"] is False
    assert register(h, f).json() == registration
    assert response.headers["cache-control"] == "no-store"
    credential = issue(h, f).json()
    secret = credential["token"]
    assert secret.startswith("gpi_") and len(secret) >= 40
    stored = query(h, "SELECT * FROM control.serving_invocation_credentials")[0]
    assert stored["token_hash"] == hashlib.sha256(secret.encode()).hexdigest()
    assert 0 < (stored["expires_at"] - stored["issued_at"]).total_seconds() <= 60
    answer = complete(h, f, secret)
    assert answer.status_code == 200, answer.text
    assert answer.json()["state"] == "Succeeded"
    assert complete(h, f, secret).json() == answer.json()
    assert len(f.engine.calls) == 1
    binding = query(h, "SELECT * FROM control.serving_invocation_backend_bindings")[0]
    assert str(binding["backend_id"]) == registration["id"]
    restart = ServingInvocationService(h.db.uow, catalog=f.catalog)
    assert restart.get(secret, f.row["id"], answer.json()["id"]) == answer.json()
    body = json.dumps(
        {
            t: query(h, f"SELECT * FROM control.{t}")
            for t in (
                "audit",
                "idempotency",
                "serving_backends",
                "serving_invocation_credentials",
                "serving_invocations",
            )
        },
        default=str,
    )
    assert secret not in body and "private registration input" not in body
    assert snapshot(h) == before


def test_default_catalog_missing_and_legacy_backend_cannot_bypass_registered_group(h, registered):
    f = registered
    default = ServingBackendService(h.db.uow)
    with pytest.raises(Problem, match="ServingBackendUnavailable"):
        default.register(
            h.operator,
            f.row["id"],
            {"profile_id": f.catalog.profile_id, "revision": 0, "reason": "off"},
            "off",
        )
    assert query(h, "SELECT * FROM control.serving_backends") == []
    assert register(h, f).status_code == 200
    with pytest.raises(Problem, match="ServingBackendUnavailable"):
        ServingInvocationService(h.db.uow, f.engine).complete(
            h.token, f.row["id"], {"prompt": "bypass"}, "bypass"
        )
    assert not f.engine.calls
    with pytest.raises(ValueError):
        create_app(
            h.service,
            h.db.run,
            "invalid-dual-backend-cursor-over-32-bytes",
            completion_backend=f.engine,
            completion_catalog=f.catalog,
        )


@pytest.mark.parametrize(
    "extra",
    [
        {"url": "https://attacker.invalid"},
        {"token": "forged"},
        {"acceptance_sha256": "a" * 64},
        {"revision": True},
        {"revision": -1},
    ],
)
def test_user_input_cannot_supply_endpoint_proof_or_credential(h, registered, extra):
    assert register(h, registered, extra=extra).status_code == 422
    assert query(h, "SELECT * FROM control.serving_backends") == []


@pytest.mark.parametrize(
    "fault",
    [
        "cluster_uid",
        "namespace_uid",
        "group_id",
        "lws_uid",
        "node_uids",
        "audience",
        "model",
        "hash",
        "outage",
        "stale",
    ],
)
def test_invalid_acceptance_binding_never_registers(h, registered, fault):
    f = registered
    if fault == "outage":
        f.catalog.fail = True
    elif fault == "stale":
        f.engine.proof = lambda v: {
            **v,
            "observed_at": (datetime.now(UTC) - timedelta(seconds=10)).isoformat(),
        }
    elif fault == "node_uids":
        f.catalog.value[fault] = [str(uuid4()), str(uuid4())]
    elif fault == "hash":
        f.catalog.value["acceptance_sha256"] = "not-a-hash"
    else:
        f.catalog.value[fault] = str(uuid4())
    r = register(h, f)
    assert r.status_code == 503, r.text
    assert "private verifier" not in r.text
    assert query(h, "SELECT * FROM control.serving_backends") == []


@pytest.mark.parametrize("fault", ["descriptor", "stop"])
def test_registration_rechecks_after_witness_without_holding_db_locks(h, registered, fault):
    f = registered

    def during(value):
        if fault == "descriptor":
            f.catalog.value["credential_epoch"] = str(uuid4())
        else:
            assert stop(h, f.row, revision=4).status_code == 200
        return value

    f.engine.proof = during
    assert register(h, f).status_code == 409
    assert query(h, "SELECT * FROM control.serving_backends") == []


def test_concurrent_registration_key_replay_and_revision_compare(h, registered):
    f = registered
    values = {"profile_id": f.catalog.profile_id, "revision": 0, "reason": "same key"}
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(
            pool.map(
                lambda _: f.service.register(h.operator, f.row["id"], values, "once"), range(8)
            )
        )
    assert len({r["id"] for r in results}) == 1
    assert len(query(h, "SELECT * FROM control.serving_backends")) == 1
    assert register(h, f, 0, key="different").status_code == 412
    assert register(h, f, 1, key="once").status_code == 409
    assert register(h, f, 1, key="replacement").json()["revision"] == 3


@pytest.mark.parametrize(
    "fault",
    [
        "revoke",
        "replacement",
        "catalog_epoch",
        "token_rotation",
        "token_revoke",
        "membership",
        "disabled",
        "approver",
    ],
)
def test_changed_authority_during_invocation_withholds_result(h, registered, fault):
    f = registered
    assert register(h, f).status_code == 200
    credential = issue(h, f).json()
    secret = credential["token"]
    before = snapshot(h)

    def change():
        if fault == "revoke":
            revoke(h, f)
        elif fault == "replacement":
            assert register(h, f, 1, "replace").status_code == 200
        elif fault == "catalog_epoch":
            f.catalog.value["credential_epoch"] = str(uuid4())
        elif fault == "token_rotation":
            assert issue(h, f).status_code == 200
        elif fault == "token_revoke":
            f.service.revoke_credential(h.token, f.row["id"], credential["id"])
        elif fault == "membership":
            query(
                h,
                "UPDATE control.memberships SET active=false,revision=revision+1 WHERE principal_id=%s",
                (ALICE,),
            )
        elif fault == "disabled":
            query(
                h,
                "UPDATE control.principals SET disabled=true,revision=revision+1 WHERE id=%s",
                (ALICE,),
            )
        else:
            query(h, "UPDATE control.principals SET revision=revision+1 WHERE policy_admin")

    f.engine.after_send = change
    response = complete(h, f, secret)
    assert response.status_code in {401, 409, 503}, response.text
    assert "Paris" not in response.text
    stored = query(h, "SELECT * FROM control.serving_invocations")[0]
    assert stored["state"] == "Withheld" and stored["response"] is None
    assert len(f.engine.calls) == 1 and snapshot(h) == before


def test_rotation_revoke_and_user_tokens_cannot_reach_management_or_other_deployment(h, registered):
    f = registered
    assert register(h, f, token=h.token).status_code == 403
    assert register(h, f).status_code == 200
    first = issue(h, f).json()
    second = issue(h, f).json()
    assert complete(h, f, first["token"]).status_code == 401
    token = second["token"]
    assert register(h, f, 1, "bad", token=token).status_code == 401
    assert issue(h, f, token).status_code == 401
    assert (
        f.client.get("/api/v1/me", headers={"Authorization": "Bearer " + token}).status_code == 401
    )
    other = f.client.post(
        f"{PATH}/{uuid4()}/completions",
        json={"prompt": "cross deployment"},
        headers={"Authorization": "Bearer " + token, "Idempotency-Key": "other"},
    )
    assert other.status_code == 401
    assert complete(h, f, token).status_code == 200
    result = f.service.revoke_credential(h.token, f.row["id"], second["id"])
    assert result["revoked_at"] and "token" not in result
    assert f.service.revoke_credential(h.token, f.row["id"], second["id"]) == result
    assert complete(h, f, token).status_code == 401
    with pytest.raises(Problem):
        f.service.revoke_credential(h.bob, f.row["id"], second["id"])


def test_scoped_token_caller_isolation_and_disposition(h, registered):
    f = registered
    register(h, f)
    query(
        h,
        "INSERT INTO control.memberships(tenant_id,project_id,principal_id,role) VALUES(%s,%s,%s,'researcher')",
        (TENANT, h.project, BOB),
    )
    alice = issue(h, f).json()["token"]
    bob = issue(h, f, h.bob).json()["token"]
    a = complete(h, f, alice).json()
    p = f"{PATH}/{f.row['id']}/invocations/{a['id']}"
    assert f.client.get(p, headers={"Authorization": "Bearer " + bob}).status_code == 404
    erased = f.client.delete(p + "/output", headers={"Authorization": "Bearer " + alice})
    assert erased.status_code == 200 and erased.json()["response_erased_at"]
    assert complete(h, f, alice).json()["response"] is None
    assert complete(h, f, bob).json()["state"] == "Succeeded"


def test_expiry_and_membership_regrant_do_not_restore_old_token(h, registered, monkeypatch):
    f = registered
    register(h, f)
    token = issue(h, f).json()["token"]
    query(
        h,
        "UPDATE control.memberships SET active=false,revision=revision+1 WHERE principal_id=%s",
        (ALICE,),
    )
    query(
        h,
        "UPDATE control.memberships SET active=true,revision=revision+1 WHERE principal_id=%s",
        (ALICE,),
    )
    assert complete(h, f, token).status_code == 401
    original = CreditManagement.now
    monkeypatch.setattr(
        CreditManagement, "now", lambda self: original(self) - timedelta(seconds=61)
    )
    expired = issue(h, f).json()["token"]
    monkeypatch.setattr(CreditManagement, "now", original)
    assert complete(h, f, expired).status_code == 401
    assert not f.engine.calls


def test_concurrent_rotation_has_one_current_token_and_rate_limit(h, registered):
    f = registered
    register(h, f)
    with ThreadPoolExecutor(max_workers=8) as pool:
        values = list(
            pool.map(lambda _: f.service.issue_credential(h.token, f.row["id"]), range(8))
        )
    records = query(h, "SELECT * FROM control.serving_invocation_credentials")
    assert sum(r["revoked_at"] is None for r in records) == 1
    current = next(r for r in records if r["revoked_at"] is None)
    valid = next(v for v in values if v["id"] == str(current["id"]))
    assert complete(h, f, valid["token"]).status_code == 200
    assert issue(h, f).status_code == 200 and issue(h, f).status_code == 200
    before = query(h, "SELECT * FROM control.serving_invocation_credentials ORDER BY id")
    assert issue(h, f).status_code == 429
    assert query(h, "SELECT * FROM control.serving_invocation_credentials ORDER BY id") == before


@pytest.mark.parametrize(
    "action",
    [
        "serving.backend-registered",
        "serving.backend-revoked",
        "serving.invocation-credential-issued",
        "serving.invocation-credential-revoked",
    ],
)
def test_audit_failure_rolls_back_registration_revocation_and_rotation(
    h, registered, monkeypatch, action
):
    f = registered
    if action != "serving.backend-registered":
        register(h, f)
    credential = issue(h, f).json() if "credential" in action else None
    before = {
        t: query(h, f"SELECT * FROM control.{t} ORDER BY id")
        for t in ("serving_backends", "serving_invocation_credentials")
    }
    original = Operations.audit

    def fail(self, actor, project, event, resource, values):
        if event == action:
            raise RuntimeError("audit unavailable")
        return original(self, actor, project, event, resource, values)

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError, match="audit unavailable"):
        if action == "serving.backend-registered":
            register(h, f)
        elif action == "serving.backend-revoked":
            revoke(h, f)
        elif action == "serving.invocation-credential-issued":
            issue(h, f)
        else:
            f.service.revoke_credential(h.token, f.row["id"], credential["id"])
    for t, rows in before.items():
        assert query(h, f"SELECT * FROM control.{t} ORDER BY id") == rows


def test_backend_revoke_replay_and_unknown_slot_survive_reregistration(h, registered):
    f = registered
    first = register(h, f).json()
    secret = issue(h, f).json()["token"]
    f.engine.fault = True
    value = complete(h, f, secret).json()
    assert value["state"] == "Unknown"
    revoked = revoke(h, f)
    assert revoked["revision"] == 2 and revoke(h, f) == revoked
    assert register(h, f).json()["state"] == "Revoked"  # Replay cannot reactivate old registration.
    assert register(h, f, 2, "new").json()["id"] != first["id"]
    fresh = issue(h, f).json()["token"]
    assert complete(h, f, fresh, "new-call").status_code == 409
    assert complete(h, f, fresh).json() == value
    assert len(f.engine.calls) == 1


def test_registry_credential_and_invocation_bindings_are_immutable(h, registered):
    f = registered
    register(h, f)
    secret = issue(h, f).json()["token"]
    complete(h, f, secret)
    for statement in (
        "UPDATE control.serving_backends SET descriptor='{}'",
        "DELETE FROM control.serving_backends",
        "UPDATE control.serving_invocation_credentials SET expires_at=expires_at+interval '1 second'",
        "DELETE FROM control.serving_invocation_credentials",
        "UPDATE control.serving_invocation_backend_bindings SET invocation_id=invocation_id",
        "DELETE FROM control.serving_invocation_backend_bindings",
    ):
        with pytest.raises(psycopg.Error):
            query(h, statement)
    revoke(h, f)
    with pytest.raises(psycopg.Error):
        query(h, "UPDATE control.serving_backends SET revoked_at=NULL")
    with pytest.raises(psycopg.Error):
        query(h, "UPDATE control.serving_invocation_credentials SET revoked_at=NULL")
