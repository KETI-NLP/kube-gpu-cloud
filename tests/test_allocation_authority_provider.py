"""Signed allocation raw/head/ACK/replay provider; never release authority."""

# ruff: noqa: F811

import copy
import hashlib
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import psycopg
import pytest
from gpu_platform.adapters.postgres.allocation_authority import (
    PostgresAllocationAuthorityRemote,
    PostgresAllocationSnapshotProvider,
)
from gpu_platform.domain.models import Problem
from gpu_platform_agent.allocation_outbox import AllocationOutbox
from gpu_platform_evidence import digest, generate
from gpu_platform_evidence.allocation_authority import ZERO, signed, verify
from test_quota_accounting import query
from test_user_serving_metering import metered_user  # noqa: F401


def source_registration(node_uid, boot_id, device=None):
    key, public = generate()
    registered = {
        "registration": {
            "source_id": str(uuid4()),
            "epoch": str(uuid4()),
            "revision": 1,
            "profile": "allocation-authority-v1",
            "build_digest": "a" * 64,
            "public_key": public,
            "principal": "isolated-allocation-authority",
            "scope": {
                "cluster_uid": str(uuid4()),
                "node_uid": node_uid,
                "boot_id": boot_id,
            },
            "authority_binding": "b" * 64,
            "devices": [device or "GPU-" + str(uuid4())],
            "capabilities": ["allocation_authority"],
            "revoked": False,
        }
    }
    return key, registered


def snapshot(f, registered, *, rank=0, sequence=1, session=None, previous=ZERO):
    started = f["now"] - timedelta(seconds=1)
    return {
        "schema": "allocation-authority-snapshot-v1",
        "session_id": session or str(uuid4()),
        "sequence": sequence,
        "previous_hash": previous,
        "observed_at": f["now"].isoformat(),
        "allocation": {
            "rank": rank,
            "allocation_id": str(uuid4()),
            "generation": 1,
            "group_id": str(f["group"]["id"]),
            "attempt_id": str(f["group"]["attempt_id"]),
            "node_uid": registered["registration"]["scope"]["node_uid"],
            "boot_id": registered["registration"]["scope"]["boot_id"],
            "pod_uid": f["pods"][rank],
            "container_id": str(rank) * 64,
            "device_uuids": list(registered["registration"]["devices"]),
            **f["resources"],
            "started_at": started.isoformat(),
            "ended_at": None,
        },
        "accounting_eligible": False,
        "release_verified": False,
        "execution_enabled": False,
    }


def register(h, registered, token, expected=0):
    with h.db.uow() as u:
        result = u.allocation_authority.register(
            registered, hashlib.sha256(token.encode()).hexdigest(), expected
        )
        u.commit()
        return result


def append(h, registered, token, key, value):
    with h.db.uow() as u:
        source = u.allocation_authority.authenticate(hashlib.sha256(token.encode()).hexdigest())
        result = u.allocation_authority.append(source, signed(key, registered, value))
        u.commit()
        return result


def test_wire_signature_scope_and_authority_flags(metered_user):
    f = metered_user
    key, registered = source_registration(str(uuid4()), str(uuid4()))
    value = snapshot(f, registered)
    envelope = signed(key, registered, value)
    assert verify(envelope, registered) == value
    changed = copy.deepcopy(envelope)
    changed["body"]["snapshot"]["allocation"]["gpu"] += 1
    with pytest.raises(ValueError):
        verify(changed, registered)
    changed = copy.deepcopy(value)
    changed["accounting_eligible"] = True
    with pytest.raises(ValueError, match="AuthorityEscalation"):
        signed(key, registered, changed)


def test_gap_duplicate_conflict_and_append_only_history(h, metered_user):
    f = metered_user
    key, registered = source_registration(str(uuid4()), str(uuid4()))
    token = "allocation-" + uuid4().hex
    register(h, registered, token)
    sid = str(uuid4())
    first = snapshot(f, registered, session=sid)
    second = snapshot(f, registered, sequence=2, session=sid, previous=digest(first))
    gap = append(h, registered, token, key, second)
    assert gap["decision"] == "Gap" and gap["head_sequence"] == 0
    accepted = append(h, registered, token, key, first)
    assert accepted["decision"] == "Accepted" and accepted["head_sequence"] == 2
    assert append(h, registered, token, key, second) == gap
    changed = copy.deepcopy(second)
    changed["allocation"]["allocation_id"] = str(uuid4())
    conflict = append(h, registered, token, key, changed)
    assert conflict["decision"] == "Conflict"
    assert query(h, "SELECT count(*) n FROM control.allocation_authority_conflicts")[0]["n"] == 1
    with psycopg.connect(h.dsn) as connection, pytest.raises(psycopg.errors.RaiseException):
        connection.execute("DELETE FROM control.allocation_authority_snapshots")
    assert query(h, "SELECT * FROM control.serving_usage_reports") == []


def test_concurrent_duplicate_has_one_durable_receipt(h, metered_user):
    f = metered_user
    key, registered = source_registration(str(uuid4()), str(uuid4()))
    token = "allocation-concurrent-" + uuid4().hex
    register(h, registered, token)
    item = snapshot(f, registered)
    with ThreadPoolExecutor(max_workers=8) as pool:
        receipts = list(pool.map(lambda _index: append(h, registered, token, key, item), range(8)))
    assert all(receipt == receipts[0] for receipt in receipts)
    assert receipts[0]["decision"] == "Accepted"
    assert query(h, "SELECT count(*) n FROM control.allocation_authority_snapshots")[0]["n"] == 1


def test_current_provider_requires_exact_accepted_heads_and_current_sources(h, metered_user):
    f = metered_user
    identities = []
    for rank in (0, 1):
        key, registered = source_registration(str(uuid4()), str(uuid4()))
        registered["registration"]["scope"]["cluster_uid"] = f["binding"]["cluster_uid"]
        token = f"allocation-{rank}-" + uuid4().hex
        register(h, registered, token)
        value = snapshot(f, registered, rank=rank)
        receipt = append(h, registered, token, key, value)
        assert receipt["decision"] == "Accepted"
        identities.append((registered, token))
    provider = PostgresAllocationSnapshotProvider(h.db.uow)
    rows = provider.current(f["group"])
    assert [row["rank"] for row in rows] == [0, 1]
    assert all(row["raw"]["current_head"] for row in rows)
    assert all(row["source"]["profile"] == "allocation-authority-v1" for row in rows)
    assert all(row["raw"]["receipt_hash"] for row in rows)
    with h.db.uow() as u:
        u.allocation_authority.revoke(identities[0][0]["registration"]["source_id"], 1)
        u.commit()
    assert [row["rank"] for row in provider.current(f["group"])] == [1]
    with h.db.uow() as u, pytest.raises(Problem, match="SourceUnauthenticated"):
        u.allocation_authority.authenticate(hashlib.sha256(identities[0][1].encode()).hexdigest())


def test_rotation_preserves_old_raw_but_supersedes_provider(h, metered_user):
    f = metered_user
    key, registered = source_registration(str(uuid4()), str(uuid4()))
    registered["registration"]["scope"]["cluster_uid"] = f["binding"]["cluster_uid"]
    token = "allocation-old-" + uuid4().hex
    register(h, registered, token)
    value = snapshot(f, registered)
    append(h, registered, token, key, value)
    old_source = registered["registration"]["source_id"]
    key2, rotated = source_registration(str(uuid4()), str(uuid4()))
    rotated["registration"].update(source_id=old_source, revision=2)
    rotated_token = "allocation-new-" + uuid4().hex
    register(h, rotated, rotated_token, 1)
    assert PostgresAllocationSnapshotProvider(h.db.uow).current(f["group"]) == []
    assert len(query(h, "SELECT * FROM control.allocation_authority_registrations")) == 2
    with h.db.uow() as u, pytest.raises(Problem, match="SourceUnauthenticated"):
        u.allocation_authority.authenticate(hashlib.sha256(token.encode()).hexdigest())
    assert (
        key2
        and query(h, "SELECT count(*) n FROM control.allocation_authority_snapshots")[0]["n"] == 1
    )


def test_provider_timestamps_are_utc(h, metered_user):
    f = metered_user
    f["now"] = datetime.now(UTC) + timedelta(seconds=2)
    key, registered = source_registration(str(uuid4()), str(uuid4()))
    registered["registration"]["scope"]["cluster_uid"] = f["binding"]["cluster_uid"]
    token = "allocation-time-" + uuid4().hex
    register(h, registered, token)
    append(h, registered, token, key, snapshot(f, registered))
    created = PostgresAllocationSnapshotProvider(h.db.uow).current(f["group"])[0]["source"][
        "created_at"
    ]
    assert datetime.fromisoformat(created).utcoffset() == timedelta(0)


def test_candidate_uow_source_lock_blocks_concurrent_revocation(h, metered_user):
    f = metered_user
    key, registered = source_registration(str(uuid4()), str(uuid4()))
    registered["registration"]["scope"]["cluster_uid"] = f["binding"]["cluster_uid"]
    token = "allocation-lock-" + uuid4().hex
    register(h, registered, token)
    append(h, registered, token, key, snapshot(f, registered))

    def revoke():
        with h.db.uow() as other:
            other.allocation_authority.revoke(registered["registration"]["source_id"], 1)
            other.commit()

    with h.db.uow() as u:
        assert u.allocation_authority.current(f["group"], lock=True)
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(revoke)
            with pytest.raises(psycopg.errors.LockNotAvailable):
                future.result(timeout=4)
    with h.db.uow() as u:
        assert u.allocation_authority.current(f["group"])


def test_outbox_response_loss_restarts_against_durable_postgres_remote(h, metered_user, tmp_path):
    f = metered_user
    key, registered = source_registration(str(uuid4()), str(uuid4()))
    registered["registration"]["scope"]["cluster_uid"] = f["binding"]["cluster_uid"]
    token = "allocation-real-remote-" + uuid4().hex
    register(h, registered, token)
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    durable = PostgresAllocationAuthorityRemote(h.db.uow, token_hash)

    class LoseOnce:
        def __init__(self):
            self.lost = False

        def __getattr__(self, name):
            return getattr(durable, name)

        def append_snapshot(self, envelope):
            receipt = durable.append_snapshot(envelope)
            if not self.lost:
                self.lost = True
                raise RuntimeError("response lost after PostgreSQL commit")
            return receipt

    directory = tmp_path / "authority-outbox"
    box = AllocationOutbox(directory, registered, key)
    box.append(snapshot(f, registered))
    with pytest.raises(RuntimeError, match="response lost"):
        box.flush(LoseOnce())
    box.close()
    restarted = AllocationOutbox(directory, registered)
    assert restarted.flush(durable)["acknowledged"] == 1
    assert restarted.flush(durable)["delivered"] == 0
    restarted.close()
    assert query(h, "SELECT count(*) n FROM control.allocation_authority_snapshots")[0]["n"] == 1
