"""CPU/fake kernel fixtures, NOT live module/source/generation authority."""

import dataclasses
import os
import struct
import threading
from types import SimpleNamespace

import pytest
from gpu_platform_agent import rm_dispatch_completion as m
from gpu_platform_agent import runtime_uvm_lifecycle_probe as shared
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from test_gsp_allocation_origin import ACTOR
from test_gsp_allocation_origin import scope as original_scope
from test_gsp_free_copy_program import VM as CopyVM
from test_gsp_origin_trace import configure, run_arm


def scope(**changes):
    original = dataclasses.asdict(original_scope())
    del original["send_function"]
    return dataclasses.replace(m.Scope(**original), **changes)


def alloc(*, extended=False, status=0, root=0, parent=0, obj=0x11223344, klass=0x41):
    data = struct.pack("<4I", root, parent, obj, klass)
    data += struct.pack("<Q", 0xFEDCBA9876543210)  # sensitive pointer: MUST NOT read/retain
    if extended:
        data += struct.pack("<Q", 0xDEADBEEFBAADF00D)
        data += struct.pack("<3I", 120, 1, status) + b"SECR"  # unknown alignment padding
    else:
        data += struct.pack("<2I", 120, status)
    return data


class VM(CopyVM):
    def __init__(self, selected=None):
        adapter = SimpleNamespace(**vars(m), ELEMENT_INDEX_OFFSET=19 * 8)
        super().__init__(selected or scope(), program_module=adapter)
        self.command = 0x2B
        self.parameter_bytes = 32
        self.dispatch_status = 0
        self.kernel_pointer = self.workspace

    def put(self, address, value, size=8):
        super().put(address, value, size)
        if address == self.CONTEXT + 19 * 8:
            # Synthetic exact compiler registers at fixed public offset1492.
            for register, word in (
                (0, self.dispatch_status),
                (20, self.kernel_pointer),
                (21, self.command),
                (23, self.parameter_bytes),
            ):
                super().put(self.CONTEXT + register * 8, word)

    def completion(self, data=None, *, command=0x2B, size=None, status=0, owner=ACTOR):
        self.command, self.dispatch_status = command, status
        data = alloc() if data is None else data
        self.parameter_bytes = len(data) if size is None else size
        return super().event("entry", owner=owner, lr=0, raw=data)

    def snapshot(self, current=None):
        return m.decode_snapshot(self.seed, self.raw, current=current or (lambda: self.seed))


@pytest.mark.parametrize("extended", [False, True])
def test_kernel_owned_allocation_completion_skips_all_pointers_and_padding(extended):
    vm = VM()
    raw = alloc(extended=extended)
    vm.completion(raw)
    result = vm.snapshot()
    assert result.successful_root_handle == 0x11223344
    assert result.kernel_dispatch_succeeded and result.parameter_succeeded
    assert result.scalars == (0, 0, 0x11223344, 0x41, 120, int(extended), 0, 0)
    assert [n for _, n in vm.reads] == ([16, 12] if extended else [16, 8])
    assert vm.reads == [
        (vm.workspace, 16),
        (vm.workspace + (32 if extended else 24), 12 if extended else 8),
    ]
    assert bytes.fromhex("1032547698badcfe") not in vm.raw and b"SECR" not in vm.raw
    assert not any(
        getattr(result, n)
        for n in [
            "original_source_authenticated",
            "generation_established",
            "complete_inventory",
            "physical_authority",
            "accounting_eligible",
        ]
    )
    assert "11223344" not in repr(result) and "0x" not in repr(vm.seed)


@pytest.mark.parametrize("native,parameter", [(1, 0), (0, 1), (0xFFFFFFFF, 0), (0, 0xFFFFFFFF)])
def test_both_native_dispatch_and_kernel_parameter_status_are_required(native, parameter):
    vm = VM()
    vm.completion(alloc(status=parameter), status=native)
    result = vm.snapshot()
    assert result.kernel_dispatch_succeeded == (native == 0)
    assert result.parameter_succeeded == (parameter == 0)
    assert result.successful_root_handle is None
    assert result.scalars[-2:] == (parameter, native)


def test_free_header_is_canonicalized_without_claiming_whole_return():
    vm = VM()
    vm.completion(struct.pack("<4I", 55, 0, 55, 17), command=0x29)
    result = vm.snapshot()
    assert result.scalars == (55, 0, 55, 0, 0, 0, 17, 0)
    assert result.command == 0x29 and result.parameter_bytes == 16
    assert result.successful_root_handle is None and not result.physical_authority
    assert vm.reads == [(vm.workspace, 16)]


@pytest.mark.parametrize(
    "changes", [{"root": 3}, {"parent": 3}, {"obj": 0}, {"klass": 0}, {"klass": 0x80}]
)
def test_successful_nonroot_or_unrecognized_root_shape_does_not_invent_client(changes):
    vm = VM()
    vm.completion(alloc(**changes))
    assert vm.snapshot().successful_root_handle is None


@pytest.mark.parametrize("command", [0, 0x27, 0x28, 0x2A, 0x54, 0xD3, 0xFFFFFFFF])
def test_other_dispatch_commands_are_not_read_or_misrepresented_as_full_coverage(command):
    vm = VM()
    before = vm.raw
    vm.completion(command=command)
    assert vm.raw == before and vm.reads == []
    with pytest.raises(DiagnosticError, match="incomplete-or-gap"):
        vm.snapshot()


@pytest.mark.parametrize(
    "command,size", [(0x2B, 16), (0x2B, 40), (0x2B, 49), (0x29, 32), (0x29, 0)]
)
def test_unknown_selected_ABI_is_sticky_gap_without_kernel_read(command, size):
    vm = VM()
    vm.completion(command=command, size=size)
    assert vm.reads == [] and vm.state(48) == 1
    with pytest.raises(DiagnosticError, match="incomplete-or-gap"):
        vm.snapshot()
    vm.completion()
    assert vm.reads == [] and vm.state(48) == 1


def test_original_subtree_is_checked_before_and_after_reads():
    vm = VM()
    vm.ancestor_group += 1
    before = vm.raw
    vm.completion()
    assert vm.raw == before and not vm.reads
    vm.ancestor_group = vm.seed.group_id
    vm.before_read = lambda vm, *_: setattr(vm, "ancestor_group", vm.seed.group_id + 1)
    vm.completion()
    assert vm.state(16) == 1  # no complete publication after scope drift
    with pytest.raises(DiagnosticError, match="incomplete-or-gap"):
        vm.snapshot()


@pytest.mark.parametrize("fault", ["read", "null", "unaligned", "missing-map", "cas-loss"])
def test_partial_or_racing_completion_never_becomes_positive(fault):
    vm = VM()
    if fault == "read":
        vm.read_failure = True
    elif fault == "null":
        vm.kernel_pointer = 0
    elif fault == "unaligned":
        vm.kernel_pointer += 1
    elif fault == "missing-map":
        vm.missing_map = True
    else:
        vm.before_cas = lambda vm, address: vm.put(address, 1)
    vm.completion()
    with pytest.raises(DiagnosticError, match="incomplete-or-gap"):
        vm.snapshot()


def test_a_completed_witness_is_frozen_not_a_new_generation_or_continuous_inventory():
    vm = VM()
    vm.completion()
    saved = vm.raw
    vm.completion(alloc(obj=999), owner=ACTOR + 1)
    assert vm.raw == saved
    assert vm.snapshot().successful_root_handle == 0x11223344
    fresh = VM()
    assert fresh.raw != saved
    with pytest.raises(DiagnosticError, match="incomplete-or-gap"):
        fresh.snapshot()


@pytest.mark.parametrize("stage", ["before", "after"])
def test_current_rechecked_and_reader_errors_redacted(stage):
    vm = VM()
    vm.completion()
    calls = []

    def current():
        calls.append(1)
        if len(calls) == (1 if stage == "before" else 2):
            raise RuntimeError("TEST secret address 0xfeed")
        return vm.seed

    with pytest.raises(DiagnosticError, match="^rm-dispatch-current-reader$"):
        vm.snapshot(current)


@pytest.mark.parametrize("offset", range(0, m.STATE_BYTES, 8))
def test_existing_fixed_arm_rejects_every_changed_word_and_never_resets(offset):
    trace = m._DispatchTrace(lambda: None, scope())
    trace.map_fd = 101
    raw = bytearray(trace.initial_state())
    raw[offset] ^= 1
    assert run_arm(trace.arm_code(), raw) == (0, raw)


def backend(monkeypatch):
    monkeypatch.setattr(shared, "_cpus", lambda: (0, 19))
    trace = m._DispatchTrace(lambda: None, scope())
    return trace, configure(monkeypatch, trace)


def test_fixed_offset_loader_reuses_owned_FDs_current_single_arm_and_cleanup(monkeypatch):
    trace, state = backend(monkeypatch)
    with trace:
        assert len(trace.fds) == 5 and len(trace.links) == len(trace.events) == 1
        assert {row[2] for row in state["events"].values()} == {1492}
        trace.arm()
        vm = VM(trace.scope)
        vm.completion()
        state["raw"] = vm.raw
        projected, rows = trace.sample()
        assert projected["raw_scalars"] == vm.raw[96:128] and rows == trace.baseline_coverage
        assert m.decode_snapshot(
            trace.scope, vm.raw, current=lambda: trace.scope
        ).parameter_succeeded
        with pytest.raises(ValueError):
            trace.arm()
    assert trace.close_result and state["closed"] == list(reversed(trace.fds))
    assert state["ops"].count(("extra", 10)) == 1


@pytest.mark.parametrize(
    "fault", ["notrace", "offset", "cookie", "foreign-program", "miss", "recursion"]
)
def test_wrong_offset_or_link_never_arms(monkeypatch, fault):
    trace, state = backend(monkeypatch)
    state["fault"] = fault
    with pytest.raises(ValueError):
        trace.__enter__()
    assert trace.closed and ("extra", 10) not in state["ops"]


@pytest.mark.parametrize("fail_at", range(1, 11))
def test_partial_install_never_adopts_or_retries_ambiguous_FDs(monkeypatch, fail_at):
    trace, state = backend(monkeypatch)
    state["fail_at"] = fail_at
    with pytest.raises((ValueError, OSError)):
        trace.__enter__()
    assert trace.closed and state["closed"] == list(reversed(trace.fds))
    prior = list(state["closed"])
    trace.close()
    assert state["closed"] == prior


def test_foreign_thread_cannot_read_arm_close_or_poison_receipt(monkeypatch):
    trace, state = backend(monkeypatch)
    with trace:
        prior = list(state["ops"])
        rejected = []

        def other():
            for operation in (trace.sample, trace.arm, trace.close):
                try:
                    operation()
                except ValueError:
                    rejected.append(True)

        worker = threading.Thread(target=other)
        worker.start()
        worker.join(timeout=2)
        assert not worker.is_alive() and len(rejected) == 3
        assert prior == state["ops"] and trace.close_result is None
    assert trace.close_result is True


def test_actual_fork_cannot_adopt_parent_observing_FDs(monkeypatch):
    trace, state = backend(monkeypatch)
    with trace:
        pid = os.fork()
        if pid == 0:
            rejected = 0
            for operation in (trace.arm, trace.sample, trace.close):
                try:
                    operation()
                except ValueError:
                    rejected += 1
            os._exit(0 if rejected == 3 else 1)
        child, status = os.waitpid(pid, 0)
        assert child == pid and os.waitstatus_to_exitcode(status) == 0
        assert not trace.arm_attempted and trace.close_result is None
    assert trace.close_result is True and state["closed"] == list(reversed(trace.fds))


def test_current_loss_before_read_still_allows_local_owned_cleanup(monkeypatch):
    trace, state = backend(monkeypatch)
    trace.__enter__()
    trace.arm()
    prior = list(state["ops"])

    def lost():
        raise PermissionError("TEST lost authority")

    trace.current = lost
    with pytest.raises(PermissionError):
        trace.sample()
    assert prior == state["ops"]
    trace.close()
    assert trace.close_result is True


@pytest.mark.parametrize(
    "field,value",
    [
        ("epoch", True),
        ("source_revision", 0),
        ("group_id", 0),
        ("level", True),
        ("level", 33),
        ("source_uid", "invalid"),
    ],
)
def test_scope_labels_have_strict_shape_but_are_never_authority(field, value):
    with pytest.raises(DiagnosticError):
        scope(**{field: value})


def test_source_drift_and_private_or_reserved_map_words_are_rejected():
    vm = VM()
    vm.completion()
    with pytest.raises(DiagnosticError, match="current"):
        vm.snapshot(lambda: scope(epoch=18))
    for offset in (24, 32, 40, 56, 152, 320):
        corrupt = bytearray(vm.raw)
        corrupt[offset] = 1
        with pytest.raises(DiagnosticError, match="private"):
            m.project(vm.seed, bytes(corrupt))
