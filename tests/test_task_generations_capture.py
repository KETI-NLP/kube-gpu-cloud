"""TEST one-shot loader ownership/reverse cleanup; no real hooks or GPU."""

import ctypes as c
import struct
import threading

import pytest
from gpu_platform_agent import rm_task_generations_capture as m
from test_joint_history_transport import coverage
from test_rm_dispatch_completion import scope
from test_rm_task_generations import scenario


@pytest.fixture
def capture(monkeypatch):
    raw = scenario().projection()
    events = []
    fault = {"value": None}

    class Native:
        def __init__(self, current, selected):
            self.current, self.scope = current, selected
            self.task_binding = (30, 31, 32)

        def __enter__(self):
            self.current()
            events.append("native-enter")
            if fault["value"] == "native":
                raise OSError("TEST partial native setup")
            return self

        def _fresh(self):
            self.current()

        def arm(self):
            self.current()
            events.append("arm")

        def seal(self):
            events.append("seal")

        def sample(self):
            events.append("native-sample")
            return dict(raw, frames=raw["frames"][:3]), None

        def final_links(self):
            return coverage(m.program.MODE)[:2]

        def close(self):
            events.append("native-close")

    class Birth:
        def __init__(self, native):
            self.native = native
            self.map_fd = 40

        def __enter__(self):
            self._fresh()
            events.append("birth-enter")
            if fault["value"] == "birth":
                raise OSError("TEST partial wake hook")
            return self

        def _fresh(self):
            self.native._fresh()

        def _coverage_rows(self):
            return coverage(m.program.MODE)[2:]

        def close(self):
            events.append("birth-close")

        def _bpf(self, command, value):
            assert command == 1
            fd, _, key, dest, _ = struct.unpack("=IIQQQ", value)
            index = c.c_uint32.from_address(key).value
            if fd == 40:
                data = raw["frames"][3][:64]
            elif fd == 31:
                if fault["value"] == "read" and index == 1:
                    raise OSError("TEST partial task row")
                data = raw["frames"][3][128 + 16 * index : 144 + 16 * index]
            else:
                assert fd == 32
                data = raw["frames"][3][4224 + 4 * index : 4228 + 4 * index]
            c.memmove(dest, data, len(data))

    monkeypatch.setattr(m, "_TaskNative", Native)
    monkeypatch.setattr(m, "_InitialWakeTrace", Birth)
    monkeypatch.setattr(
        m,
        "_public_layout",
        lambda current, **kw: (1, 2, 3) if fault["value"] == "layout" else (8704, 1904, 2256),
    )
    return lambda: m._TaskCapture(lambda: None, scope()), events, fault, raw


def test_same_native_seal_full_rows_and_reverse_owned_close(capture):
    factory, events, _, expected = capture
    t = factory().__enter__()
    t.arm()
    t.seal()
    raw, links = t.sample()
    t.close()
    t.close()
    assert raw == expected and len(links) == 3
    assert events == [
        "native-enter",
        "birth-enter",
        "arm",
        "seal",
        "native-sample",
        "birth-close",
        "native-close",
    ]
    assert t.close_result


@pytest.mark.parametrize("step", ["layout", "native", "birth"])
def test_partial_install_does_not_arm_and_closes_only_attempted_owned_components(capture, step):
    factory, events, fault, _ = capture
    fault["value"] = step
    t = factory()
    with pytest.raises((ValueError, OSError)):
        t.__enter__()
    assert "arm" not in events and t.closed and t.close_result
    if step == "birth":
        assert events[-2:] == ["birth-close", "native-close"]
    if step == "native":
        assert events[-1] == "native-close"
    if step == "layout":
        assert events == []


def test_partial_map_copy_consumes_read_without_second_sample(capture):
    factory, events, fault, _ = capture
    t = factory().__enter__()
    t.arm()
    t.seal()
    fault["value"] = "read"
    with pytest.raises(OSError):
        t.sample()
    fault["value"] = None
    with pytest.raises(ValueError):
        t.sample()
    t.close()
    assert events.count("native-sample") == 1


def test_foreign_thread_cannot_arm_sample_or_consume_owned_close(capture):
    factory, events, _, _ = capture
    t = factory().__enter__()
    rejected = []

    def foreign():
        for action in (t.arm, t.sample, t.close):
            try:
                action()
            except ValueError:
                rejected.append(True)

    child = threading.Thread(target=foreign)
    child.start()
    child.join()
    assert len(rejected) == 3 and not t.closed and not t.sample_attempted
    t.close()
    assert events[-2:] == ["birth-close", "native-close"]


def test_original_components_cannot_be_replaced_after_install(capture):
    factory, _, _, _ = capture
    t = factory().__enter__()
    original = t.native
    t.native = object()
    with pytest.raises(ValueError):
        t.arm()
    t.native = original
    t.close()
