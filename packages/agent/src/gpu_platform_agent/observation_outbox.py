"""Private durable NRI ProjectionSink with immutable envelopes and lookup-before-retry ACK."""

import argparse
import hashlib
import json
import os
import re
import sqlite3
import stat
from pathlib import Path

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.observation import ZERO, check, registration, signed, verify

from gpu_platform_agent import observation_archive
from gpu_platform_agent.strict_json import decode_json, decode_retained_json

HTTP_JSON_LIMIT = 131072
REGISTRATION_JSON_LIMIT = 32768
TOKEN_FILE_LIMIT = 16384

SCHEMA = """
          CREATE TABLE IF NOT EXISTS scope(body TEXT PRIMARY KEY);
          CREATE TABLE IF NOT EXISTS batches(session TEXT,seq INTEGER,raw TEXT NOT NULL,envelope TEXT NOT NULL,PRIMARY KEY(session,seq));
          CREATE TABLE IF NOT EXISTS acks(session TEXT,seq INTEGER,receipt TEXT NOT NULL,PRIMARY KEY(session,seq),FOREIGN KEY(session,seq) REFERENCES batches(session,seq));
          CREATE TABLE IF NOT EXISTS quarantine(reason TEXT NOT NULL);
          CREATE TRIGGER IF NOT EXISTS batch_update BEFORE UPDATE ON batches BEGIN SELECT RAISE(ABORT,'immutable observation'); END;
          CREATE TRIGGER IF NOT EXISTS batch_delete BEFORE DELETE ON batches BEGIN SELECT RAISE(ABORT,'retained observation'); END;
          CREATE TRIGGER IF NOT EXISTS ack_update BEFORE UPDATE ON acks BEGIN SELECT RAISE(ABORT,'immutable receipt'); END;
          CREATE TRIGGER IF NOT EXISTS ack_delete BEFORE DELETE ON acks BEGIN SELECT RAISE(ABORT,'retained receipt'); END;
        """


def _schema_rows(connection):
    return {
        row[1]: row
        for row in connection.execute("SELECT type,name,tbl_name,sql FROM sqlite_schema")
    }


def _expected_schema_rows():
    with sqlite3.connect(":memory:") as expected:
        expected.executescript(SCHEMA)
        base = _schema_rows(expected)
        expected.executescript(observation_archive.SCHEMA)
        return base, _schema_rows(expected)


def inspect_retained_outbox(directory, registered, *, expected_uid):
    """Verify a closed, owner-private outbox without creating or updating it."""
    registration(registered)
    check(type(expected_uid) is int and expected_uid >= 0, "PrivateOutboxRequired")
    directory = Path(directory)
    path = directory / "observation.sqlite"
    directory_info = directory.lstat()
    path_info = path.lstat()
    check(
        stat.S_ISDIR(directory_info.st_mode)
        and directory_info.st_uid == expected_uid
        and directory_info.st_mode & 0o077 == 0
        and stat.S_ISREG(path_info.st_mode)
        and path_info.st_uid == expected_uid
        and path_info.st_nlink == 1
        and path_info.st_mode & 0o077 == 0
        and 0 < path_info.st_size <= 134217728,
        "PrivateOutboxRequired",
    )
    check(
        all(not Path(str(path) + suffix).exists() for suffix in ("-journal", "-wal", "-shm")),
        "OutboxWriterOrRecoveryStatePresent",
    )
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        pinned = os.fstat(descriptor)
        check(
            (pinned.st_dev, pinned.st_ino, pinned.st_size)
            == (path_info.st_dev, path_info.st_ino, path_info.st_size),
            "OutboxChangedDuringInspection",
        )
        hasher = hashlib.sha256()
        remaining = 134217729
        while remaining:
            part = os.read(descriptor, min(1048576, remaining))
            if not part:
                break
            hasher.update(part)
            remaining -= len(part)
        check(remaining > 0, "PrivateOutboxRequired")
        pinned_uri = Path("/proc/self/fd") / str(descriptor)
        with sqlite3.connect(pinned_uri.as_uri() + "?mode=ro&immutable=1", uri=True) as connection:
            connection.execute("PRAGMA trusted_schema=OFF")
            _base, expected = _expected_schema_rows()
            check(_schema_rows(connection) == expected, "OutboxSchemaChanged")
            check(
                connection.execute("PRAGMA integrity_check").fetchall() == [("ok",)]
                and connection.execute("PRAGMA foreign_key_check").fetchall() == []
                and pinned.st_size
                == connection.execute("PRAGMA page_size").fetchone()[0]
                * connection.execute("PRAGMA page_count").fetchone()[0]
                and connection.execute("SELECT body FROM scope").fetchall()
                == [(canonical(registered).decode(),)],
                "LocalTailCorrupt",
            )
            heads: dict[str, tuple[int, str]] = {}
            batches = connection.execute(
                "SELECT session,seq,raw,envelope FROM batches ORDER BY session,seq"
            ).fetchall()
            for sid, seq, raw, envelope in batches:
                body = verify(decode_retained_json(envelope), registered)
                previous = heads.get(sid, (0, ZERO))
                check(
                    body == decode_retained_json(raw)
                    and body["session_id"] == sid
                    and body["sequence"] == seq == previous[0] + 1
                    and body["previous_hash"] == previous[1],
                    "LocalTailCorrupt",
                )
                heads[sid] = (seq, digest(body))
            acknowledgements = connection.execute("SELECT session,seq,receipt FROM acks").fetchall()
            receipts: dict[tuple[str, int], dict] = {}
            envelopes = {
                (sid, seq): decode_retained_json(envelope)
                for sid, seq, envelope in connection.execute(
                    "SELECT session,seq,envelope FROM batches"
                )
            }
            for sid, seq, raw_receipt in acknowledgements:
                receipt = decode_retained_json(raw_receipt)
                receipts[(sid, seq)] = receipt
                envelope = envelopes.get((sid, seq))
                if envelope is None:
                    raise ValueError("UnknownLocalReceipt")
                body = envelope["body"]
                expected_receipt = {
                    key: body[key]
                    for key in (
                        "source_id",
                        "epoch",
                        "registration_revision",
                        "registration_digest",
                        "batch_hash",
                    )
                }
                expected_receipt.update(
                    session_id=sid,
                    sequence=seq,
                    envelope_hash=digest(envelope),
                    accounting_eligible=False,
                    execution_enabled=False,
                )
                check(
                    all(receipt.get(key) == value for key, value in expected_receipt.items())
                    and receipt.get("decision") in {"Accepted", "Gap"},
                    "ReceiptConflict",
                )
            sessions = []
            for sid, (head_sequence, head_hash) in sorted(heads.items()):
                acknowledged_prefix = 0
                while (sid, acknowledged_prefix + 1) in receipts:
                    acknowledged_prefix += 1
                acknowledged_head_hash = ZERO
                if acknowledged_prefix:
                    acknowledged_head_hash = digest(
                        decode_retained_json(
                            next(
                                raw
                                for batch_sid, sequence, raw, _envelope in batches
                                if batch_sid == sid and sequence == acknowledged_prefix
                            )
                        )
                    )
                sessions.append(
                    {
                        "session_id": sid,
                        "head_sequence": head_sequence,
                        "head_hash": head_hash,
                        "acknowledged_prefix": acknowledged_prefix,
                        "acknowledged_head_hash": acknowledged_head_hash,
                        "receipt_count": sum(
                            1 for receipt_sid, _sequence in receipts if receipt_sid == sid
                        ),
                        "gap_receipts": sum(
                            1
                            for (receipt_sid, _sequence), receipt in receipts.items()
                            if receipt_sid == sid and receipt["decision"] == "Gap"
                        ),
                        "head_decision": (
                            receipts[(sid, head_sequence)]["decision"]
                            if (sid, head_sequence) in receipts
                            else None
                        ),
                        "fully_acknowledged": acknowledged_prefix == head_sequence,
                    }
                )
            quarantined = bool(connection.execute("SELECT 1 FROM quarantine").fetchone())
            archive_witnesses = connection.execute(
                "SELECT count(*) FROM archive_witnesses"
            ).fetchone()[0]
        after = os.fstat(descriptor)
        current = os.lstat(path)
        check(
            (
                after.st_dev,
                after.st_ino,
                after.st_size,
                after.st_mtime_ns,
                after.st_ctime_ns,
            )
            == (
                pinned.st_dev,
                pinned.st_ino,
                pinned.st_size,
                pinned.st_mtime_ns,
                pinned.st_ctime_ns,
            )
            and (current.st_dev, current.st_ino, current.st_size)
            == (pinned.st_dev, pinned.st_ino, pinned.st_size)
            and all(
                not Path(str(path) + suffix).exists() for suffix in ("-journal", "-wal", "-shm")
            ),
            "OutboxChangedDuringInspection",
        )
        return {
            "database_sha256": hasher.hexdigest(),
            "retained": len(batches),
            "acknowledged": len(acknowledgements),
            "archive_witnesses": archive_witnesses,
            "quarantined": quarantined,
            "sessions": sessions,
            "lookup_before_retry_state_retained": True,
        }
    finally:
        os.close(descriptor)


def decode_observation_response(response):
    """Reject oversized or ambiguous central JSON before head/receipt decisions."""
    data = response.read(HTTP_JSON_LIMIT + 1)
    check(len(data) <= HTTP_JSON_LIMIT, "ObservationResponseLimit")
    return decode_json(data, "Observation HTTP response")


def read_registration(path):
    """Pin a bounded owner-private source identity before opening an outbox."""
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    except OSError:
        raise ValueError("PrivateRegistrationRequired") from None
    try:
        info = os.fstat(descriptor)
        check(
            stat.S_ISREG(info.st_mode)
            and info.st_uid == os.geteuid()
            and info.st_nlink == 1
            and info.st_mode & 0o077 == 0
            and 0 < info.st_size <= REGISTRATION_JSON_LIMIT,
            "PrivateRegistrationRequired",
        )
        raw = os.read(descriptor, REGISTRATION_JSON_LIMIT + 1)
        check(0 < len(raw) <= REGISTRATION_JSON_LIMIT, "RegistrationLimit")
        value = decode_json(raw, "source registration")
        registration(value)
        return value
    finally:
        os.close(descriptor)


def read_private_token(path):
    """Read one bounded owner-private bearer token without a path re-open race."""
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    except OSError:
        raise ValueError("PrivateCredentialRequired") from None
    try:
        info = os.fstat(descriptor)
        check(
            stat.S_ISREG(info.st_mode)
            and info.st_uid == os.geteuid()
            and info.st_nlink == 1
            and info.st_mode & 0o077 == 0
            and 0 < info.st_size <= TOKEN_FILE_LIMIT,
            "PrivateCredentialRequired",
        )
        raw = os.read(descriptor, TOKEN_FILE_LIMIT + 1)
        check(len(raw) == info.st_size and not os.read(descriptor, 1), "PrivateCredentialRequired")
        try:
            token = raw.decode("ascii").strip()
        except UnicodeDecodeError:
            raise ValueError("PrivateCredentialRequired") from None
        check(
            bool(token) and all(0x21 <= ord(character) <= 0x7E for character in token),
            "PrivateCredentialRequired",
        )
        return token
    finally:
        os.close(descriptor)


class ObservationOutbox:
    @classmethod
    def existing_writer(cls, directory, registered, private_key):
        """Explicit original observer signer reuse, no create/schema repair.

        existing_only=True itself remains keyless. Recovery validates its
        original S1 delivery policy BEFORE calling this separate writer port.
        No key generation or source enrollment happens here.
        """
        from gpu_platform_evidence.node_observation import public_key

        check(cls is ObservationOutbox, "OriginalObservationOutboxRequired")
        check(
            public_key(private_key) == registered["registration"]["public_key"],
            "ObservationKeyMismatch",
        )
        box = cls(directory, registered, existing_only=True)
        box.private_key = private_key
        return box

    def __init__(self, directory, registered, private_key=None, *, existing_only=False):
        registration(registered)
        check(type(existing_only) is bool, "PrivateOutboxRequired")
        check(not existing_only or private_key is None, "ExistingOutboxSigningKeyForbidden")
        self.directory = Path(directory)
        check(
            not existing_only or self.directory.is_absolute(), "ExistingOutboxAbsolutePathRequired"
        )
        if not existing_only:
            self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        directory_stat = self.directory.lstat()
        check(
            stat.S_ISDIR(directory_stat.st_mode)
            and directory_stat.st_uid == os.geteuid()
            and directory_stat.st_mode & 0o077 == 0,
            "PrivateOutboxRequired",
        )
        path = self.directory / "observation.sqlite"
        check(not path.is_symlink(), "OutboxSymlink")
        if not path.exists():
            check(not existing_only, "ExistingOutboxRequired")
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.close(fd)
        path_stat = path.lstat()
        check(
            stat.S_ISREG(path_stat.st_mode)
            and path_stat.st_uid == os.geteuid()
            and path_stat.st_nlink == 1
            and path_stat.st_mode & 0o077 == 0,
            "PrivateOutboxRequired",
        )
        self.registered, self.private_key = registered, private_key
        self.c = (
            sqlite3.connect(path.as_uri() + "?mode=rw", uri=True, timeout=5)
            if existing_only
            else sqlite3.connect(path, timeout=5)
        )
        try:
            self.c.execute("PRAGMA trusted_schema=OFF")
            check(self.c.execute("PRAGMA trusted_schema").fetchone() == (0,), "UntrustedSchema")
            base, expected = _expected_schema_rows()
            found = _schema_rows(self.c)
            if existing_only:
                check(found == expected, "ExistingOutboxSchemaIncomplete")
                check(
                    self.c.execute("SELECT body FROM scope").fetchall()
                    == [(canonical(registered).decode(),)],
                    "OutboxRegistrationChanged",
                )
                check(
                    self.c.execute("PRAGMA journal_mode").fetchone() == ("delete",),
                    "ExistingOutboxJournalModeChanged",
                )
                self.c.execute("PRAGMA synchronous=FULL")
                self.c.execute("PRAGMA foreign_keys=ON")
                self.validate()
                return  # no mkdir/create/schema repair/scope insert or signing key
            check(
                all(expected.get(name) == row for name, row in found.items()),
                "OutboxSchemaChanged",
            )
            if not base.keys() <= found.keys():
                check(
                    not found
                    or (
                        "scope" in found
                        and not self.c.execute("SELECT 1 FROM scope LIMIT 1").fetchone()
                        and (
                            "batches" not in found
                            or not self.c.execute("SELECT 1 FROM batches LIMIT 1").fetchone()
                        )
                    ),
                    "OutboxSchemaIncomplete",
                )
            self.c.execute("PRAGMA journal_mode=DELETE")
            self.c.execute("PRAGMA synchronous=FULL")
            self.c.execute("PRAGMA foreign_keys=ON")
            self.c.execute("PRAGMA max_page_count=16384")
            self.c.executescript(SCHEMA)
            observation_archive.initialize(self.c)
            with self.c:
                old = self.c.execute("SELECT body FROM scope").fetchall()
                value = canonical(registered).decode()
                check(not old or old == [(value,)], "OutboxRegistrationChanged")
                if not old:
                    self.c.execute("INSERT INTO scope VALUES (?)", (value,))
            self.validate()
        except BaseException:
            self.c.close()
            raise

    def close(self):
        self.c.close()

    def validate(self):
        heads: dict[str, tuple[int, str]] = {}
        for sid, seq, raw, envelope in self.c.execute(
            "SELECT session,seq,raw,envelope FROM batches ORDER BY session,seq"
        ):
            b = verify(decode_retained_json(envelope), self.registered)
            previous = heads.get(sid, (0, ZERO))
            check(
                b == decode_retained_json(raw)
                and b["session_id"] == sid
                and b["sequence"] == seq == previous[0] + 1
                and b["previous_hash"] == previous[1],
                "LocalTailCorrupt",
            )
            heads[sid] = (seq, digest(b))
        for sid, seq, receipt in self.c.execute("SELECT session,seq,receipt FROM acks"):
            self.validate_receipt(sid, seq, decode_retained_json(receipt))

    def append(self, record):
        check(
            set(record) == {"body", "head"} and record["head"] == digest(record["body"]),
            "ProjectionHashMismatch",
        )
        check(not self.c.execute("SELECT 1 FROM quarantine").fetchone(), "OutboxQuarantined")
        b = record["body"]
        sid, seq = b["session_id"], b["sequence"]
        check(self.private_key is not None, "SigningKeyRequired")
        envelope = signed(self.private_key, self.registered, b)
        verify(envelope, self.registered)
        self.c.execute("BEGIN IMMEDIATE")
        try:
            old = self.c.execute(
                "SELECT raw FROM batches WHERE session=? AND seq=?", (sid, seq)
            ).fetchone()
            if old:
                check(old[0] == canonical(b).decode(), "LocalSequenceConflict")
            else:
                last = self.c.execute(
                    "SELECT seq,raw FROM batches WHERE session=? ORDER BY seq DESC LIMIT 1", (sid,)
                ).fetchone()
                check(
                    seq == (last[0] + 1 if last else 1)
                    and b["previous_hash"]
                    == (digest(decode_retained_json(last[1])) if last else ZERO),
                    "LocalSequenceGap",
                )
                check(
                    self.c.execute("SELECT count(*) FROM batches").fetchone()[0] < 10000,
                    "OutboxCapacity",
                )
                self.c.execute(
                    "INSERT INTO batches VALUES (?,?,?,?)",
                    (sid, seq, canonical(b).decode(), canonical(envelope).decode()),
                )
            self.c.commit()
        except BaseException:
            self.c.rollback()
            raise

    def lookup(self, session, sequence, batch_hash):
        row = self.c.execute(
            "SELECT raw FROM batches WHERE session=? AND seq=?", (session, sequence)
        ).fetchone()
        check(
            not row or digest(decode_retained_json(row[0])) == batch_hash, "LocalSequenceConflict"
        )
        return bool(row)

    def validate_receipt(self, session, sequence, receipt):
        row = self.c.execute(
            "SELECT envelope FROM batches WHERE session=? AND seq=?", (session, sequence)
        ).fetchone()
        check(row is not None, "UnknownLocalReceipt")
        e = decode_retained_json(row[0])
        body = e["body"]
        expected = {
            k: body[k]
            for k in (
                "source_id",
                "epoch",
                "registration_revision",
                "registration_digest",
                "batch_hash",
            )
        }
        expected.update(
            session_id=session,
            sequence=sequence,
            envelope_hash=digest(e),
            accounting_eligible=False,
            execution_enabled=False,
        )
        check(
            all(receipt.get(k) == v for k, v in expected.items())
            and receipt.get("decision") in {"Accepted", "Gap"},
            "ReceiptConflict",
        )
        check(
            receipt.get("accounting_eligible") is False
            and receipt.get("execution_enabled") is False,
            "ReceiptAuthorityEscalation",
        )

    def quarantine(self, reason):
        with self.c:
            self.c.execute("INSERT INTO quarantine VALUES (?)", (reason,))
        raise ValueError(reason)

    def _acknowledge(self, session, sequence, receipt):
        """Compare an in-flight ACK against current durable state, without remote I/O."""
        self.c.execute("BEGIN IMMEDIATE")
        try:
            check(not self.c.execute("SELECT 1 FROM quarantine").fetchone(), "OutboxQuarantined")
            self.validate_receipt(session, sequence, receipt)
            old = self.c.execute(
                "SELECT receipt FROM acks WHERE session=? AND seq=?", (session, sequence)
            ).fetchone()
            check(not old or decode_retained_json(old[0]) == receipt, "ReceiptConflict")
            if not old:
                self.c.execute(
                    "INSERT INTO acks VALUES (?,?,?)",
                    (session, sequence, canonical(receipt).decode()),
                )
            self.c.commit()
            return not old
        except BaseException as error:
            self.c.rollback()
            if isinstance(error, ValueError) and str(error) == "ReceiptConflict":
                self.quarantine("ReceiptConflict")
            raise

    def flush(self, remote, *, verify_archives=False):
        check(not self.c.execute("SELECT 1 FROM quarantine").fetchone(), "OutboxQuarantined")
        self.validate()
        verify_archives = verify_archives or bool(
            self.c.execute("SELECT 1 FROM archive_witnesses LIMIT 1").fetchone()
        )
        if verify_archives:
            observation_archive.negotiate(remote)
        local_sessions = {r[0] for r in self.c.execute("SELECT DISTINCT session FROM batches")}
        if any(
            r["session_id"] not in local_sessions and r["maximum_sequence"] > 0
            for r in remote.list_sessions()["items"]
        ):
            self.quarantine("CentralSessionMissingLocally")
        delivered = 0
        for (sid,) in self.c.execute("SELECT DISTINCT session FROM batches").fetchall():
            # Missing remote session/receipt must be explicitly represented as None.
            central = remote.get_session(sid)
            if central is not None:
                r = self.registered["registration"]
                if (
                    central.get("source_id") != r["source_id"]
                    or central.get("epoch") != r["epoch"]
                    or central.get("current_registration") is not True
                    or central.get("state") == "Conflict"
                ):
                    self.quarantine("RemoteSessionConflict")
                maximum = self.c.execute(
                    "SELECT max(seq) FROM batches WHERE session=?", (sid,)
                ).fetchone()[0]
                head = central["head_sequence"]
                local = self.c.execute(
                    "SELECT raw FROM batches WHERE session=? AND seq=?", (sid, head)
                ).fetchone()
                if central["maximum_sequence"] > maximum or (
                    head
                    and (
                        not local or digest(decode_retained_json(local[0])) != central["head_hash"]
                    )
                ):
                    self.quarantine("CentralHeadAheadOrDiverged")
            for seq, envelope in self.c.execute(
                "SELECT seq,envelope FROM batches WHERE session=? ORDER BY seq", (sid,)
            ).fetchall():
                ack = self.c.execute(
                    "SELECT receipt FROM acks WHERE session=? AND seq=?", (sid, seq)
                ).fetchone()
                receipt = remote.get_receipt(sid, seq)
                if ack and (receipt is None or decode_retained_json(ack[0]) != receipt):
                    self.quarantine("CentralReceiptRollback")
                if receipt is None:
                    receipt = remote.append_batch(decode_retained_json(envelope))
                try:
                    self.validate_receipt(sid, seq, receipt)
                except ValueError:
                    self.quarantine("ReceiptConflict")
                if verify_archives:
                    observation_archive.inspect(self, remote, sid, seq, receipt)
                delivered += self._acknowledge(sid, seq, receipt)
        return {"delivered": delivered, **self.status()}

    def synchronized_prefix_current(self, remote, session, sequence, head_hash):
        """Read-only current published NRI synchronization prefix, never authority.

        Reuse immutable raw/envelopes/ACKs and current authenticated central GETs.
        Do not upload, acknowledge, quarantine, recreate or infer physical return.
        Later ordinary callbacks need not all be ACKed to retain an already
        published synchronization prefix; a local/central Gap still invalidates
        the barrier. The caller separately checks its ORIGINAL live observer.
        """
        from gpu_platform_evidence.node_observation import uuid

        uuid(session)
        check(type(sequence) is int and 2 <= sequence <= 10000, "InvalidReadyPrefix")
        check(
            type(head_hash) is str and re.fullmatch("[a-f0-9]{64}", head_hash), "InvalidReadyPrefix"
        )
        self.c.execute("BEGIN")
        try:
            check(not self.c.execute("SELECT 1 FROM quarantine").fetchone(), "OutboxQuarantined")
            self.validate()
            rows = self.c.execute(
                "SELECT seq,raw FROM batches WHERE session=? ORDER BY seq", (session,)
            ).fetchall()
            raw = {seq: decode_retained_json(body) for seq, body in rows}
            acks = {
                seq: decode_retained_json(body)
                for seq, body in self.c.execute(
                    "SELECT seq,receipt FROM acks WHERE session=?", (session,)
                )
            }
        finally:
            self.c.rollback()  # read snapshot only; no network while holding SQLite locks
        check(
            sequence in raw
            and raw[sequence]["kind"] == "Synchronize"
            and digest(raw[sequence]) == head_hash,
            "InvalidReadyPrefix",
        )
        identity = self.registered["registration"]

        def current(value):
            if value is None:
                return False
            check(type(value) is dict, "InvalidReadyPrefixResponse")
            if not (
                value.get("session_id") == session
                and value.get("source_id") == identity["source_id"]
                and value.get("epoch") == identity["epoch"]
                and value.get("current_registration") is True
                and value.get("state") == "Observing"
            ):
                return False
            head = value.get("head_sequence")
            check(
                type(head) is int and type(value.get("maximum_sequence")) is int,
                "InvalidReadyPrefixResponse",
            )
            check(
                value.get("accounting_eligible") is False
                and value.get("execution_enabled") is False,
                "ReceiptAuthorityEscalation",
            )
            if head < sequence or head not in raw or value["maximum_sequence"] != head:
                return False
            check(value.get("head_hash") == digest(raw[head]), "InvalidReadyPrefixResponse")
            return True

        before = remote.get_session(session)
        pending = raw[max(raw)]["kind"] == "Gap" or not current(before)
        if not pending:
            for seq in range(1, sequence + 1):
                receipt = remote.get_receipt(session, seq)
                if seq not in acks or receipt is None:
                    pending = True
                    break
                self.validate_receipt(session, seq, receipt)
                check(acks[seq] == receipt, "InvalidReadyPrefixResponse")
        after = remote.get_session(session)
        after_current = current(after)
        ready = not pending and after_current
        # A relay can quarantine the store while the authenticated central reads
        # are in flight. Recheck local rejection and tail in ONE fresh snapshot;
        # successful head/ACK reads must not revive that rejected source. Do not
        # hold this snapshot over network I/O or write/repair any local state.
        self.c.execute("BEGIN")
        try:
            check(not self.c.execute("SELECT 1 FROM quarantine").fetchone(), "OutboxQuarantined")
            self.validate()  # same immutable prefix, including new concurrent callbacks
            tail = self.c.execute(
                "SELECT raw FROM batches WHERE session=? ORDER BY seq DESC LIMIT 1", (session,)
            ).fetchone()
            check(tail is not None, "InvalidReadyPrefix")
            ready = ready and decode_retained_json(tail[0])["kind"] != "Gap"
        finally:
            self.c.rollback()
        return dict(
            synchronized_prefix_current=bool(ready),
            source_id=identity["source_id"],
            epoch=identity["epoch"],
            session_id=session,
            sequence=sequence,
            head_hash=head_hash,
            central_head_sequence=after.get("head_sequence") if after is not None else None,
            uploaded=0,
            local_ACK_writes=0,
            accounting_eligible=False,
            execution_enabled=False,
        )

    def status(self):
        return {
            "retained": self.c.execute("SELECT count(*) FROM batches").fetchone()[0],
            "acknowledged": self.c.execute("SELECT count(*) FROM acks").fetchone()[0],
            "quarantined": bool(self.c.execute("SELECT 1 FROM quarantine").fetchone()),
            "accounting_eligible": False,
            "execution_enabled": False,
        }


def main():
    from gpu_platform_agent.observation_remote import ObservationRemote

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["status", "flush"])
    p.add_argument("--directory", type=Path, required=True)
    p.add_argument("--registration", type=Path, required=True)
    p.add_argument("--url")
    p.add_argument("--verify-archives", action="store_true")
    p.add_argument("--token-file", type=Path)
    p.add_argument("--ca-file", type=Path)
    p.add_argument("--ca-sha256")
    p.add_argument("--connect-address", help="Explicit loopback IP for a TLS port-forward")
    a = p.parse_args()
    registered = read_registration(a.registration)
    token = None
    if a.action == "flush":
        check(a.token_file is not None, "PrivateCredentialRequired")
        token = read_private_token(a.token_file)
        remote = ObservationRemote(
            a.url,
            token,
            ca_file=a.ca_file,
            ca_sha256=a.ca_sha256,
            connect_address=a.connect_address,
        )
    # Administrative status/relay reopens the ORIGINAL store. Only the writer
    # bootstrap may create storage/schema/scope; absence is not an empty tail.
    # Preserve relative CLI paths without resolving/adopting a replacement.
    box = ObservationOutbox(a.directory.absolute(), registered, existing_only=True)
    try:
        if a.action == "status":
            result = box.status()
        else:
            result = box.flush(remote, verify_archives=a.verify_archives)
        print(json.dumps(result))
    finally:
        box.close()


if __name__ == "__main__":
    main()
