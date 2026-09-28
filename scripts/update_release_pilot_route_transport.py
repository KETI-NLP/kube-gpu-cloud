"""CAS-pin the pilot route transport to the namespace Kubernetes API CA.

The existing database, OIDC, release and application TLS inputs are preserved
byte-for-byte. Secret values are submitted on stdin and never printed.
"""

from __future__ import annotations

import argparse
import base64
import copy
import hashlib
import json
import ssl
import subprocess
from pathlib import Path
from uuid import UUID

if __package__:
    from scripts.update_release_pilot_secret import (
        SECRET,
        check,
        command,
        decoded,
        object_get,
        private_file,
    )
else:
    from update_release_pilot_secret import (  # type: ignore[no-redef]
        SECRET,
        check,
        command,
        decoded,
        object_get,
        private_file,
    )


def prepare(current: dict, ca: bytes, namespace: str, secret_uid: str, cluster_uid: str):
    metadata = current.get("metadata", {})
    check(
        current.get("apiVersion") == "v1"
        and current.get("kind") == "Secret"
        and current.get("type") == "Opaque"
        and metadata.get("name") == SECRET
        and metadata.get("namespace") == namespace
        and metadata.get("uid") == secret_uid
        and isinstance(metadata.get("resourceVersion"), str)
        and not metadata.get("deletionTimestamp"),
        "current pilot Secret identity changed",
    )
    check(0 < len(ca) <= 1024 * 1024, "bounded route CA required")
    try:
        ssl.create_default_context(cadata=ca.decode("ascii"))
    except (UnicodeDecodeError, ssl.SSLError):
        raise ValueError("valid route CA required") from None
    current_data = current.get("data")
    if not isinstance(current_data, dict):
        raise ValueError("current pilot Secret data required")
    required = {
        "cluster-ca.pem",
        "db-ca.pem",
        "oidc-ca.pem",
        "release.json",
        "api.crt",
        "api.key",
        "serving-catalog.json",
        "scope-provisioner.json",
    }
    check(required <= set(current_data), "current pilot route inputs incomplete")
    catalog = json.loads(decoded(current_data, "serving-catalog.json"))
    scope = json.loads(decoded(current_data, "scope-provisioner.json"))
    if not (
        isinstance(catalog, dict)
        and catalog.get("contract") == "user-serving-transports-v1"
        and isinstance(catalog.get("clusters"), list)
        and len(catalog["clusters"]) == 1
    ):
        raise ValueError("pilot serving catalog changed")
    cluster = catalog["clusters"][0]
    if not isinstance(cluster, dict) or not isinstance(scope, dict):
        raise ValueError("pilot route transport changed")
    check(
        cluster
        == {
            "cluster_uid": cluster_uid,
            "server": "https://kubernetes.default.svc",
            "ca_file": "/runtime/cluster-ca.pem",
            "ca_sha256": cluster.get("ca_sha256"),
            "token_file": "/runtime/route.token",
        }
        and scope
        == {
            "contract": "serving-scope-provisioner-v1",
            "cluster_uid": cluster_uid,
            "server": "https://kubernetes.default.svc",
            "ca_file": "/runtime/cluster-ca.pem",
            "ca_sha256": scope.get("ca_sha256"),
            "token_file": "/runtime/route.token",
        },
        "pilot route transport changed",
    )
    digest = hashlib.sha256(ca).hexdigest()
    updated_catalog = copy.deepcopy(catalog)
    updated_catalog["clusters"][0]["ca_sha256"] = digest
    updated_scope = copy.deepcopy(scope)
    updated_scope["ca_sha256"] = digest
    merged = dict(current_data)
    merged["cluster-ca.pem"] = base64.b64encode(ca).decode()
    merged["serving-catalog.json"] = base64.b64encode(
        json.dumps(updated_catalog, sort_keys=True, separators=(",", ":")).encode()
    ).decode()
    merged["scope-provisioner.json"] = base64.b64encode(
        json.dumps(updated_scope, sort_keys=True, separators=(",", ":")).encode()
    ).decode()
    request = {
        "apiVersion": "v1",
        "kind": "Secret",
        "metadata": {
            key: metadata[key]
            for key in ("name", "namespace", "uid", "resourceVersion", "labels", "annotations")
            if key in metadata
        },
        "type": "Opaque",
        "data": merged,
    }
    changed = {"cluster-ca.pem", "serving-catalog.json", "scope-provisioner.json"}
    return request, {
        "secret_uid": secret_uid,
        "resource_version_before": metadata["resourceVersion"],
        "route_ca_sha256": digest,
        "changed_keys": sorted(changed),
        "all_other_secret_values_preserved": all(
            merged.get(key) == value for key, value in current_data.items() if key not in changed
        ),
        "database_ca_preserved": merged["db-ca.pem"] == current_data["db-ca.pem"],
        "dsn_values_preserved": all(
            merged.get(key) == value for key, value in current_data.items() if key.endswith(".dsn")
        ),
        "oidc_inputs_preserved": all(
            merged.get(key) == current_data.get(key)
            for key in ("oidc-ca.pem", "api.crt", "api.key", "release.json")
        ),
    }


def update(args, *, runner=subprocess.run):
    private_file(Path(args.kubeconfig))
    for value in (
        args.cluster_uid,
        args.namespace_uid,
        args.secret_uid,
        args.route_service_account_uid,
        args.scope_provisioner_service_account_uid,
        args.route_ca_configmap_uid,
        args.kubernetes_service_uid,
        args.kubernetes_endpoint_slice_uid,
    ):
        UUID(value)
    base = [
        "kubectl",
        "--kubeconfig",
        args.kubeconfig,
        "--context",
        args.context,
        "--request-timeout=10s",
    ]
    namespace = object_get(base, f"/api/v1/namespaces/{args.namespace}", runner=runner)
    check(
        namespace.get("metadata", {}).get("uid") == args.namespace_uid
        and not namespace.get("metadata", {}).get("deletionTimestamp"),
        "pilot namespace identity changed",
    )
    prefix = f"/api/v1/namespaces/{args.namespace}"
    account = object_get(base, prefix + "/serviceaccounts/gpu-platform-route", runner=runner)
    check(
        account.get("metadata", {}).get("uid") == args.route_service_account_uid
        and account.get("automountServiceAccountToken") is False,
        "route ServiceAccount identity changed",
    )
    scope_account = object_get(
        base,
        prefix + "/serviceaccounts/gpu-platform-scope-provisioner",
        runner=runner,
    )
    check(
        scope_account.get("metadata", {}).get("uid") == args.scope_provisioner_service_account_uid
        and scope_account.get("automountServiceAccountToken") is False,
        "scope provisioner ServiceAccount identity changed",
    )
    ca_object = object_get(base, prefix + "/configmaps/kube-root-ca.crt", runner=runner)
    check(
        ca_object.get("metadata", {}).get("uid") == args.route_ca_configmap_uid
        and set(ca_object.get("data", {})) == {"ca.crt"},
        "route CA ConfigMap identity changed",
    )
    service = object_get(base, "/api/v1/namespaces/default/services/kubernetes", runner=runner)
    check(
        service.get("metadata", {}).get("uid") == args.kubernetes_service_uid
        and service.get("spec", {}).get("clusterIP") == args.kubernetes_service_ip
        and service.get("spec", {}).get("ports", [{}])[0].get("port") == 443,
        "Kubernetes Service pin changed",
    )
    endpoint = object_get(
        base,
        "/apis/discovery.k8s.io/v1/namespaces/default/endpointslices/kubernetes",
        runner=runner,
    )
    check(
        endpoint.get("metadata", {}).get("uid") == args.kubernetes_endpoint_slice_uid
        and endpoint.get("ports", [{}])[0].get("port") == args.kubernetes_endpoint_port
        and endpoint.get("endpoints", [{}])[0].get("addresses") == [args.kubernetes_endpoint_ip]
        and endpoint.get("endpoints", [{}])[0].get("conditions", {}).get("ready") is True,
        "Kubernetes endpoint pin changed",
    )
    path = prefix + "/secrets/" + SECRET
    current = object_get(base, path, runner=runner)
    request, summary = prepare(
        current,
        ca_object["data"]["ca.crt"].encode(),
        args.namespace,
        args.secret_uid,
        args.cluster_uid,
    )
    replace = [*base, "replace", "--validate=strict", "-o", "name"]
    if args.dry_run:
        replace.append("--dry-run=server")
    replace.extend(["-f", "-"])
    output = command(replace, runner=runner, body=json.dumps(request).encode())
    check(output == f"secret/{SECRET}\n".encode(), "unexpected Kubernetes replace response")
    if args.dry_run:
        return {**summary, "dry_run": True, "secret_mutated": False}
    after = object_get(base, path, runner=runner)
    check(after.get("metadata", {}).get("uid") == args.secret_uid, "pilot Secret UID changed")
    check(after.get("data") == request["data"], "pilot Secret route inputs not current")
    return {
        **summary,
        "dry_run": False,
        "secret_mutated": True,
        "resource_version_after": after["metadata"]["resourceVersion"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kubeconfig", required=True)
    parser.add_argument("--context", default="local")
    parser.add_argument("--cluster-uid", required=True)
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--namespace-uid", required=True)
    parser.add_argument("--secret-uid", required=True)
    parser.add_argument("--route-service-account-uid", required=True)
    parser.add_argument("--scope-provisioner-service-account-uid", required=True)
    parser.add_argument("--route-ca-configmap-uid", required=True)
    parser.add_argument("--kubernetes-service-uid", required=True)
    parser.add_argument("--kubernetes-service-ip", required=True)
    parser.add_argument("--kubernetes-endpoint-slice-uid", required=True)
    parser.add_argument("--kubernetes-endpoint-ip", required=True)
    parser.add_argument("--kubernetes-endpoint-port", type=int, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true")
    print(json.dumps(update(parser.parse_args()), sort_keys=True))


if __name__ == "__main__":
    main()
