"""Signed allocation snapshots; never physical-release or accounting authority."""

import re
from datetime import datetime

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_lifecycle import Capability, NodeScope, SourceRegistration
from gpu_platform_evidence.node_observation import sha, shape, uuid

DOMAIN = b"gpu-platform:allocation-authority:v1\0"
ZERO = "0" * 64
MAX_BYTES = 32768
MAX_SEQUENCE = 10000


def check(value, reason="InvalidAllocationAuthority"):
    if not value:
        raise ValueError(reason)


def number(value, low=0, high=2**63 - 1):
    check(type(value) is int and low <= value <= high)


def timestamp(value):
    check(type(value) is str and value.endswith("+00:00"), "InvalidTimestamp")
    parsed = datetime.fromisoformat(value)
    offset = parsed.utcoffset()
    check(offset is not None and offset.total_seconds() == 0)


def registration(value):
    if isinstance(value, dict) and "dra_public_key" in value:
        scoped = "serving_scope" in value
        shape(
            value,
            "registration dra_public_key serving_scope"
            if scoped
            else "registration dra_public_key",
        )
        if scoped:
            shape(value["serving_scope"], "deployment_id scope_id")
            for identifier in value["serving_scope"].values():
                uuid(identifier)
        sha(value["dra_public_key"])
    else:
        shape(value, "registration")
    r = value["registration"]
    shape(
        r,
        "source_id epoch revision profile build_digest public_key principal scope authority_binding devices capabilities revoked",
    )
    if "dra_public_key" in value:
        check(
            value["dra_public_key"] != r["public_key"],
            "IndependentDRASignerRequired",
        )
    shape(r["scope"], "cluster_uid node_uid boot_id")
    check(
        r["profile"] == "allocation-authority-v1"
        and r["capabilities"] == ["allocation_authority"]
        and r["revoked"] is False
    )
    SourceRegistration(
        **{
            **r,
            "scope": NodeScope(**r["scope"]),
            "devices": tuple(r["devices"]),
            "capabilities": frozenset(Capability(x) for x in r["capabilities"]),
        }
    )
    check(len(canonical(value)) <= MAX_BYTES)


def allocation(a, registered, observed_at):
    shape(
        a,
        "rank allocation_id generation group_id attempt_id node_uid boot_id pod_uid container_id device_uuids gpu cpu memory started_at ended_at",
    )
    for key in ("allocation_id", "group_id", "attempt_id", "node_uid", "boot_id", "pod_uid"):
        uuid(a[key])
    number(a["rank"], 0, 1)
    number(a["generation"], 1)
    number(a["gpu"], 0, 256)
    number(a["cpu"], 1)
    number(a["memory"], 1)
    check(re.fullmatch(r"[a-f0-9]{64}", a["container_id"]) is not None)
    check(type(a["device_uuids"]) is list and len(a["device_uuids"]) <= 256)
    check(len(set(a["device_uuids"])) == len(a["device_uuids"]))
    check(a["gpu"] == len(a["device_uuids"]), "AllocationResourceMismatch")
    for device in a["device_uuids"]:
        check(device.startswith("GPU-"))
        uuid(device[4:])
    r = registered["registration"]
    check(
        a["node_uid"] == r["scope"]["node_uid"]
        and a["boot_id"] == r["scope"]["boot_id"]
        and set(a["device_uuids"]) <= set(r["devices"]),
        "AllocationOutsideSourceScope",
    )
    timestamp(a["started_at"])
    if a["ended_at"] is not None:
        timestamp(a["ended_at"])
        check(datetime.fromisoformat(a["ended_at"]) >= datetime.fromisoformat(a["started_at"]))
        check(datetime.fromisoformat(observed_at) >= datetime.fromisoformat(a["ended_at"]))
    check(datetime.fromisoformat(observed_at) >= datetime.fromisoformat(a["started_at"]))


def snapshot(value, registered):
    shape(
        value,
        "schema session_id sequence previous_hash observed_at allocation accounting_eligible release_verified execution_enabled"
        + (" dra" if "dra_public_key" in registered else ""),
    )
    check(value["schema"] == "allocation-authority-snapshot-v1")
    uuid(value["session_id"])
    number(value["sequence"], 1, MAX_SEQUENCE)
    sha(value["previous_hash"])
    timestamp(value["observed_at"])
    for flag in ("accounting_eligible", "release_verified", "execution_enabled"):
        check(value[flag] is False, "AuthorityEscalation")
    allocation(value["allocation"], registered, value["observed_at"])
    if "dra_public_key" in registered:
        from gpu_platform_evidence.dra_claim import verify_snapshot_proof

        verify_snapshot_proof(value, registered["dra_public_key"])
    check(len(canonical(value)) <= MAX_BYTES)


def signed(key, registered, value):
    registration(registered)
    snapshot(value, registered)
    r = registered["registration"]
    body = {
        "source_id": r["source_id"],
        "epoch": r["epoch"],
        "registration_revision": r["revision"],
        "registration_digest": digest(registered),
        "snapshot_hash": digest(value),
        "snapshot": value,
    }
    return {
        "body": body,
        "signature": Ed25519PrivateKey.from_private_bytes(bytes.fromhex(key))
        .sign(DOMAIN + canonical(body))
        .hex(),
    }


def verify(envelope, registered):
    registration(registered)
    shape(envelope, "body signature")
    body = envelope["body"]
    shape(
        body,
        "source_id epoch registration_revision registration_digest snapshot_hash snapshot",
    )
    r = registered["registration"]
    check(
        body["source_id"] == r["source_id"]
        and body["epoch"] == r["epoch"]
        and body["registration_revision"] == r["revision"]
        and body["registration_digest"] == digest(registered)
    )
    snapshot(body["snapshot"], registered)
    check(body["snapshot_hash"] == digest(body["snapshot"]))
    check(
        type(envelope["signature"]) is str and re.fullmatch(r"[a-f0-9]{128}", envelope["signature"])
    )
    check(len(canonical(envelope)) <= MAX_BYTES)
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(r["public_key"])).verify(
            bytes.fromhex(envelope["signature"]), DOMAIN + canonical(body)
        )
    except InvalidSignature as error:
        raise ValueError("InvalidAllocationAuthoritySignature") from error
    return body["snapshot"]
