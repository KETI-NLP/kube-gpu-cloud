"""CAS-roll the four pilot product deployments to one offline-imported image.

An explicitly preserved stopped Deployment stays at replicas=0; its configured
image is not reported as an image observed in a running container.
Only the release manifest and schema061..065→current config fields in the existing Secret
are changed. Database, OIDC, API TLS, cursor, catalog and scope material is preserved
byte-for-byte. Every Deployment keeps its UID and is replaced with its current
resourceVersion. A rerun reconciles an already-applied Secret or Deployment after
response loss; mixed or foreign state is rejected.
"""

from __future__ import annotations

import argparse
import base64
import copy
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import time
import urllib.parse
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from gpu_platform.entrypoints.deployment_config import RELEASE_PACKAGES, SCHEMA_VERSION

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.update_release_pilot_secret import SECRET, check, command, decoded, object_get  # noqa: E402, I001

CONTRACT = "gpu-platform-release-pilot-runtime-rollout/v1"
RECEIPT_CONTRACT = "gpu-platform-release-pilot-runtime-rollout-receipt/v1"
DEPLOYMENTS = {
    "gpu-platform-api": "api",
    "gpu-platform-worker": "worker",
    "gpu-platform-user-serving-worker": "user-serving-worker",
    "gpu-platform-serving-scope-worker": "serving-scope-worker",
}
PAUSABLE_DEPLOYMENTS = set(DEPLOYMENTS)
MAX_MANIFEST = 1024 * 1024


def _regular(path: Path, maximum: int = MAX_MANIFEST) -> bytes:
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise ValueError("ReleaseManifestUnavailable") from None
    try:
        info = os.fstat(descriptor)
        check(
            stat.S_ISREG(info.st_mode)
            and info.st_uid == os.geteuid()
            and info.st_nlink == 1
            and not info.st_mode & 0o022
            and 0 < info.st_size <= maximum,
            "ReleaseManifestInvalid",
        )
        raw = os.read(descriptor, maximum + 1)
        check(len(raw) == info.st_size, "ReleaseManifestInvalid")
        return raw
    finally:
        os.close(descriptor)


def _manifest(raw: bytes) -> dict:
    try:
        value = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("ReleaseManifestInvalid") from None
    check(
        isinstance(value, dict)
        and set(value) == {"contract", "python_version", "architecture", "packages"}
        and value["contract"] == "gpu-platform-wheel-set/v1"
        and value["python_version"] == "3.12.14"
        and value["architecture"] == "x86_64"
        and isinstance(value["packages"], dict)
        and set(value["packages"]) == set(RELEASE_PACKAGES)
        and all(
            isinstance(item, str)
            and len(item) == 64
            and all(character in "0123456789abcdef" for character in item)
            for item in value["packages"].values()
        ),
        "ReleaseManifestInvalid",
    )
    return value


def _digest(value) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def prepare_secret(
    current: dict,
    manifest_raw: bytes,
    *,
    namespace: str,
    secret_uid: str,
    expected_current_release_sha256: str,
) -> tuple[dict, dict]:
    metadata = current.get("metadata", {})
    data = current.get("data")
    if not isinstance(data, dict):
        raise ValueError("PilotSecretChanged")
    check(
        current.get("apiVersion") == "v1"
        and current.get("kind") == "Secret"
        and current.get("type") == "Opaque"
        and metadata.get("name") == SECRET
        and metadata.get("namespace") == namespace
        and metadata.get("uid") == secret_uid
        and isinstance(metadata.get("resourceVersion"), str)
        and not metadata.get("deletionTimestamp")
        and isinstance(data, dict),
        "PilotSecretChanged",
    )
    candidate = _manifest(manifest_raw)
    candidate_sha256 = hashlib.sha256(manifest_raw).hexdigest()
    try:
        config = json.loads(decoded(data, "config.json"))
        current_manifest_raw = decoded(data, "release.json")
        current_manifest = _manifest(current_manifest_raw)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("PilotSecretChanged") from None
    check(isinstance(config, dict), "PilotSecretChanged")
    release = config.get("release")
    check(
        config.get("contract") == "gpu-platform-pilot-deployment/v1"
        and config.get("schema_version") in {61, 62, 63, 64, 65, 66, 67, SCHEMA_VERSION}
        and isinstance(release, dict)
        and release.get("manifest_file") == "/runtime/release.json"
        and release.get("manifest_sha256") == hashlib.sha256(current_manifest_raw).hexdigest()
        and release.get("python_version") == current_manifest["python_version"]
        and release.get("architecture") == current_manifest["architecture"],
        "PilotSecretChanged",
    )
    current_sha256 = hashlib.sha256(current_manifest_raw).hexdigest()
    state = (
        "desired"
        if current_sha256 == candidate_sha256
        and current_manifest == candidate
        and config["schema_version"] == SCHEMA_VERSION
        else "original"
        if current_sha256 == expected_current_release_sha256
        and config["schema_version"] in {61, 62, 63, 64, 65, 66, 67, SCHEMA_VERSION}
        else None
    )
    check(state is not None, "PilotSecretReleaseDrift")
    merged_config = copy.deepcopy(config)
    merged_config["schema_version"] = SCHEMA_VERSION
    merged_config["release"].update(
        {
            "manifest_sha256": candidate_sha256,
            "python_version": candidate["python_version"],
            "architecture": candidate["architecture"],
        }
    )
    merged_data = dict(data)
    merged_data["release.json"] = base64.b64encode(manifest_raw).decode()
    merged_data["config.json"] = base64.b64encode(
        json.dumps(merged_config, sort_keys=True, separators=(",", ":")).encode()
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
        "data": merged_data,
    }
    return request, {
        "state": state,
        "schema_upgrade_required": config["schema_version"] != SCHEMA_VERSION,
        "database_migration_performed": False,
        "secret_uid": secret_uid,
        "resource_version": metadata["resourceVersion"],
        "release_manifest_sha256": candidate_sha256,
        "all_other_secret_values_preserved": all(
            merged_data.get(key) == value
            for key, value in data.items()
            if key not in {"config.json", "release.json"}
        ),
        "database_and_route_inputs_preserved": all(
            merged_data.get(key) == data.get(key)
            for key in (
                "db-ca.pem",
                "cursor.secret",
                "oidc-ca.pem",
                "api-ca.pem",
                "api.crt",
                "api.key",
                "serving-catalog.json",
                "scope-provisioner.json",
            )
        )
        and all(
            merged_data.get(key) == value for key, value in data.items() if key.endswith(".dsn")
        ),
    }


def _image_rows(spec: dict):
    template = spec.get("template", {}).get("spec", {})
    rows = []
    for field in ("initContainers", "containers"):
        values = template.get(field, [])
        check(isinstance(values, list), "PilotDeploymentChanged")
        for index, value in enumerate(values):
            check(
                isinstance(value, dict) and isinstance(value.get("image"), str),
                "PilotDeploymentChanged",
            )
            rows.append((field, index, value["image"]))
    check(bool(rows), "PilotDeploymentChanged")
    return rows


def prepare_deployment(
    current: dict,
    *,
    namespace: str,
    name: str,
    deployment_uid: str,
    expected_current_image: str,
    desired_image: str,
    desired_image_id: str,
    release: str,
    manifest_sha256: str,
    resume_paused_deployment: bool = False,
    preserve_paused_deployment: bool = False,
    isolate_runtime_database_role: bool = False,
    image_pull_policy: str | None = None,
) -> tuple[dict, dict]:
    check(
        type(resume_paused_deployment) is type(preserve_paused_deployment) is bool
        and not (resume_paused_deployment and preserve_paused_deployment),
        "PilotDeploymentPauseIntentInvalid",
    )
    metadata = current.get("metadata", {})
    spec = current.get("spec")
    if not isinstance(spec, dict):
        raise ValueError("PilotDeploymentChanged")
    check(
        current.get("apiVersion") == "apps/v1"
        and current.get("kind") == "Deployment"
        and metadata.get("name") == name
        and metadata.get("namespace") == namespace
        and metadata.get("uid") == deployment_uid
        and isinstance(metadata.get("resourceVersion"), str)
        and not metadata.get("deletionTimestamp")
        and isinstance(spec, dict),
        "PilotDeploymentChanged",
    )
    rows = _image_rows(spec)
    images = {row[2] for row in rows}
    template_metadata = spec.get("template", {}).get("metadata", {})
    desired_marker = (
        template_metadata.get("labels", {}).get("gpu-platform.example/release") == release
        and template_metadata.get("annotations", {}).get("gpu-platform.dev/release-manifest-sha256")
        == manifest_sha256
    )
    projection = None
    if isolate_runtime_database_role:
        projection = _database_role_projection(spec, name)
        check(
            not (images == {desired_image} and desired_marker) or projection["already_isolated"],
            "PilotDeploymentProjectionDrift",
        )
    replicas = 0 if preserve_paused_deployment else 1
    check(
        type(spec.get("replicas")) is int
        and (spec["replicas"] == replicas or resume_paused_deployment and spec["replicas"] == 0)
        and (
            not (resume_paused_deployment or preserve_paused_deployment)
            or name in PAUSABLE_DEPLOYMENTS
        ),
        "PilotDeploymentReplicasChanged",
    )
    state = (
        "desired"
        if images == {desired_image} and desired_marker and spec.get("replicas") == replicas
        else "original"
        if images == {expected_current_image} and not desired_marker
        else None
    )
    check(state is not None, "PilotDeploymentImageDrift")
    desired_spec = copy.deepcopy(spec)
    desired_spec["replicas"] = replicas
    for field, index, _image in rows:
        desired_spec["template"]["spec"][field][index]["image"] = desired_image
        if image_pull_policy is not None:
            desired_spec["template"]["spec"][field][index]["imagePullPolicy"] = image_pull_policy
    if projection is not None:
        desired_spec["template"]["spec"]["initContainers"][0]["command"] = projection["command"]
    desired_spec["template"].setdefault("metadata", {}).setdefault("labels", {})[
        "gpu-platform.example/release"
    ] = release
    desired_spec["template"]["metadata"].setdefault("annotations", {})[
        "gpu-platform.dev/release-manifest-sha256"
    ] = manifest_sha256
    labels = dict(metadata.get("labels", {}))
    labels["gpu-platform.example/release"] = release
    request: dict = {
        "apiVersion": "apps/v1",
        "kind": "Deployment",
        "metadata": {
            key: copy.deepcopy(metadata[key])
            for key in (
                "name",
                "namespace",
                "uid",
                "resourceVersion",
                "labels",
                "annotations",
                "finalizers",
            )
            if key in metadata
        },
        "spec": desired_spec,
    }
    request["metadata"]["labels"] = labels
    summary = {
        "name": name,
        "uid": deployment_uid,
        "resource_version": metadata["resourceVersion"],
        "state": state,
        "desired_spec_sha256": _digest(desired_spec),
        "containers": len(rows),
        "desired_image": desired_image,
        "desired_image_id": desired_image_id,
    }
    if projection is not None:
        summary["runtime_database_role_isolated"] = True
    if preserve_paused_deployment:
        summary["preserved_paused"] = True
    return request, summary


def _database_role_projection(spec: dict, name: str) -> dict:
    """Upgrade only the known materializer, preserving all other pod fields."""
    from scripts.pilot_api_access_inputs import CLUSTER_FILES, PROBE_FILES
    from scripts.release_pilot_kubernetes_bundle import (
        _runtime_secret_projection,
        _volume_materializer,
    )

    check(name in DEPLOYMENTS, "PilotDeploymentProjectionDrift")
    role = DEPLOYMENTS[name]
    pod = spec.get("template", {}).get("spec", {})
    containers = pod.get("containers", [])
    initializers = pod.get("initContainers", [])
    volumes = pod.get("volumes", [])
    check(
        isinstance(containers, list)
        and bool(containers)
        and isinstance(containers[0], dict)
        and containers[0].get("name") == "product"
        and containers[0].get("command")
        == ["gpu-platform-server", role, "--config", "/runtime/config.json"]
        and isinstance(initializers, list)
        and bool(initializers)
        and isinstance(initializers[0], dict),
        "PilotDeploymentProjectionDrift",
    )
    check(isinstance(volumes, list), "PilotDeploymentProjectionDrift")
    accepted_secrets = [
        {"secretName": SECRET, "defaultMode": 0o440},
        _runtime_secret_projection(SECRET, role),
    ]
    if role == "api":
        accepted_secrets.extend(
            _runtime_secret_projection(SECRET, role, tuple(keys))
            for keys in (CLUSTER_FILES, CLUSTER_FILES | PROBE_FILES)
        )
    private_volumes = [
        v for v in volumes if isinstance(v, dict) and v.get("name") == "private-inputs"
    ]
    check(
        len(private_volumes) == 1
        and set(private_volumes[0]) == {"name", "secret"}
        and private_volumes[0]["secret"] in accepted_secrets
        and [v for v in volumes if isinstance(v, dict) and v.get("name") == "runtime"]
        == [{"name": "runtime", "emptyDir": {"medium": "Memory", "sizeLimit": "16Mi"}}],
        "PilotDeploymentProjectionDrift",
    )
    for container in containers:
        check(isinstance(container, dict), "PilotDeploymentProjectionDrift")
        mounts = container.get("volumeMounts", [])
        check(
            isinstance(mounts, list)
            and all(
                isinstance(m, dict) and m.get("name") not in {"private-inputs", "api-access-inputs"}
                for m in mounts
            ),
            "PilotDeploymentProjectionDrift",
        )
    current = initializers[0]
    check(isinstance(current.get("image"), str), "PilotDeploymentProjectionDrift")
    desired = _volume_materializer(current["image"], SECRET, database_role=role)
    previous = _volume_materializer(current["image"], SECRET)
    legacy = copy.deepcopy(previous)
    legacy["command"][2] = previous["command"][2].replace(
        "cp --no-preserve=mode /input/* /runtime/;", "cp /input/* /runtime/;", 1
    )
    normalized = copy.deepcopy(current)
    for field, value in (
        ("resources", {}),
        ("terminationMessagePath", "/dev/termination-log"),
        ("terminationMessagePolicy", "File"),
    ):
        if field in normalized:
            check(normalized[field] == value, "PilotDeploymentProjectionDrift")
            del normalized[field]
    access = [v for v in volumes if isinstance(v, dict) and v.get("name") == "api-access-inputs"]
    if access:
        from scripts.pilot_api_access_inputs import access_materializer

        check(
            name == "gpu-platform-api"
            and len(access) == 1
            and set(access[0]) == {"name", "secret"}
            and isinstance(access[0]["secret"], dict),
            "PilotDeploymentProjectionDrift",
        )
        secret = access[0]["secret"]
        check(
            set(secret) == {"secretName", "defaultMode", "items"}
            and isinstance(secret["secretName"], str)
            and re.fullmatch(
                r"gpu-platform-api-access-(?:inputs|[a-f0-9]{24})", secret["secretName"]
            )
            is not None
            and type(secret["defaultMode"]) is int
            and secret["defaultMode"] == 0o440
            and secret["items"]
            in (
                [dict(key=k, path=k) for k in sorted(CLUSTER_FILES | {"adapter-config.json"})],
                [
                    dict(key=k, path=k)
                    for k in sorted(CLUSTER_FILES | PROBE_FILES | {"adapter-config.json"})
                ],
            ),
            "PilotDeploymentProjectionDrift",
        )
        desired["command"] = access_materializer(desired["command"])
        desired["volumeMounts"].append(
            dict(name="api-access-inputs", mountPath="/access", readOnly=True)
        )
        check(
            _digest(normalized) == _digest(desired)
            and all(
                isinstance(c, dict)
                and isinstance(c.get("volumeMounts", []), list)
                and all(
                    isinstance(m, dict) and m.get("name") != "api-access-inputs"
                    for m in c.get("volumeMounts", [])
                )
                for c in initializers[1:]
            ),
            "PilotDeploymentProjectionDrift",
        )
    check(normalized in (legacy, previous, desired), "PilotDeploymentProjectionDrift")
    return {"command": desired["command"], "already_isolated": normalized == desired}


def _whoami(base: list[str], expected: str, *, runner) -> None:
    try:
        value = json.loads(command([*base, "auth", "whoami", "-o", "json"], runner=runner))
    except (json.JSONDecodeError, subprocess.TimeoutExpired, OSError):
        raise ValueError("PilotSubjectUnavailable") from None
    check(
        value.get("status", {}).get("userInfo", {}).get("username") == expected,
        "PilotSubjectChanged",
    )


def _replace(base, body, expected, *, dry_run, runner):
    args = [*base, "replace", "--validate=strict", "-o", "name"]
    if dry_run:
        args.append("--dry-run=server")
    args.extend(["-f", "-"])
    try:
        output = command(args, runner=runner, body=json.dumps(body).encode())
    except (OSError, subprocess.TimeoutExpired):
        raise ValueError("PilotReplaceOutcomeUnknown") from None
    check(output == (expected + "\n").encode(), "PilotReplaceResponseInvalid")


def _controller(value: dict, kind: str) -> dict:
    matches = [
        item
        for item in value.get("metadata", {}).get("ownerReferences", [])
        if item.get("controller") is True
        and item.get("apiVersion") == "apps/v1"
        and item.get("kind") == kind
    ]
    check(len(matches) == 1, "PilotRolloutControllerChanged")
    return matches[0]


def _ready_evidence(
    base,
    namespace,
    name,
    uid,
    image,
    image_id,
    release,
    manifest_sha256,
    node,
    *,
    runner,
    expected_spec_sha256=None,
    restart_counts=None,
):
    component = DEPLOYMENTS[name]
    path = f"/apis/apps/v1/namespaces/{namespace}/deployments/{name}"
    deployment = object_get(base, path, runner=runner)
    request, summary = prepare_deployment(
        deployment,
        namespace=namespace,
        name=name,
        deployment_uid=uid,
        expected_current_image=image,
        desired_image=image,
        desired_image_id=image_id,
        release=release,
        manifest_sha256=manifest_sha256,
    )
    del request
    if expected_spec_sha256 is not None:
        check(
            summary["desired_spec_sha256"] == expected_spec_sha256,
            "PilotDeploymentSpecDrift",
        )
    status = deployment.get("status", {})
    if not (
        summary["state"] == "desired"
        and status.get("observedGeneration") == deployment.get("metadata", {}).get("generation")
        and status.get("updatedReplicas") == 1
        and status.get("readyReplicas") == 1
        and status.get("availableReplicas") == 1
        and status.get("unavailableReplicas") in (None, 0)
    ):
        return None
    selector = urllib.parse.quote(f"app.kubernetes.io/component={component}", safe="")
    pods = object_get(
        base,
        f"/api/v1/namespaces/{namespace}/pods?labelSelector={selector}",
        runner=runner,
    ).get("items", [])
    current = [item for item in pods if not item.get("metadata", {}).get("deletionTimestamp")]
    if len(current) != 1:
        return None
    pod = current[0]
    pod_owner = _controller(pod, "ReplicaSet")
    replicaset = object_get(
        base,
        f"/apis/apps/v1/namespaces/{namespace}/replicasets/{pod_owner['name']}",
        runner=runner,
    )
    deployment_owner = _controller(replicaset, "Deployment")
    check(
        pod_owner.get("uid") == replicaset.get("metadata", {}).get("uid")
        and deployment_owner.get("uid") == uid
        and deployment_owner.get("name") == name
        and not replicaset.get("metadata", {}).get("deletionTimestamp"),
        "PilotRolloutControllerChanged",
    )
    check(
        pod.get("spec", {}).get("nodeName") == node
        and {row[2] for row in _image_rows({"template": {"spec": pod.get("spec", {})}})} == {image},
        "PilotRolloutPodImageChanged",
    )
    statuses = pod.get("status", {}).get("containerStatuses", [])
    init_statuses = pod.get("status", {}).get("initContainerStatuses", [])
    pod_spec = pod.get("spec", {})

    # A partial status array must not certify a missing sidecar or init container.
    def complete(field, observed):
        expected = [item.get("name") for item in pod_spec.get(field, [])]
        actual = [item.get("name") for item in observed]
        return len(actual) == len(expected) and set(actual) == set(expected)

    if restart_counts is not None:
        check(
            isinstance(restart_counts, dict)
            and set(restart_counts) == {"containers", "initContainers"}
            and all(
                isinstance(restart_counts[field], dict)
                and set(restart_counts[field]) == {row["name"] for row in pod_spec.get(field, [])}
                and all(
                    type(count) is int and count >= 0 for count in restart_counts[field].values()
                )
                for field in ("containers", "initContainers")
            ),
            "PilotRecoveryRestartCountsInvalid",
        )

    def expected_restarts(field, row):
        return 0 if restart_counts is None else restart_counts[field][row["name"]]

    if not (
        pod.get("status", {}).get("phase") == "Running"
        and statuses
        and complete("containers", statuses)
        and complete("initContainers", init_statuses)
        and all(
            row.get("ready") is True
            and row.get("restartCount") == expected_restarts("containers", row)
            and row.get("imageID") == image_id
            and (
                restart_counts is None
                or "running" in row.get("state", {})
                and bool(row.get("containerID"))
            )
            for row in statuses
        )
        and all(
            row.get("restartCount") == expected_restarts("initContainers", row)
            and row.get("imageID") == image_id
            and row.get("state", {}).get("terminated", {}).get("exitCode") == 0
            for row in init_statuses
        )
    ):
        return None
    evidence = {
        "deployment_uid": uid,
        "replicaset_uid": replicaset["metadata"]["uid"],
        "pod_uid": pod["metadata"]["uid"],
        "container_count": len(statuses),
        "init_container_count": len(init_statuses),
        "restart_count": sum(row["restartCount"] for row in statuses + init_statuses),
        "image_id": image_id,
    }
    if restart_counts is not None:
        evidence["restart_counts"] = copy.deepcopy(restart_counts)
        evidence["container_ids"] = {row["name"]: row["containerID"] for row in statuses}
    return evidence


def _paused_evidence(
    base,
    namespace,
    name,
    uid,
    image,
    image_id,
    release,
    manifest_sha256,
    *,
    runner,
    expected_spec_sha256,
    image_pull_policy: str | None = None,
):
    """Configuration readback only, NOT CPU/GPU termination or return authority."""
    path = f"/apis/apps/v1/namespaces/{namespace}/deployments/{name}"
    deployment = object_get(base, path, runner=runner)
    _, summary = prepare_deployment(
        deployment,
        namespace=namespace,
        name=name,
        deployment_uid=uid,
        expected_current_image=image,
        desired_image=image,
        desired_image_id=image_id,
        release=release,
        manifest_sha256=manifest_sha256,
        preserve_paused_deployment=True,
        image_pull_policy=image_pull_policy,
    )
    check(summary["desired_spec_sha256"] == expected_spec_sha256, "PilotDeploymentSpecDrift")
    status = deployment.get("status", {})
    generation = deployment["metadata"].get("generation")
    if not (
        summary["state"] == "desired"
        and type(generation) is int
        and generation > 0
        and type(status.get("observedGeneration")) is int
        and status["observedGeneration"] == generation
        and all(
            status.get(field) in (None, 0) and type(status.get(field)) in {type(None), int}
            for field in (
                "replicas",
                "updatedReplicas",
                "readyReplicas",
                "availableReplicas",
                "unavailableReplicas",
                "terminatingReplicas",
            )
        )
    ):
        return None
    selector = urllib.parse.quote(f"app.kubernetes.io/component={DEPLOYMENTS[name]}", safe="")
    listing = object_get(
        base, f"/api/v1/namespaces/{namespace}/pods?labelSelector={selector}", runner=runner
    )
    check(
        type(listing.get("items")) is list and not listing.get("metadata", {}).get("continue"),
        "PilotPausedPodListIncomplete",
    )
    if listing["items"]:  # Include terminating Pods; absence is not physical return.
        return None
    after = object_get(base, path, runner=runner)
    check(after == deployment, "PilotPausedDeploymentChanged")
    return dict(
        deployment_uid=uid,
        preserved_paused=True,
        replicas=0,
        configured_image=image,
        running_image_id_verified=False,
        observed_matching_Pods=0,
        physical_or_settlement_authority=False,
    )


def _receipt_directory(path: Path) -> int:
    """Pin the existing owner-private output directory, on any filesystem.

    Keep legacy direct /tmp outputs, but do not require durable recovery
    receipts to live on a volatile filesystem. Never create parent directories
    or follow a substituted directory; callers own the destination choice.
    """
    check(path.is_absolute() and ".." not in path.parts, "PilotReceiptPathInvalid")
    descriptor = None
    try:
        descriptor = os.open(
            path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
        )
        opened = os.fstat(descriptor)
        current = path.parent.lstat()
        check(
            stat.S_ISDIR(opened.st_mode)
            and (opened.st_dev, opened.st_ino) == (current.st_dev, current.st_ino)
            and path.parent.resolve(strict=True) == path.parent
            and (
                path.parent == Path("/tmp")
                or opened.st_uid == os.geteuid()
                and stat.S_IMODE(opened.st_mode) == 0o700
            ),
            "PilotReceiptPathInvalid",
        )
        return descriptor
    except BaseException:
        if descriptor is not None:
            os.close(descriptor)
        raise


def _write_receipt(path: Path, value: dict) -> None:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    directory = _receipt_directory(path)
    try:
        descriptor = os.open(
            path.name,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
            0o600,
            dir_fd=directory,
        )
        try:
            offset = 0
            while offset < len(raw):
                written = os.write(descriptor, raw[offset:])
                check(written > 0, "PilotReceiptWriteFailed")
                offset += written
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        os.fsync(directory)
    finally:
        os.close(directory)


def _deployment_map(values: list[str]) -> dict[str, str]:
    result = {}
    for value in values:
        try:
            name, uid = value.split("=", 1)
            UUID(uid)
        except (ValueError, AttributeError):
            raise ValueError("PilotDeploymentPinInvalid") from None
        check(name in DEPLOYMENTS and name not in result, "PilotDeploymentPinInvalid")
        result[name] = uid
    check(set(result) == set(DEPLOYMENTS), "PilotDeploymentPinInvalid")
    return result


def _private_non_release_material(secret):
    """Private comparison input, including encoded credentials; never log it."""
    data = secret["data"]
    config = json.loads(decoded(data, "config.json"))
    config.pop("release", None)
    config.pop("schema_version", None)
    return {
        "config": config,
        "data": {
            key: value for key, value in data.items() if key not in {"config.json", "release.json"}
        },
    }


def non_release_material_sha256(secret: dict) -> str:
    """Return only a canonical digest suitable for a public preservation receipt."""
    return _digest(_private_non_release_material(secret))


def _current_target(base, args, *, runner):
    _whoami(base, args.expected_subject, runner=runner)
    cluster = object_get(base, "/api/v1/namespaces/kube-system", runner=runner)
    namespace = object_get(base, f"/api/v1/namespaces/{args.namespace}", runner=runner)
    node = object_get(base, f"/api/v1/nodes/{args.node}", runner=runner)
    check(
        cluster.get("metadata", {}).get("uid") == args.cluster_uid
        and namespace.get("metadata", {}).get("uid") == args.namespace_uid
        and not namespace.get("metadata", {}).get("deletionTimestamp"),
        "PilotRolloutTargetChanged",
    )
    check(
        node.get("metadata", {}).get("uid") == args.node_uid
        and node.get("status", {}).get("nodeInfo", {}).get("bootID") == args.node_boot_id
        and any(
            condition.get("type") == "Ready" and condition.get("status") == "True"
            for condition in node.get("status", {}).get("conditions", [])
        )
        and not node.get("metadata", {}).get("deletionTimestamp"),
        "PilotRolloutNodeChanged",
    )


def run(args, *, runner=subprocess.run, sleeper=time.sleep) -> dict:
    isolate = getattr(args, "isolate_runtime_database_role", False)
    check(type(isolate) is bool, "PilotRolloutInputInvalid")
    kubeconfig = Path(args.kubeconfig)
    info = kubeconfig.lstat()
    check(
        stat.S_ISREG(info.st_mode)
        and info.st_uid == os.geteuid()
        and info.st_nlink == 1
        and not info.st_mode & 0o077,
        "PilotKubeconfigNotPrivate",
    )
    for value in (
        args.cluster_uid,
        args.namespace_uid,
        args.secret_uid,
        args.node_uid,
        args.node_boot_id,
    ):
        UUID(value)
    deployments = _deployment_map(args.deployment)
    resume = getattr(args, "resume_deployment", [])
    preserve = getattr(args, "preserve_paused_deployment", [])
    check(
        len(resume) == len(set(resume)) and set(resume) <= PAUSABLE_DEPLOYMENTS,
        "PilotDeploymentResumeInvalid",
    )
    check(
        type(preserve) is list
        and all(type(name) is str for name in preserve)
        and len(preserve) == len(set(preserve))
        and set(preserve) <= PAUSABLE_DEPLOYMENTS
        and not set(preserve) & set(resume),
        "PilotDeploymentPauseIntentInvalid",
    )
    check(
        args.release
        in {
            "v0.242",
            "v0.243",
            "v0.244",
            "v0.248",
            "v0.254",
            "v0.259",
            "v0.350",
            "v0.435",
            "v0.455",
            "v0.512",
            "v0.523",
            "v0.576",
            "v0.586",
            "v0.616",
            "v0.657",
            "v0.675",
            "v0.680",
            "v0.684",
            "v0.690",
            "v0.712",
            "v0.718",
            "v0.732",
            "v0.829",
            "v1.0.0-rc1",
            "v1.0.0-rc2",
            "v1.0.0-rc3",
            "v1.0.0-rc4",
            "v1.0.0",
            "v1.1.0",
            "v1.2.0",
            "v1.3.0",
            "v1.4.0",
            "v1.5.0",
            "v2.0.0",
            "v2.1.0",
            "v2.2.0",
            "v2.3.0",
            "v2.4.0",
            "v2.5.0",
            "v3.0.0",
            "v3.1.0",
            "v3.2.0",
            "v3.3.0",
            "v3.4.0",
            "v3.5.0",
            "v3.6.0",
            "v3.7.0",
            "v4.0.0",
            "v4.0.1",
            "v4.1.0",
            "v4.2.0",
            "v4.3.0",
            "v4.4.0",
            "v4.5.0",
            "v4.5.1",
            "v4.17.0",
            "v4.18.0",
            "v4.19.0",
            "v4.20.0",
            "v4.21.0",
            "v4.22.0",
            "v4.23.0",
            "v4.24.0",
            "v4.25.0",
            "v4.26.0",
            "v4.27.0",
            "v4.28.0",
            "v4.29.0",
            "v4.30.0",
            "v4.31.0",
            "v4.33.0",
            "v4.36.0",
            "v4.16.0",
            "v4.15.0",
            "v4.14.0",
            "v4.13.1",
            "v4.13.0",
            "v4.12.0",
            "v4.11.0",
            "v4.10.0",
            "v4.9.0",
            "v4.8.0",
            "v4.7.0",
            "v4.6.0",
        }
        and args.expected_current_image != args.desired_image
        and (
            (
                args.desired_image_id.startswith("sha256:")
                and len(args.desired_image_id) == 71
                and all(character in "0123456789abcdef" for character in args.desired_image_id[7:])
            )
            or (
                re.fullmatch(
                    r"127\.0\.0\.1:31547/[a-z0-9/_-]+@sha256:[0-9a-f]{64}",
                    args.desired_image_id,
                )
                is not None
                and args.desired_image == args.desired_image_id
            )
        )
        and 1 <= args.poll_attempts <= 180
        and 0 <= args.poll_interval <= 5,
        "PilotRolloutInputInvalid",
    )
    pull_policy = getattr(args, "image_pull_policy", None)
    check(
        pull_policy is None
        or pull_policy == "Never"
        or (
            pull_policy == "IfNotPresent"
            and re.fullmatch(
                r"127\.0\.0\.1:31547/[a-z0-9/_-]+@sha256:[0-9a-f]{64}",
                args.desired_image,
            )
            is not None
        ),
        "PilotRolloutInputInvalid",
    )
    manifest_raw = _regular(Path(args.release_manifest))
    manifest_sha256 = hashlib.sha256(manifest_raw).hexdigest()
    if not args.dry_run:
        receipt_path = Path(args.receipt_output)
        directory = _receipt_directory(receipt_path)
        os.close(directory)
        check(
            not receipt_path.exists() and not receipt_path.is_symlink(),
            "PilotReceiptPathInvalid",
        )
    base = [
        "kubectl",
        "--kubeconfig",
        str(kubeconfig),
        "--context",
        args.context,
        "--request-timeout=10s",
    ]
    _current_target(base, args, runner=runner)
    secret_path = f"/api/v1/namespaces/{args.namespace}/secrets/{SECRET}"
    current_secret = object_get(base, secret_path, runner=runner)
    secret_request, secret_summary = prepare_secret(
        current_secret,
        manifest_raw,
        namespace=args.namespace,
        secret_uid=args.secret_uid,
        expected_current_release_sha256=args.expected_current_release_sha256,
    )
    original_material = _private_non_release_material(current_secret)
    summaries = []
    requests = []
    for name, uid in deployments.items():
        path = f"/apis/apps/v1/namespaces/{args.namespace}/deployments/{name}"
        current = object_get(base, path, runner=runner)
        request, summary = prepare_deployment(
            current,
            namespace=args.namespace,
            name=name,
            deployment_uid=uid,
            expected_current_image=args.expected_current_image,
            desired_image=args.desired_image,
            desired_image_id=args.desired_image_id,
            release=args.release,
            manifest_sha256=manifest_sha256,
            resume_paused_deployment=name in resume,
            preserve_paused_deployment=name in preserve,
            isolate_runtime_database_role=isolate,
            image_pull_policy=pull_policy,
        )
        summaries.append(summary)
        requests.append((name, request, summary))
    # Validate all four targets before changing even the Secret. A foreign fourth
    # Deployment must not leave three replaced targets or an incompatible config.
    if args.dry_run:
        check(secret_summary["state"] == "original", "PilotDryRunAlreadyApplied")
        check(all(s["state"] == "original" for s in summaries), "PilotDryRunAlreadyApplied")
    if args.dry_run or secret_summary["state"] == "original":
        _current_target(base, args, runner=runner)
        _replace(base, secret_request, f"secret/{SECRET}", dry_run=args.dry_run, runner=runner)
    for name, request, summary in requests:
        if args.dry_run:
            _current_target(base, args, runner=runner)
            _replace(base, request, f"deployment.apps/{name}", dry_run=True, runner=runner)
        elif summary["state"] == "original":
            _current_target(base, args, runner=runner)
            _replace(base, request, f"deployment.apps/{name}", dry_run=False, runner=runner)
    if args.dry_run:
        return {
            "contract": CONTRACT,
            "dry_run": True,
            "cluster_mutation_performed": False,
            "release_manifest_sha256": manifest_sha256,
            "secret": secret_summary,
            "deployments": summaries,
        }
    evidence = None
    for _ in range(args.poll_attempts):
        rows = []
        try:
            for name, uid in deployments.items():
                if name in preserve:
                    row = _paused_evidence(
                        base,
                        args.namespace,
                        name,
                        uid,
                        args.desired_image,
                        args.desired_image_id,
                        args.release,
                        manifest_sha256,
                        runner=runner,
                        expected_spec_sha256=next(
                            summary["desired_spec_sha256"]
                            for summary in summaries
                            if summary["name"] == name
                        ),
                        image_pull_policy=pull_policy,
                    )
                    if row is None:
                        break
                    rows.append({"name": name, **row})
                    continue
                row = _ready_evidence(
                    base,
                    args.namespace,
                    name,
                    uid,
                    args.desired_image,
                    args.desired_image_id,
                    args.release,
                    manifest_sha256,
                    args.node,
                    runner=runner,
                    expected_spec_sha256=next(
                        summary["desired_spec_sha256"]
                        for summary in summaries
                        if summary["name"] == name
                    ),
                )
                if row is None:
                    break
                rows.append({"name": name, **row})
        except ValueError:
            raise
        if len(rows) == len(DEPLOYMENTS):
            evidence = rows
            break
        sleeper(args.poll_interval)
    if evidence is None:
        raise ValueError("PilotRolloutNotReady")
    _current_target(base, args, runner=runner)
    after_secret = object_get(base, secret_path, runner=runner)
    _request, after_summary = prepare_secret(
        after_secret,
        manifest_raw,
        namespace=args.namespace,
        secret_uid=args.secret_uid,
        expected_current_release_sha256=args.expected_current_release_sha256,
    )
    check(
        after_summary["state"] == "desired"
        and after_summary["all_other_secret_values_preserved"]
        and after_summary["database_and_route_inputs_preserved"]
        and _private_non_release_material(after_secret) == original_material,
        "PilotSecretAfterRolloutChanged",
    )
    receipt = {
        "contract": RECEIPT_CONTRACT,
        "cluster_uid": args.cluster_uid,
        "namespace_uid": args.namespace_uid,
        "node_uid": args.node_uid,
        "node_boot_id": args.node_boot_id,
        "secret_uid": args.secret_uid,
        "release": args.release,
        "release_manifest_sha256": manifest_sha256,
        "image": args.desired_image,
        "image_id": args.desired_image_id,
        "deployments": evidence,
        "secret_non_release_values_preserved": True,
        "secret_non_release_material_sha256": non_release_material_sha256(after_secret),
        "completed_at": datetime.now(UTC).isoformat(),
    }
    receipt["receipt_sha256"] = _digest(receipt)
    _write_receipt(Path(args.receipt_output), receipt)
    return {
        "contract": RECEIPT_CONTRACT,
        "accepted": True,
        "release_manifest_sha256": manifest_sha256,
        "image_id": args.desired_image_id,
        "deployments_ready": len(evidence) - len(preserve),
        "deployments_preserved_paused": len(preserve),
        "receipt_sha256": receipt["receipt_sha256"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kubeconfig", required=True)
    parser.add_argument("--context", default="local")
    parser.add_argument("--expected-subject", required=True)
    parser.add_argument("--cluster-uid", required=True)
    parser.add_argument("--namespace", required=True)
    parser.add_argument("--namespace-uid", required=True)
    parser.add_argument("--node", required=True)
    parser.add_argument("--node-uid", required=True)
    parser.add_argument("--node-boot-id", required=True)
    parser.add_argument("--secret-uid", required=True)
    parser.add_argument("--deployment", action="append", required=True)
    parser.add_argument("--resume-deployment", action="append", default=[])
    parser.add_argument(
        "--preserve-paused-deployment",
        action="append",
        default=[],
        help="Update this explicitly stopped Deployment without resuming it",
    )
    parser.add_argument("--isolate-runtime-database-role", action="store_true")
    parser.add_argument("--release-manifest", required=True)
    parser.add_argument("--expected-current-release-sha256", required=True)
    parser.add_argument("--expected-current-image", required=True)
    parser.add_argument("--desired-image", required=True)
    parser.add_argument("--desired-image-id", required=True)
    parser.add_argument("--image-pull-policy", choices=("Never", "IfNotPresent"), default=None)
    parser.add_argument("--release", required=True)
    parser.add_argument("--receipt-output")
    parser.add_argument("--poll-attempts", type=int, default=120)
    parser.add_argument("--poll-interval", type=float, default=2)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    if args.apply and not args.receipt_output:
        parser.error("--apply requires --receipt-output")
    if args.dry_run and args.receipt_output:
        parser.error("--dry-run does not accept --receipt-output")
    try:
        result = run(args)
    except Exception as error:
        parser.error(type(error).__name__)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
