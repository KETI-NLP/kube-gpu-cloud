"""Decode committed safe original import/native binding, never backing truth."""

import struct
from dataclasses import dataclass, field

from gpu_platform_agent import rm_allocation_inventory as allocation
from gpu_platform_agent import rm_import_invocation_program as program
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError

MODE = program.MODE
FRAME_SIZES = (*allocation.FRAME_SIZES, 128, (program.LIMIT + 1) * program.RECORD_BYTES)


def check(value):
    if not value:
        raise DiagnosticError("rm-import-native-binding")


@dataclass(frozen=True, repr=False)
class Imported:
    generation: tuple[str, int]
    invocation: tuple[str, int]
    reference_generation: tuple[str, int] | None
    native_import_released: bool


@dataclass(frozen=True, repr=False)
class Inventory:
    allocations: allocation.Inventory = field(repr=False)
    imports: tuple[Imported, ...] = field(repr=False)
    backing_identity_verified: bool = field(default=False, init=False)
    process_birth_verified: bool = field(default=False, init=False)
    complete_GPU_inventory: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current):
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] == MODE)
    frames = projection["frames"]
    check(type(frames) is tuple and len(frames) == len(FRAME_SIZES))
    check(
        all(
            type(raw) is bytes and len(raw) == size
            for raw, size in zip(frames, FRAME_SIZES, strict=True)
        )
    )
    value = allocation.decode(
        dict(mode=allocation.MODE, frames=frames[:3], status=projection["status"]),
        scope,
        current=current,
    )
    header, raw = frames[3:]
    check(header[:64] == header[64:])
    zero, count, entered, returned, frees, freed, errors, _ = struct.unpack("<8Q", header[:64])
    check(
        zero == errors == 0
        and count == entered == returned <= program.LIMIT
        and frees == freed <= count
    )
    check(raw[:32] == bytes(32) and raw[(count + 1) * 32 :] == bytes((program.LIMIT - count) * 32))
    references = {r[0] for r in value.references.references}
    found = []
    for generation in range(1, count + 1):
        slot, worker, phase, tail = struct.unpack_from("<4Q", raw, generation * 32)
        check(1 <= slot <= len(value.native.calls) and phase in {3, 27} and tail == 0)
        call = value.native.calls[slot - 1]
        check(call.worker == worker and call.before[3] == 0x71 and call.kind in {1, 2, 4, 5, 9})
        found.append(
            Imported(
                (scope.capture_epoch, generation),
                call.token,
                call.token if slot in references else None,
                phase == 27,
            )
        )
    check(sum(r.native_import_released for r in found) == freed)
    observed = {r.invocation for r in found}
    # This explicit mode supports observed FD imports, not all OS descriptor
    # classes. A successful class0071 constructor without its original import
    # callback is a coverage gap, never a healthy zero-resource observation.
    check(
        all(
            c.token in observed
            for c in value.native.calls
            if c.successful and c.after[3] == 0x71 and c.kind in {1, 2, 4, 5, 9}
        )
    )
    fresh = current()
    check(type(fresh) is type(scope) and fresh == scope)
    return Inventory(value, tuple(found))
