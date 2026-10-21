"""Owner installation of one CRI selector; never node-handler/GPU authority."""

from __future__ import annotations

import argparse
import fcntl
import os
import sys
from contextlib import contextmanager
from pathlib import Path
from uuid import UUID, uuid4

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_contracts.dependencies import check_runtime_class  # noqa: E402
from gpu_platform_evidence import digest  # noqa: E402

from scripts import run_release_pilot_scope_operator as owner  # noqa: E402
from scripts import scope_worker_identity as identity  # noqa: E402

CONTRACT = "gpu-platform-runtime-class-install/v1"
NAME = "gpu-platform-scoped"
COLLECTION = "/apis/node.k8s.io/v1/runtimeclasses"
OBJECT = COLLECTION + "/" + NAME
PLAN = "runtime-class-plan.json"
PIN = "runtime-class-pin.json"
RECEIPT = "runtime-class-receipt.json"
INTENT = "runtime-class-create-intent.json"
REVOKED = "runtime-class-revoked.json"


def uid(value):
    owner._check(type(value) is str and str(UUID(value)) == value, "RuntimeClassUIDInvalid")
    return value


def declaration(value):
    owner._check(
        type(value) is dict and set(value) == {"cluster_uid", "product_namespace", "nodes"},
        "RuntimeClassInputInvalid",
    )
    uid(value["cluster_uid"])
    namespace = value["product_namespace"]
    owner._check(
        type(namespace) is dict and set(namespace) == {"name", "uid"}, "RuntimeClassInputInvalid"
    )
    uid(namespace["uid"])
    owner._check(
        owner.re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", namespace["name"])
        and namespace["name"] not in {"default", "kube-system", "kube-public", "kube-node-lease"},
        "RuntimeClassInputInvalid",
    )
    nodes = value["nodes"]
    owner._check(type(nodes) is list and len(nodes) == 2, "RuntimeClassInputInvalid")
    for node in nodes:
        owner._check(
            type(node) is dict
            and set(node) == {"name", "uid", "boot_id", "architecture"}
            and type(node["name"]) is str
            and owner.re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?", node["name"])
            and node["architecture"] in {"amd64", "arm64"},
            "RuntimeClassInputInvalid",
        )
        uid(node["uid"])
        uid(node["boot_id"])
    owner._check(
        len({n["name"] for n in nodes}) == len({n["uid"] for n in nodes}) == 2,
        "RuntimeClassInputInvalid",
    )
    return value


def desired(value):
    declaration(value["input"])
    uid(value["token"])
    return {
        "apiVersion": "node.k8s.io/v1",
        "kind": "RuntimeClass",
        "metadata": {
            "name": NAME,
            "annotations": {
                "gpu-platform.dev/runtime-class-install-token": value["token"],
                "gpu-platform.dev/product-namespace-uid": value["input"]["product_namespace"][
                    "uid"
                ],
                "gpu-platform.dev/cluster-uid": value["input"]["cluster_uid"],
            },
        },
        "handler": NAME,
    }


def read(directory, name):
    return owner._unique_json(
        owner.read_private(directory / name, maximum=owner.MAX_PRIVATE_BYTES),
        "RuntimeClassRecordInvalid",
    )


def plan(directory):
    value = read(directory, PLAN)
    owner._check(
        set(value) == {"contract", "input", "subject", "token", "object", "sha256"}
        and value["contract"] == CONTRACT
        and type(value["subject"]) is str
        and value["subject"]
        and value["object"] == desired(value)
        and value["sha256"] == digest({k: v for k, v in value.items() if k != "sha256"}),
        "RuntimeClassPlanInvalid",
    )
    return value


def api_for(args, value, *, write=False, cleanup=False):
    allowed = {owner.CLUSTER_PATH: {"GET"}, OBJECT: {"GET", "DELETE"} if cleanup else {"GET"}}
    if not cleanup:
        allowed["/api/v1/namespaces/" + value["input"]["product_namespace"]["name"]] = {"GET"}
        allowed.update({"/api/v1/nodes/" + n["name"]: {"GET"} for n in value["input"]["nodes"]})
    if write:
        allowed[COLLECTION] = {"POST"}
    return owner.KubectlProxyAPI(args.kubeconfig, value["subject"], allowed)


def current(api, value, *, cleanup=False):
    pins = value["input"]
    status, row = api.request("GET", owner.CLUSTER_PATH)
    owner._check(
        status == 200
        and row.get("metadata", {}).get("uid") == pins["cluster_uid"]
        and not row["metadata"].get("deletionTimestamp"),
        "RuntimeClassClusterChanged",
    )
    if not cleanup:
        namespace = pins["product_namespace"]
        status, row = api.request("GET", "/api/v1/namespaces/" + namespace["name"])
        owner._check(
            status == 200
            and row.get("metadata", {}).get("uid") == namespace["uid"]
            and not row["metadata"].get("deletionTimestamp"),
            "RuntimeClassProductChanged",
        )
        for node in pins["nodes"]:
            status, row = api.request("GET", "/api/v1/nodes/" + node["name"])
            owner._check(
                status == 200
                and row.get("metadata", {}).get("uid") == node["uid"]
                and not row["metadata"].get("deletionTimestamp")
                and row["status"]["nodeInfo"]["bootID"] == node["boot_id"]
                and row["metadata"]["labels"]["kubernetes.io/arch"] == node["architecture"]
                and row["metadata"]["labels"]["kubernetes.io/os"] == "linux"
                and not row.get("spec", {}).get("unschedulable", False)
                and any(
                    c["type"] == "Ready" and c["status"] == "True"
                    for c in row["status"]["conditions"]
                ),
                "RuntimeClassNodeChanged",
            )
    owner._check(
        owner._whoami(api.kubeconfig_fd, value["subject"]) == value["subject"],
        "RuntimeClassSubjectChanged",
    )


def owned(row, value):
    original = value["object"]
    metadata = row.get("metadata", {})
    original_uid = uid(metadata.get("uid"))
    check_runtime_class(
        {
            "contract": "user-serving-runtime-class-v1",
            "object": {"name": NAME, "uid": original_uid},
            "handler": NAME,
        },
        row,
    )
    owner._check(
        metadata.get("annotations", {}) == original["metadata"]["annotations"],
        "RuntimeClassOwnershipChanged",
    )
    return original_uid


@contextmanager
def locked(directory):
    directory = owner._existing_directory(directory)
    try:
        identity.save(directory, "runtime-class.lock", {})
    except FileExistsError:
        pass
    # Only the inode carries flock ownership, not the sentinel's JSON content.
    # O_EXCL publishes that inode before save() writes: a contender (or a
    # restart after that point) must also be able to lock the empty sentinel.
    # Authoritative plan/intent/pin/receipt reads still require nonempty files.
    fd, _ = owner.private_fd(directory / "runtime-class.lock", maximum=64, nonempty=False)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield directory
    finally:
        os.close(fd)


def prepare(args):
    values = declaration(read(Path(args.input_file).parent, Path(args.input_file).name))
    value = {"contract": CONTRACT, "input": values, "subject": args.subject, "token": str(uuid4())}
    value["object"] = desired(value)
    api = api_for(args, value)
    try:
        current(api, value)
        status, _ = api.request("GET", OBJECT)
        owner._check(status == 404, "RuntimeClassAlreadyExists")
        current(api, value)
        value["sha256"] = digest(value)
        directory = owner._new_directory(args.directory)
        identity.save(directory, PLAN, value)
        return {
            "contract": CONTRACT,
            "plan_sha256": value["sha256"],
            "cluster_mutation_performed": False,
        }
    finally:
        api.close()


def verify(args):
    directory = owner._existing_directory(args.directory)
    value = plan(directory)
    receipt = read(directory, RECEIPT)
    expected = {"path": OBJECT, "uid": uid(receipt["uid"]), "plan_sha256": value["sha256"]}
    owner._check(
        receipt == expected
        and read(directory, PIN) == expected
        and read(directory, INTENT) == {"plan_sha256": value["sha256"]},
        "RuntimeClassReceiptInvalid",
    )
    return {
        "contract": CONTRACT,
        **expected,
        "historical_install_receipt": True,
        "current_authorization_verified": False,
        "node_handler_verified": False,
        "execution_or_GPU_or_accounting_authority": False,
    }


def execute(args):
    with locked(args.directory) as directory:
        value = plan(directory)
        owner._check(not os.path.lexists(directory / REVOKED), "RuntimeClassRevoked")
        if os.path.lexists(directory / INTENT):
            owner._check(
                read(directory, INTENT) == {"plan_sha256": value["sha256"]},
                "RuntimeClassIntentInvalid",
            )
        complete = os.path.lexists(directory / RECEIPT)
        if complete:
            verify(args)
        api = api_for(args, value, write=not complete)
        try:
            current(api, value)
            status, row = api.request("GET", OBJECT)
            if status == 404:
                owner._check(
                    not complete
                    and not os.path.lexists(directory / INTENT)
                    and not os.path.lexists(directory / PIN),
                    "RuntimeClassCreateOutcomeUnknown",
                )
                current(api, value)  # GET-induced revocation/change must precede POST.
                identity.save(directory, INTENT, {"plan_sha256": value["sha256"]})
                status, row = api.request("POST", COLLECTION, value["object"])
            owner._check(status in (200, 201), "RuntimeClassUnavailable")
            original_uid = owned(row, value)
            expected = {"path": OBJECT, "uid": original_uid, "plan_sha256": value["sha256"]}
            if os.path.lexists(directory / PIN):
                owner._check(read(directory, PIN) == expected, "RuntimeClassUIDChanged")
            else:
                owner._check(
                    os.path.lexists(directory / INTENT), "RuntimeClassOriginalIntentMissing"
                )
                identity.save(directory, PIN, expected)
            current(api, value)
            status, row = api.request("GET", OBJECT)
            owner._check(
                status == 200 and owned(row, value) == original_uid, "RuntimeClassUIDChanged"
            )
            current(api, value)
            if not complete:
                identity.save(directory, RECEIPT, expected)
            return {
                **verify(args),
                "current_selector_metadata_verified": True,
                "POST": api.counts["POST"],
                "DELETE": api.counts["DELETE"],
            }
        finally:
            api.close()


def revoke(args):
    with locked(args.directory) as directory:
        value = plan(directory)
        api = api_for(args, value, cleanup=True)
        try:
            current(api, value, cleanup=True)
            status, row = api.request("GET", OBJECT)
            if status != 404:
                owner._check(status == 200, "RuntimeClassUnavailable")
                if os.path.lexists(directory / PIN):
                    pin = read(directory, PIN)
                    original_uid = uid(pin["uid"])
                    owner._check(
                        pin
                        == {"path": OBJECT, "uid": original_uid, "plan_sha256": value["sha256"]},
                        "RuntimeClassPinInvalid",
                    )
                    owner._check(
                        uid(row["metadata"]["uid"]) == original_uid, "RuntimeClassUIDChanged"
                    )
                else:
                    owner._check(
                        os.path.lexists(directory / INTENT), "RuntimeClassOriginalIntentMissing"
                    )
                    owner._check(
                        read(directory, INTENT) == {"plan_sha256": value["sha256"]},
                        "RuntimeClassIntentInvalid",
                    )
                    original_uid = owned(row, value)
                    identity.save(
                        directory,
                        PIN,
                        {"path": OBJECT, "uid": original_uid, "plan_sha256": value["sha256"]},
                    )
                current(api, value, cleanup=True)
                status, _ = api.request(
                    "DELETE",
                    OBJECT,
                    {
                        "apiVersion": "v1",
                        "kind": "DeleteOptions",
                        "preconditions": {"uid": original_uid},
                    },
                )
                owner._check(status in (200, 202, 404), "RuntimeClassDeleteRejected")
            status, _ = api.request("GET", OBJECT)
            owner._check(status == 404, "RuntimeClassRemovalPending")
            result = {
                "plan_sha256": value["sha256"],
                "selector_absent": True,
                "GPU_physical_return_or_accounting_authority": False,
            }
            if os.path.lexists(directory / REVOKED):
                owner._check(read(directory, REVOKED) == result, "RuntimeClassRevocationInvalid")
            else:
                identity.save(directory, REVOKED, result)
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
            command.add_argument("--input-file", type=Path, required=True)
            command.add_argument("--subject", required=True)
    args = parser.parse_args()
    try:
        result = {"prepare": prepare, "execute": execute, "verify": verify, "revoke": revoke}[
            args.action
        ](args)
    except Exception as error:
        parser.error(type(error).__name__)
    print(owner.json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
