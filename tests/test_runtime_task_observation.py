"""Public task births and scalar bytecode TESTs, no GPU/return authority."""

import struct

import pytest
from gpu_platform_agent import runtime_task_observation as m
from gpu_platform_agent.runtime_task_file_layout import (
    TaskFileObservationError,
    TaskLayout,
    task_layout,
)
from test_runtime_task_file_layout import declarations
from test_runtime_task_file_observation import VM


def record(kind=1, sid=1, seq=0, pid=100, tid=100, birth=1234, tail=0):
    return m.RECORD.pack(m.MAGIC, kind, sid, seq, pid, tid, birth, tail, 0, 0, 0, 0)


def terminal(seq=0):
    return record(kind=2, seq=seq, pid=0, tid=0, birth=0)


def test_public_task_ABI_and_all_thread_birth_rows_include_FDless_tasks():
    raw, file = declarations()
    assert task_layout(raw) == TaskLayout(file.attach_btf_id + 3, 16, 20, 24)
    value = m.decode_tasks(record() + record(seq=1, tid=101, birth=1235) + terminal(1), 100)
    assert value.rows == (m.TaskRow(100, 100, 1234), m.TaskRow(100, 101, 1235))
    assert not hasattr(value, "authority")


@pytest.mark.parametrize("change", ["ctx-size", "arity", "return", "pointer", "duplicate"])
def test_task_target_context_and_function_are_not_file_target_guesses(change):
    with pytest.raises(TaskFileObservationError):
        task_layout(declarations(task_change=change)[0])


@pytest.mark.parametrize(
    "bad",
    [
        "empty",
        "empty-terminal",
        "missing-terminal",
        "duplicate",
        "no-leader",
        "pid",
        "gap",
        "session",
        "error",
        "tail",
        "truncated",
    ],
)
def test_task_transport_never_turns_missing_or_unbound_task_into_coverage(bad):
    raw = record() + terminal()
    if bad == "empty":
        raw = b""
    if bad == "empty-terminal":
        raw = terminal()
    if bad == "missing-terminal":
        raw = record()
    if bad == "duplicate":
        raw = record() + record(seq=1) + terminal(1)
    if bad == "no-leader":
        raw = record(tid=101) + terminal()
    if bad == "pid":
        raw = record(pid=101) + terminal()
    if bad == "gap":
        raw = record(seq=1) + terminal()
    if bad == "session":
        raw = record(sid=2) + terminal()
    if bad == "error":
        raw = record(kind=3) + terminal()
    if bad == "tail":
        raw = record(tail=1) + terminal()
    if bad == "truncated":
        raw = raw[:-1]
    with pytest.raises(TaskFileObservationError):
        m.decode_tasks(raw, 100)


def test_task_bytecode_uses_only_refcounted_task_scalar_fields_and_zero_tail():
    layout = task_layout(declarations()[0])
    vm = VM()
    raw = vm.run(m.task_instructions(layout))
    assert raw == record(sid=7, tid=101)
    assert vm.reads == [(0x3014, 4), (0x3010, 4), (0x3018, 8)]
    assert set(vm.calls) == {113, 127}
    vm = VM()
    vm.put(0x1008, 0)
    assert vm.run(m.task_instructions(layout)) == m.RECORD.pack(m.MAGIC, 2, 7, 0, *([0] * 8))


@pytest.mark.parametrize("fault", [0x3014, 0x3010, 0x3018])
def test_task_metadata_error_is_explicit_not_an_omitted_thread(fault):
    vm = VM(fault=fault)
    raw = vm.run(m.task_instructions(task_layout(declarations()[0])))
    assert struct.unpack_from("<Q", raw, 8)[0] == 3
