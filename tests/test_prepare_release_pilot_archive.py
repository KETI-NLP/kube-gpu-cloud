# ruff: noqa: F811

import base64
import copy
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform.entrypoints.deployment_config import SCHEMA_VERSION
from gpu_platform_evidence import canonical, digest
from test_release_pilot_kubernetes_bundle import arguments, load, manifest  # noqa: F401

from scripts import prepare_release_pilot_archive as archive
from scripts.prepare_release_pilot_archive import prepare
from scripts.release_pilot_kubernetes_bundle import ARCHIVE_MOUNT, observation_archive_pvc, render


@pytest.fixture
def snapshots(tmp_path, manifest):
    args = arguments(tmp_path, manifest)
    render(args)
    root = tmp_path / "bundle"
    secret = load(root / "20-migrate.json")["items"][0]
    api = next(
        x
        for x in load(root / "50-runtime.json")["items"]
        if x["kind"] == "Deployment" and x["metadata"]["name"] == "gpu-platform-api"
    )
    store_id = str(uuid4())
    pvc = observation_archive_pvc(args.namespace, store_id)
    for value in (secret, api, pvc):
        value["metadata"].update(uid=str(uuid4()), resourceVersion="123")
    pvc["spec"]["volumeName"] = "pvc-" + pvc["metadata"]["uid"]
    pvc["status"] = {"phase": "Bound", "capacity": {"storage": "1Gi"}}
    return [secret, api, pvc], {
        "namespace": args.namespace,
        "secret_uid": secret["metadata"]["uid"],
        "api_uid": api["metadata"]["uid"],
        "pvc_uid": pvc["metadata"]["uid"],
        "store_id": store_id,
        "expected_image": args.product_image,
    }


def apply_patch_to_snapshot(value, operations):
    value = copy.deepcopy(value)
    for op in operations:
        path = op["path"].strip("/").split("/")
        target = value
        for part in path[:-1]:
            target = target[part]
        if op["op"] == "test":
            if target[path[-1]] != op["value"]:
                raise ValueError("CASConflict")
        else:
            assert op["op"] == "replace"
            target[path[-1]] = op["value"]
    return value


@pytest.mark.parametrize(
    "schema_version", [*range(SCHEMA_VERSION - 5, SCHEMA_VERSION), SCHEMA_VERSION + 1]
)
def test_noncurrent_schema_rejected_before_private_CAS_generation(
    snapshots, monkeypatch, schema_version
):
    values, kwargs = snapshots
    config = json.loads(base64.b64decode(values[0]["data"]["config.json"]))
    config["schema_version"] = schema_version
    values[0]["data"]["config.json"] = base64.b64encode(canonical(config)).decode()
    before = digest(values)

    def unexpected(*args, **kwargs):
        pytest.fail("noncurrent schema must be rejected before private CAS generation")

    monkeypatch.setattr(archive, "canonical", unexpected)
    with pytest.raises(ValueError, match="^ArchiveConfigDrift$"):
        prepare(*values, **kwargs)
    assert digest(values) == before


def test_exact_prepare_replay_and_concurrent_generation_preserve_other_material(snapshots):
    values, kwargs = snapshots
    before = digest(values)
    descriptor, secret_patch, api_patch = prepare(*values, **kwargs)
    assert digest(values) == before

    assert descriptor["storage_ownership_verified"] is False
    assert descriptor["archive_restart_readback_accepted"] is False
    new_secret = apply_patch_to_snapshot(values[0], secret_patch)
    new_api = apply_patch_to_snapshot(values[1], api_patch)
    assert all(
        new_secret["data"][k] == v for k, v in values[0]["data"].items() if k != "config.json"
    )
    config = json.loads(base64.b64decode(new_secret["data"]["config.json"]))
    assert config["observation_archive"]["store_id"] == kwargs["store_id"]
    assert descriptor["desired_secret_data_sha256"] == digest(new_secret["data"])
    pod = new_api["spec"]["template"]["spec"]
    assert pod["containers"][-1] == values[1]["spec"]["template"]["spec"]["containers"][-1]
    replay, _, _ = prepare(new_secret, new_api, values[2], **kwargs)
    assert replay["api_state"] == replay["secret_state"] == "desired"
    assert replay["desired_api_spec_sha256"] == descriptor["desired_api_spec_sha256"]
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: prepare(*values, **kwargs), range(16)))
    assert all(item == (descriptor, secret_patch, api_patch) for item in results)
    assert digest(values) == before


def test_native_archive_mount_default_false_omission_is_the_same_desired_state(snapshots):
    values, kwargs = snapshots
    descriptor, secret_patch, api_patch = prepare(*values, **kwargs)
    secret = apply_patch_to_snapshot(values[0], secret_patch)
    api = apply_patch_to_snapshot(values[1], api_patch)
    product = next(
        c for c in api["spec"]["template"]["spec"]["containers"] if c["name"] == "product"
    )
    next(m for m in product["volumeMounts"] if m["name"] == "observation-archive").pop("readOnly")
    replay, _, _ = prepare(secret, api, values[2], **kwargs)
    assert replay["api_state"] == replay["secret_state"] == "desired"
    assert replay["desired_secret_data_sha256"] == descriptor["desired_secret_data_sha256"]


@pytest.mark.parametrize("option", [True, None, 0, "false", {"subPath": "other"}])
def test_only_boolean_false_omission_is_normalized_not_foreign_mount_options(snapshots, option):
    values, kwargs = snapshots
    _, secret_patch, api_patch = prepare(*values, **kwargs)
    secret = apply_patch_to_snapshot(values[0], secret_patch)
    api = apply_patch_to_snapshot(values[1], api_patch)
    product = next(
        c for c in api["spec"]["template"]["spec"]["containers"] if c["name"] == "product"
    )
    mount = next(m for m in product["volumeMounts"] if m["name"] == "observation-archive")
    if isinstance(option, dict):
        mount.update(option)
    else:
        mount["readOnly"] = option
    with pytest.raises(ValueError, match="ArchiveMountCollision"):
        prepare(secret, api, values[2], **kwargs)


@pytest.mark.parametrize(
    "fault",
    [
        "secret-replacement",
        "api-replacement",
        "pvc-replacement",
        "pvc-unbound",
        "pvc-class",
        "pvc-size",
        "pvc-clone",
        "pvc-store",
        "terminating",
        "replicas",
        "strategy",
        "owner",
        "config-store",
        "config-schema",
        "volume-collision",
        "sidecar-mount",
        "runtime-image",
        "runtime-command",
        "runtime-secret",
    ],
)
def test_drift_or_unsafe_storage_is_rejected_without_mutation(snapshots, fault):
    values, kwargs = snapshots
    if fault.endswith("-replacement"):
        index = {"secret": 0, "api": 1, "pvc": 2}[fault.split("-")[0]]
        values[index]["metadata"]["uid"] = str(uuid4())
    elif fault == "pvc-unbound":
        values[2]["status"]["phase"] = "Pending"
    elif fault == "pvc-class":
        values[2]["spec"]["storageClassName"] = "other"
    elif fault == "pvc-size":
        values[2]["spec"]["resources"]["requests"]["storage"] = "5Gi"
    elif fault == "pvc-clone":
        values[2]["spec"]["dataSource"] = {"kind": "VolumeSnapshot", "name": "foreign"}
    elif fault == "pvc-store":
        values[2]["metadata"]["annotations"]["gpu-platform.dev/archive-store-id"] = str(uuid4())
    elif fault == "terminating":
        values[1]["metadata"]["deletionTimestamp"] = "2026-10-02T03:00:00Z"
    elif fault == "replicas":
        values[1]["spec"]["replicas"] = 2
    elif fault == "strategy":
        values[1]["spec"]["strategy"] = {"type": "RollingUpdate"}
    elif fault == "owner":
        values[1]["spec"]["template"]["spec"]["securityContext"]["runAsUser"] = 0
    elif fault.startswith("config-"):
        config = json.loads(base64.b64decode(values[0]["data"]["config.json"]))
        if fault == "config-store":
            config["observation_archive"] = {"root": "/other", "store_id": str(uuid4())}
        else:
            config["schema_version"] = 61
        values[0]["data"]["config.json"] = base64.b64encode(canonical(config)).decode()
    elif fault == "volume-collision":
        values[1]["spec"]["template"]["spec"]["volumes"].append(
            {"name": "observation-archive", "emptyDir": {}}
        )
    elif fault == "sidecar-mount":
        values[1]["spec"]["template"]["spec"]["containers"][-1]["volumeMounts"].append(
            {"name": "runtime", "mountPath": ARCHIVE_MOUNT}
        )
    elif fault == "runtime-image":
        values[1]["spec"]["template"]["spec"]["containers"][0]["image"] = "foreign-image"
    elif fault == "runtime-command":
        values[1]["spec"]["template"]["spec"]["containers"][0]["command"] = ["other"]
    elif fault == "runtime-secret":
        next(
            v
            for v in values[1]["spec"]["template"]["spec"]["volumes"]
            if v["name"] == "private-inputs"
        )["secret"]["secretName"] = "foreign-secret"
    before = digest(values)
    with pytest.raises(ValueError):
        prepare(*values, **kwargs)
    assert digest(values) == before


@pytest.mark.parametrize("target", ["secret", "api"])
@pytest.mark.parametrize("fault", ["uid", "rv", "concurrent-body"])
def test_generated_request_cas_rejects_replacement_or_concurrent_update(snapshots, target, fault):
    values, kwargs = snapshots
    _, secret_patch, api_patch = prepare(*values, **kwargs)
    item = values[0 if target == "secret" else 1]
    patch = secret_patch if target == "secret" else api_patch
    if fault == "uid":
        item["metadata"]["uid"] = str(uuid4())
    elif fault == "rv":
        item["metadata"]["resourceVersion"] = "124"
    elif target == "secret":
        item["data"]["foreign.key"] = "changed"
    else:
        item["spec"]["replicas"] = 0
    before = digest(item)
    with pytest.raises(ValueError, match="CASConflict"):
        apply_patch_to_snapshot(item, patch)
    assert digest(item) == before


def test_real_prepare_cli_writes_private_cas_files_and_only_redacted_stdout(snapshots, tmp_path):
    values, kwargs = snapshots
    paths = []
    for name, value in zip(("secret", "deployment", "pvc"), values, strict=True):
        path = tmp_path / (name + ".json")
        path.write_bytes(canonical(value))
        path.chmod(0o600)
        paths.append(path)
    tmp_path.chmod(0o700)
    output = tmp_path / "install-plan"
    cmd = [
        str(Path.cwd() / ".venv/bin/python"),
        "scripts/prepare_release_pilot_archive.py",
        "install",
        "--namespace",
        kwargs["namespace"],
        "--store-id",
        kwargs["store_id"],
        "--secret-uid",
        kwargs["secret_uid"],
        "--api-uid",
        kwargs["api_uid"],
        "--pvc-uid",
        kwargs["pvc_uid"],
        "--expected-image",
        kwargs["expected_image"],
        "--output-directory",
        str(output),
    ]
    for name, path in zip(("secret-file", "deployment-file", "pvc-file"), paths, strict=True):
        cmd.extend(["--" + name, str(path)])
    result = subprocess.run(cmd, capture_output=True, check=True, timeout=20)
    descriptor = json.loads(result.stdout)
    assert descriptor["cluster_mutation_performed"] is False
    assert "data" not in descriptor
    assert all(value.encode() not in result.stdout for value in values[0]["data"].values())
    assert sorted(p.name for p in output.iterdir()) == [
        "api-patch.json",
        "plan.json",
        "secret-patch.json",
    ]
    assert all(p.stat().st_mode & 0o777 == 0o600 for p in output.iterdir())
    secret = apply_patch_to_snapshot(
        values[0], json.loads((output / "secret-patch.json").read_bytes())
    )
    assert digest(secret["data"]) == descriptor["desired_secret_data_sha256"]
    before = {p.name: p.read_bytes() for p in output.iterdir()}
    again = subprocess.run(cmd, capture_output=True, timeout=20)
    assert again.returncode != 0
    assert {p.name: p.read_bytes() for p in output.iterdir()} == before
