"""Owned loader/copy/cleanup with TEST syscall adapters, no real kernel effects."""

import ctypes as c
import os
import struct
import threading

import pytest
from gpu_platform_agent import rm_import_invocation_capture as m
from gpu_platform_agent import runtime_gpu_host_execution as execution
from gpu_platform_agent import runtime_gsp_origin as origin
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_evidence.runtime_target_driver import V6
from test_joint_history_transport import coverage
from test_rm_dispatch_completion import scope
from test_rm_import_invocation import VM
from test_runtime_gpu_host_execution import declaration as declaration  # noqa: F401
from test_runtime_gpu_host_execution import target as target  # noqa: F401


@pytest.fixture
def capture(monkeypatch):
    v = VM()
    v.enter()
    v.returned()
    v.release(tid=88)
    projection = v.projection()
    events = []
    fault = {"value": None}
    owner = (os.getpid(), threading.get_native_id())

    class Native:
        def __init__(self, current, scope):
            self.current, self.scope = current, scope
            self.arm_attempted = self.seal_attempted = self.sample_attempted = False
            self.closed = False

        def _owned(self):
            assert owner == (os.getpid(), threading.get_native_id())

        def _fresh(self):
            self._owned()
            self.current()

        def __enter__(self):
            events.append("native-enter")
            return self

        def arm(self):
            assert not self.arm_attempted
            self.arm_attempted = True
            events.append("arm")

        def seal(self):
            assert self.arm_attempted and not self.seal_attempted
            self.seal_attempted = True

        def sample(self):
            assert self.seal_attempted and not self.sample_attempted
            self.sample_attempted = True
            events.append("native-sample")
            return dict(
                mode="rm-native-allocation-descriptors",
                frames=projection["frames"][:3],
                status=projection["status"],
            ), self.final_links()

        def final_links(self):
            return coverage(history.contract.IMPORT_INVOCATION_MODE)[:2]

        def close(self):
            self.closed = True
            self.close_result = True
            events.append("native-close")

    class Imported:
        map_fd = 10
        binding_fd = 11

        def __init__(self, *args, **kw):
            assert kw["native"].arm_attempted is False

        def __enter__(self):
            events.append("import-enter")
            if fault["value"] == "install":
                raise OSError("TEST import install")
            return self

        def _fresh(self):
            pass

        def _coverage_rows(self):
            return coverage(history.contract.IMPORT_INVOCATION_MODE)[2:]

        def _bpf(self, command, raw):
            assert command == 1
            fd, zero, key, destination, flags = struct.unpack("=IIQQQ", raw)
            index = c.c_uint32.from_address(key).value
            if fault["value"] == "read" and fd == 11 and index == 1:
                raise OSError("TEST partial copy")
            data = (
                projection["frames"][3][:64]
                if fd == 10
                else projection["frames"][4][index * 32 : (index + 1) * 32]
            )
            c.memmove(destination, data, len(data))
            if fd == 11 and index == 1024:
                events.append("whole-map-copied")

        def close(self):
            events.append("import-close")

    monkeypatch.setattr(m, "_AllocationTrace", Native)
    monkeypatch.setattr(m, "_Import", Imported)
    return lambda: m._ImportCapture(lambda: None, scope()), events, fault, projection


def test_all_hooks_before_arm_copy_whole_safe_Raw_and_reverse_cleanup(capture):
    factory, events, fault, projection = capture
    t = factory()
    t.__enter__()
    t.arm()
    t.seal()
    raw, links = t.sample()
    assert raw["frames"] == projection["frames"] and len(links) == 6
    assert events[:3] == ["native-enter", "import-enter", "arm"] and "whole-map-copied" in events
    t.close()
    t.close()
    assert events[-2:] == ["import-close", "native-close"] and t.close_result


def test_partial_read_consumes_once_and_cannot_resample(capture):
    factory, events, fault, _ = capture
    t = factory()
    t.__enter__()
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


def test_import_install_failure_closes_both_original_owned_traces(capture):
    factory, events, fault, _ = capture
    fault["value"] = "install"
    t = factory()
    with pytest.raises(OSError):
        t.__enter__()
    assert events[-2:] == ["import-close", "native-close"] and t.close_result


def test_foreign_thread_close_cannot_poison_owner_cleanup(capture):
    factory, events, _, _ = capture
    t = factory()
    t.__enter__()
    caught = []

    def foreign():
        try:
            t.close()
        except AssertionError:
            caught.append(True)

    thread = threading.Thread(target=foreign)
    thread.start()
    thread.join()
    assert caught and not t.closed and "native-close" not in events
    t.close()


def test_import_profile_is_explicit_and_keeps_original_actor_declaration(declaration):
    declaration.update(
        target_driver_observation=V6,
        gsp_origin_observation=origin.PROFILE,
        rm_history_observation=history.IMPORT_INVOCATION_PROFILE,
    )
    assert (
        execution.inputs(declaration)["rm_history_observation"] == history.IMPORT_INVOCATION_PROFILE
    )
    del declaration["gsp_origin_observation"]
    with pytest.raises(ValueError):
        execution.inputs(declaration)
