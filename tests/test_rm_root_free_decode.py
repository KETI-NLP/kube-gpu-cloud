"""Synthetic NEW declared Root-Free Raw, never rewriting an actual saved Raw."""

import struct
from copy import deepcopy
from dataclasses import fields

import pytest
from gpu_platform_agent import rm_root_free_decode as m
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_gsp_free_diagnostic import checksum
from test_rm_close_free_decode import material as free_material
from test_rm_task_page_origins import tracescope


def material(scope=None, **options):
    original, extra, _ = free_material(scope, **options)
    fs = original["frames"]
    return dict(
        mode=wire.ROOT_FREE_MODE, frames=(*fs[:24], *fs[-4:], *extra), status=original["status"]
    )


def test_declared_full_provenance_in_one_Raw_keeps_original_Root_and_never_authority():
    scope = tracescope()
    raw = material(scope)
    before = deepcopy(raw)
    value = m.decode(raw, scope, current=lambda: scope)
    assert len(raw["frames"]) == 31 and sum(map(len, raw["frames"])) == 347408
    assert raw == before and len(value.copies) == 2 and len(value.receipts) == 1
    assert value.copies[1].original_Root_invocation == (scope.capture_epoch, 1)
    assert value.copies[1].typed_response_matched and value.copies[1].expected_consumer_observed
    assert (
        not value.close_spans
        and len(value.outer_spans) == 2
        and value.roots[0].source_close_return_observed
    )
    assert all(getattr(value, f.name) is False for f in fields(value) if not f.init)
    root = value.roots[0]
    assert root.matched_responses == (value.copies[1],)
    assert root.matched_responses[0] is value.copies[1]
    assert root.typed_response_observed and root.expected_consumer_observed
    assert root.successful_consumed_response_observed
    assert "typed-firmware-root-free-response-unresolved" in root.unresolved
    assert all(getattr(root, f.name) is False for f in fields(root) if not f.init)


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
        "rpc-status",
    ],
)
def test_Root_summary_keeps_missing_ambiguous_nonzero_and_unqualified_facts(fault):
    scope = tracescope()
    raw = material(
        scope,
        private=2 if fault == "private" else 1,
        poll=fault != "poll-missing",
        status=42 if fault == "status" else 0,
        duplicate_tx=fault == "duplicate-tx",
        duplicate_rx=fault == "duplicate-rx",
    )
    fs = [bytearray(f) for f in raw["frames"]]
    if fault == "poll-later":
        struct.pack_into("<I", fs[30], 20, 3)
    elif fault == "duplicate-poll":
        for offset in (56, 120):
            struct.pack_into("<Q", fs[28], offset, 2)
        fs[30][24:48] = fs[30][:24]
    elif fault == "rpc-status":
        start = 224 + 32  # second copy's original 96-byte RX
        packet = bytearray(fs[29][start : start + 96])
        struct.pack_into("<I", packet, 64, 42)
        packet = checksum(packet)
        fs[29][start : start + 96] = packet
        fs[29][start + 96 : start + 192] = packet
    raw = dict(raw, frames=tuple(bytes(f) for f in fs))
    before = deepcopy(raw)
    value = m.decode(raw, scope, current=lambda: scope)
    root = value.roots[0]
    assert raw == before and value.unresolved
    assert root.typed_response_observed == (
        fault not in {"private", "duplicate-tx", "duplicate-rx"}
    )
    assert root.expected_consumer_observed == (fault in {"status", "rpc-status"})
    assert not root.successful_consumed_response_observed
    assert "typed-firmware-root-free-response-unresolved" in root.unresolved
    assert all(getattr(root, f.name) is False for f in fields(root) if not f.init)


def test_Root_summary_rechecks_current_after_join_and_never_rewrites_Raw():
    scope = tracescope()
    raw = material(scope)
    before = deepcopy(raw)
    calls = []

    def current():
        calls.append(None)
        return scope

    m.decode(raw, scope, current=current)
    count = len(calls)
    calls.clear()

    def revoked_at_return():
        calls.append(None)
        return None if len(calls) == count else scope

    with pytest.raises(ValueError):
        m.decode(raw, scope, current=revoked_at_return)
    assert len(calls) == count and raw == before


@pytest.mark.parametrize(
    "fault", ["mode", "short", "order", "native", "inner", "outer", "Free", "current"]
)
def test_every_original_component_and_current_is_checked_after_COMMIT(fault):
    scope = tracescope()
    raw = material(scope)
    fs = list(raw["frames"])
    if fault == "mode":
        raw["mode"] = wire.OUTER_CLOSE_MODE
    elif fault == "short":
        fs.pop()
    elif fault == "order":
        fs[-1], fs[-2] = fs[-2], fs[-1]
    elif fault in {"native", "inner", "outer", "Free"}:
        index = {"native": 0, "inner": 24, "outer": 26, "Free": 28}[fault]
        data = bytearray(fs[index])
        data[-1] ^= 1
        fs[index] = bytes(data)
    with pytest.raises(ValueError):
        m.decode(
            dict(raw, frames=tuple(fs)),
            scope,
            current=lambda: None if fault == "current" else scope,
        )
