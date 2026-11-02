"""Remove one rendered pilot route RBAC set; never infer execution/GPU release."""

from __future__ import annotations

import argparse
import copy
import fcntl
import hashlib
import json
import os
import tempfile
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

from gpu_platform_evidence import digest

from scripts.exact_artifact_files import read_private
from scripts.render_release_pilot_route_rbac import render
from scripts.run_release_pilot_scope_operator import (
    CLUSTER_PATH,
    KubectlProxyAPI,
    _check,
    _existing_directory,
    _new_directory,
    _unique_json,
    _whoami,
    _write_new,
)

CONTRACT = "gpu-platform-release-pilot-route-cleanup/v1"
LIMIT = 1024 * 1024


def _read(path):
    return _unique_json(read_private(path, maximum=LIMIT), "RouteCleanupFileInvalid")


def _sync_directory(directory):
    descriptor = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _path(body):
    meta = body["metadata"]
    plural = {
        "Role": "roles",
        "RoleBinding": "rolebindings",
        "ClusterRole": "clusterroles",
        "ClusterRoleBinding": "clusterrolebindings",
    }
    base = "/apis/rbac.authorization.k8s.io/v1"
    if meta.get("namespace"):
        base += "/namespaces/" + meta["namespace"]
    return base + "/" + plural[body["kind"]] + "/" + meta["name"]


def _rendered(directory):
    directory = _existing_directory(directory)
    receipt = _read(directory / "receipt.json")
    raw = read_private(directory / "route-rbac.json", maximum=LIMIT)
    _check(hashlib.sha256(raw).hexdigest() == receipt["manifest_sha256"], "RouteManifestChanged")

    def pin(item, pair=False):
        return (item["namespace"] + "/" if pair else "") + item["name"] + "=" + item["uid"]

    with tempfile.TemporaryDirectory(prefix="gpu-route-render-") as root:
        values = SimpleNamespace(
            **{
                k: receipt[k]
                for k in (
                    "cluster_uid",
                    "product_namespace",
                    "product_namespace_uid",
                    "route_service_account",
                    "route_service_account_uid",
                    "execution_namespace",
                    "execution_namespace_uid",
                    "queue",
                )
            }
        )
        values.output_directory = str(Path(root) / "render")
        values.resource_budget_reads = receipt.get("resource_budget_reads", False)
        values.consumer_identity_names = receipt.get("consumer_identity_names", False)
        values.member_graph_only = receipt.get("member_graph_only", False)
        if receipt.get("infrastructure_get_only") is True:
            values.infrastructure_namespace = pin(receipt["infrastructure_namespace"])
            values.infrastructure_pod = [pin(p, True) for p in receipt["infrastructure_pods"]]
            values.infrastructure_daemonset = [
                pin(p, True) for p in receipt["infrastructure_daemonsets"]
            ]
        values.node = [pin(x) for x in receipt["nodes"]]
        values.controller = [pin(x, True) for x in receipt["controllers"]]
        values.webhook = [pin(x) for x in receipt["webhooks"]]
        values.dns_service = pin(receipt["dns_service"], True) if receipt["dns_service"] else None
        if "runtime_class" in receipt:
            values.runtime_class = pin(receipt["runtime_class"])
        expected = render(values)
        _check(expected["manifest_sha256"] == receipt["manifest_sha256"], "RouteManifestChanged")
        _check(
            {k: v for k, v in expected.items() if k != "receipt_sha256"} == receipt,
            "RouteReceiptChanged",
        )
    document = _unique_json(raw, "RouteManifestChanged")
    return receipt, document["items"]


def _optional(api, path):
    status, value = api.request("GET", path)
    _check(status in {200, 404}, "RouteCleanupGetUnavailable")
    return value if status == 200 else None


def _owned(body, value, uid=None):
    meta, current = body["metadata"], value.get("metadata", {})
    _check(
        value.get("apiVersion") == body["apiVersion"]
        and value.get("kind") == body["kind"]
        and current.get("name") == meta["name"]
        and current.get("namespace") == meta.get("namespace")
        and (uid is None or current.get("uid") == uid),
        "RouteCleanupObjectChanged",
    )
    UUID(current["uid"])
    _check(isinstance(current.get("resourceVersion"), str), "RouteCleanupObjectChanged")
    _check(
        all(current.get("labels", {}).get(k) == v for k, v in meta["labels"].items()),
        "RouteCleanupObjectChanged",
    )
    for field in ("rules", "roleRef", "subjects", "aggregationRule"):
        expected, observed = copy.deepcopy(body.get(field)), copy.deepcopy(value.get(field))
        if field == "subjects" and isinstance(observed, list):
            for subject in observed:
                if subject.get("kind") == "ServiceAccount" and subject.get("apiGroup") == "":
                    subject.pop("apiGroup")
        _check(expected == observed, "RouteCleanupPrivilegesChanged")


def _allowed(receipt, bodies):
    paths = {CLUSTER_PATH: {"GET"}}
    for ns in (receipt["product_namespace"], receipt["execution_namespace"]):
        paths["/api/v1/namespaces/" + ns] = {"GET"}
    paths[
        f"/api/v1/namespaces/{receipt['product_namespace']}/serviceaccounts/"
        + receipt["route_service_account"]
    ] = {"GET"}
    for body in bodies:
        paths[_path(body)] = {"GET", "DELETE"}
    return paths


def _target(api, receipt, subject):
    # Credential bytes staying constant does not prove that server-side identity stayed constant.
    _whoami(api.kubeconfig_fd, subject)
    pins = {CLUSTER_PATH: receipt["cluster_uid"]}
    for prefix in ("product", "execution"):
        pins["/api/v1/namespaces/" + receipt[prefix + "_namespace"]] = receipt[
            prefix + "_namespace_uid"
        ]
    pins[
        f"/api/v1/namespaces/{receipt['product_namespace']}/serviceaccounts/"
        + receipt["route_service_account"]
    ] = receipt["route_service_account_uid"]
    for path, uid in pins.items():
        value = _optional(api, path)
        _check(
            value is not None
            and value.get("metadata", {}).get("uid") == uid
            and not value["metadata"].get("deletionTimestamp"),
            "RouteCleanupTargetChanged",
        )


def prepare(args):
    receipt, bodies = _rendered(args.route_directory)
    api = KubectlProxyAPI(args.kubeconfig, args.expected_subject, _allowed(receipt, bodies))
    try:
        _target(api, receipt, args.expected_subject)
        objects = []
        for body in bodies:
            value = _optional(api, _path(body))
            _check(value is not None, "RouteCleanupObjectMissingBeforePlan")
            _owned(body, value)
            objects.append({"body": body, "uid": value["metadata"]["uid"]})
        plan = {
            "contract": CONTRACT,
            "target": receipt,
            "subject": args.expected_subject,
            "objects": objects,
        }
        plan["plan_sha256"] = digest(plan)
        output = _new_directory(args.directory)
        _write_new(output / "plan.json", plan)
        _sync_directory(output)
        return {
            "plan_sha256": plan["plan_sha256"],
            "objects": len(objects),
            "cluster_mutation": False,
        }
    finally:
        api.close()


def _events(directory, plan_sha256):
    events: list[dict] = []
    head = "0" * 64
    for path in sorted(directory.glob("event-*.json")):
        event = _read(path)
        _check(
            path.name == f"event-{len(events):06d}.json"
            and event["previous"] == head
            and event.get("plan_sha256") == plan_sha256
            and event["sequence"] == len(events)
            and event["sha256"] == digest({k: v for k, v in event.items() if k != "sha256"}),
            "RouteCleanupHistoryChanged",
        )
        head = event["sha256"]
        events.append(event)
    return events, head


def execute(args):
    directory = _existing_directory(args.directory)
    lock = os.open(directory / "lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    api = None
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        plan = _read(directory / "plan.json")
        _check(
            plan["contract"] == CONTRACT
            and plan["plan_sha256"]
            == digest({k: v for k, v in plan.items() if k != "plan_sha256"}),
            "RouteCleanupPlanChanged",
        )
        receipt, bodies = _rendered(args.route_directory)
        _check(
            receipt == plan["target"] and bodies == [x["body"] for x in plan["objects"]],
            "RouteCleanupPlanChanged",
        )
        events, head = _events(directory, plan["plan_sha256"])
        saved = None
        if (directory / "receipt.json").exists():
            saved = _read(directory / "receipt.json")
            _check(
                saved.get("receipt_sha256")
                == digest({k: v for k, v in saved.items() if k != "receipt_sha256"})
                and saved.get("contract") == CONTRACT
                and saved.get("plan_sha256") == plan["plan_sha256"]
                and saved.get("head") == head
                and saved.get("accepted") is True
                and saved.get("remaining") == 0
                and saved.get("execution_release_authority") is False,
                "RouteCleanupReceiptChanged",
            )

        def record(kind, **values):
            nonlocal head
            event = {
                "sequence": len(events),
                "previous": head,
                "kind": kind,
                "plan_sha256": plan["plan_sha256"],
                **values,
            }
            event["sha256"] = digest(event)
            _write_new(directory / f"event-{len(events):06d}.json", event)
            _sync_directory(directory)
            events.append(event)
            head = event["sha256"]

        api = KubectlProxyAPI(args.kubeconfig, plan["subject"], _allowed(receipt, bodies))
        _target(api, receipt, plan["subject"])
        # Preflight every surviving object before the first DELETE of each run.
        for item in plan["objects"]:
            value = _optional(api, _path(item["body"]))
            if value is not None:
                _owned(item["body"], value, item["uid"])
                _check(saved is None, "RouteCleanupObjectReappeared")
        if saved is not None:
            _target(api, receipt, plan["subject"])
            return {**saved, "rerun_current_absence_verified": True}
        for item in sorted(
            plan["objects"], key=lambda x: not x["body"]["kind"].endswith("Binding")
        ):
            _target(api, receipt, plan["subject"])
            path = _path(item["body"])
            value = _optional(api, path)
            if value is None:
                record("absent", path=path, uid=item["uid"])
                continue
            _owned(item["body"], value, item["uid"])
            if not value["metadata"].get("deletionTimestamp"):
                rv = value["metadata"]["resourceVersion"]
                record("delete-intent", path=path, uid=item["uid"], resource_version=rv)
                status, _ = api.request(
                    "DELETE",
                    path,
                    {
                        "apiVersion": "v1",
                        "kind": "DeleteOptions",
                        "preconditions": {"uid": item["uid"], "resourceVersion": rv},
                        "propagationPolicy": "Background",
                    },
                )
                record("delete-response", path=path, uid=item["uid"], status=status)
                _check(status in {200, 202, 404}, "RouteCleanupDeleteNotConfirmed")
        _target(api, receipt, plan["subject"])
        remaining = []
        for item in plan["objects"]:
            value = _optional(api, _path(item["body"]))
            if value is not None:
                _owned(item["body"], value, item["uid"])
                remaining.append(item["uid"])
        result = {
            "contract": CONTRACT,
            "plan_sha256": plan["plan_sha256"],
            "head": head,
            "remaining": len(remaining),
            "accepted": not remaining,
            "execution_release_authority": False,
        }
        if not remaining and not (directory / "receipt.json").exists():
            result["receipt_sha256"] = digest(result)
            _write_new(directory / "receipt.json", result)
            _sync_directory(directory)
        return result
    finally:
        if api is not None:
            api.close()
        os.close(lock)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "execute"))
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--route-directory", type=Path, required=True)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--expected-subject")
    args = parser.parse_args()
    if args.action == "prepare" and not args.expected_subject:
        parser.error("prepare requires --expected-subject")
    try:
        result = prepare(args) if args.action == "prepare" else execute(args)
    except Exception as error:
        parser.error(type(error).__name__)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
