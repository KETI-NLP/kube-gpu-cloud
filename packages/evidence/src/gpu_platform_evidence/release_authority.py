"""Signed independent release facts; never a settlement decision by themselves."""

import re
from datetime import datetime

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_authority import allocation, number, timestamp
from gpu_platform_evidence.allocation_lifecycle import Capability, NodeScope, SourceRegistration
from gpu_platform_evidence.node_observation import sha, shape, uuid

DOMAIN = b"gpu-platform:release-authority:v1\0"
ZERO = "0" * 64
MAX_BYTES = 32768
MAX_SEQUENCE = 10000
PROFILES = {
    "launch_fence": "launch-fence-v1",
    "independent_deadline": "independent-deadline-v1",
    "physical_release": "physical-release-v1",
}
# Keep the legacy physical review policy unchanged. Intake support is NOT an
# automatic addition to any accepted settlement profile or producer registry.
REGISTRATION_PROFILES = {**PROFILES, "operational_release": "operational-release-v1"}


def check(value, reason="InvalidReleaseAuthority"):
    if not value:
        raise ValueError(reason)


def registration(value):
    shape(value, "registration")
    r = value["registration"]
    shape(
        r,
        "source_id epoch revision profile build_digest public_key principal scope authority_binding devices capabilities revoked",
    )
    shape(r["scope"], "cluster_uid node_uid boot_id")
    check(type(r["capabilities"]) is list and len(r["capabilities"]) == 1)
    capability = r["capabilities"][0]
    check(REGISTRATION_PROFILES.get(capability) == r["profile"] and r["revoked"] is False)
    SourceRegistration(
        **{
            **r,
            "scope": NodeScope(**r["scope"]),
            "devices": tuple(r["devices"]),
            "capabilities": frozenset({Capability(capability)}),
        }
    )
    check(len(canonical(value)) <= MAX_BYTES)


def fact(value, registered):
    shape(
        value,
        "schema session_id sequence previous_hash observed_at capability allocation evidence accounting_eligible release_verified settlement_authorized execution_enabled",
    )
    check(value["schema"] == "release-authority-fact-v1")
    uuid(value["session_id"])
    number(value["sequence"], 1, MAX_SEQUENCE)
    sha(value["previous_hash"])
    timestamp(value["observed_at"])
    capability = value["capability"]
    check(capability == registered["registration"]["capabilities"][0])
    for flag in (
        "accounting_eligible",
        "release_verified",
        "settlement_authorized",
        "execution_enabled",
    ):
        check(value[flag] is False, "AuthorityEscalation")
    allocation(value["allocation"], registered, value["observed_at"])
    a = value["allocation"]
    check(a["ended_at"] is not None, "OpenAllocation")
    e = value["evidence"]
    if capability == "launch_fence":
        shape(e, "fence_id fenced_at effective_until future_launch_fenced")
        sha(e["fence_id"])
        timestamp(e["fenced_at"])
        timestamp(e["effective_until"])
        check(
            e["future_launch_fenced"] is True
            and datetime.fromisoformat(a["ended_at"])
            <= datetime.fromisoformat(e["fenced_at"])
            <= datetime.fromisoformat(value["observed_at"])
            and datetime.fromisoformat(e["fenced_at"])
            <= datetime.fromisoformat(e["effective_until"])
        )
    elif capability == "independent_deadline":
        shape(e, "deadline_at verified_at deadline_verified")
        timestamp(e["deadline_at"])
        timestamp(e["verified_at"])
        check(
            e["deadline_verified"] is True
            and datetime.fromisoformat(a["started_at"]) < datetime.fromisoformat(e["deadline_at"])
            and datetime.fromisoformat(e["verified_at"])
            <= datetime.fromisoformat(value["observed_at"])
        )
    elif capability == "physical_release":
        shape(
            e,
            "released_at checked_at allocation_absent process_absent all_allocations_enumerated witness_accepted",
        )
        timestamp(e["released_at"])
        timestamp(e["checked_at"])
        check(
            e["released_at"] == a["ended_at"]
            and datetime.fromisoformat(e["released_at"])
            <= datetime.fromisoformat(e["checked_at"])
            <= datetime.fromisoformat(value["observed_at"])
            and all(
                e[name] is True
                for name in (
                    "allocation_absent",
                    "process_absent",
                    "all_allocations_enumerated",
                    "witness_accepted",
                )
            )
        )
    elif capability == "operational_release":
        from gpu_platform_evidence.operational_release import evidence

        evidence(e, a, value["observed_at"])
    else:
        check(False)
    check(len(canonical(value)) <= MAX_BYTES)


def signed(key, registered, value):
    registration(registered)
    fact(value, registered)
    r = registered["registration"]
    body = {
        "source_id": r["source_id"],
        "epoch": r["epoch"],
        "registration_revision": r["revision"],
        "registration_digest": digest(registered),
        "fact_hash": digest(value),
        "fact": value,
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
    shape(body, "source_id epoch registration_revision registration_digest fact_hash fact")
    r = registered["registration"]
    check(
        body["source_id"] == r["source_id"]
        and body["epoch"] == r["epoch"]
        and body["registration_revision"] == r["revision"]
        and body["registration_digest"] == digest(registered)
    )
    fact(body["fact"], registered)
    check(body["fact_hash"] == digest(body["fact"]))
    check(
        type(envelope["signature"]) is str and re.fullmatch(r"[a-f0-9]{128}", envelope["signature"])
    )
    check(len(canonical(envelope)) <= MAX_BYTES)
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(r["public_key"])).verify(
            bytes.fromhex(envelope["signature"]), DOMAIN + canonical(body)
        )
    except InvalidSignature as error:
        raise ValueError("InvalidReleaseAuthoritySignature") from error
    return body["fact"]
