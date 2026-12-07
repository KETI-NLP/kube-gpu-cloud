"""Prospective reuse after a retired local workload, independent of invocation outcome."""

import json
from pathlib import Path
from uuid import UUID

from cryptography.exceptions import InvalidSignature
from gpu_platform_evidence import digest
from gpu_platform_evidence.allocation_authority import verify
from gpu_platform_evidence.dra_allocator_transition import writer_transition
from gpu_platform_evidence.dra_claim import same_opening, verified_proof
from gpu_platform_evidence.node_observation import utc_ns

from gpu_platform.adapters.incident_current import current
from gpu_platform.application.serving_incidents import ServingIncidentService
from gpu_platform.domain.invocation_recovery import recovery_context
from gpu_platform.domain.models import Problem

PROFILE = "incident-original-task-and-claim-return/v1"
# Read-only data installed by the platform administrator. Neither callers nor
# investigation events can select a filesystem path or supply a writer key.
DIRECTORY = Path("/etc/gpu-platform/incident-review")


def require(condition):
    if not condition:
        raise Problem(
            "IncidentTaskReturnUnverified", 409, "원래 실행과 장치 반환 증거를 대조할 수 없습니다."
        )


def member_review(target, node, candidate, observation, records, writer, rows):
    rank = node["rank"]
    task = observation["task"]
    member = task["member"]
    cgroup = observation["cgroup"]
    require(len(rows) == 2 and candidate["rank"] == rank and node["uid"] == candidate["node_uid"])
    scope = candidate["allocation_source"]
    snapshots = []
    for seq, row in enumerate(rows, 1):
        reg = row["registration"]
        require(
            str(row["source_id"]) == scope["source_id"]
            and str(row["epoch"]) == scope["epoch"]
            and not row["revoked"]
            and not row["conflict"]
            and row["head_sequence"] == row["maximum_sequence"] == 2
            and reg["serving_scope"]
            == {"scope_id": writer["scope_id"], "deployment_id": target["deployment_id"]}
        )
        value = verify(json.loads(bytes(row["envelope"])), reg)
        require(
            value["sequence"] == seq
            and value["session_id"] == str(row["session_id"])
            and digest(value) == row["snapshot_hash"]
            and row["receipt"]["decision"] == "Accepted"
            and row["receipt"]["snapshot_hash"] == row["snapshot_hash"]
            and (seq == 1 or row["head_hash"] == row["snapshot_hash"])
            and "dra" in value
        )
        snapshots.append(value)
    opening, terminal = snapshots
    require(same_opening(opening, terminal) and terminal["session_id"] == opening["session_id"])
    allocation = terminal["allocation"]
    identity = terminal["dra"]["identity"]
    expected = dict(
        node=node["name"],
        rank=rank,
        incident=target["incident_id"],
        lwsUID=target["lws_uid"],
        nodeUID=node["uid"],
        boot=candidate["boot_id"],
        podUID=allocation["pod_uid"],
    )
    require(
        cgroup["member"] == expected
        and all(member[k] == v for k, v in expected.items())
        and member["containerID"] == allocation["container_id"]
        and allocation["node_uid"] == node["uid"]
        and allocation["boot_id"] == candidate["boot_id"]
        and allocation["rank"] == rank
        and allocation["group_id"] == target["group_id"]
        and allocation["attempt_id"] == target["attempt_id"]
        and allocation["gpu"] == 1
        and allocation["device_uuids"] == candidate["device_uuids"]
        and cgroup["witnessPodUID"] != member["podUID"]
        and cgroup["consistentSamples"] >= 2
        and cgroup["originalCgroup"] in ("absent", "empty")
    )
    key = reg["dra_public_key"]
    require(key != writer["writer_public_key"])
    prepared, unprepared, _ = verified_proof(terminal["dra"], identity, key, closed=True)
    window = task["taskRuntimeWindow"]
    exit_event = task["events"]["taskExit"]
    exit_ns = exit_event["unixSeconds"] * 10**9 + exit_event["nanos"]
    require(
        exit_ns == window["taskExitNS"]
        and exit_event["pid"] > 0
        and bool(task["events"]["stopRPC"]["lineSHA256"])
        and prepared
        <= window["startConfirmedNS"]
        < utc_ns(target["invocation_exposure"]["slot"]["created_at"])
        < exit_ns
        <= unprepared
        <= utc_ns(observation["cgroup_observed_at"])
    )
    transitions = []
    for name, snapshot in zip(("grant", "return"), snapshots, strict=True):
        record = records[name]
        authority = dict(
            writer, claim_name=record["before"]["metadata"]["name"], lws_uid=target["lws_uid"]
        )
        fact = writer_transition(
            record["receipt"],
            record["before"],
            authority,
            snapshot["dra"],
            identity,
            key,
            closed=name == "return",
        )
        transitions.append(fact)
    require(
        transitions == observation["claim_transitions"]
        and transitions[0]["acknowledged_at"] == allocation["started_at"]
        and transitions[1]["acknowledged_at"] == allocation["ended_at"]
    )
    return dict(
        rank=rank,
        node_uid=node["uid"],
        boot_id=candidate["boot_id"],
        pod_uid=allocation["pod_uid"],
        container_id=allocation["container_id"],
        device_uuid=identity["deviceUUID"],
        claim_uid=identity["claimUID"],
        source_id=scope["source_id"],
        opening_sha256=digest(opening),
        terminal_sha256=digest(terminal),
        task_sha256=digest(task),
        cgroup_sha256=digest(cgroup),
        transitions_sha256=digest(transitions),
    )


def review(u, catalog, d, g, w):
    plan = ServingIncidentService.plan(u, d, g, w)
    target = plan["target"]
    incident = u.serving_incidents.latest(g["id"])["body"]
    retired = u.serving_incidents.execution_retirement(g)
    iid = str(UUID(incident["id"]))
    slot = target["invocation_exposure"]["slot"]
    require(
        slot
        and slot["state"] == "Unknown"
        and target["credit_hold"]["state"] == "Unknown"
        and target["reservation"]["state"] == "Unknown"
        and retired["retired"]
        and retired["incident_id"] == iid
        and incident["plan_sha256"] == plan["plan_sha256"]
        and u.serving_incidents.resolution(g["id"]) is None
        and u.serving_incidents.maintenance(g["id"]) is None
    )
    path = DIRECTORY / (iid + ".json")
    if not path.is_file():
        raise Problem(
            "IncidentTaskReturnEvidenceRequired", 409, "이 사고의 독립 종료·반환 증거가 필요합니다."
        )
    try:
        with path.open("rb") as stream:
            raw = stream.read(262145)
        require(len(raw) <= 262144)
        bundle = json.loads(raw)
        document = bundle["document"]
        require(
            document["incident_id"] == iid
            and document["invocation_id"] == slot["invocation_id"]
            and document["request_outcome_verified"] is False
            and document["settlement_authorized"] is False
            and all(
                document[k] == target[k]
                for k in ("attempt_id", "group_id", "workload_id", "deployment_id", "lws_uid")
            )
        )
        evidence_hash = digest(document)
        repo = u.serving_incidents
        event = repo.task_exit_witness(target, bundle["evidence_ref"], evidence_hash)
        require(event is not None)
        invocation = repo.original_invocation(target, slot["invocation_id"])
        backend = u.invocation_recovery.backend(slot["invocation_id"])
        require(
            invocation
            and backend
            and invocation["state"] == "Unknown"
            and str(backend["id"]) == slot["backend"]["id"]
            and backend["descriptor"]["lws_uid"] == target["lws_uid"]
            and backend["descriptor"]["group_id"] == target["group_id"]
            and recovery_context(invocation, backend) == document["invocation_context_sha256"]
        )
        candidates = target["registered_device_scope"]["candidates"]
        require(
            candidates == incident["registered_device_baseline"]
            and target["registered_device_scope"]["ready_for_host_verification"]
        )
        writer = bundle["writer"]
        require(
            writer["deployment_id"] == target["deployment_id"]
            and writer["namespace"] == target["namespace"]["name"]
            and writer["scope_id"] == g["binding"]["user_runtime"]["scope_id"]
        )
        nodes = sorted(target["nodes"], key=lambda node: node["rank"])
        require(
            [node["rank"] for node in nodes] == [0, 1]
            and set(document["observations"]) == {n["name"] for n in nodes}
        )
        rows = repo.task_return_snapshots(g)
        require(len(rows) == 4)
        members = [
            member_review(
                dict(target, incident_id=iid),
                node,
                candidate,
                document["observations"][node["name"]],
                bundle["records"][node["name"]],
                writer,
                [r for r in rows if r["rank"] == node["rank"]],
            )
            for node, candidate in zip(nodes, candidates, strict=True)
        ]
        require(
            all(
                len({m[k] for m in members}) == 2
                for k in (
                    "node_uid",
                    "pod_uid",
                    "container_id",
                    "device_uuid",
                    "claim_uid",
                    "source_id",
                )
            )
        )
    except (KeyError, TypeError, ValueError, InvalidSignature, OSError) as error:
        raise Problem(
            "IncidentTaskReturnUnverified", 409, "원래 실행과 장치 반환 증거 검증에 실패했습니다."
        ) from error
    inputs = [{"scope": {"node_uid": m["node_uid"], "boot_id": m["boot_id"]}} for m in members]
    proof = dict(
        profile=PROFILE,
        nodes=members,
        evidence_sha256=evidence_hash,
        slot_sha256=digest(slot),
        evidence_actor_id=str(event["actor_id"]),
        invocation_outcome_verified=False,
    )
    return dict(
        profile="incident-future-allocations/v1",
        incident_id=iid,
        attempt_id=str(g["attempt_id"]),
        original_request_sha256=retired["incident_request_sha256"],
        plan_sha256=plan["plan_sha256"],
        driver_evidence=proof,
        current_identity=current(catalog, g, inputs),
        credit_hold=target["credit_hold"],
    ), inputs
