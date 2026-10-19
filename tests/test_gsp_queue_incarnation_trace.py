"""Owned seven-hook loader TEST syscalls; no actual BPF or GPU authority."""

import ctypes as c
import struct
from concurrent.futures import ThreadPoolExecutor

import pytest
import test_gsp_receipt_queue_trace as prior
from gpu_platform_agent import gsp_queue_incarnation as contract
from gpu_platform_agent import gsp_queue_incarnation_program as program
from gpu_platform_agent import gsp_queue_incarnation_trace as m
from test_gsp_queue_incarnation import TARGETS, Scenario


def loader(monkeypatch):
    monkeypatch.setattr(m, "_targets", lambda _: TARGETS)
    monkeypatch.setattr(prior, "_ReceiptQueueTrace", m._IncarnationTrace)
    trace, state = prior.loader(monkeypatch)
    old = trace._bpf
    created = {}
    state.update(life={}, life_fail=None, life_drift=None, life_reads=[])

    def bpf(command, raw):
        if command == 0 and trace.receipt_queue_pin is not None:
            index = len(created)
            assert struct.unpack("=5I", raw) == program.SHAPES[index]
            fd = 600 + index
            created[fd] = program.SHAPES[index]
            _, _, size, count, _ = created[fd]
            state["life"][fd] = bytes(size * count)
            return fd
        if command in {1, 15} and struct.unpack_from("=I", raw)[0] in created:
            fd = struct.unpack_from("=I", raw)[0]
            shape = created[fd]
            if command == 15:
                _, size, ptr = struct.unpack("=IIQ", raw)
                material = struct.pack(
                    "=6I", shape[0], fd + (state["life_drift"] == fd), *shape[1:]
                )
                c.memmove(ptr, material + bytes(size - len(material)), size)
                return 0
            _, _, key, ptr, _ = struct.unpack("=IIQQQ", raw)
            i = c.c_uint32.from_address(key).value
            state["life_reads"].append((fd, i))
            if state["life_fail"] == (fd, i):
                raise OSError("TEST uncertain life map read")
            size = shape[2]
            c.memmove(ptr, state["life"][fd][i * size : (i + 1) * size], size)
            return 0
        return old(command, raw)

    monkeypatch.setattr(trace, "_bpf", bpf)
    return trace, state


def populate(trace, state):
    s = Scenario()
    assert s.vm.scope == trace.scope
    s.vm.birth()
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
        receipt_q=s.vm.read(s.vm.RECEIPT_QUEUES, 1024),
    )
    for fd, address, shape in zip(
        trace.life_fds,
        (s.vm.HEADER, s.vm.EVENTS, s.vm.STATES, s.vm.COPY_TAGS, s.vm.RECEIPT_TAGS),
        program.SHAPES,
        strict=True,
    ):
        state["life"][fd] = s.vm.read(address, shape[2] * shape[3])


def test_seven_hooks_sixteen_maps_39FD_nine_frames_single_read_reverse_owned_cleanup(monkeypatch):
    trace, state = loader(monkeypatch)
    with trace:
        assert len(trace.fds) == 39 and len(trace.links) == 7
        trace.arm()
        populate(trace, state)
        trace.seal()
        value, links = trace.sample()
        assert tuple(map(len, value["frames"])) == contract.FRAME_SIZES and len(links) == 7
        result = contract.decode(value, trace.scope, current=lambda: trace.scope)
        assert not result.unresolved and len(result.events) == 3
        assert len(result.qualified_recognition.matched_pairs) == 12
        assert state["life_reads"].count((600, 0)) == 2
        for action in (trace.arm, trace.seal, trace.sample):
            with pytest.raises(ValueError):
                action()
    assert trace.close_result and state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize("fault", ["identity", (600, 0), (601, 2), (603, 23), (604, 11)])
def test_additional_map_identity_or_partial_read_consumes_original_single_attempt(
    monkeypatch, fault
):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        populate(trace, state)
        trace.seal()
        if fault == "identity":
            state["life_drift"] = 603
        else:
            state["life_fail"] = fault
        with pytest.raises((ValueError, OSError)):
            trace.sample()
        before = list(state["life_reads"])
        with pytest.raises(ValueError):
            trace.sample()
        assert state["life_reads"] == before
        state["life_drift"] = None
    assert trace.close_result


def test_foreign_thread_cannot_read_new_maps_or_close_owner_FDs(monkeypatch):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        populate(trace, state)
        trace.seal()

        def foreign():
            for action in (trace.sample, trace.close):
                with pytest.raises(ValueError):
                    action()

        with ThreadPoolExecutor(max_workers=1) as pool:
            pool.submit(foreign).result()
        assert not trace.sample_attempted and not state["life_reads"]
        trace.sample()
    assert trace.close_result
