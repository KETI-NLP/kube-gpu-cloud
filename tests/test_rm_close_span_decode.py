"""Synthetic committed close spans; no firmware, physical or accounting grant."""

import struct
from copy import deepcopy
from dataclasses import fields

import pytest
from gpu_platform_agent import rm_close_span_decode as m
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_compact_control_queue_decode import material as parent
from test_rm_task_page_origins import tracescope


def material(scope=None, *, pending=False, missing=False):
    raw = parent(scope, obligations=((1, 1),) * 574)
    rows = bytearray(1024)
    n = struct.unpack_from("<Q", raw["frames"][22])[0]
    assert n == 2
    count = n - int(missing)
    returned = count - int(pending)
    clock = count + returned
    for i in range(count):
        end = not pending or i < count - 1
        struct.pack_into(
            "<4I",
            rows,
            i * 16,
            3 if end else 1,
            i * 2 + 1,
            i * 2 + 2 if end else 0,
            27 if end else 0,
        )
    state = struct.pack("<4Q", count, clock, count - returned, returned)
    return dict(raw, mode=wire.CLOSE_SPAN_MODE, frames=(*raw["frames"], state * 2, bytes(rows)))


@pytest.mark.parametrize(
    "pending,missing", [(False, False), (True, False), (False, True), (True, True)]
)
def test_original_close_return_and_missing_spans_do_not_resolve_firmware(pending, missing):
    scope = tracescope()
    raw = material(scope, pending=pending, missing=missing)
    before = deepcopy(raw)
    value = m.decode(raw, scope, current=lambda: scope)
    assert raw == before and len(value.spans) == 2 - missing
    assert len(value.original.unbound_events) == 574
    assert all(getattr(value, f.name) is False for f in fields(value) if not f.init)
    assert all(getattr(s, f.name) is False for s in value.spans for f in fields(s) if not f.init)
    assert sum(s.returned is None for s in value.spans) == pending
    assert (
        sum(reason == "original-close-entry-unobserved" for _, reason in value.unresolved)
        == missing
    )
    assert not value.original.physical_authority


@pytest.mark.parametrize(
    "fault",
    [
        "mode",
        "frames",
        "unstable",
        "count",
        "clock",
        "pending",
        "returns",
        "tail",
        "phase",
        "duplicate-clock",
        "marker",
        "unreturned-free",
        "current",
    ],
)
def test_malformed_or_stale_committed_bytes_never_inferred_or_repaired(fault):
    raw = material()
    fs = [bytearray(f) for f in raw["frames"]]
    if fault == "mode":
        raw["mode"] = wire.CONTROL_QUEUE_COMPACT_MODE
    elif fault == "frames":
        fs.pop()
    elif fault == "unstable":
        fs[-2][32] ^= 1
    elif fault in {"count", "clock", "pending", "returns"}:
        offset = {"count": 0, "clock": 8, "pending": 16, "returns": 24}[fault]
        for at in (offset, offset + 32):
            struct.pack_into("<Q", fs[-2], at, 65)
    elif fault == "tail":
        fs[-1][32] = 1
    elif fault == "phase":
        struct.pack_into("<I", fs[-1], 0, 7)
    elif fault == "duplicate-clock":
        struct.pack_into("<I", fs[-1], 20, 1)
    elif fault == "marker":
        struct.pack_into("<I", fs[-1], 12, 0)
    elif fault == "unreturned-free":
        # A valid parent can retain live private storage, but not claim close return.
        state = struct.pack("<4Q", 2, 2, 0, 0)
        fs[22] = bytearray(state * 2)
        fs[23] = bytearray(
            struct.pack("<4I", 1, 3, 1, 0) + struct.pack("<4I", 1, 3, 2, 0) + bytes(992)
        )
    scope = tracescope()
    with pytest.raises(ValueError):
        m.decode(
            dict(raw, frames=tuple(bytes(f) for f in fs)),
            scope,
            current=lambda: None if fault == "current" else scope,
        )
