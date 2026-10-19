"""Decode observed native call intervals; NOT an RM/GSP or physical authority.

Entry/exit order is a capture-local clock, not RM's linearization point.
No joining GSP requests by a reused handle, matching TID or elapsed time.
A future joint collector must actually stamp GSP records within these spans.
No source/key/journal, replay state, release, Credit or accountant is created.
"""

import struct
from collections.abc import Callable
from dataclasses import asdict, dataclass, field

from gpu_platform_agent import rm_dispatch_history as history
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError


def _check(value, reason):
    if not value:
        raise DiagnosticError(reason)


@dataclass(frozen=True, repr=False)
class Call:
    token: tuple[str, int]
    worker: int
    begin: int
    end: int
    command: int
    parameter_bytes: int
    kind: int
    before: tuple[int, ...] = field(repr=False)
    after: tuple[int, ...] = field(repr=False)

    @property
    def successful(self):
        return self.kind != 0 and self.after[6:] == (0, 0)


@dataclass(frozen=True, repr=False)
class Batch:
    calls: tuple[Call, ...] = field(repr=False)
    original_source_authenticated: bool = field(default=False, init=False)
    complete_GPU_inventory: bool = field(default=False, init=False)
    RM_linearization_proven: bool = field(default=False, init=False)
    GSP_causal_binding: bool = field(default=False, init=False)
    generation_authority: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope: windows.Scope, *, current: Callable[[], windows.Scope]):
    def check_current():
        try:
            value = current()
        except Exception:
            raise DiagnosticError("rm-windows-current-reader") from None
        _check(
            type(value) is windows.Scope and asdict(value) == asdict(scope), "rm-windows-current"
        )

    _check(type(scope) is windows.Scope, "rm-windows-scope")
    check_current()
    _check(
        type(projection) is dict and set(projection) == {"mode", "frames", "status"},
        "rm-windows-shape",
    )
    _check(
        type(projection["mode"]) is str
        and projection["mode"] in {windows.MODE, windows.LARGE_MODE},
        "rm-windows-mode",
    )
    capacity = windows.LARGE_LIMIT if projection["mode"] == windows.LARGE_MODE else windows.LIMIT
    frames, status = projection["frames"], projection["status"]
    _check(type(frames) is tuple and len(frames) == 2, "rm-windows-frames")
    header, raw = frames
    _check(
        type(header) is type(raw) is bytes
        and len(header) == 112
        and len(raw) == capacity * windows.RECORD_BYTES,
        "rm-windows-frames",
    )
    _check(
        type(status) is dict
        and set(status) == {"scope_matches", "stable", "sealed"}
        and all(type(v) is bool for v in status.values()),
        "rm-windows-status",
    )
    _check(all(status.values()) and header[:56] == header[56:], "rm-windows-drift")
    armed, reserved, completed, callbacks, clock, errors, open_calls = struct.unpack_from(
        "<7Q", header
    )
    _check(
        armed == 2
        and reserved == completed <= capacity
        and callbacks == errors == open_calls == 0
        and clock == reserved * 2,
        "rm-windows-gap",
    )
    calls, events = _decode_calls(raw, scope, reserved=reserved, clock=clock, capacity=capacity)
    _check(events == set(range(1, clock + 1)), "rm-windows-clock")
    check_current()
    return Batch(calls)


def _decode_calls(raw, scope, *, reserved, clock, capacity=windows.LIMIT):
    """Shared closed scalar/interval checks; caller proves its WHOLE clock.

    Joint GSP observations legitimately occupy clock entries between native
    call boundaries. Do not renumber native records or forge an old header.
    This returns metadata only, never source/GSP/generation authority.
    """
    _check(type(scope) is windows.Scope, "rm-windows-scope")
    _check(
        type(capacity) is int and capacity in {windows.LIMIT, windows.LARGE_LIMIT},
        "rm-windows-capacity",
    )
    _check(type(reserved) is int and 0 <= reserved <= capacity, "rm-windows-gap")
    _check(type(clock) is int and 0 <= clock <= 4096, "rm-windows-clock")
    _check(type(raw) is bytes and len(raw) == capacity * windows.RECORD_BYTES, "rm-windows-frames")
    calls: list[Call] = []
    events: set[int] = set()
    workers: dict[int, list[tuple[int, int]]] = {}
    for index in range(reserved):
        row = raw[index * windows.RECORD_BYTES : (index + 1) * windows.RECORD_BYTES]
        seq, worker, begin, end, command, size, kind, padding = struct.unpack_from("<4Q4I", row)
        before, after = struct.unpack_from("<8I", row, 48), struct.unpack_from("<8I", row, 80)
        phase, tail = struct.unpack_from("<2Q", row, 112)
        _check(seq == index + 1 and phase == 2 and padding == tail == 0, "rm-windows-publication")
        _check(0 < worker >> 32 < 2**31 and 0 < worker & 0xFFFFFFFF < 2**31, "rm-windows-worker")
        _check(
            0 < begin < end <= clock and begin not in events and end not in events,
            "rm-windows-clock",
        )
        events.update((begin, end))
        spec = history.SPECS.get((command, size))
        _check(before[7] == 0, "rm-windows-input-status")
        if spec is None:
            _check(
                kind == 0 and before == (0,) * 6 + (0xFFFFFFFF, 0) and after[:7] == before[:7],
                "rm-windows-opaque",
            )
        else:
            expected, spans = spec
            _check(kind == expected, "rm-windows-ABI")
            allowed = {at for _, count, start in spans for at in range(start, start + count)}
            for offset, extra in ((48, set()), (80, set(range(28, 32)))):
                data = row[offset : offset + 32]
                _check(
                    all(data[at] == 0 for at in range(32) if at not in allowed | extra),
                    "rm-windows-padding",
                )
        workers.setdefault(worker, []).append((begin, end))
        calls.append(
            Call((scope.capture_epoch, seq), worker, begin, end, command, size, kind, before, after)
        )
    for intervals in workers.values():
        ordered = sorted(intervals)
        _check(
            all(a[1] < b[0] for a, b in zip(ordered, ordered[1:], strict=False)),
            "rm-windows-overlap",
        )
    _check(
        raw[reserved * windows.RECORD_BYTES :]
        == bytes((capacity - reserved) * windows.RECORD_BYTES),
        "rm-windows-tail",
    )
    return tuple(calls), events
