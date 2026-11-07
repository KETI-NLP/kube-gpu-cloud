"""Bounded node relay lifecycle: private CAS history, native authority and known-UID cleanup."""

import argparse
import copy
import hashlib
import json
import os
import sys
import threading
from pathlib import Path
from typing import Any
from uuid import UUID

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_evidence import canonical, digest  # noqa: E402

from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.nri_s1_secure_import_lifecycle import _delete_options  # noqa: E402
from scripts.prepare_observation_node_relay import PLAN, SHA, SPLIT_CONTRACT, validate  # noqa: E402
from scripts.private_lifecycle_history import (  # noqa: E402
    append_event,
    expected_schema,
    open_history,
    require,
    schema_rows,
)
from scripts.rotate_release_pilot_oidc import Kubernetes  # noqa: E402
from scripts.run_release_pilot_scope_operator import _unique_json  # noqa: E402
from scripts.verify_nri_s1_node_import import _contains_expected  # noqa: E402

CONTRACT = "gpu-platform-node-observation-relay-lifecycle/v1"
JOURNAL = "relay-lifecycle.sqlite"
ZERO = "0" * 64
PREFIX = "NodeRelayLifecycle"
RESOURCES = {
    "Secret": ("/api/v1", "secrets"),
    "Pod": ("/api/v1", "pods"),
    "NetworkPolicy": ("/apis/networking.k8s.io/v1", "networkpolicies"),
    "Job": ("/apis/batch/v1", "jobs"),
}


def check(condition, suffix="Invalid"):
    require(condition, PREFIX + suffix)


def uid(value):
    check(type(value) is str and str(UUID(value)) == value, "UIDInvalid")
    return value


def path(item):
    root, resource = RESOURCES[item["kind"]]
    return (
        f"{root}/namespaces/{item['metadata']['namespace']}/{resource}/{item['metadata']['name']}"
    )


def safe_object(item, value, *, admission=False):
    """Never retain Secret data or API error/log bodies in lifecycle history."""
    metadata = value.get("metadata", {})
    check(
        value.get("apiVersion") == item["apiVersion"]
        and value.get("kind") == item["kind"]
        and metadata.get("name") == item["metadata"]["name"]
        and metadata.get("namespace") == item["metadata"]["namespace"]
        and (
            admission
            or (
                type(metadata.get("resourceVersion")) is str
                and 0 < len(metadata["resourceVersion"]) <= 256
            )
        )
        and _contains_expected(metadata.get("labels"), item["metadata"]["labels"]),
        "ObjectChanged",
    )
    check(
        _contains_expected(
            metadata.get("annotations", {}), item["metadata"].get("annotations", {})
        ),
        "ObjectChanged",
    )
    object_uid = None if admission else uid(metadata.get("uid"))
    if item["kind"] == "Secret":
        check(
            value.get("data") == item["data"]
            and value.get("type") == "Opaque"
            and value.get("immutable") is True,
            "ObjectChanged",
        )
    else:
        spec = copy.deepcopy(value.get("spec"))
        check(type(spec) is dict, "ObjectChanged")
        if item["kind"] == "Pod":
            for field in ("hostIPC", "hostPID", "hostNetwork"):
                check(spec.get(field, False) is False, "ObjectChanged")
                spec[field] = False
            for field in ("containers", "initContainers", "volumes"):
                check(
                    type(spec.get(field)) is list and len(spec[field]) == len(item["spec"][field]),
                    "ObjectChanged",
                )
            # Kubernetes omits the false readOnly default in VolumeMount
            # responses. Normalize only pinned mount fields, never read-only
            # input mounts or arbitrary missing spec/security fields.
            for field in ("containers", "initContainers"):
                for actual, expected in zip(spec[field], item["spec"][field], strict=True):
                    check(type(actual) is dict, "ObjectChanged")
                    mounts = actual.get("volumeMounts")
                    expected_mounts = expected["volumeMounts"]
                    check(
                        type(mounts) is list and len(mounts) == len(expected_mounts),
                        "ObjectChanged",
                    )
                    for mount, pinned in zip(mounts, expected_mounts, strict=True):
                        check(type(mount) is dict, "ObjectChanged")
                        if "readOnly" in pinned:
                            check(
                                mount.get("readOnly", False) is pinned["readOnly"],
                                "ObjectChanged",
                            )
                            mount["readOnly"] = pinned["readOnly"]
            check(spec.get("automountServiceAccountToken") is False, "ObjectChanged")
        elif item["kind"] == "NetworkPolicy" and item["spec"].get("ingress") == []:
            spec.setdefault("ingress", [])
        check(_contains_expected(spec, item["spec"]), "ObjectChanged")
    return {
        "kind": item["kind"],
        "namespace": metadata["namespace"],
        "name": metadata["name"],
        "uid": object_uid,
        "resource_version": metadata.get("resourceVersion"),
    }


def safe_report(value, plan, index):
    expected_keys = {
        "delivered",
        "submitted",
        "retained",
        "acknowledged",
        "archive_witnesses",
        "before_database_sha256",
        "after_database_sha256",
        "head_hash",
        "source_private_key_read",
        "accounting_eligible",
        "execution_enabled",
    }
    count = plan["target"]["retained_batches"]
    check(type(value) is dict and set(value) == expected_keys, "ReportInvalid")
    check(
        all(
            type(value[k]) is int and value[k] == count
            for k in ("retained", "acknowledged", "archive_witnesses")
        )
        and type(value["submitted"]) is int
        and value["submitted"] == 0
        and type(value["delivered"]) is int
        and 0 <= value["delivered"] <= count
        and (index == 3 or value["delivered"] == 0)
        and all(
            type(value[k]) is str and SHA.fullmatch(value[k])
            for k in ("before_database_sha256", "after_database_sha256")
        )
        and value["head_hash"] == plan["target"]["head_hash"]
        and all(
            value[k] is False
            for k in ("source_private_key_read", "accounting_eligible", "execution_enabled")
        ),
        "ReportInvalid",
    )
    if index == 4:
        check(value["before_database_sha256"] == value["after_database_sha256"], "ReportInvalid")
    return copy.deepcopy(value)


class RelayJournal:
    @staticmethod
    def read_plan(directory, expected_plan_sha256):
        return validate(
            _unique_json(
                read_private(Path(directory) / PLAN, maximum=1048576), PREFIX + "PlanInvalid"
            ),
            expected_plan_sha256,
        )

    def __init__(self, directory, expected_plan_sha256, *, read_only=False):
        self.directory = Path(directory)
        self.plan = self.read_plan(self.directory, expected_plan_sha256)
        self.items = self.plan["objects"]
        self.header = {
            "contract": CONTRACT,
            "plan_sha256": expected_plan_sha256,
            "target_sha256": digest(self.plan["target"]),
            "attempt_id": self.plan["attempt_id"],
        }
        self.read_only = read_only
        self.c = open_history(
            self.directory,
            JOURNAL,
            self.header,
            read_only=read_only,
            prefix=PREFIX,
            verify_schema=True,
        )
        self.identity = (self.directory / JOURNAL).stat()
        try:
            self.events()
        except BaseException:
            self.close()
            raise

    def close(self):
        self.c.close()

    def events(self):
        current = (self.directory / JOURNAL).lstat()
        check(
            (current.st_dev, current.st_ino, current.st_uid, current.st_mode, current.st_nlink)
            == (
                self.identity.st_dev,
                self.identity.st_ino,
                self.identity.st_uid,
                self.identity.st_mode,
                1,
            ),
            "FileChanged",
        )
        check(
            schema_rows(self.c) == expected_schema()
            and self.c.execute("SELECT body FROM scope").fetchall()
            == [(canonical(self.header).decode(),)],
            "JournalCorrupt",
        )
        values, head = [], ZERO
        for expected_seq, row in enumerate(
            self.c.execute("SELECT seq,body,previous_hash,event_hash FROM events ORDER BY seq"), 1
        ):
            seq, raw, previous, event_hash = row
            event = _unique_json(raw.encode(), PREFIX + "JournalCorrupt")
            check(
                seq == expected_seq
                and raw == canonical(event).decode()
                and previous == head
                and event_hash == digest({"previous_hash": previous, "body": event}),
                "JournalCorrupt",
            )
            values.append(event)
            head = event_hash
        self.fold(values)
        return values, head

    def fold(self, values):
        states: list[dict[str, Any]] = [
            {
                "intent": False,
                "response": None,
                "current": False,
                "terminal": None,
                "delete_intent": False,
                "delete_reply": False,
                "absent": False,
            }
            for _ in self.items
        ]
        dry_run = False
        for event in values:
            if event.get("phase") == "DryRun":
                check(
                    set(event) == {"phase", "target_sha256"}
                    and event["target_sha256"] == digest(self.plan["target"])
                    and not dry_run
                    and not any(s["intent"] for s in states),
                    "JournalCorrupt",
                )
                dry_run = True
                continue
            index = event.get("index")
            check(
                type(index) is int
                and 0 <= index < len(states)
                and event.get("request_sha256") == digest(self.items[index]),
                "JournalCorrupt",
            )
            state = states[index]
            phase = event.get("phase")
            common = {"phase", "index", "request_sha256"}
            if phase == "CreateIntent":
                check(
                    set(event) == common
                    and dry_run
                    and not state["intent"]
                    and not any(s["delete_intent"] for s in states)
                    and all(s["current"] for s in states[:index])
                    and not any(s["intent"] for s in states[index + 1 :]),
                    "JournalCorrupt",
                )
                if index == 4:
                    check(
                        states[3]["terminal"] is not None
                        and states[3]["terminal"]["accepted"] is True,
                        "FirstRelayNotAccepted",
                    )
                state["intent"] = True
            elif phase == "CreateResponse":
                check(
                    set(event) == common | {"response"}
                    and state["intent"]
                    and state["response"] is None,
                    "JournalCorrupt",
                )
                response = event["response"]
                check(
                    type(response) is dict
                    and set(response) == {"kind", "namespace", "name", "uid", "resource_version"}
                    and all(
                        response[k] == self.items[index]["metadata"][k]
                        for k in ("namespace", "name")
                    )
                    and response["kind"] == self.items[index]["kind"]
                    and type(response["resource_version"]) is str
                    and bool(response["resource_version"]),
                    "JournalCorrupt",
                )
                uid(response["uid"])
                state["response"] = response
            elif phase == "CreateCurrent":
                check(
                    set(event) == common | {"uid"}
                    and state["response"] is not None
                    and not state["current"]
                    and event["uid"] == state["response"]["uid"],
                    "JournalCorrupt",
                )
                state["current"] = True
            elif phase == "Terminal":
                check(
                    set(event) == common | {"uid", "accepted", "report", "log_sha256"}
                    and index in (3, 4)
                    and state["current"]
                    and state["terminal"] is None
                    and not state["delete_intent"]
                    and event["uid"] == state["response"]["uid"]
                    and type(event["accepted"]) is bool
                    and SHA.fullmatch(event["log_sha256"]),
                    "JournalCorrupt",
                )
                if event["accepted"]:
                    safe_report(event["report"], self.plan, index)
                    if index == 4:
                        check(
                            event["report"]["before_database_sha256"]
                            == states[3]["terminal"]["report"]["after_database_sha256"],
                            "RestartOutboxChanged",
                        )
                else:
                    check(event["report"] is None, "JournalCorrupt")
                state["terminal"] = event
            elif phase == "DeleteIntent":
                remaining = [
                    i for i, s in enumerate(states) if s["response"] is not None and not s["absent"]
                ]
                check(
                    set(event) == common | {"uid"}
                    and remaining
                    and index == max(remaining)
                    and not state["delete_intent"]
                    and event["uid"] == state["response"]["uid"]
                    and all(not s["intent"] or s["response"] is not None for s in states),
                    "JournalCorrupt",
                )
                state["delete_intent"] = True
            elif phase in ("DeleteReply", "Absent"):
                check(
                    set(event) == common | {"uid"}
                    and state["delete_intent"]
                    and event["uid"] == state["response"]["uid"]
                    and not state["absent"],
                    "JournalCorrupt",
                )
                field = "delete_reply" if phase == "DeleteReply" else "absent"
                check(not state[field], "JournalCorrupt")
                state[field] = True
            else:
                raise ValueError(PREFIX + "JournalCorrupt")
        return states, dry_run

    def state(self):
        values, head = self.events()
        states, dry_run = self.fold(values)
        return states, dry_run, head

    def record(self, event, expected_head):
        check(not self.read_only, "ReadOnly")
        self.c.execute("BEGIN IMMEDIATE")
        try:
            values, head = self.events()
            check(head == expected_head, "HeadChanged")
            self.fold([*values, event])
            result = append_event(self.c, event, head, prefix=PREFIX)
            self.c.commit()
            return result
        except BaseException:
            self.c.rollback()
            raise

    def event(self, phase, index, **fields):
        return {
            "phase": phase,
            "index": index,
            "request_sha256": digest(self.items[index]),
            **fields,
        }

    def snapshot(self):
        states, dry_run, head = self.state()
        return {
            **self.header,
            "event_head": head,
            "dry_run_verified": dry_run,
            "objects": [
                {"kind": item["kind"], "name": item["metadata"]["name"], **state}
                for item, state in zip(self.items, states, strict=True)
            ],
            "relay_restart_accepted": all(
                s["terminal"] is not None and s["terminal"]["accepted"] for s in states[3:]
            ),
            "cleanup_api_absence_verified": any(s["intent"] for s in states)
            and all(not s["intent"] or s["absent"] for s in states),
            "physical_release_verified": False,
            "accounting_eligible": False,
            "execution_enabled": False,
        }


class RelayKubernetes(Kubernetes):
    def __init__(self, kubeconfig, subject, cluster_uid, **options):
        self._metadata_owner = (os.getpid(), threading.get_native_id())
        super().__init__(kubeconfig, subject, cluster_uid, **options)

    def metadata_reads(self, target, items):
        from scripts.runtime_metadata_read_scope import OriginalMetadataReadScope

        return OriginalMetadataReadScope(self, target, items)

    def _run(self, args, *, body=None, expected=None):
        scope = getattr(self, "_metadata_scope", None)
        if scope is not None:
            return scope.run(args, body=body, expected=expected)
        return super()._run(args, body=body, expected=expected)

    def current(self, target, item, verb, *, creation=False, logs=False):
        namespaces = {target["namespace"]: target["namespace_uid"]}
        if "relay_namespace" in target:
            namespaces[target["relay_namespace"]] = target["relay_namespace_uid"]
        namespace = item["metadata"]["namespace"]
        check(namespace in namespaces, "TargetChanged")
        who = _unique_json(self._run(["auth", "whoami", "-o", "json"]), PREFIX + "SubjectInvalid")
        check(
            who.get("apiVersion") == "authentication.k8s.io/v1"
            and who.get("kind") == "SelfSubjectReview"
            and who.get("status", {}).get("userInfo", {}).get("username")
            == target["expected_subject"],
            "SubjectChanged",
        )
        # Creation/observation bind both consumers. Cleanup needs only the
        # current namespace of the owned object, not an unrelated live API.
        required_namespaces = namespaces if creation else {namespace: namespaces[namespace]}
        for name, expected in [
            ("kube-system", target["cluster_uid"]),
            *required_namespaces.items(),
        ]:
            row = self.get("/api/v1/namespaces/" + name)
            check(
                row["metadata"].get("uid") == expected
                and not row["metadata"].get("deletionTimestamp"),
                "TargetChanged",
            )
        root, resource = RESOURCES[item["kind"]]
        group = root.split("/")[2] if root.startswith("/apis/") else ""
        review: dict[str, Any] = {
            "apiVersion": "authorization.k8s.io/v1",
            "kind": "SelfSubjectAccessReview",
            "spec": {
                "resourceAttributes": {
                    "namespace": namespace,
                    "group": group,
                    "resource": resource,
                    "verb": verb,
                }
            },
        }
        if logs:
            review["spec"]["resourceAttributes"]["subresource"] = "log"
        allowed = _unique_json(
            # This built-in review has a fixed API endpoint. Raw POST uses the
            # same pinned kubeconfig/transport without kubectl discovery and
            # schema lookups on every current-authority check. Never cache or
            # retry the review: every operation still obtains a fresh answer.
            self._run(
                [
                    "create",
                    "--raw",
                    "/apis/authorization.k8s.io/v1/selfsubjectaccessreviews",
                    "-f",
                    "-",
                ],
                body=canonical(review),
            ),
            PREFIX + "AuthorityInvalid",
        )
        check(
            allowed.get("apiVersion") == "authorization.k8s.io/v1"
            and allowed.get("kind") == "SelfSubjectAccessReview"
            and allowed.get("status", {}).get("allowed") is True,
            "PermissionDenied",
        )
        if creation:
            node = self.get("/api/v1/nodes/" + target["node"])
            check(
                node["metadata"].get("uid") == target["node_uid"]
                and node.get("status", {}).get("nodeInfo", {}).get("bootID") == target["boot_id"]
                and not node["metadata"].get("deletionTimestamp")
                and node.get("spec", {}).get("unschedulable", False) is False
                and any(
                    c.get("type") == "Ready" and c.get("status") == "True"
                    for c in node.get("status", {}).get("conditions", [])
                ),
                "NodeChanged",
            )
        return digest({"target": target, "verb": verb, "logs": logs, "creation": creation})

    def optional(self, item):
        raw = self._run(
            [
                "get",
                RESOURCES[item["kind"]][1],
                item["metadata"]["name"],
                "-n",
                item["metadata"]["namespace"],
                "--ignore-not-found=true",
                "-o",
                "json",
            ]
        )
        return None if not raw.strip() else _unique_json(raw, PREFIX + "ObjectInvalid")

    def create(self, item, *, dry_run=False):
        args = ["create", "--validate=strict", "-f", "-", "-o", "json"]
        if dry_run:
            args.append("--dry-run=server")
        return _unique_json(self._run(args, body=canonical(item)), PREFIX + "ResponseInvalid")

    def delete(self, item, object_uid):
        return _unique_json(
            self._run(
                ["delete", "--raw", path(item), "-f", "-", "--wait=false"],
                body=canonical(_delete_options(object_uid)),
            ),
            PREFIX + "DeleteInvalid",
        )

    def logs(self, item):
        return self._run(
            [
                "logs",
                item["metadata"]["name"],
                "-n",
                item["metadata"]["namespace"],
                "--container=relay",
                "--limit-bytes=32769",
            ]
        )


def current_plan(journal):
    value = journal.read_plan(journal.directory, journal.header["plan_sha256"])
    check(value == journal.plan, "PlanChanged")


def dry_run(api, journal, expected_head):
    current_plan(journal)
    states, done, head = journal.state()
    check(head == expected_head and not any(s["intent"] for s in states), "HeadChanged")
    if done:
        return journal.snapshot()
    for item in journal.items:
        api.current(journal.plan["target"], item, "create", creation=True)
        check(api.optional(item) is None, "NameCollision")
        response = api.create(item, dry_run=True)
        safe_object(item, response, admission=True)
    journal.record({"phase": "DryRun", "target_sha256": digest(journal.plan["target"])}, head)
    return journal.snapshot()


def create_next(api, journal, expected_head):
    current_plan(journal)
    states, done, head = journal.state()
    check(head == expected_head and done, "HeadChanged")
    check(not any(s["delete_intent"] for s in states), "CleanupStarted")
    index = next((i for i, s in enumerate(states) if not s["current"]), None)
    if index is None:
        return journal.snapshot()
    item, state = journal.items[index], states[index]
    if state["intent"]:
        check(state["response"] is not None, "UnknownCreateOutcome")
        api.current(journal.plan["target"], item, "get", creation=True)
        row = api.optional(item)
        check(
            row is not None
            and safe_object(item, row)["uid"] == state["response"]["uid"]
            and not row["metadata"].get("deletionTimestamp"),
            "ObjectChanged",
        )
        journal.record(journal.event("CreateCurrent", index, uid=state["response"]["uid"]), head)
        return journal.snapshot()
    api.current(journal.plan["target"], item, "get", creation=True)
    check(api.optional(item) is None, "NameCollision")
    api.current(journal.plan["target"], item, "create", creation=True)
    head = journal.record(journal.event("CreateIntent", index), head)
    response = api.create(item)
    safe = safe_object(item, response)
    head = journal.record(journal.event("CreateResponse", index, response=safe), head)
    api.current(journal.plan["target"], item, "get", creation=True)
    row = api.optional(item)
    check(
        row is not None
        and safe_object(item, row)["uid"] == safe["uid"]
        and not row["metadata"].get("deletionTimestamp"),
        "ObjectChanged",
    )
    journal.record(journal.event("CreateCurrent", index, uid=safe["uid"]), head)
    return journal.snapshot()


def observe(api, journal, expected_head):
    current_plan(journal)
    states, _, head = journal.state()
    check(head == expected_head, "HeadChanged")
    index = next(
        (i for i in (3, 4) if states[i]["current"] and states[i]["terminal"] is None), None
    )
    check(index is not None and not states[index]["delete_intent"], "NoRelayToObserve")
    item = journal.items[index]
    api.current(journal.plan["target"], item, "get", creation=True)
    row = api.optional(item)
    check(
        row is not None and safe_object(item, row)["uid"] == states[index]["response"]["uid"],
        "ObjectChanged",
    )
    status = row.get("status", {})
    if status.get("phase") not in {"Succeeded", "Failed"}:
        return journal.snapshot()
    containers = status.get("containerStatuses", []) + status.get("initContainerStatuses", [])
    accepted = (
        status.get("phase") == "Succeeded"
        and len(containers) == 2
        and {c.get("name") for c in containers} == {"relay", "private-input"}
        and all(
            c.get("name") in {"relay", "private-input"}
            and c.get("imageID") == journal.plan["image_id"]
            and c.get("restartCount") == 0
            and type(c.get("restartCount")) is int
            and c.get("state", {}).get("terminated", {}).get("exitCode") == 0
            and type(c.get("state", {}).get("terminated", {}).get("exitCode")) is int
            for c in containers
        )
    )
    report, log_hash = None, ZERO
    if accepted:
        api.current(journal.plan["target"], item, "get", creation=True, logs=True)
        raw = api.logs(item)
        check(type(raw) is bytes and 0 < len(raw) <= 32768, "ReportInvalid")
        report = safe_report(_unique_json(raw, PREFIX + "ReportInvalid"), journal.plan, index)
        log_hash = hashlib.sha256(raw).hexdigest()
        api.current(journal.plan["target"], item, "get", creation=True)
        after = api.optional(item)
        check(
            after is not None
            and safe_object(item, after)["uid"] == states[index]["response"]["uid"]
            and after.get("status") == status,
            "PodChangedDuringObservation",
        )
    journal.record(
        journal.event(
            "Terminal",
            index,
            uid=states[index]["response"]["uid"],
            accepted=accepted,
            report=report,
            log_sha256=log_hash,
        ),
        head,
    )
    return journal.snapshot()


def delete_next(api, journal, expected_head):
    current_plan(journal)
    states, _, head = journal.state()
    check(head == expected_head, "HeadChanged")
    check(all(not s["intent"] or s["response"] is not None for s in states), "UnknownCreateOutcome")
    index = next(
        (
            i
            for i in range(len(states) - 1, -1, -1)
            if states[i]["response"] is not None and not states[i]["absent"]
        ),
        None,
    )
    if index is None:
        return journal.snapshot()
    item, state = journal.items[index], states[index]
    object_uid = state["response"]["uid"]
    api.current(
        journal.plan["target"], item, "get"
    )  # No healthy node/API or old boot prerequisite.
    row = api.optional(item)
    if row is not None:
        check(safe_object(item, row)["uid"] == object_uid, "ReplacementObject")
    if not state["delete_intent"]:
        head = journal.record(journal.event("DeleteIntent", index, uid=object_uid), head)
    if row is None:
        journal.record(journal.event("Absent", index, uid=object_uid), head)
        return journal.snapshot()
    api.current(journal.plan["target"], item, "delete")
    response = api.delete(item, object_uid)
    if response.get("kind") == "Status":
        check(
            response.get("apiVersion") == "v1"
            and response.get("status") == "Success"
            and response.get("code", 200) in {200, 202}
            and response.get("details", {}).get("uid", object_uid) == object_uid,
            "DeleteResponseInvalid",
        )
    else:
        check(safe_object(item, response)["uid"] == object_uid, "DeleteResponseInvalid")
    if not state["delete_reply"]:
        head = journal.record(journal.event("DeleteReply", index, uid=object_uid), head)
    api.current(journal.plan["target"], item, "get")
    after = api.optional(item)
    if after is None:
        journal.record(journal.event("Absent", index, uid=object_uid), head)
    else:
        check(safe_object(item, after)["uid"] == object_uid, "ReplacementObject")
    return journal.snapshot()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=("init", "status", "dry-run", "create-next", "observe", "delete-next")
    )
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--plan-sha256", required=True)
    parser.add_argument("--expected-head")
    parser.add_argument("--kubeconfig", type=Path)
    parser.add_argument(
        "--approve-node-outbox-ack-writes-and-source-token-delivery", action="store_true"
    )
    parser.add_argument("--approve-cross-namespace-source-token-delivery", action="store_true")
    args = parser.parse_args(argv)
    journal = api = None
    try:
        local = args.action in ("init", "status")
        check(
            local
            or (
                args.approve_node_outbox_ack_writes_and_source_token_delivery
                and args.kubeconfig is not None
                and args.expected_head is not None
            ),
            "ScopeApprovalRequired",
        )
        journal = RelayJournal(args.directory, args.plan_sha256, read_only=args.action == "status")
        check(
            local
            or args.action not in {"dry-run", "create-next"}
            or journal.plan["contract"] != SPLIT_CONTRACT
            or args.approve_cross_namespace_source_token_delivery,
            "CrossNamespaceScopeApprovalRequired",
        )
        if local:
            result = journal.snapshot()
        else:
            target = journal.plan["target"]
            api = RelayKubernetes(
                args.kubeconfig, target["expected_subject"], target["cluster_uid"]
            )
            result = {
                "dry-run": dry_run,
                "create-next": create_next,
                "observe": observe,
                "delete-next": delete_next,
            }[args.action](api, journal, args.expected_head)
        print(json.dumps(result, sort_keys=True))
        return 0
    except Exception:
        print(json.dumps({"error": "NodeRelayLifecycleFailed"}), file=sys.stderr)
        return 1
    finally:
        if api is not None:
            api.close()
        if journal is not None:
            journal.close()


if __name__ == "__main__":
    raise SystemExit(main())
