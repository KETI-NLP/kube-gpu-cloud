"""Operational ownership is a separate signed claim, never physical GPU proof."""

from copy import deepcopy
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from gpu_platform_evidence import operational_release as op
from gpu_platform_evidence.allocation_lifecycle import PROFILE_CAPS, Capability
from gpu_platform_evidence.release_authority import PROFILES, registration, signed, verify
from test_release_authority import allocation, release_fact, source_registration


def material(f=None):
    if f is None:
        f = dict(
            now=datetime.now(UTC),
            binding=dict(cluster_uid=str(uuid4()), ranks=[dict(node_uid=str(uuid4()))]),
            group=dict(id=str(uuid4()), attempt_id=str(uuid4())),
            pods=[str(uuid4())],
        )
    key, registered = source_registration(f, "physical_release", 0)
    registered["registration"].update(profile=op.PROFILE, capabilities=[op.CAPABILITY])
    item = release_fact(f, registered, allocation(f, registered, 0))
    item["evidence"] = dict(
        basis=op.BASIS,
        released_at=item["allocation"]["ended_at"],
        checked_at=item["observed_at"],
        **{name: str(i + 1) * 64 for i, name in enumerate(op.RECEIPTS)},
        execution_ended=True,
        future_launch_fenced=True,
        device_ownership_released=True,
        physical_backing_verified=False,
    )
    return key, registered, item


def test_separate_capability_roundtrip_keeps_physical_review_policy_unchanged():
    key, registered, item = material()
    registration(registered)
    assert verify(signed(key, registered, item), registered) == item
    assert PROFILE_CAPS[op.PROFILE] == frozenset({Capability.OPERATIONAL_RELEASE})
    assert "operational_release" not in PROFILES
    assert item["evidence"]["physical_backing_verified"] is False
    assert item["release_verified"] is item["settlement_authorized"] is False


@pytest.mark.parametrize(
    "field,value",
    [
        ("basis", "physical-release-v1"),
        ("execution_ended", False),
        ("execution_ended", 1),
        ("future_launch_fenced", False),
        ("future_launch_fenced", "true"),
        ("device_ownership_released", False),
        ("device_ownership_released", 1),
        ("physical_backing_verified", True),
        ("physical_backing_verified", 0),
        *[(name, "0" * 64) for name in op.RECEIPTS],
        *[(name, "not-a-receipt") for name in op.RECEIPTS],
    ],
)
def test_missing_positive_operational_claim_or_physical_escalation_is_rejected(field, value):
    key, registered, item = material()
    item["evidence"][field] = value
    with pytest.raises(ValueError):
        signed(key, registered, item)


@pytest.mark.parametrize(
    "field",
    ["accounting_eligible", "release_verified", "settlement_authorized", "execution_enabled"],
)
def test_operational_source_cannot_self_authorize(field):
    key, registered, item = material()
    item[field] = True
    with pytest.raises(ValueError, match="AuthorityEscalation"):
        signed(key, registered, item)


@pytest.mark.parametrize(
    "fault", ["missing", "extra", "before-end", "after-observation", "other-end", "open", "CPU"]
)
def test_closed_evidence_and_original_allocation_time_are_required(fault):
    key, registered, item = material()
    e = item["evidence"]
    if fault == "missing":
        e.pop("ownership_release_sha256")
    elif fault == "extra":
        e["all_allocations_enumerated"] = True
    elif fault == "before-end":
        e["checked_at"] = item["allocation"]["started_at"]
    elif fault == "after-observation":
        e["checked_at"] = (
            datetime.fromisoformat(item["observed_at"]) + timedelta(seconds=1)
        ).isoformat()
    elif fault == "other-end":
        e["released_at"] = item["allocation"]["started_at"]
    elif fault == "open":
        item["allocation"]["ended_at"] = None
    else:
        item["allocation"].update(gpu=0, device_uuids=[])
    with pytest.raises(ValueError):
        signed(key, registered, item)


@pytest.mark.parametrize("fault", ["profile", "capability", "evidence", "signature"])
def test_operational_bytes_cannot_be_relabelled_as_physical_history(fault):
    key, registered, item = material()
    envelope = signed(key, registered, item)
    if fault == "profile":
        registered["registration"]["profile"] = PROFILES["physical_release"]
    elif fault == "capability":
        registered["registration"]["capabilities"] = ["physical_release"]
    elif fault == "evidence":
        item["capability"] = "physical_release"
        registered["registration"].update(
            profile=PROFILES["physical_release"], capabilities=["physical_release"]
        )
        with pytest.raises(ValueError):
            signed(key, registered, item)
        return
    else:
        envelope = deepcopy(envelope)
        envelope["body"]["fact"]["evidence"]["physical_backing_verified"] = True
    with pytest.raises(ValueError):
        verify(envelope, registered)
