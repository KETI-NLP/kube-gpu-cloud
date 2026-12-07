"""Render one exact user-LWS route RBAC scope for the pilot ServiceAccount."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import sys
from collections import defaultdict
from pathlib import Path
from uuid import UUID

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.runtime_evidence_directory import (  # noqa: E402
    create_directory,
    current_directory,
    directory_pin,
)

SAFE = set("abcdefghijklmnopqrstuvwxyz0123456789-.")


def check(value: bool, reason: str) -> None:
    if not value:
        raise ValueError(reason)


def name(value: str) -> str:
    check(
        isinstance(value, str)
        and 0 < len(value) <= 63
        and value[0].isalnum()
        and value[-1].isalnum()
        and set(value) <= SAFE,
        "safe Kubernetes name required",
    )
    return value


def private_directory(path: Path) -> Path:
    return create_directory(path)  # Explicit private durable parent, not /tmp-only custody.


def write_new(path: Path, value: bytes) -> None:
    descriptor = os.open(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
        0o600,
    )
    try:
        offset = 0
        while offset < len(value):
            written = os.write(descriptor, value[offset:])
            check(written > 0, "route RBAC write failed")
            offset += written
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def pinned(values: list[str], *, pair=False) -> list[dict[str, str]]:
    result = []
    for raw in values:
        identity, uid = raw.rsplit("=", 1)
        UUID(uid)
        if pair:
            namespace, resource = identity.split("/", 1)
            result.append({"namespace": name(namespace), "name": name(resource), "uid": uid})
        else:
            result.append({"name": name(identity), "uid": uid})
    check(
        len({json.dumps(item, sort_keys=True) for item in result}) == len(result), "duplicate pin"
    )
    return result


def _infrastructure_reads(args, namespace, namespace_uid, account_uid, cluster_uid):
    """Named infrastructure reads for the SAME executor, never GPU authority."""
    check(
        getattr(args, "runtime_class", None) is None, "infrastructure reads exclude runtime grants"
    )
    infrastructure = pinned([args.infrastructure_namespace])[0]
    infrastructure["uid"] = str(UUID(infrastructure["uid"]))
    check(infrastructure["name"] != namespace, "isolated infrastructure namespace required")
    pods = pinned(getattr(args, "infrastructure_pod", []), pair=True)
    daemonsets = pinned(getattr(args, "infrastructure_daemonset", []), pair=True)
    check(0 < len(pods) <= 32 and 0 < len(daemonsets) <= 16, "bounded infrastructure pins required")
    for values in (pods, daemonsets):
        check(
            all(p["namespace"] == infrastructure["name"] for p in values),
            "infrastructure namespace mismatch",
        )
        check(len({p["name"] for p in values}) == len(values), "conflicting infrastructure names")
        for p in values:
            p["uid"] = str(UUID(p["uid"]))
        values.sort(key=lambda p: p["name"])
    identity = dict(
        cluster_uid=cluster_uid,
        namespace_uid=namespace_uid,
        account_uid=account_uid,
        infrastructure=infrastructure,
        pods=pods,
        daemonsets=daemonsets,
    )
    suffix = hashlib.sha256(
        json.dumps(identity, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()[:12]
    labels = {
        "app.kubernetes.io/name": "gpu-platform",
        "app.kubernetes.io/component": "infrastructure-read-rbac",
        "gpu-platform.example/execution-namespace-uid": namespace_uid,
    }
    subject = {"kind": "ServiceAccount", "name": "agent-execution", "namespace": namespace}
    items: list[dict] = []
    for kind, role_name, ns, rules in (
        (
            "Role",
            "gp-infrastructure-read-" + suffix,
            infrastructure["name"],
            [
                dict(
                    apiGroups=[""],
                    resources=["pods"],
                    resourceNames=[p["name"] for p in pods],
                    verbs=["get"],
                ),
                dict(
                    apiGroups=["apps"],
                    resources=["daemonsets"],
                    resourceNames=[p["name"] for p in daemonsets],
                    verbs=["get"],
                ),
            ],
        ),
        (
            "ClusterRole",
            "gp-infrastructure-namespace-" + suffix,
            None,
            [
                dict(
                    apiGroups=[""],
                    resources=["namespaces"],
                    resourceNames=[infrastructure["name"]],
                    verbs=["get"],
                ),
            ],
        ),
    ):
        metadata = dict(name=role_name, labels=dict(labels))
        if ns:
            metadata["namespace"] = ns
        items.extend(
            [
                dict(
                    apiVersion="rbac.authorization.k8s.io/v1",
                    kind=kind,
                    metadata=metadata,
                    rules=rules,
                ),
                dict(
                    apiVersion="rbac.authorization.k8s.io/v1",
                    kind=kind + "Binding",
                    metadata=dict(metadata),
                    subjects=[dict(subject)],
                    roleRef=dict(apiGroup="rbac.authorization.k8s.io", kind=kind, name=role_name),
                ),
            ]
        )

    def wire(values):
        return (
            json.dumps(
                dict(apiVersion="v1", kind="List", items=values),
                sort_keys=True,
                separators=(",", ":"),
            ).encode()
            + b"\n"
        )

    raw, bindings = wire(items), wire(items[1::2])
    receipt = dict(
        contract="gpu-platform-release-pilot-route-rbac/v4",
        member_graph_only=True,
        infrastructure_get_only=True,
        runtime_class_get_only=False,
        cluster_uid=cluster_uid,
        product_namespace=namespace,
        product_namespace_uid=namespace_uid,
        route_service_account="agent-execution",
        route_service_account_uid=account_uid,
        execution_namespace=namespace,
        execution_namespace_uid=namespace_uid,
        queue=name(args.queue),
        nodes=[],
        dns_service=None,
        controllers=[],
        webhooks=[],
        infrastructure_namespace=infrastructure,
        infrastructure_pods=pods,
        infrastructure_daemonsets=daemonsets,
        objects=[
            dict(
                kind=i["kind"], namespace=i["metadata"].get("namespace"), name=i["metadata"]["name"]
            )
            for i in items
        ],
        manifest_sha256=hashlib.sha256(raw).hexdigest(),
        binding_manifest_sha256=hashlib.sha256(bindings).hexdigest(),
        secret_read=False,
        pod_exec=False,
        pod_create_delete=False,
        namespace_or_rbac_write=False,
        lws_create_delete_scope=None,
        actual_apply_performed=False,
    )
    receipt_raw = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    output = private_directory(Path(args.output_directory))
    for filename, value in [
        ("route-rbac.json", raw),
        ("route-bindings.json", bindings),
        ("receipt.json", receipt_raw),
    ]:
        write_new(output / filename, value)
    return {**receipt, "receipt_sha256": hashlib.sha256(receipt_raw).hexdigest()}


def _member_reads(args) -> dict:
    """Only the missing member-graph GETs; never route/execution authority."""
    namespace = name(args.execution_namespace)
    namespace_uid = str(UUID(args.execution_namespace_uid))
    account_uid = str(UUID(args.route_service_account_uid))
    cluster_uid = str(UUID(args.cluster_uid))
    check(
        args.product_namespace == namespace
        and str(UUID(args.product_namespace_uid)) == namespace_uid
        and args.route_service_account == "agent-execution"
        and getattr(args, "resource_budget_reads", False) is False
        and getattr(args, "consumer_identity_names", False) is False
        and not getattr(args, "node", [])
        and not getattr(args, "controller", [])
        and not getattr(args, "webhook", [])
        and getattr(args, "dns_service", None) is None,
        "member reads require the original execution account and no route privileges",
    )
    if getattr(args, "infrastructure_namespace", None) is not None:
        return _infrastructure_reads(args, namespace, namespace_uid, account_uid, cluster_uid)
    check(
        not getattr(args, "infrastructure_pod", [])
        and not getattr(args, "infrastructure_daemonset", []),
        "infrastructure namespace required",
    )
    check(type(args.runtime_class) is str, "one scoped RuntimeClass required")
    runtime = pinned([args.runtime_class])[0]
    runtime["uid"] = str(UUID(runtime["uid"]))
    check(runtime["name"] in {"gpu-platform-scoped", "nvidia"}, "unsupported pinned RuntimeClass")
    seed = "\0".join((cluster_uid, namespace, namespace_uid, account_uid, runtime["uid"]))
    suffix = hashlib.sha256(seed.encode()).hexdigest()[:12]
    labels = {
        "app.kubernetes.io/name": "gpu-platform",
        "app.kubernetes.io/component": "member-read-rbac",
        "gpu-platform.example/execution-namespace-uid": namespace_uid,
    }
    subject = {"kind": "ServiceAccount", "name": "agent-execution", "namespace": namespace}
    items: list[dict] = []
    for kind, role_name, rules in (
        (
            "Role",
            "gp-member-graph-" + suffix,
            [{"apiGroups": ["apps"], "resources": ["statefulsets"], "verbs": ["get"]}],
        ),
        (
            "ClusterRole",
            "gp-member-runtime-" + suffix,
            [
                {
                    "apiGroups": ["node.k8s.io"],
                    "resources": ["runtimeclasses"],
                    "resourceNames": [runtime["name"]],
                    "verbs": ["get"],
                }
            ],
        ),
    ):
        metadata = {"name": role_name, "labels": dict(labels)}
        if kind == "Role":
            metadata["namespace"] = namespace
        items.extend(
            [
                {
                    "apiVersion": "rbac.authorization.k8s.io/v1",
                    "kind": kind,
                    "metadata": metadata,
                    "rules": rules,
                },
                {
                    "apiVersion": "rbac.authorization.k8s.io/v1",
                    "kind": kind + "Binding",
                    "metadata": dict(metadata),
                    "subjects": [dict(subject)],
                    "roleRef": {
                        "apiGroup": "rbac.authorization.k8s.io",
                        "kind": kind,
                        "name": role_name,
                    },
                },
            ]
        )
    raw = (
        json.dumps(
            {"apiVersion": "v1", "kind": "List", "items": items},
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
        + b"\n"
    )
    bindings = (
        json.dumps(
            {"apiVersion": "v1", "kind": "List", "items": items[1::2]},
            sort_keys=True,
            separators=(",", ":"),
        ).encode()
        + b"\n"
    )
    receipt = dict(
        contract="gpu-platform-release-pilot-route-rbac/v3",
        member_graph_only=True,
        cluster_uid=cluster_uid,
        product_namespace=namespace,
        product_namespace_uid=namespace_uid,
        route_service_account="agent-execution",
        route_service_account_uid=account_uid,
        execution_namespace=namespace,
        execution_namespace_uid=namespace_uid,
        queue=name(args.queue),
        nodes=[],
        dns_service=None,
        controllers=[],
        webhooks=[],
        runtime_class=runtime,
        runtime_class_get_only=True,
        objects=[
            dict(
                kind=i["kind"], namespace=i["metadata"].get("namespace"), name=i["metadata"]["name"]
            )
            for i in items
        ],
        manifest_sha256=hashlib.sha256(raw).hexdigest(),
        binding_manifest_sha256=hashlib.sha256(bindings).hexdigest(),
        secret_read=False,
        pod_exec=False,
        pod_create_delete=False,
        namespace_or_rbac_write=False,
        lws_create_delete_scope=None,
        actual_apply_performed=False,
    )
    receipt_raw = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    output = private_directory(Path(args.output_directory))
    for filename, value in [
        ("route-rbac.json", raw),
        ("route-bindings.json", bindings),
        ("receipt.json", receipt_raw),
    ]:
        write_new(output / filename, value)
    return {**receipt, "receipt_sha256": hashlib.sha256(receipt_raw).hexdigest()}


def _executor_read_bundle(args) -> dict:
    """The two existing GET-only plans, never a combined/apply authority."""
    args = copy.deepcopy(args)  # Both children consume the same explicit input snapshot.
    check(
        getattr(args, "member_graph_only", False) is True
        and type(getattr(args, "runtime_class", None)) is str
        and type(getattr(args, "infrastructure_namespace", None)) is str,
        "executor bundle requires explicit member, RuntimeClass and infrastructure pins",
    )
    output = private_directory(Path(args.output_directory))
    root_pin = directory_pin(output)
    children = []
    for part in ("members", "infrastructure"):
        current_directory(output, root_pin)
        values = copy.deepcopy(args)
        values.executor_read_bundle = False
        values.output_directory = str(output / part)
        if part == "members":
            values.infrastructure_namespace = None
            values.infrastructure_pod = []
            values.infrastructure_daemonset = []
        else:
            values.runtime_class = None
        result = _member_reads(values)  # Same v3/v4 policy and existing downstream verifier.
        check(len(result["objects"]) == 4, "exact executor read plan required")
        child = output / part
        fd = os.open(child, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            child_pin = directory_pin(child)
            info = os.fstat(fd)
            check(
                (info.st_dev, info.st_ino, info.st_uid, info.st_mode) == child_pin,
                "executor read directory changed",
            )
            os.fsync(fd)
            current_directory(child, child_pin)
        finally:
            os.close(fd)
        children.append(
            dict(
                directory=part,
                contract=result["contract"],
                receipt_sha256=result["receipt_sha256"],
                manifest_sha256=result["manifest_sha256"],
                objects=4,
            )
        )
    current_directory(output, root_pin)
    receipt = dict(
        contract="gpu-platform-executor-read-install-plans/v1",
        plans=children,
        cluster_uid=result["cluster_uid"],
        execution_namespace=result["execution_namespace"],
        execution_namespace_uid=result["execution_namespace_uid"],
        service_account=result["route_service_account"],
        service_account_uid=result["route_service_account_uid"],
        objects=8,
        actual_apply_performed=False,
        current_authorization_verified=False,
        execution_or_release_or_accounting_authority=False,
    )
    raw = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    write_new(output / "executor-read-plans.json", raw)  # Last: absence means incomplete.
    fd = os.open(output, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        check(
            (info.st_dev, info.st_ino, info.st_uid, info.st_mode) == root_pin,
            "executor read directory changed",
        )
        os.fsync(fd)
        current_directory(output, root_pin)
    finally:
        os.close(fd)
    return {**receipt, "receipt_sha256": hashlib.sha256(raw).hexdigest()}


def render(args) -> dict:
    bundle = getattr(args, "executor_read_bundle", False)
    check(type(bundle) is bool, "explicit executor read bundle selection required")
    if bundle:
        return _executor_read_bundle(args)
    member_reads = getattr(args, "member_graph_only", False)
    check(type(member_reads) is bool, "explicit member read selection required")
    if member_reads:
        return _member_reads(args)
    check(
        getattr(args, "infrastructure_namespace", None) is None
        and not getattr(args, "infrastructure_pod", [])
        and not getattr(args, "infrastructure_daemonset", []),
        "infrastructure requires member-only selection",
    )
    cluster_uid = str(UUID(args.cluster_uid))
    product_namespace_uid = str(UUID(args.product_namespace_uid))
    route_service_account_uid = str(UUID(args.route_service_account_uid))
    execution_namespace_uid = str(UUID(args.execution_namespace_uid))
    product_namespace = name(args.product_namespace)
    execution_namespace = name(args.execution_namespace)
    route_service_account = name(args.route_service_account)
    queue = name(args.queue)
    dns = pinned([args.dns_service], pair=True)[0]
    nodes = pinned(args.node)
    controllers = pinned(args.controller, pair=True)
    webhooks = pinned(args.webhook)
    runtime_input = getattr(args, "runtime_class", None)
    runtime_class = None
    if runtime_input is not None:
        check(type(runtime_input) is str, "one exact RuntimeClass pin required")
        runtime_class = pinned([runtime_input])[0]
        check("." not in runtime_class["name"], "scoped runtime class name required")
        runtime_class["uid"] = str(UUID(runtime_class["uid"]))
    resource_reads = getattr(args, "resource_budget_reads", False)
    consumer_names = getattr(args, "consumer_identity_names", False)
    check(type(resource_reads) is bool, "explicit resource budget read selection required")
    check(type(consumer_names) is bool, "explicit consumer name isolation required")
    check(
        not consumer_names or runtime_class is not None and resource_reads,
        "consumer name isolation requires a bounded v2 route",
    )
    check(
        bool(nodes)
        and len(controllers) == 4
        and len({(item["namespace"], item["name"]) for item in controllers}) == 4
        and len(webhooks) == 2,
        "complete dependency pins required",
    )
    seed = f"{cluster_uid}\0{execution_namespace}\0{execution_namespace_uid}"
    if runtime_class is not None:
        # Explicit GPU route owns separate objects, never overwrites a retained
        # legacy route in the SAME namespace or adopts another RuntimeClass UID.
        seed += f"\0runtime-class-v2\0{runtime_class['name']}\0{runtime_class['uid']}"
    if consumer_names:
        # A second consumer must not overwrite or adopt the first consumer's
        # bindings for the SAME execution scope. Legacy names remain byte-stable.
        seed += (
            f"\0consumer-v1\0{product_namespace}\0{product_namespace_uid}"
            f"\0{route_service_account}\0{route_service_account_uid}"
        )
    suffix = hashlib.sha256(seed.encode()).hexdigest()[:12]
    role_name = "gpu-platform-user-lws-route" + ("-" + suffix if runtime_class is not None else "")
    identity_name = "gpu-platform-user-lws-read-" + suffix
    labels = {
        "app.kubernetes.io/name": "gpu-platform",
        "app.kubernetes.io/component": "route-rbac",
        "gpu-platform.example/execution-namespace-uid": execution_namespace_uid,
    }
    subject = {
        "kind": "ServiceAccount",
        "name": route_service_account,
        "namespace": product_namespace,
    }
    role: dict = {
        "apiVersion": "rbac.authorization.k8s.io/v1",
        "kind": "Role",
        "metadata": {"name": role_name, "namespace": execution_namespace, "labels": labels},
        "rules": [
            {
                "apiGroups": ["leaderworkerset.x-k8s.io"],
                "resources": ["leaderworkersets"],
                "verbs": ["get", "create", "delete"],
            },
            {"apiGroups": [""], "resources": ["pods"], "verbs": ["get", "list"]},
            {
                "apiGroups": ["apps"],
                "resources": ["statefulsets"],
                "verbs": ["get", "list"],
            },
            {
                "apiGroups": ["networking.k8s.io"],
                "resources": ["networkpolicies"],
                "verbs": ["list"],
            },
            {
                "apiGroups": [""],
                "resources": ["serviceaccounts"],
                "resourceNames": ["workload"],
                "verbs": ["get"],
            },
        ],
    }
    if resource_reads:
        role["rules"].append(
            {
                "apiGroups": [""],
                "resources": ["resourcequotas", "limitranges"],
                "resourceNames": ["user-serving"],
                "verbs": ["get"],
            }
        )
    isolated_names = resource_reads or runtime_class is not None
    dns_role_name = "gpu-platform-route-dns-read" + ("-" + suffix if isolated_names else "")
    binding = {
        "apiVersion": "rbac.authorization.k8s.io/v1",
        "kind": "RoleBinding",
        "metadata": {"name": role_name, "namespace": execution_namespace, "labels": labels},
        "subjects": [subject],
        "roleRef": {
            "apiGroup": "rbac.authorization.k8s.io",
            "kind": "Role",
            "name": role_name,
        },
    }
    dns_role = {
        "apiVersion": "rbac.authorization.k8s.io/v1",
        "kind": "Role",
        "metadata": {
            "name": dns_role_name,
            "namespace": dns["namespace"],
            "labels": labels,
        },
        "rules": [
            {
                "apiGroups": [""],
                "resources": ["services"],
                "resourceNames": [dns["name"]],
                "verbs": ["get"],
            }
        ],
    }
    dns_binding = {
        "apiVersion": "rbac.authorization.k8s.io/v1",
        "kind": "RoleBinding",
        "metadata": {
            "name": dns_role_name,
            "namespace": dns["namespace"],
            "labels": labels,
        },
        "subjects": [subject],
        "roleRef": {
            "apiGroup": "rbac.authorization.k8s.io",
            "kind": "Role",
            "name": dns_role_name,
        },
    }
    controllers_by_namespace: dict[str, list[str]] = defaultdict(list)
    for controller in controllers:
        controllers_by_namespace[controller["namespace"]].append(controller["name"])
    controller_objects = []
    for controller_namespace, controller_names in sorted(controllers_by_namespace.items()):
        controller_role_name = "gpu-platform-route-controller-read" + (
            "-" + suffix if isolated_names else ""
        )
        controller_objects.extend(
            [
                {
                    "apiVersion": "rbac.authorization.k8s.io/v1",
                    "kind": "Role",
                    "metadata": {
                        "name": controller_role_name,
                        "namespace": controller_namespace,
                        "labels": labels,
                    },
                    "rules": [
                        {
                            "apiGroups": ["apps"],
                            "resources": ["deployments"],
                            "resourceNames": sorted(controller_names),
                            "verbs": ["get"],
                        }
                    ],
                },
                {
                    "apiVersion": "rbac.authorization.k8s.io/v1",
                    "kind": "RoleBinding",
                    "metadata": {
                        "name": controller_role_name,
                        "namespace": controller_namespace,
                        "labels": labels,
                    },
                    "subjects": [subject],
                    "roleRef": {
                        "apiGroup": "rbac.authorization.k8s.io",
                        "kind": "Role",
                        "name": controller_role_name,
                    },
                },
            ]
        )
    cluster_role: dict = {
        "apiVersion": "rbac.authorization.k8s.io/v1",
        "kind": "ClusterRole",
        "metadata": {"name": identity_name, "labels": labels},
        "rules": [
            {
                "apiGroups": [""],
                "resources": ["namespaces"],
                "resourceNames": sorted(
                    {execution_namespace, "kube-system", *[x["namespace"] for x in controllers]}
                ),
                "verbs": ["get"],
            },
            {
                "apiGroups": [""],
                "resources": ["nodes"],
                "resourceNames": sorted(x["name"] for x in nodes),
                "verbs": ["get"],
            },
            {
                "apiGroups": ["scheduling.volcano.sh"],
                "resources": ["queues"],
                "resourceNames": [queue],
                "verbs": ["get"],
            },
            {
                "apiGroups": ["admissionregistration.k8s.io"],
                "resources": [
                    "mutatingwebhookconfigurations",
                    "validatingwebhookconfigurations",
                ],
                "resourceNames": sorted(x["name"] for x in webhooks),
                "verbs": ["get"],
            },
        ],
    }
    if runtime_class is not None:
        cluster_role["rules"].append(
            {
                "apiGroups": ["node.k8s.io"],
                "resources": ["runtimeclasses"],
                "resourceNames": [runtime_class["name"]],
                "verbs": ["get"],
            }
        )
    cluster_binding = {
        "apiVersion": "rbac.authorization.k8s.io/v1",
        "kind": "ClusterRoleBinding",
        "metadata": {"name": identity_name, "labels": labels},
        "subjects": [subject],
        "roleRef": {
            "apiGroup": "rbac.authorization.k8s.io",
            "kind": "ClusterRole",
            "name": identity_name,
        },
    }
    items: list[dict] = [
        role,
        binding,
        dns_role,
        dns_binding,
        *controller_objects,
        cluster_role,
        cluster_binding,
    ]
    document = {
        "apiVersion": "v1",
        "kind": "List",
        "items": items,
    }
    raw = json.dumps(document, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    binding_document = {
        "apiVersion": "v1",
        "kind": "List",
        "items": [item for item in items if item["kind"].endswith("RoleBinding")],
    }
    binding_raw = (
        json.dumps(binding_document, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    )
    output = private_directory(Path(args.output_directory))
    write_new(output / "route-rbac.json", raw)
    write_new(output / "route-bindings.json", binding_raw)
    receipt = {
        "contract": "gpu-platform-release-pilot-route-rbac/"
        + ("v2" if runtime_class is not None else "v1"),
        "cluster_uid": cluster_uid,
        "product_namespace": product_namespace,
        "product_namespace_uid": product_namespace_uid,
        "route_service_account": route_service_account,
        "route_service_account_uid": route_service_account_uid,
        "execution_namespace": execution_namespace,
        "execution_namespace_uid": execution_namespace_uid,
        "queue": queue,
        "nodes": nodes,
        "dns_service": dns,
        "controllers": controllers,
        "webhooks": webhooks,
        "objects": [
            {
                "kind": item["kind"],
                "namespace": item["metadata"].get("namespace"),
                "name": item["metadata"]["name"],
            }
            for item in items
        ],
        "manifest_sha256": hashlib.sha256(raw).hexdigest(),
        "binding_manifest_sha256": hashlib.sha256(binding_raw).hexdigest(),
        "secret_read": False,
        "pod_exec": False,
        "pod_create_delete": False,
        "namespace_or_rbac_write": False,
        "lws_create_delete_scope": execution_namespace,
        "actual_apply_performed": False,
    }
    if resource_reads:
        receipt["resource_budget_reads"] = True
    if consumer_names:
        receipt["consumer_identity_names"] = True
    if runtime_class is not None:
        receipt["runtime_class"] = runtime_class
        receipt["runtime_class_get_only"] = True
    receipt_raw = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    write_new(output / "receipt.json", receipt_raw)
    return {**receipt, "receipt_sha256": hashlib.sha256(receipt_raw).hexdigest()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-directory", required=True)
    parser.add_argument("--cluster-uid", required=True)
    parser.add_argument("--product-namespace", required=True)
    parser.add_argument("--product-namespace-uid", required=True)
    parser.add_argument("--route-service-account", default="gpu-platform-route")
    parser.add_argument("--route-service-account-uid", required=True)
    parser.add_argument("--execution-namespace", required=True)
    parser.add_argument("--execution-namespace-uid", required=True)
    parser.add_argument("--queue", required=True)
    parser.add_argument("--resource-budget-reads", action="store_true")
    parser.add_argument("--consumer-identity-names", action="store_true")
    parser.add_argument("--runtime-class", metavar="NAME=UID")
    parser.add_argument("--member-graph-only", action="store_true")
    parser.add_argument("--executor-read-bundle", action="store_true")
    parser.add_argument("--infrastructure-namespace", metavar="NAME=UID")
    parser.add_argument(
        "--infrastructure-pod", action="append", default=[], metavar="NAMESPACE/NAME=UID"
    )
    parser.add_argument(
        "--infrastructure-daemonset", action="append", default=[], metavar="NAMESPACE/NAME=UID"
    )
    parser.add_argument("--node", action="append", default=[], metavar="NAME=UID")
    parser.add_argument("--dns-service", metavar="NAMESPACE/NAME=UID")
    parser.add_argument("--controller", action="append", default=[], metavar="NAMESPACE/NAME=UID")
    parser.add_argument("--webhook", action="append", default=[], metavar="NAME=UID")
    args = parser.parse_args()
    if not args.member_graph_only and not (
        args.node and args.dns_service and args.controller and args.webhook
    ):
        parser.error("legacy route requires --node, --dns-service, --controller and --webhook")
    print(json.dumps(render(args), sort_keys=True))


if __name__ == "__main__":
    main()
