"""Durable, single-writer v2 callback inbox; local fixtures and observations only.

Intent and dispatch precede effects. A dispatch without result is lookup-only on
resume. Even when lookup returns nothing we never infer that apply did not happen.
"""

import fcntl
import json
import os
import sqlite3
import stat
import threading
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Protocol

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_lifecycle import (
    SCHEMA,
    AllocationIdentity,
    Capability,
    SourceRegistration,
    check,
)

MAX_RAW = 65536
MAX_RECORDS = 10000
MAX_BYTES = 64 * 1024 * 1024
VERBS = {
    "Prepare": Capability.ALLOCATE,
    "RequestRelease": Capability.ALLOCATE,
    "Create": Capability.OBSERVE,
    "Start": Capability.OBSERVE,
    "PostStart": Capability.OBSERVE,
    "Stop": Capability.OBSERVE,
    "Remove": Capability.OBSERVE,
    "Synchronize": Capability.OBSERVE,
}


@dataclass(frozen=True)
class CallbackRequest:
    identity: AllocationIdentity
    verb: str
    callback_id: str
    payload: bytes

    def __post_init__(self) -> None:
        check(type(self.identity) is AllocationIdentity, "InvalidIdentity")
        check(self.verb in VERBS, "UnsupportedVerb")
        check(
            isinstance(self.callback_id, str) and 0 < len(self.callback_id) <= 128,
            "InvalidCallbackID",
        )
        check(type(self.payload) is bytes and len(self.payload) <= MAX_RAW, "InvalidPayload")
        value = json.loads(self.payload)
        check(type(value) is dict and canonical(value) == self.payload, "CanonicalObjectRequired")
        # Source adapters own projection. No live NRI raw decoder is provided here.

    def body(self) -> dict:
        return {
            "schema": SCHEMA,
            "identity": json.loads(canonical(asdict(self.identity))),
            "verb": self.verb,
            "callback_id": self.callback_id,
            "payload": json.loads(self.payload),
        }

    def key(self, source: SourceRegistration) -> str:
        # Authority retries have one operation per verb/allocation generation.
        # Runtime callbacks additionally have a source-owned session/sequence ID.
        callback = self.callback_id if VERBS[self.verb] == Capability.OBSERVE else None
        return digest(
            [
                SCHEMA,
                source.source_id,
                source.epoch,
                self.identity.allocation_id,
                self.identity.generation,
                self.verb,
                callback,
            ]
        )

    @property
    def request_hash(self) -> str:
        return digest(self.body())


class CallbackSource(Protocol):
    registration: SourceRegistration

    def apply(self, operation_key: str, request: CallbackRequest) -> bytes | None: ...

    def lookup(self, operation_key: str, request: CallbackRequest) -> bytes | None: ...


def response_bytes(operation_key: str, request: CallbackRequest, result: dict) -> bytes:
    return canonical(
        {
            "schema": SCHEMA,
            "operation_key": operation_key,
            "request_hash": request.request_hash,
            "result": result,
        }
    )


def validate_response(raw: bytes, operation_key: str, request: CallbackRequest) -> None:
    check(type(raw) is bytes and len(raw) <= MAX_RAW, "InvalidResponseSize")
    value = json.loads(raw)
    check(
        type(value) is dict and set(value) == {"schema", "operation_key", "request_hash", "result"},
        "InvalidResponseShape",
    )
    check(
        canonical(value) == raw
        and value["schema"] == SCHEMA
        and value["operation_key"] == operation_key
        and value["request_hash"] == request.request_hash
        and type(value["result"]) is dict,
        "ResponseBindingMismatch",
    )


class CallbackInbox:
    """Serialized across processes/threads. External effects run outside DB transactions.

    One inbox belongs to one registered source epoch/revision. This is not a live
    registration service, global device allocator, or central ACK store.
    """

    def __init__(self, directory: Path, registration: SourceRegistration, *, create: bool = False):
        self.directory = Path(directory)
        self.registration = registration
        self.mutex = threading.RLock()
        if create:
            self.directory.mkdir(mode=0o700, parents=False, exist_ok=False)
        self._private(self.directory, directory=True)
        self.lock_fd = os.open(
            self.directory / "inbox.lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600
        )
        try:
            self._private(self.directory / "inbox.lock")
            path = self.directory / "inbox.sqlite3"
            if create:
                os.close(os.open(path, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600))
            self._private(path)
            check(path.stat().st_size <= MAX_BYTES, "InboxCapacity")
            self.db = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
            check(
                self.db.execute("PRAGMA journal_mode=DELETE").fetchone()[0] == "delete",
                "JournalMode",
            )
            self.db.execute("PRAGMA synchronous=EXTRA")
            if create:
                self.db.executescript("""
                    CREATE TABLE identity (body TEXT NOT NULL);
                    CREATE TABLE events (sequence INTEGER PRIMARY KEY, body TEXT NOT NULL);
                    CREATE TRIGGER identity_no_update BEFORE UPDATE ON identity BEGIN SELECT RAISE(ABORT,'immutable'); END;
                    CREATE TRIGGER identity_no_delete BEFORE DELETE ON identity BEGIN SELECT RAISE(ABORT,'immutable'); END;
                    CREATE TRIGGER events_no_update BEFORE UPDATE ON events BEGIN SELECT RAISE(ABORT,'immutable'); END;
                    CREATE TRIGGER events_no_delete BEFORE DELETE ON events BEGIN SELECT RAISE(ABORT,'immutable'); END;
                """)
                self.db.execute("INSERT INTO identity VALUES (?)", (self._identity(),))
                fd = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    os.fsync(fd)
                finally:
                    os.close(fd)
            self.snapshot()
        except BaseException:
            self.close()
            raise

    @staticmethod
    def _private(path: Path, *, directory: bool = False) -> None:
        info = path.lstat()
        check(
            (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode))
            and info.st_uid == os.getuid()
            and not info.st_mode & 0o077,
            "PrivatePathRequired",
        )

    def _identity(self) -> str:
        return canonical({"schema": SCHEMA, "source_hash": self.registration.fingerprint}).decode()

    def close(self) -> None:
        if hasattr(self, "db"):
            self.db.close()
        os.close(self.lock_fd)

    def __enter__(self) -> "CallbackInbox":
        return self

    def __exit__(self, *args) -> None:
        self.close()

    def _read(self) -> dict:
        check(
            self.db.execute("SELECT body FROM identity").fetchall() == [(self._identity(),)],
            "SourceRegistrationChanged",
        )
        count, size = self.db.execute(
            "SELECT count(*),coalesce(sum(length(body)),0) FROM events"
        ).fetchone()
        check(count <= MAX_RECORDS and size <= MAX_BYTES, "InboxCapacity")
        operations: dict = {}
        head = "0" * 64
        quarantined = False
        for expected, (sequence, raw) in enumerate(
            self.db.execute("SELECT sequence,body FROM events ORDER BY sequence"), 1
        ):
            event = json.loads(raw)
            check(
                canonical(event).decode() == raw
                and event["previous_hash"] == head
                and sequence == expected
                and event["sequence"] == expected,
                "InboxHistoryConflict",
            )
            check(
                set(event) == {"sequence", "previous_hash", "kind", "key", "payload"},
                "InvalidEvent",
            )
            kind, key, payload = event["kind"], event["key"], event["payload"]
            if kind == "Intent":
                check(key not in operations, "DuplicateIntent")
                operations[key] = {"request": payload, "dispatched": False, "response": None}
            elif kind == "Dispatch":
                check(
                    key in operations and not operations[key]["dispatched"] and payload is None,
                    "InvalidDispatch",
                )
                operations[key]["dispatched"] = True
            elif kind == "Result":
                check(
                    key in operations
                    and operations[key]["dispatched"]
                    and operations[key]["response"] is None,
                    "InvalidResult",
                )
                check(
                    type(payload) is dict
                    and payload.get("operation_key") == key
                    and payload.get("request_hash") == digest(operations[key]["request"])
                    and payload.get("schema") == SCHEMA,
                    "StoredResultBindingMismatch",
                )
                operations[key]["response"] = canonical(payload)
            elif kind == "Conflict":
                quarantined = True
            else:
                raise ValueError("UnknownInboxEvent")
            head = digest(event)
        return {
            "operations": operations,
            "head": head,
            "sequence": count,
            "quarantined": quarantined,
            "execution_enabled": False,
            "accounting_eligible": False,
            "release_verified": False,
        }

    def snapshot(self) -> dict:
        with self.mutex:
            fcntl.flock(self.lock_fd, fcntl.LOCK_EX)
            try:
                return self._read()
            finally:
                fcntl.flock(self.lock_fd, fcntl.LOCK_UN)

    def _append(self, kind: str, key: str, payload: object = None) -> None:
        state = self._read()
        check(state["sequence"] < MAX_RECORDS, "InboxCapacity")
        event = {
            "sequence": state["sequence"] + 1,
            "previous_hash": state["head"],
            "kind": kind,
            "key": key,
            "payload": payload,
        }
        raw = canonical(event).decode()
        size = self.db.execute("SELECT coalesce(sum(length(body)),0) FROM events").fetchone()[0]
        check(size + len(raw) <= MAX_BYTES - 1048576, "InboxCapacity")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            self.db.execute("INSERT INTO events VALUES (?,?)", (event["sequence"], raw))
            self.db.execute("COMMIT")
        except BaseException:
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")
            raise

    def _store_result(self, key: str, raw: bytes) -> None:
        self._append("Result", key, json.loads(raw))

    def handle(self, request: CallbackRequest, source: CallbackSource) -> bytes | None:
        """Return identical committed bytes, or None for an unresolved external effect.

        There is deliberately no retry_apply parameter. No shipped profile proves
        durable source idempotency; an empty lookup therefore remains Unknown.
        """
        check(source.registration == self.registration, "SourceRegistrationChanged")
        self.registration.require(VERBS[request.verb], request.identity)
        key = request.key(self.registration)
        with self.mutex:
            fcntl.flock(self.lock_fd, fcntl.LOCK_EX)
            try:
                state = self._read()
                operation = state["operations"].get(key)
                if operation and operation["request"] != request.body():
                    self._append(
                        "Conflict", key, {"reason": "RequestConflict", "request": request.body()}
                    )
                    raise ValueError("RequestConflict")
                check(not state["quarantined"], "InboxQuarantined")
                if operation and operation["response"] is not None:
                    return operation["response"]
                if operation is None:
                    self._append("Intent", key, request.body())
                    operation = {"dispatched": False}
                dispatched = operation["dispatched"]
                if not dispatched:
                    self._append("Dispatch", key)
                # Failure before/after apply leaves Dispatch committed. Source
                # exceptions propagate without fabricating a successful receipt.
                raw = source.lookup(key, request) if dispatched else source.apply(key, request)
                if raw is None:
                    return None
                try:
                    validate_response(raw, key, request)
                except (ValueError, TypeError, UnicodeError):
                    self._append("Conflict", key, {"reason": "InvalidSourceResponse"})
                    raise
                self._store_result(key, raw)
                return raw
            finally:
                fcntl.flock(self.lock_fd, fcntl.LOCK_UN)
