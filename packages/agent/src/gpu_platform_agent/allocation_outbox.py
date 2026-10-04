"""Owner-private allocation snapshot outbox with lookup-before-retry ACK."""

import json
import os
import sqlite3
import stat
from pathlib import Path

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_authority import ZERO, registration, signed, verify

SCHEMA = """
CREATE TABLE IF NOT EXISTS scope(body TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS snapshots(session TEXT,seq INTEGER,raw TEXT NOT NULL,envelope TEXT NOT NULL,PRIMARY KEY(session,seq));
CREATE TABLE IF NOT EXISTS acks(session TEXT,seq INTEGER,receipt TEXT NOT NULL,PRIMARY KEY(session,seq),FOREIGN KEY(session,seq) REFERENCES snapshots(session,seq));
CREATE TABLE IF NOT EXISTS quarantine(reason TEXT NOT NULL);
CREATE TRIGGER IF NOT EXISTS allocation_snapshot_update BEFORE UPDATE ON snapshots BEGIN SELECT RAISE(ABORT,'immutable allocation snapshot'); END;
CREATE TRIGGER IF NOT EXISTS allocation_snapshot_delete BEFORE DELETE ON snapshots BEGIN SELECT RAISE(ABORT,'retained allocation snapshot'); END;
CREATE TRIGGER IF NOT EXISTS allocation_ack_update BEFORE UPDATE ON acks BEGIN SELECT RAISE(ABORT,'immutable allocation receipt'); END;
CREATE TRIGGER IF NOT EXISTS allocation_ack_delete BEFORE DELETE ON acks BEGIN SELECT RAISE(ABORT,'retained allocation receipt'); END;
"""


def check(value, reason):
    if not value:
        raise ValueError(reason)


def decode(raw):
    value = json.loads(raw)
    check(canonical(value).decode() == raw, "NonCanonicalRetainedJSON")
    return value


def _schema(connection):
    return {
        row[1]: row
        for row in connection.execute("SELECT type,name,tbl_name,sql FROM sqlite_schema")
    }


def _expected_schema():
    with sqlite3.connect(":memory:") as expected:
        expected.executescript(SCHEMA)
        return _schema(expected)


class AllocationOutbox:
    def __init__(self, directory, registered, private_key=None, *, threadsafe=False):
        check(type(threadsafe) is bool, "InvalidThreadSafety")
        registration(registered)
        self.directory = Path(directory)
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        info = self.directory.lstat()
        check(
            stat.S_ISDIR(info.st_mode)
            and info.st_uid == os.geteuid()
            and info.st_mode & 0o077 == 0,
            "PrivateOutboxRequired",
        )
        path = self.directory / "allocation.sqlite"
        check(not path.is_symlink(), "OutboxSymlink")
        if not path.exists():
            descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(descriptor)
        info = path.lstat()
        check(
            stat.S_ISREG(info.st_mode)
            and info.st_uid == os.geteuid()
            and info.st_nlink == 1
            and info.st_mode & 0o077 == 0,
            "PrivateOutboxRequired",
        )
        self.registered, self.private_key = registered, private_key
        # Opt-in only under the existing runtime custody lock, not a new writer engine.
        self.c = sqlite3.connect(path, timeout=5, check_same_thread=not threadsafe)
        try:
            self.c.execute("PRAGMA trusted_schema=OFF")
            found = _schema(self.c)
            expected = _expected_schema()
            check(not found or found == expected, "OutboxSchemaChanged")
            self.c.execute("PRAGMA journal_mode=DELETE")
            self.c.execute("PRAGMA synchronous=FULL")
            self.c.execute("PRAGMA foreign_keys=ON")
            self.c.execute("PRAGMA max_page_count=16384")
            self.c.executescript(SCHEMA)
            with self.c:
                old = self.c.execute("SELECT body FROM scope").fetchall()
                body = canonical(registered).decode()
                check(not old or old == [(body,)], "OutboxRegistrationChanged")
                if not old:
                    self.c.execute("INSERT INTO scope VALUES (?)", (body,))
            self.validate()
        except BaseException:
            self.c.close()
            raise

    def close(self):
        self.c.close()

    def validate(self):
        heads: dict[str, tuple[int, str]] = {}
        for sid, seq, raw, envelope in self.c.execute(
            "SELECT session,seq,raw,envelope FROM snapshots ORDER BY session,seq"
        ):
            value = verify(decode(envelope), self.registered)
            previous = heads.get(sid, (0, ZERO))
            check(
                value == decode(raw)
                and value["session_id"] == sid
                and value["sequence"] == seq == previous[0] + 1
                and value["previous_hash"] == previous[1],
                "LocalTailCorrupt",
            )
            heads[sid] = (seq, digest(value))
        for sid, seq, receipt in self.c.execute("SELECT session,seq,receipt FROM acks"):
            self.validate_receipt(sid, seq, decode(receipt))

    def append(self, value):
        check(self.private_key is not None, "SigningKeyRequired")
        check(not self.c.execute("SELECT 1 FROM quarantine").fetchone(), "OutboxQuarantined")
        sid, seq = value["session_id"], value["sequence"]
        envelope = signed(self.private_key, self.registered, value)
        self.c.execute("BEGIN IMMEDIATE")
        try:
            old = self.c.execute(
                "SELECT raw FROM snapshots WHERE session=? AND seq=?", (sid, seq)
            ).fetchone()
            if old:
                check(old[0] == canonical(value).decode(), "LocalSequenceConflict")
            else:
                last = self.c.execute(
                    "SELECT seq,raw FROM snapshots WHERE session=? ORDER BY seq DESC LIMIT 1",
                    (sid,),
                ).fetchone()
                check(
                    seq == (last[0] + 1 if last else 1)
                    and value["previous_hash"] == (digest(decode(last[1])) if last else ZERO),
                    "LocalSequenceGap",
                )
                check(
                    self.c.execute("SELECT count(*) FROM snapshots").fetchone()[0] < 10000,
                    "OutboxCapacity",
                )
                self.c.execute(
                    "INSERT INTO snapshots VALUES (?,?,?,?)",
                    (sid, seq, canonical(value).decode(), canonical(envelope).decode()),
                )
            self.c.commit()
        except BaseException:
            self.c.rollback()
            raise

    def validate_receipt(self, session, sequence, receipt):
        row = self.c.execute(
            "SELECT envelope FROM snapshots WHERE session=? AND seq=?", (session, sequence)
        ).fetchone()
        check(row is not None, "UnknownLocalReceipt")
        envelope = decode(row[0])
        body = envelope["body"]
        expected = {
            "source_id": body["source_id"],
            "epoch": body["epoch"],
            "session_id": session,
            "sequence": sequence,
            "snapshot_hash": body["snapshot_hash"],
            "envelope_hash": digest(envelope),
            "registration_revision": body["registration_revision"],
            "registration_digest": body["registration_digest"],
            "accounting_eligible": False,
            "release_verified": False,
            "execution_enabled": False,
        }
        check(
            all(receipt.get(key) == value for key, value in expected.items())
            and receipt.get("decision") in {"Accepted", "Gap"},
            "ReceiptConflict",
        )

    def quarantine(self, reason):
        with self.c:
            self.c.execute("INSERT INTO quarantine VALUES (?)", (reason,))
        raise ValueError(reason)

    def flush(self, remote):
        check(not self.c.execute("SELECT 1 FROM quarantine").fetchone(), "OutboxQuarantined")
        self.validate()
        local_sessions = {
            row[0] for row in self.c.execute("SELECT DISTINCT session FROM snapshots")
        }
        if any(
            row["session_id"] not in local_sessions and row["maximum_sequence"] > 0
            for row in remote.list_sessions()["items"]
        ):
            self.quarantine("CentralSessionMissingLocally")
        delivered = 0
        for (sid,) in self.c.execute("SELECT DISTINCT session FROM snapshots").fetchall():
            central = remote.get_session(sid)
            if central is not None:
                r = self.registered["registration"]
                maximum = self.c.execute(
                    "SELECT max(seq) FROM snapshots WHERE session=?", (sid,)
                ).fetchone()[0]
                head = central["head_sequence"]
                local = self.c.execute(
                    "SELECT raw FROM snapshots WHERE session=? AND seq=?", (sid, head)
                ).fetchone()
                if (
                    central.get("source_id") != r["source_id"]
                    or central.get("epoch") != r["epoch"]
                    or central.get("current_registration") is not True
                    or central.get("state") == "Conflict"
                    or central["maximum_sequence"] > maximum
                    or head
                    and (not local or digest(decode(local[0])) != central["head_hash"])
                ):
                    self.quarantine("RemoteSessionConflict")
            for seq, raw_envelope in self.c.execute(
                "SELECT seq,envelope FROM snapshots WHERE session=? ORDER BY seq", (sid,)
            ).fetchall():
                ack = self.c.execute(
                    "SELECT receipt FROM acks WHERE session=? AND seq=?", (sid, seq)
                ).fetchone()
                receipt = remote.get_receipt(sid, seq)
                if ack and (receipt is None or decode(ack[0]) != receipt):
                    self.quarantine("CentralReceiptRollback")
                if receipt is None:
                    receipt = remote.append_snapshot(decode(raw_envelope))
                try:
                    self.validate_receipt(sid, seq, receipt)
                except ValueError:
                    self.quarantine("ReceiptConflict")
                if not ack:
                    with self.c:
                        self.c.execute(
                            "INSERT INTO acks VALUES (?,?,?)",
                            (sid, seq, canonical(receipt).decode()),
                        )
                    delivered += 1
        return {"delivered": delivered, **self.status()}

    def status(self):
        return {
            "retained": self.c.execute("SELECT count(*) FROM snapshots").fetchone()[0],
            "acknowledged": self.c.execute("SELECT count(*) FROM acks").fetchone()[0],
            "quarantined": bool(self.c.execute("SELECT 1 FROM quarantine").fetchone()),
            "accounting_eligible": False,
            "release_verified": False,
            "execution_enabled": False,
        }

    def accepted_sessions(self):
        """Return validated local heads without exposing retained envelopes."""
        self.validate()
        result = []
        for (session,) in self.c.execute(
            "SELECT DISTINCT session FROM snapshots ORDER BY session"
        ).fetchall():
            rows = self.c.execute(
                "SELECT seq,raw FROM snapshots WHERE session=? ORDER BY seq", (session,)
            ).fetchall()
            acknowledged = self.c.execute(
                "SELECT count(*) FROM acks WHERE session=?", (session,)
            ).fetchone()[0]
            sequence, raw = rows[-1]
            result.append(
                {
                    "session_id": session,
                    "head_sequence": sequence,
                    "head_hash": digest(decode(raw)),
                    "retained": len(rows),
                    "acknowledged": acknowledged,
                    "fully_acknowledged": acknowledged == len(rows),
                }
            )
        return result
