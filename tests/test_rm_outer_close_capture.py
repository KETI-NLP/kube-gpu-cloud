"""LOCAL closed outer-close factory, fixed public ABI and opaque Raw retention."""

from io import StringIO

import pytest
from gpu_platform_agent import rm_close_span_capture as m
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_agent.rm_history_actor_port import _HistoryPort
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_joint_history_transport import coverage
from test_rm_control_queue_capture import empty_capture
from test_rm_outer_close_decode import material


def test_explicit_v2_keeps_original_native_factory_and_user_cut(monkeypatch):
    value = object.__new__(history.OriginalRMHistoryCapture)
    value.MODE = wire.OUTER_CLOSE_MODE
    assert history.PROFILES[history.OUTER_CLOSE_PROFILE] == value.MODE
    assert value._trace_factory() is m._OuterCloseCapture
    assert value._trace_types() == {_HistoryPort, m._OuterCloseCapture}
    assert value.MODE in history.process_windows.DERIVED_MODES
    assert wire.frame_sizes(value.MODE) == (*wire.frame_sizes(wire.CLOSE_SPAN_MODE), 64, 512)
    assert sum(wire.frame_sizes(value.MODE)) == 383904
    trace = object.__new__(m._OuterCloseTrace)
    assert trace.kinds() == ("destroy-return", "destroy-entry")
    assert all(
        trace.function(k) == b"nvidia_close\0" and trace.probe_offset(k) == 0 for k in trace.kinds()
    )
    assert trace._shapes()[-1] == (2, 4, 8, 64, 0)
    cap = empty_capture(monkeypatch, m._OuterCloseCapture)
    cap._owned()
    cap.MODE = wire.CLOSE_SPAN_MODE
    with pytest.raises(ValueError):
        cap._owned()

    class Unknown(m._OuterCloseCapture):
        pass

    with pytest.raises(ValueError):
        empty_capture(monkeypatch, Unknown)._owned()


@pytest.mark.parametrize(
    "listing", ["", "nvidia_close\n", "nvidia_close [other]\n", "nvidia_close [nvidia]\n" * 2]
)
def test_public_symbol_check_precedes_all_inherited_effects(monkeypatch, listing):
    cap = empty_capture(monkeypatch, m._OuterCloseCapture)
    seen = []
    monkeypatch.setattr(m._CloseSpanCapture, "_prepare", lambda _: seen.append("parent-read-only"))
    monkeypatch.setattr(m.Path, "open", lambda _: StringIO(listing))
    with pytest.raises(ValueError):
        cap._prepare()
    assert seen == ["parent-read-only"]


@pytest.mark.parametrize("fault", ["map", "threads", "counter", "rows", "identity", "native"])
def test_every_owned_map_and_original_native_is_checked_before_data(monkeypatch, fault):
    native = object.__new__(m._ClientContextNative)
    native.owner, native.cpus = (1, 1), (0,)
    native._fresh = lambda: None
    trace = object.__new__(m._OuterCloseTrace)
    trace.native, trace.owner, trace.cpus = native, native.owner, native.cpus
    trace.pin = native, trace.owner, trace.cpus
    trace.map_fd, trace.threads_fd, trace.extra_fds = 10, 11, (12, 13)
    trace._identity = lambda fd, shape: (fd, fd + 100)
    trace.extra_pins = trace._map_identities()
    monkeypatch.setattr(m._UVMTrace, "_fresh", lambda _: None)
    if fault == "map":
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


@pytest.mark.parametrize("failure", [False, "early", "rows", "drift"])
def test_one_sample_retains_nonsemantic_bytes_after_parent_consumed(monkeypatch, failure):
    cap = empty_capture(monkeypatch, m._OuterCloseCapture)
    trace = object.__new__(m._OuterCloseTrace)
    trace.extra_fds = (12, 13)
    trace._fresh = lambda: None
    cap.outer_trace = cap.outer_pin = trace
    seen = []

    def parent(_):
        seen.append("parent")
        raw = material()
        return dict(raw, frames=raw["frames"][:-2]), []

    def read(fd, index, size):
        if fd == 13:
            assert seen == ["parent"]
        if failure == "early" and fd == 12 or failure == "rows" and fd == 13:
            raise ValueError("TEST read failed")
        return bytes([fd + int(failure == "drift" and bool(seen))]) * size

    trace.read = read
    cap.final_links = lambda: coverage(wire.OUTER_CLOSE_MODE)
    monkeypatch.setattr(m._CloseSpanCapture, "sample", parent)
    if failure in {"early", "rows"}:
        with pytest.raises(ValueError):
            cap.sample()
    else:
        raw, links = cap.sample()
        assert len(raw["frames"]) == 36 and len(links) == 50
        assert raw["status"]["stable"] is (failure != "drift")
        assert raw["frames"][-1] == bytes([13 + int(failure == "drift")]) * 512
    with pytest.raises(ValueError):
        cap.sample()
