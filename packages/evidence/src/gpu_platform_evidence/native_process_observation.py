"""Original signed user/capture/source references in the observation domain.

The original publisher replays full S1. A receiver verifies only these three
signed records, NOT omitted capture/intent history or custody of the supplied key.
Delivery, a closed transport session and an ACK never grant execution/release.
"""

from uuid import UUID

from cryptography.exceptions import InvalidSignature

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import gsp_relay_binding as relay
from gpu_platform_evidence import runtime_dispatch as native
from gpu_platform_evidence import runtime_gpu_process_observation as binding
from gpu_platform_evidence import runtime_gsp_diagnostic as gsp
from gpu_platform_evidence.boundary_events import verify_signed
from gpu_platform_evidence.node_observation import require, sha, shape, uuid
from gpu_platform_evidence.runtime_gpu_process import snapshot

SCHEMA = "native-process-provenance-v1"
KIND = "NativeDiagnostic"
FALSE = "native_key_attested native_history_complete physical_authority"


def session_id(projection):
    # Independent of receipt time, process liveness and later journal growth.
    return str(UUID(hex=digest(projection)[:32], version=5))


def _record(record, scope, key, kind):
    try:
        body = verify_signed(record, key, native.JOURNAL)
    except InvalidSignature:
        raise ValueError("InvalidNativeProcessSignature") from None
    shape(
        body,
        "sequence previous_hash scope_hash observed_ns kind operation_id payload payload_sha256 "
        "accounting_eligible release_verified execution_enabled",
    )
    require(body["kind"] == kind and body["scope_hash"] == digest(scope))
    require(type(body["sequence"]) is int and 1 <= body["sequence"] <= native.MAX_RECORDS)
    require(type(body["observed_ns"]) is int and 0 < body["observed_ns"] < 2**63)
    sha(body["previous_hash"])
    require(body["payload_sha256"] == digest(body["payload"]))
    require(
        all(
            body[n] is False
            for n in ("accounting_eligible", "release_verified", "execution_enabled")
        )
    )
    return body


def projection(value, registered):
    shape(value, "pod_uid scope journal_key policy process binding " + FALSE)
    require(all(value[n] is False for n in FALSE.split()))
    uuid(value["pod_uid"])
    require(value["pod_uid"] in registered["pod_uids"])
    scope, key = value["scope"], value["journal_key"]
    native.scope(scope)
    sha(key)
    require(key != registered["registration"]["public_key"])
    require(all(scope[k] == v for k, v in registered["registration"]["scope"].items()))
    policy = _record(value["policy"], scope, key, relay.KIND)
    delivery = policy["payload"]
    shape(
        delivery,
        "profile scope_sha256 open_sha256 ready_sha256 pod_uid registration outbox destination "
        + gsp.FALSE,
    )
    require(delivery["profile"] == relay.PROFILE and delivery["scope_sha256"] == digest(scope))
    require(all(delivery[n] is False for n in gsp.FALSE.split()))
    require(delivery["registration"] == registered and delivery["pod_uid"] == value["pod_uid"])
    for n in ("open_sha256", "ready_sha256"):
        sha(delivery[n])
    relay.outbox(delivery["outbox"])
    relay.destination(delivery["destination"])
    require(policy["operation_id"] == relay.record_id(scope, delivery))
    p = _record(value["process"], scope, key, "GPUProcess")
    b = _record(value["binding"], scope, key, binding.KIND)
    snapshot(p["payload"])
    require(p["payload"]["target_sha256"] == scope["target_sha256"])
    require(p["payload"]["custody_sha256"] == scope["custody_sha256"])
    require(p["payload"]["process"]["boot_id"] == scope["boot_id"])
    require(p["operation_id"] == native.process_record_id(scope, p["payload"]))
    require(b["sequence"] > p["sequence"])
    if b["sequence"] == p["sequence"] + 1:
        require(b["previous_hash"] == digest(value["process"]))
    require(b["observed_ns"] >= p["observed_ns"])
    require(policy["sequence"] < p["sequence"] and policy["observed_ns"] <= p["observed_ns"])
    payload = b["payload"]
    shape(
        payload,
        "profile target_sha256 capture_start_sha256 capture_ready_sha256 process_sha256 "
        + binding.FALSE
        + (" task_window" if "task_window" in payload else ""),
    )
    require(
        type(payload["profile"]) is str
        and payload["profile"] in {binding.PROFILE, binding.DERIVED_PROFILE}
        and payload["target_sha256"] == scope["target_sha256"]
    )
    require(all(payload[n] is False for n in binding.FALSE.split()))
    for n in ("capture_start_sha256", "capture_ready_sha256", "process_sha256"):
        sha(payload[n])
    require(payload["process_sha256"] == digest(p["payload"]))
    require(payload["capture_ready_sha256"] == delivery["ready_sha256"])
    require(b["operation_id"] == binding.record_id(scope, payload))
    if "task_window" in payload:
        from gpu_platform_evidence.runtime_task_process_window import (
            DERIVED_LINEAGE_PROFILE,
            window,
        )

        window(payload["task_window"])  # Full publisher S1 checks the omitted Begin/Ready.
        require(
            (payload["profile"] == binding.DERIVED_PROFILE)
            == (payload["task_window"]["profile"] == DERIVED_LINEAGE_PROFILE)
        )
        if "origin_task" in payload["task_window"]:
            pid = p["payload"]["process"]["pid"]
            require(payload["task_window"]["origin_task"]["worker"] == pid << 32 | pid)
    if payload["profile"] == binding.DERIVED_PROFILE:
        require(type(payload.get("task_window")) is dict)
    return payload


def batch(value, registered):
    from gpu_platform_evidence.observation import MAX_BYTES

    shape(
        value,
        "schema session_id sequence rpc_stream previous_hash kind projection origin wire_preserved accounting_eligible release_verified execution_enabled",
    )
    require(value["schema"] == SCHEMA and value["kind"] == KIND)
    require(type(value["sequence"]) is int and value["sequence"] == 1)
    require(value["previous_hash"] == "0" * 64 and value["rpc_stream"] is None)
    require(value["origin"] == "signed-native-journal")
    require(
        all(
            value[n] is False
            for n in (
                "wire_preserved",
                "accounting_eligible",
                "release_verified",
                "execution_enabled",
            )
        )
    )
    require(type(value["projection"]) is list and len(value["projection"]) == 1)
    require(len(canonical(value)) <= MAX_BYTES)
    item = value["projection"][0]
    projection(item, registered)
    require(value["session_id"] == session_id(item))


def prefix(rows, registered):
    require(type(rows) is list and len(rows) == 1)
    batch(rows[0], registered)
    return {"process_provenance": rows[0]["projection"][0]["binding"]["body"]["payload"]}


def rows(bundle, pod_uid, registered):
    """Called after full original S1 replay, without editing or signing its bytes.

    Use only the existing prospective source/destination binding. Historical
    unbound journals cannot be retrofitted into a new delivery policy.
    """
    state = native.replay(bundle, bundle["scope"], bundle["journal_key"])
    if "gpu_driver_process" not in state:
        return {}
    policy = state.get("gsp_relay_binding")
    if policy is None:
        return {}  # Independent old diagnostics remain copyable, without retrofitting.
    require(policy["registration"] == registered)
    require(policy["pod_uid"] == pod_uid)
    records = {
        r["body"]["kind"]: r
        for r in bundle["records"]
        if r["body"]["kind"] in {relay.KIND, "GPUProcess", binding.KIND}
    }
    item = dict(
        pod_uid=pod_uid,
        scope=bundle["scope"],
        journal_key=bundle["journal_key"],
        policy=records[relay.KIND],
        process=records["GPUProcess"],
        binding=records[binding.KIND],
        **{n: False for n in FALSE.split()},
    )
    sid = session_id(item)
    row = dict(
        schema=SCHEMA,
        session_id=sid,
        sequence=1,
        previous_hash="0" * 64,
        kind=KIND,
        rpc_stream=None,
        projection=[item],
        origin="signed-native-journal",
        wire_preserved=False,
        accounting_eligible=False,
        release_verified=False,
        execution_enabled=False,
    )
    batch(row, registered)
    return {sid: [row]}
