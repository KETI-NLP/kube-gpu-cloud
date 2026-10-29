"""S1 local install journal retains unknown request outcomes across restarts."""

import copy
import os
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from test_nri_s1_preflight import pilot_fixture
from test_nri_s1_review import candidate
from test_observation_ingest import registration


def fixture(tmp_path):
    _, registered = registration()
    items = candidate(registered)
    directory = tmp_path / "install"
    directory.mkdir(mode=0o700)
    return directory, registered, items, str(uuid4())


def response(row):
    answer = copy.deepcopy(row)
    answer["metadata"]["uid"] = str(uuid4())
    return answer


def test_intent_survives_restart_and_never_retries_unknown(tmp_path):
    directory, registered, items, attempt = fixture(tmp_path)
    journal = S1InstallJournal(directory, registered, items, attempt)
    first, second = journal.items[:2]
    assert journal.begin_create(first) == "IntentDurable"
    assert journal.snapshot()["unknown_request_outcome"] is True
    assert journal.rollback_review()["proposed_uid_precondition_deletes"] == []
    head = journal.snapshot()["event_head"]
    journal.close()

    reopened = S1InstallJournal(directory, registered, items, attempt)
    assert reopened.snapshot()["event_head"] == head
    assert reopened.begin_create(first) == "UnknownRequestOutcome"
    with pytest.raises(ValueError, match="S1InstallCreateOrderOrUnknown"):
        reopened.begin_create(second)
    assert reopened.snapshot()["event_head"] == head
    answer = response(first)
    assert reopened.record_response(first, answer) == "ResponseDurable"
    assert reopened.record_response(first, answer) == "AlreadyRecorded"
    assert reopened.begin_create(first) == "AlreadyRecorded"
    reopened.close()

    last = S1InstallJournal(directory, registered, items, attempt)
    assert last.snapshot()["created_responses"] == 1
    assert last.begin_create(second) == "IntentDurable"
    last.close()


def test_full_retained_responses_feed_unapproved_uid_reviewer(tmp_path):
    directory, registered, items, attempt = fixture(tmp_path)
    journal = S1InstallJournal(directory, registered, items, attempt)
    for row in journal.items:
        assert journal.begin_create(row) == "IntentDurable"
        assert journal.record_response(row, response(row)) == "ResponseDurable"
    snapshot = journal.snapshot()
    assert snapshot["created_responses"] == 10
    assert snapshot["unknown_request_outcome"] is False
    assert snapshot["create_authorized"] is False
    assert snapshot["rollback_authorized"] is False
    report = journal.rollback_review()
    assert len(report["proposed_uid_precondition_deletes"]) == 10
    assert report["claim_is_durable_install_proof"] is False
    assert report["delete_authorized"] is False
    assert report["cleanup_complete"] is False
    journal.close()
    reopened = S1InstallJournal(directory, registered, items, attempt)
    assert reopened.snapshot() == snapshot
    assert reopened.rollback_review() == report
    reopened.close()


def test_duplicate_or_mismatched_create_response_cannot_replace_history(tmp_path):
    directory, registered, items, attempt = fixture(tmp_path)
    journal = S1InstallJournal(directory, registered, items, attempt)
    row = journal.items[0]
    with pytest.raises(ValueError, match="S1InstallIntentRequired"):
        journal.record_response(row, response(row))
    journal.begin_create(row)
    wrong = response(row)
    wrong["metadata"]["name"] = "other"
    with pytest.raises(ValueError, match="S1InstallResponseInvalid"):
        journal.record_response(row, wrong)
    first = response(row)
    journal.record_response(row, first)
    head = journal.snapshot()["event_head"]
    with pytest.raises(ValueError, match="S1InstallResponseConflict"):
        journal.record_response(row, response(row))
    assert journal.snapshot()["event_head"] == head
    journal.close()


def test_two_writers_commit_only_one_intent(tmp_path):
    directory, registered, items, attempt = fixture(tmp_path)
    seed = S1InstallJournal(directory, registered, items, attempt)
    row = copy.deepcopy(seed.items[0])
    seed.close()
    barrier = Barrier(2)

    def writer():
        journal = S1InstallJournal(directory, registered, items, attempt)
        barrier.wait()
        try:
            return journal.begin_create(row)
        finally:
            journal.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: writer(), range(2)))
    assert sorted(results) == ["IntentDurable", "UnknownRequestOutcome"]
    reopened = S1InstallJournal(directory, registered, items, attempt)
    assert reopened.snapshot()["unknown_request_outcome"] is True
    assert reopened.c.execute("SELECT count(*) FROM events").fetchone()[0] == 1
    reopened.close()


def test_scope_and_manifest_cannot_be_rebound_after_restart(tmp_path):
    directory, registered, items, attempt = fixture(tmp_path)
    journal = S1InstallJournal(directory, registered, items, attempt)
    journal.close()
    with pytest.raises(ValueError, match="S1InstallScopeChanged"):
        S1InstallJournal(directory, registered, items, str(uuid4()))
    altered = copy.deepcopy(items)
    altered.reverse()
    with pytest.raises(ValueError, match="S1InstallScopeChanged"):
        S1InstallJournal(directory, registered, altered, attempt)


def test_private_directory_and_file_boundaries(tmp_path):
    directory, registered, items, attempt = fixture(tmp_path)
    directory.chmod(0o755)
    with pytest.raises(ValueError, match="S1InstallPrivateDirectoryRequired"):
        S1InstallJournal(directory, registered, items, attempt)
    directory.chmod(0o700)
    alias = tmp_path / "alias"
    alias.symlink_to(directory)
    with pytest.raises(ValueError, match="S1InstallPrivateDirectoryRequired"):
        S1InstallJournal(alias, registered, items, attempt)
    journal = S1InstallJournal(directory, registered, items, attempt)
    journal.close()
    database = directory / "s1-install.sqlite"
    database.chmod(0o644)
    with pytest.raises(ValueError, match="S1InstallPrivateJournalRequired"):
        S1InstallJournal(directory, registered, items, attempt)
    database.chmod(0o600)
    assert os.stat(database).st_nlink == 1


def test_read_only_open_never_creates_or_writes_install_journal(tmp_path):
    directory, registered, items, attempt = fixture(tmp_path)
    with pytest.raises(FileNotFoundError):
        S1InstallJournal(directory, registered, items, attempt, read_only=True)
    assert list(directory.iterdir()) == []

    writer = S1InstallJournal(directory, registered, items, attempt)
    writer.close()
    database = directory / "s1-install.sqlite"
    before = database.read_bytes()
    reader = S1InstallJournal(directory, registered, items, attempt, read_only=True)
    assert reader.snapshot()["event_head"] == "0" * 64
    assert reader.durable_status() == {
        "event_head": "0" * 64,
        "created": [],
        "created_responses": 0,
        "unknown_request_outcome": False,
    }
    with pytest.raises(ValueError, match="S1InstallJournalReadOnly"):
        reader.begin_create(reader.items[0])
    reader.close()
    assert database.read_bytes() == before


@pytest.mark.parametrize("state", ["absent", "empty", "wrong-scope"])
def test_existing_only_recovery_never_initializes_or_repairs_S1(tmp_path, state):
    directory, registered, items, attempt = fixture(tmp_path)
    path = directory / "s1-install.sqlite"
    if state == "empty":
        path.touch(mode=0o600)
    elif state == "wrong-scope":
        with_journal = S1InstallJournal(directory, registered, items, attempt)
        with_journal.close()
        attempt = str(uuid4())
    before = path.read_bytes() if path.exists() else None
    with pytest.raises((FileNotFoundError, sqlite3.DatabaseError, ValueError)):
        S1InstallJournal(directory, registered, items, attempt, existing_only=True)
    assert (path.read_bytes() if path.exists() else None) == before
    assert not path.with_name(path.name + "-journal").exists()


def test_existing_only_open_cannot_recreate_deleted_path_in_connect_race(tmp_path, monkeypatch):
    directory, registered, items, attempt = fixture(tmp_path)
    journal = S1InstallJournal(directory, registered, items, attempt)
    journal.close()
    path = directory / "s1-install.sqlite"
    connect = sqlite3.connect

    def removed(database, **kwargs):
        assert kwargs["uri"] and str(database).endswith("?mode=rw")
        path.rename(directory / "retained-original-TEST.sqlite")
        return connect(database, **kwargs)

    monkeypatch.setattr(sqlite3, "connect", removed)
    with pytest.raises(sqlite3.OperationalError):
        S1InstallJournal(directory, registered, items, attempt, existing_only=True)
    assert not path.exists()  # No O_CREAT, DDL, replacement or silent recovery store.


def test_immutable_rows_and_hash_chain_detect_inserted_corruption(tmp_path):
    directory, registered, items, attempt = fixture(tmp_path)
    journal = S1InstallJournal(directory, registered, items, attempt)
    journal.begin_create(journal.items[0])
    with pytest.raises(sqlite3.DatabaseError):
        journal.c.execute("UPDATE events SET body='{}' WHERE seq=1")
    journal.c.execute(
        "INSERT INTO events(seq,body,previous_hash,event_hash) VALUES (?,?,?,?)",
        (2, "{}", "0" * 64, "0" * 64),
    )
    journal.close()
    with pytest.raises(ValueError, match="S1InstallJournalCorrupt"):
        S1InstallJournal(directory, registered, items, attempt)


def test_failed_write_rolls_back_intent_without_partial_history(tmp_path):
    directory, registered, items, attempt = fixture(tmp_path)
    journal = S1InstallJournal(directory, registered, items, attempt)
    original = journal._append

    def fail_after_insert(event, previous):
        original(event, previous)
        raise OSError("simulated journal write failure")

    journal._append = fail_after_insert
    with pytest.raises(OSError, match="simulated journal write failure"):
        journal.begin_create(journal.items[0])
    assert journal.c.execute("SELECT count(*) FROM events").fetchone()[0] == 0
    journal.close()
    reopened = S1InstallJournal(directory, registered, items, attempt)
    assert reopened.snapshot()["event_head"] == "0" * 64
    assert reopened.begin_create(reopened.items[0]) == "IntentDurable"
    reopened.close()


def test_pilot_eight_responses_survive_restart_and_never_delete_preexisting_namespaces(tmp_path):
    registered, target, items = pilot_fixture()
    directory = tmp_path / "pilot-install"
    directory.mkdir(mode=0o700)
    attempt = str(uuid4())
    journal = S1InstallJournal(directory, registered, items, attempt, pilot_target=target)
    assert len(journal.items) == 8
    assert "Namespace" not in {row["kind"] for row in journal.items}
    for row in journal.items:
        assert journal.begin_create(row) == "IntentDurable"
        assert journal.record_response(row, response(row)) == "ResponseDurable"
    snapshot = journal.snapshot()
    report = journal.rollback_review()
    journal.close()
    assert snapshot["created_responses"] == 8
    assert snapshot["create_authorized"] is False
    assert report["missing_create_responses"] == []
    assert len(report["proposed_uid_precondition_deletes"]) == 8
    assert all(row["kind"] != "Namespace" for row in report["proposed_uid_precondition_deletes"])
    assert all(
        not row["requires_child_inventory_before_namespace_cleanup"]
        for row in report["proposed_uid_precondition_deletes"]
    )
    assert all(
        row["body"]["preconditions"]["uid"] for row in report["proposed_uid_precondition_deletes"]
    )
    assert report["delete_authorized"] is False
    assert report["cleanup_complete"] is False
    reopened = S1InstallJournal(directory, registered, items, attempt, pilot_target=target)
    assert reopened.snapshot() == snapshot
    assert reopened.rollback_review() == report
    reopened.close()


def test_pilot_unknown_request_outcome_survives_restart_and_blocks_rollback(tmp_path):
    registered, target, items = pilot_fixture()
    directory = tmp_path / "pilot-install"
    directory.mkdir(mode=0o700)
    attempt = str(uuid4())
    journal = S1InstallJournal(directory, registered, items, attempt, pilot_target=target)
    first, second = journal.items[:2]
    assert journal.begin_create(first) == "IntentDurable"
    journal.close()
    reopened = S1InstallJournal(directory, registered, items, attempt, pilot_target=target)
    assert reopened.begin_create(first) == "UnknownRequestOutcome"
    with pytest.raises(ValueError, match="S1InstallCreateOrderOrUnknown"):
        reopened.begin_create(second)
    report = reopened.rollback_review()
    assert len(report["missing_create_responses"]) == 8
    assert report["proposed_uid_precondition_deletes"] == []
    assert reopened.snapshot()["unknown_request_outcome"] is True
    reopened.close()


def test_pilot_target_uid_or_mode_cannot_be_rebound_to_existing_journal(tmp_path):
    registered, target, items = pilot_fixture()
    directory = tmp_path / "pilot-install"
    directory.mkdir(mode=0o700)
    attempt = str(uuid4())
    journal = S1InstallJournal(directory, registered, items, attempt, pilot_target=target)
    journal.close()
    altered = copy.deepcopy(target)
    altered["trial_namespace_uid"] = str(uuid4())
    with pytest.raises(ValueError, match="S1InstallScopeChanged"):
        S1InstallJournal(directory, registered, items, attempt, pilot_target=altered)
    with pytest.raises(ValueError, match="S1ObjectCount"):
        S1InstallJournal(directory, registered, items, attempt)


def test_pilot_two_writers_commit_one_intent(tmp_path):
    registered, target, items = pilot_fixture()
    directory = tmp_path / "pilot-install"
    directory.mkdir(mode=0o700)
    attempt = str(uuid4())
    seed = S1InstallJournal(directory, registered, items, attempt, pilot_target=target)
    row = copy.deepcopy(seed.items[0])
    seed.close()
    barrier = Barrier(2)

    def writer():
        journal = S1InstallJournal(directory, registered, items, attempt, pilot_target=target)
        barrier.wait()
        try:
            return journal.begin_create(row)
        finally:
            journal.close()

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: writer(), range(2)))
    assert sorted(results) == ["IntentDurable", "UnknownRequestOutcome"]
