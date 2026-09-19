"""Independent signer/fence fixtures only. No real engine cancellation or allocation release."""

import copy
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import psycopg
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from fastapi.testclient import TestClient
from gpu_platform.adapters.invocation_termination import SignedTerminationVerifier
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.invocation_recovery import InvocationRecoveryService
from gpu_platform.application.serving_invocation_disposition import ServingInvocationDisposition
from gpu_platform.domain.invocation_recovery import ZERO, recovery_context
from gpu_platform.domain.models import Problem
from gpu_platform.transport.api import create_app
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.invocation_termination import DOMAIN
from test_quota_accounting import query
from test_serving_backends import complete, issue, register, revoke, snapshot
from test_serving_backends import registered as _registered
from test_serving_deployments import PATH

registered = _registered


def test_context_hash_is_stable_across_database_session_timezones():
    row = {k: uuid4() for k in ("id", "tenant_id", "deployment_id", "group_id")}
    row.update(
        request_digest="a" * 64,
        engine_witness={},
        created_at=datetime.now(UTC),
        deadline=datetime.now(UTC) + timedelta(seconds=30),
    )
    backend = {"id": uuid4(), "descriptor": {}}
    expected = recovery_context(row, backend)
    for offset in (9, -7):
        zone = timezone(timedelta(hours=offset))
        shifted = {**row, **{k: row[k].astimezone(zone) for k in ("created_at", "deadline")}}
        assert recovery_context(shifted, backend) == expected


@pytest.fixture
def recovery(h, registered):
    f = registered
    assert register(h, f).status_code == 200
    backend = query(h, "SELECT * FROM control.serving_backends")[0]
    key = Ed25519PrivateKey.generate()
    authority = {
        "source_id": str(uuid4()),
        "epoch": str(uuid4()),
        "tenant_id": str(backend["tenant_id"]),
        "backend_id": str(backend["id"]),
        "backend_descriptor_sha256": digest(backend["descriptor"]),
        "public_key": key.public_key().public_bytes_raw().hex(),
        "capability": "durable-request-fence-v1",
        "capability_acceptance_sha256": "d" * 64,
        "valid_until": (datetime.now(UTC) + timedelta(hours=1)).isoformat(),
    }
    state = {"authority": authority, "revoked": False}

    def current():
        if state["revoked"]:
            raise RuntimeError("PRIVATE observer credential must never leak")
        return copy.deepcopy(state["authority"])

    verifier = SignedTerminationVerifier(current)
    app = create_app(
        h.service,
        h.db.run,
        "termination-test-cursor-secret-over-32-bytes",
        completion_catalog=f.catalog,
        termination_verifier=verifier,
    )
    with TestClient(app) as client:
        yield SimpleNamespace(
            f=f,
            key=key,
            backend=backend,
            state=state,
            verifier=verifier,
            client=client,
            service=InvocationRecoveryService(h.db.uow, verifier),
        )


def unresolved(h, r, key="call"):
    r.f.engine.fault = True
    response = complete(h, r.f, key=key)
    assert response.status_code == 200 and response.json()["state"] == "Unknown", response.text
    r.f.engine.fault = False
    return query(h, "SELECT * FROM control.serving_invocations WHERE request_key=%s", (key,))[0]


def evidence(r, row, *, sequence=1, previous=ZERO):
    now = datetime.now(UTC).isoformat()
    body = {
        "contract": "invocation-termination-v1",
        "source_id": r.state["authority"]["source_id"],
        "epoch": r.state["authority"]["epoch"],
        "backend_id": str(r.backend["id"]),
        "invocation_id": str(row["id"]),
        "group_id": str(row["group_id"]),
        "context_sha256": recovery_context(row, r.backend),
        "credential_epoch": r.backend["descriptor"]["credential_epoch"],
        "pod_uids": row["engine_witness"]["pod_uids"],
        "sequence": sequence,
        "previous_sha256": previous,
        "terminal_at": now,
        "observed_at": now,
        "outcome": "Cancelled",
        "fence_id": str(uuid4()),
        "future_execution_fenced": True,
        "no_active_generation": True,
    }
    return seal(r, body)


def seal(r, body, domain=DOMAIN):
    return {"body": body, "signature": r.key.sign(domain + canonical(body)).hex()}


def path(r, row):
    return f"{PATH}/{r.f.row['id']}/invocations/{row['id']}/recovery"


def accept(h, r, row, proof, key="proof", token=None):
    return r.client.post(
        path(r, row),
        json=proof,
        headers={"Authorization": "Bearer " + (token or h.operator), "Idempotency-Key": key},
    )


def test_terminal_receipt_releases_only_request_slot_and_never_resends(h, recovery):
    r = recovery
    row = unresolved(h, r)
    before = snapshot(h)
    proof = evidence(r, row)
    response = accept(h, r, row, proof)
    assert response.status_code == 200, response.text
    value = response.json()
    assert value["termination_verified"] and not value["group_blocked_by_invocation"]
    assert value["stored_state"] == "Unknown" and not value["allocation_release_verified"]
    assert accept(h, r, row, proof).json() == value
    assert accept(h, r, row, proof, key="different-key").json() == value
    assert query(h, "SELECT * FROM control.serving_invocations")[0] == row
    assert not query(h, "SELECT * FROM control.serving_invocation_slots")
    assert complete(h, r.f).json()["state"] == "Unknown" and len(r.f.engine.calls) == 1
    assert complete(h, r.f, key="new-request").json()["state"] == "Succeeded"
    assert len(r.f.engine.calls) == 2 and snapshot(h) == before
    disposition = ServingInvocationDisposition(h.db.uow).get(h.token, r.f.row["id"], row["id"])
    assert (
        not disposition["group_blocked_by_invocation"]
        and not disposition["allocation_release_verified"]
    )
    assert (
        len(
            query(
                h,
                "SELECT * FROM control.audit WHERE action='serving.invocation-termination-accepted'",
            )
        )
        == 1
    )
    assert "private registration input" not in json.dumps(
        query(h, "SELECT * FROM control.serving_invocation_terminations"), default=str
    )


@pytest.mark.parametrize(
    "field",
    [
        "source_id",
        "epoch",
        "backend_id",
        "invocation_id",
        "group_id",
        "credential_epoch",
        "context_sha256",
        "pod_uids",
        "signature",
        "domain",
        "observed_at",
        "terminal_at",
        "future_execution_fenced",
        "no_active_generation",
        "sequence",
        "previous_sha256",
        "extra",
        "outcome",
    ],
)
def test_invalid_signed_evidence_cannot_release_a_slot(h, recovery, field):
    r = recovery
    row = unresolved(h, r)
    proof = evidence(r, row)
    body = proof["body"]
    if field.endswith("_id") or field in {"epoch", "credential_epoch"}:
        body[field] = str(uuid4())
    elif field in {"context_sha256", "previous_sha256"}:
        body[field] = "e" * 64
    elif field == "pod_uids":
        body[field] = [str(uuid4()), body[field][1]]
    elif field == "observed_at":
        body[field] = (datetime.now(UTC) - timedelta(minutes=2)).isoformat()
    elif field == "terminal_at":
        body[field] = (datetime.now(UTC) + timedelta(minutes=2)).isoformat()
    elif field in {"future_execution_fenced", "no_active_generation"}:
        body[field] = False
    elif field == "sequence":
        body[field] = 2
    elif field == "outcome":
        body[field] = "NotFound"
    elif field == "extra":
        body["allocation_release_verified"] = True
    proof = seal(r, body, b"gpu-platform:serving-release:v1\0" if field == "domain" else DOMAIN)
    if field == "signature":
        proof["signature"] = "0" * 128
    before = snapshot(h)
    response = accept(h, r, row, proof)
    assert response.status_code in {409, 422, 503}, response.text
    assert len(query(h, "SELECT * FROM control.serving_invocation_slots")) == 1
    assert not query(h, "SELECT * FROM control.serving_invocation_terminations")
    assert complete(h, r.f, key="blocked").status_code == 409 and snapshot(h) == before


@pytest.mark.parametrize(
    "change", ["revoked", "expired", "capability", "descriptor", "public-key", "during-accept"]
)
def test_authority_must_remain_current_through_commit(h, recovery, monkeypatch, change):
    r = recovery
    row = unresolved(h, r)
    proof = evidence(r, row)
    if change == "revoked":
        r.state["revoked"] = True
    elif change == "expired":
        r.state["authority"]["valid_until"] = (datetime.now(UTC) - timedelta(seconds=1)).isoformat()
    elif change == "capability":
        r.state["authority"]["capability"] = "http-cancel-only"
    elif change == "descriptor":
        r.state["authority"]["backend_descriptor_sha256"] = "e" * 64
    elif change == "public-key":
        r.state["authority"]["public_key"] = "e" * 64
    else:
        original = Operations.audit

        def revoke_in_audit(self, *args, **kwargs):
            result = original(self, *args, **kwargs)
            r.state["revoked"] = True
            return result

        monkeypatch.setattr(Operations, "audit", revoke_in_audit)
    response = accept(h, r, row, proof)
    assert response.status_code == 503 and "PRIVATE" not in response.text
    assert not query(h, "SELECT * FROM control.serving_invocation_terminations")
    assert len(query(h, "SELECT * FROM control.serving_invocation_slots")) == 1
    assert not query(
        h, "SELECT * FROM control.audit WHERE action='serving.invocation-termination-accepted'"
    )


def test_default_off_admin_only_caller_read_scope_and_conflicting_replay(h, recovery):
    r = recovery
    row = unresolved(h, r)
    proof = evidence(r, row)
    with pytest.raises(Problem, match="InvocationRecoveryUnavailable"):
        InvocationRecoveryService(h.db.uow).accept(
            h.operator, r.f.row["id"], row["id"], proof, "off"
        )
    for token in (h.token, h.bob, issue(h, r.f).json()["token"]):
        assert accept(h, r, row, proof, token=token).status_code in {401, 403}
    assert r.client.get(path(r, row), headers=h.headers).status_code == 200
    assert r.client.get(path(r, row), headers={"Authorization": "Bearer " + h.bob}).status_code in {
        403,
        404,
    }
    assert accept(h, r, row, proof).status_code == 200
    changed = evidence(r, row)
    assert accept(h, r, row, changed).status_code == 409
    assert accept(h, r, row, changed, key="new-key").status_code == 409
    # Historical acknowledgement remains readable/replayable after authority removal.
    r.state["revoked"] = True
    assert accept(h, r, row, proof).status_code == 200


def test_monotone_sequence_and_chain_across_requests(h, recovery):
    r = recovery
    first = unresolved(h, r)
    p1 = evidence(r, first)
    assert accept(h, r, first, p1).status_code == 200
    second = unresolved(h, r, "second")
    assert accept(h, r, second, evidence(r, second)).status_code == 409
    p2 = evidence(r, second, sequence=2, previous=digest(p1["body"]))
    reused = copy.deepcopy(p2["body"])
    reused["fence_id"] = p1["body"]["fence_id"]
    duplicate = accept(h, r, second, seal(r, reused))
    assert (
        duplicate.status_code == 409
        and duplicate.json()["error"]["code"] == "InvocationFenceReused"
    )
    assert accept(h, r, second, p2).status_code == 200
    assert not query(h, "SELECT * FROM control.serving_invocation_slots")
    assert [
        v["sequence"]
        for v in query(h, "SELECT * FROM control.serving_invocation_terminations ORDER BY sequence")
    ] == [1, 2]


def test_concurrent_duplicate_proof_has_one_receipt_and_audit(h, recovery):
    r = recovery
    row = unresolved(h, r)
    proof = evidence(r, row)

    def submit(_):
        return r.service.accept(h.operator, r.f.row["id"], row["id"], proof, "concurrent")

    with ThreadPoolExecutor(max_workers=6) as pool:
        values = list(pool.map(submit, range(6)))
    assert all(v == values[0] for v in values)
    assert len(query(h, "SELECT * FROM control.serving_invocation_terminations")) == 1
    assert (
        len(
            query(
                h,
                "SELECT * FROM control.audit WHERE action='serving.invocation-termination-accepted'",
            )
        )
        == 1
    )


def test_audit_failure_rolls_back_receipt_and_slot_release(h, recovery, monkeypatch):
    r = recovery
    row = unresolved(h, r)
    proof = evidence(r, row)

    def fail(*args, **kwargs):
        raise RuntimeError("audit unavailable")

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError, match="audit unavailable"):
        accept(h, r, row, proof)
    assert not query(h, "SELECT * FROM control.serving_invocation_terminations")
    assert len(query(h, "SELECT * FROM control.serving_invocation_slots")) == 1


def test_revoked_backend_recovery_does_not_reactivate_backend(h, recovery):
    r = recovery
    row = unresolved(h, r)
    proof = evidence(r, row)
    revoke(h, r.f)
    assert accept(h, r, row, proof).status_code == 200
    assert complete(h, r.f, key="after-revoke").status_code == 503
    assert len(r.f.engine.calls) == 1


def test_withdrawal_fenced_before_late_response_preserves_withheld(h, recovery):
    r = recovery

    def interleave():
        row = query(h, "SELECT * FROM control.serving_invocations")[0]
        ServingInvocationDisposition(h.db.uow).change(h.token, r.f.row["id"], row["id"])
        assert accept(h, r, row, evidence(r, row)).status_code == 200

    r.f.engine.after_send = interleave
    response = complete(h, r.f)
    assert response.status_code == 409 and "Paris" not in response.text
    row = query(h, "SELECT * FROM control.serving_invocations")[0]
    assert row["state"] == "Withheld" and row["response"] is None
    assert not query(h, "SELECT * FROM control.serving_invocation_slots")
    r.f.engine.after_send = lambda: None
    assert complete(h, r.f, key="next").json()["state"] == "Succeeded"


def test_database_guards_reject_manual_slot_delete_and_receipt_rewrite(h, recovery):
    r = recovery
    row = unresolved(h, r)
    with psycopg.connect(h.dsn) as conn:
        with pytest.raises(psycopg.Error):
            conn.execute("DELETE FROM control.serving_invocation_slots")
        conn.rollback()
    assert accept(h, r, row, evidence(r, row)).status_code == 200
    for statement in (
        "DELETE FROM control.serving_invocation_terminations",
        "UPDATE control.serving_invocation_terminations SET sequence=7",
        "UPDATE control.serving_invocations SET state='Succeeded'",
    ):
        with psycopg.connect(h.dsn) as conn:
            with pytest.raises(psycopg.Error):
                conn.execute(statement)
