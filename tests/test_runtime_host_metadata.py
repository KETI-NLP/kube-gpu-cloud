"""Global scalar ABI/coverage TESTs; never allocation/fence/return authority."""

import os
import stat
import struct
from collections import Counter

import pytest
from gpu_platform_agent import runtime_host_metadata as m
from gpu_platform_agent import runtime_host_metadata_programs as code
from gpu_platform_agent.runtime_task_file_layout import (
    TaskFileObservationError,
    task_coverage_layout,
    task_vma_layout,
)
from test_runtime_task_file_layout import declarations
from test_runtime_task_file_observation import VM


def task(pid=1, tid=1, birth=10, files=0, shared=1, mm=0, shared_mm=1, sid=1, seq=0, kind=1):
    return code.TASK_RECORD.pack(
        code.TASK_MAGIC, kind, sid, seq, pid, tid, birth, files, shared, mm, shared_mm, 0
    )


def end(record=code.TASK_RECORD, magic=code.TASK_MAGIC, sid=1, count=1):
    return record.pack(magic, 2, sid, max(0, count - 1), *([0] * (record.size // 8 - 4)))


def tasks_raw():
    return (
        task()
        + task(100, 100, 20, 1, 1, 1, 1, seq=1)
        + task(100, 101, 21, 1, 1, 1, 1, seq=2)
        + task(100, 102, 22, 1, 0, 1, 1, seq=3)
        + end(count=4)
    )


def fd(pid=100, tid=100, birth=20, number=4, sid=2, seq=0, mode=stat.S_IFCHR | 0o600, ino=7):
    return m.RECORD.pack(
        m.MAGIC, 1, sid, seq, pid, tid, birth, number, 3 << 20, ino, mode, 195 << 20 | 255
    )


def vma(pid=100, tid=100, birth=20, start=4096, stop=8192, sid=3, seq=0, total=1, anonymous=False):
    return code.VMA_RECORD.pack(
        code.VMA_MAGIC,
        1,
        sid,
        seq,
        pid,
        tid,
        birth,
        start,
        stop,
        0 if anonymous else 3 << 20,
        0 if anonymous else 7,
        0 if anonymous else stat.S_IFCHR | 0o600,
        0 if anonymous else 195 << 20 | 255,
        total,
    )


def test_public_coverage_and_VMA_layouts_use_typed_offsets_not_version_guesses():
    raw, file = declarations()
    t, v = task_coverage_layout(raw), task_vma_layout(raw)
    assert (t.task_pid, t.task_files, t.task_mm, t.task_leader) == (16, 32, 40, 48)
    assert (v.vma_start, v.vma_end, v.vma_file, v.vma_mm, v.mm_count) == (0, 8, 32, 40, 24)
    assert v.file_inode == file.file_inode and v.attach_btf_id != file.attach_btf_id


@pytest.mark.parametrize(
    "damage",
    [
        "files-pointer",
        "mm-pointer",
        "leader-pointer",
        "files-bitfield",
        "map-count-signed",
        "vma-context",
        "vma-file-pointer",
        "vma-arity",
        "vma-return",
        "vma-duplicate",
    ],
)
def test_new_pointer_context_and_count_ABIs_fail_closed(damage):
    raw, _ = declarations(host_change=damage)
    decoder = (
        task_coverage_layout
        if damage in {"files-pointer", "mm-pointer", "leader-pointer", "files-bitfield"}
        else task_vma_layout
    )
    with pytest.raises(TaskFileObservationError):
        decoder(raw)


def test_task_program_exports_only_presence_sharing_flags_not_kernel_pointers():
    layout = task_coverage_layout(declarations()[0])
    vm = VM()
    vm.put(0x3020, 0xFA000000)
    vm.put(0x3028, 0xFB000000)
    vm.put(0x3030, 0x3100)
    vm.put(0x3120, 0xFA000000)
    vm.put(0x3128, 0xFB000000)
    raw = vm.run(code.task_coverage_program(layout))
    values = code.TASK_RECORD.unpack(raw)
    assert values == (code.TASK_MAGIC, 1, 7, 0, 100, 101, 1234, 1, 1, 1, 1, 0)
    assert set(vm.calls) == {113, 127}
    vm = VM()
    vm.put(0x1008, 0)
    assert vm.run(code.task_coverage_program(layout)) == end(sid=7)


@pytest.mark.parametrize("private", [False, True])
def test_pointer_sharing_is_positive_equality_not_root_or_name_whitelist(private):
    layout = task_coverage_layout(declarations()[0])
    vm = VM()
    vm.put(0x3020, 0xF1000000)
    vm.put(0x3028, 0xF2000000)
    vm.put(0x3030, 0x3100)
    vm.put(0x3120, 0xF1000001 if private else 0xF1000000)
    vm.put(0x3128, 0xF2000000)
    values = code.TASK_RECORD.unpack(vm.run(code.task_coverage_program(layout)))
    assert values[7:] == (1, int(not private), 1, 1, 0)


def vma_vm(*, anonymous=False, fault=None):
    vm = VM(fault=fault)
    vm.output_size = 112
    vm.put(0x1010, 0x8000)
    vm.put(0x8000, 4096)
    vm.put(0x8008, 8192)
    vm.put(0x8020, 0 if anonymous else 0x4000)
    vm.put(0x8028, 0x9000)
    vm.put(0x9018, 1, 4)
    return vm


@pytest.mark.parametrize("anonymous", [False, True])
def test_VMA_scalar_program_keeps_mm_count_even_for_anonymous_mappings(anonymous):
    raw = vma_vm(anonymous=anonymous).run(code.vma_program(task_vma_layout(declarations()[0])))
    expected = code.VMA_RECORD.pack(
        code.VMA_MAGIC,
        1,
        7,
        0,
        100,
        101,
        1234,
        4096,
        8192,
        0 if anonymous else 3 << 20 | 7,
        0 if anonymous else 900,
        0 if anonymous else stat.S_IFCHR | 0o600,
        0 if anonymous else 195 << 20 | 255,
        1,
    )
    assert raw == expected


@pytest.mark.parametrize(
    "fault",
    [
        0x3014,
        0x3010,
        0x3018,
        0x8000,
        0x8008,
        0x8028,
        0x9018,
        0x8020,
        0x4018,
        0x5018,
        0x5000,
        0x5004,
        0x5008,
        0x6000,
    ],
)
def test_each_public_VMA_read_failure_is_explicit_not_silently_absent(fault):
    raw = vma_vm(fault=fault).run(code.vma_program(task_vma_layout(declarations()[0])))
    assert struct.unpack_from("<Q", raw, 8)[0] == 3


@pytest.mark.parametrize(
    "damage",
    [
        "empty",
        "no-end",
        "dirty-end",
        "wrong-session",
        "duplicate",
        "no-init",
        "no-leader",
        "flag",
        "reserved",
        "error",
        "seq",
    ],
)
def test_task_frame_and_group_coverage_cannot_be_completed_by_empty_EOF(damage):
    raw = tasks_raw()
    if damage == "empty":
        raw = b""
    elif damage == "no-end":
        raw = raw[:-96]
    elif damage == "dirty-end":
        raw = task(kind=2)
    elif damage == "wrong-session":
        raw = task() + end(sid=2)
    elif damage == "duplicate":
        raw = task() + task(seq=1) + end(count=2)
    elif damage == "no-init":
        raw = task(100, 100) + end()
    elif damage == "no-leader":
        raw = task() + task(100, 101, shared=0, files=1, seq=1) + end(count=2)
    elif damage == "flag":
        raw = task(files=2) + end()
    elif damage == "reserved":
        raw = raw[:88] + struct.pack("<Q", 1) + raw[96:]
    elif damage == "error":
        raw = task(kind=3) + end()
    elif damage == "seq":
        raw = task(seq=1) + end()
    with pytest.raises(TaskFileObservationError):
        m.decode_tasks(raw)


def test_global_file_and_VMA_metadata_are_not_permissions():
    sid, tasks = m.decode_tasks(tasks_raw())
    assert sid == 1 and len(tasks) == 4
    value = m.decode_tables(fd() + end(m.RECORD, m.MAGIC, sid=2), tasks, {195})
    assert value[1] == {(100, 100): 1} and value[2][100, 100][4] == (
        os.makedev(3, 0),
        7,
        stat.S_IFCHR | 0o600,
        os.makedev(195, 255),
    )
    value = m.decode_tables(
        vma() + end(code.VMA_RECORD, code.VMA_MAGIC, sid=3), tasks, {195}, vma=True
    )
    assert value[1] == {(100, 100): 1} and len(value[2][100, 100]) == 1


@pytest.mark.parametrize(
    "damage",
    [
        "partial-count",
        "changed-count",
        "overlap",
        "birth",
        "unknown-task",
        "error",
        "dirty-end",
        "anonymous",
    ],
)
def test_VMA_range_count_and_birth_failures_never_complete_a_table(damage):
    tasks = m.decode_tasks(tasks_raw())[1]
    raw = vma() + end(code.VMA_RECORD, code.VMA_MAGIC, sid=3)
    if damage == "partial-count":
        raw = vma(total=2) + end(code.VMA_RECORD, code.VMA_MAGIC, sid=3)
    elif damage == "changed-count":
        raw = (
            vma(total=2)
            + vma(start=8192, stop=12288, seq=1, total=1)
            + end(code.VMA_RECORD, code.VMA_MAGIC, sid=3, count=2)
        )
    elif damage == "overlap":
        raw = (
            vma(total=2)
            + vma(start=4096, stop=12288, seq=1, total=2)
            + end(code.VMA_RECORD, code.VMA_MAGIC, sid=3, count=2)
        )
    elif damage == "birth":
        raw = vma(birth=99) + end(code.VMA_RECORD, code.VMA_MAGIC, sid=3)
    elif damage == "unknown-task":
        raw = vma(tid=199) + end(code.VMA_RECORD, code.VMA_MAGIC, sid=3)
    elif damage == "error":
        raw = bytearray(raw)
        struct.pack_into("<Q", raw, 8, 3)
        raw = bytes(raw)
    elif damage == "dirty-end":
        raw += b"X"
    else:
        raw = vma(anonymous=True) + end(code.VMA_RECORD, code.VMA_MAGIC, sid=3)
        value = m.decode_tables(raw, tasks, {195}, vma=True)
        assert value[1] == {(100, 100): 1} and value[2] == {}
        return
    with pytest.raises(TaskFileObservationError):
        m.decode_tables(raw, tasks, {195}, vma=True)


@pytest.fixture
def session(monkeypatch):
    state = dict(fault=None, captures=0, active={}, opened=[], closed=[], buffers=[])
    realclose, realmap, realpidfd = os.close, m.mmap.mmap, os.pidfd_open
    raw, _ = declarations()
    monkeypatch.setattr(m, "MAX_ROWS", 8)
    monkeypatch.setattr(m, "MAX_TASKS", 8)
    monkeypatch.setattr(
        m,
        "_stamp",
        lambda: (
            2 if state["fault"] == "scope" and state["captures"] == 8 else 1,
            b"TEST-boot",
            7,
            8,
        ),
    )

    def layout(kind):
        decoder = {
            "task_cover": task_coverage_layout,
            "task_vma": task_vma_layout,
            "task_file": __import__(
                "gpu_platform_agent.runtime_task_file_layout", fromlist=["task_file_layout"]
            ).task_file_layout,
        }[kind]
        return decoder(raw), "changed" if state["fault"] == "BTF" and state[
            "captures"
        ] == 8 else "TEST-BTF"

    monkeypatch.setattr(m, "_kernel_layout", layout)

    def opened():
        fd = os.open("/dev/null", os.O_RDONLY | os.O_CLOEXEC)
        ordinal = len(state["opened"]) + 1
        state["active"][fd] = ordinal
        state["opened"].append((fd, ordinal))
        return fd

    def close(fd):
        ordinal = state["active"].pop(fd)
        state["closed"].append((fd, ordinal))
        realclose(fd)
        if state["fault"] == "close" and len(state["closed"]) == 1:
            raise OSError("TEST secret")

    def pidfd(pid, flags):
        value = realpidfd(pid, flags)
        ordinal = len(state["opened"]) + 1
        state["active"][value] = ordinal
        state["opened"].append((value, ordinal))
        return value

    def buffer(*args):
        value = realmap(*args)
        state["buffers"].append(value)
        return value

    monkeypatch.setattr(m.os, "close", close)
    monkeypatch.setattr(m.os, "pidfd_open", pidfd)
    monkeypatch.setattr(m.mmap, "mmap", buffer)
    monkeypatch.setattr(
        m,
        "device_descriptors",
        lambda pid, tid, *_, **__: ([], 1 if state["fault"] == "not-empty" else 0),
    )

    class Kernel:
        def __init__(self):
            self.programs, self.links, self.streams = {}, {}, {}
            self.link_pids = {}

        def load(self, data, abi):
            if state["fault"] == "load" and len(self.programs) == 1:
                raise OSError("TEST secret")
            fd = opened()
            self.programs[fd] = (len(self.programs) + 1, data, abi)
            return fd

        def program(self, fd, data):
            identifier, expected, _ = self.programs[fd]
            assert data == expected
            return identifier, "TEST-tag", 1, 0

        def link_all(self, program):
            if state["fault"] == "link" and len(self.links) == 1:
                raise OSError("TEST secret")
            fd = opened()
            self.links[fd] = program
            self.link_pids[fd] = 0
            return fd

        def link(self, program, pidfd):
            raw = m.bounded_read(f"/proc/self/fdinfo/{pidfd}")
            pid = int(
                next(row.partition(b":")[2] for row in raw.splitlines() if row.startswith(b"Pid:"))
            )
            fd = opened()
            self.links[fd] = program
            self.link_pids[fd] = pid
            return fd

        def link_identity(self, fd, program, pid, *, target):
            assert pid == self.link_pids[fd] and target in {"task", "task_file", "task_vma"}
            assert self.programs[self.links[fd]][0] == program
            return (900 if state["fault"] == "link-current" and state["captures"] else fd), program

        def iterator(self, link):
            state["captures"] += 1
            n = state["captures"]
            sid = 2 if state["fault"] == "session" and n == 6 else n
            if n in {1, 4, 5, 8}:
                wire = (
                    tasks_raw()[:-96]
                    + task(
                        100,
                        103,
                        24 if state["fault"] == "birth" and n == 8 else 23,
                        1,
                        0,
                        1,
                        1,
                        seq=4,
                    )
                    + end(count=5)
                )
                rows = [list(r) for r in code.TASK_RECORD.iter_unpack(wire)]
                for row in rows:
                    row[2] = sid
                if state["fault"] == "task-exit" and n == 8:
                    rows.pop(-2)
                    rows[-1][3] -= 1
                wire = b"".join(code.TASK_RECORD.pack(*r) for r in rows)
            elif n in {2, 6}:
                wire = (
                    fd(sid=sid, ino=8 if state["fault"] == "protected-FD" and n == 6 else 7)
                    + fd(tid=102, birth=22, number=7, sid=sid, seq=1)
                    + end(m.RECORD, m.MAGIC, sid=sid, count=2)
                )
            else:
                wire = (
                    vma(sid=sid, total=2 if state["fault"] == "partial-VMA" else 1)
                    + vma(tid=102, birth=22, sid=sid, seq=1)
                    + vma(tid=103, birth=23, sid=sid, seq=2)
                    + end(code.VMA_RECORD, code.VMA_MAGIC, sid=sid, count=3)
                )
                if state["fault"] == "truncated" and n == 3:
                    wire = wire[:-1]
            fdnum = opened()
            self.streams[fdnum] = [wire, 0, n]
            return fdnum

        def readv(self, fd, buffers):
            wire, offset, n = self.streams[fd]
            if state["fault"] == "read" and n == 3:
                raise OSError("TEST secret")
            value = wire[offset : offset + len(buffers[0])]
            buffers[0][: len(value)] = value
            self.streams[fd][1] += len(value)
            return len(value)

    kernel = Kernel()
    state["kernel"] = kernel
    monkeypatch.setattr(m, "_Kernel", lambda: kernel)
    monkeypatch.setattr(m.os, "readv", kernel.readv)
    yield state
    assert state["active"] == {}
    assert Counter(state["opened"]) == Counter(state["closed"])
    assert all(value.closed for value in state["buffers"])


def test_global_session_combines_positive_NULL_shared_private_empty_and_full_VMA_counts(
    session, monkeypatch
):
    def no_reopen(*_args, **_kwargs):
        pytest.fail("global observer must never enumerate then reopen a PID")

    monkeypatch.setattr(m.os, "pidfd_open", no_reopen)
    with m.HostMetadataObservation({195}) as held:
        result = held.collect()
        held.finish()
        assert len(result) == 5 and held.counts == (5, 3, 4)
        assert result[100, 100] == result[100, 101]
        assert result[100, 103].fds == () and result[100, 103].fd_count == 0
        assert result[100, 103].vma_count == 1
        assert len(held.sessions) == 8 and held.finished
        with pytest.raises(TaskFileObservationError):
            held.collect()
        with pytest.raises(TaskFileObservationError):
            held.finish()
    assert len(session["opened"]) == 14  # 3 programs + 3 links + 8 iterators.
    with pytest.raises(TaskFileObservationError):
        held.current()


@pytest.mark.parametrize(
    "fault",
    [
        "load",
        "link",
        "link-current",
        "close",
        "read",
        "truncated",
        "session",
        "partial-VMA",
        "protected-FD",
        "not-empty",
        "birth",
        "task-exit",
        "BTF",
        "scope",
    ],
)
def test_global_partial_changed_replayed_or_closed_session_never_retries_or_leaks(session, fault):
    session["fault"] = fault
    with pytest.raises((TaskFileObservationError, OSError)):
        with m.HostMetadataObservation({195}) as held:
            held.collect()
            held.finish()
    assert session["captures"] <= 8


def test_ALL_selector_is_explicit_zeroed_UAPI_not_failed_pidfd_fallback():
    import ctypes

    from gpu_platform_agent.runtime_task_file_observation import _Kernel

    kernel = object.__new__(_Kernel)
    calls = []

    def call(command, raw):
        assert command == 28
        program, zero, attach, flags, address, size = struct.unpack("<IIIIQI", raw)
        assert (program, zero, attach, flags, size) == (9, 0, 28, 0, 12)
        assert ctypes.string_at(address, size) == bytes(12)
        calls.append(command)
        return 7

    kernel.call = call
    assert kernel.link_all(9) == 7 and calls == [28]
