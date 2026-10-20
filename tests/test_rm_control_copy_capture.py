"""Closed loader/type/availability contract, no real hooks or addresses."""

from io import StringIO

import pytest
from gpu_platform_agent import rm_control_copy_capture as capture
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_agent.rm_history_actor_port import _HistoryPort
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_joint_history_transport import coverage


def empty_capture(monkeypatch, cls=capture._ControlCopyCapture):
    class Graph:
        def __init__(self, current, scope, *, compact):
            assert compact is True
            self.native = object()

    monkeypatch.setattr(capture._ControlCopyCapture, "_graph_type", lambda self: Graph)
    return cls(lambda: None, object())


def test_explicit_factory_reuses_original_client_native_and_no_firmware_fallback(monkeypatch):
    value = object.__new__(history.OriginalRMHistoryCapture)
    value.MODE = wire.CONTROL_COPY_MODE
    assert value._trace_factory() is capture._ControlCopyCapture
    assert value._trace_types() == {_HistoryPort, capture._ControlCopyCapture}
    assert history.PROFILES[history.CONTROL_COPY_PROFILE] == wire.CONTROL_COPY_MODE
    original = empty_capture(monkeypatch)
    original._owned()
    original.MODE = wire.FIRMWARE_CONTROL_MODE
    with pytest.raises(ValueError):
        original._owned()
    assert capture._ControlCopyTrace.THREAD_VALUE_BYTES == 64
    trace = object.__new__(capture._ControlCopyTrace)
    assert trace.initial_state() == bytes(64)
    for kind in trace.kinds():
        assert trace.function(kind) == b"os_mem_copy\0" and trace.probe_offset(kind) == 0


def test_derived_types_cannot_claim_the_closed_original_capture(monkeypatch):
    class Derived(capture._ControlCopyCapture):
        pass

    with pytest.raises(ValueError):
        empty_capture(monkeypatch, Derived)._owned()


def test_failed_first_copy_header_read_cannot_retry_or_rearm_before_parent_sample(monkeypatch):
    value = empty_capture(monkeypatch)
    trace = object.__new__(capture._ControlCopyTrace)
    value.copy_trace = value.copy_pin = trace
    trace.map_fd = 61
    seen = []
    monkeypatch.setattr(capture._ControlCopyTrace, "_fresh", lambda _: seen.append("fresh"))

    def failed(*_):
        seen.append("read")
        raise ValueError("TEST-first-header-read")

    trace.read = failed
    with pytest.raises(ValueError):
        value.sample()
    assert value.copy_read_attempted and not value.task_read_attempted
    before = list(seen)
    with pytest.raises(ValueError):
        value.sample()
    with pytest.raises(ValueError):
        value.arm()
    assert seen == before


@pytest.mark.parametrize(
    "listing",
    ["", "os_mem_copy [other]\n", "os_mem_copy\n", "os_mem_copy [nvidia]\n" * 2, "x" * 4096],
)
def test_exact_public_copy_availability_required_before_inherited_graph_effects(
    monkeypatch, listing
):
    value = empty_capture(monkeypatch)
    effects = []
    monkeypatch.setattr(value, "_current", lambda: None)
    monkeypatch.setattr(
        capture._ClientContextCapture,
        "_prepare",
        lambda self: effects.append("read-only-parent-layout"),
    )
    monkeypatch.setattr(capture, "_targets", lambda current: (16, 32))
    monkeypatch.setattr(capture.Path, "open", lambda self: StringIO(listing))
    with pytest.raises(ValueError):
        value._prepare()
    assert effects == ["read-only-parent-layout"]


def test_resolution_and_available_listing_currentness_not_an_address_or_permission_export(
    monkeypatch,
):
    monkeypatch.setattr(capture.Path, "open", lambda self: StringIO("os_mem_copy [nvidia]\n"))
    calls = []
    assert capture._available(lambda: calls.append(True)) is None and calls == [True, True]
    sequence = iter((None, "changed"))
    with pytest.raises(ValueError):
        capture._available(lambda: next(sequence))


@pytest.mark.parametrize("fault", ["missing", "order", "duplicate", "program", "miss", "kind"])
def test_all43_original_links_pinned_and_no_missed_callback_erasure(fault):
    from copy import deepcopy

    rows = coverage(wire.CONTROL_COPY_MODE)
    prior = deepcopy(rows)
    wire.links(rows, prior, mode=wire.CONTROL_COPY_MODE)
    if fault == "missing":
        rows.pop()
    elif fault == "order":
        rows[41], rows[42] = rows[42], rows[41]
    elif fault == "duplicate":
        rows[42]["link_id"] = rows[41]["link_id"]
    elif fault == "program":
        rows[42]["program_id"] += 1
    elif fault == "miss":
        prior[42]["BPF_recursion_missed"] = 1
    else:
        del rows[42]["kind"]
    with pytest.raises(ValueError):
        wire.links(rows, prior, mode=wire.CONTROL_COPY_MODE)
