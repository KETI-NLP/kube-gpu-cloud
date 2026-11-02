"""Metadata pidfds have no executable/role/device allowance semantics."""

import os
import subprocess
import sys
from dataclasses import replace
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_host_task_handle as m
from gpu_platform_agent import runtime_task_file_census as tables
from gpu_platform_agent.oci_deadline import bounded_read, host_start_ticks
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_task_file_layout import TaskFileObservationError


@pytest.fixture
def ports(monkeypatch):
    state = dict(fault=None, opened=[], closed=[], zombie=False)
    realopen, realclose = os.open, os.close
    monkeypatch.setattr(m.os, "getuid", lambda: 0)
    monkeypatch.setattr(m.os, "getgid", lambda: 0)

    def open_pid(pid, flags):
        assert (pid, flags) == (100, 0)
        fd = realopen("/dev/null", os.O_RDONLY | os.O_CLOEXEC)
        state["opened"].append(fd)
        return fd

    def close(fd):
        state["closed"].append(fd)
        realclose(fd)

    def read(path):
        fault = state["fault"]
        if path == "/proc/sys/kernel/random/boot_id":
            return b"changed" if fault == "boot" else b"TEST-boot\n"
        if path.startswith("/proc/self/fdinfo/"):
            return b"Pid:\t101\n" if fault == "PID" else b"Pid:\t100\n"
        if path.endswith("/cgroup"):
            return b"0::/changed\n" if fault == "cgroup" else b"0::/TEST\n"
        assert path == "/proc/100/task/100/stat"
        birth = b"2" if fault == "birth" else b"1"
        return b"100 (TEST) " + b" ".join(
            [b"Z" if state["zombie"] else b"S"] + [b"0"] * 18 + [birth]
        )

    class Poll:
        def register(self, fd, event):
            assert fd in state["opened"] and event == m.select.POLLIN
            self.fd = fd

        def poll(self, timeout):
            assert timeout == 0
            if state["zombie"]:
                return [
                    (
                        self.fd,
                        m.select.POLLIN | (m.select.POLLHUP if state["fault"] == "reaped" else 0),
                    )
                ]
            return [1] if state["fault"] == "exit" else []

    def info(path):
        assert path in {"/proc/self/ns/pid", "/proc/1/ns/pid"}
        return SimpleNamespace(st_dev=7, st_ino=9 if state["fault"] == "namespace" else 8)

    monkeypatch.setattr(m.os, "pidfd_open", open_pid)
    monkeypatch.setattr(m.os, "close", close)
    monkeypatch.setattr(m.os, "stat", info)
    monkeypatch.setattr(m, "bounded_read", read)
    monkeypatch.setattr(m.select, "poll", Poll)
    yield state
    assert state["closed"] == state["opened"]


def test_original_snapshot_pidfd_is_not_an_authority_process_handle(ports):
    with m.HostTaskHandle(100, (1, b"0::/TEST\n")) as held:
        assert held.inspect() == m.HostTaskIdentity(100, 1, "/TEST")
        assert not isinstance(held, KernelProcessHandle)
        assert not hasattr(held.original, "executable_sha256")
        assert not os.get_inheritable(held.fd)
    held.close()
    with pytest.raises(TaskFileObservationError):
        held.inspect()


@pytest.mark.parametrize(
    "fault",
    ["boot", "PID", "cgroup", "birth", "exit", "namespace", "owner", "pin", "inheritable", "fd"],
)
def test_current_drift_closes_only_original_own_pidfd(ports, fault):
    with m.HostTaskHandle(100, (1, b"0::/TEST\n")) as held:
        ports["fault"] = fault
        if fault == "owner":
            held.owner += 1
        elif fault == "pin":
            held.original = replace(held.original, start_ticks=2)
        elif fault == "inheritable":
            os.set_inheritable(held.fd, True)
        elif fault == "fd":
            held.fd_identity = (0, 0, 0)
        with pytest.raises(TaskFileObservationError):
            held.inspect()


@pytest.mark.parametrize("fault", ["PID", "cgroup", "birth", "exit"])
def test_constructor_failure_never_leaks_or_reopens_pidfd(ports, fault):
    ports["fault"] = fault
    with pytest.raises(TaskFileObservationError):
        m.HostTaskHandle(100, (1, b"0::/TEST\n"))
    assert len(ports["opened"]) == len(ports["closed"]) == 1


@pytest.mark.parametrize("reaped", [False, True])
def test_original_zombie_metadata_is_not_live_authority_or_reaped_absence(ports, reaped):
    ports["zombie"] = True
    with m.HostTaskHandle(100, (1, b"0::/TEST\n")) as held:
        assert held.inspect().zombie and not isinstance(held, KernelProcessHandle)
        if reaped:
            ports["fault"] = "reaped"
            with pytest.raises(TaskFileObservationError):
                held.inspect()


def test_live_process_cannot_be_silently_rebound_as_zombie_metadata(ports):
    with m.HostTaskHandle(100, (1, b"0::/TEST\n")) as held:
        ports["zombie"] = True
        with pytest.raises(TaskFileObservationError):
            held.inspect()


@pytest.mark.parametrize(
    "pid,expected",
    [
        (True, (1, b"0::/TEST\n")),
        (0, (1, b"0::/TEST\n")),
        (100, (True, b"0::/TEST\n")),
        (100, (1, b"0::/TEST\nmore\n")),
        (100, (1, b"0::/TEST\x00\n")),
        (100, [1, b"0::/TEST\n"]),
    ],
)
def test_malformed_original_snapshot_has_no_pidfd_effect(ports, pid, expected):
    with pytest.raises(TaskFileObservationError):
        m.HostTaskHandle(pid, expected)
    assert ports["opened"] == []


@pytest.mark.parametrize("failure", [False, True])
def test_host_table_reader_owns_metadata_handle_and_closes_on_rejection(
    ports, monkeypatch, failure
):
    seen = []

    def capture(handle, inventory, protected, *, remaining):
        assert type(handle) is m.HostTaskHandle and handle.inspect().pid == 100
        assert inventory == {(100, 100): (1, b"0::/TEST\n")}
        assert protected == {195} and remaining == 32
        seen.append(handle.fd)
        if failure:
            raise OSError("TEST secret")
        return {100: ([], 7)}

    monkeypatch.setattr(tables, "process_descriptors", capture)
    if failure:
        with pytest.raises(TaskFileObservationError, match="^RuntimeTaskFileObservationRejected$"):
            tables.host_process_descriptors(
                100, {(100, 100): (1, b"0::/TEST\n")}, {195}, remaining=32
            )
    else:
        assert tables.host_process_descriptors(
            100, {(100, 100): (1, b"0::/TEST\n")}, {195}, remaining=32
        ) == {100: ([], 7)}
    assert seen == ports["opened"] == ports["closed"]


def test_actual_own_CPU_pidfd_exit_is_not_a_reopen_or_release(monkeypatch):
    # Explicit TEST root/PID-namespace ports only. The real owned CPU child,
    # pidfd, birth/cgroup, fdinfo and exit poll remain unprivileged OS reads.
    monkeypatch.setattr(m.os, "getuid", lambda: 0)
    monkeypatch.setattr(m.os, "getgid", lambda: 0)
    original_stat = os.stat
    own_namespace = original_stat("/proc/self/ns/pid")

    def namespace(path, *args, **kwargs):
        if path == "/proc/1/ns/pid":
            return own_namespace
        return original_stat(path, *args, **kwargs)

    monkeypatch.setattr(m.os, "stat", namespace)
    child = subprocess.Popen(
        [sys.executable, "-I", "-c", "import sys;sys.stdin.buffer.read(1)"], stdin=subprocess.PIPE
    )
    try:
        base = f"/proc/{child.pid}/task/{child.pid}"
        birth = host_start_ticks(bounded_read(base + "/stat"), child.pid)
        group = bounded_read(base + "/cgroup")
        with m.HostTaskHandle(child.pid, (birth, group)) as held:
            assert held.inspect().pid == child.pid
            child.stdin.close()
            assert child.wait(timeout=10) == 0
            with pytest.raises(TaskFileObservationError):
                held.inspect()
        with pytest.raises(TaskFileObservationError):
            held.inspect()
    finally:
        if child.poll() is None:
            child.stdin.close()
            child.wait(timeout=10)
