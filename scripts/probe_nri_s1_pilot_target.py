"""Exact GET-only identity check for an explicitly pinned, non-historical S1 pilot.

This is a read-only identity snapshot, never installation or allocation authority.
"""

import argparse
import base64
import binascii
import hashlib
import json
import os
import re
import stat
import subprocess
from uuid import UUID

CONTRACT = "gpu-platform-nri-s1-pilot-target/v1"
MAX_TARGET_BYTES = 16 * 1024
MAX_RESPONSE_BYTES = 4 * 1024 * 1024
FIELDS = {
    "contract",
    "context",
    "server",
    "ca_sha256",
    "cluster_uid",
    "namespace",
    "namespace_uid",
    "node",
    "node_uid",
    "boot_id",
}
DNS_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\Z")
SHA256 = re.compile(r"[0-9a-f]{64}\Z")


def _private_regular(path):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise ValueError("PilotInputUnavailable") from None
    info = os.fstat(fd)
    if (
        not stat.S_ISREG(info.st_mode)
        or info.st_uid != os.geteuid()
        or info.st_nlink != 1
        or info.st_mode & 0o077
    ):
        os.close(fd)
        raise ValueError("PilotInputNotPrivateRegular")
    return fd


def _target(path):
    fd = _private_regular(path)
    try:
        raw = os.read(fd, MAX_TARGET_BYTES + 1)
    finally:
        os.close(fd)
    if len(raw) > MAX_TARGET_BYTES:
        raise ValueError("PilotTargetTooLarge")

    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("PilotTargetInvalid")
            result[key] = value
        return result

    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    except (UnicodeDecodeError, ValueError):
        raise ValueError("PilotTargetInvalid") from None
    if not isinstance(value, dict) or set(value) != FIELDS or value["contract"] != CONTRACT:
        raise ValueError("PilotTargetInvalid")
    for key in FIELDS - {"contract"}:
        if not isinstance(value[key], str) or not value[key]:
            raise ValueError("PilotTargetInvalid")
    if (
        not value["server"].startswith("https://")
        or not SHA256.fullmatch(value["ca_sha256"])
        or not DNS_LABEL.fullmatch(value["namespace"])
        or not DNS_LABEL.fullmatch(value["node"])
        or len(value["context"]) > 256
        or value["context"].startswith("-")
        or any(ord(c) < 33 or ord(c) > 126 for c in value["context"])
        or len(value["boot_id"]) > 128
    ):
        raise ValueError("PilotTargetInvalid")
    for key in ("cluster_uid", "namespace_uid", "node_uid"):
        try:
            if str(UUID(value[key])) != value[key]:
                raise ValueError
        except (ValueError, AttributeError):
            raise ValueError("PilotTargetInvalid") from None
    return value


def _json_command(args, runner, descriptor):
    try:
        result = runner(
            args, capture_output=True, text=True, timeout=15, check=False, pass_fds=(descriptor,)
        )
    except (OSError, subprocess.TimeoutExpired):
        raise ValueError("PilotReadOnlyRequestFailed") from None
    if result.returncode or len(result.stdout.encode("utf-8")) > MAX_RESPONSE_BYTES:
        raise ValueError("PilotReadOnlyRequestFailed")
    try:
        value = json.loads(result.stdout)
    except (TypeError, ValueError):
        raise ValueError("PilotReadOnlyResponseInvalid") from None
    if not isinstance(value, dict):
        raise ValueError("PilotReadOnlyResponseInvalid")
    return value


def _config_match(config, target):
    contexts = [row for row in config.get("contexts", []) if row.get("name") == target["context"]]
    if len(contexts) != 1:
        raise ValueError("PilotContextMismatch")
    selected = contexts[0].get("context", {})
    cluster_name = selected.get("cluster")
    clusters = [row for row in config.get("clusters", []) if row.get("name") == cluster_name]
    if len(clusters) != 1:
        raise ValueError("PilotContextMismatch")
    users = [row for row in config.get("users", []) if row.get("name") == selected.get("user")]
    if len(users) != 1 or set(users[0].get("user", {})) != {"token"}:
        raise ValueError("PilotCredentialMethodDenied")
    if not isinstance(users[0]["user"]["token"], str) or not users[0]["user"]["token"]:
        raise ValueError("PilotCredentialMethodDenied")
    cluster = clusters[0].get("cluster", {})
    if cluster.get("server") != target["server"] or cluster.get("insecure-skip-tls-verify"):
        raise ValueError("PilotEndpointMismatch")
    encoded = cluster.get("certificate-authority-data")
    if not isinstance(encoded, str):
        raise ValueError("PilotCAMismatch")
    try:
        ca = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError):
        raise ValueError("PilotCAMismatch") from None
    if hashlib.sha256(ca).hexdigest() != target["ca_sha256"]:
        raise ValueError("PilotCAMismatch")


def probe(kubeconfig, target_file, *, runner=subprocess.run):
    """Compare pinned endpoint/CA, then exact namespace and Node GETs twice."""
    target = _target(target_file)
    fd = _private_regular(kubeconfig)
    try:
        # kubectl resolves this inherited descriptor, not a replaceable kubeconfig pathname.
        path = f"/proc/self/fd/{fd}"
        config = _json_command(
            ["kubectl", "config", "view", "--raw", "--kubeconfig", path, "-o", "json"],
            runner,
            fd,
        )
        _config_match(config, target)
        base = [
            "kubectl",
            "--kubeconfig",
            path,
            "--context",
            target["context"],
            "--request-timeout=10s",
            "get",
            "--raw",
        ]
        paths = (
            "/api/v1/namespaces/kube-system",
            "/api/v1/namespaces/" + target["namespace"],
            "/api/v1/nodes/" + target["node"],
        )

        def snapshot():
            cluster, namespace, node = (_json_command([*base, item], runner, fd) for item in paths)
            cm = cluster.get("metadata", {})
            nm = namespace.get("metadata", {})
            dm = node.get("metadata", {})
            status = node.get("status", {})
            node_info = status.get("nodeInfo", {})
            if (
                cluster.get("kind") != "Namespace"
                or namespace.get("kind") != "Namespace"
                or node.get("kind") != "Node"
                or cm.get("name") != "kube-system"
                or cm.get("uid") != target["cluster_uid"]
                or nm.get("name") != target["namespace"]
                or nm.get("uid") != target["namespace_uid"]
                or dm.get("name") != target["node"]
                or dm.get("uid") != target["node_uid"]
                or node_info.get("bootID") != target["boot_id"]
                or not node_info.get("containerRuntimeVersion")
                or any(row.get("deletionTimestamp") is not None for row in (cm, nm, dm))
                or node.get("spec", {}).get("unschedulable") is True
                or not any(
                    row.get("type") == "Ready" and row.get("status") == "True"
                    for row in status.get("conditions", [])
                )
            ):
                raise ValueError("PilotIdentityMismatch")
            return node_info["containerRuntimeVersion"]

        runtime = snapshot()
        if snapshot() != runtime:
            raise ValueError("PilotIdentityChanged")
    finally:
        os.close(fd)
    return {
        "contract": CONTRACT,
        "context": target["context"],
        "cluster_uid": target["cluster_uid"],
        "namespace": target["namespace"],
        "namespace_uid": target["namespace_uid"],
        "node": target["node"],
        "node_uid": target["node_uid"],
        "boot_id": target["boot_id"],
        "exact_identity_snapshot": True,
        "namespace_isolation_verified": False,
        "gpu_capacity_or_occupancy_verified": False,
        "host_nri_socket_or_journal_verified": False,
        "credential_subject_or_create_rights_verified": False,
        "install_authorized": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Exact GET-only S1 pilot identity snapshot")
    parser.add_argument("--kubeconfig", required=True)
    parser.add_argument("--target-file", required=True)
    args = parser.parse_args(argv)
    print(json.dumps(probe(args.kubeconfig, args.target_file), sort_keys=True))


if __name__ == "__main__":
    main()
