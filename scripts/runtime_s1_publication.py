"""Publish a public commitment to the two original pre-reservation journal receipts."""

import argparse
import json
import re
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha, uuid


def name(deployment, scope=None):
    base = "gp-s1-" + str(UUID(str(deployment)))
    return base if scope is None else base + "." + str(UUID(str(scope)))


def start_pod_name(template_name, spec, attempt):
    pins = [
        item
        for container in spec.get("containers", [])
        for item in container.get("env", [])
        if item["name"] == "GP_START_ATTEMPT"
    ]
    if not pins:
        return template_name
    if pins != [{"name": "GP_START_ATTEMPT", "value": attempt}] or str(UUID(attempt)) != attempt:
        raise ValueError("start Pod template belongs to a different attempt")
    return "gp-start-" + attempt


def check(condition):
    if not condition:
        raise ValueError("S1PublicationMismatch")


def request(placement, boots, attempts=None):
    runtime = placement["runtime"]
    nodes = runtime["nodes"]
    check(len(nodes) == len(boots) == 2 and {n["uid"] for n in nodes} == boots.keys())
    expected = {
        "deployment_id": placement["deployment_id"],
        "scope_id": runtime["scope_id"],
        "namespace_uid": runtime["namespace"]["uid"],
        "cluster_uid": runtime["cluster_uid"],
        "nodes": dict(boots),
    }
    for key in ("deployment_id", "scope_id", "namespace_uid", "cluster_uid"):
        uuid(expected[key])
    for node, boot in boots.items():
        uuid(node)
        uuid(boot)
    if attempts is not None:
        check(isinstance(attempts, dict) and attempts.keys() == boots.keys())
        for attempt in attempts.values():
            uuid(attempt)
        check(len(set(attempts.values())) == 2)
        expected["attempts"] = dict(attempts)
    return expected


def read_request(get, namespace, request_uid, expected):
    uuid(request_uid)
    check(re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", namespace))
    resource = name(expected["deployment_id"])
    obj = get(f"/api/v1/namespaces/{namespace}/configmaps/{resource}")
    if obj["metadata"]["uid"] != request_uid:
        # A sealed deployment record stays at its original name and UID. Only
        # a fresh approved workspace can address a second publication.
        check(
            obj["kind"] == "ConfigMap"
            and obj["metadata"]["namespace"] == namespace
            and obj["metadata"]["name"] == resource
            and not obj["metadata"].get("deletionTimestamp")
            and obj.get("immutable") is True
            and set(obj["data"]) == {"request.json", "result.json"}
        )
        previous = json.loads(obj["data"]["request.json"])
        check(
            previous["deployment_id"] == expected["deployment_id"]
            and previous["cluster_uid"] == expected["cluster_uid"]
            and previous["scope_id"] != expected["scope_id"]
            and previous["namespace_uid"] != expected["namespace_uid"]
            and set(previous["attempts"].values()).isdisjoint(expected["attempts"].values())
        )
        resource = name(expected["deployment_id"], expected["scope_id"])
        obj = get(f"/api/v1/namespaces/{namespace}/configmaps/{resource}")
    meta = obj["metadata"]
    check(
        obj["kind"] == "ConfigMap"
        and meta["uid"] == request_uid
        and meta["namespace"] == namespace
        and meta["name"] == resource
        and not meta.get("deletionTimestamp")
        and not obj.get("binaryData")
        and json.loads(obj["data"]["request.json"]) == expected
    )
    return obj


def status(get, namespace, request_uid, placement, boots, attempts=None):
    expected = request(placement, boots, attempts)
    obj = read_request(get, namespace, request_uid, expected)
    data = obj["data"]
    if set(data) == {"request.json"}:
        check(not obj.get("immutable"))
        return {"state": "PendingOriginal", "request_uid": request_uid}
    check(obj.get("immutable") is True and set(data) == {"request.json", "result.json"})
    result = json.loads(data["result.json"])
    receipts = result["receipts"]
    check(
        result == {"profile": "gpu-platform-original-s1-pair/v1", **expected, "receipts": receipts}
    )
    check(type(receipts) is dict and receipts.keys() == boots.keys())
    for uid, row in receipts.items():
        check(
            set(row) == {"attempt_id", "boot_id", "header_sha256", "event_head", "originals_sha256"}
        )
        uuid(row["attempt_id"])
        check(row["boot_id"] == boots[uid])
        if attempts is not None:
            check(row["attempt_id"] == attempts[uid])
        for field in ("header_sha256", "event_head", "originals_sha256"):
            sha(row[field])
    check(len({r["attempt_id"] for r in receipts.values()}) == 2)
    return {
        "state": "OriginalPairPublished",
        "request_uid": request_uid,
        "result_sha256": digest(result),
    }


def publish(kube, namespace, request_uid, placement, originals, *, attempts=None):
    runtime = placement["runtime"]
    nodes = {node["uid"]: node for node in runtime["nodes"]}
    check(len(nodes) == len(originals) == 2 and nodes.keys() == originals.keys())
    receipts = {}
    for uid, report in originals.items():
        original = report["originals"]
        target = original["startup"]["journal"]["host_bootstrap"]["target"]
        journal = original["bootstrap_journal"]
        check(
            report["event"] == "NativeExecutionBootstrapRetained"
            and report["prepared_before_reserve"] is True
            and report["originals_alive"] is True
            and report["no_runtime_attempt"] is True
            and report["same_private_FDs"] is True
            and report["originals_sha256"] == digest(original)
            and journal["runtime_attempted"] is False
            and target["cluster_uid"] == runtime["cluster_uid"]
            and target["trial_namespace_uid"] == runtime["namespace"]["uid"]
            and target["node_uid"] == uid
            and target["node"] == nodes[uid]["name"]
        )
        sha(journal["header_sha256"])
        sha(journal["event_head"])
        receipts[uid] = {
            "attempt_id": str(UUID(original["startup"]["journal"]["attempt_id"])),
            "boot_id": target["boot_id"],
            "header_sha256": journal["header_sha256"],
            "event_head": journal["event_head"],
            "originals_sha256": report["originals_sha256"],
        }
    check(len({r["attempt_id"] for r in receipts.values()}) == 2)
    expected = request(
        placement, {uid: receipt["boot_id"] for uid, receipt in receipts.items()}, attempts
    )
    if attempts is not None:
        check({uid: row["attempt_id"] for uid, row in receipts.items()} == attempts)
    payload = canonical(
        {"profile": "gpu-platform-original-s1-pair/v1", **expected, "receipts": receipts}
    ).decode()

    def read():
        return read_request(kube.get, namespace, request_uid, expected)

    def verified(obj):
        check(
            obj.get("immutable") is True
            and set(obj["data"]) == {"request.json", "result.json"}
            and obj["data"]["result.json"] == payload
        )
        return {"request_uid": request_uid, "result_sha256": digest(json.loads(payload))}

    obj = read()
    if obj.get("immutable"):
        return verified(obj)
    check(set(obj["data"]) == {"request.json"})
    operations = [
        {"op": "test", "path": "/metadata/uid", "value": request_uid},
        {
            "op": "test",
            "path": "/metadata/resourceVersion",
            "value": obj["metadata"]["resourceVersion"],
        },
        {"op": "add", "path": "/data/result.json", "value": payload},
        {"op": "add", "path": "/immutable", "value": True},
    ]
    check(
        datetime.fromisoformat(runtime["issued_at"])
        <= datetime.now(UTC)
        < datetime.fromisoformat(runtime["expires_at"])
    )
    try:
        kube._run(
            [
                "patch",
                "configmap",
                obj["metadata"]["name"],
                "-n",
                namespace,
                "--type=json",
                "--patch-file=/dev/stdin",
                "-o",
                "name",
            ],
            body=canonical(operations),
        )
    except Exception:
        # A committed write may lose its response. Accept only its exact content.
        return verified(read())
    return verified(read())


def main():
    parser = argparse.ArgumentParser(description="Read the named pre-reservation S1 publication.")
    parser.add_argument(
        "--placement", type=Path, required=True, help="Placement response containing profile"
    )
    parser.add_argument(
        "--boots", type=Path, required=True, help="Expected boot IDs keyed by node UID"
    )
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--attempts", type=Path, help="Declared original attempt IDs by node UID")
    parser.add_argument("--request-uid", required=True)
    parser.add_argument("--kubeconfig")
    args = parser.parse_args()
    cmd = ["kubectl"]
    if args.kubeconfig:
        cmd.extend(["--kubeconfig", args.kubeconfig])

    def get(path):
        return json.loads(
            subprocess.check_output(
                [*cmd, "--request-timeout=10s", "get", "--raw", path], timeout=15
            )
        )

    placement = json.loads(args.placement.read_bytes())["profile"]
    boots = json.loads(args.boots.read_bytes())
    attempts = json.loads(args.attempts.read_bytes()) if args.attempts else None
    print(json.dumps(status(get, args.namespace, args.request_uid, placement, boots, attempts)))


if __name__ == "__main__":
    main()
