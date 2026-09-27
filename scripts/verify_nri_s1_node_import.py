"""Verify one current secure import without granting GPU or accounting authority."""

import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import urllib.parse
from pathlib import Path
from uuid import UUID

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_evidence import canonical, digest  # noqa: E402
from gpu_platform_evidence.observation import check  # noqa: E402

from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.nri_s1_secure_import_lifecycle import (  # noqa: E402
    SecureImportLifecycleJournal,
)
from scripts.probe_nri_s1_pilot_target import (  # noqa: E402
    _config_match,
    _json_command,
    _private_regular,
    _target,
    probe,
)
from scripts.render_nri_s1_secure_import import (  # noqa: E402
    HELPER_IMAGE,
    IMAGE_REF,
    load_target,
    verify_directory,
)
from scripts.serve_exact_artifact import verify_transfer_receipt  # noqa: E402

CONTRACT = "gpu-platform-nri-s1-node-import-verification/v1"
PLAN_FILES = ("01-ca.json", "02-secret.json", "03-network-policy.json", "04-pod.json")
HELPER_NAMESPACE = "gpu-operator"
HELPER_LABEL = "app=nvidia-container-toolkit-daemonset"
HELPER_CONTAINER = "nvidia-container-toolkit-ctr"
HELPER_IMAGE_ID = (
    "nvcr.io/nvidia/k8s/container-toolkit@"
    "sha256:c927adbc9b7755c5cb90022fdcc5c1295f5fe5fe1f38200a2dc65e85632b029c"
)
HELPER_IMAGE_TAG = "nvcr.io/nvidia/k8s/container-toolkit:v1.19.1"
CTR = "/var/lib/rancher/rke2/bin/ctr"
SOCKET = "/run/k3s/containerd/containerd.sock"
SHA256 = re.compile(r"sha256:[a-f0-9]{64}\Z")
HEX_SHA256 = re.compile(r"[a-f0-9]{64}\Z")
MEDIA_TYPES = {
    "application/vnd.docker.distribution.manifest.list.v2+json",
    "application/vnd.docker.distribution.manifest.v2+json",
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.oci.image.manifest.v1+json",
}
MAX_TEXT = 256 * 1024


def _uuid(value, code):
    check(type(value) is str, code)
    try:
        parsed = UUID(value)
    except ValueError as error:
        raise ValueError(code) from error
    check(str(parsed) == value, code)
    return value


def _text_command(args, runner, descriptor, *, maximum=MAX_TEXT):
    try:
        result = runner(
            args,
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
            pass_fds=(descriptor,),
        )
    except (OSError, subprocess.TimeoutExpired):
        raise ValueError("NodeImportReadOnlyCommandFailed") from None
    check(
        result.returncode == 0
        and type(result.stdout) is str
        and len(result.stdout.encode("utf-8")) <= maximum,
        "NodeImportReadOnlyCommandFailed",
    )
    return result.stdout


def _base(descriptor, target):
    return [
        "kubectl",
        "--kubeconfig",
        f"/proc/self/fd/{descriptor}",
        "--context",
        target["context"],
        "--request-timeout=10s",
    ]


def _subject(descriptor, target, runner):
    response = _json_command(
        [*_base(descriptor, target), "auth", "whoami", "-o", "json"],
        runner,
        descriptor,
    )
    username = response.get("status", {}).get("userInfo", {}).get("username")
    check(
        response.get("apiVersion") == "authentication.k8s.io/v1"
        and response.get("kind") == "SelfSubjectReview"
        and type(username) is str
        and 0 < len(username) <= 256
        and username.strip() == username,
        "NodeImportSubjectInvalid",
    )
    return username


def _access(descriptor, target, runner, *, verb, resource, namespace, expected_subject):
    check(
        _subject(descriptor, target, runner) == expected_subject,
        "NodeImportSubjectChanged",
    )
    output = _text_command(
        [
            *_base(descriptor, target),
            "auth",
            "can-i",
            verb,
            resource,
            "--namespace",
            namespace,
        ],
        runner,
        descriptor,
        maximum=64,
    )
    check(output == "yes\n", "NodeImportAccessDenied")


def _get(descriptor, target, runner, path):
    return _json_command(
        [*_base(descriptor, target), "get", "--raw", path],
        runner,
        descriptor,
    )


def _contains_expected(actual, expected):
    if type(expected) is dict:
        return type(actual) is dict and all(
            key in actual and _contains_expected(actual[key], value)
            for key, value in expected.items()
        )
    if type(expected) is list:
        return (
            type(actual) is list
            and len(actual) == len(expected)
            and all(
                _contains_expected(left, right)
                for left, right in zip(actual, expected, strict=True)
            )
        )
    return actual == expected


def _pod_evidence(pod, expected, uid, target):
    metadata = pod.get("metadata", {})
    status = pod.get("status", {})
    statuses = status.get("containerStatuses", [])
    resource_version = metadata.get("resourceVersion")
    finished_at = (
        statuses[0].get("state", {}).get("terminated", {}).get("finishedAt") if statuses else None
    )
    check(
        pod.get("apiVersion") == "v1"
        and pod.get("kind") == "Pod"
        and metadata.get("name") == expected["metadata"]["name"]
        and metadata.get("namespace") == target["system_namespace"]
        and metadata.get("uid") == uid
        and metadata.get("deletionTimestamp") is None
        and _contains_expected(metadata.get("annotations"), expected["metadata"]["annotations"])
        and _contains_expected(metadata.get("labels"), expected["metadata"]["labels"])
        and pod.get("spec", {}).get("nodeName") == target["node"]
        and _contains_expected(pod.get("spec"), expected["spec"])
        and status.get("phase") == "Succeeded"
        and len(statuses) == 1
        and statuses[0].get("name") == "importer"
        and statuses[0].get("image") in {HELPER_IMAGE, HELPER_IMAGE_TAG}
        and statuses[0].get("imageID") == HELPER_IMAGE_ID
        and statuses[0].get("restartCount") == 0
        and statuses[0].get("state", {}).get("terminated", {}).get("exitCode") == 0
        and statuses[0].get("state", {}).get("terminated", {}).get("reason") == "Completed"
        and type(resource_version) is str
        and resource_version
        and type(finished_at) is str
        and finished_at,
        "NodeImportPodNotAccepted",
    )
    return {
        "uid": uid,
        "resource_version": resource_version,
        "finished_at": finished_at,
        "helper_image": expected["spec"]["containers"][0]["image"],
        "helper_image_id": HELPER_IMAGE_ID,
    }


def _helper_evidence(value, target, *, expected_uid=None, allow_missing_type_meta=False):
    metadata = value.get("metadata", {})
    spec = value.get("spec", {})
    status = value.get("status", {})
    containers = [row for row in spec.get("containers", []) if row.get("name") == HELPER_CONTAINER]
    current = [
        row for row in status.get("containerStatuses", []) if row.get("name") == HELPER_CONTAINER
    ]
    volumes = {row.get("name"): row for row in spec.get("volumes", [])}
    mounts = (
        {row.get("name"): row for row in containers[0].get("volumeMounts", [])}
        if containers
        else {}
    )
    check(
        type(allow_missing_type_meta) is bool
        and (
            (value.get("apiVersion") == "v1" and value.get("kind") == "Pod")
            or (
                allow_missing_type_meta
                and value.get("apiVersion") is None
                and value.get("kind") is None
            )
        )
        and metadata.get("namespace") == HELPER_NAMESPACE
        and metadata.get("labels", {}).get("app") == "nvidia-container-toolkit-daemonset"
        and metadata.get("deletionTimestamp") is None
        and spec.get("nodeName") == target["node"]
        and len(containers) == 1
        and containers[0].get("securityContext", {}).get("privileged") is True
        and mounts.get("host-root", {}).get("mountPath") == "/host"
        and mounts["host-root"].get("readOnly") is True
        and volumes.get("host-root", {}).get("hostPath", {}).get("path") == "/"
        and len(current) == 1
        and current[0].get("ready") is True
        and current[0].get("imageID") == HELPER_IMAGE_ID
        and (expected_uid is None or metadata.get("uid") == expected_uid),
        "NodeImportHelperChanged",
    )
    uid = _uuid(metadata.get("uid"), "NodeImportHelperChanged")
    name = metadata.get("name")
    check(type(name) is str and 0 < len(name) <= 253, "NodeImportHelperChanged")
    return {
        "namespace": HELPER_NAMESPACE,
        "name": name,
        "uid": uid,
        "container": HELPER_CONTAINER,
        "image_id": HELPER_IMAGE_ID,
        "node": target["node"],
        "host_root_read_only": True,
    }


def _select_helper(response, target):
    check(
        response.get("apiVersion") == "v1"
        and response.get("kind") == "PodList"
        and type(response.get("items")) is list,
        "NodeImportHelperChanged",
    )
    accepted = []
    for item in response["items"]:
        try:
            accepted.append(_helper_evidence(item, target, allow_missing_type_meta=True))
        except (KeyError, TypeError, ValueError):
            continue
    check(len(accepted) == 1, "NodeImportHelperChanged")
    return accepted[0]


def _parse_image_list(raw, image_ref):
    lines = [line for line in raw.splitlines() if line.strip()]
    check(
        len(lines) == 2 and lines[0].split()[:3] == ["REF", "TYPE", "DIGEST"],
        "NodeImportReferenceInvalid",
    )
    fields = lines[1].split()
    check(
        len(fields) >= 6
        and fields[0] == image_ref
        and fields[1] in MEDIA_TYPES
        and SHA256.fullmatch(fields[2]) is not None,
        "NodeImportReferenceInvalid",
    )
    return fields[1], fields[2]


def _exec(descriptor, target, runner, helper, command):
    return _text_command(
        [
            *_base(descriptor, target),
            "exec",
            "--namespace",
            helper["namespace"],
            helper["name"],
            "--container",
            helper["container"],
            "--",
            "chroot",
            "/host",
            CTR,
            "--address",
            SOCKET,
            "--namespace",
            "k8s.io",
            *command,
        ],
        runner,
        descriptor,
    )


def _output_path(path):
    path = Path(path)
    try:
        parent = os.lstat(path.parent)
    except OSError as error:
        raise ValueError("NodeImportReceiptPathInvalid") from error
    check(
        path.is_absolute()
        and ".." not in path.parts
        and stat.S_ISDIR(parent.st_mode)
        and parent.st_uid == os.geteuid()
        and stat.S_IMODE(parent.st_mode) == 0o700,
        "NodeImportReceiptPathInvalid",
    )
    return path


def _write_new(path, receipt):
    path = _output_path(path)
    raw = canonical(receipt) + b"\n"
    try:
        descriptor = os.open(
            path,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
            0o600,
        )
    except OSError as error:
        raise ValueError("NodeImportReceiptWriteFailed") from error
    try:
        offset = 0
        while offset < len(raw):
            written = os.write(descriptor, raw[offset:])
            check(written > 0, "NodeImportReceiptWriteFailed")
            offset += written
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    parent_descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(parent_descriptor)
    finally:
        os.close(parent_descriptor)


def verify_node_import_receipt(path, *, target_file=None):
    """Verify a durable node-import receipt for restart-safe downstream use."""
    path = Path(path)
    check(path.is_absolute() and ".." not in path.parts, "NodeImportReceiptInvalid")
    try:
        receipt = json.loads(read_private(path, maximum=65536))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError("NodeImportReceiptInvalid") from error
    expected = {
        "contract",
        "target_digest",
        "cluster_uid",
        "system_namespace_uid",
        "node_uid",
        "boot_id",
        "plan_sha256",
        "transfer_event_head",
        "lifecycle_event_head",
        "attempt_id",
        "expected_subject",
        "import_pod",
        "import_log_sha256",
        "image_ref",
        "imported_manifest_digest",
        "imported_media_type",
        "helper",
        "target_current_before_and_after",
        "current_subject_and_access_verified",
        "import_pod_terminal_success_verified",
        "node_reference_verified",
        "current_platform_content_ready_verified",
        "read_only_privileged_helper_exec_performed",
        "cluster_object_mutation_performed",
        "node_image_mutation_performed_by_verifier",
        "no_host_path_smoke_verified",
        "physical_or_gpu_release_verified",
        "accounting_or_credit_authority",
    }
    check(type(receipt) is dict and set(receipt) == expected, "NodeImportReceiptInvalid")
    for field in (
        "target_digest",
        "plan_sha256",
        "transfer_event_head",
        "lifecycle_event_head",
        "import_log_sha256",
    ):
        check(
            type(receipt.get(field)) is str and HEX_SHA256.fullmatch(receipt[field]),
            "NodeImportReceiptInvalid",
        )
    for field in ("cluster_uid", "system_namespace_uid", "node_uid", "boot_id", "attempt_id"):
        _uuid(receipt.get(field), "NodeImportReceiptInvalid")
    check(
        receipt.get("contract") == CONTRACT
        and type(receipt.get("expected_subject")) is str
        and 0 < len(receipt["expected_subject"]) <= 256
        and receipt["expected_subject"].strip() == receipt["expected_subject"]
        and type(receipt.get("image_ref")) is str
        and IMAGE_REF.fullmatch(receipt["image_ref"])
        and type(receipt.get("imported_manifest_digest")) is str
        and SHA256.fullmatch(receipt["imported_manifest_digest"])
        and receipt.get("imported_media_type") in MEDIA_TYPES,
        "NodeImportReceiptInvalid",
    )
    pod = receipt.get("import_pod")
    check(
        type(pod) is dict
        and set(pod)
        == {"uid", "resource_version", "finished_at", "helper_image", "helper_image_id"}
        and _uuid(pod.get("uid"), "NodeImportReceiptInvalid")
        and type(pod.get("resource_version")) is str
        and bool(pod["resource_version"])
        and type(pod.get("finished_at")) is str
        and bool(pod["finished_at"])
        and pod.get("helper_image") == HELPER_IMAGE
        and pod.get("helper_image_id") == HELPER_IMAGE_ID,
        "NodeImportReceiptInvalid",
    )
    helper = receipt.get("helper")
    check(
        type(helper) is dict
        and set(helper)
        == {
            "namespace",
            "name",
            "uid",
            "container",
            "image_id",
            "node",
            "host_root_read_only",
        }
        and helper.get("namespace") == HELPER_NAMESPACE
        and type(helper.get("name")) is str
        and 0 < len(helper["name"]) <= 253
        and _uuid(helper.get("uid"), "NodeImportReceiptInvalid")
        and helper.get("container") == HELPER_CONTAINER
        and helper.get("image_id") == HELPER_IMAGE_ID
        and type(helper.get("node")) is str
        and bool(helper["node"])
        and helper.get("host_root_read_only") is True,
        "NodeImportReceiptInvalid",
    )
    check(
        all(
            receipt.get(field) is True
            for field in (
                "target_current_before_and_after",
                "current_subject_and_access_verified",
                "import_pod_terminal_success_verified",
                "node_reference_verified",
                "current_platform_content_ready_verified",
                "read_only_privileged_helper_exec_performed",
            )
        )
        and all(
            receipt.get(field) is False
            for field in (
                "cluster_object_mutation_performed",
                "node_image_mutation_performed_by_verifier",
                "no_host_path_smoke_verified",
                "physical_or_gpu_release_verified",
                "accounting_or_credit_authority",
            )
        ),
        "NodeImportReceiptInvalid",
    )
    if target_file is not None:
        target = load_target(target_file)
        check(
            receipt["target_digest"] == digest(target)
            and receipt["cluster_uid"] == target["cluster_uid"]
            and receipt["system_namespace_uid"] == target["system_namespace_uid"]
            and receipt["node_uid"] == target["node_uid"]
            and receipt["boot_id"] == target["boot_id"]
            and helper["node"] == target["node"],
            "NodeImportReceiptTargetMismatch",
        )
    return {**receipt, "receipt_sha256": digest(receipt)}


def verify_node_import(
    *,
    kubeconfig,
    target_file,
    plan_directory,
    journal_directory,
    transfer_receipt_directory,
    attempt_id,
    expected_subject,
    output,
    runner=subprocess.run,
):
    """Require current import Pod plus independent node ref/content evidence."""
    output = _output_path(output)
    try:
        os.lstat(output)
    except FileNotFoundError:
        pass
    else:
        raise ValueError("NodeImportReceiptExists")

    before_target = _target(target_file)
    target = load_target(target_file)
    check(before_target == target, "NodeImportTargetChanged")

    plan_summary = verify_directory(plan_directory)
    plan = [
        json.loads(read_private(Path(plan_directory) / name, maximum=1024 * 1024))
        for name in PLAN_FILES
    ]
    plan_receipt = json.loads(read_private(Path(plan_directory) / "receipt.json", maximum=65536))
    annotations = plan[3]["metadata"]["annotations"]
    transfer = verify_transfer_receipt(transfer_receipt_directory)
    check(
        transfer["state"] == "AckCommitted"
        and transfer["receiver_ack_durable"] is True
        and transfer["artifact_sha256"] == annotations["gpu-platform.dev/artifact-sha256"]
        and transfer["certificate_sha256"] == annotations["gpu-platform.dev/certificate-sha256"]
        and plan_summary["plan_sha256"] == plan_receipt["plan_sha256"],
        "NodeImportTransferOrPlanInvalid",
    )

    journal = SecureImportLifecycleJournal(
        journal_directory,
        plan_directory,
        target,
        attempt_id,
        expected_subject,
        read_only=True,
    )
    try:
        lifecycle = journal.snapshot()
    finally:
        journal.close()
    check(
        lifecycle["plan_fully_created"] is True
        and lifecycle["unknown_create_outcome"] is False
        and lifecycle["unconfirmed_create_current"] is False
        and lifecycle["unknown_delete_outcome"] is False
        and lifecycle["ephemeral_objects_cleanup_complete"] is False
        and len(lifecycle["created"]) == 4
        and all(row["absent"] is False for row in lifecycle["created"]),
        "NodeImportLifecycleInvalid",
    )
    import_row = lifecycle["created"][3]
    check(
        import_row["kind"] == "Pod" and import_row["name"] == "nri-image-import-v0209",
        "NodeImportLifecycleInvalid",
    )

    first_identity = probe(kubeconfig, target_file, runner=runner)
    check(_target(target_file) == target, "NodeImportTargetChanged")

    descriptor = _private_regular(kubeconfig)
    try:
        config = _json_command(
            [
                "kubectl",
                "config",
                "view",
                "--raw",
                "--kubeconfig",
                f"/proc/self/fd/{descriptor}",
                "-o",
                "json",
            ],
            runner,
            descriptor,
        )
        _config_match(config, target)
        pod_path = (
            "/api/v1/namespaces/" + target["system_namespace"] + "/pods/nri-image-import-v0209"
        )
        pod = _get(descriptor, target, runner, pod_path)
        pod_evidence = _pod_evidence(pod, plan[3], import_row["uid"], target)

        _access(
            descriptor,
            target,
            runner,
            verb="get",
            resource="pods/log",
            namespace=target["system_namespace"],
            expected_subject=expected_subject,
        )
        logs = _text_command(
            [
                *_base(descriptor, target),
                "logs",
                "--namespace",
                target["system_namespace"],
                "nri-image-import-v0209",
                "--container",
                "importer",
                "--limit-bytes=65536",
            ],
            runner,
            descriptor,
            maximum=65536,
        )
        marker = (
            "GPU_PLATFORM_IMPORT_COMPLETE artifact="
            + annotations["gpu-platform.dev/artifact-sha256"]
            + " image="
            + annotations["gpu-platform.dev/image-ref"]
        )
        lines = [line for line in logs.splitlines() if line]
        check(lines and lines[-1] == marker and lines.count(marker) == 1, "NodeImportLogInvalid")

        query = (
            "/api/v1/namespaces/"
            + HELPER_NAMESPACE
            + "/pods?labelSelector="
            + urllib.parse.quote(HELPER_LABEL, safe="")
            + "&fieldSelector="
            + urllib.parse.quote("spec.nodeName=" + target["node"], safe="")
        )
        helper = _select_helper(_get(descriptor, target, runner, query), target)
        helper_path = "/api/v1/namespaces/" + helper["namespace"] + "/pods/" + helper["name"]
        image_ref = annotations["gpu-platform.dev/image-ref"]

        _access(
            descriptor,
            target,
            runner,
            verb="create",
            resource="pods/exec",
            namespace=helper["namespace"],
            expected_subject=expected_subject,
        )
        listed = _exec(
            descriptor,
            target,
            runner,
            helper,
            ["images", "list", "name==" + image_ref],
        )
        _helper_evidence(
            _get(descriptor, target, runner, helper_path), target, expected_uid=helper["uid"]
        )
        media_type, manifest_digest = _parse_image_list(listed, image_ref)

        _access(
            descriptor,
            target,
            runner,
            verb="create",
            resource="pods/exec",
            namespace=helper["namespace"],
            expected_subject=expected_subject,
        )
        ready = _exec(
            descriptor,
            target,
            runner,
            helper,
            ["images", "check", "--quiet", "name==" + image_ref],
        )
        _helper_evidence(
            _get(descriptor, target, runner, helper_path), target, expected_uid=helper["uid"]
        )
        check(ready == image_ref + "\n", "NodeImportContentIncomplete")
    finally:
        os.close(descriptor)

    second_identity = probe(kubeconfig, target_file, runner=runner)
    check(
        _target(target_file) == target and first_identity == second_identity,
        "NodeImportTargetChanged",
    )
    receipt = {
        "contract": CONTRACT,
        "target_digest": digest(target),
        "cluster_uid": target["cluster_uid"],
        "system_namespace_uid": target["system_namespace_uid"],
        "node_uid": target["node_uid"],
        "boot_id": target["boot_id"],
        "plan_sha256": plan_summary["plan_sha256"],
        "transfer_event_head": transfer["event_head"],
        "lifecycle_event_head": lifecycle["event_head"],
        "attempt_id": attempt_id,
        "expected_subject": expected_subject,
        "import_pod": pod_evidence,
        "import_log_sha256": hashlib.sha256(logs.encode()).hexdigest(),
        "image_ref": image_ref,
        "imported_manifest_digest": manifest_digest,
        "imported_media_type": media_type,
        "helper": helper,
        "target_current_before_and_after": True,
        "current_subject_and_access_verified": True,
        "import_pod_terminal_success_verified": True,
        "node_reference_verified": True,
        "current_platform_content_ready_verified": True,
        "read_only_privileged_helper_exec_performed": True,
        "cluster_object_mutation_performed": False,
        "node_image_mutation_performed_by_verifier": False,
        "no_host_path_smoke_verified": False,
        "physical_or_gpu_release_verified": False,
        "accounting_or_credit_authority": False,
    }
    _write_new(output, receipt)
    return verify_node_import_receipt(output, target_file=target_file)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kubeconfig", required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--plan-directory", required=True)
    parser.add_argument("--journal-directory", required=True)
    parser.add_argument("--transfer-receipt-directory", required=True)
    parser.add_argument("--attempt-id", required=True)
    parser.add_argument("--expected-subject", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    result = verify_node_import(
        kubeconfig=args.kubeconfig,
        target_file=args.target,
        plan_directory=args.plan_directory,
        journal_directory=args.journal_directory,
        transfer_receipt_directory=args.transfer_receipt_directory,
        attempt_id=args.attempt_id,
        expected_subject=args.expected_subject,
        output=args.output,
    )
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
