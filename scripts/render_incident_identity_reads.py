"""Render only named GETs for an incident's fixed catalog identity checks.

This renders no execution, fence or financial authority. Recheck every pinned
UID against the intended cluster before installing; Kubernetes RBAC names alone
cannot pin a namespace, node or ServiceAccount UID.
"""

import argparse
import copy
import hashlib
import json
from pathlib import Path
from uuid import UUID

from gpu_platform_evidence import digest

from scripts.exact_artifact_files import read_private
from scripts.render_release_pilot_route_rbac import name, private_directory, write_new

CONTRACT = "gpu-platform-incident-identity-reads/v1"


def identity(value):
    if type(value) is not dict or set(value) != {"name", "uid"}:
        raise ValueError("exact named UID required")
    result = dict(name=name(value["name"]), uid=value["uid"])
    if type(result["uid"]) is not str or str(UUID(result["uid"])) != result["uid"]:
        raise ValueError("canonical UID required")
    return result


def plan(values):
    if (
        type(values) is not dict
        or set(values)
        != {
            "contract",
            "incident_id",
            "cluster_uid",
            "product_namespace",
            "service_account",
            "execution_namespace",
            "nodes",
        }
        or values["contract"] != CONTRACT
    ):
        raise ValueError("closed incident identity read scope required")
    for key in ("incident_id", "cluster_uid"):
        if type(values[key]) is not str or str(UUID(values[key])) != values[key]:
            raise ValueError("canonical incident and cluster UID required")
    scope = {key: values[key] for key in ("contract", "incident_id", "cluster_uid")}
    for key in ("product_namespace", "service_account", "execution_namespace"):
        scope[key] = identity(values[key])
    reserved = {"default", "kube-system", "kube-public", "kube-node-lease"}
    if any(scope[key]["name"] in reserved for key in ("product_namespace", "execution_namespace")):
        raise ValueError("explicit product and execution namespaces required")
    if type(values["nodes"]) is not list or not 1 <= len(values["nodes"]) <= 16:
        raise ValueError("bounded original nodes required")
    scope["nodes"] = sorted((identity(n) for n in values["nodes"]), key=lambda n: n["name"])
    if any(len({n[key] for n in scope["nodes"]}) != len(scope["nodes"]) for key in ("name", "uid")):
        raise ValueError("distinct original nodes required")
    scope_sha = digest(scope)
    role = "gp-incident-current-" + scope_sha[:16]
    metadata = dict(
        name=role,
        annotations={
            "gpu-platform.dev/identity-scope-sha256": scope_sha,
            "gpu-platform.dev/incident-id": scope["incident_id"],
            "gpu-platform.dev/catalog-service-account-uid": scope["service_account"]["uid"],
            "gpu-platform.dev/product-namespace-uid": scope["product_namespace"]["uid"],
        },
    )
    objects = [
        dict(
            apiVersion="rbac.authorization.k8s.io/v1",
            kind="ClusterRole",
            metadata=copy.deepcopy(metadata),
            rules=[
                dict(
                    apiGroups=[""],
                    resources=["namespaces"],
                    resourceNames=sorted({"kube-system", scope["execution_namespace"]["name"]}),
                    verbs=["get"],
                ),
                dict(
                    apiGroups=[""],
                    resources=["nodes"],
                    resourceNames=[n["name"] for n in scope["nodes"]],
                    verbs=["get"],
                ),
            ],
        ),
        dict(
            apiVersion="rbac.authorization.k8s.io/v1",
            kind="ClusterRoleBinding",
            metadata=copy.deepcopy(metadata),
            roleRef=dict(apiGroup="rbac.authorization.k8s.io", kind="ClusterRole", name=role),
            subjects=[
                dict(
                    kind="ServiceAccount",
                    name=scope["service_account"]["name"],
                    namespace=scope["product_namespace"]["name"],
                )
            ],
        ),
    ]
    return dict(
        scope=scope,
        scope_sha256=scope_sha,
        document=dict(apiVersion="v1", kind="List", items=objects),
        current_UID_recheck_required=True,
        GET_only=True,
        actual_apply_performed=False,
        source_or_financial_authority=False,
    )


def render(spec: Path, output: Path):
    value = plan(json.loads(read_private(spec, maximum=65536)))
    directory = private_directory(output)
    raw = json.dumps(value["document"], sort_keys=True, separators=(",", ":")).encode() + b"\n"
    write_new(directory / "identity-rbac.json", raw)
    receipt = {k: v for k, v in value.items() if k != "document"}
    receipt["document_sha256"] = hashlib.sha256(raw).hexdigest()
    write_new(directory / "receipt.json", json.dumps(receipt, sort_keys=True).encode() + b"\n")
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--output-directory", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(render(args.spec, args.output_directory), sort_keys=True))


if __name__ == "__main__":
    main()
