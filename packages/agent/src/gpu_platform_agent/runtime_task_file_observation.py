"""Original-pidfd Linux task_file metadata; NOT complete host/GPU authority.

One read-triggered anonymous iterator, no maps/pins/hooks/device opens. The
kernel holds each file while its public inode metadata is read. Transport
completion is NOT task/table coverage, a lifetime snapshot or physical return.
Admission integration must separately prove task/shared/private-table coverage
and retain original current/FD/VMA/driver/kernel gates. No /proc fallback.
"""

import ctypes
import fcntl
import hashlib
import os
import platform
import stat
import struct
import time
from contextlib import ExitStack
from dataclasses import astuple, dataclass
from functools import lru_cache

from gpu_platform_agent.runtime_task_file_layout import (
    TaskCoverageLayout,
    TaskFileLayout,
    TaskFileObservationError,
    TaskLayout,
    TaskVMALayout,
    check,
    task_coverage_layout,
    task_file_layout,
    task_layout,
    task_vma_layout,
)

MAGIC = 0x3144464B5047  # GPKFD1, scalar only, little-endian supported ABIs.
RECORD = struct.Struct("<12Q")
MAX_ROWS = 1048576


@dataclass(frozen=True)
class TaskFileRow:
    pid: int
    tid: int
    birth_ns: int
    fd: int
    device: int
    inode: int
    mode: int
    rdev: int


@dataclass(frozen=True)
class TaskFileObservation:
    session_id: int
    rows: tuple[TaskFileRow, ...]


def decode_file_observation(raw, pid, *, remaining):
    """Framed transport only: reject partial/duplicate/session/seq/error rows.

    The terminal seq_num equals the last object's index (zero if empty), NOT
    its count. An empty completed iterator remains an empty observation, never
    proof a task/table was visited. Linux skips threads sharing leader files.
    """
    try:
        check(type(pid) is int and 0 < pid < 2**31)
        check(type(remaining) is int and 0 <= remaining <= MAX_ROWS)
        check(type(raw) is bytes and RECORD.size <= len(raw) <= (remaining + 1) * RECORD.size)
        check(len(raw) % RECORD.size == 0)
        session = None
        rows: list[TaskFileRow] = []
        seen: set[tuple[int, int]] = set()
        births: dict[int, int] = {}
        records = len(raw) // RECORD.size
        for index, row in enumerate(RECORD.iter_unpack(raw)):
            magic, kind, current_session, seq, tgid, tid, birth, fd, dev, ino, mode, rdev = row
            check(magic == MAGIC and current_session > 0)
            if session is None:
                session = current_session
            check(current_session == session)
            if kind == 2:
                check(index == records - 1 and not any(row[4:]))
                check(seq == max(0, len(rows) - 1))
                return TaskFileObservation(session, tuple(rows))
            check(kind == 1 and seq == len(rows) and len(rows) < remaining)
            check(tgid == pid and 0 < tid < 2**31 and birth < 2**64 and fd < 2**31)
            check(dev < 2**32 and rdev < 2**32 and mode < 2**16)
            key = tid, fd
            check(key not in seen and (tid not in births or births[tid] == birth))
            seen.add(key)
            births[tid] = birth
            # Linux dev_t is major<<20 | minor, unlike glibc's st_rdev encoding.
            device = os.makedev(dev >> 20, dev & 0xFFFFF)
            special = os.makedev(rdev >> 20, rdev & 0xFFFFF)
            rows.append(TaskFileRow(tgid, tid, birth, fd, device, ino, mode, special))
        raise TaskFileObservationError()
    except Exception:
        raise TaskFileObservationError() from None


def _instructions(layout):
    """Closed map-free forward-only public-field reader; no caller bytecode."""
    check(type(layout) is TaskFileLayout)
    check(all(type(v) is int and 0 <= v <= 32767 for v in astuple(layout)[1:]))
    rows, branches, labels = [], [], {}

    def emit(code, dst=0, src=0, off=0, imm=0):
        rows.append((code, dst, src, off, imm))

    def branch(code, dst, label, imm=0):
        branches.append((len(rows), label))
        emit(code, dst, imm=imm)

    def put(value, offset):
        low, high = value & 0xFFFFFFFF, value >> 32
        emit(0x18, imm=low if low < 2**31 else low - 2**32)
        emit(0, imm=high if high < 2**31 else high - 2**32)
        emit(0x7B, 10, 0, offset)

    def read(source, field, width, dest):
        emit(0xBF, 1, 10)
        emit(0x07, 1, imm=dest)
        emit(0xB7, 2, imm=width)
        emit(0xBF, 3, source)
        emit(0x07, 3, imm=field)
        emit(0x85, imm=113)  # bpf_probe_read_kernel; public BTF offsets only.
        branch(0x55, 0, "error")

    emit(0xBF, 6, 1)
    for offset in range(-104, 0, 8):
        emit(0x7A, 10, off=offset)  # Initialize output and pointer scratch.
    put(MAGIC, -96)
    emit(0x7A, 10, off=-88, imm=1)
    emit(0x79, 2, 6, 0)
    emit(0x79, 7, 2, 0)
    emit(0x79, 0, 2, 8)
    emit(0x7B, 10, 0, -80)
    emit(0x79, 0, 2, 16)
    emit(0x7B, 10, 0, -72)
    emit(0x79, 9, 6, 24)
    branch(0x15, 9, "end")
    emit(0x79, 8, 6, 8)
    branch(0x15, 8, "error")
    read(8, layout.task_tgid, 4, -64)
    read(8, layout.task_pid, 4, -56)
    read(8, layout.task_birth, 8, -48)
    emit(0x61, 0, 6, 16)
    emit(0x7B, 10, 0, -40)
    read(9, layout.file_inode, 8, -104)
    emit(0x79, 9, 10, -104)
    branch(0x15, 9, "error")
    read(9, layout.inode_number, 8, -24)
    read(9, layout.inode_mode, 2, -16)
    read(9, layout.inode_rdev, 4, -8)
    read(9, layout.inode_superblock, 8, -104)
    emit(0x79, 9, 10, -104)
    branch(0x15, 9, "error")
    read(9, layout.superblock_device, 4, -32)
    branch(0x05, 0, "write")
    labels["end"] = len(rows)
    emit(0x7A, 10, off=-88, imm=2)
    branch(0x05, 0, "write")
    labels["error"] = len(rows)
    emit(0x7A, 10, off=-88, imm=3)  # Never silently skip a failed metadata read.
    labels["write"] = len(rows)
    emit(0xBF, 1, 7)
    emit(0xBF, 2, 10)
    emit(0x07, 2, imm=-96)
    emit(0xB7, 3, imm=RECORD.size)
    emit(0x85, imm=127)  # bpf_seq_write; seq_file handles buffer overflow.
    emit(0xB7, 0)
    emit(0x95)
    for index, label in branches:
        code, dst, src, _, imm = rows[index]
        off = labels[label] - index - 1
        check(0 <= off <= 32767)
        rows[index] = code, dst, src, off, imm
    return b"".join(
        struct.pack("<BBhi", code, dst | src << 4, off, imm) for code, dst, src, off, imm in rows
    )


@lru_cache(maxsize=2)
def _parsed_layout(raw, kind):
    # Pure immutable ABI decoding keyed by ALL bytes, never cached observation
    # or authority. Each caller still reads/hashes current BTF before/after.
    return {
        "task_file": task_file_layout,
        "task": task_layout,
        "task_cover": task_coverage_layout,
        "task_vma": task_vma_layout,
    }[kind](raw)


def _kernel_layout(kind="task_file"):
    check(kind in {"task_file", "task", "task_cover", "task_vma"})
    fd = os.open("/sys/kernel/btf/vmlinux", os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        check(stat.S_ISREG(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022)
        raw = bytearray()
        while True:
            part = os.read(fd, 65536)
            if not part:
                break
            raw.extend(part)
            check(len(raw) <= 64 * 1024**2)
        layout = _parsed_layout(bytes(raw), kind)
        return layout, hashlib.sha256(raw).hexdigest()
    finally:
        os.close(fd)


class _Kernel:
    def __init__(self):
        check(platform.system() == "Linux" and platform.machine() in {"x86_64", "aarch64"})
        self.number = 321 if platform.machine() == "x86_64" else 280
        self.libc = ctypes.CDLL(None, use_errno=True)
        self.libc.syscall.restype = ctypes.c_long

    def call(self, command, raw):
        check(type(command) is int and command in {5, 15, 28, 33})
        check(type(raw) is bytes and 0 < len(raw) <= 128)
        buf = ctypes.create_string_buffer(raw, len(raw))
        result = self.libc.syscall(
            ctypes.c_long(self.number),
            ctypes.c_int(command),
            ctypes.byref(buf),
            ctypes.c_uint(len(raw)),
        )
        check(result >= 0)
        return result

    def load(self, instructions, layout):
        check(type(layout) in {TaskFileLayout, TaskLayout, TaskCoverageLayout, TaskVMALayout})
        code = ctypes.create_string_buffer(instructions)
        license = ctypes.create_string_buffer(b"GPL\0")
        raw = bytearray(128)
        struct.pack_into(
            "<IIQQ",
            raw,
            0,
            26,
            len(instructions) // 8,
            ctypes.addressof(code),
            ctypes.addressof(license),
        )
        name = (
            b"gp_task_vma"
            if type(layout) is TaskVMALayout
            else b"gp_task_file"
            if type(layout) is TaskFileLayout
            else b"gp_task"
        )
        raw[48:64] = name.ljust(16, b"\0")
        struct.pack_into("<I", raw, 68, 28)
        struct.pack_into("<I", raw, 108, layout.attach_btf_id)
        return self.call(5, bytes(raw))

    def program(self, fd, instructions):
        info = ctypes.create_string_buffer(80)
        self.call(15, struct.pack("<IIQ", fd, 80, ctypes.addressof(info)))
        kind, identifier, tag, _, size, _, _, loaded, owner, maps = struct.unpack_from(
            "<II8sIIQQQII", info.raw
        )
        check(kind == 26 and identifier > 0 and loaded > 0 and owner == os.getuid() and maps == 0)
        check(0 < size <= 65536)
        check(
            tag.hex()
            in {
                hashlib.sha1(instructions).hexdigest()[:16],
                hashlib.sha256(instructions).hexdigest()[:16],
            }
        )
        return identifier, tag.hex(), loaded, owner

    def link(self, program, pidfd):
        # Do not use .tid: older kernels can silently resolve it as a TGID.
        info = ctypes.create_string_buffer(struct.pack("<III", 0, 0, pidfd))
        return self.call(28, struct.pack("<IIIIQI", program, 0, 28, 0, ctypes.addressof(info), 12))

    def link_all(self, program):
        # Explicit ALL selector, never a fallback for a rejected original PID.
        info = ctypes.create_string_buffer(12)
        return self.call(28, struct.pack("<IIIIQI", program, 0, 28, 0, ctypes.addressof(info), 12))

    def link_identity(self, fd, program_id, pid, *, target="task_file"):
        check(target in {"task_file", "task", "task_vma"})
        info, name = ctypes.create_string_buffer(64), ctypes.create_string_buffer(32)
        struct.pack_into("<QI", info, 16, ctypes.addressof(name), 32)
        self.call(15, struct.pack("<IIQ", fd, 64, ctypes.addressof(info)))
        kind, identifier, program = struct.unpack_from("<III", info)
        check(kind == 4 and identifier > 0 and program == program_id)
        check(name.value == target.encode() and struct.unpack_from("<II", info, 32) == (0, pid))
        return identifier, program

    def iterator(self, link):
        return self.call(33, struct.pack("<II", link, 0))


def observe_task_files(process, *, remaining=MAX_ROWS):
    """One original process, anonymous resources only; no positive GPU claim.

    The current public ABI is read before load and independently read again
    afterwards. Original process/pidfd and own process are checked around the
    stream. Failure is terminal for this call: no reopen, retry or fallback.
    Existing host admission does NOT consume this component until coverage is
    integrated. No complete host/task/shared-table claim is made by this API.
    """
    from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle

    try:
        check(type(process) is KernelProcessHandle and os.getuid() == os.getgid() == 0)
        check(type(remaining) is int and 0 <= remaining <= MAX_ROWS)
        own = os.getpid()
        original = process.inspect()
        check(os.stat("/proc/self/ns/pid").st_ino == os.stat("/proc/1/ns/pid").st_ino)
        layout, btf_sha = _kernel_layout()
        instructions, kernel = _instructions(layout), _Kernel()
        with ExitStack() as stack:

            def held(fd):
                check(type(fd) is int and fd >= 0)
                stack.callback(os.close, fd)
                os.set_inheritable(fd, False)
                return fd

            pidfd = held(fcntl.fcntl(process.fd, fcntl.F_DUPFD_CLOEXEC, 3))
            check(process.inspect() == original and os.getpid() == own)
            program = held(kernel.load(instructions, layout))
            pin = kernel.program(program, instructions)
            link = held(kernel.link(program, pidfd))
            link_pin = kernel.link_identity(link, pin[0], original.pid)
            iterator = held(kernel.iterator(link))
            raw, deadline = bytearray(), time.monotonic() + 45
            while True:
                check(time.monotonic() < deadline and os.getpid() == own)
                part = os.read(iterator, 65536)
                if not part:
                    break
                raw.extend(part)
                check(len(raw) <= (remaining + 1) * RECORD.size)
            observation = decode_file_observation(bytes(raw), original.pid, remaining=remaining)
            check(kernel.program(program, instructions) == pin)
            check(kernel.link_identity(link, pin[0], original.pid) == link_pin)
            check(process.inspect() == original and os.getpid() == own)
            check(_kernel_layout() == (layout, btf_sha))
            return observation
    except Exception:
        raise TaskFileObservationError() from None
