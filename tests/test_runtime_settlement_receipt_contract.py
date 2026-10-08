"""Closed receipt decoder TEST values never constitute native/central authority."""

import copy
from uuid import uuid4

import pytest
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_permissions as permission
from gpu_platform_evidence import runtime_settlement_receipt as contract
from gpu_platform_evidence.runtime_allocation import INTENT, binding_sha256


def values():
    allocation = {
        "rank": 0,
        "generation": 1,
        **{
            k: str(uuid4())
            for k in ("allocation_id", "group_id", "attempt_id", "node_uid", "boot_id", "pod_uid")
        },
        "container_id": "a" * 64,
        "device_uuids": ["GPU-" + str(uuid4())],
        "gpu": 1,
        "cpu": 250,
        "memory": 1048576,
        "started_at": "2030-01-01T00:00:00+00:00",
        "ended_at": "2030-01-01T00:00:01+00:00",
    }
    ref = {
        k: allocation[k]
        for k in (
            "rank",
            "generation",
            "allocation_id",
            "group_id",
            "attempt_id",
            "node_uid",
            "boot_id",
            "pod_uid",
            "container_id",
        )
    }
    ref.update(
        target_sha256="b" * 64,
        binding_sha256="c" * 64,
        cluster_uid=str(uuid4()),
        spec_sha256="d" * 64,
        allocation_sha256=binding_sha256(allocation, INTENT),
        custody_sha256="e" * 64,
        allocation_binding_profile=INTENT,
        start_before="2030-01-01T00:00:00+00:00",
        deadline="2030-01-01T01:00:00+00:00",
    )
    q = {
        "profile": contract.PROFILE,
        "nonce": str(uuid4()),
        "reference": ref,
        "settlement_id": str(uuid4()),
    }
    snapshot = {
        "schema_version": 62,
        "migration_count": 62,
        "database_snapshot_at": "2030-01-01T00:00:02+00:00",
        **{k: str(uuid4()) for k in ("tenant_id", "project_id", "lws_uid")},
        "group_id": ref["group_id"],
        "attempt_id": ref["attempt_id"],
        "settlement_id": q["settlement_id"],
        **{
            k: "f" * 64
            for k in (
                "usage_candidate_digest",
                "release_candidate_digest",
                "authority_provenance_digest",
                "ledger_sha256",
            )
        },
        "usage_interval_count": 2,
        "ledger_segment_count": 2,
        "credit_charge_microcredits": 1,
        "credit_finalized_microcredits": 1,
        **{k: True for k in contract.VERIFIED},
    }
    response = {
        "profile": contract.PROFILE,
        "request_sha256": digest(q),
        "target_sha256": ref["target_sha256"],
        "custody_sha256": ref["custody_sha256"],
        "observed_at": snapshot["database_snapshot_at"],
        "permission_current": True,
        "ownership_current": True,
        "central_settlement_approved": True,
        "snapshot": snapshot,
        "snapshot_sha256": digest(snapshot),
        "allocation": allocation,
        **permission.CEILING,
    }
    return q, response


def test_closed_central_review_keeps_every_native_accounting_grant_bit_false():
    q, v = values()
    assert contract.request(q) == q and contract.response(v, q) == v
    assert all(v[k] is False for k in permission.CEILING)


@pytest.mark.parametrize(
    "field",
    [
        "central_settlement_approved",
        "permission_current",
        "ownership_current",
        *sorted(permission.CEILING),
    ],
)
def test_integer_boolean_or_promoted_native_bit_is_rejected(field):
    q, v = values()
    v[field] = 1
    with pytest.raises(ValueError):
        contract.response(v, q)


@pytest.mark.parametrize("field", sorted(contract.VERIFIED))
def test_rehashed_snapshot_does_not_hide_incomplete_reconciliation(field):
    q, v = values()
    v["snapshot"][field] = False
    v["snapshot_sha256"] = digest(v["snapshot"])
    with pytest.raises(ValueError):
        contract.response(v, q)


@pytest.mark.parametrize(
    "fault",
    [
        "query-nonce",
        "request-hash",
        "target",
        "custody",
        "snapshot-hash",
        "snapshot-extra",
        "snapshot-group",
        "snapshot-attempt",
        "snapshot-settlement",
        "snapshot-lws",
        "count-bool",
        "negative-credit",
        "unequal-credit",
        "native-resource",
        "native-device",
        "native-rank",
        "native-end",
        "native-extra",
        "response-extra",
        "oversize",
        "query-extra",
        "query-profile",
        "query-no-intent",
    ],
)
def test_substituted_rehashed_or_malformed_wire_is_closed(fault):
    q, v = values()
    if fault == "query-nonce":
        q["nonce"] = str(uuid4())
    elif fault == "request-hash":
        v["request_sha256"] = "0" * 64
    elif fault == "target":
        v["target_sha256"] = "0" * 64
    elif fault == "custody":
        v["custody_sha256"] = "0" * 64
    elif fault == "snapshot-hash":
        v["snapshot_sha256"] = "0" * 64
    elif fault == "snapshot-extra":
        v["snapshot"]["extra"] = True
    elif fault.startswith("snapshot-"):
        k = {
            "group": "group_id",
            "attempt": "attempt_id",
            "settlement": "settlement_id",
            "lws": "lws_uid",
        }[fault.removeprefix("snapshot-")]
        v["snapshot"][k] = str(uuid4()) if k != "lws_uid" else "not-a-uuid"
    elif fault == "count-bool":
        v["snapshot"]["usage_interval_count"] = True
    elif fault == "negative-credit":
        v["snapshot"]["credit_charge_microcredits"] = -1
    elif fault == "unequal-credit":
        v["snapshot"]["credit_finalized_microcredits"] = 2
    elif fault == "native-resource":
        v["allocation"]["cpu"] = 251
    elif fault == "native-device":
        v["allocation"]["device_uuids"] = ["GPU-" + str(uuid4())]
    elif fault == "native-rank":
        v["allocation"]["rank"] = True
    elif fault == "native-end":
        v["allocation"]["ended_at"] = None
    elif fault == "native-extra":
        v["allocation"]["release_verified"] = True
    elif fault == "response-extra":
        v["claim_released"] = True
    elif fault == "oversize":
        v["snapshot"]["ledger_sha256"] = "f" * 40000
    elif fault == "query-extra":
        q["claim_released"] = True
    elif fault == "query-profile":
        q["profile"] = permission.PROFILE
    else:
        del q["reference"]["allocation_binding_profile"]
    if fault != "snapshot-hash":
        v["snapshot_sha256"] = digest(v["snapshot"])
    with pytest.raises((ValueError, TypeError)):
        contract.response(v, q)


def test_query_and_response_objects_are_not_changed_by_decoder():
    q, v = values()
    before = copy.deepcopy((q, v))
    contract.response(v, q)
    assert (q, v) == before


@pytest.mark.parametrize("amount", [2**63, 10**38 - 1])
def test_existing_credit_numeric_domain_is_not_restricted_to_native_machine_words(amount):
    from gpu_platform.domain.credits import MAX_INPUT

    assert contract.CREDIT_MAX == MAX_INPUT
    q, v = values()
    for k in ("credit_charge_microcredits", "credit_finalized_microcredits"):
        v["snapshot"][k] = amount
    v["snapshot_sha256"] = digest(v["snapshot"])
    assert contract.response(v, q) == v


def test_amount_outside_existing_credit_domain_is_denied_even_if_rehashed():
    q, v = values()
    for k in ("credit_charge_microcredits", "credit_finalized_microcredits"):
        v["snapshot"][k] = 10**38
    v["snapshot_sha256"] = digest(v["snapshot"])
    with pytest.raises(ValueError):
        contract.response(v, q)
