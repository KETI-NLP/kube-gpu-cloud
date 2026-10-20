"""Signed bounded observations. Never an allocation or release evidence domain."""

import re

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_lifecycle import Capability, NodeScope, SourceRegistration
from gpu_platform_evidence.node_observation import sha, shape, uuid

DOMAIN = b"gpu-platform:observation-projection:v1\0"
ZERO = "0" * 64
MAX_BYTES = 32768
MAX_SEQUENCE = 10000
KINDS = {
    "Configure",
    "Synchronize",
    "Create",
    "PostCreate",
    "Start",
    "PostStart",
    "Stop",
    "Remove",
    "Gap",
}
REASONS = {
    "RuntimeShutdown",
    "TransportWriteFailed",
    "TransportTimeout",
    "TransportEOF",
    "ProtocolOrSinkFailure",
    "SinkFailure",
    "LocalClose",
}


def check(value, reason="InvalidObservation"):
    if not value:
        raise ValueError(reason)


def number(value, low=0, high=2**63 - 1):
    check(type(value) is int and low <= value <= high)


def text(value, pattern, maximum):
    check(isinstance(value, str) and len(value) <= maximum and re.fullmatch(pattern, value))


def registration(value):
    shape(value, "registration pod_uids runtime_name runtime_version")
    r = value["registration"]
    shape(
        r,
        "source_id epoch revision profile build_digest public_key principal scope authority_binding devices capabilities revoked",
    )
    shape(r["scope"], "cluster_uid node_uid boot_id")
    check(
        r["profile"] == "nri-observation-v2"
        and r["capabilities"] == ["runtime_events"]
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
    check(type(value["pod_uids"]) is list and 0 < len(value["pod_uids"]) <= 64)
    check(len(set(value["pod_uids"])) == len(value["pod_uids"]))
    for uid in value["pod_uids"]:
        uuid(uid)
    for key in ("runtime_name", "runtime_version"):
        text(value[key], r"[a-zA-Z0-9][a-zA-Z0-9.+_-]*", 128)
    check(len(canonical(value)) <= MAX_BYTES)


def batch(value, registered):
    if type(value) is dict and value.get("schema") == "native-process-provenance-v1":
        from gpu_platform_evidence import native_process_observation

        native_process_observation.batch(value, registered)
        return
    if type(value) is dict and value.get("schema") in {
        "gsp-diagnostic-projection-v1",
        "gsp-diagnostic-chunks-v1",
        "gsp-diagnostic-chunks-v2",
        "gsp-diagnostic-chunks-v3",
    }:
        from gpu_platform_evidence import gsp_observation

        check(len(canonical(value)) <= MAX_BYTES)
        gsp_observation.batch(value, registered)
        return
    shape(
        value,
        "schema session_id sequence rpc_stream previous_hash kind projection origin wire_preserved accounting_eligible release_verified execution_enabled",
    )
    check(value["schema"] == "nri-projection-v1")
    uuid(value["session_id"])
    number(value["sequence"], 1, MAX_SEQUENCE)
    sha(value["previous_hash"])
    check(value["kind"] in KINDS)
    check(value["origin"] == ("reconcile" if value["kind"] == "Synchronize" else "callback"))
    for flag in ("wire_preserved", "accounting_eligible", "release_verified", "execution_enabled"):
        check(value[flag] is False)
    stream = value["rpc_stream"]
    if stream is not None:
        number(stream, 1, 2**32 - 1)
        check(stream % 2 == 1)
    else:
        check(value["kind"] == "Gap")
    parts = value["projection"]
    check(type(parts) is list and len(parts) <= 64 and len(canonical(value)) <= MAX_BYTES)
    if value["kind"] == "Configure":
        check(parts == [{k: registered[k] for k in ("runtime_name", "runtime_version")}])
    elif value["kind"] == "Gap":
        check(len(parts) == 1)
        shape(parts[0], "reason")
        check(parts[0]["reason"] in REASONS)
    else:
        check(value["kind"] == "Synchronize" or len(parts) <= 1)
        seen = set()
        for item in parts:
            shape(
                item,
                "pod container assessment" if value["kind"] == "Synchronize" else "pod container",
            )
            if value["kind"] == "Synchronize":
                check(item["assessment"] == "RecoveredUnproven")
            pod, container = item["pod"], item["container"]
            shape(pod, "id uid namespace name runtime_handler")
            shape(container, "id pod_sandbox_id name state created_at started_at finished_at")
            check(pod["uid"] in registered["pod_uids"])
            for key in ("id",):
                sha(pod[key])
                sha(container[key])
            check(container["pod_sandbox_id"] == pod["id"] and container["id"] not in seen)
            seen.add(container["id"])
            for key in ("namespace", "name"):
                text(pod[key], r"[a-z0-9][a-z0-9.-]*", 253)
            text(pod["runtime_handler"], r"[a-z0-9.-]*", 128)
            text(container["name"], r"[a-z0-9][a-z0-9-]*", 63)
            number(container["state"], 0, 4)
            for key in ("created_at", "started_at", "finished_at"):
                if container[key] is not None:
                    number(container[key], 1)


def signed(key, registered, value):
    registration(registered)
    batch(value, registered)
    r = registered["registration"]
    body = {
        "source_id": r["source_id"],
        "epoch": r["epoch"],
        "registration_revision": r["revision"],
        "registration_digest": digest(registered),
        "batch_hash": digest(value),
        "batch": value,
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
    shape(body, "source_id epoch registration_revision registration_digest batch_hash batch")
    r = registered["registration"]
    check(
        body["source_id"] == r["source_id"]
        and body["epoch"] == r["epoch"]
        and type(body["registration_revision"]) is int
        and body["registration_revision"] == r["revision"]
        and body["registration_digest"] == digest(registered)
    )
    batch(body["batch"], registered)
    check(body["batch_hash"] == digest(body["batch"]))
    text(envelope["signature"], r"[a-f0-9]{128}", 128)
    check(len(canonical(envelope)) <= MAX_BYTES)
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(r["public_key"])).verify(
            bytes.fromhex(envelope["signature"]), DOMAIN + canonical(body)
        )
    except InvalidSignature as error:
        raise ValueError("InvalidObservationSignature") from error
    return body["batch"]
