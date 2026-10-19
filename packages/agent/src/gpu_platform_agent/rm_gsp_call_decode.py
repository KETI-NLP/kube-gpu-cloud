"""Kernel-stamped copy-within-invocation metadata, not queue/GPU authority.

No matching by caller-supplied handles, timestamps or TID alone. The joint
producer stamps an original active native slot, and all clocks/publications
are reconciled. Unmatched and opaque traffic remain explicit; nothing creates
a journal/source, upgrades old gaps, settles budgets or grants a fence.
"""

import struct
from collections.abc import Callable
from dataclasses import asdict, dataclass, field

from gpu_platform_agent import gsp_free_diagnostic as diagnostic
from gpu_platform_agent import rm_dispatch_completion as completion
from gpu_platform_agent import rm_dispatch_window_decode as native
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent import rm_gsp_call_copies as copies


def _check(value, reason):
    if not value:
        raise diagnostic.DiagnosticError(reason)


@dataclass(frozen=True, repr=False)
class Copy:
    token: tuple[str, int]
    invocation: tuple[str, int] | None
    worker: int
    begin: int
    end: int
    direction: str
    page_index: int
    flags: int
    prefix_bytes: int
    entry: bytes = field(repr=False)
    copied: bytes = field(repr=False)

    @property
    def inside_original_call(self):
        return self.invocation is not None

    @property
    def supported_prefix(self):
        return not self.flags & (copies.OPAQUE | copies.UNSUPPORTED)

    @property
    def function(self):
        return struct.unpack_from("<I", self.entry, 60)[0] if self.prefix_bytes >= 80 else None


@dataclass(frozen=True, repr=False)
class Batch:
    calls: tuple[native.Call, ...] = field(repr=False)
    copies: tuple[Copy, ...] = field(repr=False)
    unmatched: tuple[tuple[str, int], ...]
    opaque: tuple[tuple[str, int], ...]
    unsupported: tuple[tuple[str, int], ...]
    original_source_authenticated: bool = field(default=False, init=False)
    queue_lifetime_proven: bool = field(default=False, init=False)
    complete_GSP_response_coverage: bool = field(default=False, init=False)
    RM_linearization_proven: bool = field(default=False, init=False)
    generation_authority: bool = field(default=False, init=False)
    complete_GPU_inventory: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope: completion.Scope, *, current: Callable[[], completion.Scope]):
    def check_current():
        try:
            value = current()
        except Exception:
            raise diagnostic.DiagnosticError("rm-gsp-current-reader") from None
        _check(type(value) is completion.Scope and asdict(value) == asdict(scope), "rm-gsp-current")

    _check(type(scope) is completion.Scope, "rm-gsp-scope")
    check_current()
    _check(
        type(projection) is dict and set(projection) == {"mode", "frames", "status"}, "rm-gsp-shape"
    )
    _check(projection["mode"] == copies.MODE, "rm-gsp-mode")
    frames, status = projection["frames"], projection["status"]
    _check(type(frames) is tuple and len(frames) == 3, "rm-gsp-frames")
    header, raw_native, raw_copies = frames
    _check(
        type(header) is type(raw_native) is type(raw_copies) is bytes
        and len(header) == 208
        and len(raw_native) == windows.LIMIT * windows.RECORD_BYTES
        and len(raw_copies) == copies.LIMIT * copies.RECORD_BYTES,
        "rm-gsp-frames",
    )
    _check(
        type(status) is dict
        and set(status) == {"scope_matches", "stable", "sealed"}
        and all(type(v) is bool for v in status.values()),
        "rm-gsp-status",
    )
    _check(all(status.values()) and header[:104] == header[104:], "rm-gsp-drift")
    (
        armed,
        reserved,
        completed,
        callbacks,
        clock,
        errors,
        open_calls,
        rpc_reserved,
        rpc_completed,
        rpc_active,
        orphan_count,
        opaque_count,
        unsupported_count,
    ) = struct.unpack_from("<13Q", header)
    _check(
        armed == 2
        and reserved == completed <= windows.LIMIT
        and rpc_reserved == rpc_completed <= copies.LIMIT
        and callbacks == errors == open_calls == rpc_active == 0
        and clock == 2 * (reserved + rpc_reserved),
        "rm-gsp-gap",
    )
    calls, events = native._decode_calls(raw_native, scope, reserved=reserved, clock=clock)
    decoded, unmatched, opaque, unsupported = [], [], [], []
    worker_intervals: dict[int, list[tuple[int, int]]] = {}
    for index in range(rpc_reserved):
        row = raw_copies[index * copies.RECORD_BYTES : (index + 1) * copies.RECORD_BYTES]
        seq, call_id, worker, begin, end, length, flags = struct.unpack_from("<5Q2I", row)
        before, after = row[48:160], row[160:272]
        phase, page = struct.unpack_from("<2Q", row, 272)
        _check(seq == index + 1 and phase == 2, "rm-gsp-publication")
        _check(0 < worker >> 32 < 2**31 and 0 < worker & 0xFFFFFFFF < 2**31, "rm-gsp-worker")
        _check(
            0 < begin < end <= clock and begin not in events and end not in events, "rm-gsp-clock"
        )
        events.update((begin, end))
        _check(
            flags & 3 in (copies.TX, copies.RX)
            and flags & ~63 == 0
            and flags & (copies.BIND_LOST | copies.MISMATCH) == 0,
            "rm-gsp-flags",
        )
        token = scope.capture_epoch, seq
        if flags & copies.UNSUPPORTED:
            _check(
                length == 0 and flags & copies.OPAQUE == 0 and before == after == bytes(112),
                "rm-gsp-unsupported",
            )
            unsupported.append(token)
        else:
            _check(
                page == 0
                and length in copies.PREFIX_BYTES
                and before == after
                and before[length:] == bytes(112 - length),
                "rm-gsp-copy",
            )
            if flags & copies.OPAQUE:
                _check(length == 80, "rm-gsp-opaque")
                opaque.append(token)
            else:
                _check(before[:32] == bytes(32) and before[44:48] == bytes(4), "rm-gsp-queue")
                version, signature, rpc_bytes, function, result, private, sequence, gfid = (
                    struct.unpack_from("<8I", before, 48)
                )
                _check(
                    version == diagnostic.HEADER_VERSION
                    and signature == diagnostic.SIGNATURE
                    and gfid == 0,
                    "rm-gsp-header",
                )
                _check(
                    function in (10, 103) and length == (96 if function == 10 else 112),
                    "rm-gsp-prefix",
                )
                _check(
                    (
                        function == 10
                        and rpc_bytes == 48
                        and struct.unpack_from("<I", before, 40)[0] == 1
                    )
                    or (function == 103 and 64 <= rpc_bytes <= 4048),
                    "rm-gsp-length",
                )
        invocation = None
        if call_id:
            _check(0 < call_id <= len(calls), "rm-gsp-invocation")
            call = calls[call_id - 1]
            _check(
                call.token[1] == call_id
                and call.worker == worker
                and call.begin < begin < end < call.end,
                "rm-gsp-invocation",
            )
            invocation = call.token
        else:
            unmatched.append(token)
        worker_intervals.setdefault(worker, []).append((begin, end))
        decoded.append(
            Copy(
                token,
                invocation,
                worker,
                begin,
                end,
                "tx" if flags & 3 == copies.TX else "rx",
                page,
                flags,
                length,
                before[:length],
                after[:length],
            )
        )
    for intervals in worker_intervals.values():
        ordered = sorted(intervals)
        _check(
            all(a[1] < b[0] for a, b in zip(ordered, ordered[1:], strict=False)),
            "rm-gsp-copy-overlap",
        )
    _check(events == set(range(1, clock + 1)), "rm-gsp-clock")
    _check(
        (len(unmatched), len(opaque), len(unsupported))
        == (orphan_count, opaque_count, unsupported_count),
        "rm-gsp-counters",
    )
    _check(
        raw_copies[rpc_reserved * copies.RECORD_BYTES :]
        == bytes((copies.LIMIT - rpc_reserved) * copies.RECORD_BYTES),
        "rm-gsp-tail",
    )
    check_current()
    return Batch(calls, tuple(decoded), tuple(unmatched), tuple(opaque), tuple(unsupported))
