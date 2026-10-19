"""Owned five-hook/ten-map loader using TEST syscalls, not kernel authority."""

import ctypes as c
import struct
from concurrent.futures import ThreadPoolExecutor

import pytest
from gpu_platform_agent import gsp_queue_custody as contract
from gpu_platform_agent import gsp_queue_trace as m
from gpu_platform_agent import gsp_reply_recognition_trace as prior_trace
from test_gsp_queue_custody import Scenario
from test_gsp_reply_recognition_trace import loader as recognition_loader


def loader(monkeypatch):
    monkeypatch.setattr(prior_trace, "_RecognitionTrace", m._QueueTrace)
    trace, state = recognition_loader(monkeypatch)
    old = trace._bpf
    shapes = {506: (2, 4, 8, 1, 0), 507: (1, 8, 8, 128, 0), 508: (2, 4, 8, 128, 0)}
    state.update(
        queue_counter=bytes(8),
        queue_records=bytes(1024),
        queue_ids={fd: fd for fd in shapes},
        queue_reads=[],
        queue_fail=None,
    )

    def bpf(command, raw):
        if command == 0:
            shape = struct.unpack("=5I", raw)
            for fd, expected in shapes.items():
                if shape == expected:
                    return fd
        if command == 15 and struct.unpack_from("=I", raw)[0] in shapes:
            fd, size, ptr = struct.unpack("=IIQ", raw)
            kind, key, value, count, flags = shapes[fd]
            data = struct.pack("=6I", kind, state["queue_ids"][fd], key, value, count, flags)
            c.memmove(ptr, data + bytes(size - len(data)), size)
            return 0
        if command == 1 and struct.unpack_from("=I", raw)[0] in shapes:
            fd, zero, key, ptr, flags = struct.unpack("=IIQQQ", raw)
            index = c.c_uint32.from_address(key).value
            assert fd in (506, 508) and zero == flags == 0 and index < shapes[fd][3]
            state["queue_reads"].append((fd, index))
            if state["queue_fail"] == (fd, index):
                raise OSError("TEST queue partial read")
            material = state["queue_counter" if fd == 506 else "queue_records"]
            c.memmove(ptr, material[index * 8 : (index + 1) * 8], 8)
            return 0
        return old(command, raw)

    monkeypatch.setattr(trace, "_bpf", bpf)
    return trace, state


def populate(trace, state):
    s = Scenario()
    assert s.vm.scope == trace.scope
    s.run()
    s.vm.put(s.vm.STATE + 8, 1)
    state.update(
        raw=s.vm.state,
        records=s.vm.records,
        copies=s.vm.copies,
        recognition_state=s.vm.meta,
        recognition_records=s.vm.receipts,
        queue_counter=s.vm.read(s.vm.COUNTER, 8),
        queue_records=s.vm.read(s.vm.QUEUE_RECORDS, 1024),
    )


def test_same_five_hooks_ten_private_maps_27_FD_one_sample_no_pointer_export(monkeypatch):
    trace, state = loader(monkeypatch)
    with trace:
        assert len(trace.fds) == 27 and len(trace.links) == 5
        trace.arm()
        populate(trace, state)
        trace.seal()
        value, links = trace.sample()
        result = contract.decode(value, trace.scope, current=lambda: trace.scope)
        assert len(result.bindings) == 24 and not result.lifetimes.unresolved
        assert tuple(map(len, value["frames"])) == (208, 32768, 36864, 8256, 1040)
        assert state["queue_reads"] == [(506, 0), *[(508, i) for i in range(24)], (506, 0)]
        assert len(links) == 5
        for action in (trace.arm, trace.seal, trace.sample):
            with pytest.raises(ValueError):
                action()
    assert trace.close_result and state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize("fd", [506, 507, 508])
def test_private_map_identity_change_never_adopts_numeric_FD(monkeypatch, fd):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        populate(trace, state)
        trace.seal()
        state["queue_ids"][fd] += 1
        with pytest.raises(ValueError):
            trace.sample()
        assert not state["queue_reads"] and trace.sample_attempted
        state["queue_ids"][fd] -= 1
    assert trace.close_result


@pytest.mark.parametrize("at", [(506, 0), (508, 0), (508, 23)])
def test_partial_sample_is_consumed_never_retried(monkeypatch, at):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        populate(trace, state)
        trace.seal()
        state["queue_fail"] = at
        with pytest.raises(OSError):
            trace.sample()
        saved = list(state["queue_reads"])
        with pytest.raises(ValueError):
            trace.sample()
        assert state["queue_reads"] == saved
    assert trace.close_result


def test_foreign_thread_cannot_read_private_maps_or_consume_owned_cleanup(monkeypatch):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        populate(trace, state)
        trace.seal()

        def other():
            for action in (trace.sample, trace.close):
                with pytest.raises(ValueError):
                    action()

        with ThreadPoolExecutor(max_workers=1) as pool:
            pool.submit(other).result()
        assert not trace.sample_attempted and trace.close_result is None
        trace.sample()
    assert trace.close_result
