"""Local candidate for original client-specific deferred free attempts.

This explicit composite is NOT an accepted S1 profile or a physical backend.
Keep disable/high-priority/full-tree requests, both statuses and missing returns
distinct. No destructor, caller status or aggregate sweep can retire a backing.
The prospective producer still needs original server/client birth custody.
"""

import struct
from dataclasses import dataclass, field

from gpu_platform_evidence.runtime_gsp_diagnostic import ROOT_FREE_MODE, frame_sizes

from gpu_platform_agent import rm_root_free_decode as roots
from gpu_platform_agent.runtime_rm_cleanup_probe import check

MODE = "rm-native-client-retirement-candidate-1024"
BIRTH_LIMIT, ATTEMPT_LIMIT = 64, 128
BIRTH_BYTES, ATTEMPT_BYTES = 24, 48
FRAME_SIZES = (
    *frame_sizes(ROOT_FREE_MODE),
    64,
    BIRTH_LIMIT * BIRTH_BYTES,
    ATTEMPT_LIMIT * ATTEMPT_BYTES,
)


@dataclass(frozen=True, repr=False)
class Birth:
    ordinal: int
    original_Root: roots.RootObservation = field(repr=False)
    entered: int
    returned: int | None
    result: int | None


@dataclass(frozen=True, repr=False)
class Attempt:
    ordinal: int
    birth: Birth = field(repr=False)
    entered: int
    returned: int | None
    high_priority_only: bool
    disable_only: bool
    invalidate_only: bool
    free_state: int
    free_flags: int
    parameter_status: int | None
    result: int | None

    @property
    def full_tree_request(self):
        return not (self.high_priority_only or self.disable_only or self.invalidate_only)

    @property
    def full_tree_call_returned_zero(self):
        # An observation of TWO API statuses, never successful child teardown,
        # native reference retirement, GSP completion or physical return.
        return (
            self.full_tree_request
            and self.returned is not None
            and self.result == self.parameter_status == 0
        )


@dataclass(frozen=True, repr=False)
class Client:
    birth: Birth = field(repr=False)
    attempts: tuple[Attempt, ...] = field(repr=False)
    unresolved: tuple[str, ...]
    native_references_retired: bool = field(default=False, init=False)
    firmware_completion_verified: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class Inventory:
    original: roots.Inventory = field(repr=False)
    clients: tuple[Client, ...] = field(repr=False)
    attempts: tuple[Attempt, ...] = field(repr=False)
    unobserved_roots: tuple[roots.RootObservation, ...] = field(repr=False)
    product_S1_profile_integrated: bool = field(default=False, init=False)
    original_source_authenticated: bool = field(default=False, init=False)
    firmware_completion_verified: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current):
    """Interpret one NEW composite, not additions to a retained historical Raw.

    The original 31-frame decoder is run inside this call. Linking never adopts
    independently supplied Root objects, OS PIDs/handles, previous captures or
    nearest timestamps. Actual collection/COMMIT/S1 integration is not provided
    by this pure candidate decoder and cannot be inferred from its output.
    """
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] == MODE)
    frames = projection["frames"]
    check(type(frames) is tuple and all(type(f) is bytes for f in frames))
    check(tuple(map(len, frames)) == FRAME_SIZES)
    check(current() == scope)
    original = roots.decode(
        dict(mode=ROOT_FREE_MODE, frames=frames[:31], status=projection["status"]),
        scope,
        current=current,
    )
    return _tables(original, frames[-3:], scope, current=current)


def _tables(original, frames, scope, *, current):
    """Internal SAME-parse composition; never adopt an independently cached Root."""
    check(type(original) is roots.Inventory)
    check(type(frames) is tuple and all(type(f) is bytes for f in frames))
    check(tuple(map(len, frames)) == FRAME_SIZES[-3:])
    head, birth_raw, attempt_raw = frames
    check(head[:32] == head[32:])
    birth_count, attempt_count, clock, reserved = struct.unpack_from("<4Q", head)
    check(birth_count <= BIRTH_LIMIT and attempt_count <= ATTEMPT_LIMIT and reserved == 0)
    check(
        birth_raw[birth_count * BIRTH_BYTES :] == bytes((BIRTH_LIMIT - birth_count) * BIRTH_BYTES)
    )
    check(
        attempt_raw[attempt_count * ATTEMPT_BYTES :]
        == bytes((ATTEMPT_LIMIT - attempt_count) * ATTEMPT_BYTES)
    )
    root_map = {r.invocation: r for r in original.roots}
    check(len(root_map) == len(original.roots))
    births: list[Birth] = []
    attempts: list[Attempt] = []
    events: list[int] = []

    def interval(phase, entered, returned):
        check(phase in {1, 3} and 0 < entered <= clock)
        check(entered < returned <= clock if phase == 3 else returned == 0)
        events.extend(v for v in (entered, returned) if v)

    for i in range(birth_count):
        phase, root, entered, returned, result, reserved = struct.unpack_from(
            "<6I", birth_raw, i * BIRTH_BYTES
        )
        interval(phase, entered, returned)
        check(reserved == 0 and (phase == 3 or result == 0))
        token = (scope.capture_epoch, root)
        check(token in root_map and not any(b.original_Root is root_map[token] for b in births))
        births.append(
            Birth(i + 1, root_map[token], entered, returned or None, result if phase == 3 else None)
        )
    for i in range(attempt_count):
        (
            phase,
            ordinal,
            entered,
            returned,
            high,
            disable,
            invalidate,
            state,
            flags,
            status,
            result,
            reserved,
        ) = struct.unpack_from("<12I", attempt_raw, i * ATTEMPT_BYTES)
        interval(phase, entered, returned)
        check(reserved == 0 and high in {0, 1} and disable in {0, 1} and invalidate in {0, 1})
        check(1 <= ordinal <= len(births) and (phase == 3 or status == result == 0))
        born = births[ordinal - 1]
        check(born.returned is not None and born.result == 0 and born.returned < entered)
        attempts.append(
            Attempt(
                i + 1,
                born,
                entered,
                returned or None,
                bool(high),
                bool(disable),
                bool(invalidate),
                state,
                flags,
                status if phase == 3 else None,
                result if phase == 3 else None,
            )
        )
    check(len(events) == len(set(events)) == clock and set(events) == set(range(1, clock + 1)))
    clients = []
    for born in births:
        own = tuple(a for a in attempts if a.birth is born)
        issues = [
            "original-source-and-producer-custody-unqualified",
            "complete-backing-alias-and-FD-VMA-lifetime-unresolved",
            "target-firmware-completion-and-independent-end-fence-unresolved",
        ]
        if born.returned is None or born.result != 0:
            issues.append("client-birth-return-missing-or-failed")
        if not own:
            issues.append("client-free-attempt-unobserved")
        if any(a.returned is None for a in own):
            issues.append("client-free-return-unobserved")
        if any(a.result not in {None, 0} or a.parameter_status not in {None, 0} for a in own):
            issues.append("client-free-status-nonzero")
        if not any(a.full_tree_call_returned_zero for a in own):
            issues.append("full-tree-call-zero-return-unobserved")
        if any(
            a.entered < (b.returned or clock + 1) and b.entered < (a.returned or clock + 1)
            for i, a in enumerate(own)
            for b in own[i + 1 :]
        ):
            issues.append("overlapping-client-free-attempts")
        clients.append(Client(born, own, tuple(issues)))
    check(current() == scope)
    missing = tuple(r for r in original.roots if not any(b.original_Root is r for b in births))
    return Inventory(original, tuple(clients), tuple(attempts), missing)
