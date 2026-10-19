"""TEST loader adapters: exact original process pin, source and reverse close."""

import ctypes as c
import os
import struct
import threading
from dataclasses import replace
from types import SimpleNamespace

import pytest
from gpu_platform_agent import rm_buffer_custody_capture as m
from gpu_platform_agent import rm_buffer_custody_trace as tracing
from gpu_platform_agent import runtime_gpu_host_execution as execution
from gpu_platform_agent import runtime_gsp_origin as origin
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_evidence.runtime_target_driver import V6
from test_joint_history_transport import coverage
from test_rm_buffer_custody import OPS, scenario
from test_rm_dispatch_completion import scope
from test_runtime_gpu_host_execution import declaration as declaration  # noqa: F401
from test_runtime_gpu_host_execution import target as target  # noqa: F401


@pytest.fixture
def capture(monkeypatch):
    raw = scenario()[1]
    events = []
    fault = {"value": None}
    original = m.NativeProcessIdentity(
        os.getpid(), 1, scope().boot_id, 0, 0, "/test", tuple((1, i + 1) for i in range(7))
    )
    monkeypatch.setattr(
        m.NativeProcessIdentity, "inspect_kernel", classmethod(lambda cls, pid: original)
    )

    class Process:
        def __init__(self, identity):
            assert identity is original
            self.closed = False
            events.append("process-open")

        def inspect(self):
            assert not self.closed
            return replace(original, start_ticks=2) if fault["value"] == "process" else original

        def close(self):
            self.closed = True
            events.append("process-close")

    class Graph:
        def __init__(self, current, selected, *, compact):
            assert compact is True
            self.current, self.scope = current, selected
            self.native = SimpleNamespace(current=current, scope=selected, _capacity=lambda: 256)
            self.traces = [None, None, object()]

        def __enter__(self):
            self.current()
            events.append("graph-enter")
            return self

        def arm(self):
            self.current()
            events.append("arm")

        def seal(self):
            events.append("seal")

        def sample(self):
            self.current()
            events.append("graph-sample")
            return dict(raw, frames=raw["frames"][:13]), None

        def final_links(self):
            return coverage(history.contract.NATIVE_GRAPH_MODE)

        def close(self):
            events.append("graph-close")

    class Trace:
        def __init__(self, native, imported, event, ops, birth):
            native.current()
            assert ops == OPS and (birth is None) == (event == "birth")
            self.event = event
            self.index = ("birth", "get", "release").index(event)
            self.map_fd = 10 + self.index
            self.shared = (60, 61, 62, 63)

        def __enter__(self):
            events.append(self.event + "-enter")
            if fault["value"] == self.event:
                raise OSError("TEST install")
            return self

        def _fresh(self):
            pass

        def _coverage_rows(self):
            start = 22 + self.index * 2
            return [
                dict(r, kind=r["kind"].split(":", 1)[1])
                for r in coverage(history.contract.BUFFER_CUSTODY_MODE)[start : start + 2]
            ]

        def _bpf(self, command, value):
            assert command == 1
            fd, _, key, destination, _ = struct.unpack("=IIQQQ", value)
            index = c.c_uint32.from_address(key).value
            if fd == self.map_fd:
                data = raw["frames"][13][self.index * 128 : self.index * 128 + 64]
            elif fd == 60:
                data = raw["frames"][13][384:392]
            elif fd == 62:
                if fault["value"] == "read" and index == 1:
                    raise OSError("TEST partial map copy")
                data = raw["frames"][14][index * 4 : index * 4 + 4]
            else:
                assert fd == 63
                data = raw["frames"][15][index * 8 : index * 8 + 8]
            c.memmove(destination, data, len(data))

        def close(self):
            events.append(self.event + "-close")

    monkeypatch.setattr(m, "_InitHandle", Process)
    monkeypatch.setattr(m, "_NativeGraphCapture", Graph)
    monkeypatch.setattr(m, "_BufferTrace", Trace)
    monkeypatch.setattr(m, "_ops", lambda current: (current(), None, OPS))
    return lambda: m._BufferCapture(lambda: None, scope()), events, fault, raw


def test_process_handle_before_graph_arm_and_all_safe_rows_reverse_closed(capture):
    factory, events, _, expected = capture
    t = factory().__enter__()
    t.arm()
    t.seal()
    raw, links = t.sample()
    t.close()
    t.close()
    assert raw["frames"][:16] == expected["frames"][:16] and len(links) == 28
    worker, ticks, *_ = struct.unpack("<7Q", raw["frames"][16])
    assert worker == os.getpid() << 32 | threading.get_native_id() and ticks == 1
    assert events[:6] == [
        "process-open",
        "graph-enter",
        "birth-enter",
        "get-enter",
        "release-enter",
        "arm",
    ]
    assert events[-5:] == [
        "release-close",
        "get-close",
        "birth-close",
        "graph-close",
        "process-close",
    ]
    assert t.close_result


@pytest.mark.parametrize("event", ["birth", "get", "release"])
def test_partial_install_reverse_closes_only_original_owned_objects(capture, event):
    factory, events, fault, _ = capture
    fault["value"] = event
    t = factory()
    with pytest.raises(OSError):
        t.__enter__()
    assert events[-2:] == ["graph-close", "process-close"] and t.closed and t.close_result
    assert "arm" not in events


def test_process_birth_change_before_arm_is_not_new_genesis(capture):
    factory, events, fault, _ = capture
    t = factory().__enter__()
    fault["value"] = "process"
    with pytest.raises(ValueError):
        t.arm()
    t.close()
    assert "arm" not in events and events[-1] == "process-close"


def test_failed_safe_copy_is_one_shot_and_original_resources_remain_closeable(capture):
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
    assert events.count("graph-sample") == 1 and t.close_result


def test_foreign_thread_or_duplicate_entry_cannot_consume_process_pin(capture):
    factory, events, _, _ = capture
    t = factory()
    rejected = []

    def foreign():
        for action in (t.__enter__, t.close):
            try:
                action()
            except ValueError:
                rejected.append(True)

    thread = threading.Thread(target=foreign)
    thread.start()
    thread.join()
    assert len(rejected) == 2 and not events and not t.started
    t.__enter__()
    with pytest.raises(ValueError):
        t.__enter__()
    t.close()
    assert events.count("process-open") == events.count("process-close") == 1


def test_fixed_original_profile_requires_existing_origin_declaration(declaration):
    declaration.update(
        target_driver_observation=V6,
        gsp_origin_observation=origin.PROFILE,
        rm_history_observation=history.BUFFER_CUSTODY_PROFILE,
    )
    assert execution.inputs(declaration)["rm_history_observation"] == history.BUFFER_CUSTODY_PROFILE
    del declaration["gsp_origin_observation"]
    with pytest.raises(ValueError):
        execution.inputs(declaration)


@pytest.fixture
def map_loader(monkeypatch):
    calls = []
    native = SimpleNamespace(
        current=lambda: None, owner=(os.getpid(), threading.get_native_id()), _fresh=lambda: None
    )
    imported = SimpleNamespace(native=native, _fresh=lambda: None, closed=False)
    drift = {"value": False}
    native._identity = lambda fd, shape: (fd, fd + 1000 + int(drift["value"]))

    def bpf(self, command, raw):
        assert command == 0
        calls.append(struct.unpack("=5I", raw))
        return 100 + len(calls)

    monkeypatch.setattr(tracing._BufferTrace, "_bpf", bpf)
    birth = tracing._BufferTrace(native, imported, "birth", OPS)
    native.cpus = birth.cpus
    birth.extra_maps()
    return native, imported, birth, calls, drift


def test_borrower_checks_before_map_creation_and_never_owns_shared_FDs(map_loader):
    native, imported, birth, calls, _ = map_loader
    get = tracing._BufferTrace(native, imported, "get", OPS, birth)
    get._fresh()
    get.extra_maps()
    get._fresh()
    assert get.shared == birth.shared and get.fds == [] and len(calls) == 4
    assert tuple(calls) == tracing.SHAPES


def test_original_shared_map_ID_drift_rejects_before_activation(map_loader):
    _, _, birth, _, drift = map_loader
    birth._fresh()
    drift["value"] = True
    with pytest.raises(ValueError):
        birth._fresh()


def test_original_import_cannot_be_rebound_to_another_native_capture(map_loader):
    _, imported, birth, _, _ = map_loader
    imported.native = object()
    with pytest.raises(ValueError):
        birth._fresh()
