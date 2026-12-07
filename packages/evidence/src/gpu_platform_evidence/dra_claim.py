"""Verify one GPU claim's driver-signed prepare/unprepare checkpoint interval."""

import argparse
import base64
import hashlib
import json
from pathlib import Path

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import shape, utc_ns, uuid

DOMAIN = b"gpu-platform:nvidia-dra-claim:v1\0"
FIELDS = "claimUID podUID bootID deviceUUID pool device"


def _history(checkpoint, expected, public_key):
    """expected and public_key come from the approved claim and enrolled node."""
    shape(expected, FIELDS)
    for key in ("claimUID", "podUID", "bootID"):
        uuid(expected[key])
    if not expected["deviceUUID"].startswith("GPU-"):
        raise ValueError("FullGPURequired")
    uuid(expected["deviceUUID"][4:])
    if not all(isinstance(expected[k], str) and expected[k] for k in ("pool", "device")):
        raise ValueError("InvalidDevice")
    claim = expected["claimUID"]
    state = checkpoint["v2"]
    if state["nodeBootID"] != expected["bootID"]:
        raise ValueError("CurrentClaimOrBootChanged")
    history = checkpoint.get("gpuPlatformClaimLifecycles", {}).get(claim, {})
    verifier = Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_key))
    return history, verifier, (state.get("preparedClaims") or {})


def _event(signed, expected, key, phase, opening_hash=None):
    shape(signed, "body signature")
    if len(signed["body"]) > 8192 or len(signed["signature"]) != 88:
        raise ValueError("InvalidDRAEnvelope")
    raw = base64.b64decode(signed["body"], validate=True)
    signature = base64.b64decode(signed["signature"], validate=True)
    try:
        key.verify(signature, DOMAIN + raw)
    except InvalidSignature:
        raise ValueError("InvalidDRASignature") from None
    event = json.loads(raw)
    fields = FIELDS + " phase at" + (" preparedSignatureSHA" if opening_hash else "")
    shape(event, fields)
    if event["phase"] != phase or any(event[k] != v for k, v in expected.items()):
        raise ValueError("DRAClaimIdentityChanged")
    if opening_hash and event["preparedSignatureSHA"] != opening_hash:
        raise ValueError("DRAPreparedSignatureChanged")
    return event["at"], hashlib.sha256(signature).hexdigest()


def verify_prepared(checkpoint, expected, public_key):
    """Verify the opening against a current driver checkpoint before invocation."""
    history, key, claims = _history(checkpoint, expected, public_key)
    shape(history, "prepared")
    pc = claims.get(expected["claimUID"], {})
    if pc.get("checkpointState") != "PrepareCompleted":
        raise ValueError("ClaimNotPrepared")
    try:
        (pod,) = pc["status"]["reservedFor"]
        (result,) = pc["status"]["allocation"]["devices"]["results"]
        (group,) = pc["preparedDevices"]
        (device,) = group["devices"]
        gpu = device["gpu"]
        config = group["configState"]
        matches = (
            pod.get("apiGroup", "") == ""
            and pod["resource"] == "pods"
            and pod["uid"] == expected["podUID"]
            and result["driver"] == "gpu.nvidia.com"
            and not result.get("adminAccess")
            and result.get("shareID") is None
            and not result.get("consumedCapacity")
            and result["pool"] == gpu["device"]["PoolName"] == expected["pool"]
            and result["device"] == gpu["device"]["DeviceName"] == expected["device"]
            and gpu["device"].get("ShareID") is None
            and gpu["info"]["uuid"] == expected["deviceUUID"]
            and not any(
                config.get(k) for k in ("mpsControlDaemonID", "mpsApplied", "timeSliceApplied")
            )
        )
    except (KeyError, TypeError, ValueError, AttributeError):
        raise ValueError("CurrentAllocationInvalid") from None
    if not matches:
        raise ValueError("CurrentAllocationChanged")
    at, signature_hash = _event(history["prepared"], expected, key, "Prepared")
    utc_ns(at)
    return {"preparedAt": at, "preparedSignatureSHA": signature_hash}


def verify_interval(checkpoint, expected, public_key, *, prepared_signature_sha=None):
    history, key, claims = _history(checkpoint, expected, public_key)
    if expected["claimUID"] in claims:
        raise ValueError("CurrentClaimOrBootChanged")
    shape(history, "prepared unprepared")
    start, signature_hash = _event(history["prepared"], expected, key, "Prepared")
    if prepared_signature_sha is not None and signature_hash != prepared_signature_sha:
        raise ValueError("ObservedOpeningChanged")
    end, _ = _event(history["unprepared"], expected, key, "Unprepared", signature_hash)
    elapsed = utc_ns(end) - utc_ns(start)
    if elapsed < 0:
        raise ValueError("DRAClockRegressed")
    return {"preparedAt": start, "unpreparedAt": end, "durationNs": elapsed}


def checkpoint_proof(checkpoint, expected, public_key, *, prepared_signature_sha=None):
    """Export just this claim's originals after checking the complete local checkpoint."""
    if prepared_signature_sha is None:
        verify_prepared(checkpoint, expected, public_key)
    else:
        verify_interval(
            checkpoint, expected, public_key, prepared_signature_sha=prepared_signature_sha
        )
    return {
        "identity": expected,
        "events": checkpoint["gpuPlatformClaimLifecycles"][expected["claimUID"]],
    }


def verified_proof(proof, expected, public_key, *, closed):
    """Recheck a retained per-claim export with the independently enrolled identity."""
    shape(proof, "identity events")
    shape(expected, FIELDS)
    if proof["identity"] != expected:
        raise ValueError("DRAClaimIdentityChanged")
    events = proof["events"]
    shape(events, "prepared unprepared" if closed else "prepared")
    key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_key))
    first, pin = _event(events["prepared"], expected, key, "Prepared")
    begun = utc_ns(first)
    end = None
    if closed:
        last, _ = _event(events["unprepared"], expected, key, "Unprepared", pin)
        end = utc_ns(last)
        if end < begun:
            raise ValueError("DRAClockRegressed")
    return begun, end, pin


def same_opening(opening, terminal):
    """Both allocation snapshots have individually passed signature and scope validation."""
    return (
        digest(opening) == terminal["previous_hash"]
        and utc_ns(opening["observed_at"]) <= utc_ns(terminal["observed_at"])
        and opening["dra"]["identity"] == terminal["dra"]["identity"]
        and opening["dra"]["events"]["prepared"] == terminal["dra"]["events"]["prepared"]
        and opening["allocation"] == {**terminal["allocation"], "ended_at": None}
    )


def verify_snapshot_proof(value, public_key):
    """Verify the driver evidence inside a separately signed source allocation snapshot."""
    proof = value["dra"]
    shape(proof, "identity events")
    identity, events, allocation = proof["identity"], proof["events"], value["allocation"]
    shape(identity, FIELDS)
    opening = allocation["ended_at"] is None
    shape(events, "prepared" if opening else "prepared unprepared")
    if (
        identity["claimUID"] != value["session_id"]
        or identity["podUID"] != allocation["pod_uid"]
        or identity["bootID"] != allocation["boot_id"]
        or allocation["device_uuids"] != [identity["deviceUUID"]]
        or value["sequence"] != (1 if opening else 2)
        or not all(isinstance(identity[k], str) and identity[k] for k in ("pool", "device"))
    ):
        raise ValueError("DRAClaimIdentityChanged")
    begun, end, _ = verified_proof(proof, identity, public_key, closed=not opening)
    if not utc_ns(allocation["started_at"]) <= begun <= utc_ns(value["observed_at"]):
        raise ValueError("DRAOpeningOutsideAllocation")
    if end is not None and not end <= utc_ns(allocation["ended_at"]) <= utc_ns(
        value["observed_at"]
    ):
        raise ValueError("DRAReturnOutsideAllocation")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("expected_identity", type=Path)
    parser.add_argument("public_key", help="hex public key pinned to the node's DRA signer")
    parser.add_argument("--phase", choices=("prepared", "interval"), default="interval")
    parser.add_argument(
        "--prepared-signature-sha", help="opening digest retained before GPU invocation"
    )
    parser.add_argument(
        "--export-proof",
        action="store_true",
        help="emit driver originals for a signed allocation snapshot",
    )
    args = parser.parse_args()
    inputs = (
        json.loads(args.checkpoint.read_bytes()),
        json.loads(args.expected_identity.read_bytes()),
        args.public_key,
    )
    if args.phase == "prepared":
        if args.prepared_signature_sha is not None:
            parser.error("--prepared-signature-sha requires --phase interval")
        result = verify_prepared(*inputs)
    else:
        if args.export_proof and not args.prepared_signature_sha:
            parser.error("terminal export requires the previously observed opening digest")
        result = verify_interval(*inputs, prepared_signature_sha=args.prepared_signature_sha)
    if args.export_proof:
        result = checkpoint_proof(*inputs, prepared_signature_sha=args.prepared_signature_sha)
    print(json.dumps(result))
