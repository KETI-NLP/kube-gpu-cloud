"""LOCAL shared original hooks, exact maps and one opaque sealed read."""

import struct
from types import SimpleNamespace

import pytest
from gpu_platform_agent import rm_close_free_trace as m
from gpu_platform_evidence.runtime_gsp_diagnostic import OUTER_CLOSE_MODE


def test_shared_factory_adds_private_maps_not_another_return_probe():
    capture = object.__new__(m._CloseFreeCapture)
    assert capture.MODE == OUTER_CLOSE_MODE
    assert capture._copy_type() is m._CloseFreeQueueTrace
    trace = object.__new__(m._CloseFreeQueueTrace)
    assert trace.kinds() == ("return", "entry", "recognition-entry", "queue-memset", "queue-free")
    assert trace.function("entry") == trace.function("return") == b"os_mem_copy\0"
    assert trace.function("recognition-entry") == b"os_get_system_time\0"
    assert all(trace.probe_offset(k) == 0 for k in trace.kinds())
    assert m.FRAME_SIZES == (128, 86016, 3072) and len(m.SHAPES) == 6

    class Other(m._CloseFreeCapture):
        pass

    with pytest.raises(ValueError):
        object.__new__(Other)._copy_type()
    with pytest.raises(ValueError):
        m._CloseFreeQueueTrace(SimpleNamespace())


@pytest.mark.parametrize("fault", [None, "unsealed", "active", "changed-native", "read"])
def test_same_original_seal_single_opaque_read_never_rearms(fault):
    value = object.__new__(m._CloseFreeQueueTrace)
    value.free_read_attempted = False
    value._fresh = lambda: None
    raw = bytearray(328)
    struct.pack_into("<Q", raw, 8, 1 if fault == "unsealed" else 2)
    struct.pack_into("<Q", raw, 32, int(fault == "active"))
    calls = []

    def native():
        calls.append(1)
        if fault == "changed-native" and len(calls) > 1:
            raw[0] ^= 1
        return bytes(raw)

    value.native = SimpleNamespace(_map=native)
    value.free_fds = (10, 11, 12, 13, 14, 15)

    def read(fd, index, size):
        if fault == "read":
            raise ValueError("TEST read failed")
        return bytes(size)

    value.read = read
    if fault:
        with pytest.raises(ValueError):
            value.sample_free()
    else:
        assert tuple(map(len, value.sample_free())) == m.FRAME_SIZES
    with pytest.raises(ValueError):
        value.sample_free()


def test_native_seal_is_held_by_both_components_not_dropped_between_them():
    from test_rm_close_free_program import VM

    v = VM()
    v.start_control()
    v.end_control()
    v.bind()
    seen = []
    original = v.before_helper

    def hook(instance, number, registers):
        if original:
            original(instance, number, registers)
        if number == 1 and registers[1] == 60:
            seen.append(v.get(v.STATE + 32))

    v.before_helper = hook
    v.free_copy("entry", shared=True)
    v.free_copy("return", shared=True)
    v.free_poll(shared=True)
    assert v.counts() == (1, 1, 0, 2, 0, 0, 0, 1)
    assert seen and all(n == 1 for n in seen)
    assert v.get(v.STATE + 32) == v.get(v.STATE + 48) == 0
    assert v.get(v.COPY_STATE + 56) == 2  # original copy and poll obligations retained too


def test_changed_original_tail_is_not_guessed_or_patched():
    from gpu_platform_agent import rm_close_free_program as p

    with pytest.raises(ValueError):
        p.compose(bytes(64), bytes(64))
    with pytest.raises(ValueError):
        p.compose(b"bad", b"bad")
