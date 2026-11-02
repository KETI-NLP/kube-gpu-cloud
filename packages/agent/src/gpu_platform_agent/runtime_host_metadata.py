"""One bounded global task/file/VMA metadata session, NEVER GPU authority.

No unverified PID adoption. Late original cohorts require held pidfd AND exact
kernel ns-birth handoff. Kernel-held task/file/mm references; complete
framing, independently complete cuts and protected birth bookends. Unrelated
tasks need not remain alive across permission I/O. Kernel/queued/driver backing and
physical return still require their independent original authorities.
"""

import mmap
import os
import select
import stat
import time
from collections import Counter
from contextlib import ExitStack, contextmanager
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
MAX_LATE_PROCESSES = 16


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
    fd_table_observed: bool = True
    vma_table_observed: bool = True


@dataclass(frozen=True)
class _ProcessTarget:
    original: Task
    fd: int
    identity: tuple
    links: tuple


def decode_tasks(raw, *, original_pid=None):
    check(original_pid is None or type(original_pid) is int and 0 < original_pid < 2**31)
    result, session, seen = {}, None, set()
    for observed_session, row in _rows(raw, TASK_RECORD, TASK_MAGIC, MAX_TASKS):
        session = observed_session
        if row is None:
            continue
        _, _, _, _, pid, tid, birth, files, shared, mm, shared_mm, reserved = row
        check(0 < pid < 2**31 and 0 < tid < 2**31 and tid not in seen)
        check(original_pid is None or pid == original_pid)
        check(all(v in {0, 1} for v in (files, shared, mm, shared_mm)) and reserved == 0)
        seen.add(tid)
        result[pid, tid] = Task(
            pid, tid, birth, bool(files), bool(shared), bool(mm), bool(shared_mm)
        )
    check((1, 1) in result if original_pid is None else (original_pid, original_pid) in result)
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
    births: dict = {}
    session = None
    for observed_session, row in _rows(raw, record, magic, MAX_ROWS):
        session = observed_session
        if row is None:
            continue
        pid, tid, birth = row[4:7]
        check(0 < pid < 2**31 and 0 < tid < 2**31)
        check((pid, tid) not in births or births[pid, tid] == birth)
        births[pid, tid] = birth
        if tasks is not None:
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
    # None is used ONLY by the closed global cut below, which binds EVERY
    # deferred row after both task cuts. Never discard an unmatched row.
    return (session, counts, relevant, births) if tasks is None else (session, counts, relevant)


def _opening_mm_gap():
    raise TaskFileObservationError()


def _closing_mm_gap():
    raise TaskFileObservationError()


def _leader_mm_gap():
    raise TaskFileObservationError()


def _shared_mm_gap():
    raise TaskFileObservationError()


def _private_mm_gap():
    raise TaskFileObservationError()


def _null_mm_gap():
    raise TaskFileObservationError()


def require_vma_coverage(task, count, before, after):
    """Same deny, fixed semantic branch; never expose task values or absence proof."""
    if task.mm and count > 0 or not task.mm and count == 0:
        return
    if not task.mm:
        _null_mm_gap()
    key = task.pid, task.tid
    if key not in after:
        _opening_mm_gap()
    if key not in before:
        _closing_mm_gap()
    if task.pid == task.tid:
        _leader_mm_gap()
    if task.shared_mm:
        _shared_mm_gap()
    _private_mm_gap()


def assemble_cut(before, after, files, vmas, protected):
    """Join all observed incarnations, not a frozen unrelated host PID set.

    Preserve every directly observed row, including transient incarnations
    absent from BOTH task cuts. Their unobserved opposite kind is explicitly
    UNKNOWN, not positive empty/NULL/sharing or a GPU grant. Every closing task
    still needs its complete tables; opening-only facts remain historical.
    Any protected holder needs closing task
    identity, so an unbound protected row always denies.
    """
    tasks = dict(before)
    for key, task in after.items():
        check(key not in tasks or tasks[key] == task)
        tasks[key] = task
    births = {key: task.birth_ns for key, task in tasks.items()}
    for stream in (files, vmas):
        for key, birth in stream[3].items():
            check(key not in births or births[key] == birth)
            births[key] = birth
    check(0 < len(births) <= MAX_TASKS)
    check(len({tid for _, tid in births}) == len(births))
    result, holders, empty_checked, fds, mapped = {}, {}, set(), 0, 0

    def legacy(rows):
        return tuple(
            (name, dev, ino, os.major(rdev), os.minor(rdev))
            for name, (dev, ino, _mode, rdev) in rows.items()
        )

    for key, birth in births.items():
        task = tasks.get(key)
        if task is None:
            # Global iterators are independently complete, NOT an atomic host
            # snapshot. Retain these raw-derived rows without manufacturing
            # the opposite table or inferring exit/physical release.
            check(files[1][key] > 0 or vmas[1][key] > 0)
            file_source = vma_source = key
        else:
            leader = task.pid, task.pid
            file_source = leader if task.shared_files else key
            vma_source = leader if task.shared_mm else key
        fd_count, vma_count = files[1][file_source], vmas[1][vma_source]
        if task is not None:
            check(task.files or fd_count == 0)
            # Opening-only presence is historical, not a live table promise.
            # Keep unknown kinds explicit; every CLOSING task remains strict.
            if key in after or not task.mm or vma_count > 0:
                require_vma_coverage(task, vma_count, before, after)
            if (
                task.files
                and fd_count == 0
                and file_source in after
                and file_source not in empty_checked
            ):
                empty, count = device_descriptors(
                    file_source[0], file_source[1], set(protected), remaining=MAX_ROWS
                )
                check(empty == [] and count == 0)
                empty_checked.add(file_source)
        fd_rows, vma_rows = files[2].get(file_source, {}), vmas[2].get(vma_source, {})
        if task is not None:
            for stream, shared, rows in (
                (files, task.shared_files, fd_rows),
                (vmas, task.shared_mm, vma_rows),
            ):
                if key in stream[3]:
                    check(task.mm if stream is vmas else task.files)
                if shared and key in stream[1]:
                    check(stream[2].get(key, {}) == rows)
        value = Metadata(
            legacy(fd_rows),
            legacy(vma_rows),
            fd_count,
            vma_count,
            fd_count > 0 or task is not None and (not task.files or file_source in after),
            vma_count > 0 or task is not None and not task.mm,
        )
        result[key] = value
        if value.fds or value.vmas:
            check(key in after and after[key] == task)
            holders[key] = birth, value.fds, value.vmas, task
        fds, mapped = fds + fd_count, mapped + vma_count
        check(fds <= MAX_ROWS and mapped <= MAX_ROWS)
    return result, holders, births, tasks, (len(result), fds, mapped)


def late_processes(before, after, vmas):
    """Positive closing-only NEW leader, not a fallback for a failed stream.

    Existing private/NULL mm discrepancies retain their deny path. No role,
    name, root UID, timeout or missing process is a substitute for this cohort.
    """
    needed = set()
    for key, task in after.items():
        leader = task.pid, task.pid
        source = leader if task.shared_mm else key
        if task.mm and not vmas[1][source] and key not in before and leader not in before:
            check(leader in after)
            needed.add(task.pid)
    check(len(needed) <= MAX_LATE_PROCESSES)
    return sorted(needed)


def merge_tables(previous, fresh, cohort_births):
    """Derived complete observations, never pretend they are one raw stream.

    Retain examined counts and EVERY earlier protected fact. Even an earlier
    protected row closing before the cohort read is a denial, not a release.
    """
    counts = Counter(previous[1])
    rows, births = dict(previous[2]), dict(previous[3])
    pids = {pid for pid, _ in cohort_births}
    for key, birth in previous[3].items():
        if key[0] in pids:
            check(cohort_births.get(key) == birth)
            for name, value in previous[2].get(key, {}).items():
                check(fresh[2].get(key, {}).get(name) == value)
    for key, birth in fresh[3].items():
        check(key not in births or births[key] == birth)
        births[key] = birth
        counts[key] = max(counts[key], fresh[1][key])
    rows.update(fresh[2])
    return previous[0], counts, rows, births


def _stamp():
    check(os.getuid() == os.getgid() == 0)
    own, init = os.stat("/proc/self/ns/pid"), os.stat("/proc/1/ns/pid")
    check((own.st_dev, own.st_ino) == (init.st_dev, init.st_ino))
    return os.getpid(), bounded_read("/proc/sys/kernel/random/boot_id"), own.st_dev, own.st_ino


class HostMetadataObservation:
    def __init__(self, protected):
        self.stack, self.closed, self.collected, self.finished = ExitStack(), False, False, False
        self.finish_attempted = False
        self.cut_expires, self.late_process_count = None, 0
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

    def _target_current(self, target):
        check(type(target) is _ProcessTarget)
        check(type(target.original) is Task and target.original.pid == target.original.tid)
        fd = target.fd
        info = os.fstat(fd)
        check((info.st_dev, info.st_ino, info.st_mode) == target.identity)
        check(not os.get_inheritable(fd))
        poll = select.poll()
        poll.register(fd, select.POLLIN)
        check(not poll.poll(0))
        rows = bounded_read(f"/proc/self/fdinfo/{fd}").splitlines()
        pids = [r.split(b":", 1)[1].strip() for r in rows if r.startswith(b"Pid:")]
        check(pids == [str(target.original.pid).encode()])
        for kind, link, pin in target.links:
            name, _, _, _, _, program_pin, *_ = self.targets[kind]
            check(
                self.kernel.link_identity(link, program_pin[0], target.original.pid, target=name)
                == pin
            )

    @contextmanager
    def _process_target(self, original):
        self.current()
        check(type(original) is Task and original.pid == original.tid)
        with ExitStack() as stack:

            def held(fd):
                check(type(fd) is int and fd >= 0)
                stack.callback(os.close, fd)
                os.set_inheritable(fd, False)
                return fd

            fd = held(os.pidfd_open(original.pid, 0))
            info = os.fstat(fd)
            target = _ProcessTarget(original, fd, (info.st_dev, info.st_ino, info.st_mode), ())
            self._target_current(target)
            links = []
            for kind, (name, _, _, _, program, pin, *_) in self.targets.items():
                link = held(self.kernel.link(program, fd))
                links.append(
                    (kind, link, self.kernel.link_identity(link, pin[0], original.pid, target=name))
                )
            target = _ProcessTarget(original, fd, target.identity, tuple(links))
            self._target_current(target)
            yield target
            self._target_current(target)
        self.current()

    def _capture(self, kind, *, target=None):
        self.current()
        if target is None:
            link = self.targets[kind][6]
            pid = None
        else:
            self._target_current(target)
            link = next(link for k, link, _ in target.links if k == kind)
            pid = target.original.pid
        record, limit = (
            (TASK_RECORD, MAX_TASKS)
            if kind == "task_cover"
            else (VMA_RECORD if kind == "task_vma" else RECORD, MAX_ROWS)
        )
        maximum, used, deadline = (limit + 1) * record.size, 0, time.monotonic() + 45
        if self.cut_expires is not None:
            deadline = min(deadline, self.cut_expires)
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
                        decode_tasks(raw, original_pid=pid)
                        if kind == "task_cover"
                        else decode_tables(raw, None, self.protected, vma=kind == "task_vma")
                    )
            if pid is not None and kind != "task_cover":
                check(all(p == pid for p, _ in result[3]))
            check(result[0] not in self.sessions)
            self.sessions.add(result[0])
            self.current()
            if target is not None:
                self._target_current(target)
            return result
        finally:
            os.close(fd)

    def _cut(self):
        self.cut_expires = time.monotonic() + 45
        try:
            _, before = self._capture("task_cover")
            files, vmas = self._capture("task_file"), self._capture("task_vma")
            _, after = self._capture("task_cover")
            examined, mapped = sum(files[1].values()), sum(vmas[1].values())
            for pid in late_processes(before, after, vmas):
                check(time.monotonic() < self.cut_expires)
                original = after[pid, pid]
                with self._process_target(original) as target:
                    _, opening = self._capture("task_cover", target=target)
                    for key, task in after.items():
                        if key[0] == pid:
                            check(opening.get(key) == task)
                    fresh_files = self._capture("task_file", target=target)
                    fresh_vmas = self._capture("task_vma", target=target)
                    _, closing = self._capture("task_cover", target=target)
                    check(opening.get((pid, pid)) == closing.get((pid, pid)) == original)
                    _, _, births, _, _ = assemble_cut(
                        opening, closing, fresh_files, fresh_vmas, self.protected
                    )
                    examined += sum(fresh_files[1].values())
                    mapped += sum(fresh_vmas[1].values())
                    check(examined <= MAX_ROWS and mapped <= MAX_ROWS)
                    files = merge_tables(files, fresh_files, births)
                    vmas = merge_tables(vmas, fresh_vmas, births)
                    for key, task in opening.items():
                        check(key not in before or before[key] == task)
                        before[key] = task
                    after = {key: task for key, task in after.items() if key[0] != pid}
                    after.update(closing)
                self.late_process_count += 1
            self.closing_tasks = dict(after)
            return assemble_cut(before, after, files, vmas, self.protected)
        finally:
            self.cut_expires = None

    def collect(self):
        try:
            check(not self.collected)
            self.collected = True
            result, self.holders, self.births, self.tasks, self.counts = self._cut()
            return result
        except Exception:
            raise TaskFileObservationError() from None

    def finish(self):
        try:
            check(self.collected and not self.finish_attempted)
            self.finish_attempted = True
            # Repeat the COMPLETE cut after permission I/O. Only unrelated
            # fully observed non-GPU incarnations may differ. New/lost/changed
            # protected aliases, file/mapping identity or birth always deny.
            _, holders, births, _, self.final_counts = self._cut()
            check(holders == self.holders)
            for key in self.births.keys() & births.keys():
                check(self.births[key] == births[key])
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
