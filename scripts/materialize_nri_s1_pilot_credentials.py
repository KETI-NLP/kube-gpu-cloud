"""Materialize one current pinned pilot credential without printing its token."""

import argparse
import base64
import binascii
import hashlib
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gpu_platform_evidence import canonical, digest  # noqa: E402
from gpu_platform_evidence.observation import check  # noqa: E402

from scripts.exact_artifact_files import read_private  # noqa: E402
from scripts.probe_nri_s1_pilot_target import (  # noqa: E402
    _config_match,
    _json_command,
    _private_regular,
    _target,
    probe,
)

CONTRACT = "gpu-platform-nri-s1-pilot-credential/v1"
SUMMARY_CONTRACT = "gpu-platform-nri-s1-pilot-credential-summary/v1"
MAX_CA_BYTES = 1024 * 1024
MAX_TOKEN_BYTES = 16384
FILES = ("cluster-ca.pem", "token", "receipt.json")
RECEIPT_KEYS = {
    "contract",
    "target_digest",
    "cluster_uid",
    "system_namespace_uid",
    "trial_namespace_uid",
    "node_uid",
    "boot_id",
    "ca_sha256",
    "ca_bytes",
    "token_bytes",
    "token_sha256",
    "expected_subject",
    "identity_snapshot_digest",
    "two_round_target_identity_verified",
    "credential_subject_verified",
    "credential_expiry_verified",
    "cluster_mutation_performed",
}


def _new_directory(path):
    path = Path(path)
    check(path.is_absolute() and ".." not in path.parts, "PilotCredentialOutputInvalid")
    try:
        os.lstat(path)
    except FileNotFoundError:
        pass
    else:
        raise ValueError("PilotCredentialOutputExists")
    try:
        os.mkdir(path, 0o700)
    except OSError as error:
        raise ValueError("PilotCredentialOutputInvalid") from error
    info = os.lstat(path)
    check(
        stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) == 0o700,
        "PilotCredentialOutputInvalid",
    )
    parent = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)
    return path


def _write_new(path, raw):
    descriptor = os.open(
        path,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
        0o600,
    )
    try:
        offset = 0
        while offset < len(raw):
            written = os.write(descriptor, raw[offset:])
            check(written > 0, "PilotCredentialWriteFailed")
            offset += written
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _selected(config, target):
    contexts = [row for row in config["contexts"] if row.get("name") == target["context"]]
    selected = contexts[0]["context"]
    users = [row for row in config["users"] if row.get("name") == selected["user"]]
    clusters = [row for row in config["clusters"] if row.get("name") == selected["cluster"]]
    return users[0]["user"]["token"], clusters[0]["cluster"]["certificate-authority-data"]


def _subject(kubeconfig_fd, target, runner):
    response = _json_command(
        [
            "kubectl",
            "--kubeconfig",
            f"/proc/self/fd/{kubeconfig_fd}",
            "--context",
            target["context"],
            "--request-timeout=10s",
            "auth",
            "whoami",
            "-o",
            "json",
        ],
        runner,
        kubeconfig_fd,
    )
    username = response.get("status", {}).get("userInfo", {}).get("username")
    check(
        response.get("apiVersion") == "authentication.k8s.io/v1"
        and response.get("kind") == "SelfSubjectReview"
        and type(username) is str
        and 0 < len(username) <= 256
        and username.strip() == username
        and all(32 < ord(value) < 127 for value in username),
        "PilotCredentialSubjectInvalid",
    )
    return username


def materialize(kubeconfig, target_file, output_directory, *, runner=subprocess.run):
    """Pin live identity, then write CA/token/receipt to one new private directory."""
    output = Path(output_directory)
    check(output.is_absolute() and ".." not in output.parts, "PilotCredentialOutputInvalid")
    try:
        os.lstat(output)
    except FileNotFoundError:
        pass
    else:
        raise ValueError("PilotCredentialOutputExists")
    before = _target(target_file)
    identity = probe(kubeconfig, target_file, runner=runner)
    target = _target(target_file)
    check(before == target, "PilotCredentialTargetChanged")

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
        token_value, encoded_ca = _selected(config, target)
        try:
            ca = base64.b64decode(encoded_ca, validate=True)
            token = token_value.encode("utf-8")
        except (AttributeError, binascii.Error, UnicodeEncodeError, ValueError):
            raise ValueError("PilotCredentialMaterialInvalid") from None
        check(
            0 < len(ca) <= MAX_CA_BYTES
            and hashlib.sha256(ca).hexdigest() == target["ca_sha256"]
            and 0 < len(token) + 1 <= MAX_TOKEN_BYTES
            and not any(character.isspace() for character in token_value),
            "PilotCredentialMaterialInvalid",
        )
        expected_subject = _subject(descriptor, target, runner)
    finally:
        os.close(descriptor)

    output = _new_directory(output)
    _write_new(output / FILES[0], ca)
    _write_new(output / FILES[1], token + b"\n")
    receipt = {
        "contract": CONTRACT,
        "target_digest": digest(target),
        "cluster_uid": target["cluster_uid"],
        "system_namespace_uid": target["system_namespace_uid"],
        "trial_namespace_uid": target["trial_namespace_uid"],
        "node_uid": target["node_uid"],
        "boot_id": target["boot_id"],
        "ca_sha256": target["ca_sha256"],
        "ca_bytes": len(ca),
        "token_bytes": len(token) + 1,
        "token_sha256": hashlib.sha256(token + b"\n").hexdigest(),
        "expected_subject": expected_subject,
        "identity_snapshot_digest": digest(identity),
        "two_round_target_identity_verified": True,
        "credential_subject_verified": True,
        "credential_expiry_verified": False,
        "cluster_mutation_performed": False,
    }
    _write_new(output / FILES[2], canonical(receipt) + b"\n")
    parent = os.open(output, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        os.fsync(parent)
    finally:
        os.close(parent)
    return _summary(receipt)


def _summary(receipt):
    return {
        "contract": SUMMARY_CONTRACT,
        "cluster_uid": receipt["cluster_uid"],
        "node_uid": receipt["node_uid"],
        "boot_id": receipt["boot_id"],
        "ca_sha256": receipt["ca_sha256"],
        "expected_subject": receipt["expected_subject"],
        "receipt_sha256": digest(receipt),
        "two_round_target_identity_verified": receipt["two_round_target_identity_verified"],
        "credential_subject_verified": receipt["credential_subject_verified"],
        "credential_expiry_verified": False,
        "cluster_mutation_performed": False,
    }


def verify_directory(directory, target_file):
    directory = Path(directory)
    info = os.lstat(directory)
    check(
        directory.is_absolute()
        and ".." not in directory.parts
        and stat.S_ISDIR(info.st_mode)
        and info.st_uid == os.geteuid()
        and stat.S_IMODE(info.st_mode) == 0o700
        and sorted(row.name for row in directory.iterdir()) == sorted(FILES),
        "PilotCredentialDirectoryInvalid",
    )
    ca = read_private(directory / FILES[0], maximum=MAX_CA_BYTES)
    token = read_private(directory / FILES[1], maximum=MAX_TOKEN_BYTES)
    try:
        receipt = json.loads(read_private(directory / FILES[2], maximum=65536))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError("PilotCredentialReceiptInvalid") from error
    target = _target(target_file)
    check(
        type(receipt) is dict
        and set(receipt) == RECEIPT_KEYS
        and receipt.get("contract") == CONTRACT
        and receipt.get("target_digest") == digest(target)
        and receipt.get("cluster_uid") == target["cluster_uid"]
        and receipt.get("system_namespace_uid") == target["system_namespace_uid"]
        and receipt.get("trial_namespace_uid") == target["trial_namespace_uid"]
        and receipt.get("node_uid") == target["node_uid"]
        and receipt.get("boot_id") == target["boot_id"]
        and receipt.get("ca_sha256") == hashlib.sha256(ca).hexdigest()
        and receipt.get("ca_bytes") == len(ca)
        and receipt.get("token_bytes") == len(token)
        and receipt.get("token_sha256") == hashlib.sha256(token).hexdigest()
        and type(receipt.get("expected_subject")) is str
        and 0 < len(receipt["expected_subject"]) <= 256
        and receipt["expected_subject"].strip() == receipt["expected_subject"]
        and all(32 < ord(value) < 127 for value in receipt["expected_subject"])
        and type(receipt.get("identity_snapshot_digest")) is str
        and len(receipt["identity_snapshot_digest"]) == 64
        and all(value in "0123456789abcdef" for value in receipt["identity_snapshot_digest"])
        and receipt.get("two_round_target_identity_verified") is True
        and receipt.get("credential_subject_verified") is True
        and receipt.get("credential_expiry_verified") is False
        and receipt.get("cluster_mutation_performed") is False,
        "PilotCredentialReceiptInvalid",
    )
    return _summary(receipt)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--materialize", action="store_true")
    action.add_argument("--verify", action="store_true")
    parser.add_argument("--target", required=True)
    parser.add_argument("--kubeconfig")
    parser.add_argument("--directory", required=True)
    args = parser.parse_args(argv)
    if args.materialize:
        if not args.kubeconfig:
            parser.error("--materialize requires --kubeconfig")
        result = materialize(args.kubeconfig, args.target, args.directory)
    else:
        if args.kubeconfig:
            parser.error("--verify does not accept --kubeconfig")
        result = verify_directory(args.directory, args.target)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
