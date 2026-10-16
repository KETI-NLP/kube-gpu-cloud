"""TEST syscall/bytecode coverage; actual kernel cross-PID proof is separate.

perf's output PID/CPU selection is NOT our BPF target selector. The Linux
kprobe callback runs BPF before output filtering; the existing bytecode selects
the original subtree. Do not "fix" this by adopting a PID as GPU authority or
attaching one duplicate BPF callback per CPU. These tests do NOT emulate/prove
the kernel's callback delivery ordering, continuity, or physical return.
"""

import pytest
import test_runtime_target_driver_trace as target
import test_runtime_uvm_lifecycle_probe as base
import test_runtime_uvm_release_trace as release


@pytest.mark.parametrize("profile", ["RM", "UVM-v1", "UVM-v2"])
def test_existing_perf_output_placement_not_target_selector(monkeypatch, profile):
    if profile == "UVM-v2":
        trace, state = release.native_backend(monkeypatch)
    else:
        trace, state = target.native_backend(monkeypatch, profile == "RM")
    syscall = trace.libc.syscall
    calls = []

    def recording(*args):
        calls.append((args[2].value, args[3].value))
        return syscall(*args)

    monkeypatch.setattr(trace.libc, "syscall", recording)
    with trace:
        kinds = trace.kinds()
        assert len(calls) == len(kinds) == (6 if profile == "UVM-v2" else 4)
        assert calls == [
            (trace.owner[1], -1) if kind.startswith("create") else (-1, trace.cpus[0])
            for kind in kinds
        ]
        assert trace.coverage() == trace.baseline_coverage
    assert trace.closed and state["closed"] == list(reversed(trace.fds))


@pytest.mark.parametrize("rm", [True, False])
@pytest.mark.parametrize("pid,tid", [(51, 51), (61, 62), (91, 95)])
def test_other_process_in_original_subtree_captured_and_freed_elsewhere(rm, pid, tid):
    vm = target.VM(rm=rm)
    # Unlike the old same-TGID thread tests, creation has a different TGID.
    vm.put(0x5000, 0x6000)
    vm.event("create-entry", pid=pid, tid=tid, group=77)
    vm.event("create-return", pid=pid, tid=tid, group=77)
    assert vm.counts[:5] == [1, 1, 0, 0, 0]
    vm.event("destroy-entry", pid=201, tid=202, group=999, target=0x6000)
    vm.event("destroy-return", pid=201, tid=202, group=999)
    assert vm.counts[:5] == [1, 1, 1, 1, 0]
    assert not vm.objects and not vm.threads


@pytest.mark.parametrize("rm", [True, False])
@pytest.mark.parametrize("pid,tid", [(41, 41), (51, 51), (61, 62)])
def test_same_or_foreign_PID_outside_original_subtree_never_selected(rm, pid, tid):
    vm = target.VM(rm=rm)
    vm.put(0x5000, 0x6000)
    vm.event("create-entry", pid=pid, tid=tid, group=78)
    vm.event("create-return", pid=pid, tid=tid, group=78)
    vm.event("destroy-entry", pid=201, tid=202, target=0x6000)
    vm.event("destroy-return", pid=201, tid=202)
    assert vm.counts[:5] == [0] * 5 and not vm.objects and not vm.threads


@pytest.mark.parametrize("rm", [True, False])
def test_wrong_process_return_cannot_complete_another_original_frame(rm):
    vm = target.VM(rm=rm)
    vm.put(0x5000, 0x6000)
    vm.event("create-entry", pid=51, tid=52)
    vm.event("create-return", pid=61, tid=62)
    assert vm.counts[:5] == [1, 0, 0, 0, 0] and not vm.objects
    vm.event("create-return", pid=51, tid=52)
    assert vm.counts[:5] == [1, 1, 0, 0, 0] and vm.objects


@pytest.mark.parametrize("deferred", [False, True])
@pytest.mark.parametrize("pid,tid", [(51, 51), (61, 62), (91, 95)])
def test_cross_process_UVM_keeps_exact_deferred_frame_and_retirement(deferred, pid, tid):
    vm = release.VM()
    vm.event("create-entry", pid=pid, tid=tid, pointer=0x6000, group=77)
    vm.event("create-return", pid=pid, tid=tid, pointer=0x6000, group=77)
    assert vm.count(16) == vm.count(24) == 1 and vm.count(80) == 0
    if deferred:
        vm.event("deferred-entry", pid=201, tid=202, pointer=0x6000, group=999)
    vm.event("destroy-entry", pid=201, tid=202, pointer=0x6000, group=999)
    vm.event("destroy-return", pid=201, tid=202, pointer=0x6000, group=999)
    if deferred:
        assert vm.count(80) == 0 and vm.objects
        vm.event("deferred-return", pid=201, tid=202, pointer=0x6000, group=999)
    assert vm.count(80) == 1 and vm.count(48) == 0 and not vm.objects and not vm.threads


def test_standalone_PID_scoped_diagnostic_is_not_subtree_capture():
    vm = base.VM()
    vm.event("create-entry", pid=51, tid=52)
    vm.event("create-return", pid=51, tid=52)
    assert vm.counts == [0] * 6
