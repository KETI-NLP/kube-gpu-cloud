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
class BackingObligation:
    """One observed origin and its aliases, NOT an external object identity.

    A duplicate keeps this obligation after its exporter's native Free. The
    captured reference intervals do not cover Linux FD/VMA, unobserved imports,
    process birth, driver pools or firmware. Never persist this as authority.
    """

    origin_generation: tuple[str, int]
    class_id: int
    descriptor_invocation: tuple[str, int] | None
    reference_intervals: tuple[tuple[int, int, int | None], ...] = field(repr=False)
    observed_through: int
    unresolved: tuple[str, ...]
    backing_identity_verified: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)

    def observed_references_at(self, boundary):
        check(type(boundary) is int and 0 <= boundary <= self.observed_through)
        return tuple(
            (self.origin_generation[0], generation)
            for generation, created, retired in self.reference_intervals
            if created <= boundary and (retired is None or boundary < retired)
        )


@dataclass(frozen=True, repr=False)
class Inventory:
    native: window_decode.Batch = field(repr=False)
    references: ownership.Inventory = field(repr=False)
    descriptors: tuple[Descriptor, ...] = field(repr=False)
    backing_obligations: tuple[BackingObligation, ...] = field(repr=False)
    backing_identity_verified: bool = field(default=False, init=False)
    complete_GPU_inventory: bool = field(default=False, init=False)
    original_source_authenticated: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current, _capacity=256):
    from gpu_platform_agent.rm_typed_capacity import frames as layouts

    sizes = layouts("allocation", _capacity)
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] == MODE)
    frames = projection["frames"]
    check(type(frames) is tuple and len(frames) == 3)
    check(
        all(
            type(raw) is bytes and len(raw) == size for raw, size in zip(frames, sizes, strict=True)
        )
    )
    # Same two native frames, same complete native-only clock. No rewritten
    # sequence/header or fabricated GSP frames needed for the common decoder.
    batch = window_decode.decode(
        dict(
            mode=windows.MODE if _capacity == 256 else windows.LARGE_MODE,
            frames=frames[:2],
            status=projection["status"],
        ),
        scope,
        current=current,
    )
    owned = ownership.replay(batch, scope.capture_epoch, _capacity=_capacity)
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
        == bytes((_capacity - len(batch.calls)) * program.RECORD_BYTES)
    )
    obligations = _obligations(owned, descriptors, batch)
    fresh = current()
    check(type(fresh) is windows.Scope and fresh == scope)
    return Inventory(batch, owned, tuple(descriptors), obligations)


def _obligations(owned, descriptors, batch):
    # Rebuild solely from THIS decoded Raw. No numeric FD/pointer/limit match,
    # caller-supplied identity edge, previous capture or restart checkpoint.
    by_origin = {d.reference_generation: d for d in descriptors if d.reference_generation}
    through = max((call.end for call in batch.calls), default=0)
    result = []
    for ref in owned.references:
        generation, _, _, origin, klass, _, _ = ref
        if generation != origin:
            continue
        token = (owned.capture_epoch, origin)
        descriptor = by_origin.get(token)
        if klass not in {0x3E, 0x71} and descriptor is None:
            continue  # No claim to classify other allocation paths completely.
        intervals = tuple((r[0], r[5], r[6]) for r in owned.references if r[3] == origin)
        issues = {
            "external-backing-identity-unresolved",
            "source-process-birth-not-attested-by-replay",
            "external-FD-VMA-and-deferred-completion-unresolved",
        }
        if descriptor is None:
            issues.add("allocation-descriptor-not-observed")
        else:
            issues.update(descriptor.unresolved)
        result.append(
            BackingObligation(
                token,
                klass,
                None if descriptor is None else descriptor.invocation,
                intervals,
                through,
                tuple(sorted(issues)),
            )
        )
    return tuple(result)
