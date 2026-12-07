"""Unit tests for DRA driver-signed GPU return settlement assessment."""

import copy
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from gpu_platform.domain.models import Problem
from gpu_platform.domain.serving_dra_release import (
    BASIS,
    KIND,
    dra_release_candidate_assessment,
    release,
)
from gpu_platform_evidence import digest

NOW = datetime(2026, 12, 6, 5, 30, 0, tzinfo=UTC)


def _fixture():
    group_id = str(uuid4())
    settlement_id = str(uuid4())
    cluster_uid = str(uuid4())
    ns_uid = str(uuid4())
    lws_uid = str(uuid4())
    source_id = str(uuid4())
    pub_principal = str(uuid4())
    pub_key = "1" * 64
    started = (NOW - timedelta(seconds=90)).isoformat()
    ended = (NOW - timedelta(seconds=15)).isoformat()
    checked = (NOW - timedelta(seconds=5)).isoformat()

    allocations = []
    dra_returns = []
    challenge_allocs = []
    body_ranks = []
    runtime_sources = []
    for rank in (0, 1):
        node_uid = str(uuid4())
        pod_uid = str(uuid4())
        claim_uid = str(uuid4())
        cid = f"{rank + 2}" * 64
        device_uuid = f"GPU-{rank:04d}-deadbeef"
        opening_hash = f"{rank + 3}" * 64
        terminal_hash = f"{rank + 5}" * 64
        alloc_source_id = str(uuid4())
        alloc_principal = str(uuid4())
        alloc_key = f"{rank + 7}" * 64
        dra_key = f"{rank + 9:x}" * 64
        raw = {
            "source_id": alloc_source_id,
            "source_epoch": str(uuid4()),
            "source_revision": 1,
            "registration_digest": "a" * 64,
            "session_id": claim_uid,
            "sequence": 2,
            "raw_hash": terminal_hash,
            "envelope_hash": "b" * 64,
            "head_hash": terminal_hash,
            "receipt_hash": "c" * 64,
            "decision": "Accepted",
            "signature_verified": True,
            "current_head": True,
        }
        allocations.append(
            {
                "rank": rank,
                "allocation_id": str(uuid4()),
                "generation": 1,
                "node_uid": node_uid,
                "pod_uid": pod_uid,
                "container_id": cid,
                "started_at": started,
                "ended_at": ended,
                "raw": raw,
            }
        )
        dra_returns.append(
            {
                "rank": rank,
                "node_uid": node_uid,
                "boot_id": str(uuid4()),
                "pod_uid": pod_uid,
                "container_id": cid,
                "claim_uid": claim_uid,
                "device_uuid": device_uuid,
                "started_at": started,
                "ended_at": ended,
                "observed_at": ended,
                "session_id": claim_uid,
                "sequence": 2,
                "opening_hash": opening_hash,
                "terminal_hash": terminal_hash,
                "dra_public_key": dra_key,
                "source": {
                    "source_id": alloc_source_id,
                    "principal": alloc_principal,
                    "public_key": alloc_key,
                },
                "raw": raw,
            }
        )
        challenge_allocs.append(
            {
                "rank": rank,
                "node_uid": node_uid,
                "pod_uid": pod_uid,
                "container_id": "containerd://" + cid,
                "started_at": started,
                "ended_at": ended,
            }
        )
        body_ranks.append(
            {
                "rank": rank,
                "node_uid": node_uid,
                "pod_uid": pod_uid,
                "container_id": "containerd://" + cid,
                "claim_uid": claim_uid,
                "device_uuid": device_uuid,
                "released_at": ended,
                "checked_at": checked,
                "journal_epoch": claim_uid,
                "journal_sequence": 2,
                "opening_sha256": opening_hash,
                "terminal_sha256": terminal_hash,
                "dra_unprepared_verified": True,
                "claim_deallocated": True,
            }
        )
        runtime_sources.append(
            {
                "rank": rank,
                "source_id": str(uuid4()),
                "principal": str(uuid4()),
                "public_key": f"{rank + 11:x}" * 64,
            }
        )

    report_hash = "d" * 64
    challenge_body = {
        "cluster_uid": cluster_uid,
        "namespace_uid": ns_uid,
        "lws_uid": lws_uid,
        "report_hash": report_hash,
        "report_observed_at": ended,
        "allocations": challenge_allocs,
    }
    settlement = {
        "id": settlement_id,
        "body": challenge_body,
        "body_hash": digest(challenge_body),
        "created_at": NOW - timedelta(seconds=10),
        "expires_at": NOW + timedelta(minutes=10),
    }
    group = {
        "id": group_id,
        "state": "ApiAbsent",
        "binding": {
            "user_runtime": {
                "gpu_resource": "nvidia.com/gpu",
                "scope_resource_budget": {"claim_template": {"uid": str(uuid4())}},
            }
        },
    }
    publisher = {
        "source_id": source_id,
        "revision": 1,
        "kind": "release",
        "principal": pub_principal,
        "public_key": pub_key,
        "current": True,
    }
    usage_assessment = {
        "state": "EligibleForMeteringValidation",
        "accounting_eligible": False,
        "release_verified": False,
        "usage_projection": {"body_hash": report_hash},
        "provenance": [{"kind": "usage", "body_hash": report_hash}],
        "current_runtime_sources": runtime_sources,
    }
    body = {
        "schema_version": 1,
        "kind": KIND,
        "basis": BASIS,
        "challenge_hash": settlement["body_hash"],
        "source_id": source_id,
        "source_revision": 1,
        "observed_at": NOW.isoformat(),
        "controller": {
            "cluster_uid": cluster_uid,
            "namespace_uid": ns_uid,
            "lws_uid": lws_uid,
            "api_absent": True,
            "checked_at": checked,
            "snapshot_sha256": "e" * 64,
        },
        "ranks": body_ranks,
    }
    return group, settlement, publisher, body, usage_assessment, allocations, dra_returns


def test_dra_release_eligible_with_two_verified_closed_returns():
    group, settlement, publisher, body, usage, allocations, dra_returns = _fixture()
    assert release(body, settlement, {"id": publisher["source_id"], "revision": 1}, NOW) == NOW
    assessment = dra_release_candidate_assessment(
        group, settlement, publisher, body, usage, allocations, dra_returns, now=NOW
    )
    assert assessment["state"] == "EligibleForSettlementReview"
    assert assessment["reason_codes"] == []
    assert assessment["basis"] == BASIS
    assert assessment["release_projection"]["body_hash"] == digest(body)
    assert assessment["accounting_eligible"] is False
    assert assessment["release_verified"] is False
    assert assessment["settlement_authorized"] is False
    assert len(assessment["provenance"]) == 3
    later = dra_release_candidate_assessment(
        group,
        settlement,
        publisher,
        body,
        usage,
        allocations,
        dra_returns,
        now=NOW + timedelta(seconds=5),
    )
    assert digest(assessment) == digest(later)


def test_dra_release_rejects_mismatched_terminal_hash_or_missing_rank():
    group, settlement, publisher, body, usage, allocations, dra_returns = _fixture()
    tampered = copy.deepcopy(body)
    tampered["ranks"][1]["terminal_sha256"] = "0" * 64
    res = dra_release_candidate_assessment(
        group, settlement, publisher, tampered, usage, allocations, dra_returns, now=NOW
    )
    assert res["state"] == "Ineligible"
    assert "DRAReturnMismatch:1" in res["reason_codes"]

    partial = dra_release_candidate_assessment(
        group, settlement, publisher, body, usage, allocations, dra_returns[:1], now=NOW
    )
    assert partial["state"] == "Ineligible"
    assert "DRAReturnCoverageIncomplete" in partial["reason_codes"]


def test_dra_release_rejects_non_api_absent_and_shared_keys():
    group, settlement, publisher, body, usage, allocations, dra_returns = _fixture()
    running = copy.deepcopy(group)
    running["state"] = "Submitted"
    res = dra_release_candidate_assessment(
        running, settlement, publisher, body, usage, allocations, dra_returns, now=NOW
    )
    assert res["state"] == "Ineligible"
    assert "GroupNotApiAbsent" in res["reason_codes"]

    shared = copy.deepcopy(dra_returns)
    shared[1]["dra_public_key"] = shared[0]["dra_public_key"]
    res2 = dra_release_candidate_assessment(
        group, settlement, publisher, body, usage, allocations, shared, now=NOW
    )
    assert res2["state"] == "Ineligible"
    assert "DRADriverKeyNotDistinct" in res2["reason_codes"]

    bad_claim = copy.deepcopy(body)
    bad_claim["ranks"][0]["dra_unprepared_verified"] = False
    with pytest.raises(Problem, match="ServingReleaseUnverified"):
        release(bad_claim, settlement, {"id": publisher["source_id"], "revision": 1}, NOW)


def test_cli_dra_settlement_builder_produces_valid_signed_attestation():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    from gpu_platform_cli.dra_settlement import attest_dra_settlement
    from gpu_platform_evidence.serving import verify

    group, settlement, publisher, _, usage, allocations, dra_returns = _fixture()
    settlement["created_at"] = settlement["created_at"].isoformat()
    settlement["expires_at"] = settlement["expires_at"].isoformat()
    settlement["state"] = "Pending"
    settlement["revision"] = 1

    priv = Ed25519PrivateKey.generate()
    pub_hex = priv.public_key().public_bytes_raw().hex()
    priv_hex = priv.private_bytes_raw().hex()
    publisher["public_key"] = pub_hex

    receipts = {
        row["node_uid"]: {
            "claim_uid": row["claim_uid"],
            "device_uuid": row["device_uuid"],
            "opening_sha256": row["opening_hash"],
            "terminal_sha256": row["terminal_hash"],
        }
        for row in dra_returns
    }

    submitted = {}

    class StubClient:
        def serving_settlement(self, dep_id, req_id):
            return settlement

        def attest_serving_settlement(self, dep_id, req_id, payload, rev, key):
            submitted.update(dep_id=dep_id, req_id=req_id, payload=payload, rev=rev, key=key)
            return {"id": req_id, "state": "EvidenceReady", "revision": 2}

    res = attest_dra_settlement(
        StubClient(),
        "dep-1",
        settlement["id"],
        publisher["source_id"],
        1,
        receipts,
        [{"action": "observe-closed", "closed": True}],
        lambda: priv_hex,
        reason="CLI DRA return test",
        key="k-1",
    )
    assert res["state"] == "EvidenceReady"
    body = submitted["payload"]["body"]
    verify(pub_hex, "release", body, submitted["payload"]["signature"])
    assert body["kind"] == KIND and body["basis"] == BASIS
    assert len(body["ranks"]) == 2


def test_credit_entry_view_accepts_incident_disposition_without_period_start():
    from uuid import uuid4

    from gpu_platform.transport.credit_schemas import EntryView

    view = EntryView(
        id=uuid4(),
        kind="IncidentDisposition",
        group_id=None,
        correction_id=None,
        amount_microcredits="0",
        created_at=NOW,
        workload_id=uuid4(),
        version_id=None,
        period_start=None,
        reason="Official incident disposition",
    )
    assert view.kind == "IncidentDisposition"
    assert view.period_start is None
