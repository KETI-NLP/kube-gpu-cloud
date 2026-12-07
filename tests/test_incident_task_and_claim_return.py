"""A future-allocation review binds the runtime observations to the signed claim."""

import json
from uuid import uuid4

import pytest
from gpu_platform.application.serving_incident_task_return import member_review
from gpu_platform.domain.models import Problem
from gpu_platform_agent import dra_claim_writer as writer
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_authority import signed
from gpu_platform_evidence.dra_allocator_transition import writer_transition
from gpu_platform_evidence.dra_claim import checkpoint_proof, verify_prepared
from gpu_platform_evidence.node_observation import utc_ns
from test_allocation_authority_provider import source_registration
from test_dra_claim_writer import setup_claim


@pytest.fixture
def member(tmp_path, monkeypatch):
    api, plan, raw = setup_claim()
    pins = writer.run(api, plan, tmp_path)
    identity = raw["identity"]
    node = dict(name=identity["pool"], uid=str(uuid4()), rank=0)
    key, registration = source_registration(node["uid"], identity["bootID"], identity["deviceUUID"])
    reg = registration["registration"]
    registration.update(
        dra_public_key=raw["publicKey"],
        serving_scope={k: plan[k] for k in ("scope_id", "deployment_id")},
    )
    candidate = dict(
        rank=0,
        node_uid=node["uid"],
        boot_id=identity["bootID"],
        device_uuids=[identity["deviceUUID"]],
        allocation_source={k: reg[k] for k in ("source_id", "epoch")},
    )
    issued = "2023-11-14T22:13:22+00:00"
    target = {k: plan[k] for k in ("deployment_id", "lws_uid")}
    target.update(
        group_id=str(uuid4()),
        attempt_id=str(uuid4()),
        incident_id=str(uuid4()),
        invocation_exposure={"slot": {"created_at": issued, "state": "Unknown"}},
    )
    scope = dict(
        node=node["name"],
        nodeUID=node["uid"],
        boot=candidate["boot_id"],
        podUID=identity["podUID"],
        incident=target["incident_id"],
        lwsUID=plan["lws_uid"],
        rank=0,
    )
    start = "2023-11-14T22:13:20.001000+00:00"
    end = "2023-11-14T22:13:25.001000+00:00"
    allocation = dict(
        group_id=target["group_id"],
        attempt_id=target["attempt_id"],
        allocation_id=str(uuid4()),
        boot_id=candidate["boot_id"],
        pod_uid=scope["podUID"],
        node_uid=node["uid"],
        rank=0,
        generation=1,
        gpu=1,
        cpu=1,
        memory=1048576,
        container_id="a" * 64,
        device_uuids=candidate["device_uuids"],
        started_at=start,
        ended_at=None,
    )
    observations = dict(
        task=dict(
            member=dict(scope, containerID=allocation["container_id"]),
            taskRuntimeWindow=dict(
                taskExitNS=utc_ns(issued) + 1, startConfirmedNS=utc_ns(issued) - 1
            ),
            events=dict(
                taskExit=dict(pid=123, unixSeconds=1700000002, nanos=1),
                stopRPC=dict(lineSHA256="a" * 64),
            ),
        ),
        cgroup=dict(
            member=scope, witnessPodUID=str(uuid4()), consistentSamples=2, originalCgroup="absent"
        ),
        cgroup_observed_at=end,
        claim_transitions=[],
    )
    opening = verify_prepared(raw["opened"], identity, raw["publicKey"])
    rows, records, previous = [], {}, "0" * 64
    for seq, action in enumerate(("grant", "return"), 1):
        close = seq == 2
        proof = checkpoint_proof(
            raw["checkpoint" if close else "opened"],
            identity,
            raw["publicKey"],
            prepared_signature_sha=opening["preparedSignatureSHA"] if close else None,
        )
        plan.update(action=action, writer_public_key=pins["writer_public_key"])
        if close:
            plan["driver_return"] = proof
        stamp = end if close else start
        monkeypatch.setattr(writer, "now", lambda _stamp=stamp: _stamp)
        writer.run(api, plan, tmp_path)
        record = json.loads(
            (tmp_path / (identity["claimUID"] + "." + action + ".json")).read_bytes()
        )
        records[action] = record
        fact = writer_transition(
            record["receipt"],
            record["before"],
            dict(pins, lws_uid=plan["lws_uid"], claim_name=plan["claim_name"]),
            proof,
            identity,
            raw["publicKey"],
            closed=close,
        )
        observations["claim_transitions"].append(fact)
        snap = dict(
            schema="allocation-authority-snapshot-v1",
            session_id=identity["claimUID"],
            sequence=seq,
            observed_at=end,
            previous_hash=previous,
            allocation=dict(allocation, ended_at=end if close else None),
            dra=proof,
            accounting_eligible=False,
            release_verified=False,
            execution_enabled=False,
        )
        envelope = signed(key, registration, snap)
        previous = digest(snap)
        rows.append(
            dict(
                registration=registration,
                source_id=reg["source_id"],
                epoch=reg["epoch"],
                session_id=identity["claimUID"],
                revoked=False,
                conflict=False,
                head_sequence=2,
                maximum_sequence=2,
                envelope=canonical(envelope),
                snapshot_hash=previous,
                receipt=dict(decision="Accepted", snapshot_hash=previous),
            )
        )
    for row in rows:
        row["head_hash"] = previous
    return target, node, candidate, observations, records, pins, rows


def test_unchanged_slot_and_signed_return(member):
    target, *_ = member
    assert member_review(*member)["container_id"] == "a" * 64
    assert target["invocation_exposure"]["slot"]["state"] == "Unknown"


@pytest.mark.parametrize(
    "changed", ["container", "boot", "return", "head", "cgroup", "timing", "source"]
)
def test_mismatched_task_or_claim_rejected(member, changed):
    _, _, _, obs, records, _, rows = member
    if changed == "container":
        obs["task"]["member"]["containerID"] = "b" * 64
    elif changed == "boot":
        obs["cgroup"]["member"]["boot"] = str(uuid4())
    elif changed == "return":
        records["return"] = records["grant"]
    elif changed == "head":
        rows[1]["head_hash"] = "0" * 64
    elif changed == "cgroup":
        obs["cgroup"]["originalCgroup"] = "populated"
    elif changed == "timing":
        obs["task"]["taskRuntimeWindow"]["taskExitNS"] -= 2
    elif changed == "source":
        rows[0]["revoked"] = True
    with pytest.raises((Problem, ValueError)):
        member_review(*member)
