"""Render one node-import-bound, non-root Pod with no hostPath or GPU request."""

import argparse
import hashlib
import json
import os
import stat
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_evidence import canonical, digest  # noqa: E402
from gpu_platform_evidence.observation import check  # noqa: E402

from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.render_nri_s1_secure_import import (  # noqa: E402
    IMAGE_ID,
    IMAGE_REF,
    load_target,
)
from scripts.render_nri_s1_secure_import import (
    verify_directory as verify_import_plan,
)
from scripts.verify_nri_s1_node_import import (  # noqa: E402
    verify_node_import_receipt,
)

CONTRACT = "gpu-platform-nri-s1-no-hostpath-smoke/v1"
POD_NAME = "nri-image-smoke-v0215"
LABEL = "v0215-no-hostpath-smoke"
PLAN_FILE = "01-pod.json"
RECEIPT_FILE = "receipt.json"
SHA256 = IMAGE_ID
ANNOTATIONS = {
    "gpu-platform.dev/boot-id",
    "gpu-platform.dev/cluster-uid",
    "gpu-platform.dev/import-plan-sha256",
    "gpu-platform.dev/import-receipt-sha256",
    "gpu-platform.dev/image-config-id",
    "gpu-platform.dev/image-manifest-digest",
    "gpu-platform.dev/image-ref",
    "gpu-platform.dev/node-uid",
    "gpu-platform.dev/trial-namespace-uid",
}


def _private_directory(path, code):
    path = Path(path)
    try:
        info = os.lstat(path)
    except OSError as error:
        raise ValueError(code) from error
    check(
        path.is_absolute()
        and ".." not in path.parts
        and stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) == 0o700,
        code,
    )
    return path


def _load_import_binding(target, import_plan_directory, import_receipt_path):
    summary = verify_import_plan(import_plan_directory, require_current=False)
    import_pod = json.loads(
        read_private(Path(import_plan_directory) / "04-pod.json", maximum=1024 * 1024)
    )
    annotations = import_pod.get("metadata", {}).get("annotations", {})
    receipt = verify_node_import_receipt(import_receipt_path)
    image_ref = annotations.get("gpu-platform.dev/image-ref")
    image_id = annotations.get("gpu-platform.dev/image-id")
    manifest_digest = receipt.get("imported_manifest_digest")
    check(
        summary["plan_sha256"] == receipt["plan_sha256"]
        and receipt["target_digest"] == digest(target)
        and receipt["cluster_uid"] == target["cluster_uid"]
        and receipt["system_namespace_uid"] == target["system_namespace_uid"]
        and receipt["node_uid"] == target["node_uid"]
        and receipt["boot_id"] == target["boot_id"]
        and receipt["image_ref"] == image_ref
        and type(image_ref) is str
        and IMAGE_REF.fullmatch(image_ref)
        and type(image_id) is str
        and IMAGE_ID.fullmatch(image_id)
        and type(manifest_digest) is str
        and SHA256.fullmatch(manifest_digest),
        "NoHostPathSmokeImportBindingInvalid",
    )
    return {
        "import_plan_sha256": summary["plan_sha256"],
        "import_receipt_sha256": receipt["receipt_sha256"],
        "image_ref": image_ref,
        "image_id": image_id,
        "manifest_digest": manifest_digest,
    }


def marker(binding):
    return (
        "GPU_PLATFORM_NO_HOSTPATH_SMOKE_COMPLETE image="
        + binding["image_ref"]
        + " config="
        + binding["image_id"]
    )


def _script(binding):
    output = marker(binding)
    return (
        "import gpu_platform_agent.nri_canary as canary\n"
        "assert canary.__name__ == 'gpu_platform_agent.nri_canary'\n"
        f"print({output!r}, flush=True)\n"
    )


def _pod(target, binding):
    annotations = {
        "gpu-platform.dev/boot-id": target["boot_id"],
        "gpu-platform.dev/cluster-uid": target["cluster_uid"],
        "gpu-platform.dev/import-plan-sha256": binding["import_plan_sha256"],
        "gpu-platform.dev/import-receipt-sha256": binding["import_receipt_sha256"],
        "gpu-platform.dev/image-config-id": binding["image_id"],
        "gpu-platform.dev/image-manifest-digest": binding["manifest_digest"],
        "gpu-platform.dev/image-ref": binding["image_ref"],
        "gpu-platform.dev/node-uid": target["node_uid"],
        "gpu-platform.dev/trial-namespace-uid": target["trial_namespace_uid"],
    }
    return {
        "apiVersion": "v1",
        "kind": "Pod",
        "metadata": {
            "name": POD_NAME,
            "namespace": target["trial_namespace"],
            "labels": {"gpu-platform.dev/pilot": LABEL},
            "annotations": annotations,
        },
        "spec": {
            "automountServiceAccountToken": False,
            "enableServiceLinks": False,
            "hostNetwork": False,
            "hostPID": False,
            "hostIPC": False,
            "nodeName": target["node"],
            "restartPolicy": "Never",
            "activeDeadlineSeconds": 60,
            "terminationGracePeriodSeconds": 1,
            "securityContext": {
                "runAsNonRoot": True,
                "runAsUser": 10001,
                "runAsGroup": 10001,
                "fsGroup": 10001,
                "seccompProfile": {"type": "RuntimeDefault"},
            },
            "containers": [
                {
                    "name": "smoke",
                    "image": binding["image_ref"],
                    "imagePullPolicy": "Never",
                    "command": ["/usr/local/bin/python"],
                    "args": ["-I", "-c", _script(binding)],
                    "env": [
                        {"name": "PYTHONDONTWRITEBYTECODE", "value": "1"},
                        {"name": "PYTHONHASHSEED", "value": "0"},
                    ],
                    "securityContext": {
                        "runAsNonRoot": True,
                        "runAsUser": 10001,
                        "runAsGroup": 10001,
                        "allowPrivilegeEscalation": False,
                        "readOnlyRootFilesystem": True,
                        "privileged": False,
                        "capabilities": {"drop": ["ALL"]},
                    },
                    "resources": {
                        "requests": {"cpu": "25m", "memory": "32Mi"},
                        "limits": {"cpu": "250m", "memory": "128Mi"},
                    },
                }
            ],
        },
    }


def validate_plan(pod, *, target, binding):
    expected = _pod(target, binding)
    check(pod == expected, "NoHostPathSmokePlanInvalid")
    metadata = pod["metadata"]
    spec = pod["spec"]
    container = spec["containers"][0]
    raw = canonical(pod)
    check(
        set(metadata["annotations"]) == ANNOTATIONS
        and "volumes" not in spec
        and "volumeMounts" not in container
        and b"hostPath" not in raw
        and b"nvidia.com/gpu" not in raw
        and container["securityContext"]["privileged"] is False
        and container["securityContext"]["allowPrivilegeEscalation"] is False
        and container["securityContext"]["readOnlyRootFilesystem"] is True
        and container["securityContext"]["runAsNonRoot"] is True
        and spec["automountServiceAccountToken"] is False,
        "NoHostPathSmokePlanInvalid",
    )
    return True


def render_plan(*, target, import_plan_directory, import_receipt_path):
    binding = _load_import_binding(target, import_plan_directory, import_receipt_path)
    pod = _pod(target, binding)
    validate_plan(pod, target=target, binding=binding)
    return pod, binding


def _write_file(path, raw):
    try:
        descriptor = os.open(
            path,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
            0o600,
        )
    except OSError as error:
        raise ValueError("NoHostPathSmokeOutputInvalid") from error
    try:
        offset = 0
        while offset < len(raw):
            written = os.write(descriptor, raw[offset:])
            check(written > 0, "NoHostPathSmokeOutputInvalid")
            offset += written
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def write_plan(directory, pod, *, target, binding):
    directory = Path(directory)
    check(directory.is_absolute() and ".." not in directory.parts, "NoHostPathSmokeOutputInvalid")
    try:
        os.mkdir(directory, 0o700)
    except OSError as error:
        raise ValueError("NoHostPathSmokeOutputInvalid") from error
    info = os.lstat(directory)
    check(
        stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) == 0o700,
        "NoHostPathSmokeOutputInvalid",
    )
    validate_plan(pod, target=target, binding=binding)
    pod_raw = canonical(pod) + b"\n"
    receipt = {
        "contract": CONTRACT,
        "target_digest": digest(target),
        "cluster_uid": target["cluster_uid"],
        "trial_namespace_uid": target["trial_namespace_uid"],
        "node_uid": target["node_uid"],
        "boot_id": target["boot_id"],
        "import_plan_sha256": binding["import_plan_sha256"],
        "import_receipt_sha256": binding["import_receipt_sha256"],
        "image_ref": binding["image_ref"],
        "image_id": binding["image_id"],
        "manifest_digest": binding["manifest_digest"],
        "object": {
            "file": PLAN_FILE,
            "kind": "Pod",
            "namespace": target["trial_namespace"],
            "name": POD_NAME,
            "bytes": len(pod_raw),
            "sha256": hashlib.sha256(pod_raw).hexdigest(),
        },
        "host_paths": 0,
        "gpu_requested": 0,
        "cluster_mutation_performed": False,
        "node_image_mutation_performed": False,
        "accounting_or_credit_authority": False,
    }
    _write_file(directory / PLAN_FILE, pod_raw)
    _write_file(directory / RECEIPT_FILE, canonical(receipt) + b"\n")
    parent = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)
    return {**receipt, "receipt_sha256": digest(receipt)}


def verify_directory(directory, *, target, import_plan_directory, import_receipt_path):
    directory = _private_directory(directory, "NoHostPathSmokeOutputInvalid")
    check(
        sorted(path.name for path in directory.iterdir()) == [PLAN_FILE, RECEIPT_FILE],
        "NoHostPathSmokeReceiptInvalid",
    )
    try:
        pod_raw = read_private(directory / PLAN_FILE, maximum=1024 * 1024)
        receipt_raw = read_private(directory / RECEIPT_FILE, maximum=65536)
        pod = json.loads(pod_raw)
        receipt = json.loads(receipt_raw)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError("NoHostPathSmokeReceiptInvalid") from error
    binding = _load_import_binding(target, import_plan_directory, import_receipt_path)
    validate_plan(pod, target=target, binding=binding)
    expected = {
        "contract": CONTRACT,
        "target_digest": digest(target),
        "cluster_uid": target["cluster_uid"],
        "trial_namespace_uid": target["trial_namespace_uid"],
        "node_uid": target["node_uid"],
        "boot_id": target["boot_id"],
        "import_plan_sha256": binding["import_plan_sha256"],
        "import_receipt_sha256": binding["import_receipt_sha256"],
        "image_ref": binding["image_ref"],
        "image_id": binding["image_id"],
        "manifest_digest": binding["manifest_digest"],
        "object": {
            "file": PLAN_FILE,
            "kind": "Pod",
            "namespace": target["trial_namespace"],
            "name": POD_NAME,
            "bytes": len(pod_raw),
            "sha256": hashlib.sha256(pod_raw).hexdigest(),
        },
        "host_paths": 0,
        "gpu_requested": 0,
        "cluster_mutation_performed": False,
        "node_image_mutation_performed": False,
        "accounting_or_credit_authority": False,
    }
    check(receipt == expected, "NoHostPathSmokeReceiptInvalid")
    return {**receipt, "receipt_sha256": digest(receipt), "pod": pod}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="action", required=True)
    for name in ("render", "verify"):
        selected = subparsers.add_parser(name)
        selected.add_argument("--target", required=True)
        selected.add_argument("--import-plan-directory", required=True)
        selected.add_argument("--import-receipt", required=True)
        selected.add_argument("--output-directory", required=True)
    args = parser.parse_args(argv)
    target = load_target(args.target)
    if args.action == "render":
        pod, binding = render_plan(
            target=target,
            import_plan_directory=args.import_plan_directory,
            import_receipt_path=args.import_receipt,
        )
        result = write_plan(args.output_directory, pod, target=target, binding=binding)
    else:
        result = verify_directory(
            args.output_directory,
            target=target,
            import_plan_directory=args.import_plan_directory,
            import_receipt_path=args.import_receipt,
        )
        result.pop("pod")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
