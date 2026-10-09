"""Owner-private bootstrap of the existing scope worker's cluster GET identity."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from uuid import UUID, uuid4

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_evidence import digest  # noqa: E402

from scripts import run_release_pilot_scope_operator as owner  # noqa: E402

CONTRACT = "gpu-platform-scope-worker-cluster-identity/v1"
PLAN = "identity-plan.json"
RECEIPT = "identity-receipt.json"
REVOKED = "identity-revoked.json"
KEYS = {
    "contract",
    "namespace",
    "namespace_uid",
    "service_account_uid",
    "deployment_uid",
    "deployment_spec_sha256",
    "cluster_uid",
    "subject",
    "token",
    "objects",
    "sha256",
}


def objects(value):
    namespace = value["namespace"]
    owner._check(
        type(namespace) is str
        and re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", namespace)
        and namespace not in {"default", "kube-system", "kube-public", "kube-node-lease"},
        "IdentityNamespaceInvalid",
    )
    for key in ("namespace_uid", "service_account_uid", "deployment_uid", "cluster_uid", "token"):
        owner._check(str(UUID(value[key])) == value[key], "IdentityUIDInvalid")
    name = "gp-scope-identity-" + UUID(value["namespace_uid"]).hex
    metadata = {
        "name": name,
        "annotations": {
            "gpu-platform.dev/identity-install-token": value["token"],
            "gpu-platform.dev/worker-service-account-uid": value["service_account_uid"],
            "gpu-platform.dev/product-namespace-uid": value["namespace_uid"],
        },
    }
    return [
        {
            "apiVersion": "rbac.authorization.k8s.io/v1",
            "kind": "ClusterRole",
            "metadata": metadata,
            "rules": [
                {
                    "apiGroups": [""],
                    "resources": ["namespaces"],
                    "resourceNames": ["kube-system"],
                    "verbs": ["get"],
                }
            ],
        },
        {
            "apiVersion": "rbac.authorization.k8s.io/v1",
            "kind": "ClusterRoleBinding",
            "metadata": dict(metadata),
            "roleRef": {
                "apiGroup": "rbac.authorization.k8s.io",
                "kind": "ClusterRole",
                "name": name,
            },
            "subjects": [
                {
                    "kind": "ServiceAccount",
                    "name": owner.WORKER_SERVICE_ACCOUNT,
                    "namespace": namespace,
                }
            ],
        },
    ]


def paths(value):
    namespace = "/api/v1/namespaces/" + value["namespace"]
    identities = [
        namespace,
        namespace + "/serviceaccounts/" + owner.WORKER_SERVICE_ACCOUNT,
        "/apis/apps/v1/namespaces/"
        + value["namespace"]
        + "/deployments/gpu-platform-serving-scope-worker",
    ]
    base = "/apis/rbac.authorization.k8s.io/v1/"
    grants = [
        (base + plural, base + plural + "/" + item["metadata"]["name"])
        for plural, item in zip(
            ("clusterroles", "clusterrolebindings"), value["objects"], strict=True
        )
    ]
    return identities, grants


def api_for(args, value, *, write=False, delete=False):
    identities, grants = paths(value)
    allowed = {path: {"GET"} for path in [owner.CLUSTER_PATH, *identities]}
    for collection, path in grants:
        allowed[path] = {"GET", "DELETE"} if delete else {"GET"}
        if write:
            allowed[collection] = {"POST"}
    return owner.KubectlProxyAPI(args.kubeconfig, value["subject"], allowed)


def current(api, value):
    status, row = api.request("GET", owner.CLUSTER_PATH)
    owner._check(
        status == 200
        and row.get("metadata", {}).get("uid") == value["cluster_uid"]
        and not row["metadata"].get("deletionTimestamp"),
        "IdentityClusterChanged",
    )
    expected = [
        ("Namespace", "namespace_uid"),
        ("ServiceAccount", "service_account_uid"),
        ("Deployment", "deployment_uid"),
    ]
    spec_sha = None
    for path, (kind, key) in zip(paths(value)[0], expected, strict=True):
        status, row = api.request("GET", path)
        owner._check(
            status == 200
            and row.get("kind") == kind
            and row.get("metadata", {}).get("uid") == value[key]
            and not row["metadata"].get("deletionTimestamp"),
            "IdentityWorkerChanged",
        )
        if kind == "Deployment":
            owner._check(
                row["spec"]["template"]["spec"]["serviceAccountName"]
                == owner.WORKER_SERVICE_ACCOUNT,
                "IdentityWorkerChanged",
            )
            spec_sha = digest(row["spec"])
            if value.get("deployment_spec_sha256") is not None:
                owner._check(spec_sha == value["deployment_spec_sha256"], "IdentityWorkerChanged")
    return spec_sha


def read_plan(directory):
    value = owner._unique_json(
        owner.read_private(directory / PLAN, maximum=owner.MAX_PRIVATE_BYTES), "IdentityPlanInvalid"
    )
    owner._check(
        set(value) == KEYS
        and value["contract"] == CONTRACT
        and value["sha256"] == digest({k: v for k, v in value.items() if k != "sha256"})
        and value["objects"] == objects(value)
        and re.fullmatch(r"[a-f0-9]{64}", value["deployment_spec_sha256"]),
        "IdentityPlanInvalid",
    )
    return value


def save(directory, name, value):
    owner._write_new(directory / name, value)
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def prepare(args):
    value = {
        "contract": CONTRACT,
        "namespace": args.namespace,
        "namespace_uid": str(args.namespace_uid),
        "service_account_uid": str(args.service_account_uid),
        "deployment_uid": str(args.deployment_uid),
        "cluster_uid": str(args.cluster_uid),
        "subject": args.subject,
        "token": str(uuid4()),
    }
    value["objects"] = objects(value)
    api = api_for(args, value)
    try:
        value["deployment_spec_sha256"] = current(api, value)
        for _, path in paths(value)[1]:
            status, _ = api.request("GET", path)
            owner._check(status == 404, "IdentityGrantAlreadyExists")
        current(api, value)
        value["sha256"] = digest(value)
        directory = owner._new_directory(args.directory)
        save(directory, PLAN, value)
        return {
            "contract": CONTRACT,
            "sha256": value["sha256"],
            "cluster_mutation_performed": False,
        }
    finally:
        api.close()


def owned(row, desired):
    metadata = row.get("metadata", {})
    owner._check(
        row.get("apiVersion") == desired["apiVersion"]
        and row.get("kind") == desired["kind"]
        and metadata.get("name") == desired["metadata"]["name"]
        and not metadata.get("deletionTimestamp")
        and all(
            metadata.get("annotations", {}).get(k) == v
            for k, v in desired["metadata"]["annotations"].items()
        )
        and "aggregationRule" not in row
        and all(row.get(k) == desired[k] for k in ("rules", "roleRef", "subjects") if k in desired),
        "IdentityGrantOwnershipChanged",
    )
    uid = metadata.get("uid")
    owner._check(type(uid) is str and str(UUID(uid)) == uid, "IdentityGrantUIDInvalid")
    return uid


def pin(directory, index, path, uid, value):
    target = directory / f"grant-{index}.json"
    expected = {"path": path, "uid": uid, "plan_sha256": value["sha256"]}
    if os.path.lexists(target):
        existing = owner._unique_json(
            owner.read_private(target, maximum=owner.MAX_PRIVATE_BYTES), "IdentityGrantPinInvalid"
        )
        owner._check(existing == expected, "IdentityGrantUIDChanged")
    else:
        save(directory, target.name, expected)
    return expected


def verify(args):
    directory = owner._existing_directory(args.directory)
    value = read_plan(directory)
    receipt = owner._unique_json(
        owner.read_private(directory / RECEIPT, maximum=owner.MAX_PRIVATE_BYTES),
        "IdentityReceiptInvalid",
    )
    owner._check(
        set(receipt) == {"contract", "plan_sha256", "grants", "sha256"}
        and receipt["contract"] == CONTRACT
        and receipt["plan_sha256"] == value["sha256"]
        and receipt["sha256"] == digest({k: v for k, v in receipt.items() if k != "sha256"})
        and len(receipt["grants"]) == 2,
        "IdentityReceiptInvalid",
    )
    for index, ((_, path), row) in enumerate(zip(paths(value)[1], receipt["grants"], strict=True)):
        owner._check(row["path"] == path, "IdentityReceiptInvalid")
        expected = {"path": path, "uid": row["uid"], "plan_sha256": value["sha256"]}
        actual = owner._unique_json(
            owner.read_private(directory / f"grant-{index}.json", maximum=owner.MAX_PRIVATE_BYTES),
            "IdentityGrantPinInvalid",
        )
        owner._check(actual == expected, "IdentityGrantPinInvalid")
    return {
        "contract": CONTRACT,
        "receipt_sha256": receipt["sha256"],
        "historical_install_receipt": True,
        "current_authorization_verified": False,
        "native_or_GPU_or_execution_or_accounting_authority": False,
    }


def execute(args):
    directory = owner._existing_directory(args.directory)
    value = read_plan(directory)
    owner._check(not os.path.lexists(directory / REVOKED), "IdentityGrantRevoked")
    existing = os.path.lexists(directory / RECEIPT)
    if existing:
        verify(args)
    api = api_for(args, value, write=not existing)
    grants = []
    try:
        current(api, value)
        for index, ((collection, path), desired) in enumerate(
            zip(paths(value)[1], value["objects"], strict=True)
        ):
            current(api, value)
            status, row = api.request("GET", path)
            if status == 404 and not existing:
                owner._check(
                    not os.path.lexists(directory / f"grant-{index}.json"),
                    "IdentityGrantUIDChanged",
                )
                # The immutable plan is durable intent before the first remote write.
                status, row = api.request("POST", collection, desired)
            owner._check(status in (200, 201), "IdentityGrantUnavailable")
            uid = owned(row, desired)
            grants.append(pin(directory, index, path, uid, value))
        current(api, value)
        for row, desired in zip(grants, value["objects"], strict=True):
            status, observed = api.request("GET", row["path"])
            owner._check(
                status == 200 and owned(observed, desired) == row["uid"], "IdentityGrantUIDChanged"
            )
        current(api, value)
        if not existing:
            receipt = {"contract": CONTRACT, "plan_sha256": value["sha256"], "grants": grants}
            receipt["sha256"] = digest(receipt)
            save(directory, RECEIPT, receipt)
        return {
            **verify(args),
            "current_owner_and_worker_identity_verified": True,
            "named_cluster_GET_grant_verified": True,
            "grants": grants,
            "POST": api.counts["POST"],
            "DELETE": api.counts["DELETE"],
        }
    finally:
        api.close()


def revoke(args):
    directory = owner._existing_directory(args.directory)
    value = read_plan(directory)
    api = api_for(args, value, delete=True)
    try:
        status, row = api.request("GET", owner.CLUSTER_PATH)
        owner._check(
            status == 200 and row.get("metadata", {}).get("uid") == value["cluster_uid"],
            "IdentityClusterChanged",
        )
        for index in (1, 0):
            _, path = paths(value)[1][index]
            status, row = api.request("GET", path)
            if status == 404:
                continue
            owner._check(status == 200, "IdentityGrantUnavailable")
            if os.path.lexists(directory / f"grant-{index}.json"):
                # Remove our original UID even if its permissions were later altered.
                uid = row.get("metadata", {}).get("uid")
            else:
                uid = owned(row, value["objects"][index])
            pin(directory, index, path, uid, value)
            status, _ = api.request(
                "DELETE",
                path,
                {"apiVersion": "v1", "kind": "DeleteOptions", "preconditions": {"uid": uid}},
            )
            owner._check(status in (200, 202, 404), "IdentityGrantDeleteRejected")
        for _, path in paths(value)[1]:
            status, _ = api.request("GET", path)
            owner._check(status == 404, "IdentityGrantRemovalPending")
        result = {
            "contract": CONTRACT,
            "plan_sha256": value["sha256"],
            "RBAC_absent": True,
            "GPU_physical_return_or_accounting_authority": False,
        }
        if not os.path.lexists(directory / REVOKED):
            save(directory, REVOKED, result)
        else:
            observed = owner._unique_json(
                owner.read_private(directory / REVOKED, maximum=owner.MAX_PRIVATE_BYTES),
                "IdentityRevocationInvalid",
            )
            owner._check(observed == result, "IdentityRevocationInvalid")
        return result
    finally:
        api.close()


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="action", required=True)
    for action in ("prepare", "execute", "verify", "revoke"):
        command = sub.add_parser(action)
        command.add_argument("--directory", type=Path, required=True)
        if action != "verify":
            command.add_argument("--kubeconfig", type=Path, required=True)
        if action == "prepare":
            command.add_argument("--namespace", required=True)
            for name in ("namespace", "service-account", "deployment", "cluster"):
                command.add_argument("--" + name + "-uid", type=UUID, required=True)
            command.add_argument("--subject", required=True)
    args = parser.parse_args()
    try:
        result = {"prepare": prepare, "execute": execute, "verify": verify, "revoke": revoke}[
            args.action
        ](args)
    except Exception as error:
        parser.error(type(error).__name__)
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
