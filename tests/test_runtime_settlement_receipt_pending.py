"""Pending/legacy TEST metering does not substitute actual candidate provenance."""

# ruff: noqa: F811

from uuid import uuid4

import pytest
from gpu_platform_agent.runtime_permission_reader import reference
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget
from gpu_platform_evidence import runtime_settlement_receipt as contract
from gpu_platform_evidence.runtime_allocation import INTENT
from test_credit_corrections import approver
from test_runtime_settlement_receipt import post, unchanged
from test_serving_groups import group_row
from test_serving_metering import attest, decide, request_release
from test_user_serving_metering import metered_user  # noqa: F401


@pytest.mark.parametrize("state", ["Pending", "EvidenceReady", "Rejected", "LegacyApproved"])
def test_no_review_or_legacy_review_without_candidate_cannot_issue_native_receipt(
    h, metered_user, monkeypatch, state
):
    f = metered_user
    request_release(h, f, monkeypatch)
    if state != "Pending":
        assert attest(h, f).status_code == 200
    if state in ("Rejected", "LegacyApproved"):
        approver(h)
        assert (
            decide(h, f, decision="Rejected" if state == "Rejected" else "Approved").status_code
            == 200
        )
    # Original policy/reference shape only. These fabricated TEST IDs are not
    # an allocation and must never acquire a receipt from legacy metering.
    target = RuntimeTarget.from_group(
        group_row(h, f["row"]),
        allocation_id=str(uuid4()),
        generation=1,
        rank=0,
        boot_id=str(uuid4()),
        pod_uid=f["pods"][0],
        container_id="a" * 64,
        spec_sha256="b" * 64,
        allocation_sha256="c" * 64,
        allocation_binding_profile=INTENT,
    )
    q = {
        "profile": contract.PROFILE,
        "nonce": str(uuid4()),
        "reference": reference(target, "d" * 64),
        "settlement_id": f["challenge"]["id"],
    }
    before = unchanged(h)
    r = post(h, q)
    assert r.status_code == 409, r.text
    assert r.json()["error"]["code"] in (
        "ServingSettlementNotApproved",
        "ServingReleaseCandidateMissing",
    )
    assert unchanged(h) == before
