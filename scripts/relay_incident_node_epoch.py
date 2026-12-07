"""Forward the immutable output of the two node Jobs to the incident API."""

import json

from gpu_platform_evidence.incident_device_epoch import verify


def relay(client, deployment_id, jobs, pods):
    scopes = client.incident_device_epochs(deployment_id)["scopes"]
    owners = {j["metadata"]["uid"] for j in jobs}
    if len(owners) != 2 or len(pods) != 2 or len(scopes) != 2:
        raise ValueError("ExpectedTwoEpochJobs")
    packets = {}
    for pod in pods:
        status = pod["status"]
        (owner,) = [r for r in pod["metadata"]["ownerReferences"] if r.get("controller")]
        if owner["kind"] != "Job" or owner["uid"] not in owners or status["phase"] != "Succeeded":
            raise ValueError("EpochJobChanged")
        owners.remove(owner["uid"])
        (signer,) = [c for c in status["containerStatuses"] if c["name"] == "attest"]
        end = signer["state"]["terminated"]
        if end["exitCode"] != 0:
            raise ValueError("NodeAttestationFailed")
        packet = json.loads(end["message"])
        (scope,) = [s for s in scopes if s == packet["body"]["scope"]]
        raw = verify(packet, scope)
        if raw["witness_pod_uid"] != pod["metadata"]["uid"] or scope["node_uid"] in packets:
            raise ValueError("NodeWitnessMismatch")
        packets[scope["node_uid"]] = packet
    receipts = []
    for scope in scopes:
        packet = packets[scope["node_uid"]]
        receipt = client.retain_incident_device_epoch(deployment_id, packet)
        if packet not in (receipt["observation"], receipt["baseline"]):
            raise ValueError("EpochReceiptMismatch")
        receipts.append(receipt)
    return receipts
