"""Offline, bounded live-review plan. Never creates resources or invents PVC/PV UIDs."""

import argparse
import copy
import json
from pathlib import Path

from gpu_platform_agent.checkpoint_jobs import validate_storage
from training_volcano_scope import manifest_hash, manifests


def build(tag, storage=None):
    items = copy.deepcopy(manifests(tag))
    namespace = items[0]["metadata"]["name"]
    sc = "gp-voltrain-cp-" + tag
    claims = ["checkpoint-r0", "checkpoint-r1"]
    for item in items:
        if item["kind"] == "ResourceQuota":
            item["spec"]["hard"].update({"persistentvolumeclaims": "2", "requests.storage": "2Gi"})
    items.append(
        {
            "apiVersion": "storage.k8s.io/v1",
            "kind": "StorageClass",
            "metadata": {"name": sc},
            "provisioner": "driver.longhorn.io",
            "reclaimPolicy": "Delete",
            "volumeBindingMode": "Immediate",
            "allowVolumeExpansion": False,
            "parameters": {
                "numberOfReplicas": "2",
                "fsType": "ext4",
                "dataLocality": "disabled",
                "staleReplicaTimeout": "30",
            },
        }
    )
    for name in claims:
        items.append(
            {
                "apiVersion": "v1",
                "kind": "PersistentVolumeClaim",
                "metadata": {"name": name, "namespace": namespace},
                "spec": {
                    "accessModes": ["ReadWriteOnce"],
                    "volumeMode": "Filesystem",
                    "storageClassName": sc,
                    "resources": {"requests": {"storage": "1Gi"}},
                },
            }
        )
    if storage is not None:
        validate_storage(storage)
        if [r["claim_name"] for r in storage["ranks"]] != claims:
            raise ValueError("only the two newly planned rank claims may be bound")
        name = "gp-voltrain-cp-reader-" + tag
        subject = [{"kind": "ServiceAccount", "name": "agent-execution", "namespace": namespace}]
        items.extend(
            [
                {
                    "apiVersion": "rbac.authorization.k8s.io/v1",
                    "kind": "Role",
                    "metadata": {"name": name, "namespace": namespace},
                    "rules": [
                        {
                            "apiGroups": [""],
                            "resources": ["persistentvolumeclaims"],
                            "resourceNames": claims,
                            "verbs": ["get"],
                        },
                        {"apiGroups": [""], "resources": ["pods/log"], "verbs": ["get"]},
                    ],
                },
                {
                    "apiVersion": "rbac.authorization.k8s.io/v1",
                    "kind": "RoleBinding",
                    "metadata": {"name": name, "namespace": namespace},
                    "subjects": subject,
                    "roleRef": {
                        "apiGroup": "rbac.authorization.k8s.io",
                        "kind": "Role",
                        "name": name,
                    },
                },
                {
                    "apiVersion": "rbac.authorization.k8s.io/v1",
                    "kind": "ClusterRole",
                    "metadata": {"name": name},
                    "rules": [
                        {
                            "apiGroups": [""],
                            "resources": ["persistentvolumes"],
                            "resourceNames": [r["volume_name"] for r in storage["ranks"]],
                            "verbs": ["get"],
                        }
                    ],
                },
                {
                    "apiVersion": "rbac.authorization.k8s.io/v1",
                    "kind": "ClusterRoleBinding",
                    "metadata": {"name": name},
                    "subjects": subject,
                    "roleRef": {
                        "apiGroup": "rbac.authorization.k8s.io",
                        "kind": "ClusterRole",
                        "name": name,
                    },
                },
            ]
        )
    return {
        "phase": "BoundNamesRequireLiveUIDVerification"
        if storage
        else "NeedsObservedStorageBindings",
        "execution_enabled": False,
        "items": items,
        "manifest_sha256": manifest_hash(items),
        "storage_bindings": storage,
        "limits": {
            "cpu_storage_probe_jobs": 4,
            "cpu_probe_active_deadline_seconds": 120,
            "gpu_attempts_max": 3,
            "rank_jobs_max": 6,
            "gpu_limit": 2,
            "per_workload_max_allocated_ms": 60000,
            "restore_budget": "parent remaining_ms only",
            "credit_grant_microcredits": 1000000,
            "pvc_count": 2,
            "requested_storage_bytes": 2147483648,
        },
        "stages": [
            "new rank PVC provision and actual UID pins",
            "CPU write/remount byte verification on both nodes",
            "baseline",
            "save and both-rank checkpoint commit plus report ACK",
            "resume with separate remaining-budget grant",
            "compare model/optimizer/scheduler/RNG and lineage/accounting",
            "UID cleanup after verified terminal evidence; retain unknown",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--storage-bindings", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    value = build(
        args.tag, json.loads(args.storage_bindings.read_text()) if args.storage_bindings else None
    )
    with args.output.open("x") as stream:
        json.dump(value, stream, indent=2)
        stream.write("\n")
    print(value["phase"], value["manifest_sha256"])


if __name__ == "__main__":
    main()
