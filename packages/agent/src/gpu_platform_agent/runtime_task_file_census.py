"""Complete bounded per-process metadata cuts, not a physical-return provider.

Task iterator birth cuts cover FD-less/shared threads; task_file holds original
file refs. KCMP_FILES is only a bracketed table-sharing observation, never
standalone authority or a linearizable lifetime claim. Missing direct tables
must additionally have two positively observed empty proc FD cuts. No retry,
process stop, GPU FD duplication, discovery of trusted processes or new ledger.
"""

import ctypes
import fcntl
import os
import platform
import re
import stat
import time
from contextlib import ExitStack

from gpu_platform_agent.oci_deadline import bounded_read, host_start_ticks
from gpu_platform_agent.runtime_gpu_mappings import device_descriptors
from gpu_platform_agent.runtime_task_file_layout import TaskFileObservationError, check
from gpu_platform_agent.runtime_task_file_observation import (
    MAX_ROWS,
    RECORD,
    TaskFileRow,
    _instructions,
    _Kernel,
    _kernel_layout,
    decode_file_observation,
)
from gpu_platform_agent.runtime_task_observation import MAX_TASKS, decode_tasks, task_instructions


def _tables(pid, tids):
    machine = platform.machine()
    check(machine in {"x86_64", "aarch64"})
    libc = ctypes.CDLL(None, use_errno=True)
    libc.syscall.restype = ctypes.c_long
    result = {}
    for tid in tids:
        if tid == pid:
            result[tid] = True
            continue
        value = libc.syscall(
            ctypes.c_long(312 if machine == "x86_64" else 272),
            ctypes.c_int(pid),
            ctypes.c_int(tid),
            ctypes.c_int(2),
            ctypes.c_ulong(0),
            ctypes.c_ulong(0),
        )  # KCMP_FILES, no FD extraction.
        check(type(value) is int and value in {0, 1, 2})
        result[tid] = value == 0
    return result


def _original_threads(process, original, expected):
    check(process.inspect() == original)
    pid = original.pid
    current = {}
    names = os.listdir(f"/proc/{pid}/task")
    check(0 < len(names) <= MAX_TASKS and len(names) == len(set(names)))
    for name in names:
        check(re.fullmatch(r"[1-9][0-9]{0,9}", name) and int(name) < 2**31)
        tid = int(name)
        base = f"/proc/{pid}/task/{tid}"
        before = bounded_read(base + "/stat")
        group = bounded_read(base + "/cgroup")
        check(group.startswith(b"0::/") and group.endswith(b"\n") and group.count(b"\n") == 1)
        birth = host_start_ticks(before, tid)
        check(host_start_ticks(bounded_read(base + "/stat"), tid) == birth)
        check(bounded_read(base + "/cgroup") == group)
        current[tid] = birth, group
        check(len(current) <= MAX_TASKS)
    check(current == expected and pid in current)
    check(current[pid] == (original.start_ticks, ("0::" + original.cgroup + "\n").encode()))
    check(process.inspect() == original)


def _stream(fd, remaining, own):
    raw, deadline = bytearray(), time.monotonic() + 45
    while True:
        check(os.getpid() == own and time.monotonic() < deadline)
        part = os.read(fd, 65536)
        if not part:
            return bytes(raw)
        raw.extend(part)
        check(len(raw) <= (remaining + 1) * RECORD.size)


def process_descriptors(process, inventory, protected, *, remaining):
    """Original held process only, four new streams within one owned session.

    Returns per-TID protected metadata/counts compatible with the existing
    admission scan. It does not allow the FDs, attest whole host/queued refs,
    replace VMA/strict end checks, or accept a saved observation on restart.
    """
    try:
        return _process_descriptors(process, inventory, protected, remaining=remaining)
    except Exception:
        raise TaskFileObservationError() from None


def _process_descriptors(process, inventory, protected, *, remaining):
    from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
    from gpu_platform_agent.runtime_gpu_infrastructure import InfrastructureKernelProcessHandle
    from gpu_platform_agent.runtime_host_task_handle import HostTaskHandle

    check(type(process) in {KernelProcessHandle, InfrastructureKernelProcessHandle, HostTaskHandle})
    check(os.getuid() == os.getgid() == 0)
    check(type(remaining) is int and 0 <= remaining <= MAX_ROWS)
    check(type(inventory) is dict and 0 < len(inventory) <= MAX_TASKS)
    check(type(protected) is set and protected)
    check(all(type(v) is int and 0 < v < 2**32 for v in protected))
    original, own = process.inspect(), os.getpid()
    expected = {tid: value for (pid, tid), value in inventory.items() if pid == original.pid}
    check(expected and original.pid in expected)
    _original_threads(process, original, expected)
    ns, init = os.stat("/proc/self/ns/pid"), os.stat("/proc/1/ns/pid")
    check((ns.st_dev, ns.st_ino) == (init.st_dev, init.st_ino))
    file_layout, file_sha = _kernel_layout()
    task_layout, task_sha = _kernel_layout("task")
    check(file_sha == task_sha)
    kernel = _Kernel()
    with ExitStack() as stack:

        def held(fd):
            check(type(fd) is int and fd >= 0)
            stack.callback(os.close, fd)
            os.set_inheritable(fd, False)
            return fd

        pidfd = held(fcntl.fcntl(process.fd, fcntl.F_DUPFD_CLOEXEC, 3))
        targets = {}
        for target, layout, code in (
            ("task", task_layout, task_instructions(task_layout)),
            ("task_file", file_layout, _instructions(file_layout)),
        ):
            check(process.inspect() == original and os.getpid() == own)
            program = held(kernel.load(code, layout))
            pin = kernel.program(program, code)
            link = held(kernel.link(program, pidfd))
            link_pin = kernel.link_identity(link, pin[0], original.pid, target=target)
            targets[target] = program, code, pin, link, link_pin

        sessions = set()

        def capture(target):
            program, code, pin, link, link_pin = targets[target]
            check(process.inspect() == original and os.getpid() == own)
            check(kernel.program(program, code) == pin)
            check(kernel.link_identity(link, pin[0], original.pid, target=target) == link_pin)
            # Each iterator is closed immediately, even on a read/decode error.
            with ExitStack() as one:
                fd = kernel.iterator(link)
                one.callback(os.close, fd)
                os.set_inheritable(fd, False)
                raw = _stream(fd, MAX_TASKS if target == "task" else remaining, own)
            value = (
                decode_tasks(raw, original.pid)
                if target == "task"
                else decode_file_observation(raw, original.pid, remaining=remaining)
            )
            check(value.session_id not in sessions)
            sessions.add(value.session_id)
            check(process.inspect() == original and os.getpid() == own)
            return value

        first = capture("task")
        births = {r.tid: r.birth_ns for r in first.rows}
        check(set(births) == set(expected))
        aliases = _tables(original.pid, expected)
        before, after = capture("task_file"), capture("task_file")
        grouped = []
        for value in (before, after):
            direct: dict[int, list[TaskFileRow]] = {}
            for row in value.rows:
                check(row.tid in births and row.birth_ns == births[row.tid])
                check(row.tid == original.pid or not aliases[row.tid])
                direct.setdefault(row.tid, []).append(row)
            grouped.append(direct)
        result = {}
        for tid in expected:
            table = original.pid if aliases[tid] else tid
            left, right = (g.get(table, []) for g in grouped)
            count = max(len(left), len(right))
            if not count:
                # Positive complete EMPTY reads of this exact task, not absence
                # of a callback or a fallback after a failed kernel observation.
                empty, count = device_descriptors(original.pid, tid, protected, remaining=remaining)
                check(empty == [] and count == 0)

            def relevant(rows):
                return {
                    r.fd: (r.device, r.inode, r.mode, r.rdev)
                    for r in rows
                    if stat.S_ISCHR(r.mode) and os.major(r.rdev) in protected
                }

            left_rows, right_rows = relevant(left), relevant(right)
            check(left_rows == right_rows)
            result[tid] = (
                [
                    (str(fd), dev, ino, os.major(rdev), os.minor(rdev))
                    for fd, (dev, ino, _mode, rdev) in sorted(left_rows.items())
                ],
                count,
            )
        check(_tables(original.pid, expected) == aliases)
        last = capture("task")
        check({r.tid: r.birth_ns for r in last.rows} == births)
        _original_threads(process, original, expected)
        for target, (program, code, pin, link, link_pin) in targets.items():
            check(kernel.program(program, code) == pin)
            check(kernel.link_identity(link, pin[0], original.pid, target=target) == link_pin)
        check(_kernel_layout() == (file_layout, file_sha))
        check(process.inspect() == original and os.getpid() == own)
        return result


def host_process_descriptors(pid, inventory, protected, *, remaining):
    """Census observation only; this does NOT add a trusted infrastructure role."""
    from gpu_platform_agent.runtime_host_task_handle import HostTaskHandle

    try:
        check(type(inventory) is dict and (pid, pid) in inventory)
        with HostTaskHandle(pid, inventory[pid, pid]) as process:
            return process_descriptors(process, inventory, protected, remaining=remaining)
    except Exception:
        raise TaskFileObservationError() from None
