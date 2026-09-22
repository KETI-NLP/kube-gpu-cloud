"""Private one-object pilot DELETE intent/reply journal; never proves cleanup."""

import copy
import json
import os
import sqlite3
from pathlib import Path

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.observation import check

from gpu_platform_agent.nri_s1_install_journal import (
    ZERO,
    _private_database,
    _private_directory,
)


class S1PilotDeleteJournal:
    """Bind the first reverse-order UID delete to one complete CREATE journal."""

    def __init__(self, install):
        check(type(install.pilot_target) is dict, "S1PilotDeleteTargetRequired")
        progress = install.create_progress()
        check(
            len(progress["created"]) == 8 and not progress["unknown_request_outcome"],
            "S1PilotDeleteCreateResponsesIncomplete",
        )
        review = install.rollback_review()
        operations = review["proposed_uid_precondition_deletes"]
        check(
            len(operations) == 8
            and operations[0]["kind"] == "Job"
            and operations[0]["method"] == "DELETE"
            and operations[0]["requires_previous_absence_verification"] is False
            and operations[0]["requires_child_inventory_before_namespace_cleanup"] is False
            and all(operation["kind"] != "Namespace" for operation in operations),
            "S1PilotDeleteReviewIncomplete",
        )
        snapshot = install.snapshot()
        self.install = install
        self.operation = copy.deepcopy(operations[0])
        self.header = {
            "attempt_id": snapshot["attempt_id"],
            "manifest_digest": snapshot["manifest_digest"],
            "pilot_target_digest": review["pilot_target_digest"],
            "create_event_head": snapshot["event_head"],
            "operation_digest": digest(self.operation),
        }
        directory = Path(install.directory)
        _private_directory(directory)
        path = directory / "s1-pilot-delete.sqlite"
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
            parent = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
            try:
                os.fsync(parent)
            finally:
                os.close(parent)
        _private_database(path)
        self.c = sqlite3.connect(path, timeout=5, isolation_level=None)
        try:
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
                    BEGIN SELECT RAISE(ABORT,'immutable delete event'); END;
                CREATE TRIGGER IF NOT EXISTS event_delete BEFORE DELETE ON events
                    BEGIN SELECT RAISE(ABORT,'retained delete event'); END;
            """)
            self.c.execute("BEGIN IMMEDIATE")
            try:
                old = self.c.execute("SELECT body FROM scope").fetchall()
                expected = canonical(self.header).decode()
                check(not old or old == [(expected,)], "S1PilotDeleteScopeChanged")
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

    def _assert_install_current(self):
        snapshot = self.install.snapshot()
        check(
            digest(self.operation) == self.header["operation_digest"]
            and snapshot["attempt_id"] == self.header["attempt_id"]
            and snapshot["manifest_digest"] == self.header["manifest_digest"]
            and snapshot["event_head"] == self.header["create_event_head"]
            and snapshot["created_responses"] == 8
            and snapshot["unknown_request_outcome"] is False,
            "S1PilotDeleteCreateJournalChanged",
        )

    def _validate(self):
        self._assert_install_current()
        check(
            self.c.execute("SELECT body FROM scope").fetchall()
            == [(canonical(self.header).decode(),)],
            "S1PilotDeleteScopeChanged",
        )
        previous = ZERO
        intent = False
        reply = None
        rows = self.c.execute(
            "SELECT seq,body,previous_hash,event_hash FROM events ORDER BY seq"
        ).fetchall()
        for index, (seq, raw, before, head) in enumerate(rows, 1):
            event = json.loads(raw)
            check(
                seq == index
                and raw == canonical(event).decode()
                and before == previous
                and head == digest({"previous_hash": before, "body": event})
                and event.get("operation_digest") == self.header["operation_digest"],
                "S1PilotDeleteJournalCorrupt",
            )
            if event.get("phase") == "Intent":
                check(
                    set(event) == {"phase", "operation_digest", "operation"}
                    and event["operation"] == self.operation
                    and not intent
                    and reply is None,
                    "S1PilotDeleteJournalCorrupt",
                )
                intent = True
            else:
                check(
                    event.get("phase") == "Reply"
                    and set(event) == {"phase", "operation_digest", "status", "body"}
                    and intent
                    and reply is None,
                    "S1PilotDeleteJournalCorrupt",
                )
                self._validate_reply(event["status"], event["body"])
                reply = {"status": event["status"], "body": event["body"]}
            previous = head
        return intent, reply, previous

    @staticmethod
    def _validate_reply(status, body):
        check(
            type(status) is int
            and status in {200, 202, 204}
            and (
                (status == 204 and body is None)
                or (
                    status in {200, 202}
                    and type(body) is dict
                    and body.get("apiVersion") == "v1"
                    and body.get("kind") == "Status"
                    and body.get("status") == "Success"
                    and body.get("code", status) == status
                )
            )
            and len(canonical(body)) <= 131072,
            "S1PilotDeleteReplyInvalid",
        )

    def _append(self, event, previous):
        raw = canonical(event).decode()
        check(len(raw) <= 131072, "S1PilotDeleteEventTooLarge")
        head = digest({"previous_hash": previous, "body": event})
        self.c.execute(
            "INSERT INTO events(seq,body,previous_hash,event_hash) VALUES (?,?,?,?)",
            (self.c.execute("SELECT count(*) FROM events").fetchone()[0] + 1, raw, previous, head),
        )

    def begin_delete(self):
        """Persist the exact UID-precondition request before any DELETE; never retry."""
        self.c.execute("BEGIN IMMEDIATE")
        try:
            intent, reply, head = self._validate()
            if intent:
                result = "AlreadyRecorded" if reply is not None else "UnknownRequestOutcome"
            else:
                self._append(
                    {
                        "phase": "Intent",
                        "operation_digest": self.header["operation_digest"],
                        "operation": self.operation,
                    },
                    head,
                )
                result = "IntentDurable"
            self.c.commit()
            return result
        except BaseException:
            self.c.rollback()
            raise

    def record_reply(self, status, body):
        self._validate_reply(status, body)
        self.c.execute("BEGIN IMMEDIATE")
        try:
            intent, reply, head = self._validate()
            check(intent, "S1PilotDeleteIntentRequired")
            if reply is not None:
                check(reply == {"status": status, "body": body}, "S1PilotDeleteReplyConflict")
                result = "AlreadyRecorded"
            else:
                self._append(
                    {
                        "phase": "Reply",
                        "operation_digest": self.header["operation_digest"],
                        "status": status,
                        "body": body,
                    },
                    head,
                )
                result = "ReplyDurable"
            self.c.commit()
            return result
        except BaseException:
            self.c.rollback()
            raise

    def snapshot(self):
        intent, reply, head = self._validate()
        return {
            "operation_digest": self.header["operation_digest"],
            "event_head": head,
            "intent_durable": intent,
            "reply_durable": reply is not None,
            "unknown_delete_outcome": intent and reply is None,
            "delete_authorized": False,
            "cleanup_complete": False,
            "gpu_released": False,
        }
