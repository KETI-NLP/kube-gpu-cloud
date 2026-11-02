"""Install the existing route policy for a current owner-managed Ready scope.

No new policy/accounting authority: canonical route renderer, original owner
scope snapshot, exact-path transport and existing UID pins/cleanup are reused.
"""

from __future__ import annotations

import argparse
import copy
import fcntl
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

from scripts import cleanup_release_pilot_route_rbac as route  # noqa: E402
from scripts import run_release_pilot_scope_operator as owner  # noqa: E402
from scripts import scope_worker_identity as identity  # noqa: E402

CONTRACT = "gpu-platform-serving-catalog-scope-install/v1"
PLAN = "catalog-plan.json"
RECEIPT = "catalog-receipt.json"
REVOKED = "catalog-revoked.json"
KEYS = {
    "contract",
    "core",
    "scope_snapshot",
    "target",
    "render_directory",
    "subject",
    "token",
    "consumers",
    "dependencies",
    "objects",
    "sha256",
}
CONSUMERS = ("gpu-platform-api", "gpu-platform-user-serving-worker")


def objects(target, bodies, token):
    owner._check(str(UUID(token)) == token, "CatalogPlanInvalid")
    result = copy.deepcopy(bodies)
    for body in result:
        body["metadata"]["annotations"] = {
            "gpu-platform.dev/catalog-install-token": token,
            "gpu-platform.dev/product-namespace-uid": target["product_namespace_uid"],
            "gpu-platform.dev/catalog-service-account-uid": target["route_service_account_uid"],
        }
    return result


def dependency_pins(target):
    if target.get("member_graph_only") is True:
        if target.get("infrastructure_get_only") is True:
            ns = target["infrastructure_namespace"]
            return [
                dict(path="/api/v1/namespaces/" + ns["name"], uid=ns["uid"]),
                *[
                    dict(
                        path=f"{base}/namespaces/{p['namespace']}/{resource}/{p['name']}",
                        uid=p["uid"],
                    )
                    for base, resource, values in [
                        ("/api/v1", "pods", target["infrastructure_pods"]),
                        ("/apis/apps/v1", "daemonsets", target["infrastructure_daemonsets"]),
                    ]
                    for p in values
                ],
            ]
        pin = target["runtime_class"]
        return [{"path": "/apis/node.k8s.io/v1/runtimeclasses/" + pin["name"], "uid": pin["uid"]}]
    result = []
    dns = target["dns_service"]
    result.append((f"/api/v1/namespaces/{dns['namespace']}/services/{dns['name']}", dns["uid"]))
    for node in target["nodes"]:
        result.append(("/api/v1/nodes/" + node["name"], node["uid"]))
    for item in target["controllers"]:
        result.append(
            (
                f"/apis/apps/v1/namespaces/{item['namespace']}/deployments/{item['name']}",
                item["uid"],
            )
        )
    for item in target["webhooks"]:
        plural = (
            "mutatingwebhookconfigurations"
            if "mutating" in item["name"] and "validating" not in item["name"]
            else "validatingwebhookconfigurations"
        )
        result.append(
            (f"/apis/admissionregistration.k8s.io/v1/{plural}/{item['name']}", item["uid"])
        )
    pin = target["runtime_class"]
    result.append(("/apis/node.k8s.io/v1/runtimeclasses/" + pin["name"], pin["uid"]))
    return [{"path": path, "uid": uid} for path, uid in result]


def read_plan(directory):
    value = route._read(directory / PLAN)
    owner._check(
        set(value) == KEYS
        and value["contract"] == CONTRACT
        and value["sha256"] == digest({k: v for k, v in value.items() if k != "sha256"}),
        "CatalogPlanInvalid",
    )
    target, bodies = route._rendered(value["render_directory"])
    owner._check(
        value["target"] == target
        and value["objects"] == objects(target, bodies, value["token"])
        and value["dependencies"] == dependency_pins(target),
        "CatalogPlanChanged",
    )
    namespace = target["product_namespace"]
    member = target.get("member_graph_only") is True
    owner._check(len(value["consumers"]) == (0 if member else 2), "CatalogConsumerChanged")
    if member:
        owner._check(value["consumers"] == [], "CatalogConsumerChanged")
    for pin, name in zip(value["consumers"], () if member else CONSUMERS, strict=True):
        owner._check(
            set(pin) == {"path", "uid", "spec_sha256"}
            and pin["path"] == f"/apis/apps/v1/namespaces/{namespace}/deployments/{name}"
            and str(UUID(pin["uid"])) == pin["uid"]
            and re.fullmatch(r"[a-f0-9]{64}", pin["spec_sha256"]),
            "CatalogConsumerChanged",
        )
    return value


def api_for(args, value, *, write=False, revoke=False):
    allowed = route._allowed(value["target"], value["objects"])
    for body in value["objects"]:
        path = route._path(body)
        allowed[path] = {"GET", "DELETE"} if revoke else {"GET"}
        if write:
            allowed[path.rsplit("/", 1)[0]] = {"POST"}
    if not revoke:
        allowed.update(
            {
                pin["path"]: {"GET"}
                for pin in value["consumers"] + value["dependencies"] + value["scope_snapshot"][1]
            }
        )
    else:
        # Cleanup must not depend on live scope, approval, SA or consumer identity.
        allowed = {
            owner.CLUSTER_PATH: {"GET"},
            **{route._path(b): {"GET", "DELETE"} for b in value["objects"]},
        }
    return owner.KubectlProxyAPI(args.kubeconfig, value["subject"], allowed)


def current(db, api, value):
    snapshot = owner._worker_access_snapshot(db, value["core"])
    owner._check(digest(snapshot) == digest(value["scope_snapshot"]), "CatalogScopeChanged")
    if value["target"].get("member_graph_only") is True:
        target = value["target"]
        path = (
            "/api/v1/namespaces/" + value["core"]["namespace"] + "/serviceaccounts/agent-execution"
        )
        pins = [pin for pin in snapshot[1] if pin["path"] == path]
        owner._check(
            len(pins) == 1
            and pins[0]["uid"] == target["route_service_account_uid"]
            and target["product_namespace"] == value["core"]["namespace"],
            "CatalogExecutorChanged",
        )
    route._target(api, value["target"], value["subject"])
    for pin in snapshot[1]:
        status, row = api.request("GET", pin["path"])
        owner._check(
            status == 200
            and row.get("metadata", {}).get("uid") == pin["uid"]
            and not row["metadata"].get("deletionTimestamp")
            and projected(pin["body"], row),
            "CatalogScopeObjectChanged",
        )
    for pin in value["dependencies"] + value["consumers"]:
        status, row = api.request("GET", pin["path"])
        owner._check(
            status == 200
            and row.get("metadata", {}).get("uid") == pin["uid"]
            and not row["metadata"].get("deletionTimestamp"),
            "CatalogDependencyChanged",
        )
        if "spec_sha256" in pin:
            owner._check(
                digest(row.get("spec", {})) == pin["spec_sha256"]
                and row["spec"]["template"]["spec"]["serviceAccountName"]
                == value["target"]["route_service_account"],
                "CatalogConsumerChanged",
            )
    owner._check(
        snapshot == owner._worker_access_snapshot(db, value["core"]), "CatalogScopeChanged"
    )


def prepare(args):
    source = owner._existing_directory(args.owner_directory)
    full = owner._plan(source / owner.PLAN_FILE)
    owner._check(
        owner.verify(argparse.Namespace(directory=source)).get("accepted") is True,
        "CatalogOwnerIncomplete",
    )
    target, bodies = route._rendered(args.route_directory)
    owner._check(
        (
            target.get("infrastructure_get_only") is True
            and target.get("member_graph_only") is True
            and target["contract"].endswith("/v4")
        )
        or target.get("runtime_class_get_only") is True
        and (
            (target.get("member_graph_only") is True and target["contract"].endswith("/v3"))
            or (target.get("resource_budget_reads") is True and target["contract"].endswith("/v2"))
        ),
        "CatalogBoundedRouteRequired",
    )
    core = {k: full[k] for k in owner.IMMUTABLE_DESCRIPTOR_KEYS}
    owner._check(
        core["cluster_uid"] == target["cluster_uid"]
        and core["namespace"] == target["execution_namespace"]
        and core["queue"] == target["queue"],
        "CatalogScopeMismatch",
    )
    value = dict(
        contract=CONTRACT,
        core=core,
        target=target,
        render_directory=str(Path(args.route_directory)),
        subject=full["expected_subject"],
        token=str(uuid4()),
        dependencies=dependency_pins(target),
    )
    value["objects"] = objects(target, bodies, value["token"])
    owner._check(
        target.get("member_graph_only") is True
        or (args.api_deployment_uid is not None and args.user_worker_deployment_uid is not None),
        "CatalogConsumerChanged",
    )
    value["consumers"] = [
        {
            "path": f"/apis/apps/v1/namespaces/{target['product_namespace']}/deployments/{name}",
            "uid": str(uid),
            "spec_sha256": "0" * 64,
        }
        for name, uid in zip(
            () if target.get("member_graph_only") is True else CONSUMERS,
            ()
            if target.get("member_graph_only") is True
            else (args.api_deployment_uid, args.user_worker_deployment_uid),
            strict=True,
        )
    ]
    db = owner.Database(owner._database_url(args.database_url_file), max_size=2)
    api = None
    try:
        value["scope_snapshot"] = owner._worker_access_snapshot(db, core)
        namespace_pin = next(
            p
            for p in value["scope_snapshot"][1]
            if p["path"] == "/api/v1/namespaces/" + target["execution_namespace"]
        )
        owner._check(
            namespace_pin["uid"] == target["execution_namespace_uid"], "CatalogScopeMismatch"
        )
        api = api_for(args, value)
        for pin in value["consumers"]:
            status, row = api.request("GET", pin["path"])
            owner._check(
                status == 200 and row.get("metadata", {}).get("uid") == pin["uid"],
                "CatalogConsumerChanged",
            )
            pin["spec_sha256"] = digest(row.get("spec", {}))
        current(db, api, value)
        for body in value["objects"]:
            status, _ = api.request("GET", route._path(body))
            owner._check(status == 404, "CatalogGrantAlreadyExists")
        current(db, api, value)
        value["sha256"] = digest(value)
        directory = owner._new_directory(args.directory)
        identity.save(directory, PLAN, value)
        return dict(
            contract=CONTRACT,
            plan_sha256=value["sha256"],
            objects=len(bodies),
            cluster_mutation_performed=False,
        )
    finally:
        if api is not None:
            api.close()
        db.close()


def owned(row, desired, uid=None):
    route._owned(desired, row, uid)
    owner._check(
        not row["metadata"].get("deletionTimestamp")
        and all(
            row["metadata"].get("annotations", {}).get(k) == v
            for k, v in desired["metadata"]["annotations"].items()
        ),
        "CatalogGrantOwnershipChanged",
    )
    return row["metadata"]["uid"]


def intent(directory, index, desired, value):
    expected = dict(
        path=route._path(desired), body_sha256=digest(desired), plan_sha256=value["sha256"]
    )
    owner._check(
        route._read(directory / f"create-{index}.json") == expected, "CatalogIntentChanged"
    )
    return expected


def pinned(directory, index, desired, value):
    pin = route._read(directory / f"grant-{index}.json")
    owner._check(
        pin
        == {
            "path": route._path(desired),
            "uid": str(UUID(pin["uid"])),
            "plan_sha256": value["sha256"],
        },
        "CatalogPinInvalid",
    )
    return pin


def verify(args):
    directory = owner._existing_directory(args.directory)
    value = read_plan(directory)
    receipt = route._read(directory / RECEIPT)
    owner._check(
        set(receipt) == {"contract", "plan_sha256", "grants", "sha256"}
        and receipt["contract"] == CONTRACT
        and receipt["plan_sha256"] == value["sha256"]
        and receipt["sha256"] == digest({k: v for k, v in receipt.items() if k != "sha256"})
        and len(receipt["grants"]) == len(value["objects"]),
        "CatalogReceiptInvalid",
    )
    for index, (pin, desired) in enumerate(zip(receipt["grants"], value["objects"], strict=True)):
        owner._check(
            pin == route._read(directory / f"grant-{index}.json")
            and pin
            == {
                "path": route._path(desired),
                "uid": str(UUID(pin["uid"])),
                "plan_sha256": value["sha256"],
            },
            "CatalogPinInvalid",
        )
    return dict(
        contract=CONTRACT,
        receipt_sha256=receipt["sha256"],
        historical_install_receipt=True,
        current_authorization_verified=False,
        execution_or_release_or_accounting_authority=False,
    )


def execute(args):
    directory = owner._existing_directory(args.directory)
    lock = os.open(directory / "lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    db = api = None
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        value = read_plan(directory)
        owner._check(not os.path.lexists(directory / REVOKED), "CatalogGrantRevoked")
        completed = os.path.lexists(directory / RECEIPT)
        if completed:
            verify(args)
        db = owner.Database(owner._database_url(args.database_url_file), max_size=2)
        api = api_for(args, value, write=not completed)
        current(db, api, value)
        # Reopen and partial restart preflight every target before any new grant.
        for index, desired in enumerate(value["objects"]):
            path = route._path(desired)
            status, row = api.request("GET", path)
            if status == 200:
                owner._check(
                    os.path.lexists(directory / f"create-{index}.json"), "CatalogGrantForeign"
                )
                intent(directory, index, desired, value)
                uid = owned(row, desired)
                if os.path.lexists(directory / f"grant-{index}.json"):
                    owner._check(
                        pinned(directory, index, desired, value)["uid"] == uid,
                        "CatalogGrantUIDChanged",
                    )
            else:
                owner._check(
                    status == 404
                    and not completed
                    and not os.path.lexists(directory / f"grant-{index}.json"),
                    "CatalogGrantUnavailable",
                )
        pins = []
        for index, desired in enumerate(value["objects"]):
            current(db, api, value)
            path = route._path(desired)
            status, row = api.request("GET", path)
            if status == 404:
                create_intent = dict(
                    path=path, body_sha256=digest(desired), plan_sha256=value["sha256"]
                )
                file = directory / f"create-{index}.json"
                if os.path.lexists(file):
                    intent(directory, index, desired, value)
                    # A lost CREATE is not permission to resend or replace a vanished grant.
                    raise ValueError("CatalogCreateOutcomeUnknown")
                identity.save(directory, file.name, create_intent)
                current(db, api, value)
                status, row = api.request("POST", path.rsplit("/", 1)[0], desired)
            owner._check(status in {200, 201}, "CatalogGrantUnavailable")
            pins.append(identity.pin(directory, index, path, owned(row, desired), value))
        current(db, api, value)
        for pin, desired in zip(pins, value["objects"], strict=True):
            status, row = api.request("GET", pin["path"])
            owner._check(
                status == 200 and owned(row, desired, pin["uid"]) == pin["uid"],
                "CatalogGrantUIDChanged",
            )
        if not completed:
            receipt = dict(contract=CONTRACT, plan_sha256=value["sha256"], grants=pins)
            receipt["sha256"] = digest(receipt)
            identity.save(directory, RECEIPT, receipt)
        return {
            **verify(args),
            "current_owner_scope_and_consumers_verified": True,
            "POST": api.counts["POST"],
            "DELETE": api.counts["DELETE"],
            "grants": pins,
        }
    finally:
        if api is not None:
            api.close()
        if db is not None:
            db.close()
        os.close(lock)


def revoke_current(api, value):
    owner._whoami(api.kubeconfig_fd, value["subject"])
    status, cluster = api.request("GET", owner.CLUSTER_PATH)
    owner._check(
        status == 200
        and cluster.get("metadata", {}).get("uid") == value["core"]["cluster_uid"]
        and not cluster["metadata"].get("deletionTimestamp"),
        "CatalogClusterChanged",
    )


def revoke_pin(directory, index, desired, value, row):
    if os.path.lexists(directory / f"grant-{index}.json"):
        pin = pinned(directory, index, desired, value)
        route._owned(desired, row, pin["uid"])
        return pin
    owner._check(os.path.lexists(directory / f"create-{index}.json"), "CatalogGrantForeign")
    intent(directory, index, desired, value)
    return identity.pin(directory, index, route._path(desired), owned(row, desired), value)


def delete_history(directory, value):
    """Validate durable requests/results; a missing result is not a retry grant."""
    histories: dict[int, list[int | None]] = {}
    expected_results = set()
    for path in directory.glob("delete-*.json"):
        if path.name.startswith("delete-result-"):
            continue
        match = re.fullmatch(r"delete-(0|[1-9][0-9]*)-([a-f0-9-]{36})\.json", path.name)
        if match is None:
            raise ValueError("CatalogDeleteHistoryInvalid")
        index, token = int(match[1]), match[2]
        owner._check(
            index < len(value["objects"]) and str(UUID(token)) == token,
            "CatalogDeleteHistoryInvalid",
        )
        desired = value["objects"][index]
        pin = pinned(directory, index, desired, value)
        request = route._read(path)
        owner._check(
            set(request) == {"path", "uid", "resource_version", "plan_sha256"}
            and request["path"] == route._path(desired)
            and request["uid"] == pin["uid"]
            and request["plan_sha256"] == value["sha256"]
            and isinstance(request["resource_version"], str)
            and bool(request["resource_version"]),
            "CatalogDeleteHistoryInvalid",
        )
        result_name = f"delete-result-{index}-{token}.json"
        expected_results.add(result_name)
        status = None
        if os.path.lexists(directory / result_name):
            result = route._read(directory / result_name)
            owner._check(
                set(result) == {"request_sha256", "status"}
                and result["request_sha256"] == digest(request)
                and type(result["status"]) is int
                and 100 <= result["status"] <= 599,
                "CatalogDeleteHistoryInvalid",
            )
            status = result["status"]
        histories.setdefault(index, []).append(status)
    owner._check(
        all(path.name in expected_results for path in directory.glob("delete-result-*.json")),
        "CatalogDeleteHistoryInvalid",
    )
    return histories


def delete_may_send(statuses):
    # Only a definitive CAS conflict permits a fresh request after current checks.
    # Absent original UIDs are reconciled by GET, including legacy lost responses.
    for status in statuses:
        owner._check(status == 409, "CatalogDeleteOutcomeUnknownNoResend")


def revoke(args):
    directory = owner._existing_directory(args.directory)
    value = read_plan(directory)
    lock = os.open(directory / "lock", os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    api = None
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        api = api_for(args, value, revoke=True)
        revoke_current(api, value)
        saved = os.path.lexists(directory / REVOKED)
        ordered = sorted(
            enumerate(value["objects"]), key=lambda pair: not pair[1]["kind"].endswith("Binding")
        )
        histories = delete_history(directory, value)
        # Reject any foreign/replaced target before removing even the first binding.
        for index, desired in ordered:
            status, row = api.request("GET", route._path(desired))
            owner._check(status in {200, 404}, "CatalogGrantUnavailable")
            if status == 200:
                owner._check(not saved, "CatalogRevokedGrantReappeared")
                revoke_pin(directory, index, desired, value, row)
                if not row["metadata"].get("deletionTimestamp"):
                    delete_may_send(histories.get(index, []))
        for index, desired in ordered:
            revoke_current(api, value)
            path = route._path(desired)
            status, row = api.request("GET", path)
            if status == 404:
                continue
            owner._check(status == 200 and not saved, "CatalogRevokedGrantReappeared")
            pin = revoke_pin(directory, index, desired, value, row)
            if not row["metadata"].get("deletionTimestamp"):
                delete_may_send(histories.get(index, []))
                token = str(uuid4())
                request = dict(
                    path=path,
                    uid=pin["uid"],
                    resource_version=row["metadata"]["resourceVersion"],
                    plan_sha256=value["sha256"],
                )
                identity.save(
                    directory,
                    f"delete-{index}-{token}.json",
                    request,
                )
                revoke_current(api, value)
                status, _ = api.request(
                    "DELETE",
                    path,
                    {
                        "apiVersion": "v1",
                        "kind": "DeleteOptions",
                        "preconditions": {
                            "uid": pin["uid"],
                            "resourceVersion": row["metadata"]["resourceVersion"],
                        },
                    },
                )
                identity.save(
                    directory,
                    f"delete-result-{index}-{token}.json",
                    dict(request_sha256=digest(request), status=status),
                )
                owner._check(status in {200, 202, 404}, "CatalogGrantDeleteRejected")
        for desired in value["objects"]:
            status, _ = api.request("GET", route._path(desired))
            owner._check(status == 404, "CatalogGrantRemovalPending")
        result = dict(
            contract=CONTRACT,
            plan_sha256=value["sha256"],
            RBAC_absent=True,
            GPU_physical_return_or_accounting_authority=False,
        )
        if not saved:
            identity.save(directory, REVOKED, result)
        else:
            owner._check(route._read(directory / REVOKED) == result, "CatalogRevocationInvalid")
        return {**result, "POST": api.counts["POST"], "DELETE": api.counts["DELETE"]}
    finally:
        if api is not None:
            api.close()
        os.close(lock)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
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
            command.add_argument("--route-directory", type=Path, required=True)
            command.add_argument("--api-deployment-uid", type=UUID)
            command.add_argument("--user-worker-deployment-uid", type=UUID)
    args = parser.parse_args()
    try:
        result = {"prepare": prepare, "execute": execute, "verify": verify, "revoke": revoke}[
            args.action
        ](args)
    except Exception as error:
        parser.error(type(error).__name__)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
