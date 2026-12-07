"""Construct the controller's live identity checks for the two reviewed node attempts."""

import argparse
import json
import re
from pathlib import Path

from gpu_platform_evidence import canonical

from scripts.check_original_ssh_control import HOST_RELAY_PROFILE
from scripts.runtime_host_relay_transport import validate_plan
from scripts.runtime_s1_publication import request as s1_request


def management_plan(declaration, binding, kubectl_sha):
    rows = json.loads(canonical(declaration["rows"]))
    nodes = declaration["nodes"]
    expected_request = binding["request"]
    management = binding["accounts"]["management"]
    subject = f"system:serviceaccount:{binding['namespace']}:{management['name']}"
    if (
        len(rows) != 2
        or len(nodes) != 2
        or {r["name"] for r in rows} != set(nodes)
        or not re.fullmatch(r"[0-9a-f]{64}", kubectl_sha)
    ):
        raise ValueError("RuntimeManagementScopeMismatch")
    boots = {n["target"]["node_uid"]: n["target"]["boot_id"] for n in nodes.values()}
    attempts = {n["target"]["node_uid"]: n["attempt_id"] for n in nodes.values()}
    for row in rows:
        node = nodes[row["name"]]
        p = node["placement"]
        uid = node["target"]["node_uid"]
        expected = row["expected"]
        validate_plan(row["plan"])
        if (
            s1_request(p, boots, attempts) != expected_request
            or expected["node_uid"] != uid
            or expected["boot_id"] != row["plan"]["boot_id"]
            or expected["boot_id"] != boots[uid]
            or expected["cluster_uid"] != expected_request["cluster_uid"]
            or expected["namespace"] != p["runtime"]["namespace"]["name"]
            or expected["namespace_uid"] != expected_request["namespace_uid"]
            or expected["attempt_id"] != row["plan"]["attempt_id"]
            or expected["attempt_id"] != attempts[uid]
            or subject in {node["expected_subject"], expected["executor_subject"]}
        ):
            raise ValueError("RuntimeManagementScopeMismatch")
        expected["executor_subject"] = subject
    return {
        "profile": HOST_RELAY_PROFILE,
        "kubectl": "/usr/local/bin/kubectl",
        "kubectl_sha256": kubectl_sha,
        "kubeconfig": "/run/controller/private/management.kubeconfig",
        "nodes": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--declaration", type=Path, required=True)
    parser.add_argument("--binding", type=Path, required=True)
    parser.add_argument("--kubectl-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    value = management_plan(
        json.loads(args.declaration.read_bytes()),
        json.loads(args.binding.read_bytes()),
        args.kubectl_sha256,
    )
    with args.output.open("xb") as f:
        f.write(canonical(value))


if __name__ == "__main__":
    main()
