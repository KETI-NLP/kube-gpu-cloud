"""Existing local SQLite identity/history; no host or allocation authority."""

import os
import sqlite3
from copy import deepcopy
from unittest.mock import patch
from uuid import uuid4

import pytest
from gpu_platform_agent.allocation_outbox import AllocationOutbox
from gpu_platform_evidence import digest
from test_allocation_authority_provider import source_registration
from test_allocation_outbox import Remote, value


@pytest.fixture
def existing(tmp_path):
    key, registered = source_registration(str(uuid4()), str(uuid4()))
    directory = tmp_path / "original"
    box = AllocationOutbox(directory, registered, key)
    item = value(registered)
    box.append(item)
    box.close()
    return directory, registered, key, item


def test_existing_restart_lost_ack_exact_raw_and_signed_continuation(existing):
    directory, registered, key, item = existing
    remote = Remote(registered, lose=True)
    box = AllocationOutbox(directory, registered, key, create=False)
    with pytest.raises(RuntimeError, match="response lost"):
        box.flush(remote)
    box.close()
    raw = (directory / "allocation.sqlite").read_bytes()
    box = AllocationOutbox(directory, registered, key, create=False)
    assert (directory / "allocation.sqlite").read_bytes() == raw
    assert box.flush(remote)["delivered"] == 1
    second = value(registered, session=item["session_id"], sequence=2, previous=digest(item))
    box.append(second)
    assert box.flush(remote)["delivered"] == 1
    assert box.flush(remote)["delivered"] == 0
    assert box.status()["retained"] == box.status()["acknowledged"] == 2
    assert all(
        box.status()[k] is False
        for k in ("execution_enabled", "release_verified", "accounting_eligible")
    )
    box.close()


def test_existing_reopen_keeps_original_connection_capacity_without_history_change(existing):
    directory, registered, key, _ = existing
    path = directory / "allocation.sqlite"
    before = path.read_bytes()
    box = AllocationOutbox(directory, registered, key, create=False)
    assert box.c.execute("PRAGMA max_page_count").fetchone() == (16384,)
    assert path.read_bytes() == before
    box.close()


@pytest.mark.parametrize("missing", ["directory", "file"])
def test_missing_existing_never_created(tmp_path, missing):
    _, registered = source_registration(str(uuid4()), str(uuid4()))
    directory = tmp_path / "missing" / "original"
    if missing == "file":
        directory.mkdir(mode=0o700, parents=True)
    before = set(tmp_path.rglob("*"))
    with pytest.raises(FileNotFoundError):
        AllocationOutbox(directory, registered, create=False)
    assert set(tmp_path.rglob("*")) == before


@pytest.mark.parametrize("damage", ["empty", "scope", "schema", "registration", "wal", "raw"])
def test_existing_rejects_damage_without_repair(existing, damage):
    directory, registered, _, _ = existing
    path = directory / "allocation.sqlite"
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
                c.execute("DROP TRIGGER allocation_ack_delete")
            elif damage == "wal":
                c.execute("PRAGMA journal_mode=WAL")
            else:
                c.execute("DROP TRIGGER allocation_snapshot_update")
                c.execute("UPDATE snapshots SET raw='{}'")
                # Keep the immutable schema intact to isolate raw validation.
                from gpu_platform_agent.allocation_outbox import SCHEMA

                c.executescript(SCHEMA)
    before = path.read_bytes()
    with pytest.raises(ValueError):
        AllocationOutbox(directory, registered, create=False)
    assert path.read_bytes() == before


@pytest.mark.parametrize("damage", ["symlink", "hardlink", "public", "directory_symlink"])
def test_existing_private_identity_required(existing, damage, tmp_path):
    directory, registered, _, _ = existing
    path = directory / "allocation.sqlite"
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
        AllocationOutbox(directory, registered, create=False)


@pytest.mark.parametrize("race", ["missing", "replacement"])
def test_open_race_no_creation_or_schema_mutation(existing, race):
    directory, registered, _, _ = existing
    path = directory / "allocation.sqlite"
    retained = directory / "retained.sqlite"
    connect = sqlite3.connect

    def moved(destination, **kwargs):
        path.rename(retained)
        if race == "replacement":
            path.write_bytes(b"")
            path.chmod(0o600)
        return connect(destination, **kwargs)

    with patch("gpu_platform_agent.allocation_outbox.sqlite3.connect", moved):
        with pytest.raises((ValueError, sqlite3.OperationalError)):
            AllocationOutbox(directory, registered, create=False)
    assert retained.exists()
    assert (not path.exists()) if race == "missing" else path.read_bytes() == b""


@pytest.mark.parametrize("operation", ["append", "validate", "status", "flush"])
def test_retained_connection_does_not_follow_replacement(existing, operation):
    directory, registered, key, item = existing
    box = AllocationOutbox(directory, registered, key, create=False)
    path = directory / "allocation.sqlite"
    path.rename(directory / "retained.sqlite")
    replacement = AllocationOutbox(directory, registered, key)
    before = path.read_bytes()
    args = {"append": [item], "validate": [], "status": [], "flush": [Remote(registered)]}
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
        AllocationOutbox(directory, registered, create=policy)


def test_ancestor_symlink_not_an_original_history_path(existing):
    directory, registered, key, _ = existing
    box = AllocationOutbox(directory, registered, key, create=False)
    retained = directory.parent.with_name(directory.parent.name + "-retained")
    directory.parent.rename(retained)
    directory.parent.symlink_to(retained, target_is_directory=True)
    with pytest.raises((ValueError, OSError)):
        box.validate()
    box.close()


def test_remote_io_replacement_cannot_commit_ack_to_borrowed_history(existing):
    directory, registered, key, _ = existing
    box = AllocationOutbox(directory, registered, key, create=False)
    remote = Remote(registered)
    original = remote.append_snapshot
    retained = directory / "retained.sqlite"

    def swapped(envelope):
        reply = original(envelope)
        (directory / "allocation.sqlite").rename(retained)
        AllocationOutbox(directory, registered, key).close()
        return reply

    remote.append_snapshot = swapped
    with pytest.raises(ValueError, match="OriginalOutboxChanged"):
        box.flush(remote)
    assert box.c.execute("SELECT count(*) FROM acks").fetchone() == (0,)
    box.close()
