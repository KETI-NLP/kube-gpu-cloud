"""Owned syscall model; no real BPF/verifier or cluster authority."""

import ctypes as c
import struct
from concurrent.futures import ThreadPoolExecutor

import pytest
import test_gsp_queue_trace as prior
from gpu_platform_agent import gsp_receipt_queue as contract
from gpu_platform_agent.gsp_receipt_queue_trace import _ReceiptQueueTrace
from test_gsp_receipt_queue import Scenario


def loader(monkeypatch):
    monkeypatch.setattr(prior.m, "_QueueTrace", _ReceiptQueueTrace)
    trace, state = prior.loader(monkeypatch)
    old = trace._bpf
    state.update(receipt_q=bytes(1024), receipt_id=509, receipt_fail=None, receipt_reads=[])
    creates = []

    def bpf(command, raw):
        if command == 0 and struct.unpack("=5I", raw) == (2, 4, 8, 128, 0):
            creates.append(1)
            if len(creates) == 2:
                return 509
        if command == 15 and struct.unpack_from("=I", raw)[0] == 509:
            _, size, ptr = struct.unpack("=IIQ", raw)
            material = struct.pack("=6I", 2, state["receipt_id"], 4, 8, 128, 0)
            c.memmove(ptr, material + bytes(size - len(material)), size)
            return 0
        if command == 1 and struct.unpack_from("=I", raw)[0] == 509:
            _, _, key, ptr, _ = struct.unpack("=IIQQQ", raw)
            i = c.c_uint32.from_address(key).value
            state["receipt_reads"].append(i)
            if i == state["receipt_fail"]:
                raise OSError("TEST partial receipt queue read")
            c.memmove(ptr, state["receipt_q"][i * 8 : (i + 1) * 8], 8)
            return 0
        return old(command, raw)

    monkeypatch.setattr(trace, "_bpf", bpf)
    return trace, state


def populate(trace, state):
    s = Scenario()
    assert trace.scope == s.vm.scope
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


def test_five_hooks_eleven_maps_28_FD_single_sample_and_reverse_owned_cleanup(monkeypatch):
    trace, state = loader(monkeypatch)
    with trace:
        assert len(trace.fds) == 28 and len(trace.links) == 5
        trace.arm()
        populate(trace, state)
        trace.seal()
        value, links = trace.sample()
        assert tuple(map(len, value["frames"])) == (208, 32768, 36864, 8256, 1040, 1024)
        result = contract.decode(value, trace.scope, current=lambda: trace.scope)
        assert len(result.recognition.matched_pairs) == 12 and not result.recognition.unresolved
        assert state["receipt_reads"] == list(range(12)) and len(links) == 5
        for action in (trace.arm, trace.seal, trace.sample):
            with pytest.raises(ValueError):
                action()
    assert trace.close_result and state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize("fault", ["identity", 0, 11])
def test_changed_map_or_partial_read_never_retries_or_adopts_numeric_FD(monkeypatch, fault):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        populate(trace, state)
        trace.seal()
        if fault == "identity":
            state["receipt_id"] += 1
        else:
            state["receipt_fail"] = fault
        with pytest.raises((ValueError, OSError)):
            trace.sample()
        before = list(state["receipt_reads"])
        with pytest.raises(ValueError):
            trace.sample()
        assert state["receipt_reads"] == before
        state["receipt_id"] = 509
    assert trace.close_result


def test_foreign_thread_cannot_sample_or_close_receipt_map(monkeypatch):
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
        assert not trace.sample_attempted and not state["receipt_reads"]
        trace.sample()
    assert trace.close_result
