"""Correlate an authenticated API audit response with its preceding ResourceClaim revision."""

from urllib.parse import parse_qs, urlsplit

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.dra_claim import verified_proof
from gpu_platform_evidence.node_observation import utc_ns, uuid


def require(value):
    if not value:
        raise ValueError("DRAAllocatorTransitionChanged")


def confirmed_transition(event, before, authority, proof, identity, driver_key, *, closed):
    """The caller supplies audit records from a trusted sink and the independently watched preimage."""
    namespace, name = authority["namespace"], authority["claim_name"]
    require(
        authority["grant_actor"]
        and authority["release_actor"]
        and authority["grant_actor"] != authority["release_actor"]
    )
    path = f"/apis/resource.k8s.io/v1/namespaces/{namespace}/resourceclaims/{name}/status"
    uri = urlsplit(event["requestURI"])
    require(uri.path == path and not uri.scheme and not uri.netloc and not uri.fragment)
    require("dryRun" not in parse_qs(uri.query, keep_blank_values=True))
    require(event["apiVersion"] == "audit.k8s.io/v1" and event["kind"] == "Event")
    require(event["level"] == "RequestResponse" and event["stage"] == "ResponseComplete")
    require(event["verb"] == "update" and event["responseStatus"]["code"] == 200)
    require(not event.get("impersonatedUser"))
    require(event["user"]["username"] == authority["release_actor" if closed else "grant_actor"])
    uuid(event["auditID"])
    ref = event["objectRef"]
    require(
        (
            ref["apiGroup"],
            ref["apiVersion"],
            ref["resource"],
            ref["subresource"],
            ref["namespace"],
            ref["name"],
        )
        == ("resource.k8s.io", "v1", "resourceclaims", "status", namespace, name)
        and ref.get("uid", identity["claimUID"]) == identity["claimUID"]
    )
    old_rv, new_rv = check_claim_change(
        before,
        event["requestObject"],
        event["responseObject"],
        namespace,
        name,
        identity,
        closed=closed,
    )
    prepared, returned, opening_digest = verified_proof(proof, identity, driver_key, closed=closed)
    received, completed = utc_ns(event["requestReceivedTimestamp"]), utc_ns(event["stageTimestamp"])
    require(received <= completed)
    require(returned <= completed if closed else completed <= prepared)
    return {
        "claim_uid": identity["claimUID"],
        "pod_uid": identity["podUID"],
        "transition": "released" if closed else "allocated",
        "audit_id": event["auditID"],
        "previous_resource_version": old_rv,
        "resource_version": new_rv,
        "acknowledged_at": event["stageTimestamp"],
        "event_sha256": digest(event),
        "previous_claim_sha256": digest(before),
        "prepared_signature_sha256": opening_digest,
    }


def check_claim_change(before, request, after, namespace, name, identity, *, closed):
    for obj in (before, request, after):
        meta = obj["metadata"]
        require(obj["apiVersion"] == "resource.k8s.io/v1" and obj["kind"] == "ResourceClaim")
        require(
            (meta["namespace"], meta["name"], meta["uid"])
            == (namespace, name, identity["claimUID"])
        )
        require(meta["annotations"]["gpu-platform.io/claim-lifecycle"] == "v1")
        (owner,) = [r for r in meta["ownerReferences"] if r.get("controller") is True]
        require(
            (owner["apiVersion"], owner["kind"], owner["uid"]) == ("v1", "Pod", identity["podUID"])
        )
        require(obj["spec"] == before["spec"])
    old_rv = before["metadata"]["resourceVersion"]
    new_rv = after["metadata"]["resourceVersion"]
    require(
        old_rv and new_rv and request["metadata"]["resourceVersion"] == old_rv and old_rv != new_rv
    )
    active = before if closed else after
    empty = after if closed else before
    require(
        empty.get("status", {}).get("allocation") is None
        and not empty.get("status", {}).get("reservedFor")
    )
    for field in ("allocation", "reservedFor"):
        require(request.get("status", {}).get(field) == after.get("status", {}).get(field))
    (device,) = active["status"]["allocation"]["devices"]["results"]
    require(
        (device["request"], device["driver"], device["pool"], device["device"])
        == ("gpu", "gpu.nvidia.com", identity["pool"], identity["device"])
        and not any(device.get(k) for k in ("shareID", "consumedCapacity", "adminAccess"))
    )
    (pod,) = active["status"]["reservedFor"]
    require(
        (pod.get("apiGroup", ""), pod["resource"], pod["uid"], pod["name"])
        == ("", "pods", identity["podUID"], owner["name"])
    )
    return old_rv, new_rv


WRITER_PROFILE = "gpu-platform-dra-writer-response/v1"
WRITER_DOMAIN = b"gpu-platform:dra-writer-response:v1\0"


def writer_transition(envelope, before, authority, proof, identity, driver_key, *, closed):
    """Verify the allocator's own signed Kubernetes HTTP receipt with separately enrolled pins."""
    body = envelope["body"]
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(authority["writer_public_key"])).verify(
        bytes.fromhex(envelope["signature"]), WRITER_DOMAIN + canonical(body)
    )
    require(body["profile"] == WRITER_PROFILE and body["http_status"] == 200)
    require(body["action"] == ("return" if closed else "grant"))
    for field in ("scope_id", "deployment_id", "writer_uid", "namespace", "claim_name", "lws_uid"):
        require(body[field] == authority[field])
    require(body["before_sha256"] == digest(before))
    require(
        body["method"] == "PUT"
        and body["path"]
        == f"/apis/resource.k8s.io/v1/namespaces/{authority['namespace']}/resourceclaims/{authority['claim_name']}/status"
    )
    old, new = check_claim_change(
        before,
        body["request"],
        body["response"],
        authority["namespace"],
        authority["claim_name"],
        identity,
        closed=closed,
    )
    start, end, pin = verified_proof(proof, identity, driver_key, closed=closed)
    ack = utc_ns(body["acknowledged_at"])
    require(utc_ns(body["sent_at"]) <= ack)
    require(end <= ack if closed else ack <= start)
    return dict(
        claim_uid=identity["claimUID"],
        pod_uid=identity["podUID"],
        transition="released" if closed else "allocated",
        previous_resource_version=old,
        resource_version=new,
        acknowledged_at=body["acknowledged_at"],
        event_sha256=digest(envelope),
        previous_claim_sha256=digest(before),
        prepared_signature_sha256=pin,
    )
