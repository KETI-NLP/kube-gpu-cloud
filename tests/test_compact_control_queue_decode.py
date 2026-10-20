"""Synthetic v2 only; immutable v1 Raw never gets re-encoded or promoted."""

import struct
from copy import deepcopy

import pytest
from gpu_platform_agent import rm_control_queue_decode as m
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_rm_control_queue_decode import material as legacy
from test_rm_task_page_origins import tracescope


def material(scope=None, *, obligations=(), **options):
    raw = legacy(scope, **options)
    fs = list(raw["frames"])
    head = bytearray(fs[24])
    for at in (56, 120):
        struct.pack_into("<Q", head, at, len(obligations))
    fs[24] = bytes(head)
    rows = bytearray(4096)
    for i, (kind, qid) in enumerate(obligations):
        struct.pack_into("<I", rows, i * 4, 1 | kind << 9 | qid << 13)
    fs[26] = bytes(rows)
    n = sum(kind in {4, 8} for kind, _ in obligations)
    fs[30] = struct.pack("<4Q", options.get("receipts", 1), options.get("receipts", 1), n, 0) * 2
    return dict(raw, mode=wire.CONTROL_QUEUE_COMPACT_MODE, frames=tuple(fs))


def decode(raw):
    scope = tracescope()
    return m.decode(raw, scope, current=lambda: scope)


@pytest.mark.parametrize("count", [0, 1, 384, 385, 512, 513, 574, 1024])
def test_all_unbound_copies_survive_old_384_and_512_limits_without_any_authority(count):
    raw = material(obligations=((1, 1),) * count)
    before = deepcopy(raw)
    view = decode(raw)
    assert len(view.unbound_events) == len(view.original.unbound_entries) == count
    assert len(view.unresolved) == count
    assert len(view.expected_responses) == 1
    assert not view.physical_authority and not view.accounting_eligible
    assert not view.original.physical_authority
    assert raw == before
    assert tuple(map(len, raw["frames"])) == wire.frame_sizes(wire.CONTROL_QUEUE_MODE)
    assert sum(map(len, raw["frames"])) == 382240


def test_all_four_kinds_are_retained_but_none_is_a_native_completion():
    view = decode(material(obligations=((1, 1), (2, 1), (4, 1), (8, 0))))
    assert [r.kind for r in view.unbound_events] == [
        "tx-entry",
        "rx-entry",
        "poll-without-native",
        "unclassified-helper-parent",
    ]
    assert [r.direction for r in view.original.unbound_entries] == ["tx", "rx"]
    assert all(not r.native_or_return_adopted for r in view.unbound_events)


@pytest.mark.parametrize(
    "packed",
    [
        0,
        1,
        257 | 1 << 9 | 1 << 13,
        1 | 3 << 9 | 1 << 13,
        1 | 1 << 9,
        1 | 1 << 9 | 129 << 13,
        1 | 8 << 9 | 1 << 13,
        1 | 1 << 9 | 1 << 13 | 1 << 21,
    ],
)
def test_noncanonical_or_unbound_packed_fields_are_not_masked_into_valid_evidence(packed):
    raw = material(obligations=((1, 1),))
    fs = list(raw["frames"])
    rows = bytearray(fs[26])
    struct.pack_into("<I", rows, 0, packed)
    fs[26] = bytes(rows)
    with pytest.raises(ValueError):
        decode(dict(raw, frames=tuple(fs)))


@pytest.mark.parametrize("fault", ["overflow", "tail", "v1-as-v2", "v2-as-v1", "current"])
def test_format_confusion_current_loss_and_overflow_remain_closed(fault):
    raw = material(obligations=((1, 1),))
    fs = [bytearray(f) for f in raw["frames"]]
    if fault == "overflow":
        for at in (56, 120):
            struct.pack_into("<Q", fs[24], at, 1025)
    elif fault == "tail":
        fs[26][-1] = 1
    elif fault == "v1-as-v2":
        raw = dict(legacy(obligations=((1, 1),)), mode=wire.CONTROL_QUEUE_COMPACT_MODE)
        fs = raw["frames"]
    elif fault == "v2-as-v1":
        raw = dict(raw, mode=wire.CONTROL_QUEUE_MODE)
    with pytest.raises(ValueError):
        m.decode(
            dict(raw, frames=tuple(bytes(f) for f in fs)),
            tracescope(),
            current=lambda: None if fault == "current" else tracescope(),
        )
