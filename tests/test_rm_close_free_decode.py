"""LOCAL original Root and typed response/consumer, no authority promotion."""

import struct
from dataclasses import fields

import pytest
from gpu_platform_agent import rm_close_free_decode as m
from test_gsp_free_diagnostic import packet
from test_rm_allocation_inventory import ROOT
from test_rm_outer_close_decode import material as parent
from test_rm_task_page_origins import tracescope


def material(scope=None, *, private=1, poll=True, status=0, duplicate_tx=False, duplicate_rx=False):
    scope = scope or tracescope()
    original = parent(scope)
    rows = bytearray(m.program.LIMIT * m.program.ROW_BYTES)
    directions = ["tx", "rx"] + (["tx"] if duplicate_tx else []) + (["rx"] if duplicate_rx else [])
    for i, direction in enumerate(directions):
        raw = packet(direction, client=ROOT, object=ROOT, status=status if direction == "rx" else 0)
        at = i * m.program.ROW_BYTES
        struct.pack_into(
            "<8I",
            rows,
            at,
            3,
            private,
            1,
            1 if direction == "tx" else 2,
            i * 2 + 1,
            i * 2 + 2,
            1,
            0,
        )
        rows[at + 32 : at + 128] = raw
        rows[at + 128 : at + 224] = raw
    receipts = bytearray(m.program.RECEIPTS * 24)
    if poll:
        struct.pack_into("<6I", receipts, 0, private, 1, 1, 10, 99, len(directions) * 2)
    head = struct.pack(
        "<8Q", len(directions), len(directions), 0, len(directions) * 2, 0, 0, 0, int(poll)
    )
    return original, (head * 2, bytes(rows), bytes(receipts)), scope


def test_same_original_Root_typed_pair_and_expected_consumer_are_not_firmware_or_fence():
    projection, frames, scope = material()
    value = m.decode(projection, frames, scope, current=lambda: scope)
    assert len(value.copies) == 2 and len(value.receipts) == 1
    rx = value.copies[1]
    assert rx.original_Root_invocation == (scope.capture_epoch, 1)
    assert rx.typed_response_matched and rx.expected_consumer_observed
    assert all(getattr(value, f.name) is False for f in fields(value) if not f.init)
    assert all(
        getattr(row, f.name) is False for row in value.copies for f in fields(row) if not f.init
    )
    assert value.unresolved == (
        (2, "qualified-source-queue-incarnation-and-full-GPU-end-unresolved"),
    )
    assert not value.original.original.spans  # no inner callback required for control Root


@pytest.mark.parametrize(
    "fault",
    [
        "private",
        "poll-missing",
        "poll-later",
        "duplicate-poll",
        "duplicate-tx",
        "duplicate-rx",
        "status",
    ],
)
def test_no_temporal_numeric_or_nearest_sequence_adoption(fault):
    projection, frames, scope = material(
        private=2 if fault == "private" else 1,
        poll=fault != "poll-missing",
        status=42 if fault == "status" else 0,
        duplicate_tx=fault == "duplicate-tx",
        duplicate_rx=fault == "duplicate-rx",
    )
    fs = [bytearray(f) for f in frames]
    if fault == "poll-later":
        # Poll after a different copy interval cannot be used to close this RX.
        struct.pack_into("<I", fs[2], 20, 3)
    if fault == "duplicate-poll":
        for off in (56, 120):
            struct.pack_into("<Q", fs[0], off, 2)
        fs[2][24:48] = fs[2][:24]
    value = m.decode(projection, tuple(bytes(f) for f in fs), scope, current=lambda: scope)
    assert not value.physical_authority and value.unresolved
    if fault in {"private", "duplicate-tx", "duplicate-rx"}:
        assert not value.copies[1].typed_response_matched
    if fault in {"poll-missing", "poll-later", "duplicate-poll"}:
        assert not value.copies[1].expected_consumer_observed
    if fault == "status":
        assert any(reason == "Root-Free-response-status-nonzero" for _, reason in value.unresolved)


@pytest.mark.parametrize(
    "fault",
    [
        "shape",
        "drift",
        "error",
        "count",
        "clock",
        "pending",
        "tail",
        "phase",
        "gen",
        "kind",
        "direction",
        "reserved",
        "entry",
        "end",
        "queue",
        "copy-change",
        "checksum",
        "poll-kind",
        "poll-function",
        "poll-clock",
        "current",
    ],
)
def test_malformed_committed_evidence_is_rejected_not_repaired(fault):
    projection, frames, scope = material()
    fs = [bytearray(f) for f in frames]
    if fault == "shape":
        fs.pop()
    elif fault == "drift":
        fs[0][64] ^= 1
    elif fault in {"error", "count", "clock", "pending"}:
        offset = {"error": 16, "count": 0, "clock": 24, "pending": 40}[fault]
        for at in (offset, offset + 64):
            struct.pack_into("<Q", fs[0], at, 999)
    elif fault == "tail":
        fs[1][-1] = 1
    elif fault in {"phase", "gen", "kind", "direction", "reserved", "entry", "end", "queue"}:
        offset = {
            "phase": 0,
            "gen": 4,
            "kind": 8,
            "direction": 12,
            "reserved": 28,
            "entry": 16,
            "end": 20,
            "queue": 24,
        }[fault]
        struct.pack_into("<I", fs[1], offset, 999)
    elif fault == "copy-change":
        fs[1][128] ^= 1
    elif fault == "checksum":
        fs[1][32 + 64] ^= 1
        fs[1][128 + 64] ^= 1
    elif fault in {"poll-kind", "poll-function", "poll-clock"}:
        struct.pack_into(
            "<I", fs[2], {"poll-kind": 4, "poll-function": 12, "poll-clock": 20}[fault], 999
        )
    with pytest.raises(ValueError):
        m.decode(
            projection,
            tuple(bytes(f) for f in fs),
            scope,
            current=lambda: None if fault == "current" else scope,
        )
    assert frames[1][128:224] == frames[1][32:128]


def test_entry_without_original_return_remains_unresolved_not_completed_by_cleanup():
    projection, frames, scope = material(poll=False)
    fs = [bytearray(f) for f in frames]
    head = struct.pack("<8Q", 1, 0, 0, 1, 0, 1, 0, 0)
    fs[0] = bytearray(head * 2)
    fs[1][224:] = bytes(len(fs[1]) - 224)
    struct.pack_into("<I", fs[1], 0, 1)
    struct.pack_into("<I", fs[1], 20, 0)
    fs[1][128:224] = bytes(96)
    value = m.decode(projection, tuple(bytes(f) for f in fs), scope, current=lambda: scope)
    assert value.copies[0].returned is None
    assert (1, "original-copy-return-unobserved") in value.unresolved
