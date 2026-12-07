"""Durable independent release facts remain non-authoritative until settlement review."""

# ruff: noqa: F811

import copy
import hashlib
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, timedelta
from uuid import uuid4

import pytest
from gpu_platform.domain.models import Problem
from gpu_platform_evidence import digest, generate
from gpu_platform_evidence.release_authority import PROFILES, ZERO, signed
from test_quota_accounting import query
from test_user_serving_metering import metered_user  # noqa: F401


def source_registration(
    f, capability, rank, binding="b" * 64, *, revision=1, source_id=None, allocation_row=None
):
    private, public = generate()
    return private, {
        "registration": {
            "source_id": source_id or str(uuid4()),
            "epoch": str(uuid4()),
            "revision": revision,
            "profile": PROFILES[capability],
            "build_digest": "a" * 64,
            "public_key": public,
            "principal": f"fixture-{capability}-{rank}-{uuid4()}",
            "scope": {
                "cluster_uid": f["binding"]["cluster_uid"],
                "node_uid": f["binding"]["ranks"][rank]["node_uid"],
                "boot_id": allocation_row["boot_id"] if allocation_row else str(uuid4()),
            },
            "authority_binding": binding,
            "devices": allocation_row["device_uuids"]
            if allocation_row
            else ["GPU-" + str(uuid4())],
            "capabilities": [capability],
            "revoked": False,
        }
    }


def allocation(f, registered, rank, *, started=None, ended=None):
    now = f["now"]
    started = started or now - timedelta(seconds=2)
    ended = ended or now - timedelta(seconds=1)
    r = registered["registration"]
    return {
        "rank": rank,
        "allocation_id": str(uuid4()),
        "generation": 1,
        "group_id": str(f["group"]["id"]),
        "attempt_id": str(f["group"]["attempt_id"]),
        "node_uid": r["scope"]["node_uid"],
        "boot_id": r["scope"]["boot_id"],
        "pod_uid": f["pods"][rank],
        "container_id": str(rank) * 64,
        "device_uuids": list(r["devices"]),
        "gpu": 1,
        "cpu": 250,
        "memory": 268435456,
        "started_at": started.isoformat(),
        "ended_at": ended.isoformat(),
    }


def release_fact(f, registered, allocation_row, *, session=None, sequence=1, previous=ZERO):
    observed = f["now"]
    deadline = (f.get("deadline") or observed + timedelta(seconds=60)).astimezone(UTC)
    capability = registered["registration"]["capabilities"][0]
    if capability == "launch_fence":
        evidence = {
            "fence_id": "c" * 64,
            "fenced_at": allocation_row["ended_at"],
            "effective_until": deadline.isoformat(),
            "future_launch_fenced": True,
        }
    elif capability == "independent_deadline":
        evidence = {
            "deadline_at": deadline.isoformat(),
            "verified_at": observed.isoformat(),
            "deadline_verified": True,
        }
    else:
        evidence = {
            "released_at": allocation_row["ended_at"],
            "checked_at": observed.isoformat(),
            "allocation_absent": True,
            "process_absent": True,
            "all_allocations_enumerated": True,
            "witness_accepted": True,
        }
    return {
        "schema": "release-authority-fact-v1",
        "session_id": session or str(uuid4()),
        "sequence": sequence,
        "previous_hash": previous,
        "observed_at": observed.isoformat(),
        "capability": capability,
        "allocation": allocation_row,
        "evidence": evidence,
        "accounting_eligible": False,
        "release_verified": False,
        "settlement_authorized": False,
        "execution_enabled": False,
    }


def register(h, registered, token=None):
    token = token or uuid4().hex
    with h.db.uow() as u:
        result = u.release_authority.register(
            registered, hashlib.sha256(token.encode()).hexdigest(), 0
        )
        u.commit()
    return result, token


def append(h, registered, key, token, value):
    with h.db.uow() as u:
        source = u.release_authority.authenticate(hashlib.sha256(token.encode()).hexdigest())
        receipt = u.release_authority.append(source, signed(key, registered, value))
        u.commit()
    return receipt


def test_six_independent_current_heads_are_retained_without_release_authority(h, metered_user):
    f = metered_user
    for capability in PROFILES:
        for rank in (0, 1):
            key, registered = source_registration(f, capability, rank)
            _result, token = register(h, registered)
            receipt = append(
                h,
                registered,
                key,
                token,
                release_fact(f, registered, allocation(f, registered, rank)),
            )
            assert receipt["decision"] == "Accepted"
            assert receipt["release_verified"] is receipt["settlement_authorized"] is False
    with h.db.uow() as u:
        current = u.release_authority.current(f["group"], lock=True)
        assert u.release_authority.current(f["group"], project_only=True) == []
    assert len(current) == 6
    assert {(row["capability"], row["allocation"]["rank"]) for row in current} == {
        (capability, rank) for capability in PROFILES for rank in (0, 1)
    }
    assert all(row["raw"]["current_head"] for row in current)
    assert not query(h, "SELECT * FROM control.serving_settlement_decisions")


def test_incident_inventory_only_includes_its_own_project_receipts(h, metered_user):
    from gpu_platform.application.user_workloads import UserWorkloadService

    f = metered_user
    group = f["group"]
    key, registered = source_registration(f, "physical_release", 1)
    token = uuid4().hex
    with h.db.uow() as u:
        actor = UserWorkloadService.actor(u, h.operator)
        u.release_authority.register(
            registered, hashlib.sha256(token.encode()).hexdigest(), 0, actor, group["project_id"]
        )
        u.commit()
    receipt = append(
        h, registered, key, token, release_fact(f, registered, allocation(f, registered, 1))
    )
    with h.db.uow() as u:
        (fact,) = u.release_authority.current(group, project_only=True)
        assert fact["raw"]["receipt_hash"] == digest(receipt)
        assert fact["allocation"]["rank"] == 1
        assert u.release_authority.current(dict(group, project_id=uuid4()), project_only=True) == []


def test_gap_late_head_idempotency_conflict_and_revocation_fail_closed(h, metered_user):
    f = metered_user
    key, registered = source_registration(f, "physical_release", 0)
    _result, token = register(h, registered)
    first = release_fact(f, registered, allocation(f, registered, 0))
    second = release_fact(
        f,
        registered,
        first["allocation"],
        session=first["session_id"],
        sequence=2,
        previous=digest(first),
    )
    gap = append(h, registered, key, token, second)
    assert gap["decision"] == "Gap" and gap["head_sequence"] == 0
    accepted = append(h, registered, key, token, first)
    assert accepted["decision"] == "Accepted" and accepted["head_sequence"] == 2
    assert append(h, registered, key, token, first) == accepted
    changed = copy.deepcopy(second)
    changed["evidence"]["witness_accepted"] = False
    with pytest.raises(ValueError):
        signed(key, registered, changed)
    competing = copy.deepcopy(second)
    competing["observed_at"] = (f["now"] + timedelta(microseconds=1)).isoformat()
    conflict = append(h, registered, key, token, competing)
    assert conflict["decision"] == "Conflict"
    with h.db.uow() as u:
        assert u.release_authority.current(f["group"]) == []
        u.release_authority.revoke(registered["registration"]["source_id"], 1)
        u.commit()
    assert query(h, "SELECT count(*) n FROM control.release_authority_conflicts")[0]["n"] == 1


def test_register_and_revoke_race_has_one_current_result(h, metered_user):
    f = metered_user
    key, registered = source_registration(f, "launch_fence", 0)
    _result, token = register(h, registered)
    append(h, registered, key, token, release_fact(f, registered, allocation(f, registered, 0)))

    def revoke(_):
        try:
            with h.db.uow() as u:
                result = u.release_authority.revoke(registered["registration"]["source_id"], 1)
                u.commit()
                return result
        except Problem as error:
            return error.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(revoke, range(2)))
    assert sum(type(row) is dict for row in results) == 1
    assert "RevisionMismatch" in results
    with h.db.uow() as u:
        assert u.release_authority.current(f["group"]) == []
