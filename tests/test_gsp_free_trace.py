"""Fake syscalls/CPU BPF interpreter only; no ARM verifier/GPU/source grant."""

import dataclasses
import os
import struct
import threading

import pytest
from gpu_platform_agent import gsp_free_copy_program as free
from gpu_platform_agent import gsp_free_trace as m
from gpu_platform_agent import runtime_uvm_lifecycle_probe as shared
from test_gsp_free_copy_program import VM, seed
from test_gsp_origin_trace import configure, native_backend, run_arm


def backend(monkeypatch):
    monkeypatch.setattr(shared, "_cpus", lambda: (0, 19))
    trace = m._FreeTrace(lambda: None, seed())
    return trace, configure(monkeypatch, trace)


def completed_raw(selected):
    vm = VM(selected)
    for kind, direction in [("entry", "tx"), ("return", "tx"), ("entry", "rx"), ("return", "rx")]:
        vm.event(kind, direction)
    return vm.raw


@pytest.mark.parametrize("offset", range(0, 400, 8))
def test_Free_arm_checks_every_original_word_and_never_resets_changed_state(offset):
    trace = m._FreeTrace(lambda: None, seed())
    trace.map_fd = 101  # explicit CPU-only map adapter, never an owned kernel FD
    raw = bytearray(trace.initial_state())
    raw[offset] ^= 1
    assert run_arm(trace.arm_code(), raw) == (0, raw)


def test_fixed_Free_loader_uses_same_FDs_arm_projection_and_reverse_cleanup(monkeypatch):
    trace, state = backend(monkeypatch)
    with trace:
        assert len(trace.fds) == 8 and len(trace.events) == len(trace.links) == 2
        assert state["raw"] == free.initial_state(trace.scope)
        assert state["initializations"] == 1
        trace.arm()
        assert state["ops"].count(("extra", 10)) == 1
        state["raw"] = completed_raw(trace.scope)
        projected, rows = trace.sample()
        assert projected["mode"] == "free-copies"
        assert list(map(len, projected["frames"])) == [96, 96]
        assert projected["status"]["phase"] == 4 and projected["status"]["pending_fields_clear"]
        assert len(rows) == 2 and rows == trace.baseline_coverage
        pair = free.decode_snapshot(trace.scope, state["raw"], current=lambda: trace.scope.binding)
        assert pair.response.rpc_result == 0
        assert not pair.identity_authenticated and not pair.queue_currentness_verified
        assert not pair.physical_authority and not pair.accounting_eligible
        with pytest.raises(ValueError):
            trace.arm()
        with pytest.raises(ValueError):
            trace.state()
    assert trace.close_result is True and state["closed"] == list(reversed(trace.fds))
    assert state["ops"].count(("extra", 10)) == 1


@pytest.mark.parametrize("fail_at", range(1, 17))
def test_partial_Free_install_failure_only_cleans_own_FDs_once(monkeypatch, fail_at):
    trace, state = backend(monkeypatch)
    state["fail_at"] = fail_at
    with pytest.raises((OSError, ValueError)):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))
    before = list(state["closed"])
    trace.close()
    assert state["closed"] == before
    with pytest.raises(ValueError):
        trace.__enter__()


@pytest.mark.parametrize("fault", ["notrace", "miss", "recursion", "cookie", "foreign-program"])
def test_unqualified_Free_link_metadata_denies_before_arm(monkeypatch, fault):
    trace, state = backend(monkeypatch)
    state["fault"] = fault
    with pytest.raises(ValueError):
        trace.__enter__()
    assert trace.closed and ("extra", 10) not in state["ops"]


def test_Free_arm_CAS_loss_never_resets_or_retries(monkeypatch):
    trace, state = backend(monkeypatch)
    with trace:

        def raced():
            raw = bytearray(state["raw"])
            struct.pack_into("<Q", raw, 8, 1)
            state["raw"] = bytes(raw)

        state["before_arm"] = raced
        # Retained immutable bytes are replaced only by this explicit CPU TEST
        # race adapter; no live-map update/reset method is provided by loader.
        with pytest.raises(ValueError):
            trace.arm()
        assert trace.arm_attempted and state["ops"].count(("extra", 10)) == 1
        with pytest.raises(ValueError):
            trace.arm()
    assert trace.close_result is True


@pytest.mark.parametrize("fault", ["miss", "recursion"])
def test_Free_later_miss_is_raw_diagnostic_not_positive_coverage(monkeypatch, fault):
    trace, state = backend(monkeypatch)
    with trace:
        trace.arm()
        state["raw"] = completed_raw(trace.scope)
        state["fault"] = fault
        projection, rows = trace.sample()
        assert projection["status"]["phase"] == 4
        assert any(r["kernel_probe_missed"] or r["BPF_recursion_missed"] for r in rows)
        with pytest.raises(ValueError):
            trace.coverage()


def test_Free_raw_is_projected_before_RPC_decode_and_pending_is_not_completion(monkeypatch):
    trace, state = backend(monkeypatch)
    with trace:
        trace.arm()
        monkeypatch.setattr(free, "decode_snapshot", lambda *a, **kw: pytest.fail("raw first"))
        projection, _ = trace.sample()
        assert projection["status"]["phase"] == 0
        assert projection["frames"] == (bytes(96), bytes(96))
        assert projection["status"]["worker_ids"] == [0, 0]


def test_Free_cleanup_failure_is_sticky_never_retries_numeric_FDs(monkeypatch):
    trace, state = backend(monkeypatch)
    trace.__enter__()
    state["closes_fail"] = True
    with pytest.raises(ValueError):
        trace.close()
    previous = list(state["ops"]), list(state["closed"])
    with pytest.raises(ValueError):
        trace.close()
    assert previous == (state["ops"], state["closed"]) and trace.close_result is False


@pytest.mark.parametrize("origin_only", [False, True])
def test_other_thread_cannot_sample_arm_or_close_original_Free_loader(monkeypatch, origin_only):
    trace, state = native_backend(monkeypatch) if origin_only else backend(monkeypatch)
    with trace:
        before = list(state["ops"])
        errors = []

        def other():
            for operation in (trace.arm, trace.sample, trace.close):
                try:
                    operation()
                except ValueError:
                    errors.append("rejected")

        worker = threading.Thread(target=other)
        worker.start()
        worker.join(timeout=2)
        assert not worker.is_alive() and errors == ["rejected"] * 3
        assert state["ops"] == before and not trace.arm_attempted
        assert trace.close_result is None  # Foreign caller cannot poison owner receipt.


def test_new_Free_loader_same_untrusted_labels_has_no_old_copies_or_arm(monkeypatch):
    first, old = backend(monkeypatch)
    with first:
        first.arm()
        old["raw"] = completed_raw(first.scope)
        assert first.sample()[0]["status"]["phase"] == 4
    second, fresh = backend(monkeypatch)
    assert second.scope == first.scope
    with second:
        assert fresh["raw"] == free.initial_state(second.scope)
        second.arm()
        assert second.sample()[0]["status"]["phase"] == 0
        with pytest.raises(ValueError):
            free.decode_snapshot(second.scope, fresh["raw"], current=lambda: second.scope.binding)


@pytest.mark.parametrize("stage", ["before-arm", "before-read"])
def test_lost_current_denies_io_but_does_not_gate_local_owned_cleanup(monkeypatch, stage):
    trace, state = backend(monkeypatch)
    trace.__enter__()
    if stage == "before-read":
        trace.arm()
    before = list(state["ops"])

    def lost():
        raise PermissionError("TEST-current-lost")

    trace.current = lost
    with pytest.raises(PermissionError, match="TEST-current-lost"):
        (trace.arm if stage == "before-arm" else trace.sample)()
    assert state["ops"] == before
    trace.close()
    assert trace.close_result is True and state["closed"] == list(reversed(trace.fds))


def test_Free_CPU_change_denies_arm_without_any_RUN(monkeypatch):
    trace, state = backend(monkeypatch)
    with trace:
        monkeypatch.setattr(shared, "_cpus", lambda: (0,))
        with pytest.raises(ValueError):
            trace.arm()
        assert not trace.arm_attempted and ("extra", 10) not in state["ops"]
    assert trace.close_result is True


@pytest.mark.parametrize("origin_only", [False, True])
def test_actual_fork_cannot_arm_read_or_clean_parent_Free_FDs(monkeypatch, origin_only):
    trace, state = native_backend(monkeypatch) if origin_only else backend(monkeypatch)
    with trace:
        before = list(state["ops"])
        child = os.fork()
        if child == 0:
            rejected = 0
            try:
                for operation in (trace.arm, trace.sample, trace.close):
                    try:
                        operation()
                    except ValueError:
                        rejected += 1
                os._exit(0 if rejected == 3 and state["ops"] == before else 10)
            except BaseException:
                os._exit(11)
        waited, status = os.waitpid(child, 0)
        assert waited == child and os.waitstatus_to_exitcode(status) == 0
        assert state["ops"] == before and not trace.arm_attempted


@pytest.mark.parametrize("bad", [None, {}, object()])
def test_caller_seed_shape_never_creates_maps_or_FDs(bad):
    with pytest.raises(ValueError):
        m._FreeTrace(lambda: None, bad)


def test_seed_repr_and_loader_repr_do_not_publish_handles_or_addresses():
    trace = m._FreeTrace(lambda: None, seed())
    assert (
        repr(trace) == "_FreeTrace(<bounded copied-Free diagnostic; no source/physical authority>)"
    )
    assert "11223344" not in repr(trace) and "1000000" not in repr(trace)
    assert dataclasses.asdict(trace.scope.binding)["profile"].endswith("diagnostic-v1")
