"""Opt-in test-cluster bootstrap: create reviewed objects, never replace existing resources.

Controllers remain installed for subsequent development. Records contain only names/UIDs,
never tokens or certificate keys. Existing historical databases are not accessed.
"""

import argparse
import hashlib
import json
import time
from datetime import UTC, datetime
from pathlib import Path

from gateway_live_scope import CLUSTER_UID, Scope, save

PLURALS = {
    "Namespace": "namespaces",
    "ServiceAccount": "serviceaccounts",
    "ConfigMap": "configmaps",
    "Secret": "secrets",
    "Service": "services",
    "Deployment": "deployments",
    "Job": "jobs",
    "Role": "roles",
    "ClusterRole": "clusterroles",
    "RoleBinding": "rolebindings",
    "ClusterRoleBinding": "clusterrolebindings",
    "CustomResourceDefinition": "customresourcedefinitions",
    "MutatingWebhookConfiguration": "mutatingwebhookconfigurations",
    "ValidatingWebhookConfiguration": "validatingwebhookconfigurations",
}


def collection(body):
    prefix = "/api/v1" if body["apiVersion"] == "v1" else "/apis/" + body["apiVersion"]
    if body["metadata"].get("namespace"):
        prefix += "/namespaces/" + body["metadata"]["namespace"]
    return prefix + "/" + PLURALS[body["kind"]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kubeconfig", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--record", type=Path, required=True)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    raw = args.manifest.read_bytes()
    bodies = json.loads(raw)["items"]
    record = {
        "started_at": datetime.now(UTC).isoformat(),
        "manifest_sha256": hashlib.sha256(raw).hexdigest(),
        "created": [],
        "ready": False,
    }
    if args.record.exists():
        if not args.resume:
            raise ValueError("record exists; explicit resume required")
        record = json.loads(args.record.read_text())
        if record["manifest_sha256"] != hashlib.sha256(raw).hexdigest():
            raise ValueError("manifest changed")
    scope = Scope(args.kubeconfig, args.record.parent)
    try:
        if scope.call("GET", "/api/v1/namespaces/kube-system")["metadata"]["uid"] != CLUSTER_UID:
            raise ValueError("cluster UID mismatch")
        old = {x["path"]: x for x in record["created"]}
        # Check every name before making the first change.
        for body in bodies:
            path = collection(body) + "/" + body["metadata"]["name"]
            r = scope.admin.get(path.lstrip("/"))
            if path in old:
                if r.status_code != 200 or r.json()["metadata"]["uid"] != old[path]["uid"]:
                    raise ValueError("owned resource UID changed")
            elif r.status_code != 404:
                raise ValueError("resource already exists or cannot be inspected: " + path)
        save(args.record, record)
        order = {"Namespace": 0, "CustomResourceDefinition": 1}
        for body in sorted(bodies, key=lambda b: order.get(b["kind"], 2)):
            path = collection(body) + "/" + body["metadata"]["name"]
            if path in old:
                continue
            record["uncertain_create"] = path
            save(args.record, record)
            made = scope.call("POST", collection(body), body)
            record["created"].append(
                {"kind": body["kind"], "path": path, "uid": made["metadata"]["uid"]}
            )
            record["uncertain_create"] = None
            save(args.record, record)
        targets = [r for r in record["created"] if r["kind"] == "Deployment"]
        deadline = time.monotonic() + 600
        while time.monotonic() < deadline:
            statuses = {}
            for target in targets:
                value = scope.call("GET", target["path"])
                if value["metadata"]["uid"] != target["uid"]:
                    raise ValueError("deployment identity changed")
                statuses[target["path"]] = value.get("status", {}).get("availableReplicas", 0)
            print(json.dumps({"available": statuses}), flush=True)
            if all(x >= 1 for x in statuses.values()):
                record["ready"] = True
                record["finished_at"] = datetime.now(UTC).isoformat()
                record["available"] = statuses
                save(args.record, record)
                return
            time.sleep(10)
        raise TimeoutError("controller readiness deadline")
    except BaseException as error:
        record["error_type"] = type(error).__name__
        save(args.record, record)
        raise
    finally:
        scope.admin.close()


if __name__ == "__main__":
    main()
