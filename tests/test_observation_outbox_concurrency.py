"""Native SQLite relay races; synthetic central responses confer no authority."""

# ruff: noqa: F811

import copy
import sqlite3
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from conftest import query
from gpu_platform_agent import observation_archive
from gpu_platform_agent.observation_outbox import ObservationOutbox
from gpu_platform_evidence import canonical, digest
from test_observation_ingest import (
    batches,
    obs,  # noqa: F401
    registration,
)
from test_observation_outbox import Remote as ApiRemote


def prepared(tmp_path):
    key, registered = registration()
    body = batches(registered)[0]
    directory = tmp_path / "outbox"
    with_box = ObservationOutbox(directory, registered, key)
    with_box.append({"body": body, "head": digest(body)})
    envelope = with_box.c.execute("SELECT envelope FROM batches").fetchone()[0]
    from gpu_platform_agent.strict_json import decode_retained_json

    envelope = decode_retained_json(envelope)
    receipt = {
        **{
            name: envelope["body"][name]
            for name in (
                "source_id",
                "epoch",
                "registration_revision",
                "registration_digest",
                "batch_hash",
            )
        },
        "session_id": body["session_id"],
        "sequence": 1,
        "envelope_hash": digest(envelope),
        "id": str(uuid4()),
        "decision": "Accepted",
        "accounting_eligible": False,
        "execution_enabled": False,
    }
    with_box.close()
    return directory, registered, body, envelope, receipt


class Remote:
    def __init__(self, receipt, *, barrier=None, on_receipt=None):
        self.receipt, self.barrier, self.on_receipt = receipt, barrier, on_receipt

    def list_sessions(self):
        return {"items": []}

    def get_session(self, _sid):
        return None

    def get_receipt(self, _sid, _seq):
        if self.barrier:
            self.barrier.wait(timeout=20)
        if self.on_receipt:
            self.on_receipt()
        return copy.deepcopy(self.receipt)

    def append_batch(self, _envelope):
        pytest.fail("existing central receipt must be looked up, not reposted")


def test_twenty_relays_keep_one_ack_and_restart_without_repost(tmp_path):
    directory, registered, body, _envelope, receipt = prepared(tmp_path)
    barrier = threading.Barrier(20)

    def flush(_index):
        box = ObservationOutbox(directory, registered)
        try:
            return box.flush(Remote(receipt, barrier=barrier))
        finally:
            box.close()

    with ThreadPoolExecutor(max_workers=20) as workers:
        results = list(workers.map(flush, range(20)))
    assert sum(row["delivered"] for row in results) == 1
    assert all(row["acknowledged"] == 1 and not row["quarantined"] for row in results)
    reopened = ObservationOutbox(directory, registered)
    try:
        assert reopened.flush(Remote(receipt))["delivered"] == 0
        assert reopened.lookup(body["session_id"], 1, digest(body))
        assert reopened.c.execute("SELECT count(*) FROM acks").fetchone() == (1,)
    finally:
        reopened.close()


def test_inflight_quarantine_prevents_local_ack(tmp_path):
    directory, registered, _body, _envelope, receipt = prepared(tmp_path)
    box, other = ObservationOutbox(directory, registered), ObservationOutbox(directory, registered)

    def quarantine():
        with other.c:
            other.c.execute("INSERT INTO quarantine VALUES ('concurrent conflict')")

    try:
        with pytest.raises(ValueError, match="OutboxQuarantined"):
            box.flush(Remote(receipt, on_receipt=quarantine))
        assert box.status()["acknowledged"] == 0
        assert box.status()["retained"] == 1
    finally:
        box.close()
        other.close()


class TransactionGuard:
    def __init__(self, connection):
        self.connection = connection

    def execute(self, sql, *args):
        if sql.startswith("SELECT state,body FROM archive_witnesses"):
            assert self.connection.in_transaction, "witness comparison must hold the writer lock"
        return self.connection.execute(sql, *args)

    def __getattr__(self, name):
        return getattr(self.connection, name)

    def __enter__(self):
        return self.connection.__enter__()

    def __exit__(self, *args):
        return self.connection.__exit__(*args)


def archive_response(registered, body, envelope, receipt, *, state="ArchiveVerified"):
    bundle = {
        "schema": "observation-archive-v1",
        "registration": registered,
        "raw": body,
        "envelope": envelope,
        "receipt": receipt,
    }
    return {
        "descriptor": {
            "protocol": "observation-archive-v1",
            "session_id": body["session_id"],
            "sequence": 1,
            "receipt": receipt,
            "accounting_eligible": False,
            "execution_enabled": False,
            "state": state,
            "archive_id": str(uuid4()),
            "store_id": str(uuid4()),
            "object_hash": digest(bundle),
            "object_bytes": len(canonical(bundle)),
        },
        "bundle": bundle,
    }


class ArchiveRemote:
    def __init__(self, box, response):
        self.box, self.response = box, response

    def get_archive(self, _sid, _seq):
        assert not self.box.c.in_transaction, "remote I/O must not hold SQLite writer lock"
        return copy.deepcopy(self.response)


def test_archive_compares_and_writes_under_one_native_transaction(tmp_path):
    directory, registered, body, envelope, receipt = prepared(tmp_path)
    box = ObservationOutbox(directory, registered)
    box.c = TransactionGuard(box.c)
    response = archive_response(registered, body, envelope, receipt)
    try:
        observation_archive.inspect(
            box, ArchiveRemote(box, response), body["session_id"], 1, receipt
        )
        assert box.c.execute("SELECT count(*) FROM archive_witnesses").fetchone() == (1,)
        assert not box.c.in_transaction
    finally:
        box.close()


def test_native_postgres_twenty_relay_replays_preserve_central_accounting(h, obs, submit, tmp_path):
    from gpu_platform.application.scheduler import Scheduler
    from test_credit_execution import setup
    from test_quota_accounting import prepared as prepare_workload

    setup(h)
    attempt = prepare_workload(h, submit, "active-credit-relay")
    assert Scheduler(h.db.uow, h.runtime).admit(attempt)
    assert (
        query(h, "SELECT initial_microcredits FROM control.credit_holds")[0]["initial_microcredits"]
        > 0
    )
    key, registered, _token, _values = obs
    body = batches(registered)[0]
    directory = tmp_path / "api-outbox"
    box = ObservationOutbox(directory, registered, key)
    box.append({"body": body, "head": digest(body)})
    box.close()
    tables = ("ledger", "credit_holds", "reservations", "quota_buckets")
    before = {name: query(h, f"SELECT * FROM control.{name} ORDER BY 1") for name in tables}
    barrier = threading.Barrier(20)

    class ConcurrentRemote(ApiRemote):
        def get_receipt(self, sid, seq):
            receipt = super().get_receipt(sid, seq)
            barrier.wait(timeout=30)
            return receipt

    def flush(_index):
        box = ObservationOutbox(directory, registered)
        try:
            return box.flush(ConcurrentRemote(h, obs))
        finally:
            box.close()

    with ThreadPoolExecutor(max_workers=20) as workers:
        results = list(workers.map(flush, range(20)))
    assert sum(row["delivered"] for row in results) == 1
    assert all(row["acknowledged"] == 1 and not row["accounting_eligible"] for row in results)
    assert query(h, "SELECT count(*) AS count FROM control.observation_batches")[0]["count"] == 1
    assert (
        query(h, "SELECT maximum_sequence FROM control.observation_sessions")[0]["maximum_sequence"]
        == 1
    )
    assert before == {name: query(h, f"SELECT * FROM control.{name} ORDER BY 1") for name in tables}
    reopened = ObservationOutbox(directory, registered)
    try:
        remote = ApiRemote(h, obs)
        remote.append_batch = lambda _envelope: pytest.fail("restart must use the central receipt")
        assert reopened.flush(remote)["delivered"] == 0
    finally:
        reopened.close()


@pytest.mark.parametrize("field", ["id", "decision"])
def test_concurrent_different_receipt_is_quarantined_without_overwrite(tmp_path, field):
    directory, registered, body, _envelope, receipt = prepared(tmp_path)
    box, other = ObservationOutbox(directory, registered), ObservationOutbox(directory, registered)
    changed = {**receipt, field: str(uuid4()) if field == "id" else "Gap"}

    def acknowledge_elsewhere():
        assert other._acknowledge(body["session_id"], 1, changed)

    try:
        with pytest.raises(ValueError, match="ReceiptConflict"):
            box.flush(Remote(receipt, on_receipt=acknowledge_elsewhere))
        assert box.status()["quarantined"]
        assert (
            box.c.execute("SELECT receipt FROM acks").fetchone()[0] == canonical(changed).decode()
        )
        assert box.status()["retained"] == 1
        assert not box.c.in_transaction
    finally:
        box.close()
        other.close()


class FaultConnection(TransactionGuard):
    def __init__(self, connection, fault):
        super().__init__(connection)
        self.fault = fault

    def execute(self, sql, *args):
        if sql.startswith("INSERT INTO acks") and self.fault == "insert":
            raise sqlite3.OperationalError("synthetic disk failure before ACK insert")
        if (
            sql.startswith("INSERT OR IGNORE INTO archive_witnesses")
            and self.fault == "witness-insert"
        ):
            raise sqlite3.OperationalError("synthetic disk failure before witness insert")
        return super().execute(sql, *args)

    def commit(self):
        if self.fault == "after-commit":
            self.connection.commit()
        raise OSError("synthetic ACK commit response loss")


@pytest.mark.parametrize("fault", ["insert", "before-commit", "after-commit"])
def test_ack_failure_and_unknown_commit_resume_from_durable_receipt(tmp_path, fault):
    directory, registered, body, _envelope, receipt = prepared(tmp_path)
    box = ObservationOutbox(directory, registered)
    box.c = FaultConnection(box.c, fault)
    try:
        with pytest.raises((sqlite3.OperationalError, OSError)):
            box.flush(Remote(receipt))
        assert not box.c.in_transaction
        assert box.status()["retained"] == 1 and not box.status()["quarantined"]
    finally:
        box.close()
    reopened = ObservationOutbox(directory, registered)
    try:
        result = reopened.flush(Remote(receipt))
        assert result["delivered"] == (0 if fault == "after-commit" else 1)
        assert result["acknowledged"] == 1
        assert reopened.lookup(body["session_id"], 1, digest(body))
    finally:
        reopened.close()


@pytest.mark.parametrize("fault", ["store_id", "archive_id", "rollback", "quarantine"])
def test_current_witness_conflict_or_quarantine_preserves_bytes(tmp_path, fault):
    directory, registered, body, envelope, receipt = prepared(tmp_path)
    response = archive_response(registered, body, envelope, receipt)
    box = ObservationOutbox(directory, registered)
    try:
        observation_archive.inspect(
            box, ArchiveRemote(box, response), body["session_id"], 1, receipt
        )
        old = box.c.execute("SELECT * FROM archive_witnesses").fetchall()
        changed = copy.deepcopy(response)
        if fault in {"store_id", "archive_id"}:
            changed["descriptor"][fault] = str(uuid4())
        elif fault == "rollback":
            changed["descriptor"]["state"] = "Hot"
        else:
            with box.c:
                box.c.execute("INSERT INTO quarantine VALUES ('concurrent conflict')")
        reason = "OutboxQuarantined" if fault == "quarantine" else "CentralArchiveRollback"
        with pytest.raises(ValueError, match=reason):
            observation_archive.inspect(
                box, ArchiveRemote(box, changed), body["session_id"], 1, receipt
            )
        assert old == box.c.execute("SELECT * FROM archive_witnesses").fetchall()
        assert not box.c.in_transaction
        assert box.status()["quarantined"] and box.status()["retained"] == 1
        assert box.status()["acknowledged"] == 0
    finally:
        box.close()


@pytest.mark.parametrize("state", ["ArchiveVerified", "RawPurged"])
def test_twenty_same_archive_witnesses_are_idempotent(tmp_path, state):
    directory, registered, body, envelope, receipt = prepared(tmp_path)
    response = archive_response(registered, body, envelope, receipt, state=state)
    barrier = threading.Barrier(20)

    def inspect(_index):
        box = ObservationOutbox(directory, registered)

        class ConcurrentArchiveRemote(ArchiveRemote):
            def get_archive(self, sid, seq):
                value = super().get_archive(sid, seq)
                barrier.wait(timeout=20)
                return value

        try:
            observation_archive.inspect(
                box, ConcurrentArchiveRemote(box, response), body["session_id"], 1, receipt
            )
            return box.status()
        finally:
            box.close()

    with ThreadPoolExecutor(max_workers=20) as workers:
        results = list(workers.map(inspect, range(20)))
    assert all(row["retained"] == 1 and not row["quarantined"] for row in results)
    reopened = ObservationOutbox(directory, registered)
    try:
        assert reopened.c.execute("SELECT count(*) FROM archive_witnesses").fetchone() == (1,)
        observation_archive.inspect(
            reopened, ArchiveRemote(reopened, response), body["session_id"], 1, receipt
        )
        assert reopened.c.execute("SELECT count(*) FROM archive_witnesses").fetchone() == (1,)
    finally:
        reopened.close()


@pytest.mark.parametrize("fault", ["witness-insert", "before-commit", "after-commit"])
def test_witness_write_failure_and_unknown_commit_resume_without_raw_loss(tmp_path, fault):
    directory, registered, body, envelope, receipt = prepared(tmp_path)
    response = archive_response(registered, body, envelope, receipt)
    box = ObservationOutbox(directory, registered)
    box.c = FaultConnection(box.c, fault)
    try:
        with pytest.raises((sqlite3.OperationalError, OSError)):
            observation_archive.inspect(
                box, ArchiveRemote(box, response), body["session_id"], 1, receipt
            )
        assert not box.c.in_transaction
        assert box.status()["retained"] == 1 and not box.status()["quarantined"]
    finally:
        box.close()
    reopened = ObservationOutbox(directory, registered)
    try:
        expected = 1 if fault == "after-commit" else 0
        assert reopened.c.execute("SELECT count(*) FROM archive_witnesses").fetchone() == (
            expected,
        )
        observation_archive.inspect(
            reopened, ArchiveRemote(reopened, response), body["session_id"], 1, receipt
        )
        assert reopened.c.execute("SELECT count(*) FROM archive_witnesses").fetchone() == (1,)
        assert reopened.lookup(body["session_id"], 1, digest(body))
    finally:
        reopened.close()


def test_native_writer_contention_does_not_ack_or_quarantine(tmp_path):
    directory, registered, _body, _envelope, receipt = prepared(tmp_path)
    box, other = ObservationOutbox(directory, registered), ObservationOutbox(directory, registered)
    box.c.execute("PRAGMA busy_timeout=10")
    other.c.execute("BEGIN IMMEDIATE")
    try:
        with pytest.raises(sqlite3.OperationalError, match="locked"):
            box.flush(Remote(receipt))
        assert not box.c.in_transaction
        assert box.status()["acknowledged"] == 0 and not box.status()["quarantined"]
        other.c.rollback()
        assert box.flush(Remote(receipt))["delivered"] == 1
    finally:
        other.c.rollback()
        box.close()
        other.close()


def test_abrupt_process_exit_after_ack_commit_preserves_one_receipt(tmp_path):
    directory, registered, body, _envelope, receipt = prepared(tmp_path)
    inputs = tmp_path / "fixture-inputs.json"
    inputs.write_bytes(
        canonical({"directory": str(directory), "registered": registered, "receipt": receipt})
    )
    inputs.chmod(0o600)
    command = """
import json, os, sys
from gpu_platform_agent.observation_outbox import ObservationOutbox
value = json.load(open(sys.argv[1]))
box = ObservationOutbox(value['directory'], value['registered'])
receipt = value['receipt']
assert box._acknowledge(receipt['session_id'], 1, receipt)
os._exit(73)
"""
    result = subprocess.run(
        [sys.executable, "-c", command, str(inputs)], capture_output=True, timeout=20
    )
    assert result.returncode == 73 and not result.stdout and not result.stderr
    reopened = ObservationOutbox(directory, registered)
    try:
        assert reopened.flush(Remote(receipt))["delivered"] == 0
        assert reopened.c.execute("SELECT receipt FROM acks").fetchall() == [
            (canonical(receipt).decode(),)
        ]
        assert reopened.lookup(body["session_id"], 1, digest(body))
    finally:
        reopened.close()
