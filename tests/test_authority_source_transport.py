"""Private authority source management and ingest API boundaries."""

# ruff: noqa: F811

import copy
import hashlib
from uuid import uuid4

import pytest
from gpu_platform.domain.models import Problem
from gpu_platform.entrypoints.main import serving_authority_adapters
from gpu_platform_evidence import digest
from gpu_platform_evidence.allocation_authority import signed as allocation_signed
from gpu_platform_evidence.release_authority import signed as release_signed
from test_allocation_authority_provider import snapshot, source_registration
from test_release_authority import (
    allocation as released_allocation,
)
from test_release_authority import (
    release_fact,
)
from test_release_authority import (
    source_registration as release_registration,
)
from test_user_serving_metering import metered_user  # noqa: F401


def management_headers(h, key, revision=0):
    return {
        "Authorization": "Bearer " + h.operator,
        "Idempotency-Key": key,
        "If-Match": f'"{revision}"',
    }


def source_headers(token):
    return {"Authorization": "Bearer " + token}


def test_provider_assembly_is_explicit_and_immutable():
    marker = object()
    assert serving_authority_adapters(marker, None) == (None, None)
    usage, release = serving_authority_adapters(marker, "postgres-current-head-v1")
    assert usage.allocations.uow is marker
    assert release.usage_candidates is usage and release.facts.uow is marker
    assert usage.accepted_profiles["allocation_authority"] == frozenset({"allocation-authority-v1"})
    assert release.accepted_profiles == {
        "launch_fence": frozenset({"launch-fence-v1"}),
        "independent_deadline": frozenset({"independent-deadline-v1"}),
        "physical_release": frozenset({"physical-release-v1"}),
    }


def test_allocation_source_transport_rotation_lookup_and_custody(h, metered_user):
    f = metered_user
    private, registered = source_registration(str(uuid4()), str(uuid4()))
    registered["registration"]["scope"]["cluster_uid"] = f["binding"]["cluster_uid"]
    credential = "allocation-transport-" + uuid4().hex
    body = {
        "project_id": h.project,
        "registration": registered,
        "token_hash": hashlib.sha256(credential.encode()).hexdigest(),
        "reason": "isolated pilot source",
    }
    created = h.client.post(
        "/api/v1/allocation-authority-sources",
        json=body,
        headers=management_headers(h, "allocation-source-register"),
    )
    assert created.status_code == 200 and created.json()["revision"] == 1
    with h.db.uow() as unit, pytest.raises(Problem, match="SourceCustodyMismatch"):
        unit.allocation_authority.revoke(registered["registration"]["source_id"], 1)
    replay = h.client.post(
        "/api/v1/allocation-authority-sources",
        json=body,
        headers=management_headers(h, "allocation-source-register"),
    )
    assert replay.json() == created.json()

    value = snapshot(f, registered)
    envelope = allocation_signed(private, registered, value)
    accepted = h.client.post(
        "/internal/v1/allocation-authority-snapshots",
        json=envelope,
        headers=source_headers(credential),
    )
    assert accepted.status_code == 200 and accepted.json()["decision"] == "Accepted"
    # Lost responses are recovered by receipt lookup, and a duplicate has one durable receipt.
    duplicate = h.client.post(
        "/internal/v1/allocation-authority-snapshots",
        json=envelope,
        headers=source_headers(credential),
    )
    assert duplicate.json() == accepted.json()
    sid = value["session_id"]
    receipt = h.client.get(
        f"/internal/v1/allocation-authority-sessions/{sid}/receipts/1",
        headers=source_headers(credential),
    )
    assert receipt.json() == accepted.json()

    private2, rotated = source_registration(str(uuid4()), str(uuid4()))
    rotated["registration"].update(source_id=registered["registration"]["source_id"], revision=2)
    rotated["registration"]["scope"]["cluster_uid"] = f["binding"]["cluster_uid"]
    credential2 = "allocation-transport-rotated-" + uuid4().hex
    rotated_body = {
        **body,
        "registration": rotated,
        "token_hash": hashlib.sha256(credential2.encode()).hexdigest(),
        "reason": "credential and epoch rotation",
    }
    changed = h.client.post(
        "/api/v1/allocation-authority-sources",
        json=rotated_body,
        headers=management_headers(h, "allocation-source-rotate", 1),
    )
    assert changed.status_code == 200 and changed.json()["revision"] == 2 and private2
    assert (
        h.client.get(
            "/internal/v1/allocation-authority-sessions", headers=source_headers(credential)
        ).status_code
        == 401
    )
    assert (
        h.client.post(
            f"/api/v1/allocation-authority-sources/{rotated['registration']['source_id']}:revoke",
            json={"project_id": h.other_project, "reason": "wrong custody"},
            headers=management_headers(h, "allocation-source-wrong-project", 2),
        ).status_code
        == 404
    )


def test_release_transport_gap_head_revoke_and_current_auth(h, metered_user):
    f = metered_user
    private, registered = release_registration(f, "physical_release", 0)
    credential = "release-transport-" + uuid4().hex
    source_id = registered["registration"]["source_id"]
    created = h.client.post(
        "/api/v1/release-authority-sources",
        json={
            "project_id": h.project,
            "registration": registered,
            "token_hash": hashlib.sha256(credential.encode()).hexdigest(),
            "reason": "independent physical release witness",
        },
        headers=management_headers(h, "release-source-register"),
    )
    assert created.status_code == 200 and created.json()["capability"] == "physical_release"
    first = release_fact(f, registered, released_allocation(f, registered, 0))
    second = copy.deepcopy(first)
    second["sequence"] = 2
    second["previous_hash"] = digest(first)
    gap = h.client.post(
        "/internal/v1/release-authority-facts",
        json=release_signed(private, registered, second),
        headers=source_headers(credential),
    )
    assert gap.status_code == 200 and gap.json()["decision"] == "Gap"
    accepted = h.client.post(
        "/internal/v1/release-authority-facts",
        json=release_signed(private, registered, first),
        headers=source_headers(credential),
    )
    assert accepted.status_code == 200 and accepted.json()["head_sequence"] == 2
    session = h.client.get(
        f"/internal/v1/release-authority-sessions/{first['session_id']}",
        headers=source_headers(credential),
    )
    assert session.status_code == 200 and session.json()["state"] == "Current"
    revoked = h.client.post(
        f"/api/v1/release-authority-sources/{source_id}:revoke",
        json={"project_id": h.project, "reason": "pilot witness retired"},
        headers=management_headers(h, "release-source-revoke", 1),
    )
    assert revoked.status_code == 200 and revoked.json()["revoked"] is True
    assert (
        h.client.get(
            "/internal/v1/release-authority-sessions", headers=source_headers(credential)
        ).status_code
        == 401
    )


def test_cpu_allocation_uses_no_synthetic_gpu_uuid(h, metered_user):
    f = metered_user
    private, registered = source_registration(str(uuid4()), str(uuid4()))
    registered["registration"]["devices"] = []
    value = snapshot(f, registered)
    value["allocation"]["device_uuids"] = []
    value["allocation"]["gpu"] = 0
    credential = "cpu-allocation-" + uuid4().hex
    with h.db.uow() as unit:
        unit.allocation_authority.register(
            registered, hashlib.sha256(credential.encode()).hexdigest(), 0
        )
        unit.commit()
    envelope = allocation_signed(private, registered, value)
    response = h.client.post(
        "/internal/v1/allocation-authority-snapshots",
        json=envelope,
        headers=source_headers(credential),
    )
    assert response.status_code == 200 and response.json()["decision"] == "Accepted"
    with h.db.uow() as unit:
        current = unit.allocation_authority.current(f["group"])
    assert current[0]["gpu"] == 0 and current[0]["device_uuids"] == []

    release_private, release_registered = release_registration(f, "physical_release", 0)
    release_registered["registration"]["devices"] = []
    released = released_allocation(f, release_registered, 0)
    released["device_uuids"] = []
    released["gpu"] = 0
    release_value = release_fact(f, release_registered, released)
    release_credential = "cpu-release-" + uuid4().hex
    with h.db.uow() as unit:
        unit.release_authority.register(
            release_registered,
            hashlib.sha256(release_credential.encode()).hexdigest(),
            0,
        )
        unit.commit()
    released_response = h.client.post(
        "/internal/v1/release-authority-facts",
        json=release_signed(release_private, release_registered, release_value),
        headers=source_headers(release_credential),
    )
    assert released_response.status_code == 200
    with h.db.uow() as unit:
        current_release = unit.release_authority.current(f["group"])
    assert current_release[0]["allocation"]["gpu"] == 0
    assert current_release[0]["allocation"]["device_uuids"] == []
