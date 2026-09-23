"""Private durable S1 CREATE intent/response journal; no Kubernetes write path."""

import copy
import json
import os
import sqlite3
import stat
from pathlib import Path

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.observation import check, registration

from gpu_platform_agent.nri_s1_preflight import _directory_chain
from gpu_platform_agent.nri_s1_review import pilot_scope, review_candidate
from gpu_platform_agent.nri_s1_rollback import _identity, _uuid, review_rollback

CREATE_ORDER = {
    "Namespace": 0,
    "ServiceAccount": 1,
    "ConfigMap": 2,
    "Role": 3,
    "ClusterRole": 4,
    "RoleBinding": 5,
    "ClusterRoleBinding": 6,
    "DaemonSet": 7,
    "Job": 8,
}
ZERO = "0" * 64


def _private_directory(directory):
    info = os.lstat(directory)
    check(
        stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and info.st_mode & 0o077 == 0
        and _directory_chain(directory, os.geteuid()),
        "S1InstallPrivateDirectoryRequired",
    )


def _private_database(path):
    info = os.lstat(path)
    check(
        stat.S_ISREG(info.st_mode)
        and info.st_uid == os.geteuid()
        and info.st_nlink == 1
        and info.st_mode & 0o077 == 0,
        "S1InstallPrivateJournalRequired",
    )


class S1InstallJournal:
    """One attempt per pre-created private directory; no automatic CREATE retry."""

    def __init__(
        self,
        directory,
        registered,
        items,
        attempt_id,
        *,
        pilot_target=None,
        admission_receipt_sha256=None,
        admission_expected_subject=None,
        read_only=False,
    ):
        check(type(read_only) is bool, "S1InstallReadOnlyInvalid")
        registration(registered)
        node_name = (
            pilot_scope(pilot_target, registered)[2] if pilot_target is not None else "workstation1"
        )
        review = review_candidate(items, registered, node_name=node_name, pilot_target=pilot_target)
        _uuid(attempt_id)
        self.candidate_items = copy.deepcopy(items)
        self.items = sorted(
            self.candidate_items,
            key=lambda row: (CREATE_ORDER[row["kind"]], row["metadata"]["name"]),
        )
        self.rows = {_identity(row): row for row in self.items}
        scope = registered["registration"]["scope"]
        self.header = {
            "attempt_id": attempt_id,
            "manifest_digest": review["manifest_digest"],
            "cluster_uid": scope["cluster_uid"],
            "node_uid": scope["node_uid"],
            "boot_id": scope["boot_id"],
        }
        if pilot_target is not None:
            self.header["pilot_target_digest"] = digest(pilot_target)
            self.header["preexisting_namespace_uids"] = review["preexisting_namespace_uids"]
        if admission_receipt_sha256 is not None or admission_expected_subject is not None:
            check(
                pilot_target is not None
                and type(admission_receipt_sha256) is str
                and len(admission_receipt_sha256) == 64
                and all(value in "0123456789abcdef" for value in admission_receipt_sha256)
                and type(admission_expected_subject) is str
                and 0 < len(admission_expected_subject) <= 256
                and admission_expected_subject.strip() == admission_expected_subject,
                "S1InstallAdmissionReceiptBindingInvalid",
            )
            self.header["admission_receipt_sha256"] = admission_receipt_sha256
            self.header["admission_expected_subject"] = admission_expected_subject
        self.pilot_target = copy.deepcopy(pilot_target)
        self.registered = copy.deepcopy(registered)
        self.admission_receipt_verified = False
        self.read_only = read_only
        self.directory = Path(directory)
        _private_directory(self.directory)
        path = self.directory / "s1-install.sqlite"
        if not read_only:
            try:
                fd = os.open(
                    path,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                    0o600,
                )
            except FileExistsError:
                pass
            else:
                os.close(fd)
                parent = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
                try:
                    os.fsync(parent)
                finally:
                    os.close(parent)
        _private_database(path)
        database = path.as_uri() + "?mode=ro" if read_only else path
        self.c = sqlite3.connect(database, timeout=5, isolation_level=None, uri=read_only)
        try:
            if read_only:
                self.c.execute("PRAGMA query_only=ON")
                self._validate()
                return
            self.c.execute("PRAGMA journal_mode=DELETE")
            self.c.execute("PRAGMA synchronous=EXTRA")
            self.c.execute("PRAGMA max_page_count=16384")
            self.c.executescript("""
                CREATE TABLE IF NOT EXISTS scope(id INTEGER PRIMARY KEY CHECK(id=1), body TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, body TEXT NOT NULL,
                    previous_hash TEXT NOT NULL, event_hash TEXT NOT NULL);
                CREATE TRIGGER IF NOT EXISTS scope_update BEFORE UPDATE ON scope
                    BEGIN SELECT RAISE(ABORT,'immutable scope'); END;
                CREATE TRIGGER IF NOT EXISTS scope_delete BEFORE DELETE ON scope
                    BEGIN SELECT RAISE(ABORT,'retained scope'); END;
                CREATE TRIGGER IF NOT EXISTS event_update BEFORE UPDATE ON events
                    BEGIN SELECT RAISE(ABORT,'immutable install event'); END;
                CREATE TRIGGER IF NOT EXISTS event_delete BEFORE DELETE ON events
                    BEGIN SELECT RAISE(ABORT,'retained install event'); END;
            """)
            self.c.execute("BEGIN IMMEDIATE")
            try:
                old = self.c.execute("SELECT body FROM scope").fetchall()
                expected = canonical(self.header).decode()
                check(not old or old == [(expected,)], "S1InstallScopeChanged")
                if not old:
                    self.c.execute("INSERT INTO scope VALUES (1,?)", (expected,))
                self.c.commit()
            except BaseException:
                self.c.rollback()
                raise
            self._validate()
        except BaseException:
            self.c.close()
            raise

    def close(self):
        self.c.close()

    def _validate(self):
        """Reconstruct intent/response state and hash head from immutable rows."""
        check(
            self.c.execute("SELECT body FROM scope").fetchall()
            == [(canonical(self.header).decode(),)],
            "S1InstallScopeChanged",
        )
        states: dict[tuple, dict] = {}
        previous = ZERO
        rows = self.c.execute(
            "SELECT seq,body,previous_hash,event_hash FROM events ORDER BY seq"
        ).fetchall()
        for index, (seq, raw, before, head) in enumerate(rows, 1):
            event = json.loads(raw)
            check(
                seq == index
                and raw == canonical(event).decode()
                and before == previous
                and head == digest({"previous_hash": before, "body": event}),
                "S1InstallJournalCorrupt",
            )
            key = (event.get("kind"), event.get("namespace"), event.get("name"))
            check(key in self.rows, "S1InstallJournalCorrupt")
            candidate = self.rows[key]
            check(
                event.get("request_digest") == digest(candidate),
                "S1InstallJournalCorrupt",
            )
            if event.get("phase") == "Intent":
                check(
                    set(event)
                    == {"phase", "kind", "namespace", "name", "request_digest", "request"}
                    and event["request"] == candidate
                    and key not in states
                    and len(states) < len(self.items)
                    and key == _identity(self.items[len(states)])
                    and all(value["response"] is not None for value in states.values()),
                    "S1InstallJournalCorrupt",
                )
                states[key] = {"response": None}
            else:
                check(
                    event.get("phase") == "Response"
                    and set(event)
                    == {"phase", "kind", "namespace", "name", "request_digest", "response"}
                    and key in states
                    and states[key]["response"] is None,
                    "S1InstallJournalCorrupt",
                )
                self._validate_response(candidate, event["response"])
                states[key]["response"] = event["response"]
            previous = head
        return states, previous

    @staticmethod
    def _validate_response(candidate, response):
        check(
            type(response) is dict and len(canonical(response)) <= 131072,
            "S1InstallResponseInvalid",
        )
        metadata = response.get("metadata")
        check(
            response.get("apiVersion") == candidate["apiVersion"]
            and response.get("kind") == candidate["kind"]
            and type(metadata) is dict
            and metadata.get("name") == candidate["metadata"]["name"]
            and metadata.get("namespace") == candidate["metadata"].get("namespace")
            and metadata.get("deletionTimestamp") is None,
            "S1InstallResponseInvalid",
        )
        _uuid(metadata.get("uid"))

    def _append(self, event, previous):
        raw = canonical(event).decode()
        check(len(raw) <= 131072, "S1InstallEventTooLarge")
        head = digest({"previous_hash": previous, "body": event})
        self.c.execute(
            "INSERT INTO events(seq,body,previous_hash,event_hash) VALUES (?,?,?,?)",
            (self.c.execute("SELECT count(*) FROM events").fetchone()[0] + 1, raw, previous, head),
        )
        return head

    def begin_create(self, row):
        """Persist an intent; a repeated call never authorizes another POST."""
        check(not self.read_only, "S1InstallJournalReadOnly")
        key = _identity(row)
        check(key in self.rows and row == self.rows[key], "S1InstallObjectMismatch")
        self.c.execute("BEGIN IMMEDIATE")
        try:
            states, head = self._validate()
            if key in states:
                result = (
                    "AlreadyRecorded"
                    if states[key]["response"] is not None
                    else "UnknownRequestOutcome"
                )
            else:
                check(
                    len(states) < len(self.items)
                    and key == _identity(self.items[len(states)])
                    and all(value["response"] is not None for value in states.values()),
                    "S1InstallCreateOrderOrUnknown",
                )
                self._append(
                    {
                        "phase": "Intent",
                        "kind": key[0],
                        "namespace": key[1],
                        "name": key[2],
                        "request_digest": digest(row),
                        "request": row,
                    },
                    head,
                )
                result = "IntentDurable"
            self.c.commit()
            return result
        except BaseException:
            self.c.rollback()
            raise

    def record_response(self, row, response):
        """Persist only a matching returned CREATE object, or replay exactly."""
        check(not self.read_only, "S1InstallJournalReadOnly")
        key = _identity(row)
        check(key in self.rows and row == self.rows[key], "S1InstallObjectMismatch")
        self._validate_response(row, response)
        self.c.execute("BEGIN IMMEDIATE")
        try:
            states, head = self._validate()
            check(key in states, "S1InstallIntentRequired")
            old = states[key]["response"]
            if old is not None:
                check(old == response, "S1InstallResponseConflict")
                result = "AlreadyRecorded"
            else:
                self._append(
                    {
                        "phase": "Response",
                        "kind": key[0],
                        "namespace": key[1],
                        "name": key[2],
                        "request_digest": digest(row),
                        "response": response,
                    },
                    head,
                )
                result = "ResponseDurable"
            self.c.commit()
            return result
        except BaseException:
            self.c.rollback()
            raise

    def snapshot(self):
        states, head = self._validate()
        return {
            "attempt_id": self.header["attempt_id"],
            "manifest_digest": self.header["manifest_digest"],
            "event_head": head,
            "created_responses": sum(value["response"] is not None for value in states.values()),
            "unknown_request_outcome": any(value["response"] is None for value in states.values()),
            "create_authorized": False,
            "rollback_authorized": False,
        }

    def create_progress(self):
        """Expose retained response UIDs for an external, still-unapproved pilot port."""
        states, _ = self._validate()
        return {
            "created": [
                {
                    "kind": key[0],
                    "namespace": key[1],
                    "name": key[2],
                    "uid": states[key]["response"]["metadata"]["uid"],
                }
                for row in self.items
                if (key := _identity(row)) in states and states[key]["response"] is not None
            ],
            "unknown_request_outcome": any(value["response"] is None for value in states.values()),
        }

    def durable_status(self):
        """Return one internally consistent event head, UID set and unknown state."""
        states, head = self._validate()
        created = [
            {
                "kind": key[0],
                "namespace": key[1],
                "name": key[2],
                "uid": states[key]["response"]["metadata"]["uid"],
            }
            for row in self.items
            if (key := _identity(row)) in states and states[key]["response"] is not None
        ]
        return {
            "event_head": head,
            "created": created,
            "created_responses": len(created),
            "unknown_request_outcome": any(value["response"] is None for value in states.values()),
        }

    def rollback_review(self):
        """Feed retained responses to existing unapproved UID rollback reviewer."""
        states, _ = self._validate()
        claim_keys = ("attempt_id", "manifest_digest", "cluster_uid", "node_uid", "boot_id")
        claim = {
            **{key: self.header[key] for key in claim_keys},
            "create_responses": [
                {
                    "kind": key[0],
                    "namespace": key[1],
                    "name": key[2],
                    "uid": states[key]["response"]["metadata"]["uid"],
                    "request_digest": digest(self.rows[key]),
                }
                for row in self.items
                if (key := _identity(row)) in states and states[key]["response"] is not None
            ],
        }
        if self.pilot_target is not None:
            claim.update(
                pilot_target_digest=self.header["pilot_target_digest"],
                preexisting_namespace_uids=self.header["preexisting_namespace_uids"],
            )
        return review_rollback(
            self.candidate_items, self.registered, claim, pilot_target=self.pilot_target
        )
