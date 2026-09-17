"""Independent, read-only terminal-Job observer. Private signing key never leaves its host."""

import argparse
import json
import math
import os
import time
from pathlib import Path

from gpu_platform_evidence import digest, generate, sign

from gpu_platform_agent.cpu_jobs import CpuJobs
from gpu_platform_agent.gpu_jobs import GpuJobs
from gpu_platform_agent.journal import ProtocolError, iso, milliseconds
from gpu_platform_agent.kubernetes_http import CpuConfig, KubernetesError, KubernetesHTTPS


class ReadOnlyAPI:
    def __init__(self, api):
        self.api = api
        self.snapshots = []

    def request(self, method, path, body=None, *, patch=False):
        if method != "GET" and not (
            method == "POST" and path == "/apis/authentication.k8s.io/v1/selfsubjectreviews"
        ):
            raise ProtocolError("nonterminal evidence; observer never mutates workloads")
        response = self.api.request(method, path, body, patch=patch)
        self.snapshots.append({"path": path, "response": response})
        return response


def collect_rank(reader, config, body, clock, *, jobs=None, manifest=None, refs=None):
    def preflight():
        who = reader.request(
            "POST",
            "/apis/authentication.k8s.io/v1/selfsubjectreviews",
            {"apiVersion": "authentication.k8s.io/v1", "kind": "SelfSubjectReview"},
        )
        if (
            who["status"]["userInfo"]["username"]
            != f"system:serviceaccount:{config['namespace']}:recovery-observer"
        ):
            raise ProtocolError("dedicated independent observer service account required")
        for name, uid in [
            ("kube-system", config["cluster_uid"]),
            (config["namespace"], config["namespace_uid"]),
        ]:
            ns = reader.request("GET", "/api/v1/namespaces/" + name)
            if ns["metadata"]["uid"] != uid or ns["metadata"].get("deletionTimestamp"):
                raise ProtocolError("cluster/namespace identity mismatch")
        node = reader.request("GET", "/api/v1/nodes/" + config["node_name"])
        if (
            node["metadata"]["uid"] != config["node_uid"]
            or node.get("metadata", {}).get("deletionTimestamp")
            or not any(
                c["type"] == "Ready" and c["status"] == "True"
                for c in node.get("status", {}).get("conditions", [])
            )
        ):
            raise ProtocolError("node not independently Ready; release remains unknown")

    class ObservedCpu(CpuJobs):
        def preflight(self):
            preflight()

    class ObservedGpu(GpuJobs):
        def preflight(self):
            preflight()

    if jobs is None:
        jobs = (ObservedGpu if body["kind"] == "gpu-smoke" else ObservedCpu)(reader, config)
    else:
        jobs.api = reader
        jobs.preflight = preflight
    now = clock()
    state = {
        "create_intent": True,
        "create_attempted": True,
        "job_uid": refs["job_uid"] if refs else None,
        "desired": "Cancel",
        "generation": body["generation"],
        "deadline_ms": now + body["remaining_ms"],
        "start_before_ms": now - 1,
        "observed_ms": now,
        "stop_reason": "Cancelled",
        "outcome": None,
        "pod_uids": refs["pod_uids"] if refs else [a["id"] for a in body["allocations"]],
        "allocations": [
            {k: a[k] for k in ("id", "gpu", "cpu", "memory", "started_at", "ended_at")}
            for a in body["allocations"]
        ],
        "manifest": manifest
        or jobs.manifest(
            body["attempt_id"], body["resources"], max(1, math.ceil(body["remaining_ms"] / 1000))
        ),
    }
    # Server NUMERIC fields are strings, agent evidence quantities are JSON integers.
    for allocation in state["allocations"]:
        for key in ("gpu", "cpu", "memory"):
            allocation[key] = int(allocation[key])
        # PostgreSQL serializes +00:00 while the agent journal uses Z. Compare the same instant.
        for key in ("started_at", "ended_at"):
            if allocation[key] is not None:
                allocation[key] = iso(milliseconds(allocation[key]))
    result = jobs.reconcile(state, now)
    if (
        not result.get("release_verified")
        or not result["allocations"]
        or any(a["ended_at"] is None for a in result["allocations"])
    ):
        raise ProtocolError("complete retained terminal evidence required")
    if refs and (
        result["job_uid"] != refs["job_uid"] or set(result["pod_uids"]) != set(refs["pod_uids"])
    ):
        raise ProtocolError("rank Job/Pod identities changed")
    if any(milliseconds(a["ended_at"]) > clock() for a in result["allocations"]):
        raise ProtocolError("terminal timestamp is ahead of observer clock")
    return result


def collect(api, config, challenge, private_key, clock=lambda: time.time_ns() // 1000000):
    body = challenge["body"]
    if digest(body) != challenge["body_hash"] or body["backend"] != "kubernetes-job-v1":
        raise ProtocolError("invalid Kubernetes recovery challenge")
    if milliseconds(body["expires_at"]) <= clock() or milliseconds(body["created_at"]) > clock():
        raise ProtocolError("recovery challenge expired or clock mismatch")
    for name in ("cluster_uid", "namespace", "namespace_uid", "node_uid"):
        if config[name] != body[name]:
            raise ProtocolError("observer configuration differs from signed challenge scope")
    reader = ReadOnlyAPI(api)

    result = collect_rank(reader, config, body, clock)
    observed = clock()
    if any(milliseconds(a["ended_at"]) > observed for a in result["allocations"]):
        raise ProtocolError("terminal timestamp is ahead of observer clock")
    proof = {
        "schema_version": 1,
        "challenge_hash": challenge["body_hash"],
        "cluster_uid": config["cluster_uid"],
        "namespace_uid": config["namespace_uid"],
        "node_uid": config["node_uid"],
        "job_uid": result["job_uid"],
        "observed_at": iso(observed),
        "terminal_job": True,
        "snapshot_sha256": digest(reader.snapshots),
        "allocations": result["allocations"],
        "reason": "Independent terminal Job and complete Pod evidence",
    }
    return {
        "reason": "Independent observer evidence",
        "body": proof,
        "signature": sign(private_key, proof),
    }, reader.snapshots


def write_private(path, body):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(body + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["keygen", "collect"])
    parser.add_argument("--key-file", type=Path, required=True)
    parser.add_argument("--config", type=Path)
    parser.add_argument("--challenge", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "keygen":
            private, public = generate()
            write_private(args.key_file, private)
            print(json.dumps({"public_key": public}))
            return
        if not args.config or not args.challenge or not args.output:
            parser.error("collect requires --config --challenge --output")
        if args.key_file.stat().st_mode & 0o077:
            raise ProtocolError("private signing key must be owner-only")
        challenge = json.loads(args.challenge.read_text())
        collector, config_type = collect, CpuConfig
        if challenge["body"].get("backend") == "kubernetes-ddp-v1":
            from gpu_platform_agent.ddp_jobs import DdpConfig
            from gpu_platform_agent.group_observer import collect_group

            collector, config_type = collect_group, DdpConfig
        config = config_type(json.loads(args.config.read_text()))
        evidence, snapshots = collector(
            KubernetesHTTPS(config),
            config,
            challenge,
            args.key_file.read_text().strip(),
            lambda: time.time_ns() // 1000000,
        )
        # Persist raw independent observations before publishing their signed digest.
        write_private(
            Path(str(args.output) + ".snapshots.json"), json.dumps(snapshots, sort_keys=True)
        )
        write_private(args.output, json.dumps(evidence, sort_keys=True))
        print(
            json.dumps(
                {
                    "evidence_file": str(args.output),
                    "snapshot_sha256": evidence["body"]["snapshot_sha256"],
                }
            )
        )
    except (OSError, ValueError, KeyError, ProtocolError, KubernetesError):
        parser.exit(
            2, "Observer could not verify complete terminal evidence; no release authorized.\n"
        )


if __name__ == "__main__":
    main()
