"""Actual local retained SQLite; independent GPU/fence identity is TEST only."""

import os
import sqlite3
from copy import deepcopy
from datetime import UTC, datetime
from unittest.mock import patch
from uuid import uuid4

import pytest
from gpu_platform_agent.release_outbox import SCHEMA, ReleaseOutbox
from gpu_platform_evidence import digest
from gpu_platform_evidence.release_authority import PROFILES, signed
from test_release_authority import allocation, release_fact, source_registration
from test_release_outbox import Remote


@pytest.fixture(params=tuple(PROFILES))
def declared(request):
    f = dict(
        now=datetime.now(UTC),
        binding=dict(cluster_uid=str(uuid4()), ranks=[dict(node_uid=str(uuid4()))]),
        group=dict(id=str(uuid4()), attempt_id=str(uuid4())),
        pods=[str(uuid4())],
    )
    key, registered = source_registration(f, request.param, 0)
    item = release_fact(f, registered, allocation(f, registered, 0))
    return f, key, registered, item


@pytest.fixture
def existing(tmp_path, declared):
    _, key, registered, item = declared
    directory = tmp_path / "original"
    box = ReleaseOutbox(directory, registered, key)
    box.append(item)
    box.close()
    return directory, registered, key, item


def test_existing_restart_lost_ack_exact_raw_and_signed_continuation(existing, declared):
    directory, registered, key, item = existing
    remote = Remote(registered, lose=True)
    box = ReleaseOutbox(directory, registered, key, create=False)
    with pytest.raises(RuntimeError, match="response lost"):
        box.flush(remote)
    box.close()
    path = directory / "release.sqlite"
    raw = path.read_bytes()
    box = ReleaseOutbox(directory, registered, key, create=False)
    assert path.read_bytes() == raw
    assert box.c.execute("PRAGMA max_page_count").fetchone() == (16384,)
    assert box.flush(remote)["delivered"] == 1
    second = release_fact(
        declared[0],
        registered,
        item["allocation"],
        session=item["session_id"],
        sequence=2,
        previous=digest(item),
    )
    box.append(second)
    assert box.flush(remote)["delivered"] == 1
    assert box.flush(remote)["delivered"] == 0
    assert box.status()["retained"] == box.status()["acknowledged"] == 2
    assert box.accepted_sessions()[0]["head_hash"] == digest(second)
    assert all(
        box.status()[k] is False
        for k in (
            "execution_enabled",
            "release_verified",
            "accounting_eligible",
            "settlement_authorized",
        )
    )
    box.close()


@pytest.mark.parametrize("missing", ["directory", "file"])
def test_missing_existing_never_created(tmp_path, declared, missing):
    directory = tmp_path / "missing" / "original"
    if missing == "file":
        directory.mkdir(mode=0o700, parents=True)
    before = set(tmp_path.rglob("*"))
    with pytest.raises(FileNotFoundError):
        ReleaseOutbox(directory, declared[2], create=False)
    assert set(tmp_path.rglob("*")) == before


@pytest.mark.parametrize("damage", ["empty", "scope", "schema", "registration", "wal", "raw"])
def test_existing_rejects_damage_without_repair(existing, damage):
    directory, registered, _, _ = existing
    path = directory / "release.sqlite"
    if damage == "empty":
        path.write_bytes(b"")
    elif damage == "registration":
        registered = deepcopy(registered)
        registered["registration"]["scope"]["node_uid"] = str(uuid4())
    else:
        with sqlite3.connect(path) as c:
            if damage == "scope":
                c.execute("DELETE FROM scope")
            elif damage == "schema":
                c.execute("DROP TRIGGER release_ack_delete")
            elif damage == "wal":
                c.execute("PRAGMA journal_mode=WAL")
            else:
                c.execute("DROP TRIGGER release_fact_update")
                c.execute("UPDATE facts SET raw='{}'")
                c.executescript(SCHEMA)
    before = path.read_bytes()
    with pytest.raises(ValueError):
        ReleaseOutbox(directory, registered, create=False)
    assert path.read_bytes() == before


@pytest.mark.parametrize("damage", ["symlink", "hardlink", "public", "directory_symlink"])
def test_existing_private_identity_required(existing, damage, tmp_path):
    directory, registered, _, _ = existing
    path = directory / "release.sqlite"
    if damage == "symlink":
        original = directory / "retained.sqlite"
        path.rename(original)
        path.symlink_to(original)
    elif damage == "hardlink":
        os.link(path, directory / "other.sqlite")
    elif damage == "public":
        path.chmod(0o644)
    else:
        original = directory
        directory = tmp_path / "alias"
        directory.symlink_to(original, target_is_directory=True)
    with pytest.raises(ValueError):
        ReleaseOutbox(directory, registered, create=False)


@pytest.mark.parametrize("race", ["missing", "replacement"])
def test_open_race_no_creation_or_schema_mutation(existing, race):
    directory, registered, _, _ = existing
    path = directory / "release.sqlite"
    retained = directory / "retained.sqlite"
    connect = sqlite3.connect

    def moved(destination, **kwargs):
        path.rename(retained)
        if race == "replacement":
            path.write_bytes(b"")
            path.chmod(0o600)
        return connect(destination, **kwargs)

    with patch("gpu_platform_agent.release_outbox.sqlite3.connect", moved):
        with pytest.raises((ValueError, sqlite3.OperationalError)):
            ReleaseOutbox(directory, registered, create=False)
    assert retained.exists()
    assert (not path.exists()) if race == "missing" else path.read_bytes() == b""


@pytest.mark.parametrize(
    "operation", ["append", "validate", "status", "flush", "accepted_sessions"]
)
def test_retained_connection_does_not_follow_replacement(existing, operation):
    directory, registered, key, item = existing
    box = ReleaseOutbox(directory, registered, key, create=False)
    path = directory / "release.sqlite"
    path.rename(directory / "retained.sqlite")
    replacement = ReleaseOutbox(directory, registered, key)
    before = path.read_bytes()
    args = {
        "append": [item],
        "validate": [],
        "status": [],
        "flush": [Remote(registered)],
        "accepted_sessions": [],
    }
    with pytest.raises(ValueError, match="OriginalOutboxChanged"):
        getattr(box, operation)(*args[operation])
    assert path.read_bytes() == before
    assert replacement.status()["retained"] == 0
    replacement.close()
    box.close()


@pytest.mark.parametrize("policy", [0, 1, None, "false"])
def test_creation_policy_requires_bool(existing, policy):
    directory, registered, _, _ = existing
    with pytest.raises(ValueError, match="InvalidOutboxCreationPolicy"):
        ReleaseOutbox(directory, registered, create=policy)


def test_remote_io_replacement_cannot_commit_ack_to_borrowed_history(existing):
    directory, registered, key, _ = existing
    box = ReleaseOutbox(directory, registered, key, create=False)
    remote = Remote(registered)
    original = remote.append_fact

    def swapped(envelope):
        reply = original(envelope)
        (directory / "release.sqlite").rename(directory / "retained.sqlite")
        ReleaseOutbox(directory, registered, key).close()
        return reply

    remote.append_fact = swapped
    with pytest.raises(ValueError, match="OriginalOutboxChanged"):
        box.flush(remote)
    assert box.c.execute("SELECT count(*) FROM acks").fetchone() == (0,)
    box.close()


@pytest.mark.parametrize("conflict", ["rollback", "current", "missing_local_session"])
def test_original_raw_and_ACK_retained_on_central_conflict(existing, conflict):
    directory, registered, key, item = existing
    box = ReleaseOutbox(directory, registered, key, create=False)
    remote = Remote(registered)
    assert box.flush(remote)["acknowledged"] == 1
    if conflict == "rollback":
        remote.receipts.clear()
        reason = "CentralReceiptRollback"
    elif conflict == "current":
        original = remote.get_session

        def stale(sid):
            return original(sid) | {"current_registration": False}

        remote.get_session = stale
        reason = "RemoteSessionConflict"
    else:
        other = deepcopy(item)
        other["session_id"] = str(uuid4())
        remote.append_fact(signed(key, registered, other))
        reason = "CentralSessionMissingLocally"
    raw = box.c.execute("SELECT * FROM facts").fetchall()
    acks = box.c.execute("SELECT * FROM acks").fetchall()
    with pytest.raises(ValueError, match=reason):
        box.flush(remote)
    assert box.status()["quarantined"]
    assert box.c.execute("SELECT * FROM facts").fetchall() == raw
    assert box.c.execute("SELECT * FROM acks").fetchall() == acks
    box.close()
    box = ReleaseOutbox(directory, registered, key, create=False)
    with pytest.raises(ValueError, match="OutboxQuarantined"):
        box.flush(remote)
    box.close()


def test_ancestor_alias_never_becomes_original_custody(existing):
    directory, registered, key, _ = existing
    box = ReleaseOutbox(directory, registered, key, create=False)
    original = directory.parent.with_name(directory.parent.name + "-retained")
    directory.parent.rename(original)
    directory.parent.symlink_to(original, target_is_directory=True)
    with pytest.raises((ValueError, OSError)):
        box.validate()
    box.close()
