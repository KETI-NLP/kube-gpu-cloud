"""Bounded own-root RM destructor experiment, NEVER GPU release authority.

The fixed kprobe/kretprobe observe only this main thread's synchronous
clientDestruct_IMPL call while freeing one root created here. No registers,
kernel pointers, module layouts, other clients or GPU programs are read.
Deferred destruction on another thread is deliberately NOT covered: missing
callbacks reject the experiment, never infer completion from elapsed time.
"""

import ctypes as c
import fcntl
import hashlib
import os
import platform
import stat
import struct
import threading
from pathlib import Path
from uuid import UUID

from gpu_platform_agent.runtime_rm_client_probe import Root, _Session, abi

SYMBOL = b"clientDestruct_IMPL\x00"  # Unique [nvidia] symbol verified before attach.
PROFILE = "rm-own-root-synchronous-destructor/v1"


def check(value):
    if not value:
        raise ValueError("RMDestructorProbeRejected")


def _instructions(map_fd, pid, *, returning):
    """Closed instructions; no caller bytecode or kernel-memory-read helper."""
    check(type(map_fd) is int and 0 <= map_fd < 2**31)
    check(type(pid) is int and 0 < pid < 2**31 and type(returning) is bool)
    code = []

    def emit(op, dst=0, src=0, off=0, imm=0):
        code.append(struct.pack("=BBhi", op, dst | src << 4, off, imm))

    emit(0x85, imm=14)  # get_current_pid_tgid
    emit(0x18, dst=1, imm=pid)
    emit(0, imm=pid)
    mismatch = len(code)
    emit(0x5D, dst=0, src=1)  # JNE64 reg -> exit
    emit(0x62, dst=10, off=-4, imm=0)  # key = 0
    emit(0x18, dst=1, src=1, imm=map_fd)  # pseudo-map FD
    emit(0)
    emit(0xBF, dst=2, src=10)
    emit(0x07, dst=2, imm=-4)
    emit(0x85, imm=1)  # array map_lookup_elem, always-existing key 0
    missing = len(code)
    emit(0x15, dst=0, imm=0)
    # [entries, returns, depth, invalid_sequence], u64 each. Thread-bound,
    # non-inherited perf events plus the TGID/TID filter exclude other CPUs'
    # concurrent tasks. No ring buffer or silently dropped output events.
    counter = 8 if returning else 0
    emit(0x79, dst=1, src=0, off=counter)
    emit(0x07, dst=1, imm=1)
    emit(0x7B, dst=0, src=1, off=counter)
    emit(0x79, dst=1, src=0, off=16)
    valid = len(code)
    emit(0x15, dst=1, imm=1 if returning else 0)
    emit(0x79, dst=2, src=0, off=24)
    emit(0x07, dst=2, imm=1)
    emit(0x7B, dst=0, src=2, off=24)
    depth = len(code)
    emit(0x07, dst=1, imm=-1 if returning else 1)
    emit(0x7B, dst=0, src=1, off=16)
    end = len(code)
    emit(0xB7, imm=0)
    emit(0x95)
    for index, target, op, dst, src, imm in (
        (mismatch, end, 0x5D, 0, 1, 0),
        (missing, end, 0x15, 0, 0, 0),
        (valid, depth, 0x15, 1, 0, 1 if returning else 0),
    ):
        code[index] = struct.pack("=BBhi", op, dst | src << 4, target - index - 1, imm)
    return b"".join(code)


class _Trace:
    """Own FD lifetime only. No tracefs, bpffs pins, replace, or persistent hooks."""

    def __init__(self, current, *, control=False, thread_bound=False):
        check(type(control) is type(thread_bound) is bool)
        self.current = current
        self.control = control
        self.owner = (os.getpid(), threading.get_native_id())
        check(thread_bound or self.owner[0] == self.owner[1])
        check(platform.system() == "Linux" and platform.machine() in {"aarch64", "x86_64"})
        self.bpf_number, self.perf_number = (
            (280, 241) if platform.machine() == "aarch64" else (321, 298)
        )
        self.libc = c.CDLL(None, use_errno=True)
        self.libc.syscall.restype = c.c_long
        self.fds = []
        self.events = []
        self.map_fd = None
        self.closed = False
        self.started = False

    def _owned(self):
        check(self.owner == (os.getpid(), threading.get_native_id()) and not self.closed)

    def _bpf(self, command, raw):
        self._owned()
        check(command in {0, 1, 5})  # ARRAY create/lookup and fixed KPROBE load only
        data = c.create_string_buffer(raw, len(raw))
        result = self.libc.syscall(
            c.c_long(self.bpf_number), c.c_int(command), c.byref(data), c.c_uint(len(raw))
        )
        check(result >= 0)  # Never disclose verifier text or kernel addresses.
        return result

    def _keep(self, fd):
        check(type(fd) is int and fd >= 0)
        self.fds.append(fd)  # Retain cleanup before any subsequent operation.
        return fd

    def __enter__(self):
        self._owned()
        check(not self.started)
        self.started = True
        try:
            check(self.current() is None)
            self.map_fd = self._keep(self._bpf(0, struct.pack("=IIIII", 2, 4, 32, 1, 0)))
            pmu = int(Path("/sys/bus/event_source/devices/kprobe/type").read_text().strip())
            check(0 < pmu < 2**31)
            check(
                Path("/sys/bus/event_source/devices/kprobe/format/retprobe").read_text().strip()
                == "config:0"
            )
            # Return first; close reverses this order (entry first).
            for returning in (True, False):
                check(self.current() is None)
                instructions = _instructions(self.map_fd, self.owner[0], returning=returning)
                program = c.create_string_buffer(instructions)
                license = c.create_string_buffer(b"GPL\x00")
                raw = struct.pack(
                    "=IIQQIIQII16s",
                    2,
                    len(instructions) // 8,
                    c.addressof(program),
                    c.addressof(license),
                    0,
                    0,
                    0,
                    0,
                    0,
                    b"gp_rm_dtor",
                )
                program_fd = self._keep(self._bpf(5, raw))
                symbol = c.create_string_buffer(
                    b"__arm64_sys_getppid\x00" if self.control else SYMBOL
                )
                attr = bytearray(128)
                struct.pack_into("=IIQ", attr, 0, pmu, len(attr), int(returning))
                struct.pack_into("=Q", attr, 40, 1)  # disabled; no inherit
                struct.pack_into("=Q", attr, 56, c.addressof(symbol))
                data = c.create_string_buffer(bytes(attr), len(attr))
                event_fd = self.libc.syscall(
                    c.c_long(self.perf_number),
                    c.byref(data),
                    c.c_int(self.owner[1]),
                    c.c_int(-1),
                    c.c_int(-1),
                    c.c_ulong(8),  # own thread, CLOEXEC
                )
                if event_fd < 0:
                    # Numeric operation/errno only; no addresses/verifier payload.
                    raise ValueError(f"RMDestructorProbeRejected:perf_event_open:{c.get_errno()}")
                event_fd = self._keep(event_fd)
                self.events.append(event_fd)
                fcntl.ioctl(event_fd, 0x40042408, program_fd)  # SET_BPF
                check(self.current() is None)
                fcntl.ioctl(event_fd, 0x2400, 0)  # ENABLE
            check(self.current() is None)
            check(self.counts() == (0, 0, 0, 0))
            return self
        except BaseException:
            self.close()
            raise

    def counts(self):
        self._owned()
        check(self.current() is None)
        check(self.map_fd is not None)
        key, value = c.c_uint32(0), c.create_string_buffer(32)
        self._bpf(1, struct.pack("=IIQQQ", self.map_fd, 0, c.addressof(key), c.addressof(value), 0))
        return struct.unpack("=QQQQ", value.raw)

    def close(self):
        if self.closed:
            return
        self._owned()  # No fork/thread adoption or closing another owner's FDs.
        failed = False
        # Cleanup MUST NOT require a fresh permission/current check.
        for fd in reversed(self.events):
            try:
                fcntl.ioctl(fd, 0x2401, 0)  # DISABLE only our own event
            except OSError:
                failed = True
        for fd in reversed(self.fds):
            try:
                os.close(fd)
            except OSError:
                failed = True
        self.closed = True
        check(not failed)

    def __exit__(self, *_):
        self.close()


def _context(boot_id, current, *, driver, thread_bound=False):
    check(type(boot_id) is str and str(UUID(boot_id)) == boot_id and callable(current))
    check(platform.machine() == "aarch64")  # Only this exact driver/ABI pilot profile.
    pid, tid = os.getpid(), threading.get_native_id()
    check(type(thread_bound) is bool and (thread_bound or pid == tid))

    def original():
        check((os.getpid(), threading.get_native_id()) == (pid, tid))
        check(os.getuid() == os.geteuid() == os.getgid() == os.getegid() == 0)
        check(Path("/proc/sys/kernel/random/boot_id").read_text().strip() == boot_id)
        if driver:
            version = Path("/sys/module/nvidia/version").read_text().strip()
            check(version == "580.178.04")
        check(os.stat("/proc/self/ns/pid").st_ino == os.stat("/proc/1/ns/pid").st_ino)
        check(current() is None)

    original()
    return original, pid, tid


def control_probe(*, boot_id, current):
    """Fixed getppid control isolates BPF/perf viability from NVIDIA support.

    NEVER a fallback for probe(): no NVIDIA callback, root or GPU FD is used.
    The control result must not be represented as driver cleanup acceptance.
    """
    original, pid, tid = _context(boot_id, current, driver=False)
    parent = os.getppid()
    with _Trace(original, control=True) as trace:
        value = trace.libc.syscall(c.c_long(173))  # ARM64 getppid, exactly once
        check(value == parent)
        counts = trace.counts()
        check(counts == (1, 1, 0, 0))
    original()
    return dict(
        profile="kernel-own-thread-callback-control/v1",
        boot_id=boot_id,
        observer_pid=pid,
        observer_tid=tid,
        entries=counts[0],
        returns=counts[1],
        active_depth=counts[2],
        invalid_sequence=counts[3],
        owned_trace_fds_closed=trace.closed,
        NVIDIA_destructor_observed=False,
        physical_or_release_or_settlement_authority=False,
    )


def capabilities(*, boot_id, current):
    """RO preflight; a present symbol and effective capabilities are insufficient.

    Do not disable CONFIG_KPROBE_EVENTS_ON_NOTRACE protection or bypass perf's
    notrace check with another attachment mechanism when this preflight denies.
    A positive preflight is only eligibility to attempt the bounded experiment.
    """
    original, _, _ = _context(boot_id, current, driver=True)
    kernel = os.uname().release
    check("/" not in kernel and len(kernel) < 128)
    path = Path("/boot/config-" + kernel)
    with path.open("rb") as stream:
        info = os.fstat(stream.fileno())
        check(stat.S_ISREG(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022)
        raw = stream.read(1024 * 1024 + 1)
    check(len(raw) <= 1024 * 1024 and b"\x00" not in raw)
    options = {}
    for key in (
        "CONFIG_KPROBES",
        "CONFIG_KPROBE_EVENTS",
        "CONFIG_DYNAMIC_FTRACE",
        "CONFIG_KPROBE_EVENTS_ON_NOTRACE",
    ):
        lines = [
            line
            for line in raw.decode().splitlines()
            if line in {key + "=y", "# " + key + " is not set"}
        ]
        check(len(lines) == 1)
        options[key] = lines[0].endswith("=y")
    found = []
    with Path("/sys/kernel/tracing/available_filter_functions").open() as stream:
        for index, line in enumerate(stream):
            check(index < 2_000_000 and len(line) < 4096)
            fields = line.split()
            if fields and fields[0] == "clientDestruct_IMPL":
                found.append(fields == ["clientDestruct_IMPL", "[nvidia]"])
    check(not found or found == [True])
    notrace_protected = (
        options["CONFIG_DYNAMIC_FTRACE"]
        and not options["CONFIG_KPROBE_EVENTS_ON_NOTRACE"]
        and not found
    )
    eligible = (
        options["CONFIG_KPROBES"] and options["CONFIG_KPROBE_EVENTS"] and not notrace_protected
    )
    original()
    return dict(
        profile="rm-destructor-probe-eligibility/v1",
        boot_id=boot_id,
        kernel=kernel,
        config_sha256=hashlib.sha256(raw).hexdigest(),
        options=options,
        destructor_in_ftrace=bool(found),
        notrace_protected=bool(notrace_protected),
        eligible_to_attempt=bool(eligible),
        driver_callback_or_physical_or_release_or_settlement_authority=False,
    )


def probe(*, boot_id, current):
    """One actual synchronous own-root self-test, not another allocation source."""
    original, pid, tid = _context(boot_id, current, driver=True)
    preflight = capabilities(boot_id=boot_id, current=current)
    if not preflight["eligible_to_attempt"]:
        raise ValueError("RMDestructorProbeRejected:kernel_notrace_or_probe_policy")
    abi()
    matches = []
    with Path("/proc/kallsyms").open() as stream:
        for index, line in enumerate(stream):
            check(index < 2_000_000)
            fields = line.split()
            if len(fields) in {3, 4} and fields[2] == "clientDestruct_IMPL":
                matches.append((fields[1], fields[3:] == ["[nvidia]"], int(fields[0], 16) != 0))
    check(len(matches) == 1 and matches[0] in {("t", True, True), ("T", True, True)})
    fd = os.open("/dev/nvidiactl", os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW)
    session = _Session(fd, original)
    try:
        info = os.fstat(fd)
        check(
            stat.S_ISCHR(info.st_mode)
            and info.st_uid == 0
            and (os.major(info.st_rdev), os.minor(info.st_rdev)) == (195, 255)
        )
        session.alloc(0, 0, 0x41, Root())
        with _Trace(original) as trace:
            session.close()
            original()
            counts = trace.counts()
            check(counts == (1, 1, 0, 0))
        original()
        return dict(
            profile=PROFILE,
            boot_id=boot_id,
            driver_version="580.178.04",
            observer_pid=pid,
            observer_tid=tid,
            entries=counts[0],
            returns=counts[1],
            active_depth=counts[2],
            invalid_sequence=counts[3],
            metadata_root_freed=True,
            owned_trace_fds_closed=trace.closed,
            deferred_other_thread_coverage=False,
            module_private_memory_read=False,
            physical_or_release_or_settlement_authority=False,
        )
    finally:
        try:
            session.close()
        finally:
            os.close(fd)
