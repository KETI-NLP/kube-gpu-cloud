"""Committed public copy prefixes on original native/task generations.

Do not pair TX/RX by sequence/handles: original queue incarnation and firmware
consumer recognition remain unproven. No opaque command becomes a Core query.
"""

import struct
from dataclasses import dataclass, field

from gpu_platform_evidence.runtime_gsp_diagnostic import (
    CLIENT_CONTEXT_MODE,
    CONTROL_COPY_MODE,
    frame_sizes,
)

from gpu_platform_agent import rm_client_context_decode as context
from gpu_platform_agent import rm_control_copy_program as program
from gpu_platform_agent.runtime_rm_cleanup_probe import check


@dataclass(frozen=True, repr=False)
class Copy:
    generation: tuple[str, int]
    invocation: tuple[str, int]
    task_generation: tuple[str, int]
    direction: str
    copied_prefix_bytes: int
    control_header_observed: bool
    original_control_scalars_match: bool
    control_status: int | None
    wire_params_size: int | None
    original_params_size: int | None
    rmapi_rpc_flags: int | None
    reserved_was_zero: bool | None
    unresolved: tuple[str, ...]
    payload_identity_verified: bool = field(default=False, init=False)
    queue_incarnation_verified: bool = field(default=False, init=False)
    reply_consumer_verified: bool = field(default=False, init=False)
    firmware_completion_verified: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class UnboundEntry:
    generation: tuple[str, int]
    task_generation: tuple[str, int]
    direction: str
    native_invocation_unobserved: bool = field(default=True, init=False)
    return_or_completion_verified: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class Inventory:
    original: context.Inventory = field(repr=False)
    copies: tuple[Copy, ...]
    unbound_entries: tuple[UnboundEntry, ...]
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current):
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] == CONTROL_COPY_MODE)
    frames = projection["frames"]
    check(type(frames) is tuple and all(type(f) is bytes for f in frames))
    check(tuple(map(len, frames)) == frame_sizes(CONTROL_COPY_MODE))
    original = context.decode(
        dict(mode=CLIENT_CONTEXT_MODE, frames=frames[:24], status=projection["status"]),
        scope,
        current=current,
    )
    tasks = original.original.original.original.original.lineage.tasks
    native = tasks.allocations.native
    bindings = {r.invocation: r.task_generation for r in tasks.invocations}
    check(frames[24][:64] == frames[24][64:])
    head = struct.unpack("<8Q", frames[24][:64])
    count, completed, _, clock, errors, opened, _, _ = head
    check(count == completed <= program.LIMIT and clock == 2 * count)
    check(head[2] == errors == opened == head[6] == 0)
    unbound_count = head[7]
    check(unbound_count <= program.LIMIT)
    check(
        frames[26][unbound_count * program.UNBOUND_BYTES :]
        == bytes((program.LIMIT - unbound_count) * program.UNBOUND_BYTES)
    )
    unbound = []
    for i in range(unbound_count):
        worker, task_id, direction = struct.unpack_from(
            "<Q2I", frames[26], i * program.UNBOUND_BYTES
        )
        check(0 < task_id <= len(tasks.tasks) and direction in {program.TX, program.RX})
        task = tasks.tasks[task_id - 1]
        check(task.worker == worker)
        unbound.append(
            UnboundEntry(
                (scope.capture_epoch, i + 1),
                task.generation,
                "tx" if direction == program.TX else "rx",
            )
        )
    check(
        frames[25][count * program.RECORD_BYTES :]
        == bytes((program.LIMIT - count) * program.RECORD_BYTES)
    )
    copies: list[Copy] = []
    events: set[int] = set()
    intervals: dict[int, list[tuple[int, int]]] = {}
    for i in range(count):
        raw = frames[25][i * program.RECORD_BYTES : (i + 1) * program.RECORD_BYTES]
        seq, call_id, worker, task_id, length, flags, begin, end, phase = struct.unpack_from(
            "<4Q2I3Q", raw
        )
        check(seq == i + 1 and phase == 2 and 0 < begin < end <= clock)
        check(begin not in events and end not in events)
        events.update((begin, end))
        check(flags & 3 in {program.TX, program.RX} and flags & ~255 == 0)
        check(flags & (program.MISMATCH | program.BIND_LOST) == 0)
        check(0 < call_id <= len(native.calls) and 0 < task_id <= len(tasks.tasks))
        call = native.calls[call_id - 1]
        check(call.token == (scope.capture_epoch, call_id) and call.worker == worker)
        check(bindings[call.token] == (scope.capture_epoch, task_id))
        before, after = raw[64:184], raw[184:304]
        check(before == after)
        issues = [
            "queue-incarnation-and-reply-consumer-unproven",
            "opaque-payload-identity-handler-effects-and-GPU-return-unproven",
        ]
        fields = None
        if flags & program.UNSUPPORTED:
            check(
                length == 0 and flags & (program.OPAQUE | program.CONTROL | program.RESERVED) == 0
            )
            check(before == bytes(120))
            issues.append("continuation-CC-size-or-copy-arguments-unsupported")
        elif flags & program.OPAQUE:
            check(length == 80 and flags & (program.CONTROL | program.RESERVED) == 0)
            check(before[80:] == bytes(40))
            issues.append("not-a-supported-public-control-envelope")
        else:
            check(length == 120 and flags & program.CONTROL != 0)
            check(before[:32] == bytes(32) and before[44:48] == bytes(4))
            version, signature, size, function, result, private, sequence, gfid = (
                struct.unpack_from("<8I", before, 48)
            )
            check(
                version == 0x03000000
                and signature == 0x43505256
                and size >= 72
                and function == 76
                and gfid == 0
            )
            fields = struct.unpack_from("<8I", before, 80)
            check(before[112:120] == bytes(8))  # reserved value is NEVER exported
            if flags & program.RESERVED:
                issues.append("nonzero-reserved64-redacted-not-canonical-header")
            if fields[5] & 2:
                issues.append("wire-parameters-serialized-not-original-992byte-identity")
            if (
                size != 72 + fields[4]
                or size > 4048
                or struct.unpack_from("<I", before, 40)[0] != 1
            ):
                issues.append("whole-control-message-or-continuation-unproven")
        match = bool(
            fields is not None
            and call.kind == 6
            and call.command == 0x2A
            and call.parameter_bytes == 32
            and call.before[:3] == fields[:3]
        )
        if fields is not None and not match:
            issues.append("internal-or-different-control-scalars-not-original-outer-header")
        if not call.successful:
            issues.append("outer-native-call-failed")
        intervals.setdefault(worker, []).append((begin, end))
        copies.append(
            Copy(
                (scope.capture_epoch, seq),
                call.token,
                (scope.capture_epoch, task_id),
                "tx" if flags & 3 == program.TX else "rx",
                length,
                fields is not None,
                match,
                None if fields is None else fields[3],
                None if fields is None else fields[4],
                call.before[4] if call.kind == 6 else None,
                None if fields is None else fields[5],
                None if fields is None else not bool(flags & program.RESERVED),
                tuple(issues),
            )
        )
    for values in intervals.values():
        values.sort()
        check(all(a[1] < b[0] for a, b in zip(values, values[1:], strict=False)))
    fresh = current()
    check(type(fresh) is type(scope) and fresh == scope)
    return Inventory(original, tuple(copies), tuple(unbound))
