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
NATIVE_OPERATIONS = frozenset({"create", "start", "kill", "delete"})
UNIT_ROLES = frozenset({"anchor", "timer", "helper"})
UNIT_CREATES = frozenset({"deadline-anchor", "deadline-timer"})
UNIT_STOPS = frozenset("deadline-stop-" + role for role in UNIT_ROLES)
UNIT_OPERATIONS = UNIT_CREATES | UNIT_STOPS | {"deadline-helper"}
OPERATIONS = NATIVE_OPERATIONS | UNIT_OPERATIONS


def invocations(value):
    require(type(value) is dict and value and value.keys() <= UNIT_ROLES)
    for pin in value.values():
        require(type(pin) is str and len(pin) == 32 and pin != "0" * 32)
        require(all(c in "0123456789abcdef" for c in pin))
    require(len(set(value.values())) == len(value))


def unique_unit_pins(operations, new):
    for operation, entry in operations.items():
        if operation in UNIT_OPERATIONS:
            for role, pin in entry["invocations"].items():
                require(all(pin != value or role == key for key, value in new.items()))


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
            require(type(payload) is dict and type(payload.get("operation")) is str)
            operation = payload["operation"]
            if operation in UNIT_OPERATIONS:
                require(operation != "deadline-helper")
                shape(payload, "operation target_sha256 plan_sha256 command_sha256")
                sha(payload["plan_sha256"])
                sha(payload["command_sha256"])
                require(
                    all(
                        e["plan_sha256"] == payload["plan_sha256"]
                        for k, e in operations.items()
                        if k in UNIT_OPERATIONS
                    )
                )
                if operation in UNIT_CREATES:
                    require(not operations.keys() & (NATIVE_OPERATIONS | UNIT_STOPS))
                    if operation == "deadline-timer":
                        require(operations.get("deadline-anchor", {}).get("exit_code") == 0)
                else:
                    role = operation.removeprefix("deadline-stop-")
                    owner = operations.get("deadline-" + role, {})
                    require(role in owner.get("invocations", {}))
            else:
                shape(payload, "operation target_sha256")
            require(
                payload["target_sha256"] == binding["target_sha256"]
                and op == operation_id(binding, operation)
            )
            require(operation not in operations)
            if operation in {"create", "start"}:
                require(not (operations.keys() & ({"kill", "delete"} | UNIT_STOPS)))
                if operations.keys() & UNIT_OPERATIONS:
                    require(
                        all(
                            operations.get("deadline-" + r, {}).get("exit_code") == 0
                            for r in ("anchor", "timer")
                        )
                    )
                if operation == "start":
                    require(operations.get("create", {}).get("exit_code") == 0)
            operations[operation] = {"operation_id": op, "exit_code": None}
            if operation in UNIT_OPERATIONS:
                operations[operation].update(
                    plan_sha256=payload["plan_sha256"],
                    command_sha256=payload["command_sha256"],
                    invocations={},
                )
        elif body["kind"] == "DeadlineHelper":
            shape(payload, "plan_sha256 invocations")
            sha(payload["plan_sha256"])
            invocations(payload["invocations"])
            require(set(payload["invocations"]) == {"helper"})
            unique_unit_pins(operations, payload["invocations"])
            require(
                op == operation_id(binding, "deadline-helper")
                and "deadline-helper" not in operations
            )
            owner = operations.get("deadline-timer", {})
            require(
                "timer" in owner.get("invocations", {})
                and owner["plan_sha256"] == payload["plan_sha256"]
            )
            operations["deadline-helper"] = {
                "operation_id": op,
                "exit_code": 0,
                "plan_sha256": payload["plan_sha256"],
                "invocations": payload["invocations"],
            }
        elif body["kind"] == "Observation":
            shape(payload, "operation invocations")
            operation = payload["operation"]
            require(operation in UNIT_CREATES and operation in operations)
            entry = operations[operation]
            require(
                entry["operation_id"] == op
                and not entry["invocations"]
                and entry["exit_code"] is None
            )
            invocations(payload["invocations"])
            unique_unit_pins(operations, payload["invocations"])
            require(set(payload["invocations"]) == {operation.removeprefix("deadline-")})
            entry["invocations"] = payload["invocations"]
        else:
            require(body["kind"] == "Receipt")
            require(type(payload) is dict and type(payload.get("operation")) is str)
            operation = payload["operation"]
            shape(
                payload,
                "operation exit_code invocations"
                if operation in UNIT_OPERATIONS
                else "operation exit_code",
            )
            require(type(operation) is str and operation in operations)
            entry = operations[operation]
            require(entry["operation_id"] == op and entry["exit_code"] is None)
            code = payload["exit_code"]
            require(type(code) is int and 0 <= code <= 255)
            if operation in UNIT_OPERATIONS:
                require(code == 0)
                invocations(payload["invocations"])
                if operation in UNIT_CREATES:
                    require(payload["invocations"] == entry["invocations"])
                else:
                    role = operation.removeprefix("deadline-stop-")
                    require(set(payload["invocations"]) == {role})
                    require(payload["invocations"] == operations["deadline-" + role]["invocations"])
                    entry["invocations"] = payload["invocations"]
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
