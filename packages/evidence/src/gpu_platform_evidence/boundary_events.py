"""Synthetic allocation authority contract. Never usable for accounting or physical release."""

import re
from typing import Literal, TypedDict

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import ZERO, public_key, require, sha, shape, uuid

PROFILE = "synthetic-boundary-v1"
JOURNAL = b"gpu-platform:boundary-journal-fixture:v1\0"
EFFECT = b"gpu-platform:boundary-effect-fixture:v1\0"
FENCE = b"gpu-platform:boundary-fence-fixture:v1\0"
MAX_RAW = 16384
MAX_RECORDS = 10000
MAX_BYTES = 64 * 1024 * 1024


class SourceScope(TypedDict):
    profile: str
    source_id: str
    source_epoch: str
    cluster_uid: str
    node_uid: str
    boot_id: str
    authority_binding: str
    provider_public_key: str
    witness_public_key: str
    devices: list[str]


class Allocation(TypedDict):
    allocation_id: str
    group_id: str
    attempt_id: str
    rank: int
    pod_uid: str
    container_id: str
    generation: int
    device_uuid: str


class Intent(TypedDict):
    operation_id: str
    action: Literal["Open", "Revoke"]
    scope_hash: str
    allocation: Allocation


class EffectReceipt(TypedDict):
    effect: dict
    witness: dict | None


class BoundaryEvent(TypedDict):
    sequence: int
    previous_hash: str
    scope_hash: str
    observed_ns: int
    kind: Literal[
        "Prepare", "Revoke", "Dispatch", "Abandon", "Unresolved", "Receipt", "Gap", "SourceRevoked"
    ]
    operation_id: str | None
    payload: dict | str | None
    payload_sha256: str
    accounting_eligible: Literal[False]
    release_verified: Literal[False]
    execution_enabled: Literal[False]


def integer(value, minimum=0):
    require(type(value) is int and minimum <= value < 2**63)


def scope(value):
    shape(
        value,
        "profile source_id source_epoch cluster_uid node_uid boot_id authority_binding provider_public_key witness_public_key devices",
    )
    require(value["profile"] == PROFILE)
    for key in ("source_id", "source_epoch", "cluster_uid", "node_uid", "boot_id"):
        uuid(value[key])
    for key in ("authority_binding", "provider_public_key", "witness_public_key"):
        sha(value[key])
    require(value["provider_public_key"] != value["witness_public_key"])
    require(type(value["devices"]) is list and 0 < len(value["devices"]) <= 256)
    require(len(set(value["devices"])) == len(value["devices"]))
    for device in value["devices"]:
        require(isinstance(device, str) and device.startswith("GPU-"))
        uuid(device[4:])


def intent(value, binding):
    shape(value, "operation_id action scope_hash allocation")
    uuid(value["operation_id"])
    require(value["action"] in {"Open", "Revoke"} and value["scope_hash"] == digest(binding))
    a = value["allocation"]
    shape(a, "allocation_id group_id attempt_id rank pod_uid container_id generation device_uuid")
    for key in ("allocation_id", "group_id", "attempt_id", "pod_uid"):
        uuid(a[key])
    integer(a["rank"])
    integer(a["generation"])
    require(
        isinstance(a["container_id"], str)
        and re.fullmatch(r"containerd://[a-f0-9]{64}", a["container_id"]) is not None
    )
    require(a["device_uuid"] in binding["devices"])


def signed(key, domain, body):
    return {
        "body": body,
        "signature": Ed25519PrivateKey.from_private_bytes(bytes.fromhex(key))
        .sign(domain + canonical(body))
        .hex(),
    }


def verify_signed(value, key, domain):
    shape(value, "body signature")
    require(
        isinstance(value["signature"], str)
        and re.fullmatch(r"[a-f0-9]{128}", value["signature"]) is not None
    )
    Ed25519PublicKey.from_public_bytes(bytes.fromhex(key)).verify(
        bytes.fromhex(value["signature"]), domain + canonical(value["body"])
    )
    return value["body"]


def receipt(value, binding, request):
    require(len(canonical(value)) <= MAX_RAW)
    shape(value, "effect witness")
    body = verify_signed(value["effect"], binding["provider_public_key"], EFFECT)
    shape(body, "intent_hash source_sequence event_time_ns monotonic_ns clock outcome witness_hash")
    require(body["intent_hash"] == digest(request) and body["clock"] == "synthetic")
    for key in ("source_sequence", "event_time_ns", "monotonic_ns"):
        integer(body[key], 1)
    if request["action"] == "Open":
        require(
            body["outcome"] == "Granted"
            and value["witness"] is None
            and body["witness_hash"] is None
        )
    else:
        require(body["outcome"] == "Revoked" and body["witness_hash"] == digest(value["witness"]))
        witness = verify_signed(value["witness"], binding["witness_public_key"], FENCE)
        shape(witness, "intent_hash source_sequence event_time_ns monotonic_ns result")
        require(
            witness
            == {
                "intent_hash": digest(request),
                "source_sequence": body["source_sequence"],
                "event_time_ns": body["event_time_ns"],
                "monotonic_ns": body["monotonic_ns"],
                "result": "SyntheticFenced",
            }
        )
    return body


def replay(bundle, binding, journal_key, expected_head=None):
    """Replay is also admission control: invalid history cannot authorize another dispatch."""
    scope(binding)
    sha(journal_key)
    require(journal_key not in (binding["provider_public_key"], binding["witness_public_key"]))
    shape(bundle, "schema_version scope journal_key records")
    require(type(bundle["schema_version"]) is int and bundle["schema_version"] == 1)
    require(bundle["scope"] == binding and bundle["journal_key"] == journal_key)
    records = bundle["records"]
    require(
        type(records) is list
        and len(records) <= MAX_RECORDS
        and len(canonical(bundle)) <= MAX_BYTES
    )
    allocations: dict = {}
    operations: dict = {}
    receipts: dict = {}
    head, observed, tainted = ZERO, 0, False
    for number, record in enumerate(records, 1):
        body = verify_signed(record, journal_key, JOURNAL)
        shape(
            body,
            "sequence previous_hash scope_hash observed_ns kind operation_id payload payload_sha256 accounting_eligible release_verified execution_enabled",
        )
        require(
            type(body["sequence"]) is int
            and body["sequence"] == number
            and body["previous_hash"] == head
            and body["scope_hash"] == digest(binding)
        )
        integer(body["observed_ns"], 1)
        require(body["observed_ns"] >= observed)
        require(
            all(
                body[k] is False
                for k in ("accounting_eligible", "release_verified", "execution_enabled")
            )
        )
        kind, op, payload = body["kind"], body["operation_id"], body["payload"]
        require(body["payload_sha256"] == digest(payload))
        if kind in {"Gap", "SourceRevoked"}:
            reason = payload
            if isinstance(payload, dict):
                shape(payload, "reason raw_sha256 raw")
                require(kind == "Gap" and payload["reason"] in {"SourceInvalid", "ScopeChanged"})
                sha(payload["raw_sha256"])
                if payload["raw"] is not None:
                    require(
                        len(canonical(payload["raw"])) <= MAX_RAW
                        and digest(payload["raw"]) == payload["raw_sha256"]
                    )
                reason = payload["reason"]
            require(
                op is None
                and reason
                in {"SourceUnavailable", "SourceInvalid", "ScopeChanged", "OperatorDeclared"}
            )
            tainted = True
            for current in allocations.values():
                if current["state"] not in {"Closed", "Abandoned", "Prepared"}:
                    current["state"] = "Unknown"
        elif kind in {"Prepare", "Revoke"}:
            intent(payload, binding)
            require(op == payload["operation_id"] and op not in operations and not tainted)
            a = payload["allocation"]
            aid = a["allocation_id"]
            if kind == "Prepare":
                require(payload["action"] == "Open" and aid not in allocations)
                require(max(receipts, default=0) == len(receipts))
                require(
                    not any(
                        x["allocation"]["device_uuid"] == a["device_uuid"]
                        and x["state"] not in {"Closed", "Abandoned"}
                        for x in allocations.values()
                    )
                )
                allocations[aid] = {
                    "allocation": a,
                    "open": op,
                    "revoke": None,
                    "state": "Prepared",
                }
            else:
                require(payload["action"] == "Revoke" and aid in allocations)
                entry = allocations[aid]
                require(
                    entry["allocation"] == a
                    and entry["state"] not in {"Closed", "Abandoned"}
                    and entry["revoke"] is None
                    and operations[entry["open"]]["dispatched"]
                )
                entry["revoke"], entry["state"] = op, "Revoking"
            operations[op] = {"intent": payload, "dispatched": False, "receipt": None}
        else:
            require(op in operations)
            operation = operations[op]
            entry = allocations[operation["intent"]["allocation"]["allocation_id"]]
            if kind == "Dispatch":
                require(
                    payload is None
                    and not tainted
                    and not operation["dispatched"]
                    and entry["state"] not in {"Closed", "Abandoned"}
                )
                require(
                    operation["intent"]["action"] == "Revoke"
                    or max(receipts, default=0) == len(receipts)
                )
                operation["dispatched"] = True
                entry["state"] = "Unknown"
            elif kind == "Abandon":
                require(
                    payload is None and entry["state"] == "Prepared" and not operation["dispatched"]
                )
                entry["state"] = "Abandoned"
            elif kind == "Unresolved":
                require(
                    operation["dispatched"]
                    and operation["receipt"] is None
                    and payload in {"SourceUnavailable", "ReceiptAbsent"}
                )
            elif kind == "Receipt":
                require(operation["dispatched"] and operation["receipt"] is None)
                source = receipt(payload, binding, operation["intent"])
                require(source["event_time_ns"] <= body["observed_ns"])
                seq = source["source_sequence"]
                require(seq not in receipts)
                receipts[seq] = source
                ordered = [receipts[s] for s in sorted(receipts)]
                require(
                    all(
                        left["event_time_ns"] <= right["event_time_ns"]
                        and left["monotonic_ns"] < right["monotonic_ns"]
                        for left, right in zip(ordered, ordered[1:], strict=False)
                    )
                )
                operation["receipt"] = payload
                prefix = 0
                while prefix + 1 in receipts:
                    prefix += 1
                for current in allocations.values():
                    if current["state"] in {"Closed", "Abandoned"}:
                        continue
                    opened = operations[current["open"]]["receipt"]
                    closed = operations[current["revoke"]]["receipt"] if current["revoke"] else None
                    if opened and closed:
                        start, end = opened["effect"]["body"], closed["effect"]["body"]
                        require(start["source_sequence"] < end["source_sequence"])
                        if not tainted and end["source_sequence"] <= prefix:
                            current["state"] = "Closed"
                    elif (
                        opened
                        and not current["revoke"]
                        and not tainted
                        and opened["effect"]["body"]["source_sequence"] <= prefix
                    ):
                        current["state"] = "Open"
            else:
                raise ValueError("Unknown boundary event")
        head, observed = digest(record), body["observed_ns"]
    if expected_head is not None:
        require(head == expected_head)
    missing = max(receipts, default=0) - len(receipts)
    return {
        "profile": PROFILE,
        "head": head,
        "sequence": len(records),
        "observed_ns": observed,
        "tainted": tainted,
        "source_gap_count": missing,
        "allocations": allocations,
        "operations": operations,
        "accounting_eligible": False,
        "release_verified": False,
        "execution_enabled": False,
    }


def envelope(binding, key, records):
    return {
        "schema_version": 1,
        "scope": binding,
        "journal_key": public_key(key),
        "records": records,
    }
