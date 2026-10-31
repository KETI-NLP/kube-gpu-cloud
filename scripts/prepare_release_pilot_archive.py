"""Prepare exact private PVC/config/API requests; never apply or delete storage.

The existing operator performs current identity/access/UID checks before each
kubectl operation. These snapshots and CAS requests are not live authorization,
proof of PVC ownership, archive verification or backup custody.
"""

import argparse
import base64
import copy
import json
import sys
from pathlib import Path
from uuid import UUID

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION  # noqa: E402
from gpu_platform_evidence import canonical, digest  # noqa: E402

from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.release_pilot_kubernetes_bundle import (  # noqa: E402
    ARCHIVE_MOUNT,
    ARCHIVE_PVC_NAME,
    ARCHIVE_ROOT,
    _private_output_directory,
    _write_new,
    observation_archive_pvc,
)
from scripts.run_release_pilot_scope_operator import _unique_json  # noqa: E402

SECRET_NAME = "gpu-platform-private-inputs"
API_NAME = "gpu-platform-api"


def native_api_spec(value):
    """Normalize only the approved writable archive mount's omitted false default.

    Native Kubernetes omits VolumeMount.readOnly=false in JSON responses. No
    other mounts, fields, true/null values or extra options are normalized.
    """
    value = copy.deepcopy(value)
    for container in value.get("template", {}).get("spec", {}).get("containers", []):
        if container.get("name") != "product":
            continue
        for mount in container.get("volumeMounts", []):
            if (
                mount == {"name": ARCHIVE_PVC_NAME, "mountPath": ARCHIVE_MOUNT, "readOnly": False}
                and mount.get("readOnly") is False
            ):
                del mount["readOnly"]
    return value


def check(condition, code):
    if not condition:
        raise ValueError(code)


def metadata(value, *, kind, name, namespace, uid):
    m = value.get("metadata", {})
    check(
        type(uid) is str and str(UUID(uid)) == uid,
        "ArchiveTargetUIDInvalid",
    )
    check(
        value.get("kind") == kind
        and m.get("name") == name
        and m.get("namespace") == namespace
        and m.get("uid") == uid
        and type(m.get("resourceVersion")) is str
        and m["resourceVersion"]
        and not m.get("deletionTimestamp"),
        "ArchiveTargetChanged",
    )
    return m


def prepare(
    secret, deployment, pvc, *, namespace, secret_uid, api_uid, pvc_uid, store_id, expected_image
):
    check(all(type(item) is dict for item in (secret, deployment, pvc)), "ArchiveSnapshotInvalid")
    requested = observation_archive_pvc(namespace, store_id)
    sm = metadata(secret, kind="Secret", name=SECRET_NAME, namespace=namespace, uid=secret_uid)
    dm = metadata(deployment, kind="Deployment", name=API_NAME, namespace=namespace, uid=api_uid)
    pm = metadata(
        pvc, kind="PersistentVolumeClaim", name=ARCHIVE_PVC_NAME, namespace=namespace, uid=pvc_uid
    )
    check(
        secret.get("apiVersion") == "v1"
        and secret.get("type") == "Opaque"
        and deployment.get("apiVersion") == "apps/v1"
        and pvc.get("apiVersion") == "v1",
        "ArchiveTargetChanged",
    )
    spec = pvc.get("spec", {})
    check(
        pm.get("annotations", {}).get("gpu-platform.dev/archive-store-id") == store_id
        and set(spec) <= set(requested["spec"]) | {"volumeName"}
        and all(spec.get(k) == v for k, v in requested["spec"].items())
        and type(spec.get("volumeName")) is str
        and spec["volumeName"]
        and pvc.get("status", {}).get("phase") == "Bound"
        and pvc["status"].get("capacity", {}).get("storage") == "1Gi",
        "ArchivePVCNotExactBound",
    )
    data = secret.get("data")
    check(type(data) is dict and "config.json" in data, "ArchiveConfigInvalid")
    try:
        config = _unique_json(
            base64.b64decode(data["config.json"], validate=True), "ArchiveConfigInvalid"
        )
    except (TypeError, ValueError):
        raise ValueError("ArchiveConfigInvalid") from None
    archive = {"root": ARCHIVE_ROOT, "store_id": store_id}
    check(
        config.get("contract") == "gpu-platform-pilot-deployment/v1"
        and config.get("profile") == "pilot"
        and config.get("schema_version") == SCHEMA_VERSION
        and config.get("observation_archive") in (None, archive),
        "ArchiveConfigDrift",
    )
    desired_config = {**config, "observation_archive": archive}
    desired_data = {**data, "config.json": base64.b64encode(canonical(desired_config)).decode()}
    current_spec = deployment.get("spec", {})
    pod = current_spec.get("template", {}).get("spec", {})
    security = pod.get("securityContext", {})
    containers = pod.get("containers", [])
    products = [c for c in containers if c.get("name") == "product"]
    check(
        current_spec.get("replicas") == 1
        and current_spec.get("strategy") == {"type": "Recreate"}
        and pod.get("nodeName") == "workstation1"
        and all(
            security.get(k) == v
            for k, v in {
                "runAsUser": 10001,
                "runAsGroup": 10001,
                "fsGroup": 10001,
                "runAsNonRoot": True,
            }.items()
        )
        and len(products) == 1
        and products[0].get("command")
        == ["gpu-platform-server", "api", "--config", "/runtime/config.json"]
        and products[0].get("securityContext", {}).get("readOnlyRootFilesystem") is True
        and expected_image
        and all(
            c.get("image") == expected_image for c in [*containers, *pod.get("initContainers", [])]
        )
        and any(
            v.get("name") == "private-inputs"
            and v.get("secret", {}).get("secretName") == SECRET_NAME
            for v in pod.get("volumes", [])
        ),
        "ArchiveAPIProfileChanged",
    )
    desired_spec = copy.deepcopy(current_spec)
    desired_pod = desired_spec["template"]["spec"]
    volume = {"name": ARCHIVE_PVC_NAME, "persistentVolumeClaim": {"claimName": ARCHIVE_PVC_NAME}}
    mount = {"name": ARCHIVE_PVC_NAME, "mountPath": ARCHIVE_MOUNT, "readOnly": False}
    existing = [v for v in pod.get("volumes", []) if v.get("name") == ARCHIVE_PVC_NAME]
    check(not existing or existing == [volume], "ArchiveVolumeCollision")
    for field in ("containers", "initContainers"):
        for container in pod.get(field, []):
            matches = [
                m
                for m in container.get("volumeMounts", [])
                if m.get("name") == ARCHIVE_PVC_NAME or m.get("mountPath") == ARCHIVE_MOUNT
            ]
            check(
                not matches
                or field == "containers"
                and container["name"] == "product"
                and (
                    matches == [mount]
                    and matches[0].get("readOnly") is False
                    or matches == [{"name": ARCHIVE_PVC_NAME, "mountPath": ARCHIVE_MOUNT}]
                ),
                "ArchiveMountCollision",
            )
    if not existing:
        desired_pod.setdefault("volumes", []).append(volume)
    product = next(c for c in desired_pod["containers"] if c["name"] == "product")
    if not any(m.get("name") == ARCHIVE_PVC_NAME for m in product.get("volumeMounts", [])):
        product.setdefault("volumeMounts", []).append(mount)
    annotations = desired_spec["template"].setdefault("metadata", {}).setdefault("annotations", {})
    annotations.update(
        {
            "gpu-platform.dev/archive-store-id": store_id,
            "gpu-platform.dev/archive-pvc-uid": pvc_uid,
            "gpu-platform.dev/archive-config-sha256": digest(desired_config),
        }
    )

    def patch(m, field, before, after):
        return [
            {"op": "test", "path": "/metadata/uid", "value": m["uid"]},
            {"op": "test", "path": "/metadata/resourceVersion", "value": m["resourceVersion"]},
            {"op": "test", "path": "/" + field, "value": copy.deepcopy(before)},
            {"op": "replace", "path": "/" + field, "value": copy.deepcopy(after)},
        ]

    descriptor = {
        "contract": "gpu-platform-pilot-archive-install-plan/v1",
        "namespace": namespace,
        "secret_uid": secret_uid,
        "api_uid": api_uid,
        "pvc_uid": pvc_uid,
        "volume_name": spec["volumeName"],
        "store_id": store_id,
        "root": ARCHIVE_ROOT,
        "runtime_image": expected_image,
        "original_secret_data_sha256": digest(data),
        "desired_secret_data_sha256": digest(desired_data),
        "original_api_spec_sha256": digest(current_spec),
        "desired_api_spec_sha256": digest(desired_spec),
        "secret_state": "desired" if config.get("observation_archive") == archive else "original",
        "api_state": "desired"
        if native_api_spec(current_spec) == native_api_spec(desired_spec)
        else "original",
        "non_config_secret_values_preserved": True,
        "images_rbac_database_unchanged": True,
        "storage_ownership_verified": False,
        "archive_restart_readback_accepted": False,
        "backup_custody_accepted": False,
        "cluster_mutation_performed": False,
    }
    descriptor["descriptor_sha256"] = digest(descriptor)
    return (
        descriptor,
        patch(sm, "data", data, desired_data),
        patch(dm, "spec", current_spec, desired_spec),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["pvc", "install"])
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--store-id", required=True)
    parser.add_argument("--output-directory", required=True)
    parser.add_argument("--expected-image")
    for flag in ("secret-file", "deployment-file", "pvc-file", "secret-uid", "api-uid", "pvc-uid"):
        parser.add_argument("--" + flag)
    args = parser.parse_args()
    if args.action == "pvc":
        request = observation_archive_pvc(args.namespace, args.store_id)
        output = _private_output_directory(Path(args.output_directory))
        _write_new(output / "pvc.json", canonical(request) + b"\n", 0o600)
        print(
            json.dumps({"pvc_request_sha256": digest(request), "cluster_mutation_performed": False})
        )
    else:
        check(
            all(
                getattr(args, name)
                for name in (
                    "secret_file",
                    "deployment_file",
                    "pvc_file",
                    "secret_uid",
                    "api_uid",
                    "pvc_uid",
                    "expected_image",
                )
            ),
            "ArchiveInstallInputsRequired",
        )
        values = [
            _unique_json(
                read_private(Path(path), maximum=4 * 1024 * 1024), "ArchiveSnapshotInvalid"
            )
            for path in (args.secret_file, args.deployment_file, args.pvc_file)
        ]
        descriptor, secret_patch, api_patch = prepare(
            *values,
            namespace=args.namespace,
            secret_uid=args.secret_uid,
            api_uid=args.api_uid,
            pvc_uid=args.pvc_uid,
            store_id=args.store_id,
            expected_image=args.expected_image,
        )
        output = _private_output_directory(Path(args.output_directory))
        for name, value in (
            ("plan.json", descriptor),
            ("secret-patch.json", secret_patch),
            ("api-patch.json", api_patch),
        ):
            _write_new(output / name, canonical(value) + b"\n", 0o600)
        print(json.dumps(descriptor))


if __name__ == "__main__":
    main()
