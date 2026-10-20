"""Bounded native-record fragmentation in the EXISTING observation domain.

Fragments have observer authentication only. Verify the exact reassembled native
signature/closed record BEFORE advancing its diagnostic FSM. Partial delivery
may advance the transport head, never native completeness or physical authority.
No new persistence, key, source, session adoption or accountant. Legacy v1
limits stay fixed; v2 exclusively carries the explicit 1024-call typed lane.
"""

import hashlib
import json

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import gsp_observation as original
from gpu_platform_evidence import runtime_dispatch as native
from gpu_platform_evidence import runtime_gsp_diagnostic as gsp
from gpu_platform_evidence.node_observation import require, sha, shape, uuid
from gpu_platform_evidence.observation import MAX_BYTES

CHUNK_BYTES = 8192
MAX_RECORD_BYTES = 196608
MAX_CHUNKS = MAX_RECORD_BYTES // CHUNK_BYTES
MAX_SEQUENCE = 5 + MAX_CHUNKS
LARGE_RECORD_BYTES = 524288
LARGE_CHUNKS = LARGE_RECORD_BYTES // CHUNK_BYTES
LARGE_SEQUENCE = 5 + LARGE_CHUNKS
LINK_RECORD_BYTES = 16384
# Begin/Read/Cleanup1 each, Ready/End2 each, Raw64. Legacy v1/v2 unchanged.
LINK_SEQUENCE = 7 + LARGE_CHUNKS
IDENTITY = "pod_uid scope journal_key"


def _limits(schema):
    require(type(schema) is str and schema in original.CHUNK_SCHEMAS)
    if schema == original.LINK_CHUNK_SCHEMA:
        return LARGE_RECORD_BYTES, LINK_SEQUENCE
    return (
        (LARGE_RECORD_BYTES, LARGE_SEQUENCE)
        if schema == original.LARGE_CHUNK_SCHEMA
        else (MAX_RECORD_BYTES, MAX_SEQUENCE)
    )


def _identity(item, registered, *, fragment):
    shape(item, IDENTITY + (" record_fragment " if fragment else " record ") + original.FALSE)
    require(all(item[name] is False for name in original.FALSE.split()))
    uuid(item["pod_uid"])
    require(item["pod_uid"] in registered["pod_uids"])
    native.scope(item["scope"])
    require(all(item["scope"][k] == v for k, v in registered["registration"]["scope"].items()))
    sha(item["journal_key"])


def _fragment(value, *, maximum=MAX_RECORD_BYTES):
    shape(value, "record_sha256 record_bytes offset data")
    sha(value["record_sha256"])
    total, offset, data = value["record_bytes"], value["offset"], value["data"]
    require(type(total) is int and CHUNK_BYTES < total <= maximum)
    require(type(offset) is int and 0 <= offset < total and offset % CHUNK_BYTES == 0)
    require(type(data) is str and len(data) == 2 * min(CHUNK_BYTES, total - offset))
    require(all(ch in "0123456789abcdef" for ch in data))


def pieces(projection, registered):
    """Deterministic copies of ALREADY committed signed native bytes only."""
    body = original.record(projection, registered)
    require(body["payload"]["mode"] in gsp.CHUNK_MODES)
    raw = canonical(projection["record"])
    maximum, _ = _limits(original.chunk_schema(body["payload"]["mode"]))
    require(len(raw) <= maximum)
    if len(raw) <= CHUNK_BYTES:
        return [projection]
    require(
        body["kind"] == "GSPDiagnosticRaw"
        or body["payload"]["mode"] in gsp.CLOSE_SPAN_MODES
        and body["kind"] in {"GSPDiagnosticReady", "GSPDiagnosticEnd"}
        and len(raw) <= LINK_RECORD_BYTES
    )
    metadata = {name: projection[name] for name in (*IDENTITY.split(), *original.FALSE.split())}
    hashed = hashlib.sha256(raw).hexdigest()
    return [
        metadata
        | dict(
            record_fragment=dict(
                record_sha256=hashed,
                record_bytes=len(raw),
                offset=offset,
                data=raw[offset : offset + CHUNK_BYTES].hex(),
            )
        )
        for offset in range(0, len(raw), CHUNK_BYTES)
    ]


def batch(value, registered):
    shape(
        value,
        "schema session_id sequence rpc_stream previous_hash kind projection origin wire_preserved accounting_eligible release_verified execution_enabled",
    )
    maximum, sequence_limit = _limits(value["schema"])
    require(value["kind"] == original.KIND)
    uuid(value["session_id"])
    require(type(value["sequence"]) is int and 1 <= value["sequence"] <= sequence_limit)
    sha(value["previous_hash"])
    require(value["rpc_stream"] is None and value["origin"] == "signed-native-journal")
    require(
        all(
            value[name] is False
            for name in (
                "wire_preserved",
                "accounting_eligible",
                "release_verified",
                "execution_enabled",
            )
        )
    )
    require(len(canonical(value)) <= MAX_BYTES)
    require(type(value["projection"]) is list and len(value["projection"]) == 1)
    item = value["projection"][0]
    require(type(item) is dict)
    fragment = "record_fragment" in item
    _identity(item, registered, fragment=fragment)
    if fragment:
        _fragment(item["record_fragment"], maximum=maximum)
    else:
        body = original.record(item, registered)
        require(body["payload"]["mode"] in gsp.CHUNK_MODES)
        require(value["schema"] == original.chunk_schema(body["payload"]["mode"]))
        require(value["session_id"] == body["payload"]["capture_epoch"])
        require(len(canonical(item["record"])) <= CHUNK_BYTES)


def prefix(rows, registered):
    require(type(rows) is list and len(rows) >= 1 and type(rows[0]) is dict)
    schema = rows[0].get("schema")
    _, sequence_limit = _limits(schema)
    require(len(rows) <= sequence_limit)
    states: dict[str, dict] = {}
    previous, head, identity = None, "0" * 64, None
    pending, material = None, bytearray()
    mode = ""  # No session mode before the original signed Begin; cannot match a state.
    for sequence, row in enumerate(rows, 1):
        batch(row, registered)
        require(row["schema"] == schema)
        require(row["sequence"] == sequence and row["previous_hash"] == head)
        item = row["projection"][0]
        fixed = {name: item[name] for name in IDENTITY.split()} | dict(session_id=row["session_id"])
        require(identity is None or identity == fixed)
        identity, head = fixed, digest(row)
        if "record_fragment" in item:
            entry = states.get(mode)
            allowed = _fragment_kinds(mode, entry)
            require(bool(allowed))
            fragment = item["record_fragment"]
            if "GSPDiagnosticRaw" not in allowed:
                require(fragment["record_bytes"] <= LINK_RECORD_BYTES)
            meta = {name: fragment[name] for name in ("record_sha256", "record_bytes")}
            require(pending is None or pending == meta)
            pending = meta
            require(fragment["offset"] == len(material))
            material.extend(bytes.fromhex(fragment["data"]))
            if len(material) < fragment["record_bytes"]:
                continue
            require(len(material) == fragment["record_bytes"])
            require(hashlib.sha256(material).hexdigest() == fragment["record_sha256"])
            record = json.loads(bytes(material))
            require(canonical(record) == bytes(material))  # no alternate/duplicate-key JSON
            projection = {name: item[name] for name in (*IDENTITY.split(), *original.FALSE.split())}
            projection["record"] = record
            body = original.record(
                projection, registered
            )  # WHOLE original signature, once complete
            require(body["kind"] in allowed and body["payload"]["mode"] == mode)
            require(body["kind"] == "GSPDiagnosticRaw" or len(material) <= LINK_RECORD_BYTES)
            require(row["session_id"] == body["payload"]["capture_epoch"])
            pending, material = None, bytearray()
        else:
            require(pending is None)
            record = item["record"]
            body = record["body"]
        if previous is not None:
            require(body["sequence"] > previous["body"]["sequence"])
            if body["sequence"] == previous["body"]["sequence"] + 1:
                require(body["previous_hash"] == digest(previous))
        kind, payload = body["kind"], body["payload"]
        if not states:
            require(kind == "GSPDiagnosticBegin")
            mode = payload["mode"]
            require(mode in gsp.CHUNK_MODES)
            require(schema == original.chunk_schema(mode))
            states[mode] = {"begin": payload}
        else:
            require(kind != "GSPDiagnosticBegin")
            gsp.continuation(kind, payload, states)
        previous = record
    require(mode in states)
    result = dict(states[mode])
    if pending is not None:
        result["transport_pending"] = pending | dict(received_bytes=len(material))
    return result


def _fragment_kinds(mode, entry):
    """Partial bytes advance transport only, never Ready/Raw/End native state."""
    if entry is None or "end" in entry:
        return frozenset()
    if mode not in gsp.CLOSE_SPAN_MODES:
        return (
            frozenset({"GSPDiagnosticRaw"})
            if "read" in entry and "raw" not in entry
            else frozenset()
        )
    if "ready" not in entry:
        return frozenset({"GSPDiagnosticReady", "GSPDiagnosticEnd"})
    if "read" in entry and "raw" not in entry:
        return frozenset({"GSPDiagnosticRaw", "GSPDiagnosticEnd"})
    return frozenset({"GSPDiagnosticEnd"})
