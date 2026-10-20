"""Synthetic original outer-close snapshots; no post-return completion adoption."""

import struct
from copy import deepcopy
from dataclasses import fields

import pytest
from gpu_platform_agent import rm_outer_close_decode as m
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_rm_close_span_decode import material as parent
from test_rm_task_page_origins import tracescope


def material(scope=None, *, pending=False, missing=False, private=27, status=0):
    raw = parent(scope)
    # Model a control-device route BEFORE its new Raw COMMIT: no inner callback.
    fs = (*raw["frames"][:-2], bytes(64), bytes(1024))
    count = 2 - int(missing)
    returned = count - int(pending)
    clock = count + returned
    rows = bytearray(512)
    for i in range(count):
        end = not pending or i < count - 1
        packed = (
            (3 if end else 1)
            | ((i * 2 + 1) << 8)
            | ((i * 2 + 2) << 16 if end else 0)
            | (private << 24 if end else 0)
        )
        struct.pack_into("<2I", rows, i * 8, packed, status & 0xFFFFFFFF if end else 0)
    header = struct.pack("<4Q", count, clock, count - returned, returned)
    return dict(raw, mode=wire.OUTER_CLOSE_MODE, frames=(*fs, header * 2, bytes(rows)))


@pytest.mark.parametrize("private,status", [(27, 0), (3, 0), (7, 0), (27, -1), (27, 42)])
def test_original_Root_joins_outer_file_even_without_inner_callback_but_never_firmware(
    private, status
):
    scope = tracescope()
    raw = material(scope, private=private, status=status)
    before = deepcopy(raw)
    value = m.decode(raw, scope, current=lambda: scope)
    assert raw == before and len(value.spans) == 2 and not value.original.spans
    assert value.original.unresolved  # preserved missing inner callbacks, not a universal gate
    assert all(
        s.close_status == status and s.private_phase_at_return == private for s in value.spans
    )
    assert value.roots[0].source_private_generation == (scope.capture_epoch, 1)
    assert (
        value.roots[0].source_close_return_observed and value.roots[0].client_close_return_observed
    )
    assert all(getattr(value, f.name) is False for f in fields(value) if not f.init)
    assert all(
        getattr(s, f.name) is False
        for s in (*value.spans, *value.roots)
        for f in fields(s)
        if not f.init
    )
    assert any(r == "typed-firmware-root-free-response-unresolved" for _, r in value.unresolved)
    if private != 27:
        assert any(r == "private-free-not-returned-at-outer-return" for _, r in value.unresolved)


@pytest.mark.parametrize("pending,missing", [(True, False), (False, True), (True, True)])
def test_missing_return_or_entry_is_not_inferred_from_final_storage_cleanup(pending, missing):
    scope = tracescope()
    value = m.decode(
        material(scope, pending=pending, missing=missing), scope, current=lambda: scope
    )
    assert (
        len(value.spans) == 2 - missing and sum(s.returned is None for s in value.spans) == pending
    )
    assert value.original.original.original.original.original.files[0].cleanup_returned is not None
    assert not value.physical_authority


@pytest.mark.parametrize(
    "fault",
    [
        "mode",
        "frames",
        "drift",
        "count",
        "clock",
        "pending",
        "returns",
        "tail",
        "phase",
        "entry",
        "end",
        "private",
        "status-without-return",
        "free-regression",
        "current",
    ],
)
def test_invalid_packed_state_original_phase_and_current_are_not_repaired(fault):
    scope = tracescope()
    raw = material(scope)
    fs = [bytearray(f) for f in raw["frames"]]
    if fault == "mode":
        raw["mode"] = wire.CLOSE_SPAN_MODE
    elif fault == "frames":
        fs.pop()
    elif fault == "drift":
        fs[-2][32] ^= 1
    elif fault in {"count", "clock", "pending", "returns"}:
        at = {"count": 0, "clock": 8, "pending": 16, "returns": 24}[fault]
        for offset in (at, at + 32):
            struct.pack_into("<Q", fs[-2], offset, 65)
    elif fault == "tail":
        fs[-1][16] = 1
    elif fault == "phase":
        fs[-1][0] = 7
    elif fault == "entry":
        fs[-1][1] = 0
    elif fault == "end":
        fs[-1][2] = 1
    elif fault == "private":
        fs[-1][3] = 28
    elif fault == "status-without-return":
        raw = material(scope, pending=True)
        fs = [bytearray(f) for f in raw["frames"]]
        fs[-1][12] = 1
    elif fault == "free-regression":
        state = struct.pack("<4Q", 2, 2, 0, 0)
        fs[22] = bytearray(state * 2)
        fs[23] = bytearray(
            struct.pack("<4I", 1, 3, 1, 0) + struct.pack("<4I", 1, 3, 2, 0) + bytes(992)
        )
    with pytest.raises(ValueError):
        m.decode(
            dict(raw, frames=tuple(bytes(f) for f in fs)),
            scope,
            current=lambda: None if fault == "current" else scope,
        )
