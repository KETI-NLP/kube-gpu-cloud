"""Durable owner installation/revocation of the existing named scope-worker policy."""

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

from gpu_platform.domain.serving_scopes import projected  # noqa: E402
from gpu_platform_evidence import digest  # noqa: E402

from scripts import run_release_pilot_scope_operator as owner  # noqa: E402
from scripts import scope_worker_identity as identity  # noqa: E402

CONTRACT = "gpu-platform-scope-worker-reconcile-install/v1"
KEYS = {
    "contract",
    "core",
    "subject",
    "worker_namespace",
    "worker_identities",
    "scope_snapshot",
    "token",
    "objects",
    "sha256",
}
PLAN = "reconcile-plan.json"
RECEIPT = "reconcile-receipt.json"
REVOKED = "reconcile-revoked.json"


def worker_paths(namespace):
    base = "/api/v1/namespaces/" + namespace
    return [
        (base, "Namespace"),
        (base + "/serviceaccounts/" + owner.WORKER_SERVICE_ACCOUNT, "ServiceAccount"),
        (
            "/apis/apps/v1/namespaces/"
            + namespace
            + "/deployments/gpu-platform-serving-scope-worker",
            "Deployment",
        ),
    ]


def objects(value):
    result = owner.worker_access_objects(value["core"], value["worker_namespace"])
    owner._check(str(UUID(value["token"])) == value["token"], "ReconcilePlanInvalid")
    pins = value["worker_identities"]
    owner._check(type(pins) is list and len(pins) == 3, "ReconcilePlanInvalid")
    for pin, (path, kind) in zip(pins, worker_paths(value["worker_namespace"]), strict=True):
        owner._check(
            set(pin) == {"path", "kind", "uid", "spec_sha256"}
            and pin["path"] == path
            and pin["kind"] == kind
            and str(UUID(pin["uid"])) == pin["uid"]
            and re.fullmatch(r"[a-f0-9]{64}", pin["spec_sha256"]),
            "ReconcilePlanInvalid",
        )
    for row in result:
        row["metadata"]["annotations"] = {
            "gpu-platform.dev/identity-install-token": value["token"],
            "gpu-platform.dev/worker-service-account-uid": pins[1]["uid"],
            "gpu-platform.dev/product-namespace-uid": pins[0]["uid"],
        }
    return result


def grants(value):
    result = []
    for row in value["objects"]:
        base = "/apis/rbac.authorization.k8s.io/v1"
        if row["metadata"].get("namespace"):
            base += "/namespaces/" + row["metadata"]["namespace"]
        plural = {
            "ClusterRole": "clusterroles",
            "ClusterRoleBinding": "clusterrolebindings",
            "Role": "roles",
            "RoleBinding": "rolebindings",
        }[row["kind"]]
        collection = base + "/" + plural
        result.append((collection, collection + "/" + row["metadata"]["name"]))
    return result


def read_plan(directory):
    value = owner._unique_json(
        owner.read_private(directory / PLAN, maximum=owner.MAX_PRIVATE_BYTES),
        "ReconcilePlanInvalid",
    )
    owner._check(
        set(value) == KEYS
        and value["contract"] == CONTRACT
        and type(value["subject"]) is str
        and bool(value["subject"])
        and value["sha256"] == digest({k: v for k, v in value.items() if k != "sha256"})
        and value["objects"] == objects(value),
        "ReconcilePlanInvalid",
    )
    return value


def api_for(args, value, *, write=False, delete=False):
    allowed = {owner.CLUSTER_PATH: {"GET"}}
    if not delete:
        allowed.update({pin["path"]: {"GET"} for pin in value["worker_identities"]})
        allowed.update({row["object_path"]: {"GET"} for row in value["core"]["objects"]})
    for collection, path in grants(value):
        allowed[path] = {"GET", "DELETE"} if delete else {"GET"}
        if write:
            allowed[collection] = {"POST"}
    return owner.KubectlProxyAPI(args.kubeconfig, value["subject"], allowed)


def cluster(api, value):
    status, row = api.request("GET", owner.CLUSTER_PATH)
    owner._check(
        status == 200
        and row.get("metadata", {}).get("uid") == value["core"]["cluster_uid"]
        and not row["metadata"].get("deletionTimestamp"),
        "ReconcileClusterChanged",
    )


def worker_current(api, value):
    for pin in value["worker_identities"]:
        status, row = api.request("GET", pin["path"])
        owner._check(
            status == 200
            and row.get("kind") == pin["kind"]
            and row.get("metadata", {}).get("uid") == pin["uid"]
            and not row["metadata"].get("deletionTimestamp")
            and digest(row.get("spec", {})) == pin["spec_sha256"],
            "ReconcileWorkerChanged",
        )
        if pin["kind"] == "Deployment":
            owner._check(
                row["spec"]["template"]["spec"]["serviceAccountName"]
                == owner.WORKER_SERVICE_ACCOUNT,
                "ReconcileWorkerChanged",
            )


def current(db, api, value):
    before = owner._worker_access_snapshot(db, value["core"])
    owner._check(digest(before) == digest(value["scope_snapshot"]), "ReconcileScopeChanged")
    cluster(api, value)
    worker_current(api, value)
    for pin in before[1]:
        status, row = api.request("GET", pin["path"])
        owner._check(
            status == 200
            and row.get("metadata", {}).get("uid") == pin["uid"]
            and not row["metadata"].get("deletionTimestamp")
            and projected(pin["body"], row),
            "ReconcileScopeObjectChanged",
        )
    owner._check(
        owner._whoami(api.kubeconfig_fd, value["subject"]) == value["subject"],
        "ReconcileSubjectChanged",
    )
    worker_current(api, value)
    owner._check(
        before == owner._worker_access_snapshot(db, value["core"]), "ReconcileScopeChanged"
    )


def prepare(args):
    source = owner._existing_directory(args.owner_directory)
    full = owner._plan(source / owner.PLAN_FILE)
    owner._check(
        owner.verify(argparse.Namespace(directory=source)).get("accepted") is True,
        "ScopeWorkerInitialOwnerIncomplete",
    )
    core = {k: full[k] for k in owner.IMMUTABLE_DESCRIPTOR_KEYS}
    policy = owner._unique_json(
        owner.read_private(source / owner.WORKER_ACCESS_FILE, maximum=owner.MAX_PRIVATE_BYTES),
        "ReconcilePolicyInvalid",
    )
    owner._check(
        policy
        == {
            "apiVersion": "v1",
            "kind": "List",
            "items": owner.worker_access_objects(core, args.worker_namespace),
        },
        "ReconcilePolicyInvalid",
    )
    value = dict(
        contract=CONTRACT,
        core=core,
        subject=full["expected_subject"],
        worker_namespace=args.worker_namespace,
        token=str(uuid4()),
    )
    value["worker_identities"] = [
        dict(path=path, kind=kind, uid=str(uid), spec_sha256="0" * 64)
        for (path, kind), uid in zip(
            worker_paths(args.worker_namespace),
            (
                args.worker_namespace_uid,
                args.worker_service_account_uid,
                args.worker_deployment_uid,
            ),
            strict=True,
        )
    ]
    value["objects"] = objects(value)
    db = owner.Database(owner._database_url(args.database_url_file), max_size=2)
    api = None
    try:
        value["scope_snapshot"] = owner._worker_access_snapshot(db, core)
        api = api_for(args, value)
        for pin in value["worker_identities"]:
            status, row = api.request("GET", pin["path"])
            owner._check(
                status == 200
                and row.get("kind") == pin["kind"]
                and row.get("metadata", {}).get("uid") == pin["uid"],
                "ReconcileWorkerChanged",
            )
            pin["spec_sha256"] = digest(row.get("spec", {}))
        current(db, api, value)
        for _, path in grants(value):
            status, _ = api.request("GET", path)
            owner._check(status == 404, "ReconcileGrantAlreadyExists")
        current(db, api, value)
        value["sha256"] = digest(value)
        directory = owner._new_directory(args.directory)
        identity.save(directory, PLAN, value)
        return dict(contract=CONTRACT, sha256=value["sha256"], cluster_mutation_performed=False)
    finally:
        if api is not None:
            api.close()
        db.close()


def owned(row, desired):
    owner._check(
        row.get("metadata", {}).get("namespace") == desired["metadata"].get("namespace"),
        "ReconcileGrantOwnershipChanged",
    )
    owner._check(
        row.get("metadata", {}).get("labels") == desired["metadata"].get("labels"),
        "ReconcileGrantOwnershipChanged",
    )
    return identity.owned(row, desired)


def verify(args):
    directory = owner._existing_directory(args.directory)
    value = read_plan(directory)
    receipt = owner._unique_json(
        owner.read_private(directory / RECEIPT, maximum=owner.MAX_PRIVATE_BYTES),
        "ReconcileReceiptInvalid",
    )
    owner._check(
        set(receipt) == {"contract", "plan_sha256", "grants", "sha256"}
        and receipt["contract"] == CONTRACT
        and receipt["plan_sha256"] == value["sha256"]
        and receipt["sha256"] == digest({k: v for k, v in receipt.items() if k != "sha256"})
        and len(receipt["grants"]) == 4,
        "ReconcileReceiptInvalid",
    )
    for index, ((_, path), pin) in enumerate(zip(grants(value), receipt["grants"], strict=True)):
        owner._check(str(UUID(pin["uid"])) == pin["uid"], "ReconcilePinInvalid")
        expected = {"path": path, "uid": pin["uid"], "plan_sha256": value["sha256"]}
        actual = owner._unique_json(
            owner.read_private(directory / f"grant-{index}.json", maximum=owner.MAX_PRIVATE_BYTES),
            "ReconcilePinInvalid",
        )
        owner._check(pin == expected == actual, "ReconcilePinInvalid")
    return dict(
        contract=CONTRACT,
        receipt_sha256=receipt["sha256"],
        historical_install_receipt=True,
        current_authorization_verified=False,
        execution_or_release_or_accounting_authority=False,
    )


def execute(args):
    directory = owner._existing_directory(args.directory)
    value = read_plan(directory)
    owner._check(not os.path.lexists(directory / REVOKED), "ReconcileGrantRevoked")
    existing = os.path.lexists(directory / RECEIPT)
    if existing:
        verify(args)
    db = owner.Database(owner._database_url(args.database_url_file), max_size=2)
    api = None
    pins = []
    try:
        api = api_for(args, value, write=not existing)
        current(db, api, value)
        for index, ((collection, path), desired) in enumerate(
            zip(grants(value), value["objects"], strict=True)
        ):
            current(db, api, value)
            status, row = api.request("GET", path)
            if status == 404 and not existing:
                owner._check(
                    not os.path.lexists(directory / f"grant-{index}.json"),
                    "IdentityGrantUIDChanged",
                )
                current(db, api, value)
                status, row = api.request("POST", collection, desired)
            owner._check(status in (200, 201), "ReconcileGrantUnavailable")
            pins.append(identity.pin(directory, index, path, owned(row, desired), value))
        current(db, api, value)
        for pin, desired in zip(pins, value["objects"], strict=True):
            status, row = api.request("GET", pin["path"])
            owner._check(
                status == 200 and owned(row, desired) == pin["uid"], "IdentityGrantUIDChanged"
            )
        current(db, api, value)
        if not existing:
            receipt = dict(contract=CONTRACT, plan_sha256=value["sha256"], grants=pins)
            receipt["sha256"] = digest(receipt)
            identity.save(directory, RECEIPT, receipt)
        return {
            **verify(args),
            "current_owner_scope_and_worker_verified": True,
            "named_scope_policy_verified": True,
            "POST": api.counts["POST"],
            "DELETE": api.counts["DELETE"],
            "grants": pins,
        }
    finally:
        if api is not None:
            api.close()
        db.close()


def revoke(args):
    """Only original RBAC UIDs; expiry/central revocation/namespace removal cannot trap cleanup."""
    directory = owner._existing_directory(args.directory)
    value = read_plan(directory)
    api = api_for(args, value, delete=True)
    try:
        cluster(api, value)
        for index in (3, 1, 2, 0):
            _, path = grants(value)[index]
            status, row = api.request("GET", path)
            if status == 404:
                continue
            owner._check(status == 200, "ReconcileGrantUnavailable")
            uid = (
                row.get("metadata", {}).get("uid")
                if os.path.lexists(directory / f"grant-{index}.json")
                else owned(row, value["objects"][index])
            )
            identity.pin(directory, index, path, uid, value)
            status, _ = api.request(
                "DELETE",
                path,
                {"apiVersion": "v1", "kind": "DeleteOptions", "preconditions": {"uid": uid}},
            )
            owner._check(status in (200, 202, 404), "ReconcileGrantDeleteRejected")
        for _, path in grants(value):
            status, _ = api.request("GET", path)
            owner._check(status == 404, "ReconcileGrantRemovalPending")
        result = dict(
            contract=CONTRACT,
            plan_sha256=value["sha256"],
            RBAC_absent=True,
            GPU_physical_return_or_accounting_authority=False,
        )
        if not os.path.lexists(directory / REVOKED):
            identity.save(directory, REVOKED, result)
        else:
            saved = owner._unique_json(
                owner.read_private(directory / REVOKED, maximum=owner.MAX_PRIVATE_BYTES),
                "ReconcileRevocationInvalid",
            )
            owner._check(saved == result, "ReconcileRevocationInvalid")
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
        if action in {"prepare", "execute"}:
            command.add_argument("--database-url-file", type=Path, required=True)
        if action == "prepare":
            command.add_argument("--owner-directory", type=Path, required=True)
            command.add_argument("--worker-namespace", required=True)
            for target in ("namespace", "service-account", "deployment"):
                command.add_argument("--worker-" + target + "-uid", type=UUID, required=True)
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
