import copy
import hashlib
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import psycopg
import pytest
from gpu_platform.adapters.postgres.bootstrap import BOB, TENANT
from gpu_platform.adapters.postgres.recovery import Recovery
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.credits import public
from gpu_platform.application.investigations import quarantine
from gpu_platform.application.scheduler import Scheduler
from gpu_platform_evidence import generate, sign
from test_credit_corrections import approver
from test_credit_execution import balance, hold, setup
from test_credit_management import headers
from test_quota_accounting import prepared, query


def issuer(h, *, backend="fixture-v1", config=None):
    private, key = generate()
    owner = uuid4()
    query(
        h,
        "INSERT INTO control.principals(id,tenant_id,subject,token_hash) VALUES (%s,%s,%s,%s)",
        (owner, TENANT, "observer-" + str(owner), hashlib.sha256(str(owner).encode()).hexdigest()),
    )
    cfg = config or {
        "cluster_uid": "fixture",
        "namespace": "fixture",
        "namespace_uid": str(uuid4()),
        "node_uid": str(uuid4()),
    }
    values = {
        "id": str(uuid4()),
        "project_id": h.project,
        "owner_id": str(owner),
        "public_key": key,
        "backend": backend,
        "reason": "independent fixture observer",
        **{k: cfg[k] for k in ("cluster_uid", "namespace", "namespace_uid", "node_uid")},
    }
    response = h.client.post(
        "/api/v1/recovery/issuers", json=values, headers=headers(h, str(uuid4()), 0)
    )
    assert response.status_code == 200, response.text
    return response.json(), private


def pending(h, submit):
    setup(h)
    approver(h)
    w = prepared(h, submit)
    assert Scheduler(h.db.uow, h.runtime).admit(w)
    h.worker.once()
    cancellation = h.service.cancel(h.token, w["id"], "recover test", 1, "cancel")
    with h.db.uow() as u:
        delivery = u.operations.claim(30)
        u.commit()
    assert delivery.action == "Stop"
    result = h.runtime.apply(
        delivery
    )  # Actual fake stop committed; central ACK is deliberately lost.
    quarantine(h.db.uow, w, "InvalidRuntimeObservation")
    row, private = issuer(h)
    response = h.client.post(
        f"/api/v1/workloads/{w['id']}/recovery",
        json={"issuer_id": row["id"], "reason": "recover lost terminal ACK"},
        headers=headers(h, "challenge", 2),
    )
    assert response.status_code == 200, response.text
    challenge = response.json()
    proof = {
        "schema_version": 1,
        "challenge_hash": challenge["body_hash"],
        "cluster_uid": row["cluster_uid"],
        "namespace_uid": row["namespace_uid"],
        "node_uid": row["node_uid"],
        "job_uid": str(uuid4()),
        "terminal_job": True,
        "snapshot_sha256": "a" * 64,
        "observed_at": datetime.now(UTC).isoformat(),
        "allocations": public([asdict(a) for a in result.allocations]),
        "reason": "test fixture evidence",
    }
    return w, row, private, challenge, proof, delivery, cancellation


def upload(h, challenge, proof, private, key="proof"):
    return h.client.post(
        f"/api/v1/recovery/{challenge['id']}/evidence",
        json={
            "body": proof,
            "signature": sign(private, proof),
            "reason": "signed independent evidence",
        },
        headers=headers(h, key, 1),
    )


def approve(h, challenge, token=None, key="approval", decision="Approved", revision=2):
    return h.client.post(
        f"/api/v1/recovery/{challenge['id']}:decide",
        json={"decision": decision, "reason": "independent approval"},
        headers={**headers(h, key, revision), "Authorization": "Bearer " + (token or h.bob)},
    )


def test_recovery_atomically_settles_usage_credit_quota_case_and_late_worker(h, submit):
    w, key, private, challenge, proof, delivery, cancel = pending(h, submit)
    before = hold(h)
    assert upload(h, challenge, proof, private).status_code == 200
    assert hold(h) == before and balance(h)["available_microcredits"] is None
    assert approve(h, challenge, token=h.operator).status_code == 403
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: approve(h, challenge), range(20)))
    assert all(r.status_code == 200 for r in results), [r.text for r in results]
    assert len({r.json()["state"] for r in results}) == 1
    assert hold(h)["state"] == "Released"
    assert query(h, "SELECT state FROM control.investigations")[0]["state"] == "Recovered"
    assert query(h, "SELECT count(*) n FROM control.ledger")[0]["n"] == 1
    assert (
        query(h, "SELECT count(*) n FROM control.credit_postings WHERE kind='Charge'")[0]["n"] == 1
    )
    assert h.service.operation(h.token, UUID(cancel["operation_id"]))["state"] == "Succeeded"
    h.worker.accept(delivery, h.runtime.observe(w["attempt_id"]))
    assert query(h, "SELECT count(*) n FROM control.ledger")[0]["n"] == 1
    assert not h.worker.once()
    report = h.client.get(
        "/api/v1/accounting/reconciliation", params={"project_id": h.project}, headers=headers(h)
    ).json()
    assert (
        report["consistent"]
        and report["unknown_reservations"] == 0
        and not report["repair_performed"]
    )
    assert int(balance(h)["charged_microcredits"]) > 0


@pytest.mark.parametrize(
    "fault", ["signature", "scope", "hash", "missing", "future", "start", "duplicate", "quantities"]
)
def test_bad_evidence_never_changes_usage_or_reservations(h, submit, fault):
    w, key, private, challenge, proof, _, _ = pending(h, submit)
    original = copy.deepcopy(proof)
    if fault == "signature":
        private = generate()[0]
    if fault == "scope":
        proof["namespace_uid"] = str(uuid4())
    if fault == "hash":
        proof["challenge_hash"] = "b" * 64
    if fault == "missing":
        proof["allocations"][0]["id"] = str(uuid4())
    if fault == "future":
        proof["observed_at"] = (datetime.now(UTC) + timedelta(hours=1)).isoformat()
    if fault == "start":
        proof["allocations"][0]["started_at"] = "2000-01-01T00:00:00+00:00"
    if fault == "duplicate":
        proof["allocations"] *= 2
    if fault == "quantities":
        proof["allocations"][0]["cpu"] += 1
    before = {
        t: query(h, f"SELECT * FROM control.{t}")
        for t in ("ledger", "usage_intervals", "credit_holds", "reservations")
    }
    response = upload(h, challenge, proof, private)
    if fault == "quantities":
        assert response.status_code == 200
        response = approve(h, challenge)
    assert response.status_code in {409, 422}, response.text
    assert all(query(h, f"SELECT * FROM control.{t}") == r for t, r in before.items())
    assert not query(h, "SELECT * FROM control.recovery_decisions")
    assert original["allocations"]


@pytest.mark.parametrize("fault", ["key", "observer", "requester", "reviewer", "source", "expiry"])
def test_current_authority_source_and_expiry_rechecked_at_approval(h, submit, monkeypatch, fault):
    w, key, private, challenge, proof, _, _ = pending(h, submit)
    assert upload(h, challenge, proof, private).status_code == 200
    if fault == "key":
        assert (
            h.client.post(
                f"/api/v1/recovery/issuers/{key['id']}:revoke",
                json={"reason": "key revoked"},
                headers=headers(h, "revoke", 1),
            ).status_code
            == 200
        )
    if fault == "observer":
        query(
            h, "UPDATE control.principals SET disabled=true WHERE id=%s", (UUID(key["owner_id"]),)
        )
    if fault == "requester":
        query(h, "UPDATE control.principals SET policy_admin=false WHERE subject='local-operator'")
    if fault == "reviewer":
        query(h, "UPDATE control.principals SET policy_admin=false WHERE id=%s", (BOB,))
    if fault == "source":
        query(
            h,
            "UPDATE control.usage_intervals SET observed_until=observed_until+interval '1 second'",
        )
    if fault == "expiry":
        monkeypatch.setattr(Recovery, "now", lambda _: datetime.now(UTC) + timedelta(hours=1))
    assert approve(h, challenge).status_code in {403, 409}
    assert hold(h)["state"] == "Unknown"
    assert not query(h, "SELECT * FROM control.ledger")


@pytest.mark.parametrize("stage", ["evidence", "decision"])
def test_recovery_audit_failure_rolls_back_all_state(h, submit, monkeypatch, stage):
    w, key, private, challenge, proof, _, _ = pending(h, submit)
    if stage == "decision":
        assert upload(h, challenge, proof, private).status_code == 200
    tables = (
        "recovery_evidence",
        "recovery_decisions",
        "ledger",
        "usage_intervals",
        "credit_holds",
        "reservations",
        "investigations",
        "investigation_events",
        "outbox",
        "operations",
        "credit_postings",
        "admin_commands",
        "audit",
    )
    before = {
        t: query(h, f"SELECT * FROM control.{t} ORDER BY to_jsonb({t})::text") for t in tables
    }
    original = Operations.audit

    def fail(self, *args, **kwargs):
        original(self, *args, **kwargs)
        raise RuntimeError("audit failure injected")

    monkeypatch.setattr(Operations, "audit", fail)
    with pytest.raises(RuntimeError, match="injected"):
        if stage == "evidence":
            upload(h, challenge, proof, private)
        else:
            approve(h, challenge)
    assert all(
        query(h, f"SELECT * FROM control.{t} ORDER BY to_jsonb({t})::text") == r
        for t, r in before.items()
    )


def test_recovery_reject_permissions_and_immutable_evidence(h, submit):
    _, _, private, challenge, proof, _, _ = pending(h, submit)
    assert approve(h, challenge, revision=1).status_code == 409
    assert h.client.get("/api/v1/recovery/" + challenge["id"], headers=h.headers).status_code == 403
    assert upload(h, challenge, proof, private).status_code == 200
    assert approve(h, challenge, decision="Rejected").json()["state"] == "Rejected"
    assert hold(h)["state"] == "Unknown"
    for table in ("recovery_challenges", "recovery_evidence", "recovery_decisions"):
        with pytest.raises(psycopg.errors.RaiseException):
            query(h, f"DELETE FROM control.{table}")


def test_reconciliation_detects_drift_without_repair(h, submit):
    pending(h, submit)
    path = "/api/v1/accounting/reconciliation"
    assert h.client.get(path, params={"project_id": h.project}, headers=headers(h)).json()[
        "consistent"
    ]
    query(
        h,
        "UPDATE control.quota_buckets SET reserved_cpu=reserved_cpu+1 WHERE scope_type='principal'",
    )
    before = query(h, "SELECT * FROM control.quota_buckets ORDER BY id")
    response = h.client.get(path, params={"project_id": h.project}, headers=headers(h))
    assert not response.json()["consistent"] and response.json()["quota_mismatches"]
    assert query(h, "SELECT * FROM control.quota_buckets ORDER BY id") == before
    assert (
        h.client.get(path, params={"project_id": h.project}, headers=h.headers).status_code == 403
    )
