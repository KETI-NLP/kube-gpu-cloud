"""Native CLI intent/result history, not a grant, source ACK or GPU release fact."""

from typing import cast

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.allocation_authority import registration, snapshot
from gpu_platform_evidence.boundary_events import envelope as envelope
from gpu_platform_evidence.boundary_events import signed as signed
from gpu_platform_evidence.boundary_events import verify_signed
from gpu_platform_evidence.node_observation import ZERO, require, sha, shape, uuid
from gpu_platform_evidence.runtime_gpu_process import PROFILE as GPU_PROCESS_PROFILE
from gpu_platform_evidence.runtime_gpu_process import snapshot as gpu_process_snapshot
from gpu_platform_evidence.runtime_sandbox_kernel import ANCHOR_PROFILE, anchor_snapshot
from gpu_platform_evidence.runtime_sandbox_kernel import snapshot as kernel_snapshot
from gpu_platform_evidence.runtime_sandbox_process import PROFILE as PROCESS_PROFILE
from gpu_platform_evidence.runtime_sandbox_process import snapshot as process_snapshot

PROFILE = "scoped-native-dispatch-v1"
JOURNAL = b"gpu-platform:scoped-native-dispatch:v1\0"
MAX_RECORDS = 10000
MAX_BYTES = 64 * 1024 * 1024
NATIVE_OPERATIONS = frozenset({"create", "start", "terminate", "kill", "delete"})
UNIT_ROLES = frozenset({"anchor", "timer", "helper"})
UNIT_CREATES = frozenset({"deadline-anchor", "deadline-timer"})
UNIT_STOPS = frozenset("deadline-stop-" + role for role in UNIT_ROLES)
UNIT_OPERATIONS = UNIT_CREATES | UNIT_STOPS | {"deadline-helper"}
DEVICE_OPERATIONS = frozenset({"device-allow", "device-deny"})
ALLOCATION_PUBLISH = "allocation-publish"
OPERATIONS = NATIVE_OPERATIONS | UNIT_OPERATIONS | DEVICE_OPERATIONS


def device_group(value):
    shape(value, "device inode owner mode")
    require(all(type(v) is int and v >= 0 for v in value.values()))
    require(value["inode"] > 0 and value["mode"] & 0o170000 == 0o040000)
    require(not value["mode"] & 0o022)


def device_program(value):
    shape(value, "program_id tag load_time_ns owner translated_bytes")
    require(type(value["program_id"]) is int and 0 < value["program_id"] < 2**32)
    require(type(value["tag"]) is str and len(value["tag"]) == 16)
    require(all(c in "0123456789abcdef" for c in value["tag"]))
    require(type(value["load_time_ns"]) is int and 0 < value["load_time_ns"] < 2**64)
    require(type(value["owner"]) is int and 0 <= value["owner"] < 2**32)
    require(type(value["translated_bytes"]) is int and 0 < value["translated_bytes"] <= 65536)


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


def allocation_record_id(binding, value):
    """An original raw record identity, not an allocation effect or authority."""
    return digest({"scope": binding, "operation": ALLOCATION_PUBLISH, "snapshot": digest(value)})


def kernel_record_id(binding, value):
    from gpu_platform_evidence.runtime_gpu_deadline_kernel import PROFILE as GPU_PROFILE

    kind = "GPUDeadlineKernel" if value.get("profile") == GPU_PROFILE else "SandboxDeadlineKernel"
    return digest({"scope": binding, "kind": kind, "snapshot": digest(value)})


def anchor_record_id(binding, value):
    from gpu_platform_evidence.runtime_gpu_deadline_kernel import ANCHOR_PROFILE as GPU_PROFILE

    kind = "GPUDeadlineAnchor" if value.get("profile") == GPU_PROFILE else "SandboxDeadlineAnchor"
    return digest({"scope": binding, "kind": kind, "snapshot": digest(value)})


def process_record_id(binding, value):
    kind = "GPUProcess" if value.get("profile") == GPU_PROCESS_PROFILE else "SandboxProcess"
    return digest({"scope": binding, "kind": kind, "snapshot": digest(value)})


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
    allocation_snapshots: list = []
    gpu_allocation_open = None
    gpu_allocation_close = None
    gpu_operating_policy = None
    gpu_claim_release_intent = None
    gpu_claim_release_result = None
    gpu_deadline_facts: list = []
    gpu_fence_facts: list = []
    gpu_physical_facts: list = []
    gpu_operational_facts: list = []
    gpu_driver_observations: list = []
    gsp_diagnostics: dict = {}
    gsp_relay_binding = None
    gpu_driver_capture_start = None
    gpu_driver_capture_ready = None
    gpu_driver_capture_pin_intent = None
    gpu_driver_capture_pins = None
    gpu_allocation_attempt = None
    gpu_kernel_boundary = None
    deadline_kernel = None
    deadline_anchor = None
    first_gpu_effect = None
    first_gpu_anchor = None
    sandbox_process = None
    gpu_process = None
    gpu_driver_process = None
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
        if body["kind"] in {
            "GPUKernelAttempt",
            "GPUKernelLink",
            "GPUKernelPinIntent",
            "GPUKernelPin",
            "GPUKernelProgram",
            "GPUKernelReady",
        }:
            from gpu_platform_evidence import runtime_gpu_boundary as boundary_contract

            require(op == boundary_contract.record_id(binding, body["kind"], payload))
            if body["kind"] == "GPUKernelAttempt":
                require(gpu_kernel_boundary is None and gpu_allocation_attempt is None)
                require(not allocation_snapshots)
                boundary_contract.attempt(payload, binding, operations)
                gpu_kernel_boundary = {"attempt": payload, "program": None, "ready": False}
            elif body["kind"] == "GPUKernelLink":
                require(gpu_kernel_boundary is not None)
                assert gpu_kernel_boundary is not None
                require(
                    gpu_kernel_boundary["program"] is None and "link" not in gpu_kernel_boundary
                )
                boundary_contract.link(payload, gpu_kernel_boundary["attempt"])
                gpu_kernel_boundary["link"] = payload
            elif body["kind"] in {"GPUKernelPinIntent", "GPUKernelPin"}:
                require(gpu_kernel_boundary is not None)
                assert gpu_kernel_boundary is not None
                require(gpu_kernel_boundary["program"] is None and "link" in gpu_kernel_boundary)
                original, original_link = (
                    gpu_kernel_boundary["attempt"],
                    gpu_kernel_boundary["link"],
                )
                if body["kind"] == "GPUKernelPinIntent":
                    require("pin_intent" not in gpu_kernel_boundary)
                    boundary_contract.pin_intent(payload, original, original_link)
                    gpu_kernel_boundary["pin_intent"] = payload
                else:
                    require(
                        "pin_intent" in gpu_kernel_boundary and "pin" not in gpu_kernel_boundary
                    )
                    boundary_contract.pinned(payload, original, original_link)
                    gpu_kernel_boundary["pin"] = payload
            else:
                require(gpu_kernel_boundary is not None)
                assert gpu_kernel_boundary is not None
                boundary_contract.program(payload, gpu_kernel_boundary["attempt"])
                require(
                    gpu_kernel_boundary["attempt"]["profile"]
                    not in {
                        boundary_contract.LINK_PROFILE,
                        boundary_contract.PIN_PROFILE,
                    }
                    or "link" in gpu_kernel_boundary
                )
                require(
                    gpu_kernel_boundary["attempt"]["profile"] != boundary_contract.PIN_PROFILE
                    or "pin" in gpu_kernel_boundary
                )
                if "link" in gpu_kernel_boundary:
                    require(gpu_kernel_boundary["link"]["program"] == payload["program"])
                require(not gpu_kernel_boundary["ready"])
                if body["kind"] == "GPUKernelProgram":
                    require(gpu_kernel_boundary["program"] is None)
                    gpu_kernel_boundary["program"] = payload["program"]
                else:
                    require(gpu_kernel_boundary["program"] == payload["program"])
                    gpu_kernel_boundary["ready"] = True
        elif body["kind"] in {"GPUDriverCapturePinIntent", "GPUDriverCapturePins"}:
            from gpu_platform_evidence import runtime_target_trace_pins as trace_pins

            require(gpu_allocation_attempt is None and first_gpu_effect is None)
            require(gpu_driver_capture_ready is None and not operations.keys() & UNIT_STOPS)
            require(op == trace_pins.record_id(binding, body["kind"], payload))
            if body["kind"] == "GPUDriverCapturePinIntent":
                require(gpu_driver_capture_pin_intent is None)
                trace_pins.validate_intent(
                    payload,
                    binding,
                    gpu_driver_capture_start,
                    deadline_kernel or deadline_anchor,
                    records[:number],
                    first_gpu_anchor,
                )
                gpu_driver_capture_pin_intent = payload
            else:
                require(gpu_driver_capture_pins is None)
                trace_pins.validate_known(payload, binding, gpu_driver_capture_pin_intent)
                gpu_driver_capture_pins = payload
        elif body["kind"] in {"GPUDriverCaptureStart", "GPUDriverCaptureReady"}:
            from gpu_platform_evidence import runtime_target_driver as target_driver

            require(gpu_allocation_attempt is None and first_gpu_effect is None)
            require(not operations.keys() & UNIT_STOPS)
            require(op == target_driver.capture_record_id(binding, body["kind"], payload))
            if body["kind"] == "GPUDriverCaptureStart":
                require(gpu_driver_capture_start is None and not gpu_driver_observations)
                target_driver.validate_start(
                    payload,
                    binding,
                    deadline_kernel or deadline_anchor,
                    records[:number],
                    first_gpu_anchor,
                )
                gpu_driver_capture_start = payload
            else:
                require(gpu_driver_capture_ready is None)
                target_driver.validate_ready(
                    payload,
                    binding,
                    gpu_driver_capture_start,
                    deadline_kernel or deadline_anchor,
                    records[:number],
                    first_gpu_anchor,
                    gpu_driver_capture_pins,
                )
                if gpu_driver_capture_pin_intent is not None:
                    require(payload["capture"] == gpu_driver_capture_pin_intent["capture"])
                gpu_driver_capture_ready = payload
        elif body["kind"] == "GPUOperatingPolicy":
            from gpu_platform_evidence import runtime_gpu_operating_policy as operating

            require(gpu_operating_policy is None and gpu_allocation_attempt is None)
            require(not allocation_snapshots and first_gpu_effect is None)
            operating.validate(payload, binding, journal_key, operations)
            require(op == operating.record_id(binding, payload))
            gpu_operating_policy = payload
        elif body["kind"] == "GPUAllocationAttempt":
            from gpu_platform_evidence import runtime_gpu_allocation as gpu_contract

            require(gpu_kernel_boundary is None or gpu_kernel_boundary["ready"])
            require(gpu_allocation_attempt is None and not allocation_snapshots)
            gpu_contract.validate_attempt(payload, binding, operations)
            if gpu_operating_policy is not None:
                from gpu_platform_evidence.runtime_gpu_operating_policy import matches_attempt

                matches_attempt(gpu_operating_policy, payload)
            if gpu_driver_capture_start is not None:
                require(gpu_driver_capture_ready is not None)
                identity = gpu_driver_capture_start["identity"]
                require(payload["creator_sha256"] == identity["creator_sha256"])
                require(payload["device_uuids"] == identity["device_uuids"])
            require(body["operation_id"] == gpu_contract.attempt_id(binding, payload))
            gpu_allocation_attempt = payload
        elif body["kind"] == "GPUAllocationOpen":
            from gpu_platform_evidence.runtime_gpu_allocation import record_id, validate

            require(gpu_allocation_open is None and not allocation_snapshots)
            require(gpu_allocation_attempt is not None)
            assert gpu_allocation_attempt is not None
            require(payload["intent_sha256"] == gpu_allocation_attempt["intent_sha256"])
            require(
                payload["boundary"]["creator_sha256"] == gpu_allocation_attempt["creator_sha256"]
            )
            require(
                payload["snapshot"]["allocation"]["device_uuids"]
                == gpu_allocation_attempt["device_uuids"]
            )
            validate(payload, binding, operations)
            if gpu_operating_policy is not None:
                require(payload["registered"] == gpu_operating_policy["allocation_source"])
            if gpu_driver_capture_ready is not None:
                capture = gpu_driver_capture_ready["capture"]
                require(capture["creator_sha256"] == payload["boundary"]["creator_sha256"])
                require(
                    capture["device_uuids"] == payload["snapshot"]["allocation"]["device_uuids"]
                )
                require(
                    {k: v for k, v in capture["cgroup"].items() if k != "group"}
                    == payload["cgroup"]
                )
            require(op == record_id(binding, payload))
            gpu_allocation_open = payload
        elif body["kind"] == "GPUAllocationClose":
            from gpu_platform_evidence.runtime_gpu_allocation import close_record_id, validate_close

            require(gpu_allocation_open is not None and gpu_allocation_close is None)
            require(bool(allocation_snapshots))
            assert gpu_allocation_open is not None
            from gpu_platform_evidence import runtime_gpu_operating_close as operating_close

            if payload["profile"] == operating_close.PROFILE:
                operating_close.validate(
                    payload,
                    binding,
                    operations,
                    gpu_allocation_open,
                    allocation_snapshots[-1]["snapshot"],
                    gpu_operating_policy,
                    deadline_kernel,
                )
            else:
                require(gpu_operating_policy is None)
                validate_close(
                    payload,
                    binding,
                    operations,
                    gpu_allocation_open,
                    allocation_snapshots[-1]["snapshot"],
                )
            original_end = payload["proof"].get("original_anchor")
            if original_end is not None and (deadline_kernel or deadline_anchor) is not None:
                require(original_end == (deadline_kernel or deadline_anchor))
            require(op == close_record_id(binding, payload))
            gpu_allocation_close = payload
        elif body["kind"] in {"SandboxProcess", "GPUProcess"}:
            gpu = body["kind"] == "GPUProcess"
            (gpu_process_snapshot if gpu else process_snapshot)(payload)
            require(sandbox_process is None and gpu_process is None)
            require(payload["target_sha256"] == binding["target_sha256"])
            require(payload["custody_sha256"] == binding["custody_sha256"])
            require(payload["process"]["boot_id"] == binding["boot_id"])
            require(op == process_record_id(binding, payload))
            owner = operations.get("create", {})
            require(owner.get("process_identity_required") is True and owner["exit_code"] is None)
            require(
                owner.get("process_identity_profile", PROCESS_PROFILE)
                == (GPU_PROCESS_PROFILE if gpu else PROCESS_PROFILE)
            )
            require(not operations.keys() & (NATIVE_OPERATIONS - {"create"}))
            if gpu:
                gpu_process = payload
            else:
                sandbox_process = payload
        elif body["kind"] == "GPUDriverProcess":
            from gpu_platform_evidence import runtime_gpu_process_observation as process_observation

            require(
                gpu_driver_process is None
                and not operations.keys() & (NATIVE_OPERATIONS - {"create"})
            )
            process_observation.validate(
                payload,
                binding,
                gpu_driver_capture_start,
                gpu_driver_capture_ready,
                gpu_process,
                operations.get("create"),
                deadline_kernel or deadline_anchor,
                diagnostics=gsp_diagnostics,
            )
            require(op == process_observation.record_id(binding, payload))
            gpu_driver_process = payload
        elif body["kind"] in {"SandboxDeadlineAnchor", "GPUDeadlineAnchor"}:
            from gpu_platform_evidence import runtime_gpu_deadline_kernel as gpu_deadline

            gpu = body["kind"] == "GPUDeadlineAnchor"
            (gpu_deadline.anchor_snapshot if gpu else anchor_snapshot)(payload)
            require(
                deadline_anchor is None and not operations.keys() & (NATIVE_OPERATIONS | UNIT_STOPS)
            )
            require(payload["target_sha256"] == binding["target_sha256"])
            require(payload["anchor"]["boot_id"] == binding["boot_id"])
            require(op == anchor_record_id(binding, payload))
            owner = operations.get("deadline-anchor", {})
            require(owner.get("kernel_identity_required") is True and owner["exit_code"] is None)
            require(
                owner.get("kernel_identity_profile", ANCHOR_PROFILE)
                == (gpu_deadline.ANCHOR_PROFILE if gpu else ANCHOR_PROFILE)
            )
            require(owner["plan_sha256"] == payload["plan_sha256"])
            require(owner["invocations"] == {"anchor": payload["service_invocation"]})
            deadline_anchor = payload
            if gpu:
                first_gpu_anchor = number
        elif body["kind"] in {"SandboxDeadlineKernel", "GPUDeadlineKernel"}:
            from gpu_platform_evidence import runtime_gpu_deadline_kernel as gpu_deadline

            gpu = body["kind"] == "GPUDeadlineKernel"
            profile = gpu_deadline.ANCHOR_PROFILE if gpu else ANCHOR_PROFILE
            (gpu_deadline.snapshot if gpu else kernel_snapshot)(payload)
            require(
                deadline_kernel is None and not operations.keys() & (NATIVE_OPERATIONS | UNIT_STOPS)
            )
            require(payload["target_sha256"] == binding["target_sha256"])
            require(payload["anchor"]["boot_id"] == binding["boot_id"])
            require(op == kernel_record_id(binding, payload))
            for role in ("anchor", "timer"):
                owner = operations.get("deadline-" + role, {})
                require(owner.get("kernel_identity_profile", ANCHOR_PROFILE) == profile)
                if role == "timer" and owner.get("kernel_identity_required") is True:
                    require(owner["exit_code"] is None and deadline_anchor is not None)
                    require(
                        {k: v for k, v in payload.items() if k != "timer_invocation"}
                        | {"profile": profile}
                        == deadline_anchor
                    )
                else:
                    require(owner.get("exit_code") == 0)
                require(owner["plan_sha256"] == payload["plan_sha256"])
                require(
                    owner["invocations"][role]
                    == payload["service_invocation" if role == "anchor" else "timer_invocation"]
                )
            deadline_kernel = payload
        elif body["kind"] == "GSPRelayBound":
            from gpu_platform_evidence import gsp_relay_binding as relay

            require(gsp_relay_binding is None and op == relay.record_id(binding, payload))
            relay.replay(
                payload,
                binding,
                journal_key,
                gpu_allocation_open,
                gpu_driver_capture_ready,
                operations,
                gsp_diagnostics,
            )
            gsp_relay_binding = payload
        elif type(body["kind"]) is str and body["kind"].startswith("GSPDiagnostic"):
            from gpu_platform_evidence import runtime_gsp_diagnostic as gsp

            require(body["kind"] in gsp.KINDS)
            require(op == gsp.record_id(binding, body["kind"], payload))
            gsp.replay_event(
                body["kind"],
                payload,
                binding,
                gpu_allocation_open,
                gpu_driver_capture_ready,
                operations,
                gsp_diagnostics,
            )
        elif body["kind"] == "GPUDriverObservation":
            from gpu_platform_evidence import runtime_rm_driver as rm_driver
            from gpu_platform_evidence import runtime_target_driver as target_driver

            require(type(payload) is dict)
            if "process_binding_sha256" in payload:
                require(gpu_driver_process is not None)
                require(payload["process_binding_sha256"] == digest(gpu_driver_process))
            elif (
                gpu_driver_process is not None and payload.get("profile") in target_driver.PROFILES
            ):
                require(False)  # Later observations cannot silently drop provenance.

            if (
                type(payload) is dict
                and type(payload.get("profile")) is str
                and payload["profile"] in target_driver.PROFILES
            ):
                target_driver.validate_record(
                    payload,
                    binding,
                    gpu_allocation_open,
                    deadline_kernel or deadline_anchor,
                    gpu_driver_observations,
                    records[:number],
                    first_gpu_effect,
                    first_gpu_anchor,
                )
                if gpu_driver_capture_start is not None:
                    require(gpu_driver_capture_ready is not None)
                    require(
                        payload["profile"]
                        == cast(dict, gpu_driver_capture_ready)["observation_profile"]
                    )
                    require(payload["capture"] == cast(dict, gpu_driver_capture_ready)["capture"])
            else:
                rm_driver.validate_record(payload, binding, gpu_allocation_open)
            require(op == rm_driver.record_id(binding, payload))
            require(all(rm_driver.record_id(binding, row) != op for row in gpu_driver_observations))
            gpu_driver_observations.append(payload)
        elif body["kind"] == "GPUDeadlineFact":
            from gpu_platform_evidence import runtime_gpu_deadline_fact as deadline_fact

            deadline_fact.validate(
                payload,
                binding,
                operations,
                gpu_allocation_open,
                gpu_allocation_close,
                deadline_kernel,
                gpu_deadline_facts[-1] if gpu_deadline_facts else None,
            )
            require(op == deadline_fact.record_id(binding, payload))
            gpu_deadline_facts.append(payload)
        elif body["kind"] == "GPULaunchFenceFact":
            from gpu_platform_evidence import runtime_gpu_fence_fact as fence_fact

            fence_fact.validate(
                payload,
                binding,
                operations,
                gpu_allocation_open,
                gpu_allocation_close,
                deadline_kernel,
                gpu_fence_facts[-1] if gpu_fence_facts else None,
            )
            require(op == fence_fact.record_id(binding, payload))
            gpu_fence_facts.append(payload)
        elif body["kind"] == "GPUOperationalReleaseFact":
            from gpu_platform_evidence import runtime_gpu_operational_fact as operating_fact

            operating_fact.validate(
                payload,
                binding,
                operations,
                gpu_allocation_open,
                gpu_allocation_close,
                deadline_kernel,
                gpu_operational_facts[-1] if gpu_operational_facts else None,
                operating_policy=gpu_operating_policy,
            )
            require(op == operating_fact.record_id(binding, payload))
            gpu_operational_facts.append(payload)
        elif body["kind"] == "GPUPhysicalReleaseFact":
            from gpu_platform_evidence import runtime_gpu_physical_fact as physical_fact

            require(gpu_operating_policy is None)
            physical_fact.validate(
                payload,
                binding,
                operations,
                gpu_allocation_open,
                gpu_allocation_close,
                deadline_kernel,
                gpu_physical_facts[-1] if gpu_physical_facts else None,
            )
            require(op == physical_fact.record_id(binding, payload))
            gpu_physical_facts.append(payload)
        elif body["kind"] == "GPUClaimReleaseIntent":
            from gpu_platform_evidence import runtime_gpu_claim_release as claim

            require(gpu_claim_release_intent is None)
            claim.validate_intent(
                payload,
                binding,
                gpu_allocation_open,
                gpu_allocation_close,
                gpu_deadline_facts,
                gpu_fence_facts,
                gpu_physical_facts,
                gpu_operational_facts,
            )
            require(op == claim.record_id(binding, body["kind"], payload))
            gpu_claim_release_intent = payload
        elif body["kind"] == "GPUClaimReleaseResult":
            from gpu_platform_evidence import runtime_gpu_claim_release as claim

            require(gpu_claim_release_result is None)
            claim.validate_result(payload, gpu_claim_release_intent)
            require(op == claim.record_id(binding, body["kind"], payload))
            gpu_claim_release_result = payload
        elif body["kind"] == "AllocationSnapshot":
            shape(payload, "target_sha256 registered snapshot")
            registered, value = payload["registered"], payload["snapshot"]
            registration(registered)
            snapshot(value, registered)
            require(payload["target_sha256"] == binding["target_sha256"])
            require(
                registered["registration"]["scope"]
                == {key: binding[key] for key in ("cluster_uid", "node_uid", "boot_id")}
            )
            require(op == allocation_record_id(binding, value))
            closed = value["allocation"]["ended_at"] is not None
            require(
                not closed
                or gpu_allocation_close is not None
                and value == gpu_allocation_close["snapshot"]
            )
            require(gpu_allocation_close is None or closed)
            if gpu_allocation_open is not None:
                require(registered == gpu_allocation_open["registered"])
                require(
                    {k: v for k, v in value["allocation"].items() if k != "ended_at"}
                    == {
                        k: v
                        for k, v in gpu_allocation_open["snapshot"]["allocation"].items()
                        if k != "ended_at"
                    }
                )
                if not allocation_snapshots:
                    require(value == gpu_allocation_open["snapshot"])
            if allocation_snapshots:
                old = allocation_snapshots[-1]
                require(registered == old["registered"])
                require(value["session_id"] == old["snapshot"]["session_id"])
                require(old["snapshot"]["allocation"]["ended_at"] is None)
                require(
                    {k: v for k, v in value["allocation"].items() if k != "ended_at"}
                    == {k: v for k, v in old["snapshot"]["allocation"].items() if k != "ended_at"}
                )
                require(value["sequence"] == old["snapshot"]["sequence"] + 1)
                require(value["previous_hash"] == digest(old["snapshot"]))
                # These are already supplied source timestamps, not journal
                # observed_ns or a replacement Open time after a retry.
                from datetime import datetime

                require(
                    datetime.fromisoformat(value["observed_at"])
                    >= datetime.fromisoformat(old["snapshot"]["observed_at"])
                )
            else:
                require(value["sequence"] == 1 and value["previous_hash"] == ZERO)
            allocation_snapshots.append(payload)
        elif body["kind"] == "Dispatch":
            require(type(payload) is dict and type(payload.get("operation")) is str)
            operation = payload["operation"]
            if gpu_operating_policy is not None:
                if operation == "device-allow":
                    require(gpu_allocation_attempt is not None)
                elif operation in {"create", "start"}:
                    require(gpu_allocation_open is not None)
            if gpu_driver_capture_start is not None and operation in {
                "device-allow",
                "create",
                "start",
            }:
                require(gpu_driver_capture_ready is not None)
            if operation in DEVICE_OPERATIONS | NATIVE_OPERATIONS and first_gpu_effect is None:
                first_gpu_effect = number
            if operation in DEVICE_OPERATIONS:
                shape(payload, "operation target_sha256 plan_sha256 policy_sha256 cgroup")
                sha(payload["plan_sha256"])
                sha(payload["policy_sha256"])
                device_group(payload["cgroup"])
                owner = operations.get("deadline-anchor", {})
                require(
                    owner.get("exit_code") == 0 and owner["plan_sha256"] == payload["plan_sha256"]
                )
                if operation == "device-allow":
                    require(
                        not operations.keys() & (NATIVE_OPERATIONS | UNIT_STOPS | {"device-deny"})
                    )
                else:
                    require(
                        payload["policy_sha256"]
                        == digest({"profile": "cgroup-character-device-policy/v1", "rules": []})
                    )
                    previous = operations.get("device-allow", {})
                    require(previous.get("cgroup") == payload["cgroup"])
                    require(previous.get("plan_sha256") == payload["plan_sha256"])
            elif operation in UNIT_OPERATIONS:
                require(operation != "deadline-helper")
                kernel_required = "kernel_identity_profile" in payload
                shape(
                    payload,
                    "operation target_sha256 plan_sha256 command_sha256"
                    + (" kernel_identity_profile" if kernel_required else ""),
                )
                if kernel_required:
                    from gpu_platform_evidence.runtime_gpu_deadline_kernel import (
                        ANCHOR_PROFILE as GPU_PROFILE,
                    )

                    require(
                        operation in UNIT_CREATES
                        and payload["kernel_identity_profile"] in {ANCHOR_PROFILE, GPU_PROFILE}
                    )
                if operation == "deadline-timer":
                    require(
                        kernel_required
                        == operations.get("deadline-anchor", {}).get(
                            "kernel_identity_required", False
                        )
                    )
                    if kernel_required:
                        require(
                            payload["kernel_identity_profile"]
                            == operations["deadline-anchor"].get(
                                "kernel_identity_profile", ANCHOR_PROFILE
                            )
                        )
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
                process_required = "process_identity_profile" in payload
                process_observation_required = "process_observation_profile" in payload
                shape(
                    payload,
                    "operation target_sha256"
                    + (" process_identity_profile" if process_required else "")
                    + (" process_observation_profile" if process_observation_required else ""),
                )
                if process_required:
                    require(
                        operation == "create"
                        and payload["process_identity_profile"]
                        in {PROCESS_PROFILE, GPU_PROCESS_PROFILE}
                    )
                if process_observation_required:
                    from gpu_platform_evidence import (
                        runtime_gpu_process_observation as process_policy,
                    )

                    require(operation == "create" and process_required)
                    require(payload["process_identity_profile"] == GPU_PROCESS_PROFILE)
                    require(
                        type(payload["process_observation_profile"]) is str
                        and payload["process_observation_profile"]
                        in {process_policy.PROFILE, process_policy.DERIVED_PROFILE}
                    )
                    if payload["process_observation_profile"] == process_policy.DERIVED_PROFILE:
                        require(
                            process_policy.intent_profile(gsp_diagnostics)
                            == process_policy.DERIVED_PROFILE
                        )
                    require(
                        gpu_driver_capture_start is not None
                        and gpu_driver_capture_ready is not None
                    )
            require(
                payload["target_sha256"] == binding["target_sha256"]
                and op == operation_id(binding, operation)
            )
            require(operation not in operations)
            if operation == "terminate":
                require(not operations.keys() & {"kill", "delete"})
            if operation in {"create", "start"}:
                require(
                    not (
                        operations.keys()
                        & ({"terminate", "kill", "delete", "device-deny"} | UNIT_STOPS)
                    )
                )
                if operations.keys() & DEVICE_OPERATIONS:
                    require(operations.get("device-allow", {}).get("exit_code") == 0)
                if operations.keys() & UNIT_OPERATIONS:
                    require(
                        all(
                            operations.get("deadline-" + r, {}).get("exit_code") == 0
                            for r in ("anchor", "timer")
                        )
                    )
                if operation == "start":
                    require(operations.get("create", {}).get("exit_code") == 0)
                    if operations["create"].get("process_identity_required") is True:
                        require(
                            gpu_process is not None
                            if operations["create"].get("process_identity_profile")
                            == GPU_PROCESS_PROFILE
                            else sandbox_process is not None
                        )
            operations[operation] = {"operation_id": op, "exit_code": None}
            if operation == "create" and process_required:
                operations[operation]["process_identity_required"] = True
                if payload["process_identity_profile"] == GPU_PROCESS_PROFILE:
                    operations[operation]["process_identity_profile"] = GPU_PROCESS_PROFILE
                if process_observation_required:
                    operations[operation]["process_observation_required"] = True
                    if payload["process_observation_profile"] == process_policy.DERIVED_PROFILE:
                        operations[operation]["process_observation_profile"] = (
                            process_policy.DERIVED_PROFILE
                        )
            if operation in DEVICE_OPERATIONS:
                operations[operation].update(
                    plan_sha256=payload["plan_sha256"],
                    policy_sha256=payload["policy_sha256"],
                    cgroup=payload["cgroup"],
                    program=None,
                )
            if operation in UNIT_OPERATIONS:
                operations[operation].update(
                    plan_sha256=payload["plan_sha256"],
                    command_sha256=payload["command_sha256"],
                    invocations={},
                )
                if kernel_required:
                    operations[operation]["kernel_identity_required"] = True
                    if payload["kernel_identity_profile"] != ANCHOR_PROFILE:
                        operations[operation]["kernel_identity_profile"] = payload[
                            "kernel_identity_profile"
                        ]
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
        elif body["kind"] == "DeviceProgram":
            shape(payload, "operation program")
            operation = payload["operation"]
            require(operation in DEVICE_OPERATIONS and operation in operations)
            entry = operations[operation]
            require(
                entry["operation_id"] == op
                and entry["exit_code"] is None
                and entry["program"] is None
            )
            device_program(payload["program"])
            require(payload["program"]["owner"] == entry["cgroup"]["owner"])
            require(
                all(
                    e.get("program", {}).get("program_id") != payload["program"]["program_id"]
                    for e in operations.values()
                    if e.get("program") is not None
                )
            )
            entry["program"] = payload["program"]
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
                "operation exit_code program"
                if operation in DEVICE_OPERATIONS
                else "operation exit_code invocations"
                if operation in UNIT_OPERATIONS
                else "operation exit_code",
            )
            require(type(operation) is str and operation in operations)
            entry = operations[operation]
            require(entry["operation_id"] == op and entry["exit_code"] is None)
            code = payload["exit_code"]
            require(type(code) is int and 0 <= code <= 255)
            if (
                operation == "create"
                and code == 0
                and entry.get("process_identity_required") is True
            ):
                require(
                    gpu_process is not None
                    if entry.get("process_identity_profile") == GPU_PROCESS_PROFILE
                    else sandbox_process is not None
                )
                if entry.get("process_observation_required") is True:
                    require(gpu_driver_process is not None)
            if operation in DEVICE_OPERATIONS:
                require(
                    code == 0
                    and entry["program"] is not None
                    and payload["program"] == entry["program"]
                )
            elif operation in UNIT_OPERATIONS:
                require(code == 0)
                invocations(payload["invocations"])
                if operation in UNIT_CREATES:
                    require(payload["invocations"] == entry["invocations"])
                    if entry.get("kernel_identity_required") is True:
                        require(
                            deadline_anchor is not None
                            if operation == "deadline-anchor"
                            else deadline_kernel is not None
                        )
                else:
                    role = operation.removeprefix("deadline-stop-")
                    require(set(payload["invocations"]) == {role})
                    require(payload["invocations"] == operations["deadline-" + role]["invocations"])
                    entry["invocations"] = payload["invocations"]
            entry["exit_code"] = code
        head, observed = digest(record), body["observed_ns"]
    if expected_head is not None:
        require(head == expected_head)
    result = {
        "profile": PROFILE,
        "head": head,
        "sequence": len(records),
        "observed_ns": observed,
        "operations": operations,
        "accounting_eligible": False,
        "release_verified": False,
        "execution_enabled": False,
    }
    # Preserve the exact legacy replay shape for journals without source raw.
    if gsp_diagnostics:
        result["gsp_diagnostics"] = gsp_diagnostics
    if gsp_relay_binding is not None:
        result["gsp_relay_binding"] = gsp_relay_binding
    if allocation_snapshots:
        result["allocation_snapshots"] = allocation_snapshots
    if gpu_allocation_open is not None:
        result["gpu_allocation_open"] = gpu_allocation_open
    if gpu_allocation_close is not None:
        result["gpu_allocation_close"] = gpu_allocation_close
    if gpu_operating_policy is not None:
        result["gpu_operating_policy"] = gpu_operating_policy
    if gpu_claim_release_intent is not None:
        result["gpu_claim_release_intent"] = gpu_claim_release_intent
    if gpu_claim_release_result is not None:
        result["gpu_claim_release_result"] = gpu_claim_release_result
    if gpu_deadline_facts:
        result["gpu_deadline_facts"] = gpu_deadline_facts
    if gpu_fence_facts:
        result["gpu_fence_facts"] = gpu_fence_facts
    if gpu_physical_facts:
        result["gpu_physical_facts"] = gpu_physical_facts
    if gpu_operational_facts:
        result["gpu_operational_facts"] = gpu_operational_facts
    if gpu_driver_observations:
        result["gpu_driver_observations"] = gpu_driver_observations
    if gpu_driver_capture_start is not None:
        result["gpu_driver_capture_start"] = gpu_driver_capture_start
    if gpu_driver_capture_ready is not None:
        result["gpu_driver_capture_ready"] = gpu_driver_capture_ready
    if gpu_driver_capture_pin_intent is not None:
        result["gpu_driver_capture_pin_intent"] = gpu_driver_capture_pin_intent
    if gpu_driver_capture_pins is not None:
        result["gpu_driver_capture_pins"] = gpu_driver_capture_pins
    if gpu_allocation_attempt is not None:
        result["gpu_allocation_attempt"] = gpu_allocation_attempt
    if gpu_kernel_boundary is not None:
        result["gpu_kernel_boundary"] = gpu_kernel_boundary
    if deadline_kernel is not None:
        result["deadline_kernel"] = deadline_kernel
    if deadline_anchor is not None:
        result["deadline_anchor"] = deadline_anchor
    if sandbox_process is not None:
        result["sandbox_process"] = sandbox_process
    if gpu_process is not None:
        result["gpu_process"] = gpu_process
    if gpu_driver_process is not None:
        result["gpu_driver_process"] = gpu_driver_process
    return result
