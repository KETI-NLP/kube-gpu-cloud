"""LOCAL closed factories, map identity and durable opaque layout, not GPU proof."""

from io import StringIO

import pytest
from gpu_platform_agent import rm_close_span_capture as m
from gpu_platform_agent import rm_control_queue_capture as parent
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_agent.rm_history_actor_port import _HistoryPort
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_joint_history_transport import coverage
from test_rm_close_span_decode import material
from test_rm_control_queue_capture import empty_capture


def test_original_explicit_profile_preserves_parent_and_held_user_window():
    value = object.__new__(history.OriginalRMHistoryCapture)
    value.MODE = wire.CLOSE_SPAN_MODE
    assert history.PROFILES[history.CLOSE_SPAN_PROFILE] == value.MODE
    assert value._trace_factory() is m._CloseSpanCapture
    assert value._trace_types() == {_HistoryPort, m._CloseSpanCapture}
    assert value.MODE in history.process_windows.DERIVED_MODES
    assert wire.frame_sizes(value.MODE) == (
        *wire.frame_sizes(wire.CONTROL_QUEUE_COMPACT_MODE),
        64,
        1024,
    )
    assert sum(wire.frame_sizes(value.MODE)) == 383328
    trace = object.__new__(m._CloseSpanTrace)
    assert trace.kinds() == ("destroy-return", "destroy-entry")
    assert all(
        trace.function(k) == b"nvidia_close_callback\0" and trace.probe_offset(k) == 0
        for k in trace.kinds()
    )


def test_closed_type_and_mode_cannot_be_substituted(monkeypatch):
    value = empty_capture(monkeypatch, m._CloseSpanCapture)
    value._owned()
    assert value._copy_type() is parent._CompactControlQueueTrace
    value.MODE = wire.CONTROL_QUEUE_COMPACT_MODE
    with pytest.raises(ValueError):
        value._owned()

    class Fake(m._CloseSpanCapture):
        pass

    with pytest.raises(ValueError):
        empty_capture(monkeypatch, Fake)._owned()


@pytest.mark.parametrize("fault", ["base-map", "threads", "counter", "rows", "identity", "native"])
def test_all_four_map_identities_and_original_native_checked_before_read(monkeypatch, fault):
    native = object.__new__(m._ClientContextNative)
    native.owner, native.cpus = (1, 1), (0,)
    native._fresh = lambda: None
    trace = object.__new__(m._CloseSpanTrace)
    trace.native, trace.owner, trace.cpus = native, native.owner, native.cpus
    trace.pin = native, trace.owner, trace.cpus
    trace.map_fd, trace.threads_fd, trace.extra_fds = 10, 11, (12, 13)
    trace._identity = lambda fd, shape: (fd, fd + 100)
    trace.extra_pins = trace._map_identities()
    monkeypatch.setattr(m._UVMTrace, "_fresh", lambda _: None)
    if fault == "base-map":
        trace.map_fd = 20
    elif fault == "threads":
        trace.threads_fd = 21
    elif fault == "counter":
        trace.extra_fds = (22, 13)
    elif fault == "rows":
        trace.extra_fds = (12, 23)
    elif fault == "identity":
        trace._identity = lambda fd, shape: (fd, fd + 101)
    else:
        native.owner = (2, 2)
    with pytest.raises(ValueError):
        trace._fresh()


@pytest.mark.parametrize(
    "listing",
    [
        "",
        "nvidia_close_callback\n",
        "nvidia_close_callback [other]\n",
        "nvidia_close_callback [nvidia]\n" * 2,
    ],
)
def test_availability_check_precedes_any_inherited_effect(monkeypatch, listing):
    value = empty_capture(monkeypatch, m._CloseSpanCapture)
    seen = []
    monkeypatch.setattr(
        parent._CompactControlQueueCapture, "_prepare", lambda _: seen.append("read-only-parent")
    )
    monkeypatch.setattr(m.Path, "open", lambda _: StringIO(listing))
    with pytest.raises(ValueError):
        value._prepare()
    assert seen == ["read-only-parent"]


@pytest.mark.parametrize("failure", [False, "early", "rows", "drift"])
def test_single_sample_retains_opaque_bytes_parent_consumed_before_rows(monkeypatch, failure):
    value = empty_capture(monkeypatch, m._CloseSpanCapture)
    trace = object.__new__(m._CloseSpanTrace)
    trace.extra_fds = (12, 13)
    value.close_trace = value.close_pin = trace
    trace._fresh = lambda: None
    seen = []

    def sample(_):
        seen.append("parent")
        return dict(material(), frames=material()["frames"][:-2]), []

    def read(fd, index, size):
        if fd == 13:
            assert seen == ["parent"]
        if failure == "early" and fd == 12 or failure == "rows" and fd == 13:
            raise ValueError("TEST read failed")
        return bytes([fd + int(failure == "drift" and bool(seen))]) * size

    trace.read = read
    value.final_links = lambda: coverage(wire.CLOSE_SPAN_MODE)
    monkeypatch.setattr(parent._CompactControlQueueCapture, "sample", sample)
    if failure in {"early", "rows"}:
        with pytest.raises(ValueError):
            value.sample()
    else:
        raw, links = value.sample()
        assert len(links) == 48 and len(raw["frames"]) == 34
        assert raw["status"]["stable"] is (failure != "drift")
        assert raw["frames"][-1] == bytes([13 + int(failure == "drift")]) * 1024
    with pytest.raises(ValueError):
        value.sample()
