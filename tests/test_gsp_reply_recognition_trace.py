"""Owned loader with TEST syscalls; no actual ARM/verifier/GPU authority."""

import ctypes as c
import struct
from concurrent.futures import ThreadPoolExecutor

import pytest
from gpu_platform_agent import gsp_reply_recognition as contract
from gpu_platform_agent import gsp_reply_recognition_trace as m
from gpu_platform_agent import rm_gsp_call_trace as old
from test_gsp_reply_recognition import TARGETS, Scenario
from test_rm_gsp_call_trace import loader as joint_loader


def loader(monkeypatch):
    monkeypatch.setattr(m, "_targets", lambda current: TARGETS)
    monkeypatch.setattr(old, "_JointTrace", m._RecognitionTrace)
    trace, state = joint_loader(monkeypatch)
    old_bpf = trace._bpf
    shapes = {504: (2, 4, 32, 1, 0), 505: (2, 4, 64, 128, 0)}
    state.update(
        recognition_state=bytes(32),
        recognition_records=bytes(128 * 64),
        recognition_state_id=504,
        recognition_records_id=505,
        recognition_reads=[],
        recognition_failure=None,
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
            identity = state["recognition_state_id" if fd == 504 else "recognition_records_id"]
            data = struct.pack("=6I", kind, identity, key, value, count, flags)
            c.memmove(ptr, data + bytes(size - len(data)), size)
            return 0
        if command == 1 and struct.unpack_from("=I", raw)[0] in shapes:
            fd, zero, key, ptr, flags = struct.unpack("=IIQQQ", raw)
            index = c.c_uint32.from_address(key).value
            assert zero == flags == 0 and index < shapes[fd][3]
            state["recognition_reads"].append((fd, index))
            if state["recognition_failure"] == (fd, index):
                raise OSError("TEST uncertain private read")
            size = shapes[fd][2]
            material = state["recognition_state" if fd == 504 else "recognition_records"]
            c.memmove(ptr, material[index * size : (index + 1) * size], size)
            return 0
        return old_bpf(command, raw)

    monkeypatch.setattr(trace, "_bpf", bpf)
    return trace, state


def observed(trace, state):
    s = Scenario()
    # Scope is the same TEST fixture; loader performs its own one-shot seal.
    assert s.vm.scope == trace.scope
    s.run()
    s.vm.put(s.vm.STATE + 8, 1)
    state.update(
        raw=s.vm.state,
        records=s.vm.records,
        copies=s.vm.copies,
        recognition_state=s.vm.meta,
        recognition_records=s.vm.receipts,
    )


def test_five_fixed_hooks_seven_fresh_maps_original_arm_seal_single_sample_reverse_cleanup(
    monkeypatch,
):
    trace, state = loader(monkeypatch)
    with trace:
        assert len(trace.fds) == 24 and len(trace.links) == 5
        assert list(state["events"].values())[0] == (b"os_get_system_time", False, 0)
        trace.arm()
        observed(trace, state)
        trace.seal()
        projection, rows = trace.sample()
        result = contract.decode(projection, trace.scope, current=lambda: trace.scope)
        assert len(result.matched_pairs) == 12 and not result.unresolved and len(rows) == 5
        assert tuple(map(len, projection["frames"])) == (208, 32768, 36864, 8256)
        assert state["recognition_reads"] == [(504, 0), *[(505, i) for i in range(12)], (504, 0)]
        for action in (trace.arm, trace.seal, trace.sample):
            with pytest.raises(ValueError):
                action()
    assert (
        trace.close_result
        and len(state["closed"]) == 24
        and state["closed"] == list(reversed(trace.fds))
    )
    trace.close()
    assert len(state["closed"]) == 24


@pytest.mark.parametrize("field", ["recognition_state_id", "recognition_records_id"])
def test_original_map_identity_loss_cannot_sample_or_adopt_same_numeric_fd(monkeypatch, field):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        observed(trace, state)
        trace.seal()
        state[field] += 1
        with pytest.raises(ValueError):
            trace.sample()
        assert trace.sample_attempted and not state["recognition_reads"]
        state[field] -= 1
        with pytest.raises(ValueError):
            trace.sample()
    assert trace.close_result


@pytest.mark.parametrize("failure", [(504, 0), (505, 0), (505, 11)])
def test_partial_read_is_consumed_never_rearmed_or_resampled(monkeypatch, failure):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        observed(trace, state)
        trace.seal()
        state["recognition_failure"] = failure
        with pytest.raises(OSError):
            trace.sample()
        before = list(state["recognition_reads"])
        state["recognition_failure"] = None
        with pytest.raises(ValueError):
            trace.sample()
        assert state["recognition_reads"] == before
    assert trace.close_result


def test_foreign_thread_cannot_consume_sampling_or_poison_owned_cleanup(monkeypatch):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        observed(trace, state)
        trace.seal()

        def other():
            for action in (trace.sample, trace.close):
                with pytest.raises(ValueError):
                    action()

        with ThreadPoolExecutor(max_workers=1) as pool:
            pool.submit(other).result()
        assert not trace.sample_attempted and trace.close_result is None
        projection, _ = trace.sample()
        assert (
            len(contract.decode(projection, trace.scope, current=lambda: trace.scope).matched_pairs)
            == 12
        )
    assert trace.close_result


def test_post_base_copy_current_loss_preserves_all_raw_for_original_owner_admission(monkeypatch):
    trace, state = loader(monkeypatch)
    with trace:
        trace.arm()
        observed(trace, state)
        trace.seal()
        live = [True]

        def current():
            assert live[0]

        monkeypatch.setattr(trace, "current", current)
        state["after_map"] = lambda: live.__setitem__(0, False)
        value, _ = trace.sample()
        assert len(value["frames"]) == 4 and not live[0]
        assert value["frames"][3][64:] == state["recognition_records"]
    assert trace.close_result


@pytest.mark.parametrize(
    "fault", ["notrace", "miss", "recursion", "foreign-program", "cookie", "offset"]
)
def test_unavailable_or_changed_original_probe_coverage_denies_admission_and_closes(
    monkeypatch, fault
):
    trace, state = loader(monkeypatch)
    state["fault"] = fault
    with pytest.raises((ValueError, OSError)):
        with trace:
            trace.arm()
    assert trace.close_result and state["closed"] == list(reversed(trace.fds))
