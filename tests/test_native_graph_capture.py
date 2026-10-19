"""Owned complete graph loader with TEST adapters, no real kernel effects."""

import ctypes as c
import os
import struct
import threading

import pytest
from gpu_platform_agent import rm_native_graph_capture as m
from gpu_platform_agent import runtime_gpu_host_execution as execution
from gpu_platform_agent import runtime_gsp_origin as origin
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_evidence.runtime_target_driver import V6
from test_joint_history_transport import coverage
from test_rm_dispatch_completion import scope
from test_rm_native_graph import scenario
from test_runtime_gpu_host_execution import declaration as declaration  # noqa: F401
from test_runtime_gpu_host_execution import target as target  # noqa: F401


@pytest.fixture
def capture(monkeypatch):
    projection = scenario()[1]
    events, fault = [], {"value": None}
    owner = (os.getpid(), threading.get_native_id())

    class Native:
        def __init__(self, current, scope):
            self.current, self.scope = current, scope
            self.arm_attempted = self.seal_attempted = self.sample_attempted = False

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
            return coverage(history.contract.NATIVE_GRAPH_MODE)[:2]

        def close(self):
            events.append("native-close")

    def resource_type(index):
        class Resource:
            map_fd, binding_fd = 10 + index * 2, 11 + index * 2

            def __init__(self, *args, **kw):
                assert kw["native"].arm_attempted is False and kw["native_graph"] is True
                assert (kw["pages"] is not None) == (index == 4)
                assert (kw["imported"] is not None) == (index == 3)
                assert (kw["registered"] is not None) == (index == 4)

            def __enter__(self):
                events.append(f"enter-{index}")
                if fault["value"] == ("install", index):
                    raise OSError("TEST install")
                return self

            def _fresh(self):
                pass

            def _coverage_rows(self):
                return [
                    dict(r, kind=r["kind"].split(":", 1)[1])
                    for r in coverage(history.contract.NATIVE_GRAPH_MODE)[
                        2 + index * 4 : 6 + index * 4
                    ]
                ]

            def _bpf(self, command, raw):
                assert command == 1
                fd, zero, key, destination, flags = struct.unpack("=IIQQQ", raw)
                token = c.c_uint32.from_address(key).value
                if fault["value"] == "read" and fd == self.binding_fd and token == 1:
                    raise OSError("TEST partial copy")
                data = (
                    projection["frames"][3 + index][:64]
                    if fd == self.map_fd
                    else projection["frames"][8 + index][token * 8 : (token + 1) * 8]
                )
                c.memmove(destination, data, len(data))
                if fd == self.binding_fd and token == 1024:
                    events.append(f"whole-map-{index}")

            def close(self):
                events.append(f"close-{index}")

        return Resource

    monkeypatch.setattr(m, "_AllocationTrace", Native)
    for index, name in enumerate(("_System", "_Contiguous", "_Import", "_SGT", "_DMA")):
        monkeypatch.setattr(m, name, resource_type(index))
    return lambda: m._NativeGraphCapture(lambda: None, scope()), events, fault, projection


def test_dependencies_before_arm_all_safe_maps_copied_reverse_close(capture):
    factory, events, _, projection = capture
    t = factory().__enter__()
    t.arm()
    t.seal()
    raw, links = t.sample()
    assert raw == projection and len(links) == 22
    assert events[:7] == ["native-enter", *[f"enter-{i}" for i in range(5)], "arm"]
    assert all(events.count(f"whole-map-{i}") == 1 for i in range(5))
    t.close()
    t.close()
    assert events[-6:] == [*[f"close-{i}" for i in reversed(range(5))], "native-close"]
    assert t.close_result


@pytest.mark.parametrize("index", range(5))
def test_partial_install_closes_only_owned_traces_reverse(capture, index):
    factory, events, fault, _ = capture
    fault["value"] = ("install", index)
    t = factory()
    with pytest.raises(OSError):
        t.__enter__()
    assert events[-(index + 2) :] == [
        *[f"close-{i}" for i in reversed(range(index + 1))],
        "native-close",
    ]
    assert t.closed and t.close_result and "arm" not in events


def test_failed_safe_map_copy_consumes_read_once(capture):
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


def test_foreign_or_duplicate_enter_close_cannot_poison_owner(capture):
    factory, events, _, _ = capture
    t = factory()
    rejected = []

    def foreign():
        for action in (t.__enter__, t.close):
            try:
                action()
            except AssertionError:
                rejected.append(True)

    thread = threading.Thread(target=foreign)
    thread.start()
    thread.join()
    assert len(rejected) == 2 and not t.started and not t.closed and not events
    t.__enter__()
    with pytest.raises(ValueError):
        t.__enter__()
    assert not t.closed
    t.close()
    assert events.count("native-enter") == events.count("native-close") == 1


def test_fixed_profile_keeps_original_origin_declaration(declaration):
    declaration.update(
        target_driver_observation=V6,
        gsp_origin_observation=origin.PROFILE,
        rm_history_observation=history.NATIVE_GRAPH_PROFILE,
    )
    assert execution.inputs(declaration)["rm_history_observation"] == history.NATIVE_GRAPH_PROFILE
    del declaration["gsp_origin_observation"]
    with pytest.raises(ValueError):
        execution.inputs(declaration)
