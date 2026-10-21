"""LOCAL declared factory and fixed opaque frame/map ABI, no actual hooks here."""

import struct
from types import SimpleNamespace

import pytest
from gpu_platform_agent import rm_root_free_capture as m
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_evidence import runtime_gsp_diagnostic as wire


def empty_capture(monkeypatch, cls=m._RootFreeCapture):
    class Graph:
        def __init__(self, current, scope, *, compact):
            assert compact
            self.native = object()

    monkeypatch.setattr(m._RootFreeCapture, "_graph_type", lambda _: Graph)
    return cls(lambda: None, object())


def test_explicit_factory_and_limits_no_default_fallback_or_old_Raw_relabel(monkeypatch):
    value = object.__new__(history.OriginalRMHistoryCapture)
    value.MODE = wire.ROOT_FREE_MODE
    assert history.PROFILES[history.ROOT_FREE_PROFILE] == value.MODE
    assert (
        value._trace_factory() is m._RootFreeCapture
        and value.MODE in history.process_windows.DERIVED_MODES
    )
    trace = object.__new__(m._RootFreeTrace)
    assert trace.kinds() == ("return", "entry", "receipt") and trace.initial_state() == bytes(64)
    assert all(trace.probe_offset(k) == 0 for k in trace.kinds())
    assert (
        trace.function("return") == b"os_mem_copy\0"
        and trace.function("receipt") == b"os_get_system_time\0"
    )
    cap = empty_capture(monkeypatch, m._RootFreeCapture)
    cap._owned()
    cap.MODE = wire.OUTER_CLOSE_MODE
    with pytest.raises(ValueError):
        cap._owned()

    class Other(m._RootFreeCapture):
        pass

    with pytest.raises(ValueError):
        empty_capture(monkeypatch, Other)._owned()
    assert len(wire.frame_sizes(wire.ROOT_FREE_MODE)) == 31


@pytest.mark.parametrize("fault", [None, "active", "unsealed", "changed", "read"])
def test_same_sealed_original_native_and_read_once_before_interpretation(fault):
    t = object.__new__(m._RootFreeTrace)
    t.read_attempted = False
    t._fresh = lambda: None
    t.map_fd, t.rows_fd, t.receipts_fd = 10, 11, 12
    raw = bytearray(328)
    struct.pack_into("<Q", raw, 8, 1 if fault == "unsealed" else 2)
    struct.pack_into("<Q", raw, 32, int(fault == "active"))
    seen = []

    def native():
        seen.append(1)
        if len(seen) > 1 and fault == "changed":
            raw[0] ^= 1
        return bytes(raw)

    t.native = SimpleNamespace(_map=native)

    def read(fd, index, size):
        if fault == "read":
            raise ValueError("TEST missing bytes")
        return bytes(size)

    t.read = read
    if fault:
        with pytest.raises(ValueError):
            t.sample_free()
    else:
        assert tuple(map(len, t.sample_free())) == (128, 86016, 3072)
    with pytest.raises(ValueError):
        t.sample_free()
