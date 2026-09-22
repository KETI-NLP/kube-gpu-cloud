"""Secret-safe, exact GET-only snapshot of the historical S1 test target.

This never uses ambient kubeconfig, lists broad resources, or issues a write.
The snapshot cannot authorize NRI installation or prove host socket access.
"""

import argparse
import base64
import binascii
import hashlib
import json
import os
import stat
import subprocess
from pathlib import Path

# The attachment's local context uses the Rancher bootstrap transport, not direct API TLS.
# These pins are separate from the historical direct API/CA pair.
SERVER = "https://rancher.10.1.92.12.sslip.io/k8s/clusters/local"
CA_SHA256 = "72bdf0d8d933bd9e07df69b3399ff589b0c133c47a23df21c58a1045e86b23e3"
CLUSTER_UID = "6ed4093c-ef08-4bab-947c-d60283ac91d1"
NODE_UID = "cc37d04e-4cc6-4613-b278-7b1f5ee6bea2"
NODE_NAME = "workstation1"
CONTEXT_NAME = "local"


def _run(args, runner):
    result = runner(args, capture_output=True, text=True, timeout=15, check=False)
    if result.returncode or len(result.stdout) > 4 * 1024 * 1024:
        raise ValueError("S1TargetReadOnlyRequestFailed")
    try:
        value = json.loads(result.stdout)
    except ValueError as exc:
        raise ValueError("S1TargetReadOnlyResponseInvalid") from exc
    if not isinstance(value, dict):
        raise ValueError("S1TargetReadOnlyResponseInvalid")
    return value


def _selected_config(config):
    context_name = CONTEXT_NAME
    contexts = [row for row in config.get("contexts", []) if row.get("name") == context_name]
    if len(contexts) != 1:
        raise ValueError("S1TargetContextMissing")
    cluster_name = contexts[0]["context"]["cluster"]
    clusters = [row for row in config.get("clusters", []) if row.get("name") == cluster_name]
    if len(clusters) != 1:
        raise ValueError("S1TargetContextMissing")
    cluster = clusters[0]["cluster"]
    if cluster.get("server") != SERVER or cluster.get("insecure-skip-tls-verify") is True:
        raise ValueError("S1TargetEndpointChanged")
    if "certificate-authority-data" not in cluster:
        raise ValueError("S1TargetCARequired")
    try:
        ca = base64.b64decode(cluster["certificate-authority-data"], validate=True)
    except (binascii.Error, ValueError, TypeError) as exc:
        raise ValueError("S1TargetCAInvalid") from exc
    if hashlib.sha256(ca).hexdigest() != CA_SHA256:
        raise ValueError("S1TargetCAChanged")
    return context_name


def probe(kubeconfig, *, runner=subprocess.run):
    """GET only kube-system and workstation1 after exact endpoint/CA pin."""
    path = Path(kubeconfig)
    info = os.lstat(path)
    if not (stat.S_ISREG(info.st_mode) and info.st_uid == os.geteuid() and info.st_nlink == 1):
        raise ValueError("S1TargetCredentialFileInvalid")
    config = _run(
        ["kubectl", "config", "view", "--raw", "--kubeconfig", str(path), "-o", "json"],
        runner,
    )
    context = _selected_config(config)
    base = [
        "kubectl",
        "--kubeconfig",
        str(path),
        "--context",
        CONTEXT_NAME,
        "--request-timeout=10s",
        "get",
        "--raw",
    ]
    cluster = _run([*base, "/api/v1/namespaces/kube-system"], runner)
    node = _run([*base, "/api/v1/nodes/" + NODE_NAME], runner)
    cluster_meta = cluster.get("metadata", {})
    node_meta = node.get("metadata", {})
    status = node.get("status", {})
    node_info = status.get("nodeInfo", {})
    matches = (
        cluster_meta.get("uid") == CLUSTER_UID
        and cluster_meta.get("deletionTimestamp") is None
        and node_meta.get("uid") == NODE_UID
        and node_meta.get("name") == NODE_NAME
        and node_meta.get("deletionTimestamp") is None
    )
    ready = any(
        row.get("type") == "Ready" and row.get("status") == "True"
        for row in status.get("conditions", [])
    )
    return {
        "context_name": context,
        "server": SERVER,
        "ca_sha256": CA_SHA256,
        "credential_file_owner_only": info.st_mode & 0o077 == 0,
        "cluster_uid": cluster_meta.get("uid"),
        "node_name": NODE_NAME,
        "node_uid": node_meta.get("uid"),
        "node_boot_id": node_info.get("bootID"),
        "node_architecture": node_info.get("architecture"),
        "node_container_runtime": node_info.get("containerRuntimeVersion"),
        "node_ready": ready,
        "node_unschedulable": node.get("spec", {}).get("unschedulable") is True,
        "historical_cluster_and_node_uid_match": matches,
        "host_socket_or_journal_verified": False,
        "credential_subject_or_create_rights_verified": False,
        "install_authorized": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Exact GET-only S1 target identity snapshot")
    parser.add_argument("--kubeconfig", required=True)
    args = parser.parse_args(argv)
    print(json.dumps(probe(args.kubeconfig), sort_keys=True))


if __name__ == "__main__":
    main()
