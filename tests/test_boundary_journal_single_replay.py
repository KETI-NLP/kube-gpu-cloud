"""One complete replay per fresh read; synthetic SQLite, never GPU authority."""

import json
from uuid import uuid4

import pytest
import test_boundary_events as fixtures
from cryptography.exceptions import InvalidSignature
from gpu_platform_agent.boundary_journal import BoundaryJournal
from gpu_platform_evidence import boundary_events as contract
from gpu_platform_evidence import canonical

setup = fixtures.setup


def records(journal):
    return journal.db.execute("SELECT sequence,body FROM records ORDER BY sequence").fetchall()


def counted(monkeypatch):
    original, calls = contract.replay, []

    def replay(bundle, binding, key, *args, **kwargs):
        calls.append(bundle)
        return original(bundle, binding, key, *args, **kwargs)

    monkeypatch.setattr(contract, "replay", replay)
    return calls


@pytest.mark.parametrize("method", ["bundle", "state"])
def test_fresh_read_performs_exactly_one_complete_replay(setup, monkeypatch, method):
    root, keys, binding, request = setup
    with BoundaryJournal(root / "journal", binding, keys[0], create=True) as journal:
        journal.append("Prepare", request["operation_id"], request)
        before = records(journal)
        calls = counted(monkeypatch)
        value = getattr(journal, method)()
        assert len(calls) == 1
        assert value and records(journal) == before
        # A second read validates a NEW decoded snapshot, not prior approval.
        getattr(journal, method)()
        assert len(calls) == 2 and calls[0] is not calls[1]


def test_append_validates_existing_and_prospective_history_once_each(setup, monkeypatch):
    root, keys, binding, request = setup
    with BoundaryJournal(root / "journal", binding, keys[0], create=True) as journal:
        calls = counted(monkeypatch)
        result = journal.append("Prepare", request["operation_id"], request)
        assert len(calls) == 2 and calls[0] is calls[1]
        assert result["sequence"] == 1 and len(records(journal)) == 1


@pytest.mark.parametrize("method", ["bundle", "state"])
def test_warm_read_cannot_hide_later_corrupt_raw_history(setup, method):
    root, keys, binding, request = setup
    with BoundaryJournal(root / "journal", binding, keys[0], create=True) as journal:
        journal.append("Prepare", request["operation_id"], request)
        getattr(journal, method)()
        # Deliberate corruption of this NEW TEST SQLite only, never an old DB.
        journal.db.execute("DROP TRIGGER records_no_update")
        value = json.loads(records(journal)[0][1])
        value["body"]["observed_ns"] += 1
        journal.db.execute("UPDATE records SET body=?", (canonical(value).decode(),))
        corrupted = records(journal)
        with pytest.raises((InvalidSignature, ValueError)):
            getattr(journal, method)()
        assert records(journal) == corrupted


@pytest.mark.parametrize("method", ["bundle", "state"])
@pytest.mark.parametrize("limit", ["MAX_RECORDS", "MAX_BYTES"])
def test_warm_read_rechecks_current_bounds_without_mutation(setup, monkeypatch, method, limit):
    root, keys, binding, request = setup
    with BoundaryJournal(root / "journal", binding, keys[0], create=True) as journal:
        journal.append("Prepare", request["operation_id"], request)
        getattr(journal, method)()
        before = records(journal)
        monkeypatch.setattr(contract, limit, 0)
        with pytest.raises(ValueError):
            getattr(journal, method)()
        assert records(journal) == before


@pytest.mark.parametrize("method", ["bundle", "state"])
@pytest.mark.parametrize("error", [ValueError("TEST denied"), KeyboardInterrupt("TEST control")])
def test_current_replay_denial_propagates_same_object_without_writes(
    setup, monkeypatch, method, error
):
    root, keys, binding, _request = setup
    with BoundaryJournal(root / "journal", binding, keys[0], create=True) as journal:
        before, calls = records(journal), []

        def denied(*args, **kwargs):
            calls.append(True)
            raise error

        monkeypatch.setattr(contract, "replay", denied)
        with pytest.raises(type(error)) as caught:
            getattr(journal, method)()
        assert caught.value is error and calls == [True] and records(journal) == before


def test_returned_mutable_data_is_never_reused_and_binding_still_current(setup):
    root, keys, binding, request = setup
    with BoundaryJournal(root / "journal", binding, keys[0], create=True) as journal:
        journal.append("Prepare", request["operation_id"], request)
        expected = journal.state()
        journal.bundle()["records"].clear()
        journal.state()["operations"].clear()
        assert journal.state() == expected
        before = records(journal)
        journal.binding["boot_id"] = str(uuid4())
        with pytest.raises(ValueError):
            journal.state()
        assert records(journal) == before


def test_reopen_revalidates_same_raw_history_and_false_authority(setup):
    root, keys, binding, request = setup
    directory = root / "journal"
    with BoundaryJournal(directory, binding, keys[0], create=True) as journal:
        journal.append("Prepare", request["operation_id"], request)
        expected, before = journal.state(), records(journal)
    with BoundaryJournal(directory, binding, keys[0]) as reopened:
        assert reopened.state() == expected and records(reopened) == before
        assert all(
            reopened.state()[key] is False
            for key in ("accounting_eligible", "release_verified", "execution_enabled")
        )
