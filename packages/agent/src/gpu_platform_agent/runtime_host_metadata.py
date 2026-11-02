"""One bounded global task/file/VMA metadata session, NEVER GPU authority.

No enumerate->pidfd reopen. Kernel-held task/file/mm references; complete
framing, table coverage and birth bookends. Kernel/queued/driver backing and
physical return still require their independent original authorities.
"""

import mmap
import os
import stat
import time
from collections import Counter
from contextlib import ExitStack
from dataclasses import dataclass

from gpu_platform_agent.oci_deadline import bounded_read
from gpu_platform_agent.runtime_gpu_mappings import device_descriptors
from gpu_platform_agent.runtime_host_metadata_programs import (
    TASK_MAGIC,
    TASK_RECORD,
    VMA_MAGIC,
    VMA_RECORD,
    task_coverage_program,
    vma_program,
)
from gpu_platform_agent.runtime_task_file_layout import TaskFileObservationError, check
from gpu_platform_agent.runtime_task_file_observation import (
    MAGIC,
    MAX_ROWS,
    RECORD,
    _instructions,
    _Kernel,
    _kernel_layout,
)

MAX_TASKS = 65536


def _rows(raw, record, magic, limit):
    check(type(raw) in {bytes, memoryview} and record.size <= len(raw) <= (limit + 1) * record.size)
    check(len(raw) % record.size == 0)
    session = None
    for i in range(len(raw) // record.size):
        # unpack_from does not leave an exported mmap view in a suspended
        # iter_unpack iterator when a decoder raises at a yielded record.
        row = record.unpack_from(raw, i * record.size)
        check(row[0] == magic and row[2] > 0)
        if session is None:
            session = row[2]
        check(row[2] == session)
        if row[1] == 2:
            check(i == len(raw) // record.size - 1 and not any(row[4:]))
            check(row[3] == max(0, i - 1))
            yield session, None
            return
        check(row[1] == 1 and row[3] == i and i < limit)
        yield session, row
    check(False)


@dataclass(frozen=True)
class Task:
    pid: int
    tid: int
    birth_ns: int
    files: bool
    shared_files: bool
    mm: bool
    shared_mm: bool


@dataclass(frozen=True)
class Metadata:
    fds: tuple
    vmas: tuple
    fd_count: int
    vma_count: int


def decode_tasks(raw):
    result, session, seen = {}, None, set()
    for observed_session, row in _rows(raw, TASK_RECORD, TASK_MAGIC, MAX_TASKS):
        session = observed_session
        if row is None:
            continue
        _, _, _, _, pid, tid, birth, files, shared, mm, shared_mm, reserved = row
        check(0 < pid < 2**31 and 0 < tid < 2**31 and tid not in seen)
        check(all(v in {0, 1} for v in (files, shared, mm, shared_mm)) and reserved == 0)
        seen.add(tid)
        result[pid, tid] = Task(
            pid, tid, birth, bool(files), bool(shared), bool(mm), bool(shared_mm)
        )
    check((1, 1) in result)
    for (pid, tid), task in result.items():
        leader = result.get((pid, pid))
        check(leader is not None)
        assert leader is not None
        if pid == tid:
            check(task.shared_files and task.shared_mm)
        for present, shared, leader_present in (
            (task.files, task.shared_files, leader.files),
            (task.mm, task.shared_mm, leader.mm),
        ):
            check(not shared or present == leader_present)
            check(shared or present or leader_present)
    return session, result


def decode_tables(raw, tasks, protected, *, vma=False):
    record, magic = (VMA_RECORD, VMA_MAGIC) if vma else (RECORD, MAGIC)
    counts: Counter[tuple[int, int]] = Counter()
    relevant: dict = {}
    seen: set = set()
    previous: dict = {}
    totals: dict = {}
    session = None
    for observed_session, row in _rows(raw, record, magic, MAX_ROWS):
        session = observed_session
        if row is None:
            continue
        pid, tid, birth = row[4:7]
        task = tasks.get((pid, tid))
        check(task is not None and task.birth_ns == birth)
        assert task is not None
        check(task.mm if vma else task.files)
        if vma:
            start, end, dev, ino, mode, rdev, total = row[7:]
            check(0 <= start < end < 2**64 and 0 < total <= MAX_ROWS)
            check((pid, tid) not in totals or totals[pid, tid] == total)
            check(start >= previous.get((pid, tid), 0))
            previous[pid, tid], totals[pid, tid] = end, total
            name = start, end
        else:
            name, dev, ino, mode, rdev = row[7:]
            check(name < 2**31)
        check(dev < 2**32 and rdev < 2**32 and mode < 2**16)
        identity = pid, tid, name
        check(identity not in seen)
        seen.add(identity)
        counts[pid, tid] += 1
        if stat.S_ISCHR(mode) and rdev >> 20 in protected:
            relevant.setdefault((pid, tid), {})[name] = (
                os.makedev(dev >> 20, dev & 0xFFFFF),
                ino,
                mode,
                os.makedev(rdev >> 20, rdev & 0xFFFFF),
            )
    if vma:
        check(dict(counts) == totals)  # Detect early termination/lock failure.
    return session, counts, relevant


def _stamp():
    check(os.getuid() == os.getgid() == 0)
    own, init = os.stat("/proc/self/ns/pid"), os.stat("/proc/1/ns/pid")
    check((own.st_dev, own.st_ino) == (init.st_dev, init.st_ino))
    return os.getpid(), bounded_read("/proc/sys/kernel/random/boot_id"), own.st_dev, own.st_ino


class HostMetadataObservation:
    def __init__(self, protected):
        self.stack, self.closed, self.collected, self.finished = ExitStack(), False, False, False
        try:
            check(type(protected) is set and protected)
            check(all(type(v) is int and 0 < v < 2**32 for v in protected))
            self.protected, self.scope = frozenset(protected), _stamp()
            self.kernel, self.targets, hashes = _Kernel(), {}, set()
            for kind, target, compile_program in (
                ("task_cover", "task", task_coverage_program),
                ("task_file", "task_file", _instructions),
                ("task_vma", "task_vma", vma_program),
            ):
                layout, digest = _kernel_layout(kind)
                hashes.add(digest)
                code = compile_program(layout)
                program = self._held(self.kernel.load(code, layout))
                pin = self.kernel.program(program, code)
                link = self._held(self.kernel.link_all(program))
                link_pin = self.kernel.link_identity(link, pin[0], 0, target=target)
                self.targets[kind] = target, layout, digest, code, program, pin, link, link_pin
            check(len(hashes) == 1)
            self.pin = dict(self.targets)
            # Allocate BEFORE task/VMA cuts. One reusable anonymous readv buffer;
            # no bytearray growth or result decoding while reading self VMAs.
            self.buffer = mmap.mmap(-1, (MAX_ROWS + 1) * VMA_RECORD.size)
            self.stack.callback(self.buffer.close)
            # Prefault our CPU readv destination BEFORE walking our own mm.
            # No userspace buffer growth/page fault under an iterator mm lock.
            for offset in range(0, len(self.buffer), mmap.PAGESIZE):
                self.buffer[offset] = 0
            self.sessions = set()
            self.current()
        except BaseException:
            self.close()
            raise

    def _held(self, fd):
        check(type(fd) is int and fd >= 0)
        self.stack.callback(os.close, fd)
        os.set_inheritable(fd, False)
        return fd

    def current(self):
        check(type(self) is HostMetadataObservation and not self.closed)
        check(_stamp() == self.scope and self.targets == self.pin)
        for _kind, (
            target,
            _layout,
            _sha,
            code,
            program,
            pin,
            link,
            link_pin,
        ) in self.targets.items():
            check(self.kernel.program(program, code) == pin)
            check(self.kernel.link_identity(link, pin[0], 0, target=target) == link_pin)

    def _capture(self, kind):
        self.current()
        link = self.targets[kind][6]
        record, limit = (
            (TASK_RECORD, MAX_TASKS)
            if kind == "task_cover"
            else (VMA_RECORD if kind == "task_vma" else RECORD, MAX_ROWS)
        )
        maximum, used, deadline = (limit + 1) * record.size, 0, time.monotonic() + 45
        fd = self.kernel.iterator(link)
        try:
            os.set_inheritable(fd, False)
            with memoryview(self.buffer) as whole:
                while True:
                    check(_stamp() == self.scope and time.monotonic() < deadline)
                    if used == maximum:
                        check(os.read(fd, 1) == b"")
                        break
                    with whole[used : min(used + 65536, maximum)] as part:
                        count = os.readv(fd, [part])
                    if count == 0:
                        break
                    used += count
                with whole[:used].toreadonly() as raw:
                    result = (
                        decode_tasks(raw)
                        if kind == "task_cover"
                        else decode_tables(raw, self.tasks, self.protected, vma=kind == "task_vma")
                    )
            check(result[0] not in self.sessions)
            self.sessions.add(result[0])
            self.current()
            return result
        finally:
            os.close(fd)

    def collect(self):
        try:
            check(not self.collected)
            self.collected = True
            _, self.tasks = self._capture("task_cover")
            files_a, vmas_a = self._capture("task_file"), self._capture("task_vma")
            files_b, vmas_b = self._capture("task_file"), self._capture("task_vma")
            check(files_a[2] == files_b[2] and vmas_a[2] == vmas_b[2])
            result, checked_empty, fds, vmas = {}, set(), 0, 0
            for key, task in self.tasks.items():
                leader = task.pid, task.pid
                file_source = leader if task.shared_files else key
                # Positive pointer equality permits aliases, never guessed
                # iterator duplicate-skipping behavior for private mm.
                vma_source = leader if task.shared_mm else key
                fd_count = max(files_a[1][file_source], files_b[1][file_source])
                vma_count = max(vmas_a[1][vma_source], vmas_b[1][vma_source])
                check(task.files or fd_count == 0)
                check((task.mm and vma_count > 0) or (not task.mm and vma_count == 0))
                if task.files and fd_count == 0 and file_source not in checked_empty:
                    empty, count = device_descriptors(
                        file_source[0], file_source[1], set(self.protected), remaining=MAX_ROWS
                    )
                    check(empty == [] and count == 0)
                    checked_empty.add(file_source)
                fd_rows = files_a[2].get(file_source, {})
                vma_rows = vmas_a[2].get(vma_source, {})
                if task.shared_files and key in files_a[1]:
                    check(files_a[2].get(key, {}) == fd_rows)
                if task.shared_mm and key in vmas_a[1]:
                    check(vmas_a[2].get(key, {}) == vma_rows)
                fds, vmas = fds + fd_count, vmas + vma_count
                check(fds <= MAX_ROWS and vmas <= MAX_ROWS)

                def legacy(rows):
                    return tuple(
                        (name, dev, ino, os.major(rdev), os.minor(rdev))
                        for name, (dev, ino, _mode, rdev) in rows.items()
                    )

                result[key] = Metadata(legacy(fd_rows), legacy(vma_rows), fd_count, vma_count)
            self.counts = len(self.tasks), fds, vmas
            return result
        except Exception:
            raise TaskFileObservationError() from None

    def finish(self):
        try:
            check(self.collected and not self.finished)
            _, after = self._capture("task_cover")
            check(after == self.tasks)
            for kind, (_target, layout, sha, *_rest) in self.targets.items():
                check(_kernel_layout(kind) == (layout, sha))
            self.current()
            self.finished = True
        except Exception:
            raise TaskFileObservationError() from None

    def close(self):
        if not self.closed:
            self.closed = True
            self.stack.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
