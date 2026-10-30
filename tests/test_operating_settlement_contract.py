"""Explicit operating profile never aliases a physical settlement/claim proof."""

from copy import deepcopy

import pytest
from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_settlement_receipt as contract
from gpu_platform_evidence.operational_release import BASIS
from test_runtime_settlement_receipt_contract import values


def operating():
    q, v = values()
    q["profile"] = v["profile"] = contract.OPERATING_PROFILE
    v["request_sha256"] = digest(q)
    v["snapshot"].update(
        basis=BASIS, physical_backing_verified=False, operating_history_sha256="a" * 64
    )
    v["snapshot_sha256"] = digest(v["snapshot"])
    return q, v


def test_operating_receipt_keeps_explicit_basis_and_closed_snapshot():
    q, v = operating()
    assert contract.response(v, q) == v
    assert v["snapshot"]["physical_backing_verified"] is False
    physical, _ = values()
    physical.update(reference=q["reference"], settlement_id=q["settlement_id"], nonce=q["nonce"])
    with pytest.raises(ValueError):
        contract.response(v, physical)


@pytest.mark.parametrize(
    "fault", ["basis", "physical", "history", "missing", "legacy", "profile", "extra"]
)
def test_rehashed_operating_receipt_cannot_promote_or_erase_its_basis(fault):
    q, v = operating()
    if fault == "basis":
        v["snapshot"]["basis"] = "physical-release-v1"
    elif fault == "physical":
        v["snapshot"]["physical_backing_verified"] = True
    elif fault == "history":
        v["snapshot"]["operating_history_sha256"] = "invalid"
    elif fault == "missing":
        del v["snapshot"]["operating_history_sha256"]
    elif fault == "legacy":
        for k in ("basis", "physical_backing_verified", "operating_history_sha256"):
            del v["snapshot"][k]
    elif fault == "profile":
        v["profile"] = contract.PROFILE
    else:
        v["snapshot"]["physical_release_verified"] = True
    v["snapshot_sha256"] = digest(v["snapshot"])
    with pytest.raises(ValueError):
        contract.response(v, q)


def test_physical_reply_cannot_be_relabelled_as_operating():
    q, v = values()
    q["profile"] = contract.OPERATING_PROFILE
    changed = deepcopy(v)
    changed.update(profile=contract.OPERATING_PROFILE, request_sha256=digest(q))
    with pytest.raises(ValueError):
        contract.response(changed, q)
