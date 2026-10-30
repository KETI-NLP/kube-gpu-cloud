"""Actual local PG/API/accounting, explicit TEST original-history projection.

No GPU/pilot acceptance. Original signed-S1 retention is tested independently in
test_runtime_operating_review; this file isolates its trusted repository port
from the two-rank central review/atomic accounting path. Never a live authority.
"""

# ruff: noqa: F811

import time
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from gpu_platform.adapters.postgres import runtime_operating_review as history
from gpu_platform.adapters.postgres.allocation_authority import PostgresAllocationSnapshotProvider
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.adapters.postgres.release_authority import PostgresReleaseFactProvider
from gpu_platform.adapters.postgres.repositories import Operations
from gpu_platform.application.serving_metering import ServingMeteringService
from gpu_platform.application.serving_release_candidates import ServingReleaseCandidateAdapter
from gpu_platform.application.serving_usage_candidates import ServingUsageCandidateAdapter
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_operating_release import HASHES, KIND
from gpu_platform_evidence import digest, generate
from gpu_platform_evidence import runtime_settlement_receipt as receipt
from gpu_platform_evidence.allocation_authority import signed as signed_allocation
from gpu_platform_evidence.operational_release import BASIS, RECEIPTS
from test_allocation_authority_provider import source_registration
from test_authority_source_transport import source_headers
from test_credit_corrections import approver
from test_quota_accounting import query
from test_release_authority import append
from test_runtime_settlement_receipt import post, request, unchanged
from test_serving_deployments import stop
from test_serving_groups import group_row
from test_serving_metering import mutate
from test_serving_release_candidate_adapter import PROFILES, attest_candidate, decide_candidate
from test_serving_settlement_bridge import register_source
from test_serving_usage_candidate_adapter import candidate_case, candidate_report
from test_user_serving_metering import metered_user  # noqa: F401
from test_user_serving_observations import observed  # noqa: F401


def prepare(h, observed, monkeypatch):
    f, initial = candidate_case(h, observed)
    started = datetime.now(UTC) + timedelta(seconds=1)
    f["now"] = started + timedelta(seconds=4)
    monkeypatch.setattr(CreditManagement, "now", lambda _: f["now"])
    for rank in f["body"]["ranks"]:
        rank["started_at"] = started.isoformat()
    sources = []
    for row in initial.allocations.rows:
        rank = row["rank"]
        private, registered = source_registration(
            row["node_uid"], row["boot_id"], row["device_uuids"][0]
        )
        registered["registration"]["scope"]["cluster_uid"] = f["binding"]["cluster_uid"]
        registered["registration"]["principal"] += f"-operating-{rank}"
        raw = dict(
            schema="allocation-authority-snapshot-v1",
            session_id=str(uuid4()),
            sequence=1,
            previous_hash="0" * 64,
            observed_at=f["now"].isoformat(),
            allocation={
                k: v for k, v in row.items() if k not in {"source", "raw", "started_at", "ended_at"}
            }
            | dict(started_at=started.isoformat(), ended_at=None),
            accounting_eligible=False,
            release_verified=False,
            execution_enabled=False,
        )
        token = register_source(
            h, "allocation", registered, private, raw, f"operating-allocation-{rank}"
        )
        sources.append((private, registered, token, raw))
    adapter = ServingUsageCandidateAdapter(
        PostgresAllocationSnapshotProvider(h.db.uow), frozenset({"allocation-authority-v1"})
    )
    try:
        candidate_report(h, f, adapter, key="operating-open")
    except Problem as error:
        pytest.fail(str(error) + repr(error.details))
    closed = deepcopy(f["body"])
    closed.update(sequence=2, previous_hash=digest(f["body"]), observed_at=f["now"].isoformat())
    for rank, (private, registered, token, first) in enumerate(sources):
        second = deepcopy(first)
        second.update(sequence=2, previous_hash=digest(first))
        second["allocation"]["ended_at"] = closed["ranks"][rank]["ended_at"] = f["now"].isoformat()
        response = h.client.post(
            "/internal/v1/allocation-authority-snapshots",
            json=signed_allocation(private, registered, second),
            headers=source_headers(token),
        )
        assert response.status_code == 200 and response.json()["decision"] == "Accepted"
        sources[rank] = private, registered, token, second
    candidate_report(h, f, adapter, closed, "operating-closed")
    assert stop(h, f["row"], revision=4).status_code == 200
    assert f["worker"].once()
    response = mutate(h, f["row"], "settlements", {"reason": "operating review"}, 6)
    assert response.status_code == 200, response.text
    f["challenge"] = response.json()
    histories, facts, ranks = [], [], []
    for rank, (_, allocation_source, _, raw) in enumerate(sources):
        allocation = raw["allocation"]
        private, public = generate()
        registered = deepcopy(allocation_source)
        registered["registration"].update(
            source_id=str(uuid4()),
            epoch=str(uuid4()),
            profile="operational-release-v1",
            capabilities=["operational_release"],
            public_key=public,
            principal=f"TEST independent operating source {rank}",
        )
        # Logical source/event time must follow real source registration.
        f["now"] = max(f["now"], datetime.now(UTC)) + timedelta(milliseconds=20)
        evidence = dict(
            basis=BASIS,
            released_at=allocation["ended_at"],
            checked_at=f["now"].isoformat(),
            execution_ended=True,
            future_launch_fenced=True,
            device_ownership_released=True,
            physical_backing_verified=False,
            **{k: digest([rank, k]) for k in RECEIPTS},
        )
        fact = dict(
            schema="release-authority-fact-v1",
            session_id=str(uuid4()),
            sequence=1,
            previous_hash="0" * 64,
            observed_at=f["now"].isoformat(),
            capability="operational_release",
            allocation=allocation,
            evidence=evidence,
            accounting_eligible=False,
            release_verified=False,
            settlement_authorized=False,
            execution_enabled=False,
        )
        token = register_source(h, "release", registered, private, fact, f"operating-return-{rank}")
        hist = dict(
            rank=rank,
            allocation=allocation,
            fact=fact,
            journal_key=generate()[1],
            **{
                k: digest(["TEST original repository projection", rank, k])
                for k in HASHES
                if k not in evidence
            },
        )
        histories.append(hist)
        facts.append((registered, private, token, fact))
        ranks.append(
            {
                **{k: allocation[k] for k in ("rank", "node_uid", "pod_uid", "container_id")},
                **{
                    k: evidence[k]
                    for k in (
                        "released_at",
                        "checked_at",
                        "execution_ended",
                        "future_launch_fenced",
                        "device_ownership_released",
                        *RECEIPTS,
                    )
                },
                **{k: hist[k] for k in HASHES if k not in evidence},
                "journal_epoch": fact["session_id"],
                "journal_sequence": 1,
                "journal_sha256": digest(fact),
            }
        )
    f["release_body"] = dict(
        schema_version=1,
        kind=KIND,
        basis=BASIS,
        physical_backing_verified=False,
        challenge_hash=f["challenge"]["body_hash"],
        source_id=f["release"]["id"],
        source_revision=1,
        observed_at=f["now"].isoformat(),
        ranks=ranks,
        controller=dict(
            cluster_uid=f["binding"]["cluster_uid"],
            namespace_uid=f["binding"]["namespace_uid"],
            lws_uid=str(f["group"]["lws_uid"]),
            api_absent=True,
            checked_at=f["now"].isoformat(),
            snapshot_sha256="a" * 64,
        ),
    )
    # Explicit TEST port; does not create production pins or claim original S1.
    monkeypatch.setattr(history, "current", lambda connection, group: deepcopy(histories))
    release_adapter = ServingReleaseCandidateAdapter(
        adapter, PostgresReleaseFactProvider(h.db.uow), PROFILES
    )
    f.update(
        service=ServingMeteringService(h.db.uow, adapter, release_adapter),
        histories=histories,
        facts=facts,
        allocation_sources=sources,
        closed=closed,
    )
    for rank, item in enumerate(histories):
        item["reference"] = request(f, h, rank)["reference"]
        ranks[rank]["container_id"] = closed["ranks"][rank]["container_id"]
    return f


def test_operating_review_concurrent_atomic_settlement_and_fresh_explicit_receipt(
    h, observed, monkeypatch
):
    f = prepare(h, observed, monkeypatch)
    approver(h)
    ledger = query(h, "SELECT * FROM control.ledger ORDER BY id")
    assert ledger
    assert attest_candidate(f)["state"] == "EvidenceReady"
    candidate = query(h, "SELECT * FROM control.serving_release_candidate_provenance")[0][
        "snapshot"
    ]
    assert candidate["basis"] == BASIS and candidate["physical_backing_verified"] is False
    assert len(candidate["provenance"]) == 6 and len(candidate["operating_history"]) == 2
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert all(
            r["state"] == "Approved" for r in pool.map(lambda _: decide_candidate(h, f), range(8))
        )
    assert len(query(h, "SELECT * FROM control.serving_settlement_decisions")) == 1
    assert query(h, "SELECT * FROM control.ledger ORDER BY id") == ledger
    assert all(r["state"] == "Released" for r in query(h, "SELECT state FROM control.credit_holds"))
    before = unchanged(h)
    delay = (f["now"] - datetime.now(UTC)).total_seconds()
    assert delay < 10
    if delay > 0:
        time.sleep(delay + 0.01)
    for rank in (0, 1):
        q = request(f, h, rank)
        assert (
            post(h, q).status_code == 409
        )  # Physical receipt cannot label an operating settlement.
        q["profile"] = receipt.OPERATING_PROFILE
        response = post(h, q)
        assert response.status_code == 200, response.text
        receipt.response(response.json(), q)
        assert response.json()["snapshot"]["credit_finalized_microcredits"] > 0
        assert response.json()["snapshot"]["physical_backing_verified"] is False
    assert unchanged(h) == before


@pytest.mark.parametrize(
    "fault",
    [
        "no-history",
        "rank",
        "pin",
        "journal",
        "receipts",
        "source-key",
        "physical",
        "absent",
        "no-adapter",
    ],
)
def test_operating_incomplete_or_relabelled_evidence_preserves_unknown(
    h, observed, monkeypatch, fault
):
    f = prepare(h, observed, monkeypatch)
    if fault == "no-history":
        monkeypatch.setattr(history, "current", lambda *_: [])
    elif fault == "rank":
        f["histories"][1]["rank"] = 0
    elif fault in {"pin", "journal"}:
        f["release_body"]["ranks"][0][
            "pin_sha256" if fault == "pin" else "operating_journal_sha256"
        ] = "f" * 64
    elif fault == "receipts":
        f["histories"][0]["fact"]["evidence"]["runtime_end_sha256"] = "f" * 64
    elif fault == "source-key":
        f["histories"][0]["journal_key"] = f["facts"][0][0]["registration"]["public_key"]
    elif fault == "physical":
        f["release_body"]["physical_backing_verified"] = True
    elif fault == "absent":
        f["release_body"]["ranks"][0]["allocation_absent"] = True
    else:
        f["service"].release_candidates = None
    before = unchanged(h)
    with pytest.raises(Problem):
        attest_candidate(f)
    assert unchanged(h) == before
    assert query(h, "SELECT * FROM control.credit_holds WHERE state='Unknown'")


@pytest.mark.parametrize("fault", ["head", "revoke", "history", "audit"])
def test_operating_decide_rechecks_and_rolls_back_every_accounting_write(
    h, observed, monkeypatch, fault
):
    f = prepare(h, observed, monkeypatch)
    approver(h)
    attest_candidate(f)
    if fault == "history":
        f["histories"][0]["pin_sha256"] = "f" * 64
    elif fault == "audit":
        monkeypatch.setattr(
            Operations,
            "audit",
            lambda *_a, **_k: (_ for _ in ()).throw(RuntimeError("TEST audit failure")),
        )
    else:
        reg, private, token, raw = f["facts"][0]
        if fault == "revoke":
            with h.db.uow() as u:
                from uuid import UUID

                u.release_authority.revoke(
                    reg["registration"]["source_id"],
                    1,
                    actor=ServingMeteringService.actor(u, h.operator),
                    project_id=UUID(h.project),
                )
                u.commit()
        else:
            new = deepcopy(raw)
            new.update(sequence=2, previous_hash=digest(raw))
            assert append(h, reg, private, token, new)["decision"] == "Accepted"
    before = unchanged(h)
    with pytest.raises((Problem, RuntimeError)):
        decide_candidate(h, f)
    assert unchanged(h) == before
    assert group_row(h, f["row"])["state"] == "ApiAbsent"
    assert query(h, "SELECT * FROM control.credit_holds WHERE state='Unknown'")


def test_real_original_history_reader_not_replaced_by_API_absence_or_raw_ACK(
    h, observed, monkeypatch
):
    original = history.current
    f = prepare(h, observed, monkeypatch)
    monkeypatch.setattr(history, "current", original)
    before = unchanged(h)
    with pytest.raises(Problem, match="ServingReleaseCandidateIneligible"):
        attest_candidate(f)
    assert unchanged(h) == before and not query(h, "SELECT * FROM control.runtime_operating_pins")
