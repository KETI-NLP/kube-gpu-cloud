"""Original native windows plus NVOS02 descriptors, still NOT physical truth.

Decode only after original Raw COMMIT/current. Link descriptors to established
capture-local reference generations, not numeric handles or discovered FDs.
Pointer/FD presence, limits and native Free cannot establish backing identity,
firmware completion or physical return. No allocator, source or accountant.
"""

import struct
from dataclasses import dataclass, field

from gpu_platform_agent import rm_allocation_descriptor_program as program
from gpu_platform_agent import rm_dispatch_window_decode as window_decode
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent import rm_resource_ownership as ownership
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError

MODE = program.MODE
FRAME_SIZES = (112, 32768, 16384)


def check(value):
    if not value:
        raise DiagnosticError("rm-allocation-descriptor")


@dataclass(frozen=True, repr=False)
class Metadata:
    limit: int
    pointer_present: bool
    fd_state: str
    flags: int


@dataclass(frozen=True, repr=False)
class Descriptor:
    invocation: tuple[str, int]
    reference_generation: tuple[str, int] | None
    class_id: int
    before: Metadata
    after: Metadata
    unresolved: tuple[str, ...]


@dataclass(frozen=True, repr=False)
class Inventory:
    native: window_decode.Batch = field(repr=False)
    references: ownership.Inventory = field(repr=False)
    descriptors: tuple[Descriptor, ...] = field(repr=False)
    backing_identity_verified: bool = field(default=False, init=False)
    complete_GPU_inventory: bool = field(default=False, init=False)
    original_source_authenticated: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current):
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] == MODE)
    frames = projection["frames"]
    check(type(frames) is tuple and len(frames) == 3)
    check(
        all(
            type(raw) is bytes and len(raw) == size
            for raw, size in zip(frames, FRAME_SIZES, strict=True)
        )
    )
    # Same two native frames, same complete native-only clock. No rewritten
    # sequence/header or fabricated GSP frames needed for the common decoder.
    batch = window_decode.decode(
        dict(mode=windows.MODE, frames=frames[:2], status=projection["status"]),
        scope,
        current=current,
    )
    owned = ownership.replay(batch, scope.capture_epoch)
    references = {r[0] for r in owned.references}
    descriptors = []
    states = ("absent", "present-identity-unresolved", "unsupported-negative")
    for index, call in enumerate(batch.calls):
        row = struct.unpack_from("<8Q", frames[2], index * program.RECORD_BYTES)
        pre_limit, pre_pointer, pre_fd, post_limit, post_pointer, post_fd, tag, phase = row
        check(phase == 2 and tag == (1 if call.kind == 4 else 0))
        if tag == 0:
            check(row[:7] == (0,) * 7)
            continue
        check(pre_pointer in (0, 1) and post_pointer in (0, 1))
        check(pre_fd in range(3) and post_fd in range(3))
        generation = call.token if call.token[1] in references else None
        issues = []
        if not call.successful:
            issues.append("native-call-failed")
        if generation is None:
            issues.append("reference-not-established")
        if pre_limit == 2**64 - 1 or post_limit == 2**64 - 1:
            issues.append("unbounded-limit")
        if pre_pointer or post_pointer:
            issues.append("pointer-backing-identity-unresolved")
        if pre_fd or post_fd:
            issues.append("FD-backing-identity-unresolved")
        if call.after[3] not in {0x3E, 0x71}:
            issues.append("unclassified-memory-class")
        # Even the known no-pointer/no-FD path reports only the native
        # allocation descriptor. Not a complete physical backing witness.
        descriptors.append(
            Descriptor(
                call.token,
                generation,
                call.after[3],
                Metadata(pre_limit, bool(pre_pointer), states[pre_fd], call.before[4]),
                Metadata(post_limit, bool(post_pointer), states[post_fd], call.after[4]),
                tuple(issues),
            )
        )
    check(
        frames[2][len(batch.calls) * program.RECORD_BYTES :]
        == bytes((windows.LIMIT - len(batch.calls)) * program.RECORD_BYTES)
    )
    fresh = current()
    check(type(fresh) is windows.Scope and fresh == scope)
    return Inventory(batch, owned, tuple(descriptors))
