"""Original per-process metadata composition; all kernel ports are TESTs."""

import os
import stat
from collections import Counter
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_task_file_census as m
from gpu_platform_agent import runtime_task_file_observation as files
from gpu_platform_agent import runtime_task_observation as tasks
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_task_file_layout import TaskFileObservationError, TaskLayout
from test_runtime_task_file_layout import declarations


@pytest.fixture
def scenario(monkeypatch):
    process = object.__new__(KernelProcessHandle)
    process.fd = os.open("/dev/null", os.O_RDONLY)
    original = SimpleNamespace(pid=100, start_ticks=1, cgroup="/TEST")
    state = dict(
        fault=None, captures=0, guards=0, aliases=0, active={}, opened=[], closed=[], empty=[]
    )
    base_birth = {100: 10001, 101: 10002, 102: 10003, 103: 10004}
    inventory = {(100, t): (1, b"0::/TEST\n") for t in base_birth}
    file_layout = declarations()[1]
    task_layout = TaskLayout(file_layout.attach_btf_id + 3, 16, 20, 24)
    realclose, realstat, realfcntl = os.close, os.stat, m.fcntl.fcntl

    def add(fd):
        ordinal = len(state["opened"]) + 1
        state["active"][fd] = ordinal
        state["opened"].append((fd, ordinal))
        return fd

    def close(fd):
        state["closed"].append((fd, state["active"].pop(fd)))
        realclose(fd)
        if state["fault"] == "close" and len(state["closed"]) == 1:
            raise OSError("TEST secret")

    def duplicate(fd, command, minimum):
        assert fd == process.fd and command == m.fcntl.F_DUPFD_CLOEXEC and minimum == 3
        return add(realfcntl(fd, command, minimum))

    def inspect(self):
        assert self is process
        if state["fault"] == "process-after" and state["captures"] == 4:
            raise ValueError("TEST secret")
        return original

    def guards(*args):
        state["guards"] += 1
        assert args == (process, original, {t: v for (_, t), v in inventory.items()})
        if state["fault"] == "guard-after" and state["guards"] == 2:
            raise OSError("TEST secret")

    def layout(kind="task_file"):
        sha = "changed" if state["fault"] == "BTF-after" and state["captures"] == 4 else "TEST-BTF"
        return (file_layout if kind == "task_file" else task_layout), sha

    class Kernel:
        def __init__(self):
            self.programs = {}
            self.links = {}

        def load(self, code, layout):
            if state["fault"] == "load-file" and type(layout) is not TaskLayout:
                raise OSError("TEST secret")
            fd = add(os.open("/dev/null", os.O_RDONLY))
            self.programs[fd] = (len(self.programs) + 1, code)
            return fd

        def program(self, fd, code):
            identifier, expected = self.programs[fd]
            assert code == expected
            return identifier, "TEST-tag", 1, 0

        def link(self, program, pidfd):
            assert pidfd in state["active"]
            fd = add(os.open("/dev/null", os.O_RDONLY))
            self.links[fd] = program
            return fd

        def link_identity(self, fd, pid, p, *, target):
            assert p == 100 and self.programs[self.links[fd]][0] == pid
            return 100 + pid, pid

        def iterator(self, link):
            assert link in self.links
            return add(os.open("/dev/null", os.O_RDONLY))

    def table(pid, tids):
        assert pid == 100 and set(tids) == set(base_birth)
        state["aliases"] += 1
        if state["fault"] == "kcmp-error":
            raise PermissionError("TEST secret")
        result = {100: True, 101: True, 102: False, 103: False}
        if state["fault"] == "alias-after" and state["aliases"] == 2:
            result[101] = False
        return result

    def stream(fd, remaining, own):
        assert fd in state["active"] and own == os.getpid()
        state["captures"] += 1
        n = state["captures"]
        fault = state["fault"]
        is_task = n in {1, 4}
        if fault == "stream" and n == 3:
            return b"broken"
        sid = 2 if fault == "session-replay" and n == 3 else n
        output = []
        if is_task:
            births = dict(base_birth)
            if fault == "task-after-birth" and n == 4:
                births[101] += 1
            if fault == "task-after-exit" and n == 4:
                births.pop(103)
            if fault == "task-before-missing" and n == 1:
                births.pop(101)
            for tid, birth in births.items():
                output.append(
                    tasks.RECORD.pack(tasks.MAGIC, 1, sid, len(output), 100, tid, birth, *([0] * 5))
                )
            magic = tasks.MAGIC
        else:
            entries = [(100, 4, 10001), (102, 7, 10003)]
            if fault == "foreign-TID" and n == 2:
                entries.append((199, 8, 99999))
            if fault == "direct-shared" and n == 2:
                entries.append((101, 8, 10002))
            for tid, fd, birth in entries:
                if fault == "file-birth" and tid == 102:
                    birth += 1
                ino = 21 if fault == "protected-inode" and n == 3 else 20
                mode = stat.S_IFCHR | 0o600
                output.append(
                    files.RECORD.pack(
                        files.MAGIC,
                        1,
                        sid,
                        len(output),
                        100,
                        tid,
                        birth,
                        fd,
                        7,
                        ino,
                        mode,
                        195 << 20,
                    )
                )
            magic = files.MAGIC
        output.append(files.RECORD.pack(magic, 2, sid, max(0, len(output) - 1), *([0] * 8)))
        return b"".join(output)

    def empty(pid, tid, protected, *, remaining):
        assert (pid, tid, protected) == (100, 103, {195})
        state["empty"].append(tid)
        return [], 1 if state["fault"] == "not-empty" else 0

    def info(path, *args, **kwargs):
        if path in {"/proc/self/ns/pid", "/proc/1/ns/pid"}:
            return SimpleNamespace(st_dev=7, st_ino=8)
        return realstat(path, *args, **kwargs)

    monkeypatch.setattr(KernelProcessHandle, "inspect", inspect)
    for name, value in [
        ("_Kernel", Kernel),
        ("_kernel_layout", layout),
        ("_original_threads", guards),
        ("_tables", table),
        ("_stream", stream),
        ("device_descriptors", empty),
    ]:
        monkeypatch.setattr(m, name, value)
    monkeypatch.setattr(m.os, "stat", info)
    monkeypatch.setattr(m.os, "close", close)
    monkeypatch.setattr(m.os, "getuid", lambda: 0)
    monkeypatch.setattr(m.os, "getgid", lambda: 0)
    monkeypatch.setattr(m.fcntl, "fcntl", duplicate)
    yield SimpleNamespace(process=process, state=state, inventory=inventory)
    assert state["active"] == {} and Counter(state["opened"]) == Counter(state["closed"])
    realclose(process.fd)


def test_complete_shared_private_and_positive_empty_table_cuts(scenario):
    s = scenario
    result = m.process_descriptors(s.process, s.inventory, {195}, remaining=32)
    assert set(result) == {100, 101, 102, 103}
    assert result[100] == result[101] and result[100][0][0][0] == "4"
    assert result[102][0][0][0] == "7" and result[103] == ([], 0)
    assert s.state["captures"] == 4 and s.state["aliases"] == 2 and s.state["empty"] == [103]
    assert len(s.state["opened"]) == 9  # pidfd + 2 programs/links + 4 separate iterators.
    assert os.fstat(s.process.fd)


@pytest.mark.parametrize(
    "fault",
    [
        "load-file",
        "kcmp-error",
        "task-before-missing",
        "foreign-TID",
        "direct-shared",
        "file-birth",
        "protected-inode",
        "session-replay",
        "stream",
        "alias-after",
        "task-after-birth",
        "task-after-exit",
        "not-empty",
        "BTF-after",
        "process-after",
        "guard-after",
        "close",
    ],
)
def test_incomplete_or_changed_observation_never_retries_or_becomes_empty(scenario, fault):
    s = scenario
    s.state["fault"] = fault
    with pytest.raises(TaskFileObservationError, match="^RuntimeTaskFileObservationRejected$"):
        m.process_descriptors(s.process, s.inventory, {195}, remaining=32)
    assert s.state["active"] == {} and s.state["captures"] <= 4
    assert os.fstat(s.process.fd)


@pytest.mark.parametrize("machine,number", [("x86_64", 312), ("aarch64", 272)])
@pytest.mark.parametrize("value", [0, 1, 2, -1, 3, True])
def test_fixed_KCMP_FILES_no_foreign_FD_extraction_or_error_as_different(
    monkeypatch, machine, number, value
):
    class Call:
        restype = None

        def __call__(self, *args):
            assert [a.value for a in args] == [number, 100, 101, 2, 0, 0]
            return value

    monkeypatch.setattr(m.platform, "machine", lambda: machine)
    monkeypatch.setattr(m.ctypes, "CDLL", lambda *a, **kw: SimpleNamespace(syscall=Call()))
    if type(value) is not int or value not in {0, 1, 2}:
        with pytest.raises(TaskFileObservationError):
            m._tables(100, [100, 101])
    else:
        assert m._tables(100, [100, 101]) == {100: True, 101: value == 0}


@pytest.mark.parametrize(
    "change", [None, "duplicate", "unicode", "missing", "birth", "cgroup", "leader"]
)
def test_original_proc_thread_brackets_never_ignore_membership_or_birth_IO(monkeypatch, change):
    original = SimpleNamespace(pid=100, start_ticks=2 if change == "leader" else 1, cgroup="/TEST")
    process = SimpleNamespace(inspect=lambda: original)
    expected = {100: (1, b"0::/TEST\n"), 101: (2, b"0::/TEST\n")}
    names = ["100", "101"]
    calls = {}
    if change == "duplicate":
        names.append("100")
    if change == "unicode":
        names = ["１００", "101"]
    monkeypatch.setattr(m.os, "listdir", lambda _: names)

    def read(path):
        tid = int(path.split("/")[4])
        calls[path] = calls.get(path, 0) + 1
        if change == "missing" and tid == 101:
            raise FileNotFoundError("TEST secret")
        if path.endswith("cgroup"):
            return b"0::/changed\n" if change == "cgroup" and calls[path] > 1 else b"0::/TEST\n"
        birth = expected[tid][0] + int(change == "birth" and calls[path] > 1)
        return str(tid).encode() + b" (TEST) " + b" ".join([b"0"] * 19 + [str(birth).encode()])

    monkeypatch.setattr(m, "bounded_read", read)
    if change:
        with pytest.raises((TaskFileObservationError, FileNotFoundError)):
            m._original_threads(process, original, expected)
    else:
        m._original_threads(process, original, expected)
