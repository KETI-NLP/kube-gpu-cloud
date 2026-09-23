"""Current release facts are pinned only inside the existing settlement UoW."""

# ruff: noqa: F811

import copy
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import psycopg
import pytest
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.adapters.postgres.release_authority import PostgresReleaseFactProvider
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.serving_metering import ServingMeteringService
from gpu_platform.application.serving_release_candidates import ServingReleaseCandidateAdapter
from gpu_platform.domain.models import Problem
from gpu_platform_evidence import digest
from gpu_platform_evidence.serving import sign
from test_credit_corrections import approver
from test_quota_accounting import query
from test_release_authority import append, register, release_fact, source_registration
from test_serving_deployments import stop
from test_serving_groups import group_row
from test_serving_metering import mutate
from test_serving_usage_candidate_adapter import candidate_case, candidate_report
from test_user_serving_metering import metered_user  # noqa: F401
from test_user_serving_observations import observed  # noqa: F401

PROFILES = {
    "launch_fence": frozenset({"launch-fence-v1"}),
    "independent_deadline": frozenset({"independent-deadline-v1"}),
    "physical_release": frozenset({"physical-release-v1"}),
}


def prepare_release(h, observed, monkeypatch):
    f, usage_adapter = candidate_case(h, observed)
    candidate_report(h, f, usage_adapter, key="release-candidate-open")
    closed = copy.deepcopy(f["body"])
    closed.update(
        sequence=2,
        previous_hash=digest(f["body"]),
        observed_at=(f["now"] + timedelta(seconds=1)).isoformat(),
    )
    for rank in closed["ranks"]:
        rank["ended_at"] = f["now"].isoformat()
    for allocation in usage_adapter.allocations.rows:
        allocation["ended_at"] = f["now"].isoformat()
    f["now"] += timedelta(seconds=1)
    monkeypatch.setattr(CreditManagement, "now", lambda _: f["now"])
    candidate_report(h, f, usage_adapter, closed, "release-candidate-closed")
    f["closed"] = closed
    assert stop(h, f["row"], revision=4).status_code == 200
    assert f["worker"].once()
    current_group = group_row(h, f["row"])
    assert current_group["state"] == "ApiAbsent"
    response = mutate(h, f["row"], "settlements", {"reason": "candidate review"}, 6)
    assert response.status_code == 200, response.text
    f["challenge"] = response.json()
    f["now"] += timedelta(seconds=1)
    monkeypatch.setattr(CreditManagement, "now", lambda _: f["now"])
    with h.db.uow() as u:
        db_group = u.serving_groups.get(
            current_group["tenant_id"], current_group["deployment_id"], lock=True
        )
    f["deadline"] = db_group["deadline"]

    facts = {}
    for capability in PROFILES:
        for rank, allocation_row in enumerate(usage_adapter.allocations.rows):
            key, registered = source_registration(
                f, capability, rank, allocation_row=allocation_row
            )
            _result, token = register(h, registered)
            exact_allocation = {
                key: copy.deepcopy(value)
                for key, value in allocation_row.items()
                if key not in {"source", "raw"}
            }
            item = release_fact(f, registered, exact_allocation)
            receipt = append(h, registered, key, token, item)
            facts[capability, rank] = (registered, token, item, receipt)
    body = {
        "schema_version": 1,
        "kind": "serving-release",
        "challenge_hash": f["challenge"]["body_hash"],
        "source_id": f["release"]["id"],
        "source_revision": 1,
        "observed_at": f["now"].isoformat(),
        "controller": {
            "cluster_uid": f["binding"]["cluster_uid"],
            "namespace_uid": f["binding"]["namespace_uid"],
            "lws_uid": str(f["group"]["lws_uid"]),
            "api_absent": True,
            "checked_at": f["now"].isoformat(),
            "snapshot_sha256": "a" * 64,
        },
        "ranks": [],
    }
    for rank, row in enumerate(closed["ranks"]):
        physical = facts["physical_release", rank]
        item, receipt = physical[2], physical[3]
        body["ranks"].append(
            {
                **{k: row[k] for k in ("rank", "node_uid", "pod_uid", "container_id")},
                "released_at": row["ended_at"],
                "checked_at": f["now"].isoformat(),
                "journal_epoch": item["session_id"],
                "journal_sequence": item["sequence"],
                "journal_sha256": receipt["fact_hash"],
                "allocation_absent": True,
                "process_absent": True,
                "future_launch_fenced": True,
                "all_allocations_enumerated": True,
            }
        )
    f["release_body"] = body
    release_adapter = ServingReleaseCandidateAdapter(
        usage_adapter, PostgresReleaseFactProvider(h.db.uow), PROFILES
    )
    with h.db.uow() as u:
        group = u.serving_groups.get(f["group"]["tenant_id"], f["row"]["id"], lock=True)
        settlement = u.serving_metering.get(group["id"], f["challenge"]["id"])
        publisher = u.serving_metering.source(group["id"], f["release"]["id"], lock=True)
        assessment = release_adapter.assess(
            u, group, f["deployment"], settlement, publisher, body, f["now"]
        )
    assert assessment["state"] == "EligibleForSettlementReview", assessment["reason_codes"]
    f["service"] = ServingMeteringService(h.db.uow, usage_adapter, release_adapter)
    f["facts"] = facts
    return f


def attest_candidate(f, key="candidate-attest"):
    return f["service"].mutate(
        f["release_credential"],
        f["row"]["id"],
        "attest",
        {
            "body": f["release_body"],
            "signature": sign(f["release_key"], "release", f["release_body"]),
            "reason": "independent release candidate",
        },
        1,
        key,
        f["challenge"]["id"],
    )


def decide_candidate(h, f, key="candidate-decide"):
    return f["service"].mutate(
        h.bob,
        f["row"]["id"],
        "decide",
        {"decision": "Approved", "reason": "independent candidate review"},
        2,
        key,
        f["challenge"]["id"],
    )


def test_candidate_attest_and_concurrent_decide_reuse_existing_atomic_settlement(
    h, observed, monkeypatch
):
    approver(h)
    f = prepare_release(h, observed, monkeypatch)
    ledger = query(h, "SELECT * FROM control.ledger ORDER BY id")
    result = attest_candidate(f)
    assert result["state"] == "EvidenceReady"
    candidates = query(h, "SELECT * FROM control.serving_release_candidate_provenance")
    assert len(candidates) == 1
    assert candidates[0]["snapshot"]["release_verified"] is False
    assert candidates[0]["snapshot"]["settlement_authorized"] is False
    assert len(candidates[0]["snapshot"]["provenance"]) == 10
    assert group_row(h, f["row"])["state"] == "ApiAbsent"

    def approve(_):
        return decide_candidate(h, f)

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(approve, range(8)))
    assert all(row["state"] == "Approved" for row in results)
    assert len(query(h, "SELECT * FROM control.serving_settlement_decisions")) == 1
    assert query(h, "SELECT * FROM control.ledger ORDER BY id") == ledger
    assert group_row(h, f["row"])["state"] == "Settled"
    assert all(
        row["state"] == "Released" for row in query(h, "SELECT state FROM control.credit_holds")
    )


def test_source_revocation_after_attest_keeps_unknown_and_blocks_decision(h, observed, monkeypatch):
    approver(h)
    f = prepare_release(h, observed, monkeypatch)
    attest_candidate(f)
    registered, _token, _item, _receipt = f["facts"]["launch_fence", 1]
    with h.db.uow() as u:
        u.release_authority.revoke(registered["registration"]["source_id"], 1)
        u.commit()
    with pytest.raises(Problem, match="ServingReleaseCandidateIneligible"):
        decide_candidate(h, f)
    assert group_row(h, f["row"])["state"] == "ApiAbsent"
    assert query(h, "SELECT state FROM control.credit_holds WHERE state='Unknown'")
    assert not query(h, "SELECT * FROM control.serving_settlement_decisions")


def test_attest_audit_failure_rolls_back_candidate_and_release_evidence(h, observed, monkeypatch):
    f = prepare_release(h, observed, monkeypatch)

    def fail(*args, **kwargs):
        raise RuntimeError("audit unavailable")

    with monkeypatch.context() as patched:
        patched.setattr(Operations, "audit", fail)
        with pytest.raises(RuntimeError, match="audit unavailable"):
            attest_candidate(f)
    assert not query(h, "SELECT * FROM control.serving_release_candidate_provenance")
    assert not query(h, "SELECT * FROM control.serving_release_evidence")
    assert query(h, "SELECT state FROM control.credit_holds WHERE state='Unknown'")


def test_candidate_provenance_is_immutable_and_digest_checked(h, observed, monkeypatch):
    f = prepare_release(h, observed, monkeypatch)
    attest_candidate(f)
    with psycopg.connect(h.dsn) as connection:
        with pytest.raises(psycopg.errors.RaiseException):
            connection.execute(
                "UPDATE control.serving_release_candidate_provenance SET body_hash=%s",
                ("f" * 64,),
            )
    with h.db.uow() as u:
        row = u.serving_metering.release_candidate(f["challenge"]["id"])
    assert row["candidate_digest"] == digest(row["snapshot"])
