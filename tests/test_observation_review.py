"""Current authority and retained investigation without accounting or physical authority."""

# ruff: noqa: F811
import copy
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import psycopg
import pytest
from conftest import query
from gpu_platform.adapters.postgres.bootstrap import ALICE
from gpu_platform.domain.observation_review import DEFAULT_POLICY, decision, retention_plan
from gpu_platform_evidence.observation import signed
from test_observation_ingest import admin, append, batches, obs  # noqa: F401


def source_path(obs):
    return "/api/v1/observation-sources/" + obs[1]["registration"]["source_id"]


def revoke(h, obs):
    r = h.client.post(
        source_path(obs) + ":revoke",
        json={"reason": "investigation"},
        headers=admin(h, "revoke", 1),
    )
    assert r.status_code == 200, r.text


def populated(h, obs):
    bs = batches(obs[1])
    for b in bs[:3]:
        assert append(h, obs, b).status_code == 200
    return bs


def current(h, sid, headers=None):
    return h.client.get(
        f"/api/v1/observation-sessions/{sid}/decision", headers=headers or h.headers
    )


def policy(h, obs, *, hold=False, rev=0, key="policy", **extra):
    return h.client.put(
        source_path(obs) + "/policy",
        headers=admin(h, key, rev),
        json={
            "freshness_seconds": 60,
            "retention_days": 1,
            "hold": hold,
            "reason": "retention review",
            **extra,
        },
    )


def retain(h, obs, envelope, key="retain", headers=None):
    return h.client.post(
        source_path(obs) + "/retained",
        headers=headers or admin(h, key),
        json={"envelope": envelope, "reason": "independent investigation"},
    )


@pytest.mark.parametrize(
    "age,state", [(59.999, "RecentReceipt"), (60, "StaleReceipt"), (-1, "ClockUncertain")]
)
def test_exact_receipt_time_boundary(age, state):
    now = datetime(2026, 9, 19, tzinfo=UTC)
    source = {"id": uuid4(), "epoch": uuid4(), "revision": 1, "revoked": False}
    s = {
        "id": uuid4(),
        "epoch": source["epoch"],
        "conflict": False,
        "phase": "Observing",
        "head_sequence": 3,
        "maximum_sequence": 3,
        "head_hash": "a" * 64,
        "received_at": now - timedelta(seconds=age),
    }
    d = decision(s, source, DEFAULT_POLICY, now)
    assert (
        d["state"] == state
        and d["event_freshness"] == "Unknown"
        and d["allocation_generation"] is None
    )
    s["conflict"] = True
    assert decision(s, source, DEFAULT_POLICY, now)["state"] == "Conflict"
    source["revoked"] = True
    assert decision(s, source, DEFAULT_POLICY, now)["state"] == "RevokedOrSuperseded"


def test_current_gap_staleness_duplicate_and_receipt_immutability(h, obs):
    bs = batches(obs[1])
    sid = bs[0]["session_id"]
    receipt = append(h, obs, bs[0]).json()
    assert current(h, sid).json()["state"] == "SyncIncomplete"
    assert append(h, obs, bs[2]).json()["decision"] == "Gap"
    assert current(h, sid).json()["missing_sequences"] == [2]
    assert append(h, obs, bs[1]).status_code == 200
    assert current(h, sid).json()["state"] == "RecentReceipt"
    query(
        h,
        "UPDATE control.observation_sessions SET received_at=clock_timestamp()-interval '61 seconds' RETURNING id",
    )
    before = query(h, "SELECT received_at FROM control.observation_sessions")
    assert append(h, obs, bs[0]).json() == receipt
    assert query(h, "SELECT received_at FROM control.observation_sessions") == before
    assert current(h, sid).json()["state"] == "StaleReceipt"
    assert policy(h, obs, freshness_seconds=120).status_code == 200
    assert current(h, sid).json()["state"] == "RecentReceipt"
    assert append(h, obs, bs[3]).status_code == 200
    assert current(h, sid).json()["state"] == "Gap"
    revoke(h, obs)
    assert current(h, sid).json()["state"] == "RevokedOrSuperseded"
    assert current(h, sid).headers["cache-control"] == "no-store"


def test_policy_cas_replay_hold_and_archive_gate(h, obs):
    bs = populated(h, obs)
    assert append(h, obs, bs[3]).status_code == 200
    original = policy(h, obs, hold=True)
    assert original.status_code == 200, original.text
    assert policy(h, obs, hold=True).json() == original.json()
    assert policy(h, obs, key="stale").status_code == 412
    assert policy(h, obs, hold=False).status_code == 409
    revoke(h, obs)
    query(
        h,
        "UPDATE control.observation_sessions SET received_at=clock_timestamp()-interval '2 days' RETURNING id",
    )
    p = h.client.get(source_path(obs) + "/retention-plan", headers=h.headers).json()
    assert p["retention_elapsed"] and not p["policy_candidate"] and not p["delete_allowed"]
    assert "InvestigationHold" in p["blockers"]
    assert policy(h, obs, rev=1, key="release").status_code == 200
    p = h.client.get(source_path(obs) + "/retention-plan", headers=h.headers).json()
    assert p["policy_candidate"] and p["blockers"] == ["ArchiveProtocolUnavailable"]
    with psycopg.connect(h.dsn) as c, pytest.raises(psycopg.errors.RaiseException):
        c.execute("DELETE FROM control.observation_batches")


@pytest.mark.parametrize(
    "field,value",
    [("freshness_seconds", 0), ("freshness_seconds", True), ("retention_days", 366), ("hold", 1)],
)
def test_policy_strict_limits(h, obs, field, value):
    assert policy(h, obs, **{field: value}).status_code == 422


def test_current_acl_and_admin_raw_export(h, obs):
    bs = populated(h, obs)
    sid = bs[0]["session_id"]
    path = f"/api/v1/observation-sessions/{sid}/batches/1"
    assert current(h, sid, {"Authorization": "Bearer " + h.bob}).status_code == 404
    assert h.client.get(path, headers=h.headers).status_code == 403
    exported = h.client.get(path, headers=admin(h))
    assert exported.status_code == 200 and exported.headers["cache-control"] == "no-store"
    assert exported.json()["envelope"] == signed(obs[0], obs[1], bs[0])
    assert (
        h.client.put(
            source_path(obs) + "/policy",
            headers={**h.headers, "Idempotency-Key": "denied", "If-Match": '"0"'},
            json={"freshness_seconds": 1, "retention_days": 1, "hold": True, "reason": "x"},
        ).status_code
        == 403
    )
    query(
        h,
        "UPDATE control.memberships SET active=false WHERE principal_id=%s RETURNING principal_id",
        (ALICE,),
    )
    assert current(h, sid).status_code == 404
    query(
        h,
        "UPDATE control.principals SET policy_admin=false WHERE subject='local-operator' RETURNING id",
    )
    assert h.client.get(path, headers=admin(h)).status_code == 403


def test_retained_untrusted_concurrent_replay_no_session_or_credit_effect(h, obs, submit):
    from gpu_platform.application.scheduler import Scheduler
    from test_credit_execution import setup
    from test_quota_accounting import prepared

    setup(h)
    attempt = prepared(h, submit, "credit")
    assert Scheduler(h.db.uow, h.runtime).admit(attempt)
    before = {
        t: query(h, f"SELECT * FROM control.{t}")
        for t in ("ledger", "credit_holds", "reservations", "quota_buckets")
    }
    assert before["credit_holds"]
    b = batches(obs[1])[0]
    envelope = signed(obs[0], obs[1], b)
    assert retain(h, obs, envelope).status_code == 409
    revoke(h, obs)
    with ThreadPoolExecutor(max_workers=12) as pool:
        rs = list(pool.map(lambda i: retain(h, obs, envelope, key=f"retain-{i}"), range(20)))
    assert all(r.status_code == 200 for r in rs), [(r.status_code, r.text) for r in rs]
    receipt = rs[0].json()
    assert all(r.json() == receipt for r in rs)
    assert receipt["decision"] == "RetainedUntrusted"
    assert len(query(h, "SELECT * FROM control.observation_retained")) == 1
    assert query(h, "SELECT * FROM control.observation_sessions") == []
    assert before == {t: query(h, f"SELECT * FROM control.{t}") for t in before}
    assert append(h, obs, b).status_code == 401
    exported = h.client.get(source_path(obs) + "/retained/" + receipt["id"], headers=admin(h))
    assert exported.json()["envelope"] == envelope
    assert (
        h.client.get(source_path(obs) + "/retained/" + receipt["id"], headers=h.headers).status_code
        == 403
    )
    with psycopg.connect(h.dsn) as c, pytest.raises(psycopg.errors.RaiseException):
        c.execute("DELETE FROM control.observation_retained")


@pytest.mark.parametrize(
    "fault",
    [
        "signature",
        "source",
        "epoch",
        "domain",
        "metadata",
        "capacity",
        "source-token",
        "epoch-type",
    ],
)
def test_retained_rejects_bad_evidence_and_old_credential(h, obs, fault):
    b = batches(obs[1])[0]
    e = signed(obs[0], obs[1], b)
    revoke(h, obs)
    expected = 422
    headers = None
    if fault == "signature":
        e["signature"] = "0" * 128
    if fault == "source":
        e["body"]["source_id"] = str(uuid4())
    if fault == "epoch":
        e["body"]["epoch"] = str(uuid4())
        expected = 404
    if fault == "epoch-type":
        e["body"]["epoch"] = []
    if fault == "domain":
        e["body"]["batch"]["accounting_eligible"] = True
    if fault == "metadata":
        e["body"]["batch"]["projection"][0]["env"] = "secret"
    if fault == "capacity":
        query(h, "UPDATE control.observation_sources SET retained_bytes=67108864 RETURNING id")
        expected = 409
    if fault == "source-token":
        headers = {"Authorization": "Bearer " + obs[2], "Idempotency-Key": "bad"}
        expected = 401
    r = retain(h, obs, e, headers=headers)
    assert r.status_code == expected, r.text
    assert query(h, "SELECT * FROM control.observation_retained") == []


def test_retained_atomic_commit_failure(h, obs, monkeypatch):
    from gpu_platform.adapters.postgres.database import PgUnitOfWork
    from gpu_platform.application.observation_review import ObservationReviewService

    revoke(h, obs)
    envelope = signed(obs[0], obs[1], batches(obs[1])[0])
    before = query(h, "SELECT retained_bytes FROM control.observation_sources")

    def fail(self):
        raise RuntimeError("commit failed")

    monkeypatch.setattr(PgUnitOfWork, "commit", fail)
    with pytest.raises(RuntimeError):
        ObservationReviewService(h.db.uow).mutate(
            h.operator,
            UUID(obs[1]["registration"]["source_id"]),
            "retain",
            {"envelope": envelope, "reason": "rollback"},
            "rollback",
        )
    assert query(h, "SELECT * FROM control.observation_retained") == []
    assert query(h, "SELECT retained_bytes FROM control.observation_sources") == before
    assert query(h, "SELECT * FROM control.audit WHERE action='observation.retain'") == []


def test_rotation_preserves_investigation_and_old_session_decision(h, obs):
    from gpu_platform_evidence import generate

    bs = populated(h, obs)
    e = signed(obs[0], obs[1], bs[2])
    values = copy.deepcopy(obs[3])
    values["registration"]["registration"].update(
        epoch=str(uuid4()), revision=2, public_key=generate()[1]
    )
    values["token_hash"] = "c" * 64
    assert (
        h.client.post(
            "/api/v1/observation-sources", json=values, headers=admin(h, "rotate", 1)
        ).status_code
        == 200
    )
    assert current(h, bs[0]["session_id"]).json()["state"] == "RevokedOrSuperseded"
    assert retain(h, obs, e).status_code == 200
    assert (
        query(h, "SELECT head_sequence FROM control.observation_sessions")[0]["head_sequence"] == 3
    )


def test_plan_future_empty_and_conflicted_never_deletes():
    now = datetime.now(UTC)
    source = {"id": uuid4(), "revoked": True, "retained_bytes": 0}
    p = retention_plan(source, [], DEFAULT_POLICY, now, None)
    assert not p["retention_elapsed"] and not p["delete_allowed"]
    s = {
        "received_at": now - timedelta(days=100),
        "phase": "Closed",
        "conflict": True,
        "maximum_sequence": 5,
        "head_sequence": 3,
    }
    p = retention_plan(source, [s], DEFAULT_POLICY, now, None)
    assert "UnresolvedEvidence" in p["blockers"] and not p["policy_candidate"]


def test_policy_concurrent_revision_and_audit_atomic(h, obs):
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda i: policy(h, obs, hold=True, key=f"policy-{i}"), range(8)))
    assert sorted(r.status_code for r in results) == [200] + [412] * 7
    assert len(query(h, "SELECT * FROM control.audit WHERE action='observation.policy'")) == 1
    assert query(h, "SELECT revision FROM control.observation_policies")[0]["revision"] == 1


def test_other_tenant_admin_cannot_read_or_retain_source(h, obs):
    import hashlib
    from uuid import uuid4

    tenant, actor = uuid4(), uuid4()
    query(h, "INSERT INTO control.tenants(id) VALUES (%s) RETURNING id", (tenant,))
    query(
        h,
        "INSERT INTO control.principals(id,tenant_id,subject,token_hash,policy_admin) VALUES (%s,%s,'foreign',%s,true) RETURNING id",
        (actor, tenant, hashlib.sha256(b"foreign-admin").hexdigest()),
    )
    bs = populated(h, obs)
    headers = {"Authorization": "Bearer foreign-admin", "Idempotency-Key": "foreign"}
    assert (
        h.client.get(
            f"/api/v1/observation-sessions/{bs[0]['session_id']}/batches/1", headers=headers
        ).status_code
        == 404
    )
    revoke(h, obs)
    assert retain(h, obs, signed(obs[0], obs[1], bs[0]), headers=headers).status_code == 404


def test_revoke_and_investigator_retain_linearize(h, obs):
    envelope = signed(obs[0], obs[1], batches(obs[1])[0])
    with ThreadPoolExecutor(max_workers=2) as pool:
        a = pool.submit(retain, h, obs, envelope)
        b = pool.submit(revoke, h, obs)
        response = a.result()
        b.result()
    assert response.status_code in (200, 409)
    final = retain(h, obs, envelope, key="after-revoke")
    assert final.status_code == 200
    assert len(query(h, "SELECT * FROM control.observation_retained")) == 1
    assert query(h, "SELECT * FROM control.observation_sessions") == []
