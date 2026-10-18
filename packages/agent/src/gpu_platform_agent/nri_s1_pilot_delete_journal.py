"""Private one-object pilot DELETE intent/reply journal; never proves cleanup."""

import copy
import fcntl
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

DELETE_KINDS = (
    "Job",
    "DaemonSet",
    "ClusterRoleBinding",
    "RoleBinding",
    "ClusterRole",
    "Role",
    "ConfigMap",
    "ServiceAccount",
)

DELETE_API_VERSIONS = {
    "Job": "batch/v1",
    "DaemonSet": "apps/v1",
    "ClusterRoleBinding": "rbac.authorization.k8s.io/v1",
    "RoleBinding": "rbac.authorization.k8s.io/v1",
    "ClusterRole": "rbac.authorization.k8s.io/v1",
    "Role": "rbac.authorization.k8s.io/v1",
    "ConfigMap": "v1",
    "ServiceAccount": "v1",
}


class S1PilotDeleteJournal:
    """Bind one reverse-order UID delete to CREATE and predecessor evidence."""

    def __init__(self, install, *, operation_index=0, predecessor=None, read_only=False):
        check(type(read_only) is bool, "S1PilotDeleteReadOnlyInvalid")
        check(type(install.pilot_target) is dict, "S1PilotDeleteTargetRequired")
        check(
            type(operation_index) is int
            and 0 <= operation_index < len(DELETE_KINDS)
            and ((operation_index == 0) == (predecessor is None)),
            "S1PilotDeleteSequenceInvalid",
        )
        progress = install.create_progress()
        check(
            len(progress["created"]) == 8 and not progress["unknown_request_outcome"],
            "S1PilotDeleteCreateResponsesIncomplete",
        )
        review = install.rollback_review()
        operations = review["proposed_uid_precondition_deletes"]
        check(
            len(operations) == 8
            and tuple(operation["kind"] for operation in operations) == DELETE_KINDS
            and all(operation["kind"] != "Namespace" for operation in operations),
            "S1PilotDeleteReviewIncomplete",
        )
        predecessor_head = ZERO
        if predecessor is not None:
            check(
                predecessor.install is install
                and predecessor.operation_index == operation_index - 1,
                "S1PilotDeleteSequenceInvalid",
            )
            prior = predecessor.snapshot()
            check(
                prior["reply_durable"] is True
                and prior["cleanup_evidence_verified"] is True
                and prior["unknown_delete_outcome"] is False,
                "S1PilotDeletePredecessorIncomplete",
            )
            predecessor_head = prior["event_head"]
        snapshot = install.snapshot()
        self.install = install
        self.predecessor = predecessor
        self.operation_index = operation_index
        self.read_only = read_only
        self.prior_operations = copy.deepcopy(operations[:operation_index])
        self.operation = copy.deepcopy(operations[operation_index])
        check(
            self.operation["method"] == "DELETE"
            and self.operation["requires_previous_absence_verification"] is (operation_index > 0)
            and self.operation["requires_child_inventory_before_namespace_cleanup"] is False,
            "S1PilotDeleteReviewIncomplete",
        )
        self.header = {
            "attempt_id": snapshot["attempt_id"],
            "manifest_digest": snapshot["manifest_digest"],
            "pilot_target_digest": review["pilot_target_digest"],
            "create_event_head": snapshot["event_head"],
            "operation_index": operation_index,
            "predecessor_event_head": predecessor_head,
            "operation_digest": digest(self.operation),
        }
        directory = Path(install.directory)
        _private_directory(directory)
        path = directory / (
            "s1-pilot-delete.sqlite"
            if operation_index == 0
            else f"s1-pilot-delete-{operation_index + 1}.sqlite"
        )
        # A visible O_EXCL file is not yet a committed schema/scope. Coordinate
        # constructors BEFORE publication; a file-only lock is too late.
        # Existing mutable peers may reopen together: their original SQLite
        # header/intent transactions remain the arbiter, not an EX open gate.
        parent = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            try:
                fcntl.flock(parent, fcntl.LOCK_SH | fcntl.LOCK_NB)
                if not read_only:
                    try:
                        os.lstat(path)
                    except FileNotFoundError:
                        fcntl.flock(parent, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise ValueError("S1PilotDeleteInitializationBusy") from None
            _private_directory(directory)
            held, named = os.fstat(parent), os.lstat(directory)
            check(
                (held.st_dev, held.st_ino) == (named.st_dev, named.st_ino),
                "S1PilotDeleteDirectoryChanged",
            )
            self._open_database(path)
        finally:
            os.close(parent)

    def _open_database(self, path):
        read_only = self.read_only
        directory = path.parent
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
                parent = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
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
        predecessor_current = (
            self.predecessor is None
            and self.header["predecessor_event_head"] == ZERO
            or self.predecessor is not None
            and self.predecessor.snapshot()["event_head"] == self.header["predecessor_event_head"]
        )
        check(
            digest(self.operation) == self.header["operation_digest"]
            and predecessor_current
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
        cleanup = None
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
            elif event.get("phase") == "Reply":
                check(
                    set(event) == {"phase", "operation_digest", "status", "body"}
                    and intent
                    and reply is None,
                    "S1PilotDeleteJournalCorrupt",
                )
                self._validate_reply(event["status"], event["body"])
                reply = {"status": event["status"], "body": event["body"]}
            else:
                phase = "ChildCleanup" if self.operation_index < 2 else "ObjectAbsence"
                check(
                    event.get("phase") == phase
                    and set(event) == {"phase", "operation_digest", "evidence"}
                    and 0 <= self.operation_index < len(DELETE_KINDS)
                    and self.operation["kind"] == DELETE_KINDS[self.operation_index]
                    and reply is not None
                    and cleanup is None,
                    "S1PilotDeleteJournalCorrupt",
                )
                self._validate_cleanup(event["evidence"])
                cleanup = event["evidence"]
            previous = head
        return intent, reply, cleanup, previous

    def _validate_cleanup(self, evidence):
        if self.operation_index >= 2:
            remaining = {
                (item["kind"], item["namespace"], item["name"]): item["uid"]
                for item in self.install.create_progress()["created"]
            }
            for operation in [*self.prior_operations, self.operation]:
                remaining.pop((operation["kind"], operation["namespace"], operation["name"]))
            order = {kind: index for index, kind in enumerate(DELETE_KINDS)}
            remaining_rows = [
                {"kind": key[0], "namespace": key[1], "name": key[2], "uid": uid}
                for key, uid in sorted(
                    remaining.items(), key=lambda item: (order[item[0][0]], item[0][2])
                )
            ]
            check(
                type(evidence) is dict
                and set(evidence)
                == {
                    "kind",
                    "namespace",
                    "name",
                    "object_uid",
                    "name_absent",
                    "remaining_objects",
                    "remaining_objects_digest",
                    "identity_digest",
                    "api_snapshot_only",
                }
                and evidence["kind"] == self.operation["kind"]
                and evidence["namespace"] == self.operation["namespace"]
                and evidence["name"] == self.operation["name"]
                and evidence["object_uid"] == self.operation["body"]["preconditions"]["uid"]
                and evidence["name_absent"] is True
                and type(evidence["remaining_objects"]) is int
                and evidence["remaining_objects"] == len(DELETE_KINDS) - self.operation_index - 1
                and evidence["remaining_objects"] == len(remaining_rows)
                and evidence["remaining_objects_digest"] == digest(remaining_rows)
                and evidence["api_snapshot_only"] is True
                and all(
                    type(evidence[key]) is str
                    and len(evidence[key]) == 64
                    and all(character in "0123456789abcdef" for character in evidence[key])
                    for key in ("remaining_objects_digest", "identity_digest")
                ),
                "S1PilotDeleteCleanupEvidenceInvalid",
            )
            return
        if self.operation_index == 1 and self.operation["kind"] == "DaemonSet":
            nullable_hash = evidence.get("retained_outbox_sha256")
            check(
                type(evidence) is dict
                and set(evidence)
                == {
                    "daemonset_uid",
                    "daemonset_name_absent",
                    "pod_list_resource_version",
                    "pod_list_pages",
                    "inspected_pods",
                    "owned_pod_uids",
                    "identity_digest",
                    "host_evidence_digest",
                    "source_journal_state",
                    "retained_outbox_sha256",
                    "observer_runtime_absent",
                    "runtime_socket_preserved",
                    "nri_client_connection_absence_verified",
                }
                and evidence["daemonset_uid"] == self.operation["body"]["preconditions"]["uid"]
                and evidence["daemonset_name_absent"] is True
                and type(evidence["pod_list_resource_version"]) is str
                and 0 < len(evidence["pod_list_resource_version"]) <= 256
                and type(evidence["pod_list_pages"]) is int
                and 1 <= evidence["pod_list_pages"] <= 10
                and type(evidence["inspected_pods"]) is int
                and 0 <= evidence["inspected_pods"] <= 1000
                and evidence["owned_pod_uids"] == []
                and evidence["source_journal_state"] in {"NeverAttempted", "AttemptedRetained"}
                and (
                    evidence["source_journal_state"] == "NeverAttempted"
                    and nullable_hash is None
                    or evidence["source_journal_state"] == "AttemptedRetained"
                    and type(nullable_hash) is str
                    and len(nullable_hash) == 64
                )
                and evidence["observer_runtime_absent"] is True
                and evidence["runtime_socket_preserved"] is True
                and evidence["nri_client_connection_absence_verified"] is False
                and all(
                    type(evidence[key]) is str
                    and len(evidence[key]) == 64
                    and all(character in "0123456789abcdef" for character in evidence[key])
                    for key in ("identity_digest", "host_evidence_digest")
                )
                and (
                    nullable_hash is None
                    or all(character in "0123456789abcdef" for character in nullable_hash)
                ),
                "S1PilotDeleteCleanupEvidenceInvalid",
            )
            return
        check(
            self.operation_index == 0
            and self.operation["kind"] == "Job"
            and type(evidence) is dict
            and set(evidence)
            == {
                "job_uid",
                "job_name_absent",
                "pod_list_resource_version",
                "pod_list_pages",
                "inspected_pods",
                "owned_pod_uids",
                "identity_digest",
            }
            and evidence["job_uid"] == self.operation["body"]["preconditions"]["uid"]
            and evidence["job_name_absent"] is True
            and type(evidence["pod_list_resource_version"]) is str
            and 0 < len(evidence["pod_list_resource_version"]) <= 256
            and type(evidence["pod_list_pages"]) is int
            and 1 <= evidence["pod_list_pages"] <= 10
            and type(evidence["inspected_pods"]) is int
            and 0 <= evidence["inspected_pods"] <= 1000
            and evidence["owned_pod_uids"] == []
            and type(evidence["identity_digest"]) is str
            and len(evidence["identity_digest"]) == 64
            and all(character in "0123456789abcdef" for character in evidence["identity_digest"]),
            "S1PilotDeleteCleanupEvidenceInvalid",
        )

    def _validate_reply(self, status, body):
        metadata = body.get("metadata") if type(body) is dict else None
        deleted_object = (
            status in {200, 202}
            and type(body) is dict
            and body.get("apiVersion") == DELETE_API_VERSIONS[self.operation["kind"]]
            and body.get("kind") == self.operation["kind"]
            and type(metadata) is dict
            and metadata.get("name") == self.operation["name"]
            and metadata.get("namespace") == self.operation["namespace"]
            and metadata.get("uid") == self.operation["body"]["preconditions"]["uid"]
            and type(metadata.get("deletionTimestamp")) is str
            and 0 < len(metadata["deletionTimestamp"]) <= 64
        )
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
                or deleted_object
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
        check(not self.read_only, "S1PilotDeleteJournalReadOnly")
        self.c.execute("BEGIN IMMEDIATE")
        try:
            intent, reply, _cleanup, head = self._validate()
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
        check(not self.read_only, "S1PilotDeleteJournalReadOnly")
        self._validate_reply(status, body)
        self.c.execute("BEGIN IMMEDIATE")
        try:
            intent, reply, _cleanup, head = self._validate()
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

    def record_child_cleanup(self, evidence):
        """Retain bounded child/host evidence; never infer physical GPU cleanup."""
        check(
            self.operation_index in {0, 1} and self.operation["kind"] in {"Job", "DaemonSet"},
            "S1PilotDeleteCleanupEvidenceInvalid",
        )
        return self._record_cleanup(evidence, "ChildCleanup")

    def record_object_absence(self, evidence):
        """Retain API name/UID absence; never infer host or physical cleanup."""
        check(
            2 <= self.operation_index < len(DELETE_KINDS)
            and self.operation["kind"] == DELETE_KINDS[self.operation_index],
            "S1PilotDeleteCleanupEvidenceInvalid",
        )
        return self._record_cleanup(evidence, "ObjectAbsence")

    def _record_cleanup(self, evidence, phase):
        check(not self.read_only, "S1PilotDeleteJournalReadOnly")
        self._validate_cleanup(evidence)
        self.c.execute("BEGIN IMMEDIATE")
        try:
            intent, reply, cleanup, head = self._validate()
            check(intent and reply is not None, "S1PilotDeleteReplyRequired")
            if cleanup is not None:
                check(cleanup == evidence, "S1PilotDeleteCleanupEvidenceConflict")
                result = "AlreadyRecorded"
            else:
                self._append(
                    {
                        "phase": phase,
                        "operation_digest": self.header["operation_digest"],
                        "evidence": evidence,
                    },
                    head,
                )
                result = "CleanupEvidenceDurable"
            self.c.commit()
            return result
        except BaseException:
            self.c.rollback()
            raise

    def snapshot(self):
        intent, reply, cleanup, head = self._validate()
        return {
            "operation_index": self.operation_index,
            "operation_digest": self.header["operation_digest"],
            "event_head": head,
            "intent_durable": intent,
            "reply_durable": reply is not None,
            "unknown_delete_outcome": intent and reply is None,
            "child_cleanup_verified": cleanup is not None,
            "cleanup_evidence_verified": cleanup is not None,
            "predecessor_absence_verified": cleanup is not None and self.operation_index >= 2,
            "cleanup_evidence_digest": None if cleanup is None else digest(cleanup),
            "host_evidence_digest": (
                cleanup.get("host_evidence_digest") if type(cleanup) is dict else None
            ),
            "delete_authorized": False,
            "cleanup_complete": False,
            "rollback_chain_complete": self.operation_index == len(DELETE_KINDS) - 1
            and cleanup is not None,
            "gpu_released": False,
        }
