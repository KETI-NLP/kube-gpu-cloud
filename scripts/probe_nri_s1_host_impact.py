"""Pin the current pilot NRI socket and journal-root impact without changing either.

The only host commands are three exact ``stat`` calls through the already-running,
pinned NVIDIA toolkit helper and its read-only ``/host`` mount.  This receipt is a
precondition record, never permission to create a source directory or lease a socket.
"""

import argparse
import json
import os
import re
import stat
import subprocess
import sys
import urllib.parse
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_evidence import canonical, digest  # noqa: E402
from gpu_platform_evidence.observation import check  # noqa: E402

from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.probe_nri_s1_pilot_target import (  # noqa: E402
    _config_match,
    _private_regular,
    _target,
    probe,
)
from scripts.render_nri_s1_secure_import import load_target  # noqa: E402
from scripts.verify_nri_s1_node_import import (  # noqa: E402
    HELPER_CONTAINER,
    HELPER_IMAGE_ID,
    HELPER_LABEL,
    HELPER_NAMESPACE,
    _access,
    _base,
    _get,
    _helper_evidence,
    _select_helper,
    _text_command,
    _uuid,
)

CONTRACT = "gpu-platform-nri-s1-host-impact/v1"
SOCKET_PATH = "/run/nri/nri.sock"
SOCKET_PARENT = "/run/nri"
JOURNAL_ROOT = "/var/lib/gpu-platform/boundary-observer"
SOURCE_UID = 10001
HOST_STAT = "/usr/bin/stat"
STAT_FORMAT = "%d\\t%i\\t%u\\t%g\\t%a\\t%Z\\t%F\\n"
HEX_SHA256 = re.compile(r"[a-f0-9]{64}\Z")


def _output_path(path):
    path = Path(path)
    try:
        parent = os.lstat(path.parent)
    except OSError as error:
        raise ValueError("S1HostImpactReceiptPathInvalid") from error
    check(
        path.is_absolute()
        and ".." not in path.parts
        and stat.S_ISDIR(parent.st_mode)
        and parent.st_uid == os.geteuid()
        and stat.S_IMODE(parent.st_mode) == 0o700,
        "S1HostImpactReceiptPathInvalid",
    )
    return path


def _write_new(path, value):
    path = _output_path(path)
    raw = canonical(value) + b"\n"
    try:
        descriptor = os.open(
            path,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
            0o600,
        )
    except OSError as error:
        raise ValueError("S1HostImpactReceiptWriteFailed") from error
    try:
        offset = 0
        while offset < len(raw):
            written = os.write(descriptor, raw[offset:])
            check(written > 0, "S1HostImpactReceiptWriteFailed")
            offset += written
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    parent = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)


def _host_exec(descriptor, target, runner, helper, command):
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
            *command,
        ],
        runner,
        descriptor,
        maximum=4096,
    )


def _parse_stat(raw, *, path, expected_type):
    fields = raw.rstrip("\n").split("\t")
    check(
        raw.endswith("\n") and raw.count("\n") == 1 and len(fields) == 7,
        "S1HostImpactStatInvalid",
    )
    try:
        device, inode, uid, gid = (int(value, 10) for value in fields[:4])
        mode = int(fields[4], 8)
        ctime_seconds = int(fields[5], 10)
    except ValueError as error:
        raise ValueError("S1HostImpactStatInvalid") from error
    check(
        all(value >= 0 for value in (device, inode, uid, gid, ctime_seconds))
        and 0 <= mode <= 0o7777
        and fields[6] == expected_type,
        "S1HostImpactStatInvalid",
    )
    return {
        "path": path,
        "device": device,
        "inode": inode,
        "uid": uid,
        "gid": gid,
        "mode": mode,
        "ctime_seconds": ctime_seconds,
        "type": expected_type,
    }


def _stat_host_path(descriptor, target, runner, helper, *, path, expected_type):
    raw = _host_exec(
        descriptor,
        target,
        runner,
        helper,
        [HOST_STAT, "--printf", STAT_FORMAT, "--", path],
    )
    current = _get(
        descriptor,
        target,
        runner,
        "/api/v1/namespaces/" + helper["namespace"] + "/pods/" + helper["name"],
    )
    _helper_evidence(current, target, expected_uid=helper["uid"])
    return _parse_stat(raw, path=path, expected_type=expected_type)


def _validate_snapshot(value, *, path, expected_type):
    check(
        type(value) is dict
        and set(value) == {"path", "device", "inode", "uid", "gid", "mode", "ctime_seconds", "type"}
        and value.get("path") == path
        and value.get("type") == expected_type
        and all(
            type(value.get(key)) is int and value[key] >= 0
            for key in ("device", "inode", "uid", "gid", "mode", "ctime_seconds")
        )
        and value["mode"] <= 0o7777,
        "S1HostImpactReceiptInvalid",
    )
    return value


def verify_host_impact_receipt(path, *, target_file=None, host_inputs_sha=None):
    path = Path(path)
    check(path.is_absolute() and ".." not in path.parts, "S1HostImpactReceiptInvalid")
    try:
        receipt = json.loads(read_private(path, maximum=1048576 if host_inputs_sha else 65536))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError("S1HostImpactReceiptInvalid") from error
    target = load_target(target_file) if target_file is not None else None
    if host_inputs_sha is None:
        return verify_host_record(receipt, target)

    return host_record_for_target(receipt, target, host_inputs_sha)


def host_record_for_target(receipt, target, host_inputs_sha):
    """Select the original management observation for the exact native target."""
    check(target is not None and digest(receipt) == host_inputs_sha, "S1HostInputBundleMismatch")
    if receipt.get("profile") == "gpu-platform-nvidia-host-inputs/v1":
        observed = receipt.get("observer_inputs")
        check(
            type(observed) is dict
            and observed.get("request") == receipt["request"]
            and observed.get("request_uid") == receipt["request_uid"]
            and observed.get("profile") == "gpu-platform-runtime-host-inputs/v1",
            "S1HostInputBundleMismatch",
        )
        receipt = observed
    check(
        receipt.get("profile") == "gpu-platform-runtime-host-inputs/v1", "S1HostInputBundleMismatch"
    )
    node = receipt["nodes"].get(target["node_uid"])
    check(node is not None and node["native"] == target, "S1HostInputTargetMismatch")
    management = node["management"]
    check(
        management.keys() == target.keys()
        and all(management[k] == target[k] for k in target if k not in {"server", "ca_sha256"}),
        "S1HostInputTargetMismatch",
    )
    return verify_host_record(node["receipt"], management)


def verify_host_record(receipt, target=None):
    expected = {
        "contract",
        "target_digest",
        "cluster_uid",
        "system_namespace_uid",
        "trial_namespace_uid",
        "node_uid",
        "boot_id",
        "expected_subject",
        "helper",
        "socket",
        "socket_parent",
        "journal_root",
        "planned_source_directory",
        "planned_socket_lease",
        "required_host_capabilities",
        "target_current_before_and_after",
        "current_subject_and_exec_access_verified",
        "read_only_privileged_helper_exec_performed",
        "host_mutation_performed",
        "socket_connect_performed",
        "source_material_created",
        "socket_lease_authorized",
        "allocation_or_fence_authority",
        "physical_or_gpu_release_verified",
        "accounting_or_credit_authority",
    }
    check(type(receipt) is dict and set(receipt) == expected, "S1HostImpactReceiptInvalid")
    socket = _validate_snapshot(receipt.get("socket"), path=SOCKET_PATH, expected_type="socket")
    parent = _validate_snapshot(
        receipt.get("socket_parent"), path=SOCKET_PARENT, expected_type="directory"
    )
    journal = _validate_snapshot(
        receipt.get("journal_root"), path=JOURNAL_ROOT, expected_type="directory"
    )
    planned_source = receipt.get("planned_source_directory")
    planned_lease = receipt.get("planned_socket_lease")
    helper = receipt.get("helper")
    for field in (
        "cluster_uid",
        "system_namespace_uid",
        "trial_namespace_uid",
        "node_uid",
        "boot_id",
    ):
        _uuid(receipt.get(field), "S1HostImpactReceiptInvalid")
    if type(helper) is dict:
        _uuid(helper.get("uid"), "S1HostImpactReceiptInvalid")
    check(
        receipt.get("contract") == CONTRACT
        and type(receipt.get("target_digest")) is str
        and HEX_SHA256.fullmatch(receipt["target_digest"])
        and all(
            type(receipt.get(key)) is str and bool(receipt[key])
            for key in (
                "cluster_uid",
                "system_namespace_uid",
                "trial_namespace_uid",
                "node_uid",
                "boot_id",
            )
        )
        and type(receipt.get("expected_subject")) is str
        and 0 < len(receipt["expected_subject"]) <= 256
        and receipt["expected_subject"].strip() == receipt["expected_subject"]
        and type(helper) is dict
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
        and bool(helper["name"])
        and type(helper.get("uid")) is str
        and bool(helper["uid"])
        and helper.get("container") == HELPER_CONTAINER
        and helper.get("image_id") == HELPER_IMAGE_ID
        and type(helper.get("node")) is str
        and bool(helper["node"])
        and helper.get("host_root_read_only") is True
        and socket["uid"] == 0
        and socket["gid"] == 0
        and socket["mode"] == 0o755
        and parent["uid"] == 0
        and parent["gid"] == 0
        and parent["mode"] == 0o700
        and journal["uid"] == 0
        and journal["gid"] == 0
        and journal["mode"] == 0o755
        and planned_source
        == {"parent": JOURNAL_ROOT, "uid": SOURCE_UID, "gid": SOURCE_UID, "mode": 0o700}
        and planned_lease
        == {
            "path": SOCKET_PATH,
            "device": socket["device"],
            "inode": socket["inode"],
            "original_uid": 0,
            "original_gid": 0,
            "original_mode": 0o755,
            "leased_uid": 0,
            "leased_gid": SOURCE_UID,
            "leased_mode": 0o770,
            "same_inode_restore_required": True,
        }
        and receipt.get("required_host_capabilities") == ["CHOWN", "DAC_OVERRIDE", "FOWNER"]
        and all(
            receipt.get(key) is True
            for key in (
                "target_current_before_and_after",
                "current_subject_and_exec_access_verified",
                "read_only_privileged_helper_exec_performed",
            )
        )
        and all(
            receipt.get(key) is False
            for key in (
                "host_mutation_performed",
                "socket_connect_performed",
                "source_material_created",
                "socket_lease_authorized",
                "allocation_or_fence_authority",
                "physical_or_gpu_release_verified",
                "accounting_or_credit_authority",
            )
        ),
        "S1HostImpactReceiptInvalid",
    )
    if target is not None:
        check(
            receipt["target_digest"] == digest(target)
            and receipt["cluster_uid"] == target["cluster_uid"]
            and receipt["system_namespace_uid"] == target["system_namespace_uid"]
            and receipt["trial_namespace_uid"] == target["trial_namespace_uid"]
            and receipt["node_uid"] == target["node_uid"]
            and receipt["boot_id"] == target["boot_id"]
            and helper["node"] == target["node"],
            "S1HostImpactReceiptTargetMismatch",
        )
    return {**receipt, "receipt_sha256": digest(receipt)}


def probe_host_impact(*, kubeconfig, target_file, expected_subject, output, runner=subprocess.run):
    output = _output_path(output)
    try:
        os.lstat(output)
    except FileNotFoundError:
        pass
    else:
        raise ValueError("S1HostImpactReceiptExists")
    check(
        type(expected_subject) is str
        and 0 < len(expected_subject) <= 256
        and expected_subject.strip() == expected_subject,
        "S1HostImpactSubjectInvalid",
    )
    target = load_target(target_file)
    check(_target(target_file) == target, "S1HostImpactTargetChanged")
    before = probe(kubeconfig, target_file, runner=runner)
    descriptor = _private_regular(kubeconfig)
    try:
        config = json.loads(
            _text_command(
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
        )
        _config_match(config, target)
        _access(
            descriptor,
            target,
            runner,
            verb="create",
            resource="pods/exec",
            namespace=HELPER_NAMESPACE,
            expected_subject=expected_subject,
        )
        query = (
            "/api/v1/namespaces/"
            + HELPER_NAMESPACE
            + "/pods?labelSelector="
            + urllib.parse.quote(HELPER_LABEL, safe="")
            + "&fieldSelector="
            + urllib.parse.quote("spec.nodeName=" + target["node"], safe="")
        )
        helper = _select_helper(_get(descriptor, target, runner, query), target)
        socket = _stat_host_path(
            descriptor,
            target,
            runner,
            helper,
            path=SOCKET_PATH,
            expected_type="socket",
        )
        socket_parent = _stat_host_path(
            descriptor,
            target,
            runner,
            helper,
            path=SOCKET_PARENT,
            expected_type="directory",
        )
        journal_root = _stat_host_path(
            descriptor,
            target,
            runner,
            helper,
            path=JOURNAL_ROOT,
            expected_type="directory",
        )
    finally:
        os.close(descriptor)
    check(
        socket["uid"] == 0
        and socket["gid"] == 0
        and socket["mode"] == 0o755
        and socket_parent["uid"] == 0
        and socket_parent["gid"] == 0
        and socket_parent["mode"] == 0o700
        and journal_root["uid"] == 0
        and journal_root["gid"] == 0
        and journal_root["mode"] == 0o755,
        "S1HostImpactCurrentPolicyMismatch",
    )
    after = probe(kubeconfig, target_file, runner=runner)
    check(
        before == after and _target(target_file) == target,
        "S1HostImpactTargetChanged",
    )
    receipt = {
        "contract": CONTRACT,
        "target_digest": digest(target),
        "cluster_uid": target["cluster_uid"],
        "system_namespace_uid": target["system_namespace_uid"],
        "trial_namespace_uid": target["trial_namespace_uid"],
        "node_uid": target["node_uid"],
        "boot_id": target["boot_id"],
        "expected_subject": expected_subject,
        "helper": helper,
        "socket": socket,
        "socket_parent": socket_parent,
        "journal_root": journal_root,
        "planned_source_directory": {
            "parent": JOURNAL_ROOT,
            "uid": SOURCE_UID,
            "gid": SOURCE_UID,
            "mode": 0o700,
        },
        "planned_socket_lease": {
            "path": SOCKET_PATH,
            "device": socket["device"],
            "inode": socket["inode"],
            "original_uid": 0,
            "original_gid": 0,
            "original_mode": 0o755,
            "leased_uid": 0,
            "leased_gid": SOURCE_UID,
            "leased_mode": 0o770,
            "same_inode_restore_required": True,
        },
        "required_host_capabilities": ["CHOWN", "DAC_OVERRIDE", "FOWNER"],
        "target_current_before_and_after": True,
        "current_subject_and_exec_access_verified": True,
        "read_only_privileged_helper_exec_performed": True,
        "host_mutation_performed": False,
        "socket_connect_performed": False,
        "source_material_created": False,
        "socket_lease_authorized": False,
        "allocation_or_fence_authority": False,
        "physical_or_gpu_release_verified": False,
        "accounting_or_credit_authority": False,
    }
    _write_new(output, receipt)
    return verify_host_impact_receipt(output, target_file=target_file)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kubeconfig")
    parser.add_argument("--target")
    parser.add_argument("--expected-subject")
    parser.add_argument("--output", required=True)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)
    if args.verify:
        if args.kubeconfig or args.expected_subject:
            parser.error("--verify accepts only --output and optional --target")
        result = verify_host_impact_receipt(args.output, target_file=args.target)
    else:
        if not args.kubeconfig or not args.target or not args.expected_subject:
            parser.error("probe requires --kubeconfig, --target and --expected-subject")
        result = probe_host_impact(
            kubeconfig=args.kubeconfig,
            target_file=args.target,
            expected_subject=args.expected_subject,
            output=args.output,
        )
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
