"""Closed original GSP diagnostic transport through EXISTING observation domain.

Authenticated observer delivery is NOT attestation of the supplied native key,
complete S1 history, current allocation/generation, GPU end/fence or accounting.
No NRI callback/Configure/Synchronize is invented for this separate schema.
"""

from cryptography.exceptions import InvalidSignature

from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_dispatch as native
from gpu_platform_evidence import runtime_gsp_diagnostic as gsp
from gpu_platform_evidence.boundary_events import verify_signed
from gpu_platform_evidence.node_observation import require, sha, shape, uuid

SCHEMA = "gsp-diagnostic-projection-v1"
CHUNK_SCHEMA = "gsp-diagnostic-chunks-v1"
LARGE_CHUNK_SCHEMA = "gsp-diagnostic-chunks-v2"
LINK_CHUNK_SCHEMA = "gsp-diagnostic-chunks-v3"
CHUNK_SCHEMAS = frozenset({CHUNK_SCHEMA, LARGE_CHUNK_SCHEMA, LINK_CHUNK_SCHEMA})


def chunk_schema(mode):
    if mode in gsp.LINK_CHUNK_MODES:
        return LINK_CHUNK_SCHEMA
    return LARGE_CHUNK_SCHEMA if mode in gsp.LARGE_CHUNK_MODES else CHUNK_SCHEMA


KIND = "NativeDiagnostic"
FALSE = "native_key_attested native_history_complete physical_authority"


def record(projection, registered):
    shape(projection, "pod_uid scope journal_key record " + FALSE)
    require(all(projection[name] is False for name in FALSE.split()))
    uuid(projection["pod_uid"])
    require(projection["pod_uid"] in registered["pod_uids"])
    scope = projection["scope"]
    native.scope(scope)
    require(all(scope[k] == v for k, v in registered["registration"]["scope"].items()))
    sha(projection["journal_key"])
    try:
        body = verify_signed(projection["record"], projection["journal_key"], native.JOURNAL)
    except InvalidSignature:
        raise ValueError("InvalidNativeDiagnosticSignature") from None
    shape(
        body,
        "sequence previous_hash scope_hash observed_ns kind operation_id payload payload_sha256 accounting_eligible release_verified execution_enabled",
    )
    require(type(body["sequence"]) is int and 1 <= body["sequence"] <= native.MAX_RECORDS)
    sha(body["previous_hash"])
    require(body["scope_hash"] == digest(scope))
    require(type(body["observed_ns"]) is int and 0 < body["observed_ns"] < 2**63)
    require(type(body["kind"]) is str and body["kind"] in gsp.KINDS)
    require(
        all(
            body[k] is False
            for k in ("accounting_eligible", "release_verified", "execution_enabled")
        )
    )
    value, kind = body["payload"], body["kind"]
    gsp.base(value)
    require(body["payload_sha256"] == digest(value))
    require(body["operation_id"] == gsp.record_id(scope, kind, value))
    if kind == "GSPDiagnosticBegin":
        shape(value, gsp.BASE + " open_sha256 ready_sha256")
        sha(value["open_sha256"])
        sha(value["ready_sha256"])
    else:
        sha(value.get("begin_sha256"))
        if kind == "GSPDiagnosticReady":
            shape(value, gsp.BASE + " begin_sha256 links")
            gsp.links(value["links"], mode=value["mode"])
            require(not gsp.missed(value["links"]))
        elif kind == "GSPDiagnosticRead":
            shape(value, gsp.BASE + " begin_sha256")
        elif kind == "GSPDiagnosticRaw":
            gsp.raw_value(value)
        elif kind == "GSPDiagnosticEnd":
            shape(value, gsp.BASE + " begin_sha256 reason resources_closed links")
            require(value["reason"] in {"Planned", "ScopeLost", "ReadFailed", "OwnerLost", "Gap"})
            require(type(value["resources_closed"]) is bool)
            require(value["links"] == [] or type(value["links"]) is list)
            if value["links"]:
                gsp.links(value["links"], mode=value["mode"])
        else:
            shape(value, gsp.BASE + " begin_sha256 resources_closed")
            require(type(value["resources_closed"]) is bool)
    return body


def batch(value, registered):
    if (
        type(value) is dict
        and type(value.get("schema")) is str
        and value["schema"] in CHUNK_SCHEMAS
    ):
        from gpu_platform_evidence import gsp_observation_chunks

        return gsp_observation_chunks.batch(value, registered)
    # Observation.signed/verify supplies registration and outer byte bounds.
    shape(
        value,
        "schema session_id sequence rpc_stream previous_hash kind projection origin wire_preserved accounting_eligible release_verified execution_enabled",
    )
    require(value["schema"] == SCHEMA and value["kind"] == KIND)
    uuid(value["session_id"])
    require(type(value["sequence"]) is int and 1 <= value["sequence"] <= 6)
    sha(value["previous_hash"])
    require(value["rpc_stream"] is None and value["origin"] == "signed-native-journal")
    require(
        all(
            value[k] is False
            for k in (
                "wire_preserved",
                "accounting_eligible",
                "release_verified",
                "execution_enabled",
            )
        )
    )
    require(type(value["projection"]) is list and len(value["projection"]) == 1)
    body = record(value["projection"][0], registered)
    require(body["payload"]["mode"] not in gsp.LARGE_CHUNK_MODES)
    require(value["session_id"] == body["payload"]["capture_epoch"])


def prefix(rows, registered):
    """Validate bounded transported diagnostic order, NEVER original custody.

    Non-GSP S1 records can interleave: their omitted history is not certified.
    Consecutive native positions still MUST retain their exact original chain.
    """
    if (
        type(rows) is list
        and rows
        and type(rows[0]) is dict
        and type(rows[0].get("schema")) is str
        and rows[0].get("schema") in CHUNK_SCHEMAS
    ):
        from gpu_platform_evidence import gsp_observation_chunks

        return gsp_observation_chunks.prefix(rows, registered)
    require(type(rows) is list and 1 <= len(rows) <= 6)
    states, previous, head, identity = {}, None, "0" * 64, None
    for seq, row in enumerate(rows, 1):
        batch(row, registered)
        require(row["sequence"] == seq and row["previous_hash"] == head)
        item = row["projection"][0]
        fixed = {k: item[k] for k in ("scope", "journal_key", "pod_uid")}
        fixed["session_id"] = row["session_id"]
        require(identity is None or identity == fixed)
        identity = fixed
        body = item["record"]["body"]
        if previous is not None:
            require(body["sequence"] > previous["body"]["sequence"])
            if body["sequence"] == previous["body"]["sequence"] + 1:
                require(body["previous_hash"] == digest(previous))
        kind, value = body["kind"], body["payload"]
        if seq == 1:
            require(kind == "GSPDiagnosticBegin")
            states[value["mode"]] = {"begin": value}
        else:
            require(kind != "GSPDiagnosticBegin")
            gsp.continuation(kind, value, states)
        previous, head = item["record"], digest(row)
    (mode,) = states
    return states[mode]
