"""Closed original capture types and full Raw-before-interpretation layout."""

from io import StringIO

import pytest
from gpu_platform_agent import rm_control_copy_capture as prior
from gpu_platform_agent import rm_control_queue_capture as m
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_agent.rm_history_actor_port import _HistoryPort
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_joint_history_transport import coverage
from test_rm_control_queue_decode import material


def empty_capture(monkeypatch, cls=m._ControlQueueCapture):
    class Graph:
        def __init__(self, current, scope, *, compact):
            assert compact
            self.native = object()

    monkeypatch.setattr(m._ControlQueueCapture, "_graph_type", lambda _: Graph)
    return cls(lambda: None, object())


def test_explicit_factory_keeps_closed_original_profile_and_unchanged_native_capacities(
    monkeypatch,
):
    value = object.__new__(history.OriginalRMHistoryCapture)
    value.MODE = wire.CONTROL_QUEUE_MODE
    assert history.PROFILES[history.CONTROL_QUEUE_PROFILE] == wire.CONTROL_QUEUE_MODE
    assert value._trace_factory() is m._ControlQueueCapture
    assert value._trace_types() == {_HistoryPort, m._ControlQueueCapture}
    capture = empty_capture(monkeypatch)
    assert capture._copy_type() is m._ControlQueueTrace
    capture.MODE = wire.CONTROL_COPY_MODE
    with pytest.raises(ValueError):
        capture._owned()
    assert (prior._ControlCopyTrace.UNBOUND_BYTES, prior._ControlCopyTrace.UNBOUND_LIMIT) == (
        16,
        384,
    )
    assert (m._ControlQueueTrace.UNBOUND_BYTES, m._ControlQueueTrace.UNBOUND_LIMIT) == (8, 512)
    trace = object.__new__(m._ControlQueueTrace)
    assert trace.kinds() == ("return", "entry", "recognition-entry", "queue-memset", "queue-free")
    assert [trace.function(k) for k in trace.kinds()] == [b"os_mem_copy\0"] * 2 + [
        b"os_get_system_time\0",
        b"os_mem_set\0",
        b"os_free_mem\0",
    ]
    assert all(trace.probe_offset(k) == 0 for k in trace.kinds())


def test_derived_capture_cannot_install_as_an_original_source(monkeypatch):
    class Derived(m._ControlQueueCapture):
        pass

    with pytest.raises(ValueError):
        empty_capture(monkeypatch, Derived)._owned()


def test_compact_type_is_explicit_same_hooks_FDs_and_raw_budget_not_fallback(monkeypatch):
    value = object.__new__(history.OriginalRMHistoryCapture)
    value.MODE = wire.CONTROL_QUEUE_COMPACT_MODE
    assert history.PROFILES[history.CONTROL_QUEUE_COMPACT_PROFILE] == value.MODE
    assert value._trace_factory() is m._CompactControlQueueCapture
    assert value._trace_types() == {_HistoryPort, m._CompactControlQueueCapture}
    capture = empty_capture(monkeypatch, m._CompactControlQueueCapture)
    assert capture._copy_type() is m._CompactControlQueueTrace
    assert (capture._copy_type().UNBOUND_BYTES, capture._copy_type().UNBOUND_LIMIT) == (4, 1024)
    assert wire.frame_sizes(capture.MODE) == wire.frame_sizes(wire.CONTROL_QUEUE_MODE)
    trace = object.__new__(m._CompactControlQueueTrace)
    old = object.__new__(m._ControlQueueTrace)
    assert trace.kinds() == old.kinds()
    assert [trace.function(k) for k in trace.kinds()] == [old.function(k) for k in old.kinds()]
    capture.MODE = wire.CONTROL_QUEUE_MODE
    with pytest.raises(ValueError):
        capture._owned()


@pytest.mark.parametrize("fault", ["fd", "identity", "target"])
def test_every_extra_map_and_original_target_is_rechecked_before_data_read(monkeypatch, fault):
    trace = object.__new__(m._ControlQueueTrace)
    trace.extra_fds = tuple(range(61, 67))
    trace.extra_pins = tuple((fd, fd + 100) for fd in trace.extra_fds)
    trace.receipt_targets, trace.window_targets = (16, 32, 48), (64, 80, 96)
    trace.targets_pin = trace.receipt_targets, trace.window_targets
    trace.layout_pin = trace.COMPACT, trace.UNBOUND_BYTES, trace.UNBOUND_LIMIT
    monkeypatch.setattr(prior._ControlCopyTrace, "_fresh", lambda _: None)
    trace._identity = lambda fd, shape: (fd, fd + 101 if fault == "identity" else fd + 100)
    if fault == "fd":
        trace.extra_fds = (71, *trace.extra_fds[1:])
    elif fault == "target":
        trace.receipt_targets = (16, 32, 52)
    with pytest.raises(ValueError):
        trace._fresh()


@pytest.mark.parametrize(
    "listing",
    [
        "",
        "os_get_system_time\n",
        "os_get_system_time [other]\n",
        "os_get_system_time [nvidia]\n" * 2,
        "x" * 4096,
    ],
)
def test_all_target_resolution_and_availability_precede_inherited_hook_effects(
    monkeypatch, listing
):
    capture = empty_capture(monkeypatch)
    seen = []
    monkeypatch.setattr(capture, "_current", lambda: None)
    monkeypatch.setattr(
        prior._ControlCopyCapture, "_prepare", lambda _: seen.append("parent-read-only-layout")
    )
    monkeypatch.setattr(m, "receipt_targets", lambda _: (16, 32, 48))
    monkeypatch.setattr(m, "window_targets", lambda _: (64, 80, 96))
    monkeypatch.setattr(m.Path, "open", lambda _: StringIO(listing))
    with pytest.raises(ValueError):
        capture._prepare()
    assert seen == ["parent-read-only-layout"]


@pytest.mark.parametrize("failure", [False, "early", "rows"])
@pytest.mark.parametrize("cls", [m._ControlQueueCapture, m._CompactControlQueueCapture])
def test_sample_retains_fixed_partial_tables_without_semantics_and_consumes_parent_first(
    monkeypatch, failure, cls
):
    capture = empty_capture(monkeypatch, cls)
    trace = object.__new__(capture._copy_type())
    trace.extra_fds = (61, 62, 63, 64, 65, 66)
    capture.copy_trace = capture.copy_pin = trace
    seen = []
    monkeypatch.setattr(m._ControlQueueTrace, "_fresh", lambda _: seen.append("fresh"))

    def parent(_):
        assert "parent-consumed" not in seen
        seen.append("parent-consumed")
        return dict(
            mode=wire.CONTROL_QUEUE_MODE,
            frames=material()["frames"][:27],
            status=dict(scope_matches=True, stable=True, sealed=True),
        ), []

    def read(fd, index, size):
        if fd in {63, 66}:
            assert "parent-consumed" in seen
        if failure == "early" and fd == 61 or failure == "rows" and fd == 63 and index == 10:
            raise ValueError("TEST-partial-map")
        return bytes([fd]) * size  # deliberately nonsemantic/invalid; Raw must keep it

    trace.read = read
    capture.final_links = lambda: coverage(wire.CONTROL_QUEUE_MODE)
    monkeypatch.setattr(prior._ControlCopyCapture, "sample", parent)
    if failure:
        with pytest.raises(ValueError):
            capture.sample()
    else:
        raw, links = capture.sample()
        assert len(raw["frames"]) == 32 and len(links) == 46
        assert raw["frames"][28] == bytes([63]) * (384 * 4)
        assert raw["frames"][29] == bytes([64]) * 64
        assert raw["frames"][31] == bytes([66]) * (128 * 24)
        assert raw["status"]["stable"]
    assert seen.count("parent-consumed") == (0 if failure == "early" else 1)
    before = list(seen)
    with pytest.raises(ValueError):
        capture.sample()
    assert seen == before


@pytest.mark.parametrize(
    "field,value", [("COMPACT", False), ("UNBOUND_BYTES", 8), ("UNBOUND_LIMIT", 512)]
)
def test_compact_original_map_layout_is_pinned_before_any_extra_read(monkeypatch, field, value):
    trace = object.__new__(m._CompactControlQueueTrace)
    trace.layout_pin = trace.COMPACT, trace.UNBOUND_BYTES, trace.UNBOUND_LIMIT
    monkeypatch.setattr(prior._ControlCopyTrace, "_fresh", lambda _: None)
    setattr(trace, field, value)
    with pytest.raises(ValueError):
        trace._fresh()


@pytest.mark.parametrize("fault", ["missing", "order", "duplicate", "program", "miss", "kind"])
def test_all46_original_links_and_all_new_metadata_are_pinned(fault):
    from copy import deepcopy

    rows = coverage(wire.CONTROL_QUEUE_MODE)
    previous = deepcopy(rows)
    wire.links(rows, previous, mode=wire.CONTROL_QUEUE_MODE)
    if fault == "missing":
        rows.pop()
    elif fault == "order":
        rows[43], rows[44] = rows[44], rows[43]
    elif fault == "duplicate":
        rows[45]["link_id"] = rows[41]["link_id"]
    elif fault == "program":
        rows[45]["program_id"] += 1
    elif fault == "miss":
        previous[45]["kernel_probe_missed"] = 1
    else:
        rows[45]["kind"] = "control-copy:queue-free"
    with pytest.raises(ValueError):
        wire.links(rows, previous, mode=wire.CONTROL_QUEUE_MODE)
