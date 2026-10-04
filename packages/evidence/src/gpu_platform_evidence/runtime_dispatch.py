"""Native CLI intent/result history, not a grant, source ACK or GPU release fact."""

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.boundary_events import envelope as envelope
from gpu_platform_evidence.boundary_events import signed as signed
from gpu_platform_evidence.boundary_events import verify_signed
from gpu_platform_evidence.node_observation import ZERO, require, sha, shape, uuid

PROFILE = "scoped-native-dispatch-v1"
JOURNAL = b"gpu-platform:scoped-native-dispatch:v1\0"
MAX_RECORDS = 10000
MAX_BYTES = 64 * 1024 * 1024
OPERATIONS = frozenset({"create", "start", "kill", "delete"})


def scope(value):
    shape(value, "profile target_sha256 custody_sha256 cluster_uid node_uid boot_id")
    require(value["profile"] == PROFILE)
    for name in ("target_sha256", "custody_sha256"):
        sha(value[name])
    for name in ("cluster_uid", "node_uid", "boot_id"):
        uuid(value[name])


def operation_id(binding, operation):
    require(type(operation) is str and operation in OPERATIONS)
    return digest({"scope": binding, "operation": operation})


def replay(bundle, binding, journal_key, expected_head=None):
    scope(binding)
    sha(journal_key)
    shape(bundle, "schema_version scope journal_key records")
    require(type(bundle["schema_version"]) is int and bundle["schema_version"] == 1)
    require(bundle["scope"] == binding and bundle["journal_key"] == journal_key)
    records = bundle["records"]
    require(
        type(records) is list
        and len(records) <= MAX_RECORDS
        and len(canonical(bundle)) <= MAX_BYTES
    )
    head, observed = ZERO, 0
    operations: dict = {}
    for number, record in enumerate(records, 1):
        body = verify_signed(record, journal_key, JOURNAL)
        shape(
            body,
            "sequence previous_hash scope_hash observed_ns kind operation_id payload payload_sha256 accounting_eligible release_verified execution_enabled",
        )
        require(type(body["sequence"]) is int and body["sequence"] == number)
        require(body["previous_hash"] == head and body["scope_hash"] == digest(binding))
        require(type(body["observed_ns"]) is int and 0 < body["observed_ns"] < 2**63)
        # Record order is the immutable sequence, not an execution grant from
        # wall-clock monotonicity. Absolute admission uses the live guard clock.
        require(
            all(
                body[k] is False
                for k in ("accounting_eligible", "release_verified", "execution_enabled")
            )
        )
        require(body["payload_sha256"] == digest(body["payload"]))
        payload, op = body["payload"], body["operation_id"]
        sha(op)
        if body["kind"] == "Dispatch":
            shape(payload, "operation target_sha256")
            operation = payload["operation"]
            require(
                payload["target_sha256"] == binding["target_sha256"]
                and op == operation_id(binding, operation)
            )
            require(operation not in operations)
            if operation in {"create", "start"}:
                require(not (operations.keys() & {"kill", "delete"}))
                if operation == "start":
                    require(operations.get("create", {}).get("exit_code") == 0)
            operations[operation] = {"operation_id": op, "exit_code": None}
        else:
            require(body["kind"] == "Receipt")
            shape(payload, "operation exit_code")
            operation = payload["operation"]
            require(type(operation) is str and operation in operations)
            entry = operations[operation]
            require(entry["operation_id"] == op and entry["exit_code"] is None)
            code = payload["exit_code"]
            require(type(code) is int and 0 <= code <= 255)
            entry["exit_code"] = code
        head, observed = digest(record), body["observed_ns"]
    if expected_head is not None:
        require(head == expected_head)
    return {
        "profile": PROFILE,
        "head": head,
        "sequence": len(records),
        "observed_ns": observed,
        "operations": operations,
        "accounting_eligible": False,
        "release_verified": False,
        "execution_enabled": False,
    }
