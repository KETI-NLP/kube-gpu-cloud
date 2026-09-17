"""Independent full-group evidence collection, with no execution journal access."""

import copy
import math
import time

from gpu_platform_evidence import digest, sign

from gpu_platform_agent.ddp_jobs import DdpJobs
from gpu_platform_agent.journal import ProtocolError, iso, milliseconds
from gpu_platform_agent.recovery_observer import ReadOnlyAPI


def collect_group(api, config, challenge, private_key, clock=lambda: time.time_ns() // 1000000):
    body = challenge["body"]
    if (
        digest(body) != challenge["body_hash"]
        or body["backend"] != "kubernetes-ddp-v1"
        or body["schema_version"] != 2
        or milliseconds(body["expires_at"]) <= clock()
        or milliseconds(body["created_at"]) > clock()
    ):
        raise ProtocolError("invalid full-group challenge")
    group = body["group"]
    scope = {
        "namespace_uid": config["namespace_uid"],
        "ranks": config["ranks"],
        "hold_seconds": config.values.get("hold_seconds", 0),
    }
    if group["scope"].get("rendezvous_profile"):
        scope["rendezvous_profile"] = group["scope"]["rendezvous_profile"]
    if group["scope"].get("report_profile"):
        scope["report_profile"] = group["scope"]["report_profile"]
    if group["scope"].get("checkpoint_execution"):
        scope["checkpoint_execution"] = group["scope"]["checkpoint_execution"]
        scope["checkpoint_storage"] = config.values.get("checkpoint_storage")
    if scope != group["scope"] or any(
        config[k] != body[k] for k in ("cluster_uid", "namespace", "namespace_uid")
    ):
        raise ProtocolError("full-group observer scope mismatch")
    reader = ReadOnlyAPI(api)
    jobs = DdpJobs(reader, config)
    manifest = jobs.manifest(
        body["attempt_id"],
        body["resources"],
        max(1, math.ceil(body["remaining_ms"] / 1000)),
        reporting=scope.get("report_profile", False),
        checkpoint=scope.get("checkpoint_execution"),
        rendezvous_profile=scope.get("rendezvous_profile"),
    )
    # Reuse the strict single-rank observer by injecting the fixed DDP rank manifest.
    # Each rank independently verifies identity, Ready node, Job and complete terminal Pods.
    from gpu_platform_agent.recovery_observer import collect_rank

    allocations = []
    for index, (rank, refs) in enumerate(zip(jobs.ranks, group["ranks"], strict=True)):
        if not refs["job_uid"] or len(refs["pod_uids"]) != 1:
            raise ProtocolError("complete prior rank identities required")
        part = copy.deepcopy(body)
        part["node_uid"] = config["ranks"][index]["node_uid"]
        part["allocations"] = [a for a in body["allocations"] if a["id"] in refs["pod_uids"]]
        result = collect_rank(
            reader,
            rank.config,
            part,
            clock,
            jobs=rank,
            manifest=manifest["ranks"][index],
            refs=refs,
        )
        allocations.extend(result["allocations"])
    # Observe the rendezvous only after all rank proofs; replacement/missing stays Unknown.
    service = reader.request("GET", jobs.services + "/" + manifest["service"]["metadata"]["name"])
    if service["metadata"]["uid"] != group["service_uid"] or not jobs.valid_service(
        manifest["service"], service
    ):
        raise ProtocolError("rendezvous identity/spec changed")
    if len({a["id"] for a in allocations}) != 2:
        raise ProtocolError("rank Pod identities overlap")
    proof = {
        "schema_version": 2,
        "challenge_hash": challenge["body_hash"],
        "cluster_uid": body["cluster_uid"],
        "namespace_uid": body["namespace_uid"],
        "node_uid": body["node_uid"],
        "job_uid": group["ranks"][0]["job_uid"],
        "observed_at": iso(clock()),
        "terminal_job": True,
        "snapshot_sha256": digest(reader.snapshots),
        "allocations": allocations,
        "group": group,
        "reason": "Independent complete retained two-rank terminal evidence",
    }
    return {
        "reason": "Independent full-group observer evidence",
        "body": proof,
        "signature": sign(private_key, proof),
    }, reader.snapshots
