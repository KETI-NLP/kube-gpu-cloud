"""Owned seven-hook/global-guard loader using TEST syscalls only."""

import ctypes as c
import struct
from concurrent.futures import ThreadPoolExecutor

import pytest
import test_gsp_receipt_queue_trace as prior
from gpu_platform_agent import gsp_queue_window as contract
from gpu_platform_agent import gsp_queue_window_trace as m
from test_gsp_queue_window import TARGETS, Scenario


def loader(monkeypatch):
    monkeypatch.setattr(m, "_targets", lambda _: TARGETS)
    monkeypatch.setattr(prior, "_ReceiptQueueTrace", m._QueueWindowTrace)
    trace, state = prior.loader(monkeypatch)
    old = trace._bpf
    creates = []
    state.update(window=bytes(32), window_id=510, window_fail=False, window_reads=0)

    def bpf(command, raw):
        if command == 0 and struct.unpack("=5I", raw) == (2, 4, 32, 1, 0):
            creates.append(1)
            if len(creates) == 2:
                return 510
        if command == 15 and struct.unpack_from("=I", raw)[0] == 510:
            _, size, ptr = struct.unpack("=IIQ", raw)
            material = struct.pack("=6I", 2, state["window_id"], 4, 32, 1, 0)
            c.memmove(ptr, material + bytes(size - len(material)), size)
            return 0
        if command == 1 and struct.unpack_from("=I", raw)[0] == 510:
            _, zero, key, ptr, flags = struct.unpack("=IIQQQ", raw)
            assert zero == flags == 0 and c.c_uint32.from_address(key).value == 0
            state["window_reads"] += 1
            if state["window_fail"]:
                raise OSError("TEST uncertain global guard read")
            c.memmove(ptr, state["window"], 32)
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
        receipt_q=s.vm.read(s.vm.RECEIPT_QUEUES, 1024),
    )


def test_seven_hooks_twelve_maps_35FD_old_frames_single_sample_reverse_owned_cleanup(monkeypatch):
    trace, state = loader(monkeypatch)
    with trace:
        assert len(trace.fds) == 35 and len(trace.links) == 7
        assert list(state["events"].values())[:2] == [
            (b"os_mem_set", False, 0),
            (b"os_free_mem", False, 0),
        ]
        trace.arm()
        populate(trace, state)
        trace.seal()
        value, links = trace.sample()
        assert tuple(map(len, value["frames"])) == (208, 32768, 36864, 8256, 1040, 1024, 64)
        result = contract.decode(value, trace.scope, current=lambda: trace.scope)
        assert len(result.recognition.matched_pairs) == 12 and len(links) == 7
        assert state["window_reads"] == 2
        for action in (trace.arm, trace.seal, trace.sample):
            with pytest.raises(ValueError):
                action()
    assert trace.close_result and state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize("fault", ["identity", "read"])
def test_guard_identity_or_partial_read_is_consumed_never_retried(monkeypatch, fault):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        populate(trace, state)
        trace.seal()
        if fault == "identity":
            state["window_id"] += 1
        else:
            state["window_fail"] = True
        with pytest.raises((ValueError, OSError)):
            trace.sample()
        before = state["window_reads"]
        with pytest.raises(ValueError):
            trace.sample()
        assert state["window_reads"] == before
        state["window_id"] = 510
    assert trace.close_result


def test_foreign_thread_cannot_read_global_guard_or_close_owner_FD(monkeypatch):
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
        assert not trace.sample_attempted and not state["window_reads"]
        trace.sample()
    assert trace.close_result
