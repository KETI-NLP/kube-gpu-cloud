"""Original committed REGISTER_FD snapshots, never whole-FD lifetime proof."""

import struct
from dataclasses import dataclass, field

from gpu_platform_evidence.runtime_gsp_diagnostic import (
    POLICY_COPY_MODE,
    UNIX_REGISTRATION_MODE,
    frame_sizes,
)

from gpu_platform_agent import rm_dispatch_window_decode as windows
from gpu_platform_agent import rm_dispatch_windows as native
from gpu_platform_agent import rm_policy_copy_decode as copied
from gpu_platform_agent.runtime_rm_cleanup_probe import check


@dataclass(frozen=True, repr=False)
class Registration:
    invocation: tuple[str, int]
    invoking_task_generation: tuple[str, int]
    selector_state: str
    before: tuple[bool, int, bool]
    after: tuple[bool, int, bool]
    original_pointer_and_type_equal_at_boundaries: tuple[bool, bool, bool]
    rm_status: int
    meaning: str
    unresolved: tuple[str, ...]
    FD_generation_established: bool = field(default=False, init=False)
    complete_Unix_FD_lifetime: bool = field(default=False, init=False)
    original_source_authenticated: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class Inventory:
    original: copied.Inventory = field(repr=False)
    registrations: tuple[Registration, ...] = field(repr=False)
    complete_Unix_FD_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current):
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] == UNIX_REGISTRATION_MODE)
    frames = projection["frames"]
    check(type(frames) is tuple and all(type(f) is bytes for f in frames))
    check(tuple(map(len, frames)) == frame_sizes(UNIX_REGISTRATION_MODE))
    batch = windows.decode(
        dict(mode=native.LARGE_MODE, frames=frames[:2], status=projection["status"]),
        scope,
        current=current,
    )
    view = bytearray(frames[2])
    rows = []
    for i, call in enumerate(batch.calls):
        row = struct.unpack_from("<8Q", frames[2], i * 64)
        selected = (call.command, call.parameter_bytes) == (0xC9, 4)
        check((row[6] == 4) == selected)
        if not selected:
            continue
        check(call.kind == 0 and row[7] == 2)
        fd, ctl0, typ0, ctl1, typ1, flags, _, _ = row
        check(fd in {0, 1, 2} and ctl0 in {0, 1} and ctl1 in {0, 1})
        check(typ0 in {0, 1, 2} and typ1 in {0, 1, 2} and flags < 32)
        prior = (bool(ctl0), typ0, bool(flags & 8))
        later = (bool(ctl1), typ1, bool(flags & 16))
        same = (bool(flags & 1), bool(flags & 2), bool(flags & 4))
        # Same private pointer implies identical zero/nonzero; equal u32 type
        # is exported as an exact equality bit, not an identity of the FD.
        check(not same[0] or prior[0] == later[0])
        check(not same[1] or prior[2] == later[2])
        check(same[2] == (typ0 == typ1))
        check(prior[0] or later[0] or same[0])
        check(prior[2] or later[2] or same[1])
        status = call.after[7]  # no parameter status exists in REGISTER_FD
        unresolved = [
            "original-source-and-target-FD-generations-unobserved",
            "close-deferred-and-held-file-reference-lifetime-unresolved",
            "registered-clientOSInfo-and-cached-ProcID-unresolved",
        ]
        meaning = "failed-original-registration"
        if status == 0:
            check(fd == 1 and prior == (False, 0, False) and later == (True, 2, True))
            check(same == (False, False, False))
            meaning = "successful-original-registration-link-transition"
        elif same != (True, True, True):
            unresolved.append("state-changed-across-failed-registration")
        rows.append((call.token, fd, prior, later, same, status, meaning, tuple(unresolved)))
        struct.pack_into("<8Q", view, i * 64, *([0] * 7), 2)
    original = copied.decode(
        dict(projection, mode=POLICY_COPY_MODE, frames=(*frames[:2], bytes(view), *frames[3:])),
        scope,
        current=current,
    )
    tasks = original.original.lineage.tasks
    bindings = {b.invocation: b.task_generation for b in tasks.invocations}
    registrations = tuple(
        Registration(
            token,
            bindings[token],
            ("absent", "nonnegative-identity-unresolved", "unsupported-negative")[fd],
            prior,
            later,
            same,
            status,
            meaning,
            unresolved,
        )
        for token, fd, prior, later, same, status, meaning, unresolved in rows
    )
    fresh = current()
    check(type(fresh) is type(scope) and fresh == scope)
    return Inventory(original, registrations)
