"""Owned native two-hook loader TEST syscalls; not actual ARM/BPF evidence."""

import ctypes as c
import struct
from concurrent.futures import ThreadPoolExecutor

import pytest
import test_rm_dispatch_window_trace as prior
from gpu_platform_agent import rm_allocation_descriptor_trace as m
from test_rm_allocation_inventory import VM, memory


def loader(monkeypatch):
    monkeypatch.setattr(prior.w, "_WindowTrace", m._AllocationTrace)
    trace, state = prior.loader(monkeypatch)
    old = trace._bpf
    state.update(
        allocation=bytes(64 * 256),
        allocation_identity=600,
        allocation_reads=[],
        allocation_failure=None,
    )

    def bpf(command, raw):
        if command == 0 and struct.unpack("=5I", raw) == (2, 4, 64, 256, 0):
            return 600
        if command == 15 and struct.unpack_from("=I", raw)[0] == 600:
            _, size, ptr = struct.unpack("=IIQ", raw)
            value = struct.pack("=6I", 2, state["allocation_identity"], 4, 64, 256, 0)
            c.memmove(ptr, value + bytes(size - len(value)), size)
            return 0
        if command == 1 and struct.unpack_from("=I", raw)[0] == 600:
            _, _, key, ptr, _ = struct.unpack("=IIQQQ", raw)
            index = c.c_uint32.from_address(key).value
            state["allocation_reads"].append(index)
            if state["allocation_failure"] == index:
                raise OSError("TEST partial descriptor copy")
            c.memmove(ptr, state["allocation"][index * 64 : (index + 1) * 64], 64)
            return 0
        return old(command, raw)

    monkeypatch.setattr(trace, "_bpf", bpf)
    return trace, state


def populate(trace, state):
    vm = VM(trace.scope)
    vm.parents()
    vm.pair(memory(), command=0x27)
    vm.close_root()
    state.update(raw=vm.state, records=vm.records, allocation=vm.read(vm.DESCRIPTORS, 64 * 256))


def test_two_hooks_four_maps_twelve_FDs_single_sample_and_reverse_cleanup(monkeypatch):
    from gpu_platform_agent.rm_allocation_inventory import decode

    trace, state = loader(monkeypatch)
    with pytest.raises(ValueError):
        trace.instructions("call-entry")
    with trace:
        assert len(trace.fds) == 12 and len(trace.links) == 2
        assert trace.allocation_pin == (600, 600)
        trace.arm()
        populate(trace, state)
        trace.seal()
        raw, links = trace.sample()
        assert tuple(map(len, raw["frames"])) == (112, 32768, 16384)
        assert len(decode(raw, trace.scope, current=lambda: trace.scope).descriptors) == 1
        assert state["allocation_reads"] == state["record_reads"] == [0, 1, 2, 3]
        for action in (trace.arm, trace.seal, trace.sample):
            with pytest.raises(ValueError):
                action()
    assert trace.close_result and state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize("fault", ["identity", 0, 1, 2, 3])
def test_descriptor_identity_and_partial_read_failure_consumes_attempt_before_IO(
    monkeypatch, fault
):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        populate(trace, state)
        trace.seal()
        if fault == "identity":
            state["allocation_identity"] += 1
        else:
            state["allocation_failure"] = fault
        with pytest.raises((ValueError, OSError)):
            trace.sample()
        reads = list(state["allocation_reads"])
        with pytest.raises(ValueError):
            trace.sample()
        assert state["allocation_reads"] == reads
        state["allocation_identity"] = 600
    assert trace.close_result


def test_foreign_thread_cannot_sample_descriptor_map_or_close_original_FDs(monkeypatch):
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
        assert not trace.sample_attempted and not state["allocation_reads"]
        trace.sample()
    assert trace.close_result
