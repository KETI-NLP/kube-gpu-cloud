"""Render a review-only S1 candidate; never installs or authorizes a cluster object."""

import argparse
import json
import re
from pathlib import Path

from gpu_platform_evidence import canonical
from gpu_platform_evidence.observation import check, registration

from gpu_platform_agent.nri_canary import _owner_file, _unique_pairs
from gpu_platform_agent.nri_s1_review import SYSTEM, TRIAL, pilot_scope, review_candidate


def _object(kind, name, namespace=None, **fields):
    version = (
        "rbac.authorization.k8s.io/v1"
        if "Role" in kind
        else "apps/v1"
        if kind == "DaemonSet"
        else "batch/v1"
        if kind == "Job"
        else "v1"
    )
    metadata = {"name": name}
    if namespace is not None:
        metadata["namespace"] = namespace
    return {"apiVersion": version, "kind": kind, "metadata": metadata, **fields}


def _container(image, mounts=None):
    value = {
        "name": "main",
        "image": image,
        "imagePullPolicy": "IfNotPresent",
        "securityContext": {
            "privileged": False,
            "allowPrivilegeEscalation": False,
            "readOnlyRootFilesystem": True,
            "capabilities": {"drop": ["ALL"]},
            "runAsUser": 10001,
            "runAsNonRoot": True,
        },
        "resources": {
            "requests": {"cpu": "100m", "memory": "128Mi"},
            "limits": {"cpu": "500m", "memory": "256Mi"},
        },
    }
    if mounts is not None:
        value["volumeMounts"] = mounts
    return value


def render_candidate(registered, *, observer_image, cpu_image, ca_sha256, pilot_target=None):
    """Return review-only S1 candidate with an inert, gated CPU Job."""
    registration(registered)
    system, trial, node = SYSTEM, TRIAL, "workstation1"
    if pilot_target is not None:
        system, trial, node = pilot_scope(pilot_target, registered)
    check(
        type(ca_sha256) is str and re.fullmatch(r"[a-f0-9]{64}", ca_sha256) is not None,
        "S1CAPinRequired",
    )
    journal = "/var/lib/gpu-platform/boundary-observer/" + registered["registration"]["source_id"]
    service_account = "boundary-observer1"
    subject = [{"kind": "ServiceAccount", "name": service_account, "namespace": system}]
    observer = _container(
        observer_image,
        [
            {"name": "socket", "mountPath": "/run/nri/nri.sock", "readOnly": True},
            {"name": "journal", "mountPath": journal, "readOnly": False},
        ],
    )
    observer["command"] = ["/usr/local/bin/gpu-platform-nri-canary"]
    observer["args"] = [
        "--registration-file",
        journal + "/registration.json",
        "--key-file",
        journal + "/private.key",
        "--outbox-directory",
        journal + "/outbox",
        "--api-server",
        "https://kubernetes.default.svc",
        "--ca-file",
        "/var/run/secrets/kubernetes.io/serviceaccount/ca.crt",
        "--ca-sha256",
        ca_sha256,
        "--token-file",
        "/var/run/secrets/kubernetes.io/serviceaccount/token",
        "--node-name",
        node,
        "--principal",
        f"system:serviceaccount:{system}:{service_account}",
        "--duration-seconds",
        "300",
    ]
    affinity = {
        "nodeAffinity": {
            "requiredDuringSchedulingIgnoredDuringExecution": {
                "nodeSelectorTerms": [
                    {"matchFields": [{"key": "metadata.name", "operator": "In", "values": [node]}]}
                ]
            }
        }
    }
    objects = (
        [_object("Namespace", system), _object("Namespace", trial)] if pilot_target is None else []
    ) + [
        _object("ServiceAccount", service_account, system),
        _object(
            "ConfigMap",
            "boundary-observer-config1",
            system,
            immutable=True,
            data={"registration.json": canonical(registered).decode()},
        ),
        _object(
            "DaemonSet",
            service_account,
            system,
            spec={
                "selector": {"matchLabels": {"app": service_account}},
                "template": {
                    "metadata": {"labels": {"app": service_account}},
                    "spec": {
                        "serviceAccountName": service_account,
                        "securityContext": {
                            "runAsUser": 10001,
                            "runAsNonRoot": True,
                            "seccompProfile": {"type": "RuntimeDefault"},
                        },
                        "automountServiceAccountToken": True,
                        "hostNetwork": False,
                        "hostPID": False,
                        "hostIPC": False,
                        "affinity": affinity,
                        "volumes": [
                            {
                                "name": "socket",
                                "hostPath": {"path": "/run/nri/nri.sock", "type": "Socket"},
                            },
                            {"name": "journal", "hostPath": {"path": journal, "type": "Directory"}},
                        ],
                        "containers": [observer],
                    },
                },
            },
        ),
        _object(
            "Role",
            "trial-pods1",
            trial,
            rules=[{"apiGroups": [""], "resources": ["pods"], "verbs": ["get", "list", "watch"]}],
        ),
        _object(
            "RoleBinding",
            "trial-pods1",
            trial,
            subjects=subject,
            roleRef={
                "apiGroup": "rbac.authorization.k8s.io",
                "kind": "Role",
                "name": "trial-pods1",
            },
        ),
        _object(
            "ClusterRole",
            "boundary-observer-scope1",
            rules=[
                {
                    "apiGroups": [""],
                    "resources": ["nodes"],
                    "resourceNames": [node],
                    "verbs": ["get"],
                },
                {
                    "apiGroups": [""],
                    "resources": ["namespaces"],
                    "resourceNames": ["kube-system"],
                    "verbs": ["get"],
                },
                {
                    "apiGroups": ["authentication.k8s.io"],
                    "resources": ["selfsubjectreviews"],
                    "verbs": ["create"],
                },
            ],
        ),
        _object(
            "ClusterRoleBinding",
            "boundary-observer-scope1",
            subjects=subject,
            roleRef={
                "apiGroup": "rbac.authorization.k8s.io",
                "kind": "ClusterRole",
                "name": "boundary-observer-scope1",
            },
        ),
        _object(
            "Job",
            "cpu-canary1",
            trial,
            spec={
                "activeDeadlineSeconds": 300,
                "template": {
                    "spec": {
                        "restartPolicy": "Never",
                        "securityContext": {
                            "runAsUser": 10001,
                            "runAsNonRoot": True,
                            "seccompProfile": {"type": "RuntimeDefault"},
                        },
                        "affinity": affinity,
                        "schedulingGates": [{"name": "gpu-platform.dev/source-ready"}],
                        "automountServiceAccountToken": False,
                        "containers": [_container(cpu_image)],
                    }
                },
            },
        ),
    ]
    review_candidate(objects, registered, node_name=node, pilot_target=pilot_target)
    return objects


def main(argv=None):
    parser = argparse.ArgumentParser(description="Print an unapproved S1 manifest review bundle")
    for name in ("registration-file", "observer-image", "cpu-image", "ca-sha256"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--pilot-target-file")
    args = parser.parse_args(argv)
    registered = json.loads(
        _owner_file(Path(args.registration_file), 32768), object_pairs_hook=_unique_pairs
    )
    pilot_target = (
        json.loads(
            _owner_file(Path(args.pilot_target_file), 16384), object_pairs_hook=_unique_pairs
        )
        if args.pilot_target_file
        else None
    )
    items = render_candidate(
        registered,
        observer_image=args.observer_image,
        cpu_image=args.cpu_image,
        ca_sha256=args.ca_sha256,
        pilot_target=pilot_target,
    )
    review = review_candidate(
        items,
        registered,
        node_name=pilot_target["node"] if pilot_target is not None else "workstation1",
        pilot_target=pilot_target,
    )
    print(json.dumps({"review_only": True, "objects": items, "review": review}, sort_keys=True))
