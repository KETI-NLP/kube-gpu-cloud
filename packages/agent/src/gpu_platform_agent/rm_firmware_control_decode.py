"""Committed GSP interval witness; never opaque payload or effect approval.

The old native interpretation is retained, including its unclassified-control
and poisoned intervals. A matched RPC does NOT make BinaryApi a Core query.
"""

import struct
from dataclasses import dataclass, field

from gpu_platform_evidence.runtime_gsp_diagnostic import (
    CLIENT_CONTEXT_MODE,
    FIRMWARE_CONTROL_MODE,
    frame_sizes,
)

from gpu_platform_agent import rm_client_context_decode as context
from gpu_platform_agent.rm_firmware_control_program import CONTROL, SIZE, TAG
from gpu_platform_agent.runtime_rm_cleanup_probe import check


@dataclass(frozen=True, repr=False)
class Witness:
    invocation: tuple[str, int]
    task_generation: tuple[str, int]
    entrypoint: str
    rpc_return_observed: bool
    rpc_status: int | None
    parameter_pointer_present: bool
    unresolved: tuple[str, ...]
    payload_identity_verified: bool = field(default=False, init=False)
    handler_selection_verified: bool = field(default=False, init=False)
    firmware_completion_verified: bool = field(default=False, init=False)
    complete_Unix_FD_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class Inventory:
    original: context.Inventory = field(repr=False)
    controls: tuple[Witness, ...]
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current):
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] == FIRMWARE_CONTROL_MODE)
    frames = projection["frames"]
    check(type(frames) is tuple and all(type(f) is bytes for f in frames))
    check(tuple(map(len, frames)) == frame_sizes(FIRMWARE_CONTROL_MODE))
    count = struct.unpack_from("<Q", frames[0], 8)[0]
    check(count <= 1024)
    rows = bytearray(frames[2])
    found = {}
    for i in range(count):
        words = struct.unpack_from("<8I", frames[1], i * 128 + 48)
        selected = struct.unpack_from("<3I", frames[1], i * 128 + 32) == (0x2A, 32, 6) and words[
            2:6
        ] == (CONTROL, 0, SIZE, 0)
        row = struct.unpack_from("<8Q", rows, i * 64)
        check((row[6] == TAG) == selected)
        if not selected:
            continue
        check(row[2] == row[4] == 0 and row[3] < 2**32 and row[7] == 2)
        check(row[5] in {0, 3} and row[1] < 2**32)
        check((row[0] == 7) if row[5] == 3 else (row[0] == row[1] == 0))
        found[i + 1] = row
        struct.pack_into("<8Q", rows, i * 64, *([0] * 7), 2)
    original = context.decode(
        dict(projection, mode=CLIENT_CONTEXT_MODE, frames=(*frames[:2], bytes(rows), *frames[3:])),
        scope,
        current=current,
    )
    tasks = original.original.original.original.original.lineage.tasks
    by_call = {row.invocation: row.task_generation for row in tasks.invocations}
    controls = []
    for call in tasks.allocations.native.calls:
        if call.token[1] not in found:
            continue
        row = found[call.token[1]]
        check(row[3] == call.after[6])
        issues = [
            "payload-identity-and-BinaryApi-handler-selection-unobserved",
            "cache-serialization-send-and-reply-path-unobserved",
            "firmware-effects-completion-and-whole-GPU-return-unproven",
        ]
        if row[5] == 0:
            issues.append("no-matching-GSP-return-observed-not-proof-of-absence")
        if row[5] == 3 and row[1] != 0:
            issues.append("GSP-control-returned-error")
        if not call.successful:
            issues.append("outer-native-call-failed")
        controls.append(
            Witness(
                call.token,
                by_call[call.token],
                "rpcRmApiControl_GSP",
                row[5] == 3,
                row[1] if row[5] == 3 else None,
                row[5] == 3,
                tuple(issues),
            )
        )
    fresh = current()
    check(type(fresh) is type(scope) and fresh == scope)
    return Inventory(original, tuple(controls))
