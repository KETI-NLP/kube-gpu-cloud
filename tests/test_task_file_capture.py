"""TEST adapters for original composite loader; no actual hook/GPU evidence."""

import ctypes as c
import os
import struct
import threading
from types import SimpleNamespace

import pytest
from gpu_platform_agent import rm_task_file_capture as m
from test_joint_history_transport import coverage
from test_rm_dispatch_completion import scope
from test_rm_task_file_custody import scenario


@pytest.fixture
def capture(monkeypatch):
    raw = scenario()[1]
    events, fault = [], {"value": None, "capacity_reads": 0}

    def initialize(self, current, selected):
        self.upstream, self.scope = current, selected
        self.owner = os.getpid(), threading.get_native_id()
        self.started = self.closed = self.sample_attempted = False
        self.close_result = None

        def capacity():
            fault["capacity_reads"] += 1
            if fault["value"] == "capacity":
                raise ValueError("TEST original capacity rejected")
            return m._TaskFileNative.CAPACITY

        self.native = SimpleNamespace(task_binding=(30, 31, 32), _capacity=capacity)
        self.traces = [SimpleNamespace(shared=(0, 0, 0, 0, 0, 0, 33))]
        from contextlib import ExitStack

        self.stack = ExitStack()

    def enter(self):
        self.started = True
        events.append("file-enter")
        self.stack.callback(lambda: events.append("file-close"))
        if fault["value"] == "file":
            raise OSError("TEST partial file setup")
        self.baseline_coverage = self.final_links()
        return self

    def arm(self):
        self._owned()
        assert self.final_links() == self.baseline_coverage
        events.append("arm")

    def sample(self):
        self._owned()
        assert not self.sample_attempted
        self.sample_attempted = True
        events.append("file-sample")
        return dict(raw, frames=raw["frames"][:19]), None

    class Birth:
        def __init__(self, native, *, rooted):
            assert rooted is True
            self.native, self.map_fd = native, 40

        def __enter__(self):
            events.append("wake-enter")
            if fault["value"] == "wake":
                raise OSError("TEST partial wake setup")
            return self

        def _fresh(self):
            if fault["value"] == "current":
                raise ValueError("TEST revoked current")

        def _coverage_rows(self):
            return coverage(m.program.MODE)[30:]

        def _bpf(self, command, value):
            assert command == 1
            fd, _, key, dest, _ = struct.unpack("=IIQQQ", value)
            index = c.c_uint32.from_address(key).value
            if fault["value"] == "read" and fd == 33 and index == 1:
                raise OSError("TEST partial creator lane")
            data = raw["frames"][19]
            if fd == 40:
                part = data[:64]
            elif fd == 31:
                part = data[128 + index * 16 : 144 + index * 16]
            elif fd == 32:
                part = data[4224 + index * 4 : 4228 + index * 4]
            else:
                assert fd == 33
                part = data[5248 + index * 4 : 5252 + index * 4]
            c.memmove(dest, part, len(part))

        def close(self):
            events.append("wake-close")

    monkeypatch.setattr(m._FileCapture, "__init__", initialize)
    monkeypatch.setattr(m._FileCapture, "__enter__", enter)
    monkeypatch.setattr(m._FileCapture, "arm", arm)
    monkeypatch.setattr(m._FileCapture, "sample", sample)
    monkeypatch.setattr(m._FileCapture, "final_links", lambda self: coverage(m.program.MODE)[:30])
    monkeypatch.setattr(m, "_InitialWakeTrace", Birth)
    return lambda: m._TaskFileCapture(lambda: None, scope()), events, fault, raw


def test_same_native_file_task_read_and_original_reverse_close(capture):
    factory, events, control, expected = capture
    t = factory().__enter__()
    t.arm()
    raw, links = t.sample()
    t.close()
    t.close()
    assert raw == expected and len(links) == 31
    assert control["capacity_reads"] == 1
    assert events == ["file-enter", "wake-enter", "arm", "file-sample", "wake-close", "file-close"]


@pytest.mark.parametrize("fault", ["file", "wake"])
def test_partial_install_uses_only_original_reverse_cleanup(capture, fault):
    factory, events, control, _ = capture
    control["value"] = fault
    t = factory()
    with pytest.raises(OSError):
        t.__enter__()
    assert t.closed and t.close_result and "arm" not in events
    assert events[-1] == "file-close"
    assert ("wake-close" in events) == (fault == "wake")


@pytest.mark.parametrize("fault", ["read", "current", "capacity"])
def test_failed_original_read_consumed_once_but_owned_cleanup_survives(capture, fault):
    factory, events, control, _ = capture
    t = factory().__enter__()
    t.arm()
    control["value"] = fault
    with pytest.raises((ValueError, OSError)):
        t.sample()
    control["value"] = None
    with pytest.raises(ValueError):
        t.sample()
    t.close()
    assert events[-2:] == ["wake-close", "file-close"] and events.count("file-sample") <= 1
    assert control["capacity_reads"] == (0 if fault == "current" else 1)


def test_duplicate_entry_cannot_close_live_capture(capture):
    factory, events, _, _ = capture
    t = factory().__enter__()
    with pytest.raises(ValueError):
        t.__enter__()
    assert not t.closed and "file-close" not in events
    t.close()


def test_replaced_wake_component_rejected_and_original_owned_cleanup_used(capture):
    factory, events, _, _ = capture
    t = factory().__enter__()
    old = t.birth
    t.birth = object()
    with pytest.raises(ValueError):
        t.arm()
    t.close()
    assert events[-2:] == ["wake-close", "file-close"]
    assert old is t.birth_pin
