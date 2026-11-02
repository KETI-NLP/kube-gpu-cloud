"""Real original CPU pidfds, explicit BPF/Root TEST ports; never GPU authority."""

import os
import select
import stat
import subprocess
import sys
from collections import Counter
from dataclasses import replace

import pytest
from gpu_platform_agent import runtime_host_metadata as m
from gpu_platform_agent import runtime_host_metadata_programs as code
from gpu_platform_agent.runtime_task_file_layout import TaskCoverageLayout, TaskVMALayout
from gpu_platform_agent.runtime_task_file_layout import TaskFileObservationError as Rejected
from test_runtime_host_metadata import end, fd, vma
from test_runtime_host_metadata import session as session


@pytest.fixture
def cpu_child():
    child = subprocess.Popen(
        [
            sys.executable,
            "-I",
            "-B",
            "-u",
            "-c",
            "import sys;print('ready',flush=True);sys.stdin.readline()",
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        assert select.select([child.stdout], [], [], 10)[0]
        assert child.stdout.readline() == b"ready\n"
        yield child
    finally:
        if child.poll() is None:
            child.stdin.write(b"close\n")
            child.stdin.flush()
        assert child.wait(timeout=10) == 0
        for pipe in (child.stdin, child.stdout, child.stderr):
            pipe.close()


def known(*tasks):
    init = m.Task(1, 1, 10, False, True, False, True)
    return {(t.pid, t.tid): t for t in (init, *tasks)}


def task_wire(tasks, sid):
    return b"".join(
        code.TASK_RECORD.pack(
            code.TASK_MAGIC,
            1,
            sid,
            i,
            t.pid,
            t.tid,
            t.birth_ns,
            int(t.files),
            int(t.shared_files),
            int(t.mm),
            int(t.shared_mm),
            0,
        )
        for i, t in enumerate(tasks)
    ) + end(sid=sid, count=len(tasks))


def ports(child, session, monkeypatch, *, fault=None, gpu=False):
    """No replacement of product capture/join/target/merge logic."""
    user = m.Task(child.pid, child.pid, 20, True, True, True, True)
    kernel = session["kernel"]
    original = kernel.iterator
    state = dict(target_captures=0, pidfd_calls=0, links=0)
    realpidfd = m.os.pidfd_open

    def pidfd(pid, flags):
        assert pid == child.pid and flags == 0
        state["pidfd_calls"] += 1
        if fault == "pidfd-denied":
            raise PermissionError("TEST private")
        result = realpidfd(pid, flags)
        if fault == "exited":
            child.stdin.write(b"close\n")
            child.stdin.flush()
            assert child.wait(timeout=10) == 0
        return result

    monkeypatch.setattr(m.os, "pidfd_open", pidfd)
    real_link = kernel.link

    def link(program, pidfd):
        state["links"] += 1
        if fault == "link" and state["links"] == 2:
            raise OSError("TEST private")
        return real_link(program, pidfd)

    monkeypatch.setattr(kernel, "link", link)
    realread = m.bounded_read

    def read(path):
        # The shared BPF port accounts its explicit os.close calls. Read the
        # real CPU pidfd info through a separately owned file object so its
        # internal descriptor is not mistaken for a synthetic BPF descriptor.
        if path.startswith("/proc/self/fdinfo/"):
            with open(path, "rb") as stream:
                raw = stream.read(65536)
        else:
            raw = realread(path)
        if fault == "fdinfo" and state["pidfd_calls"] and "/proc/self/fdinfo/" in path:
            return b"Pid:\t999999999\n"
        return raw

    monkeypatch.setattr(m, "bounded_read", read)

    def iterator(link):
        descriptor = original(link)
        _, _, n = kernel.streams[descriptor]
        target = kernel.link_pids[link] != 0
        layout = kernel.programs[kernel.links[link]][2]
        task_kind = type(layout) is TaskCoverageLayout
        vma_kind = type(layout) is TaskVMALayout
        current = user
        if target:
            state["target_captures"] += 1
            if fault == "birth" and state["target_captures"] == 1:
                current = replace(user, birth_ns=21)
            if fault == "closing-birth" and state["target_captures"] == 4:
                current = replace(user, birth_ns=21)
        if task_kind:
            rows = (
                [current]
                if target
                else list(known().values())
                if n == 1
                else list(known(user).values())
            )
            wire = task_wire(rows, n)
        elif vma_kind:
            include = target or n > 8
            wire = (
                vma(
                    current.pid,
                    current.tid,
                    current.birth_ns,
                    sid=n,
                    anonymous=not gpu,
                    total=2 if fault == "partial-VMA" and target else 1,
                )
                if include
                else b""
            ) + end(code.VMA_RECORD, code.VMA_MAGIC, sid=n, count=int(include))
        else:
            include = target or n > 8 or fault in {"earlier-nonprotected-FD", "earlier-protected"}
            pid = current.pid + 1 if fault == "foreign-row" and target else current.pid
            wire = (
                fd(
                    pid,
                    current.tid,
                    current.birth_ns,
                    sid=n,
                    mode=(
                        stat.S_IFCHR
                        if gpu or fault == "earlier-protected" and not target
                        else stat.S_IFREG
                    )
                    | 0o600,
                )
                if include
                else b""
            ) + end(m.RECORD, m.MAGIC, sid=n, count=int(include))
        kernel.streams[descriptor] = [wire, 0, n]
        return descriptor

    monkeypatch.setattr(kernel, "iterator", iterator)
    return user, state


@pytest.mark.parametrize("gpu", [False, True])
def test_closing_only_process_gets_original_pidfd_and_exact_full_birth_tables(
    cpu_child, session, monkeypatch, gpu
):
    user, state = ports(cpu_child, session, monkeypatch, gpu=gpu)
    with m.HostMetadataObservation({195}) as observation:
        result = observation.collect()
        assert result[user.pid, user.tid].fd_count == result[user.pid, user.tid].vma_count == 1
        assert bool(result[user.pid, user.tid].fds) == gpu
        assert state == dict(target_captures=4, pidfd_calls=1, links=3)
        assert session["captures"] == 8 and observation.late_process_count == 1
        observation.finish()
        assert (
            observation.finished and len(observation.sessions) == 12 and session["captures"] == 12
        )
        assert observation.cut_expires is None and cpu_child.poll() is None


@pytest.mark.parametrize(
    "fault",
    [
        "pidfd-denied",
        "exited",
        "fdinfo",
        "link",
        "birth",
        "closing-birth",
        "partial-VMA",
        "foreign-row",
    ],
)
def test_late_original_handoff_failures_are_terminal_no_reopen_or_leaks(
    cpu_child, session, monkeypatch, fault
):
    _, state = ports(cpu_child, session, monkeypatch, fault=fault)
    with pytest.raises((Rejected, OSError)):
        with m.HostMetadataObservation({195}) as observation:
            observation.collect()
    assert state["pidfd_calls"] == 1 and state["target_captures"] <= 4
    assert session["captures"] <= 8
    assert all(v.closed for v in session["buffers"]) and not session["active"]


def test_mm_gap_in_existing_or_private_task_is_not_a_late_cohort_fallback():
    task = m.Task(100, 100, 20, True, True, True, True)
    empty = (3, Counter(), {}, {})
    assert m.late_processes(known(task), known(task), empty) == []
    assert m.late_processes(known(), known(task), empty) == [100]
    assert m.late_processes(known(), known(replace(task, mm=False)), empty) == []
    thread = replace(task, tid=101, birth_ns=21, shared_mm=False)
    assert m.late_processes(known(task), known(task, thread), empty) == []


def test_late_cohort_limit_rejects_before_any_pidfd_open(monkeypatch):
    after = known(*(m.Task(pid, pid, 20, True, True, True, True) for pid in range(100, 117)))
    monkeypatch.setattr(m.os, "pidfd_open", lambda *_: pytest.fail("No arbitrary PID handoff"))
    with pytest.raises(Rejected):
        m.late_processes(known(), after, (3, Counter(), {}, {}))


@pytest.mark.parametrize("damage", ["birth", "lost-protected", "changed-protected"])
def test_late_table_merge_never_erases_previously_observed_protected_fact(damage):
    row = (1, 2, stat.S_IFCHR | 0o600, os.makedev(195, 255))
    before = (2, Counter({(100, 100): 1}), {(100, 100): {7: row}}, {(100, 100): 20})
    fresh = (3, Counter({(100, 100): 1}), {(100, 100): {7: row}}, {(100, 100): 20})
    births = {(100, 100): 20}
    if damage == "birth":
        births[100, 100] = 21
    elif damage == "lost-protected":
        fresh[2].clear()
    else:
        fresh[2][100, 100][7] = (1, 3, row[2], row[3])
    with pytest.raises(Rejected):
        m.merge_tables(before, fresh, births)


def test_original_target_task_decoder_never_accepts_another_group_or_missing_leader():
    task = m.Task(100, 100, 20, True, True, True, True)
    assert m.decode_tasks(task_wire([task], 1), original_pid=100)[1] == {(100, 100): task}
    with pytest.raises(Rejected):
        m.decode_tasks(task_wire([task], 1), original_pid=101)
    with pytest.raises(Rejected):
        m.decode_tasks(task_wire([replace(task, tid=101)], 1), original_pid=100)


def test_late_target_cannot_erase_global_protected_file(cpu_child, session, monkeypatch):
    ports(cpu_child, session, monkeypatch, fault="earlier-protected")
    with pytest.raises(Rejected):
        with m.HostMetadataObservation({195}) as observation:
            observation.collect()


def test_global_and_targeted_rows_share_one_total_bound(cpu_child, session, monkeypatch):
    ports(cpu_child, session, monkeypatch, fault="earlier-nonprotected-FD")
    monkeypatch.setattr(m, "MAX_ROWS", 1)
    with pytest.raises(Rejected):
        with m.HostMetadataObservation({195}) as observation:
            observation.collect()


def test_late_cohort_does_not_restart_the_complete_cut_deadline(cpu_child, session, monkeypatch):
    _, state = ports(cpu_child, session, monkeypatch)
    original = m.time.monotonic
    monkeypatch.setattr(
        m.time, "monotonic", lambda: original() + (46 if state["target_captures"] else 0)
    )
    with pytest.raises(Rejected):
        with m.HostMetadataObservation({195}) as observation:
            observation.collect()
    assert state["target_captures"] == 1 and state["pidfd_calls"] == 1
