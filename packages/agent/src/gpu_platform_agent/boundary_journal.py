"""Shared signed append-only storage; fixture authority remains a separate profile."""

import fcntl
import json
import os
import sqlite3
import stat
import time
from pathlib import Path
from typing import Protocol
from urllib.parse import quote

from cryptography.exceptions import InvalidSignature
from gpu_platform_evidence import boundary_events as contract
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.boundary_events import BoundaryEvent, EffectReceipt, Intent, SourceScope
from gpu_platform_evidence.node_observation import public_key, require

from gpu_platform_agent.node_journal import private_read


class AllocationBoundarySource(Protocol):
    """A fixed synthetic source. A dispatched operation MUST only be looked up on retry."""

    scope: SourceScope

    def apply(self, intent: Intent) -> EffectReceipt | None: ...

    def lookup(self, intent: Intent) -> EffectReceipt | None: ...


class SignedDispatchJournal:
    """Storage only: supplied replay contract grants no native/physical authority."""

    def __init__(self, directory, binding, key, *, contract, create=False, threadsafe=False):
        self.contract = contract
        require(type(threadsafe) is bool)
        contract.scope(binding)
        self.directory, self.binding, self.key = (
            Path(directory),
            json.loads(canonical(binding)),
            key,
        )
        contract.replay(contract.envelope(binding, key, []), binding, public_key(key))
        if create:
            self.directory.mkdir(mode=0o700, parents=False, exist_ok=False)
        info = self.directory.lstat()
        require(
            stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077
        )
        self.directory_identity = self._identity(info)
        self.lock = os.fdopen(
            os.open(
                self.directory / "writer.lock",
                os.O_RDWR
                | os.O_NOFOLLOW
                | os.O_NONBLOCK
                | (os.O_CREAT | os.O_EXCL if create else 0),
                0o600,
            ),
            "w",
        )
        try:
            info = os.fstat(self.lock.fileno())
            require(
                stat.S_ISREG(info.st_mode)
                and info.st_uid == os.getuid()
                and not info.st_mode & 0o077
                and info.st_nlink == 1
            )
            self.lock_identity = self._identity(info)
            fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            path = self.directory / "boundary.sqlite3"
            if create:
                os.close(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
            self.database_identity = self._identity(path.lstat())
            self._paths_current()
            if not create:
                private_read(path, contract.MAX_BYTES + 4 * 1024 * 1024)
                self._paths_current()
            destination = (
                path if create else "file:" + quote(str(path.absolute()), safe="/") + "?mode=rw"
            )
            self.db = sqlite3.connect(
                destination, uri=not create, isolation_level=None, check_same_thread=not threadsafe
            )
            self._paths_current()
            self.db.execute("PRAGMA trusted_schema=OFF")
            if not create:
                # Validate the retained signed scope BEFORE any writable mode
                # configuration. Never initialize/migrate a replacement store.
                self.state()
            require(
                self.db.execute("PRAGMA journal_mode" + ("=DELETE" if create else "")).fetchone()[0]
                == "delete"
            )
            # EXTRA also syncs the directory after rollback-journal unlink; an
            # external effect must not outrun durable evidence of its dispatch.
            self.db.execute("PRAGMA synchronous=EXTRA")
            require(self.db.execute("PRAGMA synchronous").fetchone()[0] == 3)
            if create:
                self.db.executescript("""
                    CREATE TABLE identity (body TEXT NOT NULL);
                    CREATE TABLE records (sequence INTEGER PRIMARY KEY, body TEXT NOT NULL);
                    CREATE TRIGGER identity_no_update BEFORE UPDATE ON identity BEGIN SELECT RAISE(ABORT,'immutable'); END;
                    CREATE TRIGGER identity_no_delete BEFORE DELETE ON identity BEGIN SELECT RAISE(ABORT,'immutable'); END;
                    CREATE TRIGGER records_no_update BEFORE UPDATE ON records BEGIN SELECT RAISE(ABORT,'immutable'); END;
                    CREATE TRIGGER records_no_delete BEFORE DELETE ON records BEGIN SELECT RAISE(ABORT,'immutable'); END;
                """)
                self.db.execute(
                    "INSERT INTO identity VALUES (?)",
                    (canonical(contract.envelope(binding, key, [])).decode(),),
                )
                fd = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    os.fsync(fd)
                finally:
                    os.close(fd)
            if create:
                self.state()
            self._paths_current()
        except BaseException:
            try:
                self.close()
            except BaseException:
                pass  # Retain the primary rejection/interruption; owned lock cleanup ran.
            raise

    def close(self):
        try:
            if hasattr(self, "db"):
                self.db.close()
        finally:
            self.lock.close()

    @staticmethod
    def _identity(info):
        return info.st_dev, info.st_ino, info.st_uid, info.st_gid, info.st_mode

    def _paths_current(self):
        """Same private cooperating-writer store, never path-based adoption.

        No cached head, replacement lock or native/physical authority. File
        size/timestamps may change only through the original SQLite writer.
        This is not an atomic defense against a hostile filesystem owner.
        """
        directory = self.directory.lstat()
        require(
            stat.S_ISDIR(directory.st_mode) and self._identity(directory) == self.directory_identity
        )
        for name, expected in (
            ("writer.lock", self.lock_identity),
            ("boundary.sqlite3", self.database_identity),
        ):
            info = (self.directory / name).lstat()
            require(
                stat.S_ISREG(info.st_mode)
                and info.st_nlink == 1
                and self._identity(info) == expected
            )
        require(
            not self.lock.closed
            and self._identity(os.fstat(self.lock.fileno())) == self.lock_identity
        )

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def _snapshot(self):
        """Fresh complete raw read and replay, never a cached state/authority."""
        self._paths_current()
        contract = self.contract
        identities = self.db.execute("SELECT body FROM identity").fetchall()
        require(len(identities) == 1)
        result = json.loads(identities[0][0])
        require(result == contract.envelope(self.binding, self.key, []))
        count, size = self.db.execute(
            "SELECT count(*),coalesce(sum(length(body)),0) FROM records"
        ).fetchone()
        require(count <= contract.MAX_RECORDS and size <= contract.MAX_BYTES)
        for seq, raw in self.db.execute("SELECT sequence,body FROM records ORDER BY sequence"):
            require(seq == len(result["records"]) + 1)
            record = json.loads(raw)
            require(canonical(record).decode() == raw)
            result["records"].append(record)
        state = contract.replay(result, self.binding, public_key(self.key))
        self._paths_current()
        return result, state

    def bundle(self):
        return self._snapshot()[0]

    def state(self):
        return self._snapshot()[1]

    def append(self, kind, operation_id=None, payload=None):
        contract = self.contract
        bundle, current = self._snapshot()
        body: BoundaryEvent = {
            "sequence": current["sequence"] + 1,
            "previous_hash": current["head"],
            "scope_hash": digest(self.binding),
            "observed_ns": time.time_ns(),
            "kind": kind,
            "operation_id": operation_id,
            "payload": payload,
            "payload_sha256": digest(payload),
            "accounting_eligible": False,
            "release_verified": False,
            "execution_enabled": False,
        }
        record = contract.signed(self.key, contract.JOURNAL, body)
        bundle["records"].append(record)
        result = contract.replay(bundle, self.binding, public_key(self.key))
        self.db.execute("BEGIN IMMEDIATE")
        try:
            self._paths_current()
            self.db.execute(
                "INSERT INTO records VALUES (?,?)", (body["sequence"], canonical(record).decode())
            )
            self._paths_current()
            self.db.execute("COMMIT")
            self._paths_current()  # Lost commit response/path remains uncertain, never repaired.
        except BaseException:
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")
            raise
        return result


class BoundaryJournal(SignedDispatchJournal):
    """Unchanged synthetic scope/receipt profile; never a native runtime grant."""

    def __init__(self, directory, binding, key, *, create=False):
        super().__init__(directory, binding, key, contract=contract, create=create)

    def request(self, request: Intent):
        contract.intent(request, self.binding)
        old = self.state()["operations"].get(request["operation_id"])
        if old is not None:
            require(old["intent"] == request)
            return self.state()
        return self.append(
            "Prepare" if request["action"] == "Open" else "Revoke", request["operation_id"], request
        )

    def accept(self, operation_id, value):
        operation = self.state()["operations"][operation_id]
        if operation["receipt"] is not None:
            if operation["receipt"] != value:
                return self.reject(value)
            return self.state()
        return self.append("Receipt", operation_id, value)

    def drive(self, operation_id: str, source: AllocationBoundarySource):
        state = self.state()
        require(not state["tainted"])
        if source.scope != self.binding:
            return self.append("Gap", payload="ScopeChanged")
        operation = state["operations"][operation_id]
        if operation["receipt"] is not None:
            return state
        request = operation["intent"]
        dispatched = operation["dispatched"]
        if not dispatched:
            self.append("Dispatch", operation_id)
        try:
            value = source.lookup(request) if dispatched else source.apply(request)
        except (OSError, TimeoutError):
            return self.append("Unresolved", operation_id, "SourceUnavailable")
        if source.scope != self.binding:
            return self.reject(value, reason="ScopeChanged")
        if value is None:
            return self.append("Unresolved", operation_id, "ReceiptAbsent")
        try:
            return self.accept(operation_id, value)
        except (ValueError, TypeError, KeyError, InvalidSignature):
            return self.reject(value)

    def reject(self, value, *, reason="SourceInvalid"):
        # Retain invalid source JSON within the same signed immutable record.
        # Oversized responses retain their digest only and never authorize a release.
        return self.append(
            "Gap",
            payload={
                "reason": reason,
                "raw_sha256": digest(value),
                "raw": value if len(canonical(value)) <= contract.MAX_RAW else None,
            },
        )
