"""Durable Kubernetes lifecycle for one exact fresh-LWS NRI session plan.

The journal records only redacted object identities, generated UIDs, bounded
terminal evidence, and target snapshots.  It never records Secret object data,
private key/token material, or a Secret payload digest; the pre-existing public
registration identity digest remains.  API cleanup is not host-source cleanup,
socket restoration, allocation/fence evidence, GPU release, or accounting.
"""

import argparse
import copy
import hashlib
import json
import os
import sqlite3
import stat
import sys
import urllib.parse
from datetime import datetime, timedelta
from pathlib import Path
from uuid import UUID

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_agent.kubernetes_http import KubernetesError  # noqa: E402
from gpu_platform_agent.nri_s1_live_source_stage import (  # noqa: E402
    SOURCE_CONTRACT,
)
from gpu_platform_agent.nri_s1_pilot_transport import (  # noqa: E402
    PilotKubernetesHTTPS,
    PilotTLSConfig,
)
from gpu_platform_agent.nri_s1_socket_lease_session import (  # noqa: E402
    DECISION_CONTRACT as SOCKET_SESSION_DECISION_CONTRACT,
)
from gpu_platform_agent.nri_s1_socket_lease_session import (
    PLAN_CONTRACT as SOCKET_SESSION_PLAN_CONTRACT,
)
from gpu_platform_agent.nri_s1_socket_lease_session import (
    RECEIPT_CONTRACT as SOCKET_SESSION_RECEIPT_CONTRACT,
)
from gpu_platform_evidence import canonical, digest  # noqa: E402
from gpu_platform_evidence.observation import check  # noqa: E402

from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.private_lifecycle_history import open_history  # noqa: E402
from scripts.probe_nri_s1_host_impact import verify_host_impact_receipt  # noqa: E402
from scripts.render_nri_s1_live_session import (  # noqa: E402
    DURATION_SECONDS as DURATION_SECONDS,
)
from scripts.render_nri_s1_live_session import (  # noqa: E402
    JOURNAL_ROOT,
    LEGACY_IDENTITY,
    NODE_SCOPED_IDENTITY,
    NODE_SCOPED_RECEIPT_CONTRACT,
    PLAN_FILES,
    load_target,
    observation_duration,
    verify_directory,
)
from scripts.render_nri_s1_live_session import (
    RECEIPT_CONTRACT as PLAN_RECEIPT_CONTRACT,
)
from scripts.render_nri_s1_secure_import import target_architecture  # noqa: E402

CONTRACT = "gpu-platform-nri-s1-live-session-lifecycle/v1"
RECEIPT_CONTRACT = "gpu-platform-nri-s1-live-session-lifecycle-receipt/v1"
QUARANTINE_RECEIPT_CONTRACT = "gpu-platform-nri-s1-live-session-lifecycle-quarantine-receipt/v1"
STEP_CONTRACT = "gpu-platform-nri-s1-live-session-lifecycle-step/v1"
ZERO = "0" * 64
KINDS = (
    "ServiceAccount",
    "Secret",
    "ClusterRole",
    "ClusterRoleBinding",
    "NetworkPolicy",
    "Job",
    "Pod",
)
STAGE_INDEX = 5
SESSION_INDEX = 6
SELF_SUBJECT_REVIEW = "/apis/authentication.k8s.io/v1/selfsubjectreviews"
SELF_SUBJECT_ACCESS_REVIEW = "/apis/authorization.k8s.io/v1/selfsubjectaccessreviews"


class ObserverExitedBeforeReady(ValueError):
    """Known planned observer exit, not Pending or a socket/GPU return proof.

    Current UID/spec/target/head checks still precede this diagnostic. It does
    not record a terminal/restore fact or authorize retry, cleanup or refund.
    """

    def __init__(self, pod_uid, phase, exit_code):
        super().__init__("LiveSessionObserverExitedBeforeReady")
        self.pod_uid, self.phase, self.exit_code = pod_uid, phase, exit_code


def _uuid(value, code):
    check(type(value) is str, code)
    try:
        parsed = UUID(value)
    except ValueError as error:
        raise ValueError(code) from error
    check(str(parsed) == value.lower(), code)
    return value


def _is_digest(value):
    return (
        type(value) is str
        and len(value) == 64
        and all(character in "0123456789abcdef" for character in value)
    )


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        check(key not in result, "LiveSessionLifecycleRecoveryEvidenceInvalid")
        result[key] = value
    return result


def _private_json(path):
    try:
        return json.loads(read_private(Path(path), maximum=65536), object_pairs_hook=_unique_pairs)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError("LiveSessionLifecycleRecoveryEvidenceInvalid") from error


def _recovery_time(value):
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError) as error:
        raise ValueError("LiveSessionLifecycleRecoveryEvidenceInvalid") from error
    check(parsed.tzinfo is not None, "LiveSessionLifecycleRecoveryEvidenceInvalid")
    return parsed


def _private_directory(path):
    path = Path(path)
    info = os.lstat(path)
    check(
        path.is_absolute()
        and ".." not in path.parts
        and stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) == 0o700,
        "LiveSessionLifecyclePrivateDirectoryRequired",
    )
    return path


def _identity(item):
    metadata = item["metadata"]
    return item["kind"], metadata.get("namespace"), metadata["name"]


def _path(item):
    kind, namespace, name = _identity(item)
    resources = {
        "ServiceAccount": ("/api/v1", "serviceaccounts", True),
        "Secret": ("/api/v1", "secrets", True),
        "ClusterRole": ("/apis/rbac.authorization.k8s.io/v1", "clusterroles", False),
        "ClusterRoleBinding": (
            "/apis/rbac.authorization.k8s.io/v1",
            "clusterrolebindings",
            False,
        ),
        "NetworkPolicy": ("/apis/networking.k8s.io/v1", "networkpolicies", True),
        "Job": ("/apis/batch/v1", "jobs", True),
        "Pod": ("/api/v1", "pods", True),
    }
    prefix, plural, namespaced = resources[kind]
    if namespaced:
        return f"{prefix}/namespaces/{namespace}/{plural}/{name}"
    return f"{prefix}/{plural}/{name}"


def _collection_path(item):
    return _path(item).rsplit("/", 1)[0]


def _redacted_item(item):
    value = copy.deepcopy(item)
    if value["kind"] == "Secret":
        value["data"] = {name: "<owner-private-source-material>" for name in value["data"]}
    return value


def _plan_options(options):
    values = {
        key: options[key]
        for key in (
            "source_directory",
            "target_file",
            "host_impact_file",
            "attempt_id",
            "image_ref",
            "image_id",
            "api_server",
            "api_ca_sha256",
        )
    }
    if "stage_termination_receipt" in options:
        values["stage_termination_receipt"] = options["stage_termination_receipt"]
    if "host_inputs_sha" in options:
        values["host_inputs_sha"] = options["host_inputs_sha"]
    if "identity_profile" in options:
        values["identity_profile"] = options["identity_profile"]
    if "capture_budget_seconds" in options:
        values["capture_budget_seconds"] = options["capture_budget_seconds"]
    return values


def _load_plan(plan_directory, options):
    summary = verify_directory(plan_directory, **_plan_options(options))
    directory = Path(plan_directory)
    items = [json.loads(read_private(directory / name, maximum=1024 * 1024)) for name in PLAN_FILES]
    receipt = json.loads(read_private(directory / "receipt.json", maximum=65536))
    check(
        receipt.get("contract") in (PLAN_RECEIPT_CONTRACT, NODE_SCOPED_RECEIPT_CONTRACT)
        and summary["receipt_sha256"] == digest(receipt)
        and [item["kind"] for item in items] == list(KINDS),
        "LiveSessionLifecyclePlanInvalid",
    )
    descriptors = []
    for index, item in enumerate(items):
        descriptors.append(
            {
                "index": index,
                "kind": item["kind"],
                "namespace": item["metadata"].get("namespace"),
                "name": item["metadata"]["name"],
                "request_identity_sha256": digest(_redacted_item(item)),
            }
        )
    return items, receipt, descriptors


def _subset(expected, actual):
    if type(expected) is dict:
        return type(actual) is dict and all(
            key in actual and _subset(value, actual[key]) for key, value in expected.items()
        )
    if type(expected) is list:
        return (
            type(actual) is list
            and len(expected) == len(actual)
            and all(_subset(left, right) for left, right in zip(expected, actual, strict=True))
        )
    return expected == actual


def _normalise_volume_mount_defaults(expected, actual):
    if type(expected) is dict and type(actual) is dict:
        expected_mounts = expected.get("volumeMounts")
        actual_mounts = actual.get("volumeMounts")
        if type(expected_mounts) is list and type(actual_mounts) is list:
            actual_by_name = {row.get("name"): row for row in actual_mounts if type(row) is dict}
            for mount in expected_mounts:
                if (
                    type(mount) is dict
                    and mount.get("readOnly") is False
                    and type(actual_by_name.get(mount.get("name"))) is dict
                    and "readOnly" not in actual_by_name[mount["name"]]
                ):
                    actual_by_name[mount["name"]]["readOnly"] = False
        for key in expected.keys() & actual.keys():
            _normalise_volume_mount_defaults(expected[key], actual[key])
    elif type(expected) is list and type(actual) is list:
        for left, right in zip(expected, actual, strict=False):
            _normalise_volume_mount_defaults(left, right)


def _safe_response(item, response, *, allow_deleting=False):
    check(type(response) is dict, "LiveSessionLifecycleObjectInvalid")
    response = copy.deepcopy(response)
    if (
        item["kind"] == "NetworkPolicy"
        and item.get("spec", {}).get("ingress") == []
        and type(response.get("spec")) is dict
        and "ingress" not in response["spec"]
    ):
        response["spec"]["ingress"] = []
    _normalise_volume_mount_defaults(item, response)
    metadata = response.get("metadata")
    deletion = metadata.get("deletionTimestamp") if type(metadata) is dict else None
    check(
        response.get("apiVersion") == item["apiVersion"]
        and response.get("kind") == item["kind"]
        and type(metadata) is dict
        and metadata.get("name") == item["metadata"]["name"]
        and metadata.get("namespace") == item["metadata"].get("namespace")
        and (deletion is None or (allow_deleting and type(deletion) is str and deletion))
        and type(metadata.get("resourceVersion")) is str
        and 0 < len(metadata["resourceVersion"]) <= 64
        and _subset(item, response),
        "LiveSessionLifecycleObjectInvalid",
    )
    return {
        "apiVersion": response["apiVersion"],
        "kind": response["kind"],
        "namespace": metadata.get("namespace"),
        "name": metadata["name"],
        "uid": _uuid(metadata.get("uid"), "LiveSessionLifecycleObjectInvalid"),
        "resourceVersion": metadata["resourceVersion"],
    }


def _delete_options(uid):
    return {
        "apiVersion": "v1",
        "kind": "DeleteOptions",
        "propagationPolicy": "Foreground",
        "preconditions": {"uid": uid},
    }


def _new_state():
    return {
        "create_intent": False,
        "response": None,
        "current": None,
        "terminal": None,
        "quarantine_intent": None,
        "quarantine_reply": None,
        "quarantine_absence": None,
        "delete_intent": False,
        "delete_reply": None,
        "absence": None,
    }


class LiveSessionLifecycleJournal:
    """Immutable one-plan event chain; unknown POSTs are never retried or adopted."""

    def __init__(self, directory, plan_directory, options, expected_subject, *, read_only=False):
        check(type(read_only) is bool, "LiveSessionLifecycleReadOnlyInvalid")
        _uuid(options["attempt_id"], "LiveSessionLifecycleAttemptInvalid")
        check(
            type(expected_subject) is str
            and 0 < len(expected_subject) <= 256
            and expected_subject.strip() == expected_subject,
            "LiveSessionLifecycleSubjectInvalid",
        )
        self.options = copy.deepcopy(options)
        self.plan_directory = Path(plan_directory)
        self.plan, receipt, self.descriptors = _load_plan(plan_directory, options)
        self.target = load_target(options["target_file"])
        binding_raw = read_private(
            Path(options["source_directory"]) / "binding.json", maximum=65536
        )
        try:
            binding = json.loads(binding_raw)
            source_node = binding["node"]
        except (json.JSONDecodeError, KeyError, TypeError) as error:
            raise ValueError("LiveSessionLifecycleSourceBindingInvalid") from error
        check(
            canonical(binding) == binding_raw
            and source_node["name"] == self.target["node"]
            and source_node["uid"] == self.target["node_uid"]
            and source_node["boot_id"] == self.target["boot_id"]
            and type(source_node["runtime"]) is str
            and source_node["runtime"].startswith("containerd://"),
            "LiveSessionLifecycleSourceBindingInvalid",
        )
        self.expected_runtime = source_node["runtime"]
        self.read_only = read_only
        self.header = {
            "contract": CONTRACT,
            "attempt_id": options["attempt_id"],
            "expected_subject": expected_subject,
            "source_id": receipt["source_id"],
            "registration_digest": receipt["registration_digest"],
            "target_digest": receipt["target_digest"],
            "host_impact_receipt_sha256": receipt["host_impact_receipt_sha256"],
            "redacted_plan_sha256": receipt["redacted_plan_sha256"],
            "plan_receipt_sha256": digest(receipt),
            "image_ref": receipt["image_ref"],
            "image_id": receipt["image_id"],
            "node_runtime": self.expected_runtime,
            "objects": self.descriptors,
            "secret_value_or_hash_recorded": False,
        }
        self.directory = _private_directory(directory)
        path = self.directory / "live-session-lifecycle.sqlite"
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
            "LiveSessionLifecyclePrivateJournalRequired",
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
                existing = self.c.execute("SELECT body FROM scope").fetchall()
                expected = canonical(self.header).decode()
                check(not existing or existing == [(expected,)], "LiveSessionLifecycleScopeChanged")
                if not existing:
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

    @classmethod
    def verify_retained_receipt(cls, path, expected_sha256):
        """Verify an existing public receipt against its read-only event chain.

        No original manifests, Secret, source bundle or signing key are loaded.
        This is a historical lifecycle projection, not current writer/fence proof.
        The private read view never escapes this method and cannot mutate events.
        """
        path = Path(path)
        receipt = _private_json(path)
        check(
            _is_digest(expected_sha256)
            and set(receipt) == {"contract", "header", "snapshot"}
            and receipt["contract"] == RECEIPT_CONTRACT
            and digest(receipt) == expected_sha256,
            "LiveSessionLifecycleRetainedReceiptInvalid",
        )
        header = receipt["header"]
        check(
            type(header) is dict
            and header.get("contract") == CONTRACT
            and header.get("secret_value_or_hash_recorded") is False
            and type(header.get("objects")) is list
            and len(header["objects"]) == len(KINDS)
            and [row.get("kind") for row in header["objects"]] == list(KINDS)
            and all(
                type(row.get("index")) is int and row["index"] == i
                for i, row in enumerate(header["objects"])
            ),
            "LiveSessionLifecycleRetainedReceiptInvalid",
        )
        view = cls.__new__(cls)
        view.header, view.descriptors = header, header["objects"]
        # snapshot() only needs the manifest count; this view exposes no actions.
        view.plan = header["objects"]
        view.read_only = True
        view.c = open_history(
            path.parent,
            "live-session-lifecycle.sqlite",
            header,
            read_only=True,
            prefix="LiveSessionLifecycle",
            verify_schema=True,
        )
        try:
            check(
                canonical(view.snapshot()) == canonical(receipt["snapshot"]),
                "LiveSessionLifecycleRetainedReceiptChanged",
            )
            check(
                canonical(_private_json(path)) == canonical(receipt),
                "LiveSessionLifecycleRetainedReceiptChanged",
            )
            return receipt
        finally:
            view.close()

    def _append(self, event, previous):
        raw = canonical(event).decode()
        check(len(raw) <= 16384, "LiveSessionLifecycleEventTooLarge")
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
            "LiveSessionLifecycleScopeChanged",
        )
        states = [_new_state() for _descriptor in self.descriptors]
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
                and event.get("request_identity_sha256")
                == self.descriptors[index]["request_identity_sha256"],
                "LiveSessionLifecycleJournalCorrupt",
            )
            state = states[index]
            phase = event.get("phase")
            common = {"phase", "index", "request_identity_sha256"}
            if phase == "CreateIntent":
                check(
                    set(event) == common | {"identity"}
                    and event["identity"] == self.descriptors[index]
                    and not state["create_intent"]
                    and not any(value["delete_intent"] for value in states)
                    and index == sum(value["current"] is not None for value in states)
                    and all(value["current"] is not None for value in states[:index])
                    and (
                        index != SESSION_INDEX
                        or (
                            states[STAGE_INDEX]["terminal"] is not None
                            and states[STAGE_INDEX]["terminal"]["accepted"] is True
                        )
                    ),
                    "LiveSessionLifecycleJournalCorrupt",
                )
                state["create_intent"] = True
            elif phase == "CreateResponse":
                check(
                    set(event) == common | {"response"}
                    and state["create_intent"]
                    and state["response"] is None
                    and event["response"]["kind"] == self.descriptors[index]["kind"]
                    and event["response"]["namespace"] == self.descriptors[index]["namespace"]
                    and event["response"]["name"] == self.descriptors[index]["name"],
                    "LiveSessionLifecycleJournalCorrupt",
                )
                _uuid(event["response"].get("uid"), "LiveSessionLifecycleJournalCorrupt")
                state["response"] = event["response"]
            elif phase == "CreateCurrent":
                check(
                    set(event) == common | {"uid", "target_snapshot_digest"}
                    and state["response"] is not None
                    and state["current"] is None
                    and event["uid"] == state["response"]["uid"]
                    and _is_digest(event["target_snapshot_digest"]),
                    "LiveSessionLifecycleJournalCorrupt",
                )
                state["current"] = {
                    "uid": event["uid"],
                    "target_snapshot_digest": event["target_snapshot_digest"],
                }
            elif phase in {"StageTerminal", "SessionTerminal"}:
                expected_index = STAGE_INDEX if phase == "StageTerminal" else SESSION_INDEX
                check(
                    index == expected_index
                    and set(event) == common | {"uid", "evidence"}
                    and state["current"] is not None
                    and state["terminal"] is None
                    and event["uid"] == state["current"]["uid"]
                    and type(event["evidence"]) is dict
                    and type(event["evidence"].get("accepted")) is bool,
                    "LiveSessionLifecycleJournalCorrupt",
                )
                state["terminal"] = event["evidence"]
            elif phase == "UnknownCreateQuarantineIntent":
                check(
                    set(event)
                    == common
                    | {
                        "uid",
                        "target_snapshot_digest",
                        "delete_options_digest",
                        "containment_only",
                    }
                    and state["create_intent"]
                    and state["response"] is None
                    and state["current"] is None
                    and state["quarantine_intent"] is None
                    and sum(
                        value["create_intent"] and value["response"] is None for value in states
                    )
                    == 1
                    and _is_digest(event["target_snapshot_digest"])
                    and event["delete_options_digest"] == digest(_delete_options(event["uid"]))
                    and event["containment_only"] is True,
                    "LiveSessionLifecycleJournalCorrupt",
                )
                _uuid(event["uid"], "LiveSessionLifecycleJournalCorrupt")
                state["quarantine_intent"] = {
                    "uid": event["uid"],
                    "target_snapshot_digest": event["target_snapshot_digest"],
                }
            elif phase == "UnknownCreateQuarantineReply":
                check(
                    set(event) == common | {"uid", "status", "reply_kind"}
                    and state["quarantine_intent"] is not None
                    and state["quarantine_reply"] is None
                    and event["uid"] == state["quarantine_intent"]["uid"]
                    and event["status"] in {200, 202}
                    and event["reply_kind"] in {"Status", "Object"},
                    "LiveSessionLifecycleJournalCorrupt",
                )
                state["quarantine_reply"] = {
                    "status": event["status"],
                    "reply_kind": event["reply_kind"],
                }
            elif phase == "UnknownCreateQuarantineAbsence":
                check(
                    set(event) == common | {"uid", "target_snapshot_digest", "containment_only"}
                    and state["quarantine_intent"] is not None
                    and state["quarantine_absence"] is None
                    and event["uid"] == state["quarantine_intent"]["uid"]
                    and _is_digest(event["target_snapshot_digest"])
                    and event["containment_only"] is True,
                    "LiveSessionLifecycleJournalCorrupt",
                )
                state["quarantine_absence"] = {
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
                    set(event) == common | {"uid", "delete_options_digest"}
                    and all(
                        not value["create_intent"]
                        or value["current"] is not None
                        or value["quarantine_absence"] is not None
                        for value in states
                    )
                    and remaining
                    and index == max(remaining)
                    and state["current"] is not None
                    and event["uid"] == state["current"]["uid"]
                    and event["delete_options_digest"] == digest(_delete_options(event["uid"]))
                    and not state["delete_intent"],
                    "LiveSessionLifecycleJournalCorrupt",
                )
                state["delete_intent"] = True
            elif phase == "DeleteReply":
                check(
                    set(event) == common | {"uid", "status", "reply_kind"}
                    and state["delete_intent"]
                    and state["delete_reply"] is None
                    and event["uid"] == state["current"]["uid"]
                    and event["status"] in {200, 202}
                    and event["reply_kind"] in {"Status", "Object"},
                    "LiveSessionLifecycleJournalCorrupt",
                )
                state["delete_reply"] = {
                    "status": event["status"],
                    "reply_kind": event["reply_kind"],
                }
            elif phase == "DeleteAbsence":
                check(
                    set(event)
                    == common
                    | {"uid", "target_snapshot_digest", "api_snapshot_only", "children_absent"}
                    and state["delete_intent"]
                    and state["absence"] is None
                    and event["uid"] == state["current"]["uid"]
                    and _is_digest(event["target_snapshot_digest"])
                    and event["api_snapshot_only"] is True
                    and type(event["children_absent"]) is bool
                    and (index != STAGE_INDEX or event["children_absent"]),
                    "LiveSessionLifecycleJournalCorrupt",
                )
                state["absence"] = {
                    "uid": event["uid"],
                    "target_snapshot_digest": event["target_snapshot_digest"],
                    "children_absent": event["children_absent"],
                }
            else:
                raise ValueError("LiveSessionLifecycleJournalCorrupt")
            previous = event_hash
        return states, previous

    def _transaction(self, callback):
        self.c.execute("BEGIN IMMEDIATE")
        try:
            result = callback()
            self.c.commit()
            return result
        except BaseException:
            self.c.rollback()
            raise

    def begin_create(self, index, *, expected_event_head=None):
        check(not self.read_only, "LiveSessionLifecycleReadOnly")

        def write():
            states, head = self._validate()
            if expected_event_head is not None:
                check(head == expected_event_head, "LiveSessionLifecycleHeadChanged")
            state = states[index]
            if state["create_intent"]:
                if state["current"] is not None:
                    return "AlreadyRecorded"
                return (
                    "CreateCurrentUnconfirmed"
                    if state["response"] is not None
                    else "UnknownCreateOutcome"
                )
            check(
                index == sum(value["current"] is not None for value in states)
                and all(value["current"] is not None for value in states[:index])
                and not any(value["delete_intent"] for value in states)
                and (
                    index != SESSION_INDEX
                    or (
                        states[STAGE_INDEX]["terminal"] is not None
                        and states[STAGE_INDEX]["terminal"]["accepted"] is True
                    )
                ),
                "LiveSessionLifecycleCreateOrderOrStageNotAccepted",
            )
            self._append(
                {
                    "phase": "CreateIntent",
                    "index": index,
                    "request_identity_sha256": self.descriptors[index]["request_identity_sha256"],
                    "identity": self.descriptors[index],
                },
                head,
            )
            return "IntentDurable"

        return self._transaction(write)

    def record_create_response(self, index, response):
        check(not self.read_only, "LiveSessionLifecycleReadOnly")
        safe = _safe_response(self.plan[index], response)

        def write():
            states, head = self._validate()
            state = states[index]
            check(state["create_intent"], "LiveSessionLifecycleCreateIntentRequired")
            if state["response"] is not None:
                check(state["response"] == safe, "LiveSessionLifecycleCreateResponseConflict")
                return "AlreadyRecorded"
            self._append(
                {
                    "phase": "CreateResponse",
                    "index": index,
                    "request_identity_sha256": self.descriptors[index]["request_identity_sha256"],
                    "response": safe,
                },
                head,
            )
            return "ResponseDurable"

        return self._transaction(write)

    def record_create_current(self, index, uid, target_snapshot_digest):
        check(not self.read_only, "LiveSessionLifecycleReadOnly")
        _uuid(uid, "LiveSessionLifecycleCurrentInvalid")
        check(_is_digest(target_snapshot_digest), "LiveSessionLifecycleCurrentInvalid")

        def write():
            states, head = self._validate()
            state = states[index]
            check(
                state["response"] is not None and state["response"]["uid"] == uid,
                "LiveSessionLifecycleCreateResponseRequired",
            )
            value = {"uid": uid, "target_snapshot_digest": target_snapshot_digest}
            if state["current"] is not None:
                check(state["current"] == value, "LiveSessionLifecycleCurrentConflict")
                return "AlreadyRecorded"
            self._append(
                {
                    "phase": "CreateCurrent",
                    "index": index,
                    "request_identity_sha256": self.descriptors[index]["request_identity_sha256"],
                    **value,
                },
                head,
            )
            return "CurrentDurable"

        return self._transaction(write)

    def record_terminal(self, index, uid, evidence, *, expected_event_head=None):
        check(not self.read_only, "LiveSessionLifecycleReadOnly")
        check(index in {STAGE_INDEX, SESSION_INDEX}, "LiveSessionLifecycleTerminalInvalid")

        def write():
            states, head = self._validate()
            if expected_event_head is not None:
                check(head == expected_event_head, "LiveSessionLifecycleHeadChanged")
            state = states[index]
            check(
                state["current"] is not None
                and state["current"]["uid"] == uid
                and state["terminal"] is None,
                "LiveSessionLifecycleTerminalStateInvalid",
            )
            self._append(
                {
                    "phase": "StageTerminal" if index == STAGE_INDEX else "SessionTerminal",
                    "index": index,
                    "request_identity_sha256": self.descriptors[index]["request_identity_sha256"],
                    "uid": uid,
                    "evidence": evidence,
                },
                head,
            )
            return "TerminalDurable"

        return self._transaction(write)

    def begin_unknown_quarantine(
        self, index, uid, target_snapshot_digest, *, expected_event_head=None
    ):
        check(not self.read_only, "LiveSessionLifecycleReadOnly")
        _uuid(uid, "LiveSessionLifecycleQuarantineInvalid")
        check(_is_digest(target_snapshot_digest), "LiveSessionLifecycleQuarantineInvalid")

        def write():
            states, head = self._validate()
            if expected_event_head is not None:
                check(head == expected_event_head, "LiveSessionLifecycleHeadChanged")
            state = states[index]
            check(
                state["create_intent"]
                and state["response"] is None
                and state["current"] is None
                and sum(value["create_intent"] and value["response"] is None for value in states)
                == 1,
                "LiveSessionLifecycleQuarantineStateInvalid",
            )
            if state["quarantine_intent"] is not None:
                check(
                    state["quarantine_intent"]["uid"] == uid,
                    "LiveSessionLifecycleQuarantineUIDChanged",
                )
                return "RetrySameUIDAllowed"
            self._append(
                {
                    "phase": "UnknownCreateQuarantineIntent",
                    "index": index,
                    "request_identity_sha256": self.descriptors[index]["request_identity_sha256"],
                    "uid": uid,
                    "target_snapshot_digest": target_snapshot_digest,
                    "delete_options_digest": digest(_delete_options(uid)),
                    "containment_only": True,
                },
                head,
            )
            return "IntentDurable"

        return self._transaction(write)

    def record_unknown_quarantine_reply(self, index, uid, status, reply_kind):
        check(not self.read_only, "LiveSessionLifecycleReadOnly")

        def write():
            states, head = self._validate()
            state = states[index]
            check(
                state["quarantine_intent"] is not None and state["quarantine_intent"]["uid"] == uid,
                "LiveSessionLifecycleQuarantineIntentRequired",
            )
            value = {"status": status, "reply_kind": reply_kind}
            if state["quarantine_reply"] is not None:
                check(
                    state["quarantine_reply"] == value,
                    "LiveSessionLifecycleQuarantineReplyConflict",
                )
                return "AlreadyRecorded"
            self._append(
                {
                    "phase": "UnknownCreateQuarantineReply",
                    "index": index,
                    "request_identity_sha256": self.descriptors[index]["request_identity_sha256"],
                    "uid": uid,
                    **value,
                },
                head,
            )
            return "ReplyDurable"

        return self._transaction(write)

    def record_unknown_quarantine_absence(self, index, uid, target_snapshot_digest):
        check(not self.read_only, "LiveSessionLifecycleReadOnly")
        check(_is_digest(target_snapshot_digest), "LiveSessionLifecycleQuarantineInvalid")

        def write():
            states, head = self._validate()
            state = states[index]
            check(
                state["quarantine_intent"] is not None and state["quarantine_intent"]["uid"] == uid,
                "LiveSessionLifecycleQuarantineIntentRequired",
            )
            if state["quarantine_absence"] is not None:
                return "AlreadyRecorded"
            self._append(
                {
                    "phase": "UnknownCreateQuarantineAbsence",
                    "index": index,
                    "request_identity_sha256": self.descriptors[index]["request_identity_sha256"],
                    "uid": uid,
                    "target_snapshot_digest": target_snapshot_digest,
                    "containment_only": True,
                },
                head,
            )
            return "AbsenceDurable"

        return self._transaction(write)

    def begin_delete(self, index, *, expected_event_head=None):
        check(not self.read_only, "LiveSessionLifecycleReadOnly")

        def write():
            states, head = self._validate()
            if expected_event_head is not None:
                check(head == expected_event_head, "LiveSessionLifecycleHeadChanged")
            check(
                all(
                    not value["create_intent"]
                    or value["response"] is not None
                    or value["quarantine_absence"] is not None
                    for value in states
                ),
                "LiveSessionLifecycleUnknownCreateOutcome",
            )
            check(
                all(not value["response"] or value["current"] is not None for value in states),
                "LiveSessionLifecycleCreateCurrentUnconfirmed",
            )
            remaining = [
                position
                for position, value in enumerate(states)
                if value["current"] is not None and value["absence"] is None
            ]
            check(remaining and index == max(remaining), "LiveSessionLifecycleDeleteOrder")
            state = states[index]
            if state["delete_intent"]:
                return "RetrySameUIDAllowed"
            uid = state["current"]["uid"]
            self._append(
                {
                    "phase": "DeleteIntent",
                    "index": index,
                    "request_identity_sha256": self.descriptors[index]["request_identity_sha256"],
                    "uid": uid,
                    "delete_options_digest": digest(_delete_options(uid)),
                },
                head,
            )
            return "IntentDurable"

        return self._transaction(write)

    def record_delete_reply(self, index, uid, status, reply_kind):
        check(not self.read_only, "LiveSessionLifecycleReadOnly")

        def write():
            states, head = self._validate()
            state = states[index]
            check(
                state["delete_intent"] and state["current"]["uid"] == uid,
                "LiveSessionLifecycleDeleteIntentRequired",
            )
            value = {"status": status, "reply_kind": reply_kind}
            if state["delete_reply"] is not None:
                check(state["delete_reply"] == value, "LiveSessionLifecycleDeleteReplyConflict")
                return "AlreadyRecorded"
            self._append(
                {
                    "phase": "DeleteReply",
                    "index": index,
                    "request_identity_sha256": self.descriptors[index]["request_identity_sha256"],
                    "uid": uid,
                    **value,
                },
                head,
            )
            return "ReplyDurable"

        return self._transaction(write)

    def record_absence(
        self, index, uid, target_snapshot_digest, *, children_absent, expected_event_head=None
    ):
        check(not self.read_only, "LiveSessionLifecycleReadOnly")

        def write():
            states, head = self._validate()
            if expected_event_head is not None:
                check(head == expected_event_head, "LiveSessionLifecycleHeadChanged")
            state = states[index]
            check(
                state["delete_intent"]
                and state["current"]["uid"] == uid
                and (index != STAGE_INDEX or children_absent is True),
                "LiveSessionLifecycleDeleteIntentRequired",
            )
            if state["absence"] is not None:
                return "AlreadyRecorded"
            self._append(
                {
                    "phase": "DeleteAbsence",
                    "index": index,
                    "request_identity_sha256": self.descriptors[index]["request_identity_sha256"],
                    "uid": uid,
                    "target_snapshot_digest": target_snapshot_digest,
                    "api_snapshot_only": True,
                    "children_absent": children_absent,
                },
                head,
            )
            return "AbsenceDurable"

        return self._transaction(write)

    def cleanup_plan(self):
        states, _head = self._validate()
        check(
            all(
                not value["create_intent"]
                or value["response"] is not None
                or value["quarantine_absence"] is not None
                for value in states
            ),
            "LiveSessionLifecycleUnknownCreateOutcome",
        )
        check(
            all(not value["response"] or value["current"] is not None for value in states),
            "LiveSessionLifecycleCreateCurrentUnconfirmed",
        )
        session = states[SESSION_INDEX]
        if session["current"] is not None and session["absence"] is None:
            check(
                session["terminal"] is not None
                and (
                    session["terminal"].get("coordinator_restore_reported") is True
                    or session["terminal"].get("recovery_restore_verified") is True
                ),
                "LiveSessionLifecycleSessionRestoreReportRequired",
            )
        return [
            {
                **self.descriptors[index],
                "uid": states[index]["current"]["uid"],
                "path": _path(self.plan[index]),
                "delete_options": _delete_options(states[index]["current"]["uid"]),
                "delete_intent": states[index]["delete_intent"],
            }
            for index in reversed(range(len(states)))
            if states[index]["current"] is not None and states[index]["absence"] is None
        ]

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
        quarantined_unknown = [
            {
                **self.descriptors[index],
                "uid": state["quarantine_intent"]["uid"],
                "absent": state["quarantine_absence"] is not None,
            }
            for index, state in enumerate(states)
            if state["quarantine_intent"] is not None
        ]
        unconfirmed = any(
            state["response"] is not None and state["current"] is None for state in states
        )
        unknown_delete = any(
            state["delete_intent"] and state["absence"] is None for state in states
        )
        stage = states[STAGE_INDEX]["terminal"]
        session = states[SESSION_INDEX]["terminal"]
        api_cleanup = (
            bool(created)
            and not unknown_create
            and not unconfirmed
            and all(row["absent"] for row in created)
        )
        return {
            "contract": CONTRACT,
            "attempt_id": self.header["attempt_id"],
            "source_id": self.header["source_id"],
            "redacted_plan_sha256": self.header["redacted_plan_sha256"],
            "event_head": head,
            "created": created,
            "created_count": len(created),
            "plan_fully_created": len(created) == len(self.plan),
            "stage_terminal": stage,
            "stage_accepted": stage is not None and stage["accepted"] is True,
            "session_terminal": session,
            "session_api_terminal_success": session is not None and session["accepted"] is True,
            "unknown_create_outcome": unknown_create,
            "unknown_create_quarantined": bool(quarantined_unknown)
            and all(row["absent"] for row in quarantined_unknown),
            "quarantined_unknown": quarantined_unknown,
            "unconfirmed_create_current": unconfirmed,
            "unknown_delete_outcome": unknown_delete,
            "api_objects_cleanup_complete": api_cleanup,
            "host_source_cleanup_verified": False,
            "socket_restore_verified": bool(
                session is not None and session.get("recovery_restore_verified") is True
            ),
            "runtime_synchronized_verified": False,
            "allocation_or_fence_authority": False,
            "physical_or_gpu_release_verified": False,
            "accounting_or_credit_authority": False,
        }

    def write_receipt(self, path):
        snapshot = self.snapshot()
        check(
            snapshot["api_objects_cleanup_complete"] is True
            and snapshot["unknown_create_outcome"] is False
            and snapshot["unconfirmed_create_current"] is False
            and snapshot["unknown_delete_outcome"] is False,
            "LiveSessionLifecycleCleanupIncomplete",
        )
        receipt = {"contract": RECEIPT_CONTRACT, "header": self.header, "snapshot": snapshot}
        path = Path(path)
        check(
            path.is_absolute() and path.parent == self.directory,
            "LiveSessionLifecycleReceiptPathInvalid",
        )
        raw = canonical(receipt) + b"\n"
        descriptor = os.open(
            path,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
            0o600,
        )
        try:
            offset = 0
            while offset < len(raw):
                written = os.write(descriptor, raw[offset:])
                check(written > 0, "LiveSessionLifecycleReceiptWriteFailed")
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

    def write_quarantine_receipt(self, path):
        snapshot = self.snapshot()
        check(
            snapshot["unknown_create_outcome"] is True
            and snapshot["unknown_create_quarantined"] is True
            and len(snapshot["quarantined_unknown"]) == 1
            and all(row["absent"] for row in snapshot["created"])
            and snapshot["unconfirmed_create_current"] is False
            and snapshot["unknown_delete_outcome"] is False,
            "LiveSessionLifecycleQuarantineIncomplete",
        )
        receipt = {
            "contract": QUARANTINE_RECEIPT_CONTRACT,
            "header": self.header,
            "snapshot": snapshot,
            "lifecycle_accepted": False,
            "containment_complete": True,
            "unknown_create_adopted": False,
            "host_source_cleanup_verified": False,
            "socket_restore_verified": False,
            "physical_or_gpu_release_verified": False,
            "accounting_or_credit_authority": False,
        }
        path = Path(path)
        check(
            path.is_absolute() and path.parent == self.directory,
            "LiveSessionLifecycleReceiptPathInvalid",
        )
        raw = canonical(receipt) + b"\n"
        descriptor = os.open(
            path,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
            0o600,
        )
        try:
            offset = 0
            while offset < len(raw):
                written = os.write(descriptor, raw[offset:])
                check(written > 0, "LiveSessionLifecycleReceiptWriteFailed")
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


def _target_snapshot(api, target, expected_runtime, *, require_verified=True, cleanup_only=False):
    if require_verified:
        check(
            getattr(api, "scope_verified", False) is True,
            "LiveSessionLifecycleTransportUnverified",
        )
    check(
        getattr(api, "scope", None)
        == {key: target[key] for key in ("context", "server", "ca_sha256")},
        "LiveSessionLifecycleTransportScopeMismatch",
    )
    architecture = target_architecture(target)
    cluster = api.request("GET", "/api/v1/namespaces/kube-system")
    system = api.request("GET", "/api/v1/namespaces/" + target["system_namespace"])
    trial_absent = False
    try:
        trial = api.request("GET", "/api/v1/namespaces/" + target["trial_namespace"])
    except KubernetesError as error:
        if not cleanup_only or error.status != 404:
            raise
        trial = None
        trial_absent = True
    node = api.request("GET", "/api/v1/nodes/" + target["node"])
    try:
        for row, name, uid in (
            (cluster, "kube-system", target["cluster_uid"]),
            (system, target["system_namespace"], target["system_namespace_uid"]),
        ):
            check(
                row["kind"] == "Namespace"
                and row["metadata"]["name"] == name
                and row["metadata"]["uid"] == uid
                and row["metadata"].get("deletionTimestamp") is None,
                "LiveSessionLifecycleTargetChanged",
            )
        check(trial is not None or trial_absent, "LiveSessionLifecycleTargetChanged")
        if not trial_absent:
            check(
                trial["kind"] == "Namespace"
                and trial["metadata"]["name"] == target["trial_namespace"]
                and trial["metadata"]["uid"] == target["trial_namespace_uid"]
                and (cleanup_only or trial["metadata"].get("deletionTimestamp") is None),
                "LiveSessionLifecycleTargetChanged",
            )
        conditions = {value["type"]: value["status"] for value in node["status"]["conditions"]}
        runtime = node["status"]["nodeInfo"]["containerRuntimeVersion"]
        check(
            node["kind"] == "Node"
            and node["metadata"]["name"] == target["node"]
            and node["metadata"]["uid"] == target["node_uid"]
            and node["status"]["nodeInfo"]["bootID"] == target["boot_id"]
            and node["status"]["nodeInfo"]["architecture"] == architecture
            and node["metadata"].get("deletionTimestamp") is None
            and node.get("spec", {}).get("unschedulable") is not True
            and conditions.get("Ready") == "True"
            and all(
                conditions.get(name) == "False"
                for name in ("MemoryPressure", "DiskPressure", "PIDPressure")
            )
            and runtime == expected_runtime,
            "LiveSessionLifecycleTargetChanged",
        )
    except (KeyError, TypeError) as error:
        raise ValueError("LiveSessionLifecycleTargetChanged") from error
    safe = {
        "cluster_uid": target["cluster_uid"],
        "system_namespace_uid": target["system_namespace_uid"],
        "trial_namespace_uid": target["trial_namespace_uid"],
        "node_uid": target["node_uid"],
        "boot_id": target["boot_id"],
        "runtime": runtime,
        "ready": True,
        "pressure": False,
    }
    if target.get("contract") == "gpu-platform-nri-s1-pilot-target/v3":
        safe["architecture"] = architecture
    if cleanup_only:
        # Only known-UID API cleanup and its terminal read may outlive the workload namespace.
        # Live Ready, creation, host recovery and authority checks keep their own scope.
        safe["trial_namespace_state"] = (
            "Absent"
            if trial is None
            else "Deleting"
            if trial["metadata"].get("deletionTimestamp") is not None
            else "Current"
        )
        safe["cleanup_only"] = True
    return safe, digest(safe)


def verify_transport_target(api, target, expected_runtime, *, cleanup_only=False):
    check(
        getattr(api, "scope_verified", None) is False,
        "LiveSessionLifecycleTransportAlreadyVerified",
    )
    first, first_digest = _target_snapshot(
        api, target, expected_runtime, require_verified=False, cleanup_only=cleanup_only
    )
    second, second_digest = _target_snapshot(
        api, target, expected_runtime, require_verified=False, cleanup_only=cleanup_only
    )
    check(first == second and first_digest == second_digest, "LiveSessionLifecycleTargetChanged")
    api.scope_verified = True
    return {
        "target_snapshot_digest": second_digest,
        "two_equal_target_snapshots": True,
        "transport_scope_verified": True,
        "mutation_authorized": False,
    }


def _resource(item):
    return {
        "ServiceAccount": ("", "serviceaccounts"),
        "Secret": ("", "secrets"),
        "ClusterRole": ("rbac.authorization.k8s.io", "clusterroles"),
        "ClusterRoleBinding": ("rbac.authorization.k8s.io", "clusterrolebindings"),
        "NetworkPolicy": ("networking.k8s.io", "networkpolicies"),
        "Job": ("batch", "jobs"),
        "Pod": ("", "pods"),
    }[item["kind"]]


def _authority(
    api,
    expected_subject,
    *,
    verb,
    item=None,
    resource=None,
    namespace=None,
    subresource=None,
):
    who = api.request(
        "POST",
        SELF_SUBJECT_REVIEW,
        {"apiVersion": "authentication.k8s.io/v1", "kind": "SelfSubjectReview"},
    )
    check(
        who.get("apiVersion") == "authentication.k8s.io/v1"
        and who.get("kind") == "SelfSubjectReview"
        and who.get("status", {}).get("userInfo", {}).get("username") == expected_subject,
        "LiveSessionLifecycleSubjectChanged",
    )
    if item is not None:
        group, resource_name = _resource(item)
        namespace = item["metadata"].get("namespace")
        name = item["metadata"]["name"] if verb in {"get", "delete"} else None
    else:
        group, resource_name = resource
        name = None
    attributes = {"group": group, "resource": resource_name, "verb": verb}
    if namespace is not None:
        attributes["namespace"] = namespace
    if name is not None:
        attributes["name"] = name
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
    check(
        review.get("apiVersion") == "authorization.k8s.io/v1"
        and review.get("kind") == "SelfSubjectAccessReview",
        "LiveSessionLifecycleAccessDenied",
    )
    returned = review.get("spec", {}).get("resourceAttributes")
    if type(returned) is dict:
        returned = dict(returned)
        returned.setdefault("group", "")
    check(
        returned == attributes
        and review.get("status", {}).get("allowed") is True
        and review.get("status", {}).get("denied") is not True
        and not review.get("status", {}).get("evaluationError"),
        "LiveSessionLifecycleAccessDenied",
    )


def _get_optional(api, item):
    try:
        return api.request("GET", _path(item))
    except KubernetesError as error:
        if error.status == 404:
            return None
        raise


def _inventory(api, journal, states, *, pending=None):
    pending = pending or {}
    for index, item in enumerate(journal.plan):
        current = _get_optional(api, item)
        state = states[index]
        uid = pending.get(index)
        if uid is None and state["current"] is not None:
            uid = state["current"]["uid"]
        if uid is None or state["absence"] is not None:
            check(current is None, "LiveSessionLifecycleNameConflict")
            continue
        if current is None and state["delete_intent"] and state["delete_reply"] is not None:
            continue
        safe = _safe_response(item, current, allow_deleting=state["delete_intent"])
        check(safe["uid"] == uid, "LiveSessionLifecycleUIDChanged")


def _current_plan(journal):
    plan, receipt, descriptors = _load_plan(journal.plan_directory, journal.options)
    check(
        descriptors == journal.descriptors
        and digest(receipt) == journal.header["plan_receipt_sha256"],
        "LiveSessionLifecyclePlanChanged",
    )
    return plan


def create_next_object(
    api, journal, *, expected_subject, expected_event_head=None, submit_stage=None
):
    check(
        expected_subject == journal.header["expected_subject"], "LiveSessionLifecycleSubjectChanged"
    )
    plan = _current_plan(journal)
    states, _head = journal._validate()
    check(
        not any(value["create_intent"] and value["response"] is None for value in states),
        "LiveSessionLifecycleUnknownCreateOutcome",
    )
    check(
        not any(value["response"] is not None and value["current"] is None for value in states),
        "LiveSessionLifecycleCreateCurrentUnconfirmed",
    )
    index = sum(value["current"] is not None for value in states)
    check(index < len(plan), "LiveSessionLifecycleCreateComplete")
    if index == SESSION_INDEX:
        check(
            states[STAGE_INDEX]["terminal"] is not None
            and states[STAGE_INDEX]["terminal"]["accepted"] is True,
            "LiveSessionLifecycleStageNotAccepted",
        )
    before, before_digest = _target_snapshot(api, journal.target, journal.expected_runtime)
    _inventory(api, journal, states)
    item = plan[index]
    if submit_stage is None:
        _authority(api, expected_subject, verb="create", item=item)
    else:
        check(index == STAGE_INDEX and item["kind"] == "Job", "DelegatedStageExpected")
    check(
        journal.begin_create(index, expected_event_head=expected_event_head) == "IntentDurable",
        "LiveSessionLifecycleCreateIntentNotNew",
    )
    response = (
        api.request("POST", _collection_path(item), item)
        if submit_stage is None
        else submit_stage(item)
    )
    check(
        journal.record_create_response(index, response) == "ResponseDurable",
        "LiveSessionLifecycleCreateResponseNotNew",
    )
    current = api.request("GET", _path(item))
    safe = _safe_response(item, current)
    response_safe = _safe_response(item, response)
    check(safe["uid"] == response_safe["uid"], "LiveSessionLifecycleCreateCurrentChanged")
    after, after_digest = _target_snapshot(api, journal.target, journal.expected_runtime)
    check(before == after and before_digest == after_digest, "LiveSessionLifecycleTargetChanged")
    check(
        journal.record_create_current(index, safe["uid"], after_digest) == "CurrentDurable",
        "LiveSessionLifecycleCreateCurrentNotNew",
    )
    return {
        "index": index,
        "kind": item["kind"],
        "name": item["metadata"]["name"],
        "uid": safe["uid"],
        "event_head": journal.snapshot()["event_head"],
        "cluster_object_current": True,
        "host_mutation_verified": False,
        "accounting_or_credit_authority": False,
    }


def reconcile_create_response(api, journal, *, expected_subject, expected_event_head=None):
    check(
        expected_subject == journal.header["expected_subject"],
        "LiveSessionLifecycleSubjectChanged",
    )
    _current_plan(journal)
    states, _head = journal._validate()
    check(
        not any(value["create_intent"] and value["response"] is None for value in states),
        "LiveSessionLifecycleUnknownCreateOutcome",
    )
    pending = [
        index
        for index, state in enumerate(states)
        if state["response"] is not None and state["current"] is None
    ]
    check(len(pending) == 1, "LiveSessionLifecycleNoCreateResponseToReconcile")
    index = pending[0]
    uid = states[index]["response"]["uid"]
    before, before_digest = _target_snapshot(api, journal.target, journal.expected_runtime)
    _authority(api, expected_subject, verb="get", item=journal.plan[index])
    _inventory(api, journal, states, pending={index: uid})
    after, after_digest = _target_snapshot(api, journal.target, journal.expected_runtime)
    check(before == after and before_digest == after_digest, "LiveSessionLifecycleTargetChanged")
    if expected_event_head is not None:
        check(
            expected_event_head == journal.snapshot()["event_head"],
            "LiveSessionLifecycleHeadChanged",
        )
    check(
        journal.record_create_current(index, uid, after_digest) == "CurrentDurable",
        "LiveSessionLifecycleCreateCurrentNotNew",
    )
    return {"index": index, "uid": uid, "current_get_reconciled": True}


def quarantine_unknown_create(
    api,
    journal,
    *,
    expected_subject,
    expected_uid,
    expected_event_head=None,
):
    """Contain one exact unknown create without adopting it as a successful create."""
    check(
        expected_subject == journal.header["expected_subject"],
        "LiveSessionLifecycleSubjectChanged",
    )
    _uuid(expected_uid, "LiveSessionLifecycleQuarantineUIDInvalid")
    _current_plan(journal)
    states, _head = journal._validate()
    unknown = [
        index
        for index, state in enumerate(states)
        if state["create_intent"] and state["response"] is None
    ]
    check(len(unknown) == 1, "LiveSessionLifecycleQuarantineStateInvalid")
    index = unknown[0]
    state = states[index]
    item = journal.plan[index]
    if state["quarantine_intent"] is not None:
        check(
            state["quarantine_intent"]["uid"] == expected_uid,
            "LiveSessionLifecycleQuarantineUIDChanged",
        )
    before, before_digest = _target_snapshot(api, journal.target, journal.expected_runtime)
    _authority(api, expected_subject, verb="get", item=item)
    _authority(api, expected_subject, verb="delete", item=item)
    if index == STAGE_INDEX:
        _authority(
            api,
            expected_subject,
            verb="list",
            resource=("", "pods"),
            namespace=journal.target["system_namespace"],
        )
    if index == SESSION_INDEX:
        _authority(
            api,
            expected_subject,
            verb="get",
            resource=("", "pods"),
            namespace=journal.target["system_namespace"],
            subresource="log",
        )
    current_unknown = None
    for position, planned in enumerate(journal.plan):
        current = _get_optional(api, planned)
        if position == index:
            current_unknown = current
        elif states[position]["current"] is not None and states[position]["absence"] is None:
            safe = _safe_response(
                planned,
                current,
                allow_deleting=states[position]["delete_intent"],
            )
            check(
                safe["uid"] == states[position]["current"]["uid"],
                "LiveSessionLifecycleUIDChanged",
            )
        else:
            check(current is None, "LiveSessionLifecycleNameConflict")
    if current_unknown is None:
        check(
            state["quarantine_intent"] is not None,
            "LiveSessionLifecycleQuarantineCurrentRequired",
        )
        children_absent = index != STAGE_INDEX or _children_absent(api, journal)
        if children_absent and state["quarantine_absence"] is None:
            check(
                journal.record_unknown_quarantine_absence(index, expected_uid, before_digest)
                == "AbsenceDurable",
                "LiveSessionLifecycleQuarantineAbsenceNotNew",
            )
        after, after_digest = _target_snapshot(api, journal.target, journal.expected_runtime)
        check(
            before == after and before_digest == after_digest, "LiveSessionLifecycleTargetChanged"
        )
        return {
            "index": index,
            "uid": expected_uid,
            "api_object_absent": True,
            "children_absent": children_absent,
            "delete_request_issued": False,
            "unknown_create_adopted": False,
            "containment_complete": children_absent,
        }
    safe = _safe_response(
        item, current_unknown, allow_deleting=state["quarantine_intent"] is not None
    )
    check(safe["uid"] == expected_uid, "LiveSessionLifecycleQuarantineUIDChanged")
    if index == SESSION_INDEX:
        check(
            _coordinator_final(api, journal, current_unknown) is not None,
            "LiveSessionLifecycleSessionRestoreReportRequired",
        )
    begin = journal.begin_unknown_quarantine(
        index,
        expected_uid,
        before_digest,
        expected_event_head=expected_event_head,
    )
    check(
        begin in {"IntentDurable", "RetrySameUIDAllowed"},
        "LiveSessionLifecycleQuarantineIntentInvalid",
    )
    status, body = api.delete_with_status(_path(item), _delete_options(expected_uid))
    reply_kind = _delete_reply_kind(item, expected_uid, body)
    check(
        journal.record_unknown_quarantine_reply(index, expected_uid, status, reply_kind)
        in {"ReplyDurable", "AlreadyRecorded"},
        "LiveSessionLifecycleQuarantineReplyNotDurable",
    )
    observed = _get_optional(api, item)
    after, after_digest = _target_snapshot(api, journal.target, journal.expected_runtime)
    check(before == after and before_digest == after_digest, "LiveSessionLifecycleTargetChanged")
    children_absent = index != STAGE_INDEX or _children_absent(api, journal)
    absent = observed is None and children_absent
    if absent:
        check(
            journal.record_unknown_quarantine_absence(index, expected_uid, after_digest)
            == "AbsenceDurable",
            "LiveSessionLifecycleQuarantineAbsenceNotNew",
        )
    elif observed is not None:
        check(
            _safe_response(item, observed, allow_deleting=True)["uid"] == expected_uid,
            "LiveSessionLifecycleQuarantineUIDChanged",
        )
    return {
        "index": index,
        "uid": expected_uid,
        "api_object_absent": observed is None,
        "children_absent": children_absent,
        "delete_request_issued": True,
        "delete_reissued": begin == "RetrySameUIDAllowed",
        "unknown_create_adopted": False,
        "containment_complete": absent,
        "host_source_cleanup_verified": False,
        "socket_restore_verified": False,
        "physical_or_gpu_release_verified": False,
    }


def _canonical_image_names(image_ref):
    repository = image_ref.rsplit(":", 1)[0]
    first = repository.split("/", 1)[0]
    names = {image_ref}
    if "/" not in repository:
        names.add("docker.io/library/" + image_ref)
    elif "." not in first and ":" not in first and first != "localhost":
        names.add("docker.io/" + image_ref)
    return names


def _stage_query(journal):
    item = journal.plan[STAGE_INDEX]
    selector = urllib.parse.quote("job-name=" + item["metadata"]["name"], safe="")
    return f"/api/v1/namespaces/{item['metadata']['namespace']}/pods?labelSelector={selector}"


def _stage_pods(api, journal):
    response = api.request("GET", _stage_query(journal))
    check(
        response.get("apiVersion") == "v1"
        and response.get("kind") == "PodList"
        and type(response.get("items")) is list,
        "LiveSessionLifecycleStagePodsInvalid",
    )
    return response["items"]


def observe_stage(api, journal, *, expected_subject, expected_event_head=None):
    check(
        expected_subject == journal.header["expected_subject"],
        "LiveSessionLifecycleSubjectChanged",
    )
    _current_plan(journal)
    states, _head = journal._validate()
    state = states[STAGE_INDEX]
    check(
        state["current"] is not None
        and state["terminal"] is None
        and states[SESSION_INDEX]["current"] is None
        and not state["delete_intent"],
        "LiveSessionLifecycleStageObserveStateInvalid",
    )
    before, before_digest = _target_snapshot(api, journal.target, journal.expected_runtime)
    _authority(api, expected_subject, verb="get", item=journal.plan[STAGE_INDEX])
    _authority(
        api,
        expected_subject,
        verb="list",
        resource=("", "pods"),
        namespace=journal.target["system_namespace"],
    )
    status_receipt = journal.options.get("stage_termination_receipt", False)
    if not status_receipt:
        _authority(
            api,
            expected_subject,
            verb="get",
            resource=("", "pods"),
            namespace=journal.target["system_namespace"],
            subresource="log",
        )
    job = api.request("GET", _path(journal.plan[STAGE_INDEX]))
    safe_job = _safe_response(journal.plan[STAGE_INDEX], job)
    check(safe_job["uid"] == state["current"]["uid"], "LiveSessionLifecycleUIDChanged")
    conditions = {
        value.get("type"): value.get("status")
        for value in job.get("status", {}).get("conditions", [])
    }
    if conditions.get("Complete") != "True" and conditions.get("Failed") != "True":
        after, after_digest = _target_snapshot(api, journal.target, journal.expected_runtime)
        check(
            before == after and before_digest == after_digest, "LiveSessionLifecycleTargetChanged"
        )
        return {
            "terminal_observed": False,
            "event_head": expected_event_head,
            "cluster_mutation_performed": False,
        }
    pods = _stage_pods(api, journal)
    check(len(pods) == 1, "LiveSessionLifecycleStagePodsInvalid")
    pod = pods[0]
    metadata = pod.get("metadata", {})
    owners = metadata.get("ownerReferences", [])
    check(
        any(
            row.get("apiVersion") == "batch/v1"
            and row.get("kind") == "Job"
            and row.get("name") == journal.plan[STAGE_INDEX]["metadata"]["name"]
            and row.get("uid") == state["current"]["uid"]
            and row.get("controller") is True
            for row in owners
        )
        and pod.get("spec", {}).get("nodeName") == journal.target["node"],
        "LiveSessionLifecycleStagePodsInvalid",
    )
    statuses = pod.get("status", {}).get("containerStatuses", [])
    check(
        len(statuses) == 1 and statuses[0].get("name") == "source-stage",
        "LiveSessionLifecycleStagePodsInvalid",
    )
    container = statuses[0]
    terminated = container.get("state", {}).get("terminated", {})
    logs = (
        terminated.get("message", "")
        if status_receipt
        else api.logs_scoped(
            journal.target["system_namespace"], metadata.get("name"), "source-stage"
        )
    )
    check(type(logs) is str and len(logs.encode()) <= 65536, "LiveSessionLifecycleStageLogInvalid")
    lines = [line for line in logs.splitlines() if line]
    try:
        result = json.loads(lines[-1]) if len(lines) == 1 else None
    except json.JSONDecodeError:
        result = None
    accepted = (
        conditions.get("Complete") == "True"
        and job.get("status", {}).get("succeeded") == 1
        and job.get("status", {}).get("failed", 0) == 0
        and pod.get("status", {}).get("phase") == "Succeeded"
        and container.get("image") in _canonical_image_names(journal.header["image_ref"])
        and container.get("imageID") == journal.header["image_id"]
        and container.get("restartCount") == 0
        and terminated.get("exitCode") == 0
        and terminated.get("reason") == "Completed"
        and type(result) is dict
        and result.get("contract") == SOURCE_CONTRACT
        and result.get("source_id") == journal.header["source_id"]
        and result.get("registration_digest") == journal.header["registration_digest"]
        and result.get("journal_directory") == JOURNAL_ROOT + "/" + journal.header["source_id"]
        and result.get("socket_changed") is False
        and result.get("allocation_or_fence_authority") is False
        and result.get("accounting_or_credit_authority") is False
        and result.get("session_prepared") is False
    )
    evidence = {
        "accepted": accepted,
        "job_resource_version": safe_job["resourceVersion"],
        "job_complete": conditions.get("Complete") == "True",
        "job_failed": conditions.get("Failed") == "True",
        "pod_name": metadata.get("name"),
        "pod_uid": _uuid(metadata.get("uid"), "LiveSessionLifecycleStagePodsInvalid"),
        "pod_resource_version": metadata.get("resourceVersion"),
        "pod_phase": pod.get("status", {}).get("phase"),
        "exit_code": terminated.get("exitCode"),
        "reason": terminated.get("reason"),
        "finished_at": terminated.get("finishedAt"),
        "restart_count": container.get("restartCount"),
        "runtime_image_id": container.get("imageID"),
        "log_sha256": hashlib.sha256(logs.encode()).hexdigest(),
        "host_source_stage_reported": accepted,
        "socket_changed": False,
        "allocation_or_fence_authority": False,
        "accounting_or_credit_authority": False,
    }
    after, after_digest = _target_snapshot(api, journal.target, journal.expected_runtime)
    check(before == after and before_digest == after_digest, "LiveSessionLifecycleTargetChanged")
    check(
        journal.record_terminal(
            STAGE_INDEX,
            state["current"]["uid"],
            evidence,
            expected_event_head=expected_event_head,
        )
        == "TerminalDurable",
        "LiveSessionLifecycleStageTerminalNotNew",
    )
    return {"terminal_observed": True, "stage_accepted": accepted, "evidence": evidence}


def _coordinator_final(api, journal, pod, *, require_terminal=True, read_receipt=None):
    init_statuses = pod.get("status", {}).get("initContainerStatuses", [])
    coordinators = [row for row in init_statuses if row.get("name") == "socket-coordinator"]
    check(len(coordinators) <= 1, "LiveSessionLifecycleSessionPodInvalid")
    if not coordinators:
        return None
    coordinator = coordinators[0]
    terminated = coordinator.get("state", {}).get("terminated", {})
    if require_terminal and not terminated:
        return None
    if read_receipt is None:
        logs = api.logs_scoped(
            journal.target["system_namespace"],
            journal.plan[SESSION_INDEX]["metadata"]["name"],
            "socket-coordinator",
        )
    else:
        receipt = read_receipt()
        if receipt is None:
            return None
        logs = canonical(receipt).decode()
    check(
        type(logs) is str and len(logs.encode()) <= 65536,
        "LiveSessionLifecycleCoordinatorLogInvalid",
    )
    lines = [line for line in logs.splitlines() if line]
    try:
        result = json.loads(lines[0]) if len(lines) == 1 else None
    except json.JSONDecodeError:
        result = None
    fields = {
        "contract",
        "attempt_id",
        "source_id",
        "registration_digest",
        "node_uid",
        "boot_id",
        "plan_sha256",
        "decision_sha256",
        "decision",
        "ready_receipt_sha256",
        "lease_event_head",
        "socket_restored",
        "runtime_synchronized",
        "accepted",
        "runtime_authority",
        "allocation_or_fence_authority",
        "gpu_released",
        "accounting_touched",
        "receipt_sha256",
    }
    body = (
        {key: value for key, value in result.items() if key != "receipt_sha256"}
        if type(result) is dict
        else None
    )
    valid = (
        type(result) is dict
        and set(result) == fields
        and result.get("contract") == SOCKET_SESSION_RECEIPT_CONTRACT
        and result.get("attempt_id") == journal.header["attempt_id"]
        and result.get("source_id") == journal.header["source_id"]
        and result.get("registration_digest") == journal.header["registration_digest"]
        and result.get("node_uid") == journal.target["node_uid"]
        and result.get("boot_id") == journal.target["boot_id"]
        and _is_digest(result.get("plan_sha256"))
        and _is_digest(result.get("decision_sha256"))
        and _is_digest(result.get("lease_event_head"))
        and result.get("decision")
        in {"ReadyObserved", "TimedOut", "ApplyOutcomeUnknown", "ReadyInvalid"}
        and result.get("socket_restored") is True
        and type(result.get("accepted")) is bool
        and type(result.get("runtime_synchronized")) is bool
        and result.get("runtime_synchronized") is result.get("accepted")
        and (
            (result.get("accepted") is True and _is_digest(result.get("ready_receipt_sha256")))
            or (result.get("accepted") is False and result.get("ready_receipt_sha256") is None)
        )
        and result.get("runtime_authority") is False
        and result.get("allocation_or_fence_authority") is False
        and result.get("gpu_released") is False
        and result.get("accounting_touched") is False
        and _is_digest(result.get("receipt_sha256"))
        and digest(body) == result.get("receipt_sha256")
        and coordinator.get("image") in _canonical_image_names(journal.header["image_ref"])
        and coordinator.get("imageID") == journal.header["image_id"]
        and type(coordinator.get("restartCount")) is int
        and coordinator.get("restartCount") >= 0
        and (
            (terminated.get("exitCode") == 0 and terminated.get("reason") == "Completed")
            or (not require_terminal and bool(coordinator.get("state", {}).get("running")))
        )
    )
    if not valid:
        return None
    return {"result": result, "status": coordinator, "terminated": terminated, "logs": logs}


def observe_session_ready(
    api, journal, *, expected_subject, expected_event_head=None, read_receipt=None
):
    """Read-only in-flight synchronization barrier, not a terminal/authority fact.

    Unlike ObserveSession, do not wait for the bounded observer to finish before
    the first native Create/Start. Check the original planned Pod UID/spec/image,
    live observer (no restart), and exact coordinator synchronization/restore
    receipt through current GET/log permission. Re-read the same Pod and target
    after the logs; a receipt on its own cannot authorize an effect. The caller
    still freshly rechecks its actual user group/member and source identities.
    """
    check(
        expected_subject == journal.header["expected_subject"], "LiveSessionLifecycleSubjectChanged"
    )
    _current_plan(journal)
    states, head = journal._validate()
    check(expected_event_head == head, "LiveSessionLifecycleHeadChanged")
    state = states[SESSION_INDEX]
    check(
        state["current"] is not None and state["terminal"] is None and not state["delete_intent"],
        "LiveSessionLifecycleSessionObserveStateInvalid",
    )
    before, before_digest = _target_snapshot(api, journal.target, journal.expected_runtime)
    item = journal.plan[SESSION_INDEX]
    _authority(api, expected_subject, verb="get", item=item)
    if read_receipt is None:
        _authority(
            api,
            expected_subject,
            verb="get",
            resource=("", "pods"),
            namespace=journal.target["system_namespace"],
            subresource="log",
        )

    def live(pod):
        safe = _safe_response(item, pod)
        check(safe["uid"] == state["current"]["uid"], "LiveSessionLifecycleUIDChanged")
        statuses = pod.get("status", {}).get("containerStatuses", [])
        if pod.get("status", {}).get("phase") != "Running" or len(statuses) != 1:
            return False
        row = statuses[0]
        return (
            row.get("name") == "observer"
            and row.get("image") in _canonical_image_names(journal.header["image_ref"])
            and row.get("imageID") == journal.header["image_id"]
            and type(row.get("restartCount")) is int
            and row["restartCount"] == 0
            and row.get("ready") is True
            and type(row.get("state", {}).get("running")) is dict
            and bool(row["state"]["running"])
            and type(row.get("containerID")) is str
            and row["containerID"].startswith("containerd://")
            and bool(row["containerID"].removeprefix("containerd://"))
        )

    pod = api.request("GET", _path(item))
    active = live(pod)
    if active and read_receipt is not None:
        report = _coordinator_final(
            api, journal, pod, require_terminal=False, read_receipt=read_receipt
        )
    else:
        report = _coordinator_final(api, journal, pod, require_terminal=False) if active else None
    ready = (
        active
        and report is not None
        and report["result"]["accepted"] is True
        and report["result"]["decision"] == "ReadyObserved"
    )
    current = api.request("GET", _path(item))
    # Ignore kubelet heartbeat/resourceVersion churn, not container restart or UID/spec drift.
    current_active = live(current)
    ready = (
        ready
        and current_active
        and (
            pod.get("status", {}).get("containerStatuses")
            == current.get("status", {}).get("containerStatuses")
        )
    )
    after, after_digest = _target_snapshot(api, journal.target, journal.expected_runtime)
    check(before == after and before_digest == after_digest, "LiveSessionLifecycleTargetChanged")
    check(journal.snapshot()["event_head"] == head, "LiveSessionLifecycleHeadChanged")
    # A bounded observer that has actually exited cannot become the original
    # live Ready barrier later. Do not consume further preparation rounds as
    # Pending, including the interval where the sidecar keeps Pod phase Running.
    # This is a deny-only diagnostic: ordinary ObserveSession/socket recovery
    # retains its independent terminal/restore checks and immutable journal.
    status = current.get("status", {})
    primary = [r for r in status.get("containerStatuses", []) if r.get("name") == "observer"]
    ended = primary[0].get("state", {}).get("terminated") if len(primary) == 1 else None
    phase = status.get("phase")
    if phase in {"Succeeded", "Failed"} or isinstance(ended, dict) and ended:
        exit_code = ended.get("exitCode") if isinstance(ended, dict) else None
        raise ObserverExitedBeforeReady(
            state["current"]["uid"], phase, exit_code if type(exit_code) is int else None
        )
    return dict(
        observer_ready=bool(ready),
        pod_uid=state["current"]["uid"],
        source_id=journal.header["source_id"],
        registration_digest=journal.header["registration_digest"],
        node_uid=journal.target["node_uid"],
        boot_id=journal.target["boot_id"],
        event_head=head,
        ready_receipt_sha256=report["result"]["ready_receipt_sha256"]
        if ready and report is not None
        else None,
        socket_plan_sha256=report["result"]["plan_sha256"]
        if ready and report is not None
        else None,
        terminal_observed=False,
        cluster_mutation_performed=False,
        allocation_or_fence_authority=False,
        accounting_or_credit_authority=False,
    )


def observe_session(api, journal, *, expected_subject, expected_event_head=None):
    """Read the original observer terminal in the pinned system namespace."""
    check(
        expected_subject == journal.header["expected_subject"],
        "LiveSessionLifecycleSubjectChanged",
    )
    _current_plan(journal)
    states, _head = journal._validate()
    state = states[SESSION_INDEX]
    check(
        state["current"] is not None and state["terminal"] is None and not state["delete_intent"],
        "LiveSessionLifecycleSessionObserveStateInvalid",
    )
    before, before_digest = _target_snapshot(
        api, journal.target, journal.expected_runtime, cleanup_only=True
    )
    _authority(api, expected_subject, verb="get", item=journal.plan[SESSION_INDEX])
    _authority(
        api,
        expected_subject,
        verb="get",
        resource=("", "pods"),
        namespace=journal.target["system_namespace"],
        subresource="log",
    )
    pod = api.request("GET", _path(journal.plan[SESSION_INDEX]))
    safe = _safe_response(journal.plan[SESSION_INDEX], pod)
    check(safe["uid"] == state["current"]["uid"], "LiveSessionLifecycleUIDChanged")
    phase = pod.get("status", {}).get("phase")
    if phase not in {"Succeeded", "Failed"}:
        after, after_digest = _target_snapshot(
            api, journal.target, journal.expected_runtime, cleanup_only=True
        )
        check(
            before == after and before_digest == after_digest, "LiveSessionLifecycleTargetChanged"
        )
        return {
            "terminal_observed": False,
            "pod_phase": phase,
            "event_head": expected_event_head,
            "cluster_mutation_performed": False,
        }
    coordinator_final = _coordinator_final(api, journal, pod)
    if coordinator_final is None:
        after, after_digest = _target_snapshot(
            api, journal.target, journal.expected_runtime, cleanup_only=True
        )
        check(
            before == after and before_digest == after_digest, "LiveSessionLifecycleTargetChanged"
        )
        return {
            "terminal_observed": False,
            "pod_phase": phase,
            "coordinator_final_observed": False,
            "event_head": expected_event_head,
            "cluster_mutation_performed": False,
        }
    coordinator_result = coordinator_final["result"]
    coordinator = coordinator_final["status"]
    coordinator_terminated = coordinator_final["terminated"]
    coordinator_logs = coordinator_final["logs"]
    statuses = pod.get("status", {}).get("containerStatuses", [])
    check(
        len(statuses) == 1 and statuses[0].get("name") == "observer",
        "LiveSessionLifecycleSessionPodInvalid",
    )
    container = statuses[0]
    terminated = container.get("state", {}).get("terminated", {})
    logs = api.logs_scoped(
        journal.target["system_namespace"],
        journal.plan[SESSION_INDEX]["metadata"]["name"],
        "observer",
    )
    check(
        type(logs) is str and len(logs.encode()) <= 65536, "LiveSessionLifecycleSessionLogInvalid"
    )
    lines = [line for line in logs.splitlines() if line]
    try:
        result = json.loads(lines[0]) if len(lines) == 1 else None
    except json.JSONDecodeError:
        result = None
    expected_fields = {
        "session_id",
        "state",
        "gap_reason",
        "sequence",
        "head",
        "accounting_eligible",
        "release_verified",
        "execution_enabled",
        "runtime_synchronized",
        "ready_receipt_sha256",
    }
    # Keep legacy Closed reports readable, but never reinterpret a legacy Gap
    # as planned. The new bounded outcome is capture-only, not continuity,
    # current allocation/fence, independent restoration or accounting authority.
    legacy_closed = (
        type(result) is dict
        and set(result) == expected_fields
        and result.get("state") == "Closed"
        and result.get("gap_reason") is None
    )
    bounded_complete = (
        type(result) is dict
        and set(result) == expected_fields | {"observation_end", "duration_seconds"}
        and result.get("observation_end") == "DurationElapsed"
        and type(result.get("duration_seconds")) in (int, float)
        and result["duration_seconds"]
        == observation_duration(
            journal.options.get("identity_profile", LEGACY_IDENTITY),
            journal.options.get("capture_budget_seconds"),
        )
        and result.get("state") == "Gap"
        and result.get("gap_reason") == "LocalClose"
        and type(result.get("sequence")) is int
        and result["sequence"] >= 3
    )
    report_valid = (
        type(result) is dict
        and (
            (
                legacy_closed
                and journal.options.get("identity_profile", LEGACY_IDENTITY) == LEGACY_IDENTITY
            )
            or bounded_complete
        )
        and type(result.get("sequence")) is int
        and result["sequence"] >= 2
        and _is_digest(result.get("head"))
        and result.get("accounting_eligible") is False
        and result.get("release_verified") is False
        and result.get("execution_enabled") is False
        and result.get("runtime_synchronized") is True
        and _is_digest(result.get("ready_receipt_sha256"))
    )
    if type(result) is dict and type(result.get("session_id")) is str:
        try:
            _uuid(result["session_id"], "LiveSessionLifecycleSessionLogInvalid")
        except ValueError:
            report_valid = False
    else:
        report_valid = False
    success = (
        phase == "Succeeded"
        and container.get("image") in _canonical_image_names(journal.header["image_ref"])
        and container.get("imageID") == journal.header["image_id"]
        and container.get("restartCount") == 0
        and terminated.get("exitCode") == 0
        and terminated.get("reason") == "Completed"
        and report_valid
        and coordinator_result["accepted"] is True
        and coordinator_result["decision"] == "ReadyObserved"
        and coordinator_result["runtime_synchronized"] is True
        and coordinator_result["ready_receipt_sha256"]
        == (result.get("ready_receipt_sha256") if type(result) is dict else None)
    )
    evidence = {
        "accepted": success,
        "pod_phase": phase,
        "resource_version": safe["resourceVersion"],
        "exit_code": terminated.get("exitCode"),
        "reason": terminated.get("reason"),
        "finished_at": terminated.get("finishedAt"),
        "restart_count": container.get("restartCount"),
        "runtime_image_id": container.get("imageID"),
        "log_sha256": hashlib.sha256(logs.encode()).hexdigest(),
        "session_id": result.get("session_id") if type(result) is dict else None,
        "raw_sequence": result.get("sequence") if type(result) is dict else None,
        "raw_head": result.get("head") if type(result) is dict else None,
        "observation_end_reported": (
            result.get("observation_end") if type(result) is dict else None
        ),
        "observation_duration_seconds_reported": (
            result.get("duration_seconds") if type(result) is dict else None
        ),
        "runtime_synchronized_reported": bool(
            type(result) is dict and result.get("runtime_synchronized") is True
        ),
        "ready_receipt_sha256": (
            result.get("ready_receipt_sha256") if type(result) is dict else None
        ),
        "coordinator_decision": coordinator_result["decision"],
        "coordinator_accepted": coordinator_result["accepted"],
        "coordinator_restart_count": coordinator.get("restartCount"),
        "coordinator_finished_at": coordinator_terminated.get("finishedAt"),
        "coordinator_log_sha256": hashlib.sha256(coordinator_logs.encode()).hexdigest(),
        "coordinator_receipt_sha256": coordinator_result["receipt_sha256"],
        "coordinator_restore_reported": True,
        "socket_restore_verified": False,
        "runtime_synchronized_verified": False,
        "allocation_or_fence_authority": False,
        "accounting_or_credit_authority": False,
    }
    after, after_digest = _target_snapshot(
        api, journal.target, journal.expected_runtime, cleanup_only=True
    )
    check(before == after and before_digest == after_digest, "LiveSessionLifecycleTargetChanged")
    check(
        journal.record_terminal(
            SESSION_INDEX,
            state["current"]["uid"],
            evidence,
            expected_event_head=expected_event_head,
        )
        == "TerminalDurable",
        "LiveSessionLifecycleSessionTerminalNotNew",
    )
    return {
        "terminal_observed": True,
        "session_api_terminal_success": success,
        "evidence": evidence,
    }


def record_session_recovery(
    api,
    journal,
    *,
    expected_subject,
    recovery_plan,
    recovery_decision,
    recovery_receipt,
    post_recovery_host_impact,
    expected_event_head=None,
):
    """Record an independently probed restore after the sidecar final log was lost."""
    check(
        expected_subject == journal.header["expected_subject"],
        "LiveSessionLifecycleSubjectChanged",
    )
    _current_plan(journal)
    states, _head = journal._validate()
    state = states[SESSION_INDEX]
    check(
        state["current"] is not None and state["terminal"] is None and not state["delete_intent"],
        "LiveSessionLifecycleSessionRecoveryStateInvalid",
    )
    before, before_digest = _target_snapshot(api, journal.target, journal.expected_runtime)
    _authority(api, expected_subject, verb="get", item=journal.plan[SESSION_INDEX])
    pod = api.request("GET", _path(journal.plan[SESSION_INDEX]))
    safe = _safe_response(journal.plan[SESSION_INDEX], pod)
    check(
        safe["uid"] == state["current"]["uid"]
        and pod.get("status", {}).get("phase") in {"Succeeded", "Failed"}
        and _coordinator_final(api, journal, pod) is None,
        "LiveSessionLifecycleSessionRecoveryStateInvalid",
    )

    plan = _private_json(recovery_plan)
    decision = _private_json(recovery_decision)
    receipt = _private_json(recovery_receipt)
    registration_raw = read_private(
        Path(journal.options["source_directory"]) / "registration.json", maximum=65536
    )
    try:
        registration = json.loads(registration_raw, object_pairs_hook=_unique_pairs)
        source_registration = registration["registration"]
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        raise ValueError("LiveSessionLifecycleRecoveryEvidenceInvalid") from error
    impact = verify_host_impact_receipt(
        post_recovery_host_impact, target_file=journal.options["target_file"]
    )
    plan_fields = {
        "contract",
        "revision",
        "source_id",
        "epoch",
        "registration_digest",
        "node_uid",
        "boot_id",
        "attempt_id",
        "issued_at",
        "deadline",
        "socket_path",
        "original_socket",
        "policy",
        "ready_file",
        "timeout_seconds",
        "runtime_authority",
        "allocation_or_fence_authority",
        "gpu_released",
        "accounting_touched",
    }
    decision_fields = {
        "contract",
        "decision",
        "plan_sha256",
        "lease_event_head",
        "ready_receipt_sha256",
        "accounting_eligible",
        "release_verified",
    }
    receipt_fields = {
        "contract",
        "source_id",
        "attempt_id",
        "registration_digest",
        "node_uid",
        "boot_id",
        "plan_sha256",
        "decision_sha256",
        "decision",
        "ready_receipt_sha256",
        "lease_event_head",
        "socket_restored",
        "runtime_synchronized",
        "accepted",
        "runtime_authority",
        "allocation_or_fence_authority",
        "gpu_released",
        "accounting_touched",
    }
    original = plan.get("original_socket")
    policy = plan.get("policy")
    socket = impact.get("socket")
    issued = _recovery_time(plan.get("issued_at"))
    deadline = _recovery_time(plan.get("deadline"))
    check(
        type(plan) is dict
        and set(plan) == plan_fields
        and plan.get("contract") == SOCKET_SESSION_PLAN_CONTRACT
        and plan.get("revision") == 1
        and canonical(registration) == registration_raw
        and digest(registration) == journal.header["registration_digest"]
        and type(source_registration) is dict
        and plan.get("source_id") == journal.header["source_id"]
        and plan.get("epoch") == source_registration.get("epoch")
        and _uuid(plan.get("epoch"), "LiveSessionLifecycleRecoveryEvidenceInvalid")
        and plan.get("attempt_id") == journal.header["attempt_id"]
        and plan.get("registration_digest") == journal.header["registration_digest"]
        and plan.get("node_uid") == journal.target["node_uid"]
        and plan.get("boot_id") == journal.target["boot_id"]
        and type(original) is dict
        and set(original) == {"device", "inode", "uid", "gid", "mode", "ctime_ns"}
        and all(type(value) is int and value >= 0 for value in original.values())
        and type(policy) is dict
        and policy
        == {
            "original_uid": 0,
            "original_gid": 0,
            "original_mode": 0o755,
            "leased_gid": 10001,
            "leased_mode": 0o770,
        }
        and plan.get("socket_path") == "/run/nri/nri.sock"
        and plan.get("ready_file")
        == JOURNAL_ROOT + "/" + journal.header["source_id"] + "/nri-runtime-ready.json"
        and type(plan.get("timeout_seconds")) is int
        and 1 <= plan["timeout_seconds"] <= 30
        and deadline == issued + timedelta(seconds=plan["timeout_seconds"])
        and all(
            plan.get(key) is False
            for key in (
                "runtime_authority",
                "allocation_or_fence_authority",
                "gpu_released",
                "accounting_touched",
            )
        )
        and type(decision) is dict
        and set(decision) == decision_fields
        and decision.get("contract") == SOCKET_SESSION_DECISION_CONTRACT
        and decision.get("decision") in {"TimedOut", "ApplyOutcomeUnknown", "ReadyInvalid"}
        and decision.get("plan_sha256") == digest(plan)
        and _is_digest(decision.get("lease_event_head"))
        and decision.get("ready_receipt_sha256") is None
        and decision.get("accounting_eligible") is False
        and decision.get("release_verified") is False
        and type(receipt) is dict
        and set(receipt) == receipt_fields
        and receipt.get("contract") == SOCKET_SESSION_RECEIPT_CONTRACT
        and receipt.get("source_id") == journal.header["source_id"]
        and receipt.get("attempt_id") == journal.header["attempt_id"]
        and receipt.get("registration_digest") == journal.header["registration_digest"]
        and receipt.get("node_uid") == journal.target["node_uid"]
        and receipt.get("boot_id") == journal.target["boot_id"]
        and receipt.get("plan_sha256") == digest(plan)
        and receipt.get("decision_sha256") == digest(decision)
        and receipt.get("decision") == decision["decision"]
        and receipt.get("ready_receipt_sha256") is None
        and _is_digest(receipt.get("lease_event_head"))
        and receipt.get("socket_restored") is True
        and receipt.get("runtime_synchronized") is False
        and receipt.get("accepted") is False
        and all(
            receipt.get(key) is False
            for key in (
                "runtime_authority",
                "allocation_or_fence_authority",
                "gpu_released",
                "accounting_touched",
            )
        )
        and impact.get("expected_subject") == expected_subject
        and impact.get("target_current_before_and_after") is True
        and type(socket) is dict
        and socket.get("device") == original["device"]
        and socket.get("inode") == original["inode"]
        and socket.get("uid") == original["uid"] == policy["original_uid"]
        and socket.get("gid") == original["gid"] == policy["original_gid"]
        and socket.get("mode") == original["mode"] == policy["original_mode"],
        "LiveSessionLifecycleRecoveryEvidenceInvalid",
    )
    evidence = {
        "accepted": False,
        "pod_phase": pod["status"]["phase"],
        "resource_version": safe["resourceVersion"],
        "coordinator_restore_reported": False,
        "recovery_restore_verified": True,
        "recovery_decision": receipt["decision"],
        "recovery_plan_sha256": digest(plan),
        "recovery_decision_sha256": digest(decision),
        "recovery_receipt_sha256": digest(receipt),
        "post_recovery_host_impact_sha256": impact["receipt_sha256"],
        "socket_device": socket["device"],
        "socket_inode": socket["inode"],
        "socket_restore_verified": True,
        "runtime_synchronized_verified": False,
        "allocation_or_fence_authority": False,
        "accounting_or_credit_authority": False,
    }
    after, after_digest = _target_snapshot(api, journal.target, journal.expected_runtime)
    check(before == after and before_digest == after_digest, "LiveSessionLifecycleTargetChanged")
    check(
        journal.record_terminal(
            SESSION_INDEX,
            state["current"]["uid"],
            evidence,
            expected_event_head=expected_event_head,
        )
        == "TerminalDurable",
        "LiveSessionLifecycleSessionTerminalNotNew",
    )
    return {
        "terminal_observed": True,
        "session_api_terminal_success": False,
        "recovery_restore_verified": True,
        "evidence": evidence,
    }


def _children_absent(api, journal):
    return len(_stage_pods(api, journal)) == 0


def _delete_reply_kind(item, uid, body):
    if body.get("kind") == "Status":
        check(
            body.get("status") == "Success" and body.get("code") in {200, 202},
            "LiveSessionLifecycleDeleteReplyInvalid",
        )
        return "Status"
    safe = _safe_response(item, body, allow_deleting=True)
    check(safe["uid"] == uid, "LiveSessionLifecycleDeleteReplyInvalid")
    return "Object"


def delete_next_object(api, journal, *, expected_subject, expected_event_head=None):
    check(
        expected_subject == journal.header["expected_subject"],
        "LiveSessionLifecycleSubjectChanged",
    )
    _current_plan(journal)
    operations = journal.cleanup_plan()
    check(operations, "LiveSessionLifecycleNothingToDelete")
    operation = operations[0]
    index = operation["index"]
    item = journal.plan[index]
    before, before_digest = _target_snapshot(
        api, journal.target, journal.expected_runtime, cleanup_only=True
    )
    _authority(api, expected_subject, verb="get", item=item)
    if index == STAGE_INDEX:
        _authority(
            api,
            expected_subject,
            verb="list",
            resource=("", "pods"),
            namespace=journal.target["system_namespace"],
        )
    states, _head = journal._validate()
    current = _get_optional(api, item)
    if current is None:
        check(operation["delete_intent"], "LiveSessionLifecycleMissingBeforeDeleteIntent")
        children_absent = index != STAGE_INDEX or _children_absent(api, journal)
        if not children_absent:
            after, after_digest = _target_snapshot(
                api, journal.target, journal.expected_runtime, cleanup_only=True
            )
            check(
                before == after and before_digest == after_digest,
                "LiveSessionLifecycleTargetChanged",
            )
            return {
                "index": index,
                "uid": operation["uid"],
                "api_object_absent": True,
                "children_absent": False,
                "delete_reissued": False,
                "delete_request_issued": False,
            }
        check(
            journal.record_absence(
                index,
                operation["uid"],
                before_digest,
                children_absent=children_absent,
                expected_event_head=expected_event_head,
            )
            == "AbsenceDurable",
            "LiveSessionLifecycleAbsenceNotNew",
        )
        after, after_digest = _target_snapshot(
            api, journal.target, journal.expected_runtime, cleanup_only=True
        )
        check(
            before == after and before_digest == after_digest, "LiveSessionLifecycleTargetChanged"
        )
        return {
            "index": index,
            "uid": operation["uid"],
            "api_object_absent": True,
            "children_absent": children_absent,
            "delete_reissued": False,
            "delete_request_issued": False,
        }
    safe = _safe_response(item, current, allow_deleting=operation["delete_intent"])
    check(safe["uid"] == operation["uid"], "LiveSessionLifecycleReplacementProtected")
    _inventory(api, journal, states)
    if operation["delete_intent"] and current["metadata"].get("deletionTimestamp") is not None:
        after, after_digest = _target_snapshot(
            api, journal.target, journal.expected_runtime, cleanup_only=True
        )
        check(
            before == after and before_digest == after_digest,
            "LiveSessionLifecycleTargetChanged",
        )
        return {
            "index": index,
            "uid": operation["uid"],
            "api_object_absent": False,
            "deletion_in_progress": True,
            "delete_reissued": False,
            "delete_request_issued": False,
        }
    _authority(api, expected_subject, verb="delete", item=item)
    begin = journal.begin_delete(index, expected_event_head=expected_event_head)
    check(
        begin in {"IntentDurable", "RetrySameUIDAllowed"}, "LiveSessionLifecycleDeleteIntentInvalid"
    )
    status, body = api.delete_with_status(operation["path"], operation["delete_options"])
    reply_kind = _delete_reply_kind(item, operation["uid"], body)
    check(
        journal.record_delete_reply(index, operation["uid"], status, reply_kind)
        in {"ReplyDurable", "AlreadyRecorded"},
        "LiveSessionLifecycleDeleteReplyNotDurable",
    )
    observed = _get_optional(api, item)
    after, after_digest = _target_snapshot(
        api, journal.target, journal.expected_runtime, cleanup_only=True
    )
    check(before == after and before_digest == after_digest, "LiveSessionLifecycleTargetChanged")
    children_absent = index != STAGE_INDEX or _children_absent(api, journal)
    absent = observed is None and children_absent
    if absent:
        check(
            journal.record_absence(
                index,
                operation["uid"],
                after_digest,
                children_absent=children_absent,
            )
            == "AbsenceDurable",
            "LiveSessionLifecycleAbsenceNotNew",
        )
    elif observed is not None:
        check(
            _safe_response(item, observed, allow_deleting=True)["uid"] == operation["uid"],
            "LiveSessionLifecycleReplacementProtected",
        )
    return {
        "index": index,
        "uid": operation["uid"],
        "api_object_absent": observed is None,
        "children_absent": children_absent,
        "delete_reissued": begin == "RetrySameUIDAllowed",
        "delete_request_issued": True,
        "cleanup_transition_complete": absent,
        "host_source_cleanup_verified": False,
        "physical_or_gpu_release_verified": False,
    }


def run_lifecycle_step(
    journal_directory,
    plan_directory,
    options,
    expected_subject,
    *,
    ca_file,
    token_file,
    expected_event_head,
    action,
    expected_unknown_uid=None,
    recovery_plan=None,
    recovery_decision=None,
    recovery_receipt=None,
    post_recovery_host_impact=None,
    transport_factory=PilotKubernetesHTTPS,
):
    """Perform one reviewed API transition through a newly verified transport."""
    check(
        action
        in {
            "CreateNext",
            "ReconcileCreate",
            "ObserveStage",
            "ObserveSession",
            "ObserveReady",
            "RecordRecovery",
            "DeleteNext",
            "QuarantineUnknown",
        },
        "LiveSessionLifecycleActionInvalid",
    )
    check(_is_digest(expected_event_head), "LiveSessionLifecycleExpectedHeadInvalid")
    directory = _private_directory(journal_directory)
    try:
        os.lstat(directory / "live-session-lifecycle.sqlite")
    except FileNotFoundError:
        raise ValueError("LiveSessionLifecycleInitializationRequired") from None
    journal = LiveSessionLifecycleJournal(
        directory,
        plan_directory,
        options,
        expected_subject,
    )
    try:
        before = journal.snapshot()
        check(before["event_head"] == expected_event_head, "LiveSessionLifecycleHeadChanged")
        config = PilotTLSConfig(journal.target, ca_file=ca_file, token_file=token_file)
        api = transport_factory(config)
        transport = verify_transport_target(
            api,
            journal.target,
            journal.expected_runtime,
            cleanup_only=action in {"ObserveSession", "DeleteNext"},
        )
        functions = {
            "CreateNext": create_next_object,
            "ReconcileCreate": reconcile_create_response,
            "ObserveStage": observe_stage,
            "ObserveSession": observe_session,
            "ObserveReady": observe_session_ready,
            "DeleteNext": delete_next_object,
        }
        if action == "QuarantineUnknown":
            check(
                type(expected_unknown_uid) is str,
                "LiveSessionLifecycleQuarantineUIDInvalid",
            )
            result = quarantine_unknown_create(
                api,
                journal,
                expected_subject=expected_subject,
                expected_uid=expected_unknown_uid,
                expected_event_head=expected_event_head,
            )
        elif action == "RecordRecovery":
            check(
                all(
                    type(value) is str and value
                    for value in (
                        recovery_plan,
                        recovery_decision,
                        recovery_receipt,
                        post_recovery_host_impact,
                    )
                ),
                "LiveSessionLifecycleRecoveryEvidenceRequired",
            )
            result = record_session_recovery(
                api,
                journal,
                expected_subject=expected_subject,
                recovery_plan=recovery_plan,
                recovery_decision=recovery_decision,
                recovery_receipt=recovery_receipt,
                post_recovery_host_impact=post_recovery_host_impact,
                expected_event_head=expected_event_head,
            )
        else:
            result = functions[action](
                api,
                journal,
                expected_subject=expected_subject,
                expected_event_head=expected_event_head,
            )
        after = journal.snapshot()
        return {
            "contract": STEP_CONTRACT,
            "action": action,
            "attempt_id": options["attempt_id"],
            "event_head_before": before["event_head"],
            "event_head_after": after["event_head"],
            "transport": transport,
            "result": result,
            "actual_create_issued": action == "CreateNext",
            "actual_delete_issued": result.get("delete_request_issued", False),
            "cluster_mutation_performed": action == "CreateNext"
            or result.get("delete_request_issued", False),
            "host_source_cleanup_verified": False,
            "socket_restore_verified": result.get("recovery_restore_verified", False),
            "allocation_or_fence_authority": False,
            "accounting_or_credit_authority": False,
        }
    finally:
        journal.close()


def _journal_options(args):
    return {
        "source_directory": args.source_directory,
        "target_file": args.target,
        "host_impact_file": args.host_impact,
        "attempt_id": args.attempt_id,
        "image_ref": args.image_ref,
        "image_id": args.image_id,
        "api_server": args.api_server,
        "api_ca_sha256": args.api_ca_sha256,
        "identity_profile": args.identity_profile,
        **(
            {"capture_budget_seconds": args.capture_budget_seconds}
            if args.capture_budget_seconds is not None
            else {}
        ),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in (
        "journal-directory",
        "plan-directory",
        "source-directory",
        "target",
        "host-impact",
        "attempt-id",
        "image-ref",
        "image-id",
        "api-server",
        "api-ca-sha256",
        "expected-subject",
    ):
        parser.add_argument("--" + name, required=True)
    action = parser.add_mutually_exclusive_group(required=True)
    parser.add_argument(
        "--identity-profile",
        choices=(LEGACY_IDENTITY, NODE_SCOPED_IDENTITY),
        default=LEGACY_IDENTITY,
    )
    action.add_argument("--initialize", action="store_true")
    parser.add_argument("--capture-budget-seconds", type=int)
    action.add_argument("--status", action="store_true")
    action.add_argument("--write-receipt")
    action.add_argument("--write-quarantine-receipt")
    action.add_argument("--execute-create", action="store_true")
    action.add_argument("--reconcile-create", action="store_true")
    action.add_argument("--observe-stage", action="store_true")
    action.add_argument("--observe-session", action="store_true")
    action.add_argument("--observe-ready", action="store_true")
    action.add_argument("--record-recovery", action="store_true")
    action.add_argument("--execute-delete", action="store_true")
    action.add_argument("--quarantine-unknown-uid")
    parser.add_argument("--ca-file")
    parser.add_argument("--token-file")
    parser.add_argument("--expected-event-head")
    parser.add_argument("--recovery-plan")
    parser.add_argument("--recovery-decision")
    parser.add_argument("--recovery-receipt")
    parser.add_argument("--post-recovery-host-impact")
    args = parser.parse_args(argv)
    options = _journal_options(args)
    execution = any(
        (
            args.execute_create,
            args.reconcile_create,
            args.observe_stage,
            args.observe_session,
            args.observe_ready,
            args.record_recovery,
            args.execute_delete,
            args.quarantine_unknown_uid,
        )
    )
    if execution:
        if not args.ca_file or not args.token_file or not args.expected_event_head:
            parser.error("execution requires --ca-file, --token-file and --expected-event-head")
        selected = (
            "CreateNext"
            if args.execute_create
            else "ReconcileCreate"
            if args.reconcile_create
            else "ObserveStage"
            if args.observe_stage
            else "ObserveSession"
            if args.observe_session
            else "ObserveReady"
            if args.observe_ready
            else "RecordRecovery"
            if args.record_recovery
            else "QuarantineUnknown"
            if args.quarantine_unknown_uid
            else "DeleteNext"
        )
        result = run_lifecycle_step(
            args.journal_directory,
            args.plan_directory,
            options,
            args.expected_subject,
            ca_file=args.ca_file,
            token_file=args.token_file,
            expected_event_head=args.expected_event_head,
            action=selected,
            expected_unknown_uid=args.quarantine_unknown_uid,
            recovery_plan=args.recovery_plan,
            recovery_decision=args.recovery_decision,
            recovery_receipt=args.recovery_receipt,
            post_recovery_host_impact=args.post_recovery_host_impact,
        )
        print(json.dumps(result, sort_keys=True))
        return
    journal = LiveSessionLifecycleJournal(
        args.journal_directory,
        args.plan_directory,
        options,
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
        elif args.write_receipt:
            receipt, receipt_sha256 = journal.write_receipt(args.write_receipt)
            result = {**receipt, "receipt_sha256": receipt_sha256}
        else:
            receipt, receipt_sha256 = journal.write_quarantine_receipt(
                args.write_quarantine_receipt
            )
            result = {**receipt, "receipt_sha256": receipt_sha256}
        print(json.dumps(result, sort_keys=True))
    finally:
        journal.close()


if __name__ == "__main__":
    main()
