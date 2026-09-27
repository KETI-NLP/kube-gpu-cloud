"""Durable one-Pod lifecycle for the post-import no-hostPath smoke."""

import argparse
import copy
import hashlib
import json
import os
import sqlite3
import stat
import sys
from pathlib import Path
from typing import Any
from uuid import UUID

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_agent.journal import ProtocolError  # noqa: E402
from gpu_platform_agent.nri_s1_pilot_transport import (  # noqa: E402
    PilotKubernetesHTTPS,
    PilotTLSConfig,
)
from gpu_platform_evidence import canonical, digest  # noqa: E402
from gpu_platform_evidence.observation import check  # noqa: E402

from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.nri_s1_secure_import_lifecycle import (  # noqa: E402
    SELF_SUBJECT_ACCESS_REVIEW,
    SELF_SUBJECT_REVIEW,
    ZERO,
    _delete_options,
    _delete_reply_kind,
    _get_optional,
    _is_digest,
    _safe_response,
    _target_snapshot,
    verify_transport_target,
)
from scripts.render_nri_s1_no_hostpath_smoke import (  # noqa: E402
    POD_NAME,
    load_target,
    marker,
    verify_directory,
)
from scripts.verify_nri_s1_node_import import _contains_expected  # noqa: E402

CONTRACT = "gpu-platform-nri-s1-no-hostpath-smoke-lifecycle/v1"
RECEIPT_CONTRACT = "gpu-platform-nri-s1-no-hostpath-smoke-lifecycle-receipt/v1"
STEP_CONTRACT = "gpu-platform-nri-s1-no-hostpath-smoke-step/v1"
JOURNAL_FILE = "no-hostpath-smoke-lifecycle.sqlite"


def _uuid(value, code):
    check(type(value) is str, code)
    try:
        parsed = UUID(value)
    except ValueError as error:
        raise ValueError(code) from error
    check(str(parsed) == value, code)
    return value


def _private_directory(path):
    path = Path(path)
    try:
        info = os.lstat(path)
    except OSError as error:
        raise ValueError("NoHostPathSmokeLifecyclePrivateDirectoryRequired") from error
    check(
        path.is_absolute()
        and ".." not in path.parts
        and stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) == 0o700,
        "NoHostPathSmokeLifecyclePrivateDirectoryRequired",
    )
    return path


def _load_plan(plan_directory, target, import_plan_directory, import_receipt_path):
    summary = verify_directory(
        plan_directory,
        target=target,
        import_plan_directory=import_plan_directory,
        import_receipt_path=import_receipt_path,
    )
    pod = summary.pop("pod")
    descriptor = {
        "kind": "Pod",
        "namespace": target["trial_namespace"],
        "name": POD_NAME,
        "request_sha256": summary["object"]["sha256"],
    }
    return pod, summary, descriptor


def _path(item):
    return (
        "/api/v1/namespaces/" + item["metadata"]["namespace"] + "/pods/" + item["metadata"]["name"]
    )


def _collection_path(item):
    return _path(item).rsplit("/", 1)[0]


def _safe_current(item, response, *, allow_deleting=False):
    safe = _safe_response(item, response, allow_deleting=allow_deleting)
    expected_spec = copy.deepcopy(item["spec"])
    current_spec = response.get("spec")
    check(type(current_spec) is dict, "NoHostPathSmokeCurrentPodChanged")
    # The API server omits explicit false values for these PodSpec booleans.
    # Treat omission as the Kubernetes false default, while still rejecting true.
    for field in ("hostIPC", "hostNetwork", "hostPID"):
        check(current_spec.get(field, False) is False, "NoHostPathSmokeCurrentPodChanged")
        expected_spec.pop(field, None)
    check(
        _contains_expected(
            response.get("metadata", {}).get("annotations"),
            item["metadata"]["annotations"],
        )
        and _contains_expected(
            response.get("metadata", {}).get("labels"), item["metadata"]["labels"]
        )
        and _contains_expected(current_spec, expected_spec),
        "NoHostPathSmokeCurrentPodChanged",
    )
    return safe


class NoHostPathSmokeJournal:
    """Immutable state for one exact Pod; unknown POST is never retried."""

    def __init__(
        self,
        directory,
        plan_directory,
        target,
        import_plan_directory,
        import_receipt_path,
        attempt_id,
        expected_subject,
        *,
        read_only=False,
    ):
        check(type(read_only) is bool, "NoHostPathSmokeLifecycleReadOnlyInvalid")
        _uuid(attempt_id, "NoHostPathSmokeLifecycleAttemptInvalid")
        check(
            type(expected_subject) is str
            and 0 < len(expected_subject) <= 256
            and expected_subject.strip() == expected_subject,
            "NoHostPathSmokeLifecycleSubjectInvalid",
        )
        self.pod, plan, self.descriptor = _load_plan(
            plan_directory,
            target,
            import_plan_directory,
            import_receipt_path,
        )
        self.target = copy.deepcopy(target)
        self.plan_directory = Path(plan_directory)
        self.import_plan_directory = Path(import_plan_directory)
        self.import_receipt_path = Path(import_receipt_path)
        self.read_only = read_only
        self.header = {
            "contract": CONTRACT,
            "attempt_id": attempt_id,
            "expected_subject": expected_subject,
            "target_digest": digest(target),
            "cluster_uid": target["cluster_uid"],
            "trial_namespace_uid": target["trial_namespace_uid"],
            "node_uid": target["node_uid"],
            "boot_id": target["boot_id"],
            "smoke_plan_receipt_sha256": plan["receipt_sha256"],
            "import_plan_sha256": plan["import_plan_sha256"],
            "import_receipt_sha256": plan["import_receipt_sha256"],
            "image_ref": plan["image_ref"],
            "image_id": plan["image_id"],
            "manifest_digest": plan["manifest_digest"],
            "object": self.descriptor,
        }
        self.directory = _private_directory(directory)
        path = self.directory / JOURNAL_FILE
        if not read_only:
            try:
                descriptor = os.open(
                    path,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                    0o600,
                )
            except FileExistsError:
                pass
            else:
                os.close(descriptor)
                parent = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
                try:
                    os.fsync(parent)
                finally:
                    os.close(parent)
        try:
            info = os.lstat(path)
        except OSError as error:
            raise ValueError("NoHostPathSmokeLifecyclePrivateJournalRequired") from error
        check(
            stat.S_ISREG(info.st_mode)
            and info.st_uid == os.geteuid()
            and info.st_nlink == 1
            and stat.S_IMODE(info.st_mode) == 0o600,
            "NoHostPathSmokeLifecyclePrivateJournalRequired",
        )
        database = path.as_uri() + "?mode=ro" if read_only else str(path)
        self.c = sqlite3.connect(database, timeout=5, isolation_level=None, uri=read_only)
        try:
            if read_only:
                self.c.execute("PRAGMA query_only=ON")
                self._validate()
                return
            self.c.execute("PRAGMA journal_mode=DELETE")
            self.c.execute("PRAGMA synchronous=EXTRA")
            self.c.execute("PRAGMA max_page_count=8192")
            self.c.executescript("""
                CREATE TABLE IF NOT EXISTS scope(id INTEGER PRIMARY KEY CHECK(id=1), body TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY, body TEXT NOT NULL,
                    previous_hash TEXT NOT NULL, event_hash TEXT NOT NULL);
                CREATE TRIGGER IF NOT EXISTS scope_update BEFORE UPDATE ON scope
                    BEGIN SELECT RAISE(ABORT,'immutable scope'); END;
                CREATE TRIGGER IF NOT EXISTS scope_delete BEFORE DELETE ON scope
                    BEGIN SELECT RAISE(ABORT,'retained scope'); END;
                CREATE TRIGGER IF NOT EXISTS event_update BEFORE UPDATE ON events
                    BEGIN SELECT RAISE(ABORT,'immutable event'); END;
                CREATE TRIGGER IF NOT EXISTS event_delete BEFORE DELETE ON events
                    BEGIN SELECT RAISE(ABORT,'retained event'); END;
            """)
            self.c.execute("BEGIN IMMEDIATE")
            try:
                expected = canonical(self.header).decode()
                rows = self.c.execute("SELECT body FROM scope").fetchall()
                check(not rows or rows == [(expected,)], "NoHostPathSmokeLifecycleScopeChanged")
                if not rows:
                    self.c.execute("INSERT INTO scope VALUES(1,?)", (expected,))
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

    def _append(self, event, previous):
        raw = canonical(event).decode()
        check(len(raw) <= 16384, "NoHostPathSmokeLifecycleEventTooLarge")
        head = digest({"previous_hash": previous, "body": event})
        count = self.c.execute("SELECT count(*) FROM events").fetchone()[0]
        self.c.execute(
            "INSERT INTO events(seq,body,previous_hash,event_hash) VALUES(?,?,?,?)",
            (count + 1, raw, previous, head),
        )
        return head

    def _validate(self):
        check(
            self.c.execute("SELECT body FROM scope").fetchall()
            == [(canonical(self.header).decode(),)],
            "NoHostPathSmokeLifecycleScopeChanged",
        )
        state: dict[str, Any] = {
            "create_intent": False,
            "response": None,
            "current": None,
            "terminal": None,
            "delete_intent": False,
            "delete_reply": None,
            "absence": None,
        }
        previous = ZERO
        rows = self.c.execute(
            "SELECT seq,body,previous_hash,event_hash FROM events ORDER BY seq"
        ).fetchall()
        for expected_seq, (seq, raw, before, event_hash) in enumerate(rows, 1):
            event = json.loads(raw)
            check(
                seq == expected_seq
                and raw == canonical(event).decode()
                and before == previous
                and event_hash == digest({"previous_hash": before, "body": event})
                and event.get("request_sha256") == self.descriptor["request_sha256"],
                "NoHostPathSmokeLifecycleJournalCorrupt",
            )
            phase = event.get("phase")
            if phase == "CreateIntent":
                check(
                    set(event) == {"phase", "request_sha256", "identity"}
                    and event["identity"] == self.descriptor
                    and not state["create_intent"],
                    "NoHostPathSmokeLifecycleJournalCorrupt",
                )
                state["create_intent"] = True
            elif phase == "CreateResponse":
                check(
                    set(event) == {"phase", "request_sha256", "response"}
                    and state["create_intent"]
                    and state["response"] is None
                    and event["response"]["kind"] == "Pod"
                    and event["response"]["namespace"] == self.descriptor["namespace"]
                    and event["response"]["name"] == self.descriptor["name"],
                    "NoHostPathSmokeLifecycleJournalCorrupt",
                )
                _uuid(event["response"].get("uid"), "NoHostPathSmokeLifecycleJournalCorrupt")
                state["response"] = event["response"]
            elif phase == "CreateCurrent":
                check(
                    set(event) == {"phase", "request_sha256", "uid", "target_snapshot_digest"}
                    and state["response"] is not None
                    and state["current"] is None
                    and event["uid"] == state["response"]["uid"]
                    and _is_digest(event["target_snapshot_digest"]),
                    "NoHostPathSmokeLifecycleJournalCorrupt",
                )
                state["current"] = {
                    "uid": event["uid"],
                    "target_snapshot_digest": event["target_snapshot_digest"],
                }
            elif phase == "TerminalObserved":
                required = {
                    "phase",
                    "request_sha256",
                    "uid",
                    "resource_version",
                    "pod_phase",
                    "exit_code",
                    "reason",
                    "restart_count",
                    "finished_at",
                    "runtime_image_id",
                    "log_sha256",
                    "marker_verified",
                    "accepted",
                    "target_snapshot_digest",
                }
                check(
                    set(event) == required
                    and state["current"] is not None
                    and state["terminal"] is None
                    and not state["delete_intent"]
                    and event["uid"] == state["current"]["uid"]
                    and event["pod_phase"] in {"Succeeded", "Failed"}
                    and type(event["exit_code"]) is int
                    and type(event["restart_count"]) is int
                    and event["restart_count"] >= 0
                    and type(event["reason"]) is str
                    and bool(event["reason"])
                    and type(event["finished_at"]) is str
                    and bool(event["finished_at"])
                    and type(event["resource_version"]) is str
                    and bool(event["resource_version"])
                    and type(event["runtime_image_id"]) is str
                    and event["runtime_image_id"]
                    in {
                        self.header["image_id"],
                        self.header["image_ref"].rsplit(":", 1)[0]
                        + "@"
                        + self.header["manifest_digest"],
                    }
                    and _is_digest(event["log_sha256"])
                    and type(event["marker_verified"]) is bool
                    and type(event["accepted"]) is bool
                    and event["accepted"]
                    == (
                        event["pod_phase"] == "Succeeded"
                        and event["exit_code"] == 0
                        and event["reason"] == "Completed"
                        and event["restart_count"] == 0
                        and event["marker_verified"] is True
                    )
                    and _is_digest(event["target_snapshot_digest"]),
                    "NoHostPathSmokeLifecycleJournalCorrupt",
                )
                state["terminal"] = event
            elif phase == "DeleteIntent":
                check(
                    set(event) == {"phase", "request_sha256", "uid", "delete_options_digest"}
                    and state["current"] is not None
                    and event["uid"] == state["current"]["uid"]
                    and event["delete_options_digest"] == digest(_delete_options(event["uid"]))
                    and not state["delete_intent"],
                    "NoHostPathSmokeLifecycleJournalCorrupt",
                )
                state["delete_intent"] = True
            elif phase == "DeleteReply":
                check(
                    set(event) == {"phase", "request_sha256", "uid", "status", "reply_kind"}
                    and state["delete_intent"]
                    and state["delete_reply"] is None
                    and event["uid"] == state["current"]["uid"]
                    and event["status"] in {200, 202}
                    and event["reply_kind"] in {"Status", "Object"},
                    "NoHostPathSmokeLifecycleJournalCorrupt",
                )
                state["delete_reply"] = event
            elif phase == "DeleteAbsence":
                check(
                    set(event)
                    == {
                        "phase",
                        "request_sha256",
                        "uid",
                        "target_snapshot_digest",
                        "api_snapshot_only",
                    }
                    and state["delete_intent"]
                    and state["absence"] is None
                    and event["uid"] == state["current"]["uid"]
                    and event["api_snapshot_only"] is True
                    and _is_digest(event["target_snapshot_digest"]),
                    "NoHostPathSmokeLifecycleJournalCorrupt",
                )
                state["absence"] = event
            else:
                raise ValueError("NoHostPathSmokeLifecycleJournalCorrupt")
            previous = event_hash
        return state, previous

    def _transaction(self, operation):
        check(not self.read_only, "NoHostPathSmokeLifecycleReadOnly")
        self.c.execute("BEGIN IMMEDIATE")
        try:
            result = operation()
            self.c.commit()
            return result
        except BaseException:
            self.c.rollback()
            raise

    def begin_create(self, expected_head):
        def operation():
            state, head = self._validate()
            check(head == expected_head, "NoHostPathSmokeLifecycleHeadChanged")
            if state["create_intent"]:
                return "AlreadyRecorded" if state["current"] else "UnknownCreateOutcome"
            self._append(
                {
                    "phase": "CreateIntent",
                    "request_sha256": self.descriptor["request_sha256"],
                    "identity": self.descriptor,
                },
                head,
            )
            return "IntentDurable"

        return self._transaction(operation)

    def record_create_response(self, response):
        safe = _safe_current(self.pod, response)

        def operation():
            state, head = self._validate()
            check(
                state["create_intent"] and state["response"] is None,
                "NoHostPathSmokeLifecycleCreateIntentRequired",
            )
            self._append(
                {
                    "phase": "CreateResponse",
                    "request_sha256": self.descriptor["request_sha256"],
                    "response": safe,
                },
                head,
            )
            return "ResponseDurable"

        return self._transaction(operation)

    def record_current(self, uid, target_digest, *, expected_head=None):
        def operation():
            state, head = self._validate()
            if expected_head is not None:
                check(head == expected_head, "NoHostPathSmokeLifecycleHeadChanged")
            check(
                state["response"] is not None
                and state["response"]["uid"] == uid
                and state["current"] is None
                and _is_digest(target_digest),
                "NoHostPathSmokeLifecycleCreateResponseRequired",
            )
            self._append(
                {
                    "phase": "CreateCurrent",
                    "request_sha256": self.descriptor["request_sha256"],
                    "uid": uid,
                    "target_snapshot_digest": target_digest,
                },
                head,
            )
            return "CurrentDurable"

        return self._transaction(operation)

    def record_terminal(self, event, expected_head):
        def operation():
            state, head = self._validate()
            check(head == expected_head, "NoHostPathSmokeLifecycleHeadChanged")
            check(
                state["current"] is not None
                and event["uid"] == state["current"]["uid"]
                and state["terminal"] is None
                and not state["delete_intent"],
                "NoHostPathSmokeLifecycleTerminalStateInvalid",
            )
            self._append(
                {
                    "phase": "TerminalObserved",
                    "request_sha256": self.descriptor["request_sha256"],
                    **event,
                },
                head,
            )
            return "TerminalDurable"

        return self._transaction(operation)

    def begin_delete(self, expected_head):
        def operation():
            state, head = self._validate()
            check(head == expected_head, "NoHostPathSmokeLifecycleHeadChanged")
            check(
                state["current"] is not None and state["absence"] is None,
                "NoHostPathSmokeLifecycleNothingToDelete",
            )
            if state["delete_intent"]:
                return "RetrySameUIDAllowed"
            uid = state["current"]["uid"]
            self._append(
                {
                    "phase": "DeleteIntent",
                    "request_sha256": self.descriptor["request_sha256"],
                    "uid": uid,
                    "delete_options_digest": digest(_delete_options(uid)),
                },
                head,
            )
            return "IntentDurable"

        return self._transaction(operation)

    def record_delete_reply(self, uid, status, reply_kind):
        def operation():
            state, head = self._validate()
            check(
                state["delete_intent"]
                and state["delete_reply"] is None
                and state["current"]["uid"] == uid
                and status in {200, 202}
                and reply_kind in {"Status", "Object"},
                "NoHostPathSmokeLifecycleDeleteIntentRequired",
            )
            self._append(
                {
                    "phase": "DeleteReply",
                    "request_sha256": self.descriptor["request_sha256"],
                    "uid": uid,
                    "status": status,
                    "reply_kind": reply_kind,
                },
                head,
            )
            return "ReplyDurable"

        return self._transaction(operation)

    def record_absence(self, uid, target_digest, *, expected_head=None):
        def operation():
            state, head = self._validate()
            if expected_head is not None:
                check(head == expected_head, "NoHostPathSmokeLifecycleHeadChanged")
            check(
                state["delete_intent"]
                and state["absence"] is None
                and state["current"]["uid"] == uid
                and _is_digest(target_digest),
                "NoHostPathSmokeLifecycleDeleteIntentRequired",
            )
            self._append(
                {
                    "phase": "DeleteAbsence",
                    "request_sha256": self.descriptor["request_sha256"],
                    "uid": uid,
                    "target_snapshot_digest": target_digest,
                    "api_snapshot_only": True,
                },
                head,
            )
            return "AbsenceDurable"

        return self._transaction(operation)

    def snapshot(self):
        state, head = self._validate()
        terminal = state["terminal"]
        terminal_evidence = (
            None
            if terminal is None
            else {
                key: terminal[key]
                for key in (
                    "uid",
                    "resource_version",
                    "pod_phase",
                    "exit_code",
                    "reason",
                    "restart_count",
                    "finished_at",
                    "runtime_image_id",
                    "log_sha256",
                    "marker_verified",
                    "accepted",
                    "target_snapshot_digest",
                )
            }
        )
        return {
            "contract": CONTRACT,
            "attempt_id": self.header["attempt_id"],
            "event_head": head,
            "uid": state["current"]["uid"] if state["current"] else None,
            "unknown_create_outcome": state["create_intent"] and state["response"] is None,
            "unconfirmed_create_current": state["response"] is not None
            and state["current"] is None,
            "terminal_observed": terminal is not None,
            "smoke_accepted": terminal is not None and terminal["accepted"] is True,
            "terminal_evidence": terminal_evidence,
            "delete_intent_durable": state["delete_intent"],
            "unknown_delete_outcome": state["delete_intent"] and state["absence"] is None,
            "api_object_absent": state["absence"] is not None,
            "node_image_removed": False,
            "physical_or_gpu_release_verified": False,
            "accounting_or_credit_authority": False,
        }

    def write_receipt(self, path):
        snapshot = self.snapshot()
        check(
            snapshot["api_object_absent"] is True
            and snapshot["unknown_create_outcome"] is False
            and snapshot["unconfirmed_create_current"] is False
            and snapshot["unknown_delete_outcome"] is False,
            "NoHostPathSmokeLifecycleCleanupIncomplete",
        )
        receipt = {"contract": RECEIPT_CONTRACT, "header": self.header, "snapshot": snapshot}
        path = Path(path)
        check(
            path.is_absolute() and path.parent == self.directory,
            "NoHostPathSmokeLifecycleReceiptPathInvalid",
        )
        raw = canonical(receipt) + b"\n"
        try:
            descriptor = os.open(
                path,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                0o600,
            )
        except OSError as error:
            raise ValueError("NoHostPathSmokeLifecycleReceiptWriteFailed") from error
        try:
            offset = 0
            while offset < len(raw):
                written = os.write(descriptor, raw[offset:])
                check(written > 0, "NoHostPathSmokeLifecycleReceiptWriteFailed")
                offset += written
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        parent = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        try:
            os.fsync(parent)
        finally:
            os.close(parent)
        return {**receipt, "receipt_sha256": digest(receipt)}

    def verify_receipt(self, path):
        try:
            receipt = json.loads(read_private(path, maximum=65536))
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise ValueError("NoHostPathSmokeLifecycleReceiptInvalid") from error
        snapshot = self.snapshot()
        check(
            type(receipt) is dict
            and set(receipt) == {"contract", "header", "snapshot"}
            and receipt.get("contract") == RECEIPT_CONTRACT
            and receipt.get("header") == self.header
            and receipt.get("snapshot") == snapshot
            and snapshot["api_object_absent"] is True
            and snapshot["unknown_create_outcome"] is False
            and snapshot["unconfirmed_create_current"] is False
            and snapshot["unknown_delete_outcome"] is False,
            "NoHostPathSmokeLifecycleReceiptInvalid",
        )
        return {**receipt, "receipt_sha256": digest(receipt)}


def _plan_current(journal):
    pod, plan, descriptor = _load_plan(
        journal.plan_directory,
        journal.target,
        journal.import_plan_directory,
        journal.import_receipt_path,
    )
    check(
        pod == journal.pod
        and descriptor == journal.descriptor
        and plan["receipt_sha256"] == journal.header["smoke_plan_receipt_sha256"],
        "NoHostPathSmokeLifecyclePlanChanged",
    )


def _subject_access(api, expected_subject, namespace, *, verb, subresource=None):
    who = api.request(
        "POST",
        SELF_SUBJECT_REVIEW,
        {"apiVersion": "authentication.k8s.io/v1", "kind": "SelfSubjectReview"},
    )
    check(
        who.get("apiVersion") == "authentication.k8s.io/v1"
        and who.get("kind") == "SelfSubjectReview"
        and who.get("status", {}).get("userInfo", {}).get("username") == expected_subject,
        "NoHostPathSmokeLifecycleSubjectChanged",
    )
    attributes = {
        "group": "",
        "resource": "pods",
        "verb": verb,
        "namespace": namespace,
    }
    if subresource is not None:
        attributes["subresource"] = subresource
    review = api.request(
        "POST",
        SELF_SUBJECT_ACCESS_REVIEW,
        {
            "apiVersion": "authorization.k8s.io/v1",
            "kind": "SelfSubjectAccessReview",
            "spec": {"resourceAttributes": attributes},
        },
    )
    returned = review.get("spec", {}).get("resourceAttributes")
    if type(returned) is dict:
        returned = dict(returned)
        returned.setdefault("group", "")
    check(
        review.get("apiVersion") == "authorization.k8s.io/v1"
        and review.get("kind") == "SelfSubjectAccessReview"
        and returned == attributes
        and review.get("status", {}).get("allowed") is True
        and review.get("status", {}).get("denied") is not True
        and not review.get("status", {}).get("evaluationError"),
        "NoHostPathSmokeLifecycleAccessDenied",
    )


def create_smoke(api, journal, *, expected_subject, expected_head):
    _plan_current(journal)
    state, _ = journal._validate()
    check(not state["create_intent"], "NoHostPathSmokeLifecycleCreateAlreadyStarted")
    before, before_digest = _target_snapshot(api, journal.target)
    check(_get_optional(api, journal.pod) is None, "NoHostPathSmokeLifecycleNameConflict")
    _subject_access(api, expected_subject, journal.target["trial_namespace"], verb="create")
    check(
        journal.begin_create(expected_head) == "IntentDurable",
        "NoHostPathSmokeLifecycleCreateIntentNotNew",
    )
    response = api.request("POST", _collection_path(journal.pod), journal.pod)
    check(
        journal.record_create_response(response) == "ResponseDurable",
        "NoHostPathSmokeLifecycleCreateResponseNotNew",
    )
    current = api.request("GET", _path(journal.pod))
    safe = _safe_current(journal.pod, current)
    response_safe = _safe_current(journal.pod, response)
    check(safe["uid"] == response_safe["uid"], "NoHostPathSmokeLifecycleCreateCurrentChanged")
    after, after_digest = _target_snapshot(api, journal.target)
    check(
        before == after and before_digest == after_digest, "NoHostPathSmokeLifecycleTargetChanged"
    )
    check(
        journal.record_current(safe["uid"], after_digest) == "CurrentDurable",
        "NoHostPathSmokeLifecycleCreateCurrentNotNew",
    )
    return {
        "uid": safe["uid"],
        "event_head": journal.snapshot()["event_head"],
        "cluster_object_current": True,
        "no_host_path_smoke_verified": False,
        "accounting_or_credit_authority": False,
    }


def reconcile_create(api, journal, *, expected_subject, expected_head):
    _plan_current(journal)
    state, _ = journal._validate()
    check(
        state["response"] is not None
        and state["current"] is None
        and not (state["create_intent"] and state["response"] is None),
        "NoHostPathSmokeLifecycleNoCreateResponseToReconcile",
    )
    before, before_digest = _target_snapshot(api, journal.target)
    _subject_access(api, expected_subject, journal.target["trial_namespace"], verb="get")
    current = api.request("GET", _path(journal.pod))
    safe = _safe_current(journal.pod, current)
    check(safe["uid"] == state["response"]["uid"], "NoHostPathSmokeLifecycleUIDChanged")
    after, after_digest = _target_snapshot(api, journal.target)
    check(
        before == after and before_digest == after_digest, "NoHostPathSmokeLifecycleTargetChanged"
    )
    check(
        journal.record_current(safe["uid"], after_digest, expected_head=expected_head)
        == "CurrentDurable",
        "NoHostPathSmokeLifecycleCreateCurrentNotNew",
    )
    return {"uid": safe["uid"], "current_get_reconciled": True}


def _runtime_image_ids(journal):
    image_ref = journal.header["image_ref"]
    repository = image_ref.rsplit(":", 1)[0]
    return {
        journal.header["image_id"],
        repository + "@" + journal.header["manifest_digest"],
    }


def _runtime_image_names(journal):
    """Accept only the Docker canonical spelling of the pinned familiar name."""
    image_ref = journal.header["image_ref"]
    repository = image_ref.rsplit(":", 1)[0]
    first_component = repository.split("/", 1)[0]
    names = {image_ref}
    if "/" not in repository:
        names.add("docker.io/library/" + image_ref)
    elif (
        "." not in first_component and ":" not in first_component and first_component != "localhost"
    ):
        names.add("docker.io/" + image_ref)
    return names


def observe_smoke(api, journal, *, expected_subject, expected_head):
    _plan_current(journal)
    state, head = journal._validate()
    check(
        head == expected_head
        and state["current"] is not None
        and state["terminal"] is None
        and not state["delete_intent"],
        "NoHostPathSmokeLifecycleObserveStateInvalid",
    )
    before, before_digest = _target_snapshot(api, journal.target)
    _subject_access(api, expected_subject, journal.target["trial_namespace"], verb="get")
    pod = api.request("GET", _path(journal.pod))
    safe = _safe_current(journal.pod, pod)
    check(safe["uid"] == state["current"]["uid"], "NoHostPathSmokeLifecycleUIDChanged")
    phase = pod.get("status", {}).get("phase")
    if phase not in {"Succeeded", "Failed"}:
        after, after_digest = _target_snapshot(api, journal.target)
        check(
            before == after and before_digest == after_digest,
            "NoHostPathSmokeLifecycleTargetChanged",
        )
        return {
            "terminal_observed": False,
            "pod_phase": phase,
            "event_head": expected_head,
            "cluster_mutation_performed": False,
        }
    statuses = pod.get("status", {}).get("containerStatuses", [])
    check(
        type(statuses) is list and len(statuses) == 1 and statuses[0].get("name") == "smoke",
        "NoHostPathSmokeLifecycleTerminalInvalid",
    )
    current = statuses[0]
    terminated = current.get("state", {}).get("terminated", {})
    runtime_image_id = current.get("imageID")
    resource_version = pod.get("metadata", {}).get("resourceVersion")
    check(
        current.get("image") in _runtime_image_names(journal)
        and runtime_image_id in _runtime_image_ids(journal)
        and type(resource_version) is str
        and resource_version
        and type(terminated.get("exitCode")) is int
        and type(terminated.get("reason")) is str
        and type(terminated.get("finishedAt")) is str
        and type(current.get("restartCount")) is int
        and current["restartCount"] >= 0,
        "NoHostPathSmokeLifecycleTerminalInvalid",
    )
    _subject_access(
        api,
        expected_subject,
        journal.target["trial_namespace"],
        verb="get",
        subresource="log",
    )
    try:
        logs = api.logs_scoped(journal.target["trial_namespace"], POD_NAME, "smoke")
    except (AttributeError, ProtocolError):
        raise ValueError("NoHostPathSmokeLifecycleLogReadFailed") from None
    check(
        type(logs) is str and len(logs.encode("utf-8")) <= 65536,
        "NoHostPathSmokeLifecycleLogInvalid",
    )
    expected_marker = marker(
        {"image_ref": journal.header["image_ref"], "image_id": journal.header["image_id"]}
    )
    lines = [line for line in logs.splitlines() if line]
    marker_verified = bool(
        lines and lines[-1] == expected_marker and lines.count(expected_marker) == 1
    )
    accepted = (
        phase == "Succeeded"
        and terminated["exitCode"] == 0
        and terminated["reason"] == "Completed"
        and current["restartCount"] == 0
        and marker_verified
    )
    after, after_digest = _target_snapshot(api, journal.target)
    check(
        before == after and before_digest == after_digest, "NoHostPathSmokeLifecycleTargetChanged"
    )
    event = {
        "uid": safe["uid"],
        "resource_version": resource_version,
        "pod_phase": phase,
        "exit_code": terminated["exitCode"],
        "reason": terminated["reason"],
        "restart_count": current["restartCount"],
        "finished_at": terminated["finishedAt"],
        "runtime_image_id": runtime_image_id,
        "log_sha256": hashlib.sha256(logs.encode()).hexdigest(),
        "marker_verified": marker_verified,
        "accepted": accepted,
        "target_snapshot_digest": after_digest,
    }
    check(
        journal.record_terminal(event, expected_head) == "TerminalDurable",
        "NoHostPathSmokeLifecycleTerminalNotNew",
    )
    return {
        "terminal_observed": True,
        "smoke_accepted": accepted,
        "uid": safe["uid"],
        "runtime_image_id": runtime_image_id,
        "event_head": journal.snapshot()["event_head"],
        "cluster_mutation_performed": False,
        "physical_or_gpu_release_verified": False,
        "accounting_or_credit_authority": False,
    }


def delete_smoke(api, journal, *, expected_subject, expected_head):
    _plan_current(journal)
    state, head = journal._validate()
    check(
        head == expected_head
        and not (state["create_intent"] and state["response"] is None)
        and state["current"] is not None
        and state["absence"] is None,
        "NoHostPathSmokeLifecycleUnknownOrMissingCreate",
    )
    uid = state["current"]["uid"]
    before, before_digest = _target_snapshot(api, journal.target)
    current = _get_optional(api, journal.pod)
    if current is None:
        check(state["delete_intent"], "NoHostPathSmokeLifecycleMissingBeforeDeleteIntent")
        check(
            journal.record_absence(uid, before_digest, expected_head=expected_head)
            == "AbsenceDurable",
            "NoHostPathSmokeLifecycleAbsenceNotNew",
        )
        return {
            "uid": uid,
            "api_object_absent": True,
            "reconciled_after_response_loss": True,
            "node_image_removed": False,
            "physical_or_gpu_release_verified": False,
        }
    safe = _safe_current(journal.pod, current, allow_deleting=state["delete_intent"])
    check(safe["uid"] == uid, "NoHostPathSmokeLifecycleReplacementProtected")
    if state["delete_intent"] and current["metadata"].get("deletionTimestamp") is not None:
        after, after_digest = _target_snapshot(api, journal.target)
        check(
            before == after and before_digest == after_digest,
            "NoHostPathSmokeLifecycleTargetChanged",
        )
        return {
            "uid": uid,
            "api_object_absent": False,
            "deletion_in_progress": True,
            "delete_reissued": False,
            "physical_or_gpu_release_verified": False,
        }
    if state["delete_reply"] is not None:
        after, after_digest = _target_snapshot(api, journal.target)
        check(
            before == after and before_digest == after_digest,
            "NoHostPathSmokeLifecycleTargetChanged",
        )
        return {
            "uid": uid,
            "api_object_absent": False,
            "delete_reply_durable": True,
            "delete_reissued": False,
            "physical_or_gpu_release_verified": False,
        }
    _subject_access(api, expected_subject, journal.target["trial_namespace"], verb="delete")
    check(
        journal.begin_delete(expected_head) in {"IntentDurable", "RetrySameUIDAllowed"},
        "NoHostPathSmokeLifecycleDeleteIntentInvalid",
    )
    status, body = api.delete_with_status(_path(journal.pod), _delete_options(uid))
    reply_kind = _delete_reply_kind(journal.pod, uid, body)
    check(
        journal.record_delete_reply(uid, status, reply_kind) == "ReplyDurable",
        "NoHostPathSmokeLifecycleDeleteReplyNotNew",
    )
    observed = _get_optional(api, journal.pod)
    after, after_digest = _target_snapshot(api, journal.target)
    check(
        before == after and before_digest == after_digest, "NoHostPathSmokeLifecycleTargetChanged"
    )
    if observed is None:
        check(
            journal.record_absence(uid, after_digest) == "AbsenceDurable",
            "NoHostPathSmokeLifecycleAbsenceNotNew",
        )
        absent = True
    else:
        observed_safe = _safe_current(journal.pod, observed, allow_deleting=True)
        check(observed_safe["uid"] == uid, "NoHostPathSmokeLifecycleReplacementProtected")
        absent = False
    return {
        "uid": uid,
        "api_object_absent": absent,
        "reconciled_after_response_loss": False,
        "node_image_removed": False,
        "physical_or_gpu_release_verified": False,
    }


def run_step(
    journal_directory,
    plan_directory,
    target,
    import_plan_directory,
    import_receipt_path,
    attempt_id,
    expected_subject,
    *,
    ca_file,
    token_file,
    expected_event_head,
    action,
    transport_factory=PilotKubernetesHTTPS,
):
    check(
        action in {"Create", "Reconcile", "Observe", "Delete"},
        "NoHostPathSmokeLifecycleActionInvalid",
    )
    check(_is_digest(expected_event_head), "NoHostPathSmokeLifecycleExpectedHeadInvalid")
    directory = _private_directory(journal_directory)
    try:
        os.lstat(directory / JOURNAL_FILE)
    except FileNotFoundError:
        raise ValueError("NoHostPathSmokeLifecycleInitializationRequired") from None
    journal = NoHostPathSmokeJournal(
        directory,
        plan_directory,
        target,
        import_plan_directory,
        import_receipt_path,
        attempt_id,
        expected_subject,
    )
    try:
        before = journal.snapshot()
        check(before["event_head"] == expected_event_head, "NoHostPathSmokeLifecycleHeadChanged")
        api = transport_factory(PilotTLSConfig(target, ca_file=ca_file, token_file=token_file))
        transport = verify_transport_target(api, target)
        functions = {
            "Create": create_smoke,
            "Reconcile": reconcile_create,
            "Observe": observe_smoke,
            "Delete": delete_smoke,
        }
        result = functions[action](
            api,
            journal,
            expected_subject=expected_subject,
            expected_head=expected_event_head,
        )
        after = journal.snapshot()
        actual_create = action == "Create"
        actual_delete = (
            action == "Delete"
            and result.get("reconciled_after_response_loss") is False
            and result.get("delete_reissued") is not False
        )
        return {
            "contract": STEP_CONTRACT,
            "action": action,
            "attempt_id": attempt_id,
            "event_head_before": before["event_head"],
            "event_head_after": after["event_head"],
            "transport": transport,
            "result": result,
            "actual_create_issued": actual_create,
            "actual_delete_issued": actual_delete,
            "node_image_mutation_performed": False,
            "physical_or_gpu_release_verified": False,
            "accounting_or_credit_authority": False,
        }
    finally:
        journal.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--journal-directory", required=True)
    parser.add_argument("--plan-directory", required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--import-plan-directory", required=True)
    parser.add_argument("--import-receipt", required=True)
    parser.add_argument("--attempt-id", required=True)
    parser.add_argument("--expected-subject", required=True)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--initialize", action="store_true")
    actions.add_argument("--status", action="store_true")
    actions.add_argument("--execute-create", action="store_true")
    actions.add_argument("--reconcile-create", action="store_true")
    actions.add_argument("--observe", action="store_true")
    actions.add_argument("--execute-delete", action="store_true")
    actions.add_argument("--write-receipt")
    parser.add_argument("--ca-file")
    parser.add_argument("--token-file")
    parser.add_argument("--expected-event-head")
    args = parser.parse_args(argv)
    target = load_target(args.target)
    execution = any((args.execute_create, args.reconcile_create, args.observe, args.execute_delete))
    if execution:
        if not args.ca_file or not args.token_file or not args.expected_event_head:
            parser.error("execution requires --ca-file, --token-file and --expected-event-head")
        action = (
            "Create"
            if args.execute_create
            else "Reconcile"
            if args.reconcile_create
            else "Observe"
            if args.observe
            else "Delete"
        )
        result = run_step(
            args.journal_directory,
            args.plan_directory,
            target,
            args.import_plan_directory,
            args.import_receipt,
            args.attempt_id,
            args.expected_subject,
            ca_file=args.ca_file,
            token_file=args.token_file,
            expected_event_head=args.expected_event_head,
            action=action,
        )
    else:
        journal = NoHostPathSmokeJournal(
            args.journal_directory,
            args.plan_directory,
            target,
            args.import_plan_directory,
            args.import_receipt,
            args.attempt_id,
            args.expected_subject,
            read_only=args.status,
        )
        try:
            if args.initialize:
                result = {
                    **journal.snapshot(),
                    "initialized": True,
                    "cluster_mutation_performed": False,
                }
            elif args.status:
                result = journal.snapshot()
            else:
                try:
                    os.lstat(args.write_receipt)
                except FileNotFoundError:
                    result = journal.write_receipt(args.write_receipt)
                else:
                    result = journal.verify_receipt(args.write_receipt)
        finally:
            journal.close()
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
