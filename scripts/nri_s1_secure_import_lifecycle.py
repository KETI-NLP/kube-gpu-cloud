"""Durable create/cleanup lifecycle for an approved secure import plan.

This boundary never grants approval, import success, physical release, GPU
release, accounting, or Credit authority.  Callers must supply a currently
verified transport and an explicitly approved attempt.
"""

import argparse
import copy
import json
import os
import sqlite3
import stat
import sys
from pathlib import Path
from uuid import UUID

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_agent.kubernetes_http import KubernetesError  # noqa: E402
from gpu_platform_agent.nri_s1_pilot_transport import (  # noqa: E402
    PilotKubernetesHTTPS,
    PilotTLSConfig,
)
from gpu_platform_evidence import canonical, digest  # noqa: E402
from gpu_platform_evidence.observation import check  # noqa: E402

from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.render_nri_s1_secure_import import (  # noqa: E402, I001
    CONTRACT as PLAN_CONTRACT,
)
from scripts.render_nri_s1_secure_import import (
    load_target,
    validate_plan,
    verify_directory,
)

CONTRACT = "gpu-platform-nri-s1-secure-import-lifecycle/v1"
RECEIPT_CONTRACT = "gpu-platform-nri-s1-secure-import-lifecycle-receipt/v1"
STEP_CONTRACT = "gpu-platform-nri-s1-secure-import-step/v1"
ZERO = "0" * 64
FILES = ("01-ca.json", "02-secret.json", "03-network-policy.json", "04-pod.json")
KINDS = ("ConfigMap", "Secret", "NetworkPolicy", "Pod")
NAMES = (
    "nri-image-import-ca-v0209",
    "nri-image-import-auth-v0209",
    "nri-image-import-egress-v0209",
    "nri-image-import-v0209",
)
SELF_SUBJECT_REVIEW = "/apis/authentication.k8s.io/v1/selfsubjectreviews"
SELF_SUBJECT_ACCESS_REVIEW = "/apis/authorization.k8s.io/v1/selfsubjectaccessreviews"


def _uuid(value, code):
    check(type(value) is str, code)
    try:
        parsed = UUID(value)
    except ValueError as error:
        raise ValueError(code) from error
    check(str(parsed) == value.lower(), code)
    return value


def _private_directory(path):
    path = Path(path)
    info = os.lstat(path)
    check(
        path.is_absolute()
        and ".." not in path.parts
        and stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) == 0o700,
        "SecureImportLifecyclePrivateDirectoryRequired",
    )
    return path


def _identity(item):
    metadata = item["metadata"]
    return item["kind"], metadata["namespace"], metadata["name"]


def _path(item):
    kind, namespace, name = _identity(item)
    prefixes = {
        "ConfigMap": ("/api/v1", "configmaps"),
        "Secret": ("/api/v1", "secrets"),
        "NetworkPolicy": ("/apis/networking.k8s.io/v1", "networkpolicies"),
        "Pod": ("/api/v1", "pods"),
    }
    prefix, plural = prefixes[kind]
    return f"{prefix}/namespaces/{namespace}/{plural}/{name}"


def _collection_path(item):
    return _path(item).rsplit("/", 1)[0]


def _load_plan(directory, target, *, current, now=None):
    check(type(current) is bool, "SecureImportLifecyclePlanInvalid")
    summary = verify_directory(
        directory,
        now=now,
        require_current=current,
    )
    directory = Path(directory)
    plan = [json.loads(read_private(directory / name, maximum=1024 * 1024)) for name in FILES]
    validate_plan(plan, target=target, now=now if current else None)
    receipt = json.loads(read_private(directory / "receipt.json", maximum=65536))
    check(
        receipt.get("contract") == PLAN_CONTRACT
        and receipt.get("plan_sha256") == summary["plan_sha256"]
        and receipt.get("cluster_uid") == target["cluster_uid"]
        and receipt.get("namespace_uid") == target["system_namespace_uid"]
        and receipt.get("node_uid") == target["node_uid"]
        and receipt.get("boot_id") == target["boot_id"]
        and receipt.get("target_ca_sha256") == target["ca_sha256"],
        "SecureImportLifecyclePlanInvalid",
    )
    descriptors = []
    for index, (entry, item) in enumerate(zip(receipt["objects"], plan, strict=True)):
        check(
            entry["file"] == FILES[index]
            and entry["kind"] == KINDS[index]
            and entry["name"] == NAMES[index]
            and entry["namespace"] == target["system_namespace"],
            "SecureImportLifecyclePlanInvalid",
        )
        descriptors.append(
            {
                "index": index,
                "kind": item["kind"],
                "namespace": item["metadata"]["namespace"],
                "name": item["metadata"]["name"],
                "request_sha256": entry["sha256"],
            }
        )
    return plan, receipt, descriptors


def _safe_response(item, response, *, allow_deleting=False):
    check(type(allow_deleting) is bool, "SecureImportLifecycleCreateResponseInvalid")
    check(type(response) is dict, "SecureImportLifecycleCreateResponseInvalid")
    metadata = response.get("metadata")
    deletion_timestamp = metadata.get("deletionTimestamp") if type(metadata) is dict else None
    check(
        response.get("apiVersion") == item["apiVersion"]
        and response.get("kind") == item["kind"]
        and type(metadata) is dict
        and metadata.get("name") == item["metadata"]["name"]
        and metadata.get("namespace") == item["metadata"]["namespace"]
        and (
            deletion_timestamp is None
            or (allow_deleting and type(deletion_timestamp) is str and deletion_timestamp)
        )
        and type(metadata.get("resourceVersion")) is str
        and 0 < len(metadata["resourceVersion"]) <= 64,
        "SecureImportLifecycleCreateResponseInvalid",
    )
    uid = _uuid(metadata.get("uid"), "SecureImportLifecycleCreateResponseInvalid")
    return {
        "apiVersion": response["apiVersion"],
        "kind": response["kind"],
        "namespace": metadata["namespace"],
        "name": metadata["name"],
        "uid": uid,
        "resourceVersion": metadata["resourceVersion"],
    }


class SecureImportLifecycleJournal:
    """Immutable hash-chain for one exact plan; never retries an unknown POST."""

    def __init__(
        self,
        directory,
        plan_directory,
        target,
        attempt_id,
        expected_subject,
        *,
        read_only=False,
    ):
        check(type(read_only) is bool, "SecureImportLifecycleReadOnlyInvalid")
        _uuid(attempt_id, "SecureImportLifecycleAttemptInvalid")
        check(
            type(expected_subject) is str
            and 0 < len(expected_subject) <= 256
            and expected_subject.strip() == expected_subject,
            "SecureImportLifecycleSubjectInvalid",
        )
        self.plan, receipt, self.descriptors = _load_plan(
            plan_directory,
            target,
            current=False,
        )
        self.target = copy.deepcopy(target)
        self.plan_directory = Path(plan_directory)
        self.read_only = read_only
        self.header = {
            "contract": CONTRACT,
            "attempt_id": attempt_id,
            "expected_subject": expected_subject,
            "plan_sha256": receipt["plan_sha256"],
            "cluster_uid": target["cluster_uid"],
            "system_namespace_uid": target["system_namespace_uid"],
            "trial_namespace_uid": target["trial_namespace_uid"],
            "node_uid": target["node_uid"],
            "boot_id": target["boot_id"],
            "target_ca_sha256": target["ca_sha256"],
            "target_digest": digest(target),
            "objects": self.descriptors,
        }
        self.directory = _private_directory(directory)
        path = self.directory / "secure-import-lifecycle.sqlite"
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
        info = os.lstat(path)
        check(
            stat.S_ISREG(info.st_mode)
            and info.st_uid == os.geteuid()
            and info.st_nlink == 1
            and stat.S_IMODE(info.st_mode) == 0o600,
            "SecureImportLifecyclePrivateJournalRequired",
        )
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
                    BEGIN SELECT RAISE(ABORT,'immutable event'); END;
                CREATE TRIGGER IF NOT EXISTS event_delete BEFORE DELETE ON events
                    BEGIN SELECT RAISE(ABORT,'retained event'); END;
            """)
            self.c.execute("BEGIN IMMEDIATE")
            try:
                old = self.c.execute("SELECT body FROM scope").fetchall()
                expected = canonical(self.header).decode()
                check(not old or old == [(expected,)], "SecureImportLifecycleScopeChanged")
                if not old:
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
        check(len(raw) <= 16384, "SecureImportLifecycleEventTooLarge")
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
            "SecureImportLifecycleScopeChanged",
        )
        states = [
            {
                "create_intent": False,
                "response": None,
                "current": None,
                "delete_intent": False,
                "delete_reply": None,
                "absence": None,
            }
            for _ in self.descriptors
        ]
        previous = ZERO
        rows = self.c.execute(
            "SELECT seq,body,previous_hash,event_hash FROM events ORDER BY seq"
        ).fetchall()
        for expected_seq, (seq, raw, before, event_hash) in enumerate(rows, 1):
            event = json.loads(raw)
            index = event.get("index")
            check(
                seq == expected_seq
                and raw == canonical(event).decode()
                and before == previous
                and event_hash == digest({"previous_hash": before, "body": event})
                and type(index) is int
                and 0 <= index < len(states)
                and event.get("request_sha256") == self.descriptors[index]["request_sha256"],
                "SecureImportLifecycleJournalCorrupt",
            )
            state = states[index]
            phase = event.get("phase")
            if phase == "CreateIntent":
                check(
                    set(event) == {"phase", "index", "request_sha256", "identity"}
                    and event["identity"] == self.descriptors[index]
                    and not state["create_intent"]
                    and not any(value["delete_intent"] for value in states)
                    and index == sum(value["current"] is not None for value in states)
                    and all(value["current"] is not None for value in states[:index]),
                    "SecureImportLifecycleJournalCorrupt",
                )
                state["create_intent"] = True
            elif phase == "CreateResponse":
                check(
                    set(event) == {"phase", "index", "request_sha256", "response"}
                    and state["create_intent"]
                    and state["response"] is None
                    and event["response"]["kind"] == self.descriptors[index]["kind"]
                    and event["response"]["namespace"] == self.descriptors[index]["namespace"]
                    and event["response"]["name"] == self.descriptors[index]["name"],
                    "SecureImportLifecycleJournalCorrupt",
                )
                _uuid(event["response"].get("uid"), "SecureImportLifecycleJournalCorrupt")
                state["response"] = event["response"]
            elif phase == "CreateCurrent":
                check(
                    set(event)
                    == {"phase", "index", "request_sha256", "uid", "target_snapshot_digest"}
                    and state["response"] is not None
                    and state["current"] is None
                    and event["uid"] == state["response"]["uid"]
                    and _is_digest(event["target_snapshot_digest"]),
                    "SecureImportLifecycleJournalCorrupt",
                )
                state["current"] = {
                    "uid": event["uid"],
                    "target_snapshot_digest": event["target_snapshot_digest"],
                }
            elif phase == "DeleteIntent":
                remaining = [
                    position
                    for position, value in enumerate(states)
                    if value["current"] is not None and value["absence"] is None
                ]
                check(
                    set(event)
                    == {"phase", "index", "request_sha256", "uid", "delete_options_digest"}
                    and all(
                        not value["create_intent"] or value["current"] is not None
                        for value in states
                    )
                    and remaining
                    and index == max(remaining)
                    and state["current"] is not None
                    and event["uid"] == state["current"]["uid"]
                    and event["delete_options_digest"] == digest(_delete_options(event["uid"]))
                    and not state["delete_intent"],
                    "SecureImportLifecycleJournalCorrupt",
                )
                state["delete_intent"] = True
            elif phase == "DeleteReply":
                check(
                    set(event)
                    == {"phase", "index", "request_sha256", "uid", "status", "reply_kind"}
                    and state["delete_intent"]
                    and state["delete_reply"] is None
                    and state["current"] is not None
                    and event["uid"] == state["current"]["uid"]
                    and event["status"] in {200, 202}
                    and event["reply_kind"] in {"Status", "Object"},
                    "SecureImportLifecycleJournalCorrupt",
                )
                state["delete_reply"] = {
                    "status": event["status"],
                    "reply_kind": event["reply_kind"],
                }
            elif phase == "DeleteAbsence":
                check(
                    set(event)
                    == {
                        "phase",
                        "index",
                        "request_sha256",
                        "uid",
                        "target_snapshot_digest",
                        "api_snapshot_only",
                    }
                    and state["delete_intent"]
                    and state["absence"] is None
                    and state["current"] is not None
                    and event["uid"] == state["current"]["uid"]
                    and event["api_snapshot_only"] is True
                    and _is_digest(event["target_snapshot_digest"]),
                    "SecureImportLifecycleJournalCorrupt",
                )
                state["absence"] = {
                    "uid": event["uid"],
                    "target_snapshot_digest": event["target_snapshot_digest"],
                }
            else:
                raise ValueError("SecureImportLifecycleJournalCorrupt")
            previous = event_hash
        return states, previous

    def begin_create(self, index, *, expected_event_head=None):
        check(not self.read_only, "SecureImportLifecycleReadOnly")
        check(
            type(index) is int and 0 <= index < len(self.descriptors),
            "SecureImportLifecycleIndexInvalid",
        )
        self.c.execute("BEGIN IMMEDIATE")
        try:
            states, head = self._validate()
            if expected_event_head is not None:
                check(
                    _is_digest(expected_event_head) and head == expected_event_head,
                    "SecureImportLifecycleHeadChanged",
                )
            state = states[index]
            if state["create_intent"]:
                if state["current"] is not None:
                    result = "AlreadyRecorded"
                elif state["response"] is not None:
                    result = "CreateCurrentUnconfirmed"
                else:
                    result = "UnknownCreateOutcome"
            else:
                check(
                    not any(value["delete_intent"] for value in states)
                    and index == sum(value["current"] is not None for value in states)
                    and all(value["current"] is not None for value in states[:index]),
                    "SecureImportLifecycleCreateOrderOrUnknown",
                )
                self._append(
                    {
                        "phase": "CreateIntent",
                        "index": index,
                        "request_sha256": self.descriptors[index]["request_sha256"],
                        "identity": self.descriptors[index],
                    },
                    head,
                )
                result = "IntentDurable"
            self.c.commit()
            return result
        except BaseException:
            self.c.rollback()
            raise

    def record_create_response(self, index, response):
        check(not self.read_only, "SecureImportLifecycleReadOnly")
        check(
            type(index) is int and 0 <= index < len(self.plan), "SecureImportLifecycleIndexInvalid"
        )
        safe = _safe_response(self.plan[index], response)
        self.c.execute("BEGIN IMMEDIATE")
        try:
            states, head = self._validate()
            state = states[index]
            check(state["create_intent"], "SecureImportLifecycleCreateIntentRequired")
            if state["response"] is not None:
                check(state["response"] == safe, "SecureImportLifecycleCreateResponseConflict")
                result = "AlreadyRecorded"
            else:
                self._append(
                    {
                        "phase": "CreateResponse",
                        "index": index,
                        "request_sha256": self.descriptors[index]["request_sha256"],
                        "response": safe,
                    },
                    head,
                )
                result = "ResponseDurable"
            self.c.commit()
            return result
        except BaseException:
            self.c.rollback()
            raise

    def record_create_current(
        self,
        index,
        uid,
        target_snapshot_digest,
        *,
        expected_event_head=None,
    ):
        check(not self.read_only, "SecureImportLifecycleReadOnly")
        _uuid(uid, "SecureImportLifecycleCurrentInvalid")
        check(_is_digest(target_snapshot_digest), "SecureImportLifecycleCurrentInvalid")
        self.c.execute("BEGIN IMMEDIATE")
        try:
            states, head = self._validate()
            if expected_event_head is not None:
                check(
                    _is_digest(expected_event_head) and head == expected_event_head,
                    "SecureImportLifecycleHeadChanged",
                )
            state = states[index]
            check(
                state["response"] is not None and state["response"]["uid"] == uid,
                "SecureImportLifecycleCreateResponseRequired",
            )
            current = {"uid": uid, "target_snapshot_digest": target_snapshot_digest}
            if state["current"] is not None:
                check(state["current"] == current, "SecureImportLifecycleCurrentConflict")
                result = "AlreadyRecorded"
            else:
                self._append(
                    {
                        "phase": "CreateCurrent",
                        "index": index,
                        "request_sha256": self.descriptors[index]["request_sha256"],
                        **current,
                    },
                    head,
                )
                result = "CurrentDurable"
            self.c.commit()
            return result
        except BaseException:
            self.c.rollback()
            raise

    def cleanup_plan(self):
        states, _ = self._validate()
        check(
            all(not value["create_intent"] or value["response"] is not None for value in states),
            "SecureImportLifecycleUnknownCreateOutcome",
        )
        check(
            all(not value["response"] or value["current"] is not None for value in states),
            "SecureImportLifecycleCreateCurrentUnconfirmed",
        )
        return [
            {
                **self.descriptors[index],
                "uid": states[index]["current"]["uid"],
                "path": _path(self.plan[index]),
                "delete_options": _delete_options(states[index]["current"]["uid"]),
                "delete_intent": states[index]["delete_intent"],
                "absence": states[index]["absence"] is not None,
            }
            for index in reversed(range(len(states)))
            if states[index]["current"] is not None and states[index]["absence"] is None
        ]

    def begin_delete(self, index, *, expected_event_head=None):
        check(not self.read_only, "SecureImportLifecycleReadOnly")
        self.c.execute("BEGIN IMMEDIATE")
        try:
            states, head = self._validate()
            if expected_event_head is not None:
                check(
                    _is_digest(expected_event_head) and head == expected_event_head,
                    "SecureImportLifecycleHeadChanged",
                )
            check(
                all(
                    not value["create_intent"] or value["response"] is not None for value in states
                ),
                "SecureImportLifecycleUnknownCreateOutcome",
            )
            check(
                all(not value["response"] or value["current"] is not None for value in states),
                "SecureImportLifecycleCreateCurrentUnconfirmed",
            )
            remaining = [
                position
                for position, value in enumerate(states)
                if value["current"] is not None and value["absence"] is None
            ]
            check(remaining and index == max(remaining), "SecureImportLifecycleDeleteOrder")
            state = states[index]
            if state["delete_intent"]:
                result = "AlreadyAbsent" if state["absence"] is not None else "RetrySameUIDAllowed"
            else:
                uid = state["current"]["uid"]
                self._append(
                    {
                        "phase": "DeleteIntent",
                        "index": index,
                        "request_sha256": self.descriptors[index]["request_sha256"],
                        "uid": uid,
                        "delete_options_digest": digest(_delete_options(uid)),
                    },
                    head,
                )
                result = "IntentDurable"
            self.c.commit()
            return result
        except BaseException:
            self.c.rollback()
            raise

    def record_delete_reply(self, index, uid, status, reply_kind):
        check(not self.read_only, "SecureImportLifecycleReadOnly")
        _uuid(uid, "SecureImportLifecycleDeleteReplyInvalid")
        check(
            status in {200, 202} and reply_kind in {"Status", "Object"},
            "SecureImportLifecycleDeleteReplyInvalid",
        )
        self.c.execute("BEGIN IMMEDIATE")
        try:
            states, head = self._validate()
            state = states[index]
            check(
                state["delete_intent"]
                and state["current"] is not None
                and state["current"]["uid"] == uid,
                "SecureImportLifecycleDeleteIntentRequired",
            )
            value = {"status": status, "reply_kind": reply_kind}
            if state["delete_reply"] is not None:
                check(state["delete_reply"] == value, "SecureImportLifecycleDeleteReplyConflict")
                result = "AlreadyRecorded"
            else:
                self._append(
                    {
                        "phase": "DeleteReply",
                        "index": index,
                        "request_sha256": self.descriptors[index]["request_sha256"],
                        "uid": uid,
                        **value,
                    },
                    head,
                )
                result = "ReplyDurable"
            self.c.commit()
            return result
        except BaseException:
            self.c.rollback()
            raise

    def record_absence(
        self,
        index,
        uid,
        target_snapshot_digest,
        *,
        expected_event_head=None,
    ):
        check(not self.read_only, "SecureImportLifecycleReadOnly")
        _uuid(uid, "SecureImportLifecycleAbsenceInvalid")
        check(_is_digest(target_snapshot_digest), "SecureImportLifecycleAbsenceInvalid")
        self.c.execute("BEGIN IMMEDIATE")
        try:
            states, head = self._validate()
            if expected_event_head is not None:
                check(
                    _is_digest(expected_event_head) and head == expected_event_head,
                    "SecureImportLifecycleHeadChanged",
                )
            state = states[index]
            check(
                state["delete_intent"]
                and state["current"] is not None
                and state["current"]["uid"] == uid,
                "SecureImportLifecycleDeleteIntentRequired",
            )
            value = {"uid": uid, "target_snapshot_digest": target_snapshot_digest}
            if state["absence"] is not None:
                check(state["absence"] == value, "SecureImportLifecycleAbsenceConflict")
                result = "AlreadyRecorded"
            else:
                self._append(
                    {
                        "phase": "DeleteAbsence",
                        "index": index,
                        "request_sha256": self.descriptors[index]["request_sha256"],
                        **value,
                        "api_snapshot_only": True,
                    },
                    head,
                )
                result = "AbsenceDurable"
            self.c.commit()
            return result
        except BaseException:
            self.c.rollback()
            raise

    def snapshot(self):
        states, head = self._validate()
        created = [
            {
                **self.descriptors[index],
                "uid": state["current"]["uid"],
                "absent": state["absence"] is not None,
            }
            for index, state in enumerate(states)
            if state["current"] is not None
        ]
        unknown_create = any(
            state["create_intent"] and state["response"] is None for state in states
        )
        unconfirmed_create = any(
            state["response"] is not None and state["current"] is None for state in states
        )
        unknown_delete = any(
            state["delete_intent"] and state["absence"] is None for state in states
        )
        object_cleanup = (
            bool(created)
            and not unknown_create
            and not unconfirmed_create
            and all(row["absent"] for row in created)
        )
        return {
            "contract": CONTRACT,
            "attempt_id": self.header["attempt_id"],
            "plan_sha256": self.header["plan_sha256"],
            "event_head": head,
            "created": created,
            "created_count": len(created),
            "plan_fully_created": len(created) == 4,
            "unknown_create_outcome": unknown_create,
            "unconfirmed_create_current": unconfirmed_create,
            "unknown_delete_outcome": unknown_delete,
            "ephemeral_objects_cleanup_complete": object_cleanup,
            "node_image_import_verified": False,
            "node_image_removed": False,
            "physical_gpu_release_verified": False,
            "accounting_or_credit_authority": False,
        }

    def write_receipt(self, path):
        snapshot = self.snapshot()
        check(
            snapshot["ephemeral_objects_cleanup_complete"] is True
            and snapshot["unknown_create_outcome"] is False
            and snapshot["unconfirmed_create_current"] is False
            and snapshot["unknown_delete_outcome"] is False,
            "SecureImportLifecycleCleanupIncomplete",
        )
        receipt = {
            "contract": RECEIPT_CONTRACT,
            "header": self.header,
            "snapshot": snapshot,
        }
        raw = canonical(receipt) + b"\n"
        path = Path(path)
        check(
            path.is_absolute() and path.parent == self.directory,
            "SecureImportLifecycleReceiptPathInvalid",
        )
        descriptor = os.open(
            path,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
            0o600,
        )
        try:
            offset = 0
            while offset < len(raw):
                written = os.write(descriptor, raw[offset:])
                check(written > 0, "SecureImportLifecycleReceiptWriteFailed")
                offset += written
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        parent = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        try:
            os.fsync(parent)
        finally:
            os.close(parent)
        return receipt, digest(receipt)


def _is_digest(value):
    return (
        type(value) is str
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def _delete_options(uid):
    return {
        "apiVersion": "v1",
        "kind": "DeleteOptions",
        "propagationPolicy": "Foreground",
        "preconditions": {"uid": uid},
    }


def _target_snapshot(api, target, *, require_verified=True):
    check(type(require_verified) is bool, "SecureImportLifecycleTransportUnverified")
    if require_verified:
        check(
            getattr(api, "scope_verified", False) is True,
            "SecureImportLifecycleTransportUnverified",
        )
    check(
        getattr(api, "scope", None)
        == {key: target[key] for key in ("context", "server", "ca_sha256")},
        "SecureImportLifecycleTransportScopeMismatch",
    )
    rows = [
        api.request("GET", "/api/v1/namespaces/kube-system"),
        api.request("GET", "/api/v1/namespaces/" + target["system_namespace"]),
        api.request("GET", "/api/v1/namespaces/" + target["trial_namespace"]),
        api.request("GET", "/api/v1/nodes/" + target["node"]),
    ]
    cluster, system, trial, node = rows
    try:
        for row, name, uid in (
            (cluster, "kube-system", target["cluster_uid"]),
            (system, target["system_namespace"], target["system_namespace_uid"]),
            (trial, target["trial_namespace"], target["trial_namespace_uid"]),
        ):
            check(
                row["kind"] == "Namespace"
                and row["metadata"]["name"] == name
                and row["metadata"]["uid"] == uid
                and row["metadata"].get("deletionTimestamp") is None,
                "SecureImportLifecycleTargetChanged",
            )
        conditions = {value["type"]: value["status"] for value in node["status"]["conditions"]}
        check(
            node["kind"] == "Node"
            and node["metadata"]["name"] == target["node"]
            and node["metadata"]["uid"] == target["node_uid"]
            and node["metadata"].get("deletionTimestamp") is None
            and node["status"]["nodeInfo"]["bootID"] == target["boot_id"]
            and node["status"]["nodeInfo"]["architecture"] == "amd64"
            and node["status"]["nodeInfo"]["containerRuntimeVersion"] == "containerd://2.2.3-k3s1"
            and node.get("spec", {}).get("unschedulable") is not True
            and conditions.get("Ready") == "True"
            and all(
                conditions.get(name) == "False"
                for name in ("MemoryPressure", "DiskPressure", "PIDPressure")
            ),
            "SecureImportLifecycleTargetChanged",
        )
    except (KeyError, TypeError) as error:
        raise ValueError("SecureImportLifecycleTargetChanged") from error
    safe = {
        "cluster_uid": target["cluster_uid"],
        "system_namespace_uid": target["system_namespace_uid"],
        "trial_namespace_uid": target["trial_namespace_uid"],
        "node_uid": target["node_uid"],
        "boot_id": target["boot_id"],
        "runtime": node["status"]["nodeInfo"]["containerRuntimeVersion"],
        "ready": True,
        "pressure": False,
    }
    return safe, digest(safe)


def verify_transport_target(api, target):
    """Promote one pinned transport only after two equal exact target reads."""
    check(
        getattr(api, "scope_verified", None) is False,
        "SecureImportLifecycleTransportAlreadyVerified",
    )
    first, first_digest = _target_snapshot(api, target, require_verified=False)
    second, second_digest = _target_snapshot(api, target, require_verified=False)
    check(
        first == second and first_digest == second_digest,
        "SecureImportLifecycleTargetChanged",
    )
    api.scope_verified = True
    return {
        "target_snapshot_digest": second_digest,
        "two_equal_target_snapshots": True,
        "transport_scope_verified": True,
        "credential_subject_verified": False,
        "mutation_authorized": False,
    }


def _authority(api, item, expected_subject, verb):
    check(verb in {"create", "delete"}, "SecureImportLifecycleVerbInvalid")
    who = api.request(
        "POST",
        SELF_SUBJECT_REVIEW,
        {"apiVersion": "authentication.k8s.io/v1", "kind": "SelfSubjectReview"},
    )
    check(
        who.get("apiVersion") == "authentication.k8s.io/v1"
        and who.get("kind") == "SelfSubjectReview"
        and who.get("status", {}).get("userInfo", {}).get("username") == expected_subject,
        "SecureImportLifecycleSubjectChanged",
    )
    resources = {
        "ConfigMap": ("", "configmaps"),
        "Secret": ("", "secrets"),
        "NetworkPolicy": ("networking.k8s.io", "networkpolicies"),
        "Pod": ("", "pods"),
    }
    group, resource = resources[item["kind"]]
    attributes = {
        "group": group,
        "resource": resource,
        "verb": verb,
        "namespace": item["metadata"]["namespace"],
    }
    if verb == "delete":
        attributes["name"] = item["metadata"]["name"]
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
        "SecureImportLifecycleAccessDenied",
    )


def _get_optional(api, item):
    try:
        return api.request("GET", _path(item))
    except KubernetesError as error:
        if error.status == 404:
            return None
        raise


def _check_inventory(api, journal, states, *, pending_current=None):
    pending_current = pending_current or {}
    for index, item in enumerate(journal.plan):
        current = _get_optional(api, item)
        state = states[index]
        expected_uid = pending_current.get(index)
        if expected_uid is None and state["current"] is not None:
            expected_uid = state["current"]["uid"]
        if expected_uid is None or state["absence"] is not None:
            check(current is None, "SecureImportLifecycleNameConflict")
            continue
        # A delete response is durable before the follow-up inventory walk.
        # The object may disappear between the immediately preceding GET and
        # this GET.  Treat that as a pending absence to be journaled by the
        # next same-UID reconciliation, never as a replacement or authority
        # to infer node/GPU release.
        if current is None and state["delete_intent"] and state["delete_reply"] is not None:
            continue
        safe = _safe_response(
            item,
            current,
            allow_deleting=state["delete_intent"],
        )
        check(safe["uid"] == expected_uid, "SecureImportLifecycleUIDChanged")


def reconcile_create_response(
    api,
    journal,
    *,
    expected_subject,
    expected_event_head=None,
):
    """Confirm a durable CREATE response after only its follow-up GET was lost."""
    check(
        expected_subject == journal.header["expected_subject"],
        "SecureImportLifecycleSubjectChanged",
    )
    _plan, receipt, descriptors = _load_plan(
        journal.plan_directory,
        journal.target,
        current=False,
    )
    check(
        receipt["plan_sha256"] == journal.header["plan_sha256"]
        and descriptors == journal.descriptors,
        "SecureImportLifecyclePlanChanged",
    )
    states, _ = journal._validate()
    check(
        not any(state["create_intent"] and state["response"] is None for state in states),
        "SecureImportLifecycleUnknownCreateOutcome",
    )
    pending = [
        index
        for index, state in enumerate(states)
        if state["response"] is not None and state["current"] is None
    ]
    check(len(pending) == 1, "SecureImportLifecycleNoCreateResponseToReconcile")
    index = pending[0]
    uid = states[index]["response"]["uid"]
    before, before_digest = _target_snapshot(api, journal.target)
    _check_inventory(api, journal, states, pending_current={index: uid})
    after, after_digest = _target_snapshot(api, journal.target)
    check(before == after and before_digest == after_digest, "SecureImportLifecycleTargetChanged")
    check(
        journal.record_create_current(
            index,
            uid,
            after_digest,
            expected_event_head=expected_event_head,
        )
        == "CurrentDurable",
        "SecureImportLifecycleCreateCurrentNotNew",
    )
    return {
        "index": index,
        "uid": uid,
        "create_response_was_durable": True,
        "current_get_reconciled": True,
        "node_image_import_verified": False,
    }


def create_next_object(
    api,
    journal,
    *,
    expected_subject,
    expected_event_head=None,
    now=None,
):
    """Create exactly one next object after durable intent and current checks."""
    check(
        expected_subject == journal.header["expected_subject"],
        "SecureImportLifecycleSubjectChanged",
    )
    plan, receipt, descriptors = _load_plan(
        journal.plan_directory,
        journal.target,
        current=True,
        now=now,
    )
    check(
        receipt["plan_sha256"] == journal.header["plan_sha256"]
        and descriptors == journal.descriptors,
        "SecureImportLifecyclePlanChanged",
    )
    states, _ = journal._validate()
    check(
        not any(state["delete_intent"] for state in states),
        "SecureImportLifecycleCleanupAlreadyStarted",
    )
    unknown = [
        index
        for index, state in enumerate(states)
        if state["create_intent"] and state["response"] is None
    ]
    check(not unknown, "SecureImportLifecycleUnknownCreateOutcome")
    check(
        not any(state["response"] is not None and state["current"] is None for state in states),
        "SecureImportLifecycleCreateCurrentUnconfirmed",
    )
    index = sum(state["current"] is not None for state in states)
    check(index < len(plan), "SecureImportLifecycleCreateComplete")
    before, before_digest = _target_snapshot(api, journal.target)
    _check_inventory(api, journal, states)
    item = plan[index]
    _authority(api, item, expected_subject, "create")
    check(
        journal.begin_create(index, expected_event_head=expected_event_head) == "IntentDurable",
        "SecureImportLifecycleCreateIntentNotNew",
    )
    response = api.request("POST", _collection_path(item), item)
    check(
        journal.record_create_response(index, response) == "ResponseDurable",
        "SecureImportLifecycleCreateResponseNotNew",
    )
    current = api.request("GET", _path(item))
    safe = _safe_response(item, current)
    response_safe = _safe_response(item, response)
    check(safe["uid"] == response_safe["uid"], "SecureImportLifecycleCreateCurrentChanged")
    after, after_digest = _target_snapshot(api, journal.target)
    check(before == after and before_digest == after_digest, "SecureImportLifecycleTargetChanged")
    check(
        journal.record_create_current(index, safe["uid"], after_digest) == "CurrentDurable",
        "SecureImportLifecycleCreateCurrentNotNew",
    )
    return {
        "index": index,
        "kind": item["kind"],
        "name": item["metadata"]["name"],
        "uid": safe["uid"],
        "event_head": journal.snapshot()["event_head"],
        "cluster_object_current": True,
        "node_image_import_verified": False,
        "accounting_or_credit_authority": False,
    }


def _delete_reply_kind(item, uid, body):
    check(type(body) is dict, "SecureImportLifecycleDeleteReplyInvalid")
    if body.get("kind") == "Status":
        check(
            body.get("apiVersion") == "v1"
            and body.get("status") == "Success"
            and body.get("code") in {200, 202},
            "SecureImportLifecycleDeleteReplyInvalid",
        )
        return "Status"
    safe = _safe_response(item, body, allow_deleting=True)
    check(safe["uid"] == uid, "SecureImportLifecycleDeleteReplyInvalid")
    return "Object"


def delete_next_object(
    api,
    journal,
    *,
    expected_subject,
    expected_event_head=None,
):
    """Delete one known UID; retry only the same precondition after response loss."""
    check(
        expected_subject == journal.header["expected_subject"],
        "SecureImportLifecycleSubjectChanged",
    )
    _plan, receipt, descriptors = _load_plan(
        journal.plan_directory,
        journal.target,
        current=False,
    )
    check(
        receipt["plan_sha256"] == journal.header["plan_sha256"]
        and descriptors == journal.descriptors,
        "SecureImportLifecyclePlanChanged",
    )
    operations = journal.cleanup_plan()
    check(operations, "SecureImportLifecycleNothingToDelete")
    operation = operations[0]
    index = operation["index"]
    item = journal.plan[index]
    before, before_digest = _target_snapshot(api, journal.target)
    states, _ = journal._validate()
    current = _get_optional(api, item)
    if current is None:
        check(operation["delete_intent"], "SecureImportLifecycleMissingBeforeDeleteIntent")
        check(
            journal.record_absence(
                index,
                operation["uid"],
                before_digest,
                expected_event_head=expected_event_head,
            )
            == "AbsenceDurable",
            "SecureImportLifecycleAbsenceNotNew",
        )
        after, after_digest = _target_snapshot(api, journal.target)
        check(
            before == after and before_digest == after_digest, "SecureImportLifecycleTargetChanged"
        )
        updated, _ = journal._validate()
        _check_inventory(api, journal, updated)
        return {
            "index": index,
            "uid": operation["uid"],
            "reconciled_after_response_loss": True,
            "api_object_absent": True,
            "physical_or_node_release_verified": False,
        }
    safe = _safe_response(
        item,
        current,
        allow_deleting=operation["delete_intent"],
    )
    check(safe["uid"] == operation["uid"], "SecureImportLifecycleReplacementProtected")
    _check_inventory(api, journal, states)
    if operation["delete_intent"] and current["metadata"].get("deletionTimestamp") is not None:
        after, after_digest = _target_snapshot(api, journal.target)
        check(
            before == after and before_digest == after_digest,
            "SecureImportLifecycleTargetChanged",
        )
        return {
            "index": index,
            "uid": operation["uid"],
            "reconciled_after_response_loss": False,
            "api_object_absent": False,
            "deletion_in_progress": True,
            "delete_reissued": False,
            "physical_or_node_release_verified": False,
        }
    _authority(api, item, expected_subject, "delete")
    begin = journal.begin_delete(index, expected_event_head=expected_event_head)
    check(
        begin in {"IntentDurable", "RetrySameUIDAllowed"},
        "SecureImportLifecycleDeleteIntentInvalid",
    )
    status, body = api.delete_with_status(operation["path"], operation["delete_options"])
    reply_kind = _delete_reply_kind(item, operation["uid"], body)
    reply = journal.record_delete_reply(index, operation["uid"], status, reply_kind)
    check(
        reply in {"ReplyDurable", "AlreadyRecorded"}, "SecureImportLifecycleDeleteReplyNotDurable"
    )
    observed = _get_optional(api, item)
    after, after_digest = _target_snapshot(api, journal.target)
    check(before == after and before_digest == after_digest, "SecureImportLifecycleTargetChanged")
    if observed is None:
        check(
            journal.record_absence(index, operation["uid"], after_digest) == "AbsenceDurable",
            "SecureImportLifecycleAbsenceNotNew",
        )
        absent = True
    else:
        observed_safe = _safe_response(item, observed, allow_deleting=True)
        check(observed_safe["uid"] == operation["uid"], "SecureImportLifecycleReplacementProtected")
        absent = False
    updated, _ = journal._validate()
    _check_inventory(api, journal, updated)
    return {
        "index": index,
        "uid": operation["uid"],
        "reconciled_after_response_loss": False,
        "api_object_absent": absent,
        "physical_or_node_release_verified": False,
    }


def run_lifecycle_step(
    journal_directory,
    plan_directory,
    target,
    attempt_id,
    expected_subject,
    *,
    ca_file,
    token_file,
    expected_event_head,
    action,
    now=None,
    transport_factory=PilotKubernetesHTTPS,
):
    """Run one reviewed API step through a newly scope-verified transport."""
    check(
        action in {"CreateNext", "ReconcileCreate", "DeleteNext"},
        "SecureImportLifecycleActionInvalid",
    )
    check(_is_digest(expected_event_head), "SecureImportLifecycleExpectedHeadInvalid")
    directory = _private_directory(journal_directory)
    try:
        os.lstat(directory / "secure-import-lifecycle.sqlite")
    except FileNotFoundError:
        raise ValueError("SecureImportLifecycleInitializationRequired") from None
    journal = SecureImportLifecycleJournal(
        directory,
        plan_directory,
        target,
        attempt_id,
        expected_subject,
    )
    try:
        before = journal.snapshot()
        check(
            before["event_head"] == expected_event_head,
            "SecureImportLifecycleHeadChanged",
        )
        config = PilotTLSConfig(target, ca_file=ca_file, token_file=token_file)
        api = transport_factory(config)
        transport = verify_transport_target(api, target)
        if action == "CreateNext":
            result = create_next_object(
                api,
                journal,
                expected_subject=expected_subject,
                expected_event_head=expected_event_head,
                now=now,
            )
        elif action == "ReconcileCreate":
            result = reconcile_create_response(
                api,
                journal,
                expected_subject=expected_subject,
                expected_event_head=expected_event_head,
            )
        else:
            result = delete_next_object(
                api,
                journal,
                expected_subject=expected_subject,
                expected_event_head=expected_event_head,
            )
        after = journal.snapshot()
        actual_create = action == "CreateNext"
        actual_delete = (
            action == "DeleteNext"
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
            "current_subject_and_access_verified": actual_create or actual_delete,
            "node_image_import_verified": False,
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
    parser.add_argument("--attempt-id", required=True)
    parser.add_argument("--expected-subject", required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--initialize", action="store_true")
    action.add_argument("--status", action="store_true")
    action.add_argument("--execute-create", action="store_true")
    action.add_argument("--reconcile-create", action="store_true")
    action.add_argument("--execute-delete", action="store_true")
    action.add_argument("--write-receipt")
    parser.add_argument("--ca-file")
    parser.add_argument("--token-file")
    parser.add_argument("--expected-event-head")
    args = parser.parse_args(argv)
    target = load_target(args.target)
    execution = args.execute_create or args.reconcile_create or args.execute_delete
    if execution:
        if not args.ca_file or not args.token_file or not args.expected_event_head:
            parser.error("execution requires --ca-file, --token-file and --expected-event-head")
        selected = (
            "CreateNext"
            if args.execute_create
            else "ReconcileCreate"
            if args.reconcile_create
            else "DeleteNext"
        )
        result = run_lifecycle_step(
            args.journal_directory,
            args.plan_directory,
            target,
            args.attempt_id,
            args.expected_subject,
            ca_file=args.ca_file,
            token_file=args.token_file,
            expected_event_head=args.expected_event_head,
            action=selected,
        )
        print(json.dumps(result, sort_keys=True))
        return
    journal = SecureImportLifecycleJournal(
        args.journal_directory,
        args.plan_directory,
        target,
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
            result, receipt_digest = journal.write_receipt(args.write_receipt)
            result = {**result, "receipt_digest": receipt_digest}
        print(json.dumps(result, sort_keys=True))
    finally:
        journal.close()


if __name__ == "__main__":
    main()
