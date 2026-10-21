"""Committed original private-file close spans, not firmware/end/fence proof."""

import struct
from dataclasses import dataclass, field

from gpu_platform_evidence.runtime_gsp_diagnostic import (
    CLOSE_SPAN_MODE,
    CONTROL_QUEUE_COMPACT_MODE,
    frame_sizes,
)

from gpu_platform_agent import rm_control_queue_decode as parent
from gpu_platform_agent.runtime_rm_cleanup_probe import check


@dataclass(frozen=True, repr=False)
class CloseSpan:
    private_generation: tuple[str, int]
    entered: int
    returned: int | None
    private_free_return_observed_at_return: bool
    firmware_completion_verified: bool = field(default=False, init=False)
    complete_Unix_FD_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class Inventory:
    original: parent.Inventory = field(repr=False)
    spans: tuple[CloseSpan, ...] = field(repr=False)
    unresolved: tuple[tuple[tuple[str, int], str], ...]
    firmware_completion_verified: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current):
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] == CLOSE_SPAN_MODE)
    fs = projection["frames"]
    check(type(fs) is tuple and all(type(f) is bytes for f in fs))
    check(tuple(map(len, fs)) == frame_sizes(CLOSE_SPAN_MODE))
    original = parent.decode(
        dict(mode=CONTROL_QUEUE_COMPACT_MODE, frames=fs[:-2], status=projection["status"]),
        scope,
        current=current,
    )
    files = original.original.original.original.files
    spans, unresolved = tables(fs[-2], fs[-1], files, scope, current=current)
    return Inventory(original, spans, unresolved)


def tables(head, raw, files, scope, *, current):
    """Same committed original private tables, reusable without queue diagnostics."""
    check(type(head) is type(raw) is bytes and len(head) == 64 and len(raw) == 1024)
    check(head[:32] == head[32:])
    count, clock, pending, returned = struct.unpack_from("<4Q", head)
    check(returned <= count <= 64 and pending == count - returned and clock == count + returned)
    rows = list(struct.iter_unpack("<4I", raw))
    check(all(row == (0, 0, 0, 0) for row in rows[len(files) :]))
    spans: list[CloseSpan] = []
    events: list[int] = []
    unresolved: list[tuple[tuple[str, int], str]] = []
    for file, (phase, entered, end, marker) in zip(files, rows, strict=False):
        if phase == 0:
            check((entered, end, marker) == (0, 0, 0))
            unresolved.append((file.generation, "original-close-entry-unobserved"))
            continue
        check(phase in {1, 3} and 0 < entered <= clock)
        if phase == 3:
            check(entered < end <= clock and marker == 27 and file.cleanup_returned is not None)
        else:
            check(end == marker == 0)
            unresolved.append((file.generation, "original-close-return-unobserved"))
        events.extend(n for n in (entered, end) if n)
        spans.append(CloseSpan(file.generation, entered, end or None, phase == 3))
        unresolved.append((file.generation, "typed-firmware-root-free-response-unresolved"))
    check(len(spans) == count and sum(s.returned is not None for s in spans) == returned)
    check(len(events) == len(set(events)) == clock and set(events) == set(range(1, clock + 1)))
    check(current() == scope)
    return tuple(spans), tuple(unresolved)
