"""LOCAL current-prefix races: actual SQLite/process/API, TEST source and NRI.

No sensor recovery, allocation/fence, GPU or accounting authority is created.
"""

# ruff: noqa: F401,F811

import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest
from conftest import query
from gpu_platform_agent.observation_outbox import ObservationOutbox
from test_nri_live_readiness import check_prefix, prefix
from test_observation_ingest import obs
from test_observation_outbox import put


def retained(box):
    return {
        table: box.c.execute("SELECT * FROM " + table + " ORDER BY 1,2").fetchall()
        for table in ("batches", "acks", "archive_witnesses")
    }


def quarantine_other(directory, registered):
    other = ObservationOutbox(directory, registered, existing_only=True)
    try:
        with pytest.raises(ValueError, match="^TESTConcurrentConflict$"):
            other.quarantine("TESTConcurrentConflict")
        return other.status()
    finally:
        other.close()


CHILD = """
import json, sys
from gpu_platform_agent.observation_outbox import ObservationOutbox
value = json.load(sys.stdin)
box = ObservationOutbox(value['directory'], value['registered'], existing_only=True)
try:
    try:
        box.quarantine('TESTConcurrentConflict')
    except ValueError as error:
        assert str(error) == 'TESTConcurrentConflict'
    else:
        raise AssertionError('quarantine must fail closed')
    print(json.dumps(box.status()))
finally:
    box.close()
"""


@pytest.mark.parametrize("writer", ["thread", "process"])
@pytest.mark.parametrize(
    "phase", ["session-before", "receipt-first", "receipt-last", "session-after"]
)
def test_concurrent_durable_quarantine_cannot_return_current(h, prefix, writer, phase):
    box, rows, remote = prefix
    raw_before = retained(box)
    changes_before = box.c.total_changes
    tables = ("ledger", "credit_holds", "reservations", "usage_intervals")
    central_before = {table: query(h, "SELECT * FROM control." + table) for table in tables}
    calls, effects = [], []

    def run_writer():
        assert not box.c.in_transaction, "no remote I/O while holding a local snapshot"
        if writer == "thread":
            with ThreadPoolExecutor(max_workers=1) as pool:
                status = pool.submit(quarantine_other, box.directory, box.registered).result(20)
        else:
            child = subprocess.run(
                [sys.executable, "-B", "-c", CHILD],
                input=json.dumps(dict(directory=str(box.directory), registered=box.registered)),
                text=True,
                capture_output=True,
                timeout=20,
                check=True,
            )
            assert not child.stderr
            status = json.loads(child.stdout)
        assert status["quarantined"]
        assert status["retained"] == status["acknowledged"] == 2
        effects.append(writer)

    session, receipt = remote.get_session, remote.get_receipt

    def get_session(sid):
        value = session(sid)  # real API response before the local conflicting relay commit
        label = "session-before" if not calls else "session-after"
        calls.append(label)
        if label == phase:
            run_writer()
        return value

    def get_receipt(sid, seq):
        value = receipt(sid, seq)
        label = "receipt-first" if seq == 1 else "receipt-last"
        calls.append(label)
        if label == phase:
            run_writer()
        return value

    remote.get_session, remote.get_receipt = get_session, get_receipt
    remote.append_batch = lambda _: pytest.fail("currentness must not upload")
    with pytest.raises(ValueError, match="^OutboxQuarantined$"):
        check_prefix(box, rows, remote)
    assert effects == [writer]
    assert retained(box) == raw_before
    assert box.c.total_changes == changes_before
    assert not box.c.in_transaction
    assert central_before == {t: query(h, "SELECT * FROM control." + t) for t in tables}

    # A keyless recovery process must retain the same conflict, never bootstrap a
    # clean empty tail or call central endpoints to recover readiness.
    reopened = ObservationOutbox(box.directory, box.registered, existing_only=True)
    try:
        assert reopened.private_key is None and retained(reopened) == raw_before
        assert reopened.status()["quarantined"]
        remote.get_session = lambda _: pytest.fail("already quarantined before remote I/O")
        with pytest.raises(ValueError, match="^OutboxQuarantined$"):
            check_prefix(reopened, rows, remote)
        assert reopened.c.total_changes == 0 and not reopened.c.in_transaction
    finally:
        reopened.close()


@pytest.mark.parametrize("callback", [False, True])
def test_local_snapshot_pair_releases_lock_for_ordinary_callback(prefix, monkeypatch, callback):
    box, rows, remote = prefix
    changes_before, snapshots = box.c.total_changes, []
    validate = box.validate

    def validate_snapshot():
        snapshots.append(box.c.in_transaction)
        validate()

    monkeypatch.setattr(box, "validate", validate_snapshot)
    session, receipt = remote.get_session, remote.get_receipt

    def get_session(sid):
        assert not box.c.in_transaction
        return session(sid)

    def get_receipt(sid, seq):
        assert not box.c.in_transaction
        if callback and seq == 1:
            # Real second SQLite connection can commit DURING a remote read.
            other = ObservationOutbox(box.directory, box.registered, box.private_key)
            try:
                put(other, rows[2])
            finally:
                other.close()
        return receipt(sid, seq)

    remote.get_session, remote.get_receipt = get_session, get_receipt
    result = check_prefix(box, rows, remote)
    assert result["synchronized_prefix_current"]
    assert result["uploaded"] == result["local_ACK_writes"] == 0
    assert result["accounting_eligible"] is result["execution_enabled"] is False
    assert snapshots == [True, True]
    assert box.c.total_changes == changes_before and not box.c.in_transaction


@pytest.mark.parametrize("failed_snapshot", [1, 2])
def test_snapshot_read_failure_releases_transaction_without_repair(
    prefix, monkeypatch, failed_snapshot
):
    box, rows, remote = prefix
    raw_before, calls = retained(box), []
    validate = box.validate

    def fail_read():
        calls.append(box.c.in_transaction)
        if len(calls) == failed_snapshot:
            raise ValueError("TESTSnapshotReadFailure")
        validate()

    monkeypatch.setattr(box, "validate", fail_read)
    with pytest.raises(ValueError, match="^TESTSnapshotReadFailure$"):
        check_prefix(box, rows, remote)
    assert calls == [True] * failed_snapshot
    assert not box.c.in_transaction and not box.status()["quarantined"]
    assert retained(box) == raw_before
    reopened = ObservationOutbox(box.directory, box.registered, existing_only=True)
    try:
        assert check_prefix(reopened, rows, remote)["synchronized_prefix_current"]
        assert retained(reopened) == raw_before and reopened.c.total_changes == 0
        assert not reopened.c.in_transaction
    finally:
        reopened.close()
