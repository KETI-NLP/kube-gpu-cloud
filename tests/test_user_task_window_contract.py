"""TEST cut validation/derivation plus real LOCAL original pidfd lifetime."""

import os
import struct
from dataclasses import replace

import pytest
from gpu_platform_agent import rm_task_file_capture as capture
from gpu_platform_agent import rm_task_file_decode as combined
from gpu_platform_agent.runtime_rm_user_tasks import select
from gpu_platform_agent.runtime_sandbox_process import NativeProcessIdentity, _InitHandle
from gpu_platform_evidence import runtime_task_process_window as m
from test_rm_task_file_custody import scenario


def cut(**kw):
    return dict(
        profile=m.PROFILE,
        mode=m.TASK_FILE_MODE,
        begin_sha256="1" * 64,
        ready_sha256="2" * 64,
        native_calls=2,
        native_clock=4,
        task_count=1,
        observer_worker=41 << 32 | 42,
        observer_start_ticks=1,
        **kw,
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("native_calls", True),
        ("native_calls", 257),
        ("native_clock", 3),
        ("task_count", 257),
        ("observer_worker", 0),
        ("observer_start_ticks", 0),
        ("begin_sha256", "bad"),
        ("mode", "other"),
    ],
)
def test_closed_window_shape_and_counter_bounds(field, value):
    v = cut()
    v[field] = value
    with pytest.raises(ValueError):
        m.window(v)


def test_cut_excludes_earlier_matching_PID_and_preserves_unattributed_Raw():
    traces, raw = scenario()
    s = traces[0].scope
    full = combined.decode(raw, s, current=lambda: s)
    view = select(full, cut(), {"pid": 41}, "a" * 64)
    assert [i[1] for i in view.invocations] == [3, 4]
    assert len(full.tasks.allocations.native.calls) == 4
    assert select(full, cut(), {"pid": 200}, "a" * 64).invocations == ()
    assert not view.physical_authority and not view.accounting_eligible


@pytest.mark.parametrize("fault", ["clock", "count", "observer", "birth", "tasks"])
def test_cut_and_original_observer_must_match_the_entire_committed_window(fault):
    traces, raw = scenario()
    s = traces[0].scope
    full = combined.decode(raw, s, current=lambda: s)
    c = cut()
    if fault == "clock":
        c["native_clock"] = 2
    elif fault == "count":
        c.update(native_calls=5, native_clock=10)
    elif fault == "observer":
        c["observer_worker"] = 99 << 32 | 100
    elif fault == "birth":
        c["observer_start_ticks"] = 2
    else:
        c["task_count"] = 2
    with pytest.raises(ValueError):
        select(full, c, {"pid": 41}, "a" * 64)


def test_interleaved_call_across_the_claimed_cut_is_rejected_not_reordered():
    traces, raw = scenario()
    s = traces[0].scope
    full = combined.decode(raw, s, current=lambda: s)
    native = full.tasks.allocations.native
    calls = list(native.calls)
    calls[1] = replace(calls[1], end=5)
    full = replace(
        full,
        tasks=replace(
            full.tasks,
            allocations=replace(full.tasks.allocations, native=replace(native, calls=tuple(calls))),
        ),
    )
    with pytest.raises(ValueError):
        select(full, cut(), {"pid": 41}, "a" * 64)


@pytest.mark.parametrize("fault", ["active", "open", "error", "drift", "sealed", "birth", "tail"])
def test_readonly_boundary_rejects_unstable_or_active_state_without_sealing(fault):
    from types import SimpleNamespace

    from gpu_platform_agent.rm_dispatch_completion import _stamp
    from test_rm_dispatch_completion import scope

    s = scope()
    state = bytearray(struct.pack("<8Q", s.epoch, 1, 2, 2, 0, 4, 0, 0) + _stamp(s) + bytes(232))
    born = bytearray(struct.pack("<8Q", 0, 1, 1, 0, 0, 0, 0, 0))
    if fault in {"active", "open", "error"}:
        struct.pack_into("<Q", state, {"active": 32, "open": 56, "error": 48}[fault], 1)
    if fault == "sealed":
        struct.pack_into("<Q", state, 8, 2)
    if fault == "birth":
        struct.pack_into("<Q", born, 16, 0)
    if fault == "tail":
        state[-1] = 1
    reads = []

    def read():
        reads.append(True)
        v = bytearray(state)
        if fault == "drift" and len(reads) > 1:
            struct.pack_into("<Q", v, 16, 3)
        return bytes(v)

    native = SimpleNamespace(
        arm_attempted=True, seal_attempted=False, _map=read, _capacity=lambda: 256
    )
    birth = SimpleNamespace(_fresh=lambda: None, _map=lambda: bytes(born))
    t = object.__new__(capture._TaskFileCapture)
    t._current = lambda: None
    t.native, t.birth, t.birth_pin, t.scope = native, birth, birth, s
    t.task_read_attempted = t.sample_attempted = False
    t.identity = SimpleNamespace(start_ticks=1)
    t.owner = (41, 42)
    t.baseline_coverage = t.final_links = lambda: []
    t.baseline_coverage = []
    with pytest.raises(ValueError):
        t.boundary()
    assert not native.seal_attempted and not t.sample_attempted and not t.task_read_attempted


def test_actual_local_pidfd_held_before_release_is_not_a_late_numeric_PID_snapshot():
    read_fd, write_fd = os.pipe()
    pid = os.fork()
    if pid == 0:
        os.close(write_fd)
        os.read(read_fd, 1)
        os.close(read_fd)
        os._exit(0)
    os.close(read_fd)
    held = None
    try:
        original = NativeProcessIdentity.inspect_kernel(pid)
        held = _InitHandle(original)
        assert held.inspect() == original
        os.write(write_fd, b"x")
        os.close(write_fd)
        write_fd = None
        assert os.waitpid(pid, 0) == (pid, 0)
        with pytest.raises(ValueError):
            held.inspect()
    finally:
        if write_fd is not None:
            os.write(write_fd, b"x")
            os.close(write_fd)
            os.waitpid(pid, 0)
        if held is not None:
            held.close()
