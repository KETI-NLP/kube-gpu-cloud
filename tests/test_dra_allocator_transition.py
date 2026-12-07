import copy
import json
from pathlib import Path

import pytest
from gpu_platform_evidence.dra_allocator_transition import confirmed_transition
from gpu_platform_evidence.dra_claim import checkpoint_proof, verify_prepared


@pytest.fixture
def records():
    raw = json.loads((Path(__file__).parent / "fixtures/dra/driver-v0.5.1.json").read_bytes())
    who, key = raw["identity"], raw["publicKey"]
    ns, name, pod_name = "test-project", "rank-gpu", "engine-0"
    pins = dict(
        namespace=ns,
        claim_name=name,
        grant_actor="scheduler-test",
        release_actor="claim-controller-test",
    )
    pod = dict(name=pod_name, uid=who["podUID"])
    meta = dict(
        name=name,
        namespace=ns,
        uid=who["claimUID"],
        ownerReferences=[dict(apiVersion="v1", kind="Pod", controller=True, **pod)],
        annotations={"gpu-platform.io/claim-lifecycle": "v1"},
    )
    claim = dict(
        apiVersion="resource.k8s.io/v1", kind="ResourceClaim", metadata=meta, spec={"devices": {}}
    )
    active = dict(
        allocation=dict(
            devices=dict(
                results=[
                    dict(
                        request="gpu",
                        driver="gpu.nvidia.com",
                        pool=who["pool"],
                        device=who["device"],
                    )
                ]
            )
        ),
        reservedFor=[dict(resource="pods", **pod)],
    )

    def operation(closed):
        before, request, after = [copy.deepcopy(claim) for _ in range(3)]
        for obj, rv, state in (
            (before, "25", active if closed else {}),
            (request, "25", {} if closed else active),
            (after, "27", {} if closed else active),
        ):
            obj["metadata"]["resourceVersion"] = rv
            obj["status"] = copy.deepcopy(state)
        stamp = "2023-11-14T22:13:24.010000Z" if closed else "2023-11-14T22:13:20.001000Z"
        event = dict(
            apiVersion="audit.k8s.io/v1",
            kind="Event",
            auditID=who["claimUID"],
            level="RequestResponse",
            stage="ResponseComplete",
            verb="update",
            user=dict(username=pins["release_actor" if closed else "grant_actor"]),
            responseStatus=dict(code=200),
            requestObject=request,
            responseObject=after,
            requestURI=f"/apis/resource.k8s.io/v1/namespaces/{ns}/resourceclaims/{name}/status",
            objectRef=dict(
                apiGroup="resource.k8s.io",
                apiVersion="v1",
                resource="resourceclaims",
                subresource="status",
                namespace=ns,
                name=name,
            ),
            requestReceivedTimestamp=stamp,
            stageTimestamp=stamp,
        )
        opening = verify_prepared(raw["opened"], who, key)
        proof = checkpoint_proof(
            raw["checkpoint" if closed else "opened"],
            who,
            key,
            prepared_signature_sha=opening["preparedSignatureSHA"] if closed else None,
        )
        return event, before, pins, proof, who, key

    return operation


@pytest.mark.parametrize("closed", [True, False])
def test_driver_correlated_with_successful_allocator_status_commit(records, closed):
    args = records(closed)
    receipt = confirmed_transition(*args, closed=closed)
    assert receipt["transition"] == ("released" if closed else "allocated")
    assert receipt["acknowledged_at"] == args[0]["stageTimestamp"]


@pytest.mark.parametrize(
    "fault",
    [
        "dry-run",
        "different-claim",
        "different-pod",
        "changed-revision",
        "not-yet-persisted",
        "different-actor",
        "wrong-clock",
        "different-device",
        "still-allocated",
    ],
)
def test_rejects_uncertain_release(records, fault):
    event, before, *pins = records(True)
    if fault == "dry-run":
        event["requestURI"] += "?dryRun=All"
    elif fault == "different-claim":
        event["responseObject"]["metadata"]["uid"] = pins[-2]["podUID"]
    elif fault == "different-pod":
        before["status"]["reservedFor"][0]["uid"] = pins[-2]["claimUID"]
    elif fault == "changed-revision":
        before["metadata"]["resourceVersion"] = "26"
    elif fault == "not-yet-persisted":
        event["stage"] = "RequestReceived"
    elif fault == "different-actor":
        event["user"]["username"] = "other"
    elif fault == "wrong-clock":
        event["stageTimestamp"] = event["requestReceivedTimestamp"] = "2023-11-14T22:13:22Z"
    elif fault == "different-device":
        before["status"]["allocation"]["devices"]["results"][0]["device"] = "other"
    else:
        event["responseObject"]["status"] = before["status"]
    with pytest.raises(ValueError):
        confirmed_transition(event, before, *pins, closed=True)


def test_authenticated_transitions_feed_node_outbox_and_replay_after_restart(records, tmp_path):
    from uuid import uuid4

    from gpu_platform_agent.allocation_outbox import AllocationOutbox
    from gpu_platform_agent.dra_allocation_capture import append_transition
    from gpu_platform_evidence.allocation_authority import verify
    from test_allocation_authority_provider import source_registration

    _, _, _, _, identity, driver_key = records(False)
    node = str(uuid4())
    signing_key, registered = source_registration(node, identity["bootID"], identity["deviceUUID"])
    scope = dict(scope_id=str(uuid4()), deployment_id=str(uuid4()))
    registered.update(serving_scope=scope, dra_public_key=driver_key)
    context = dict(
        serving_scope=scope,
        allocation=dict(
            rank=0,
            allocation_id=str(uuid4()),
            generation=1,
            group_id=str(uuid4()),
            attempt_id=str(uuid4()),
            node_uid=node,
            boot_id=identity["bootID"],
            pod_uid=identity["podUID"],
            container_id="a" * 64,
            device_uuids=[identity["deviceUUID"]],
            gpu=1,
            cpu=1,
            memory=1048576,
        ),
    )
    directory = tmp_path / "outbox"
    receipts = []
    for closed in (False, True):
        event, before, authority, proof, who, _ = records(closed)
        args = context, event, before, authority, proof, who
        box = AllocationOutbox(directory, registered, signing_key)
        try:
            receipt = append_transition(box, *args, closed=closed)
            receipts.append(receipt)
            (row,) = box.c.execute(
                "SELECT envelope FROM snapshots WHERE seq=?", (receipt["sequence"],)
            )
            value = verify(json.loads(row[0]), registered)
            assert value["allocation"]["started_at"] == "2023-11-14T22:13:20.001000+00:00"
            assert value["allocation"]["ended_at"] == (
                "2023-11-14T22:13:24.010000+00:00" if closed else None
            )
        finally:
            box.close()
        box = AllocationOutbox(directory, registered, signing_key, create=False)
        try:
            assert append_transition(box, *args, closed=closed) == receipt
            event["auditID"] = str(uuid4())
            with pytest.raises(ValueError, match="RetainedDRAAllocatorRecordChanged"):
                append_transition(box, *args, closed=closed)
            assert (
                box.c.execute("SELECT count(*) FROM snapshots").fetchone()[0] == receipt["sequence"]
            )
        finally:
            box.close()
    assert [r["sequence"] for r in receipts] == [1, 2]
