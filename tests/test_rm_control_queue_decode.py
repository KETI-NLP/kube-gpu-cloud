"""Synthetic pre-COMMIT material only, never rewrites an actual saved Raw."""

import struct
from copy import deepcopy
from dataclasses import fields

import pytest
from gpu_platform_agent import rm_control_queue_decode as m
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_rm_control_copy_decode import material as copy_material
from test_rm_task_page_origins import tracescope


def material(scope=None, *, copies=2, receipts=1, obligations=()):
    scope = tracescope() if scope is None else scope
    parent = copy_material(scope, count=copies)
    fs = list(parent["frames"][:26])
    mixed = bytearray(512 * 8)
    if copies:
        task_id = struct.unpack_from("<Q", fs[25], 24)[0]
    else:
        task_id = 1
    for i, (kind, qid) in enumerate(obligations):
        struct.pack_into("<2I", mixed, i * 8, task_id, kind | qid << 8)
    head = bytearray(fs[24])
    for at in (56, 120):
        struct.pack_into("<Q", head, at, len(obligations))
    fs[24] = bytes(head)
    qids = bytearray(384 * 4)
    for i in range(copies):
        struct.pack_into("<I", qids, i * 4, 257)
    other = sum(kind in {4, 8} for kind, _ in obligations)
    rh = struct.pack("<4Q", receipts, receipts, other, 0)
    rows = bytearray(128 * 24)
    for i in range(receipts):
        clock = 2 * copies
        struct.pack_into("<6I", rows, i * 24, clock | clock << 16, 3, task_id, 76, 7, 65537)
    return dict(
        parent,
        mode=wire.CONTROL_QUEUE_MODE,
        frames=(
            *fs,
            bytes(mixed),
            struct.pack(
                "<2Q", 1 if copies or obligations else 0, 1 if copies or obligations else 0
            ),
            bytes(qids),
            bytes(64),
            rh + rh,
            bytes(rows),
        ),
    )


def decode(raw=None):
    scope = tracescope()
    return m.decode(material(scope) if raw is None else raw, scope, current=lambda: scope)


def test_original_expected_poll_ties_only_one_control_pair_to_same_borrowed_MQI():
    raw = material()
    before = deepcopy(raw)
    view = decode(raw)
    assert len(view.receipts) == len(view.expected_responses) == 1 and not view.unresolved
    response = view.expected_responses[0]
    assert response.invocation[1] == 3 and response.tx[1] == 1 and response.rx[1] == 2
    assert response.original_outer_scalars_match
    assert response.observed_queue == ("observed-MQI", tracescope().capture_epoch, 1)
    assert all(getattr(view, f.name) is False for f in fields(view) if not f.init)
    assert all(getattr(response, f.name) is False for f in fields(response) if not f.init)
    assert not view.original.physical_authority and raw == before
    policy = view.original.original.original.original.original
    assert not policy.policy_history.core_controls
    assert (3, "unclassified-control") in policy.allocations.references.unresolved


def test_all_unbound_entry_and_poll_obligations_survive_without_native_or_return_adoption():
    raw = material(obligations=((1, 1), (2, 1), (4, 1), (8, 0)))
    view = decode(raw)
    assert [r.kind for r in view.unbound_events] == [
        "tx-entry",
        "rx-entry",
        "poll-without-native",
        "unclassified-helper-parent",
    ]
    assert len(view.original.unbound_entries) == 2
    assert all(r.native_or_return_adopted is False for r in view.unbound_events)
    assert view.unbound_events[-1].observed_queue is None and not view.physical_authority
    assert len(view.unresolved) == 4
    assert view.receipts[0].token != view.unbound_events[0].token


def test_public_returned_cache_metadata_is_not_request_identity_or_an_observer_grant():
    raw = material()
    fs = [bytearray(f) for f in raw["frames"]]
    # These two words are initialized0 in TX; RX returns output metadata.
    for at in (304 + 168, 304 + 288):
        struct.pack_into("<2I", fs[25], at, 66056, 0xFFFFFFFF)
    view = decode(dict(raw, frames=tuple(bytes(f) for f in fs)))
    assert len(view.expected_responses) == 1 and not view.unresolved
    response = view.expected_responses[0]
    assert response.returned_rmctrl_flags == 66056
    assert response.returned_rmctrl_access_right == 0xFFFFFFFF
    assert not response.physical_authority and not response.accounting_eligible
    assert not response.payload_identity_verified and not response.queue_incarnation_verified


@pytest.mark.parametrize("offset", [160, 164, 168, 172])
def test_changed_input_size_serialization_or_nonzero_initial_cache_metadata_is_unresolved(offset):
    raw = material()
    fs = [bytearray(f) for f in raw["frames"]]
    # TX words, mirrored before/after the same completed copy. No Raw repair.
    for at in (offset, offset + 120):
        fs[25][at] ^= 1
    view = decode(dict(raw, frames=tuple(bytes(f) for f in fs)))
    assert not view.expected_responses and view.unresolved
    assert not view.physical_authority and not view.accounting_eligible


@pytest.mark.parametrize(
    "fault",
    [
        "mode",
        "shape",
        "current",
        "counter-drift",
        "counter-limit",
        "qid-hole",
        "qid-change",
        "qid-tail",
        "transition",
        "transition-reserved",
        "mixed-tail",
        "mixed-count",
        "unbound-task",
        "unbound-flags",
        "unbound-queue",
        "unknown-count",
        "partial-receipt",
        "receipt-tail",
        "receipt-phase",
        "receipt-call",
        "receipt-task",
        "clock",
        "receipt-queue",
        "receipt-reserved",
    ],
)
def test_partial_or_changed_original_queue_receipt_is_not_repaired_or_rebound(fault):
    scope = tracescope()
    raw = material(scope, obligations=((4, 1),))
    fs = [bytearray(f) for f in raw["frames"]]
    if fault == "mode":
        raw["mode"] = wire.CONTROL_COPY_MODE
    elif fault == "shape":
        fs.pop()
    elif fault == "counter-drift":
        struct.pack_into("<Q", fs[27], 8, 2)
    elif fault == "counter-limit":
        struct.pack_into("<2Q", fs[27], 0, 129, 129)
    elif fault in {"qid-hole", "qid-change", "qid-tail"}:
        at, value = (
            (0, 0) if fault == "qid-hole" else (0, 513) if fault == "qid-change" else (383 * 4, 257)
        )
        struct.pack_into("<I", fs[28], at, value)
    elif fault in {"transition", "transition-reserved"}:
        fs[29][0 if fault == "transition" else 31] = 1
    elif fault == "mixed-tail":
        fs[26][-1] = 1
    elif fault == "mixed-count":
        for at in (56, 120):
            struct.pack_into("<Q", fs[24], at, 513)
    elif fault in {"unbound-task", "unbound-flags", "unbound-queue"}:
        struct.pack_into(
            "<I",
            fs[26],
            0 if fault == "unbound-task" else 4,
            999 if fault == "unbound-task" else 259 if fault == "unbound-flags" else 516,
        )
    elif fault == "unknown-count":
        for at in (16, 48):
            struct.pack_into("<Q", fs[30], at, 0)
    elif fault == "partial-receipt":
        for at in (8, 40):
            struct.pack_into("<Q", fs[30], at, 0)
    elif fault == "receipt-tail":
        fs[31][-1] = 1
    elif fault in {
        "receipt-phase",
        "receipt-call",
        "receipt-task",
        "clock",
        "receipt-queue",
        "receipt-reserved",
    }:
        at, value = {
            "receipt-phase": (20, 1),
            "receipt-call": (4, 999),
            "receipt-task": (8, 999),
            "clock": (0, 99),
            "receipt-queue": (20, 65538),
            "receipt-reserved": (20, 0x1010001),
        }[fault]
        struct.pack_into("<I", fs[31], at, value)
    with pytest.raises(ValueError):
        m.decode(
            dict(raw, frames=tuple(bytes(f) for f in fs)),
            scope,
            current=lambda: None if fault == "current" else scope,
        )


@pytest.mark.parametrize(
    "reason",
    [
        "wrong-sequence",
        "wrong-queue",
        "missing-RX",
        "duplicate-RX",
        "late-RX",
        "changed-control",
        "non-control",
        "duplicate-receipt",
        "reserved-control",
    ],
)
def test_ambiguous_or_unknown_metadata_is_retained_unresolved_not_selected_as_last_reply(reason):
    raw = material(
        copies=3 if reason == "duplicate-RX" else 2,
        receipts=2 if reason == "duplicate-receipt" else 1,
    )
    fs = [bytearray(f) for f in raw["frames"]]
    if reason == "wrong-sequence":
        struct.pack_into("<I", fs[31], 16, 99)
    elif reason == "wrong-queue":
        struct.pack_into("<2Q", fs[27], 0, 2, 2)
        struct.pack_into("<I", fs[31], 20, 65538)
    elif reason == "missing-RX":
        struct.pack_into("<I", fs[25], 304 + 36, 65)
    elif reason == "duplicate-RX":
        struct.pack_into("<I", fs[25], 2 * 304 + 36, 66)
    elif reason == "late-RX":
        struct.pack_into("<I", fs[31], 0, 2 | 3 << 16)
    elif reason == "changed-control":
        for at in (304 + 144, 304 + 264):
            fs[25][at] ^= 1
    elif reason == "non-control":
        struct.pack_into("<I", fs[31], 12, 103)
    elif reason == "reserved-control":
        for i in range(2):
            struct.pack_into("<I", fs[25], i * 304 + 36, (65 if i == 0 else 66) | 128)
    result = decode(dict(raw, frames=tuple(bytes(f) for f in fs)))
    assert not result.expected_responses and result.unresolved
    assert len(result.receipts) == (2 if reason == "duplicate-receipt" else 1)
    assert not result.physical_authority and not result.accounting_eligible


def test_quiet_empty_window_never_establishes_queue_birth_or_whole_GPU_inventory():
    result = decode(material(copies=0, receipts=0))
    assert not result.receipts and not result.expected_responses and not result.copy_queues
    assert not result.successful_queue_initialization_proven and not result.complete_GPU_inventory
