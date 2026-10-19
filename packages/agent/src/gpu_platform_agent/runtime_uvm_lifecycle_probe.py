"""Prospective own-UVM-object lifecycle, NOT whole GPU return authority.

Capture the successful create's output pointer through the public C ABI, then
match that exact object at destroy, including a different execution thread.
Pointers stay inside temporary BPF maps; no private UVM structure offsets,
unrelated object contents, caller-selected functions, pins or accounting.
Owned perf-link/kretprobe and BPF recursion misses are checked. Complete RM
coverage, actual kernel-deferred cleanup and original allocation custody remain unproven.
"""

import ctypes as c
import fcntl
import os
import stat
import struct
import threading
from pathlib import Path

from gpu_platform_agent.runtime_rm_cleanup_probe import _context, _Trace, check

CREATE = b"uvm_va_space_create\x00"
DESTROY = b"uvm_va_space_destroy\x00"
PROFILE = "own-uvm-object-lifecycle/v1"


class _Program:
    def __init__(self):
        self.code, self.labels, self.branches = [], {}, []

    def emit(self, op, dst=0, src=0, off=0, imm=0):
        self.code.append(struct.pack("=BBhi", op, dst | src << 4, off, imm))

    def label(self, name):
        check(name not in self.labels)
        self.labels[name] = len(self.code)

    def branch(self, op, name, dst=0, src=0, imm=0):
        self.branches.append((len(self.code), name, op, dst, src, imm))
        self.emit(op, dst, src, imm=imm)

    def map(self, fd):
        self.emit(0x18, dst=1, src=1, imm=fd)
        self.emit(0)

    def address(self, register, offset):
        self.emit(0xBF, dst=register, src=10)
        self.emit(0x07, dst=register, imm=offset)

    def increment(self, offset):
        self.emit(0xB7, dst=1, imm=1)
        self.emit(0xDB, dst=7, src=1, off=offset)  # atomic u64 add, map-local only

    def finish(self):
        self.label("error")
        self.increment(48)
        self.label("exit")
        self.emit(0xB7, imm=0)
        self.emit(0x95)
        for index, name, op, dst, src, imm in self.branches:
            self.code[index] = struct.pack(
                "=BBhi", op, dst | src << 4, self.labels[name] - index - 1, imm
            )
        check(len(self.code) < 256)
        return b"".join(self.code)


def _instructions(state_fd, threads_fd, pid, kind):
    check(all(type(x) is int and 0 <= x < 2**31 for x in (state_fd, threads_fd)))
    check(type(pid) is int and 0 < pid < 2**31)
    check(kind in {"create-entry", "create-return", "destroy-entry", "destroy-return"})
    p = _Program()
    e, b = p.emit, p.branch
    e(0xBF, dst=6, src=1)  # original ARM64 pt_regs, regs[0]/regs[1] only
    if kind.startswith("create"):
        e(0x85, imm=14)
        e(0x18, dst=1, imm=pid)
        e(0, imm=pid)
        b(0x5D, "exit", dst=0, src=1)
    e(0x62, dst=10, off=-4, imm=0)
    p.map(state_fd)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "exit", dst=0, imm=0)
    e(0xBF, dst=7, src=0)  # state = [out**, object*, create+/-, destroy+/-, error, destroyTID]
    if kind == "create-entry":
        e(0x79, dst=1, src=7, off=16)
        b(0x55, "error", dst=1, imm=0)
        e(0x79, dst=8, src=6, off=8)  # va_space_ptr: typed public output parameter
        b(0x15, "error", dst=8, imm=0)
        e(0x7B, dst=7, src=8, off=0)
        p.increment(16)
    elif kind == "create-return":
        e(0x79, dst=1, src=7, off=16)
        b(0x55, "error", dst=1, imm=1)
        e(0x79, dst=1, src=7, off=24)
        b(0x55, "error", dst=1, imm=0)
        e(0x61, dst=1, src=6, off=0)  # NV_STATUS return, u32
        b(0x55, "error", dst=1, imm=0)
        e(0x79, dst=3, src=7, off=0)
        b(0x15, "error", dst=3, imm=0)
        e(0x7A, dst=10, off=-16, imm=0)
        p.address(1, -16)
        e(0xB7, dst=2, imm=8)
        e(0x85, imm=113)  # probe_read_kernel: exactly the output pointer, not object contents
        b(0x55, "error", dst=0, imm=0)
        e(0x79, dst=8, src=10, off=-16)
        b(0x15, "error", dst=8, imm=0)
        e(0x79, dst=1, src=7, off=8)
        b(0x55, "error", dst=1, imm=0)
        e(0x7B, dst=7, src=8, off=8)
        e(0x7A, dst=7, off=0, imm=0)  # no expired stack pointer retained
        p.increment(24)
    else:
        e(0x85, imm=14)
        e(0x7B, dst=10, src=0, off=-8)
        p.map(threads_fd)
        p.address(2, -8)
        e(0x85, imm=1)
        e(0xBF, dst=9, src=0)
        if kind == "destroy-entry":
            e(0xB7, dst=8, imm=0)
            e(0x79, dst=1, src=7, off=8)
            b(0x15, "unselected", dst=1, imm=0)
            e(0x79, dst=2, src=6, off=0)
            b(0x5D, "unselected", dst=1, src=2)
            e(0xB7, dst=8, imm=1)
            p.label("unselected")
            b(0x15, "new-frame", dst=9, imm=0)
            # A selected outer call may contain foreign nested calls. Their
            # return MUST NOT complete the selected outer frame.
            e(0x79, dst=1, src=9, off=0)
            b(0x35, "error", dst=1, imm=8)
            e(0x07, dst=1, imm=1)
            e(0x7B, dst=9, src=1, off=0)
            b(0x55, "error", dst=8, imm=0)  # selected object recursively destroyed
            b(0x05, "exit")
            p.label("new-frame")
            b(0x15, "exit", dst=8, imm=0)
            e(0x79, dst=1, src=7, off=32)
            b(0x55, "error", dst=1, imm=0)  # pointer reuse/duplicate target never adopted
            e(0x7A, dst=10, off=-16, imm=1)
            p.map(threads_fd)
            p.address(2, -8)
            p.address(3, -16)
            e(0xB7, dst=4, imm=1)  # BPF_NOEXIST
            e(0x85, imm=2)
            b(0x55, "error", dst=0, imm=0)
            e(0x79, dst=1, src=10, off=-8)
            e(0x7B, dst=7, src=1, off=56)
            p.increment(32)
        else:
            b(0x15, "exit", dst=9, imm=0)
            e(0x79, dst=1, src=9, off=0)
            b(0x15, "error", dst=1, imm=0)
            b(0x15, "last-frame", dst=1, imm=1)
            e(0x07, dst=1, imm=-1)
            e(0x7B, dst=9, src=1, off=0)
            b(0x05, "exit")
            p.label("last-frame")
            p.map(threads_fd)
            p.address(2, -8)
            e(0x85, imm=3)
            b(0x55, "error", dst=0, imm=0)
            p.increment(40)
    b(0x05, "exit")
    return p.finish()


def _cpus():
    text = Path("/sys/devices/system/cpu/online").read_text().strip()
    check(len(text) < 1024)
    values: list[int] = []
    for part in text.split(","):
        ends = part.split("-")
        check(len(ends) in {1, 2} and all(x.isascii() and x.isdecimal() for x in ends))
        start, end = int(ends[0]), int(ends[-1])
        check(0 <= start <= end < 4096 and end - start < 64)
        values.extend(range(start, end + 1))
    check(0 < len(values) <= 64 and values == sorted(set(values)))
    return tuple(values)


class _UVMTrace(_Trace):
    """Reuse existing owned-FD/syscall cleanup, not its RM policy/authority."""

    CREATE_FUNCTION = CREATE
    DESTROY_FUNCTION = DESTROY
    KERNEL_MODULE = "nvidia_uvm"
    THREAD_VALUE_BYTES = 8
    THREAD_KEY_BYTES = 8
    STATE_BYTES = 64

    def kinds(self):
        return ("destroy-return", "destroy-entry", "create-return", "create-entry")

    def function(self, kind):
        return self.CREATE_FUNCTION if kind.startswith("create") else self.DESTROY_FUNCTION

    def probe_offset(self, kind):
        return 0  # Existing profiles remain exact function-entry/return probes.

    def initial_state(self):
        return dict(
            created_entries=0,
            created_returns=0,
            destroy_entries=0,
            destroy_returns=0,
            errors=0,
            selected_object_captured=False,
            destroy_on_other_thread=False,
        )

    def instructions(self, kind):
        return _instructions(self.map_fd, self.threads_fd, self.owner[0], kind)

    def extra_maps(self):
        pass

    def create_threads_map(self):
        return self._keep(
            self._bpf(
                0, struct.pack("=IIIII", 1, self.THREAD_KEY_BYTES, self.THREAD_VALUE_BYTES, 64, 0)
            )
        )

    def __init__(self, current, *, thread_bound=False):
        super().__init__(current, thread_bound=thread_bound)
        self.cpus = _cpus()
        self.links = []

    def _bpf(self, command, raw):
        # Do not broaden the existing RM/device enforcement backend. Additional
        # UAPI is confined here to owned perf-link create/info, no pin/replace.
        if type(command) is int and command in {0, 1, 5}:
            return super()._bpf(command, raw)
        self._owned()
        check(type(command) is int and command in {15, 28})
        data = c.create_string_buffer(raw, len(raw))
        result = self.libc.syscall(
            c.c_long(self.bpf_number), c.c_int(command), c.byref(data), c.c_uint(len(raw))
        )
        check(result >= 0)
        if command == 15:
            check(struct.unpack_from("=I", data.raw, 4)[0] >= struct.unpack_from("=I", raw, 4)[0])
        return result

    def coverage(self):
        self._fresh()
        rows = self._coverage_rows()
        check(all(row["kernel_probe_missed"] == row["BPF_recursion_missed"] == 0 for row in rows))
        self._fresh()
        return rows

    def _coverage_rows(self):
        """Owned-FD metadata only; caller supplies current/miss admission policy.

        Diagnostic raw retention needs nonzero counters before rejecting a GAP.
        Existing coverage() retains its exact strict pre/post-current/zero policy.
        """
        self._owned()
        rows = []
        for program_fd, link_fd, kind, cookie in self.links:
            program = c.create_string_buffer(216)
            self._bpf(15, struct.pack("=IIQ", program_fd, 216, c.addressof(program)))
            prog = program.raw
            check(
                struct.unpack_from("=I", prog, 0)[0] == 2
                and struct.unpack_from("=I", prog, 48)[0] == os.getuid()
            )
            name, link = c.create_string_buffer(64), c.create_string_buffer(64)
            struct.pack_into("=QI", link, 24, c.addressof(name), 64)
            self._bpf(15, struct.pack("=IIQ", link_fd, 64, c.addressof(link)))
            data = link.raw
            link_type, identity, prog_id = struct.unpack_from("=III", data)
            expected_name = self.function(kind)[:-1]
            check(
                link_type == 7 and identity > 0 and prog_id == struct.unpack_from("=I", prog, 4)[0]
            )
            check(
                name.value == expected_name
                and struct.unpack_from("=I", data, 36)[0] == self.probe_offset(kind)
            )
            check(struct.unpack_from("=I", data, 16)[0] == (4 if kind.endswith("return") else 3))
            check(struct.unpack_from("=Q", data, 56)[0] == cookie)
            # Runtime instruction address at offset40 is NEVER returned/logged.
            rows.append(
                dict(
                    kind=kind,
                    link_id=identity,
                    program_id=prog_id,
                    program_tag=prog[8:16].hex(),
                    kernel_probe_missed=struct.unpack_from("=Q", data, 48)[0],
                    BPF_recursion_missed=struct.unpack_from("=Q", prog, 208)[0],
                )
            )
        check(len(rows) == len(self.kinds()))
        return rows

    def _fresh(self):
        self._owned()
        check(self.current() is None and _cpus() == self.cpus)

    def __enter__(self):
        self._owned()
        check(not self.started)
        self.started = True
        try:
            self._fresh()
            expected: dict[str, list[list[str]]] = {
                self.function(kind)[:-1].decode(): [] for kind in self.kinds()
            }
            with Path("/sys/kernel/tracing/available_filter_functions").open() as stream:
                for index, line in enumerate(stream):
                    check(index < 2_000_000 and len(line) < 4096)
                    fields = line.split()
                    if fields and fields[0] in expected:
                        expected[fields[0]].append(fields[1:])
            # Empty module selects core-kernel symbols exactly, not any module.
            # Existing NVIDIA/UVM profiles retain their exact module check.
            module = ["[" + self.KERNEL_MODULE + "]"] if self.KERNEL_MODULE else []
            check(all(value == [module] for value in expected.values()))
            pmu = int(Path("/sys/bus/event_source/devices/kprobe/type").read_text())
            check(0 < pmu < 2**31)
            check(
                Path("/sys/bus/event_source/devices/kprobe/format/retprobe").read_text().strip()
                == "config:0"
            )
            self.map_fd = self._keep(
                self._bpf(0, struct.pack("=IIIII", 2, 4, self.STATE_BYTES, 1, 0))
            )
            self.threads_fd = self.create_threads_map()
            self.extra_maps()
            for kind in self.kinds():
                self._fresh()
                raw = self.instructions(kind)
                program, license = c.create_string_buffer(raw), c.create_string_buffer(b"GPL\0")
                attr = struct.pack(
                    "=IIQQIIQII16s",
                    2,
                    len(raw) // 8,
                    c.addressof(program),
                    c.addressof(license),
                    0,
                    0,
                    0,
                    0,
                    0,
                    b"gp_uvm_life",
                )
                program_fd = self._keep(self._bpf(5, attr))
                symbol = c.create_string_buffer(self.function(kind))
                places = (
                    [(-1, self.owner[1])]
                    if kind.startswith("create")
                    # perf's local kprobe dispatch runs BPF before its CPU
                    # output filter. One global event is sufficient; opening
                    # one per CPU duplicates BPF callbacks, not coverage.
                    else [(self.cpus[0], -1)]
                )
                for cpu, pid in places:
                    self._fresh()
                    attr = bytearray(128)
                    struct.pack_into("=IIQ", attr, 0, pmu, 128, int(kind.endswith("return")))
                    struct.pack_into("=Q", attr, 40, 1)
                    struct.pack_into("=Q", attr, 56, c.addressof(symbol))
                    offset = self.probe_offset(kind)
                    check(type(offset) is int and 0 <= offset < 2**20 and offset % 4 == 0)
                    check(not kind.endswith("return") or offset == 0)
                    struct.pack_into("=Q", attr, 64, offset)
                    data = c.create_string_buffer(bytes(attr), len(attr))
                    fd = self.libc.syscall(
                        c.c_long(self.perf_number),
                        c.byref(data),
                        c.c_int(pid),
                        c.c_int(cpu),
                        c.c_int(-1),
                        c.c_ulong(8),
                    )
                    if fd < 0:
                        raise ValueError(
                            f"UVMLifecycleProbeRejected:perf_event_open:{c.get_errno()}"
                        )
                    fd = self._keep(fd)
                    self.events.append(fd)
                    cookie = len(self.links) + 1
                    link_fd = self._keep(
                        self._bpf(28, struct.pack("=IIIIQ", program_fd, fd, 41, 0, cookie))
                    )
                    self.links.append((program_fd, link_fd, kind, cookie))
                    fcntl.ioctl(fd, 0x2400, 0)
            check(self.state() == self.initial_state())
            self.baseline_coverage = self.coverage()
            return self
        except BaseException:
            self.close()
            raise

    def state(self):
        self._fresh()
        key, value = c.c_uint32(0), c.create_string_buffer(64)
        self._bpf(1, struct.pack("=IIQQQ", self.map_fd, 0, c.addressof(key), c.addressof(value), 0))
        raw = struct.unpack("=8Q", value.raw)
        self._fresh()
        # Never export the output-parameter pointer or selected object pointer.
        return dict(
            created_entries=raw[2],
            created_returns=raw[3],
            destroy_entries=raw[4],
            destroy_returns=raw[5],
            errors=raw[6],
            selected_object_captured=raw[1] != 0,
            destroy_on_other_thread=raw[7] != 0 and raw[7] != (self.owner[0] << 32 | self.owner[1]),
        )


def probe(*, boot_id, current):
    """Initialize one own empty UVM VA space; close on another thread, no GPU attach.

    No UVM mmap, GPU registration, RM root, memory/channel allocation, GPU
    program, reset or setter is permitted by this experiment's ioctl whitelist.
    """
    base_current, _, _ = _context(boot_id, current, driver=True)

    def original():
        base_current()
        check(Path("/sys/module/nvidia_uvm/version").read_text().strip() == "580.178.04")

    original()
    fd = None
    with _UVMTrace(original) as trace:
        check(len(trace.cpus) > 1)
        device = os.stat("/dev/nvidia-uvm", follow_symlinks=False)
        check(stat.S_ISCHR(device.st_mode) and device.st_uid == 0 and os.minor(device.st_rdev) == 0)
        # Do not accept a different character driver merely at the same path.
        with Path("/proc/devices").open() as stream:
            rows = [line.split() for line in stream if line.split()[-1:] == ["nvidia-uvm"]]
        check(rows == [[str(os.major(device.st_rdev)), "nvidia-uvm"]])
        try:
            original()
            fd = os.open("/dev/nvidia-uvm", os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW)
            opened = os.fstat(fd)
            check(
                (opened.st_dev, opened.st_ino, opened.st_rdev)
                == (device.st_dev, device.st_ino, device.st_rdev)
            )
            payload = bytearray(struct.pack("=QII", 0, 0xFFFFFFFF, 0))
            fcntl.ioctl(fd, 0x30000001, payload, True)  # UVM_INITIALIZE, flags0
            check(struct.unpack("=QII", payload) == (0, 0, 0))
            original()
            before = trace.state()
            check(
                before["created_entries"] == before["created_returns"] == 1
                and before["selected_object_captured"]
                and before["destroy_entries"] == before["destroy_returns"] == before["errors"] == 0
            )
            outcome = []
            custody: list[int | None]
            close_lock, custody = threading.Lock(), [fd]

            def close_once():
                with close_lock:
                    owned_fd, custody[0] = custody[0], None
                if owned_fd is None:
                    return False
                # Custody is consumed BEFORE close, including close errors.
                # A start interruption/fallback or late thread never retries
                # an FD number that the kernel might already have reused.
                os.close(owned_fd)
                return True

            def close_owned():
                pinned = False
                try:
                    # Only this disposable diagnostic thread is pinned. Prove
                    # global target dispatch on a CPU other than the perf anchor.
                    os.sched_setaffinity(0, {trace.cpus[-1]})
                    pinned = os.sched_getaffinity(0) == {trace.cpus[-1]}
                except OSError:
                    pass
                try:
                    closed = close_once()
                except OSError:
                    outcome.append(False)
                else:
                    outcome.append(pinned and closed)

            thread = threading.Thread(target=close_owned, name="own-uvm-close")
            try:
                fd = None  # Cooperating custody, not a new owner/adoption by thread ID.
                thread.start()
            except BaseException:
                close_once()  # Exactly once even if start was interrupted AFTER execution.
                raise
            thread.join(10)
            check(not thread.is_alive() and outcome == [True])
            original()
            result = trace.state()
            coverage = trace.coverage()
            check(coverage == trace.baseline_coverage)
            expected = dict(
                created_entries=1,
                created_returns=1,
                destroy_entries=1,
                destroy_returns=1,
                errors=0,
                selected_object_captured=True,
                destroy_on_other_thread=True,
            )
            if result != expected:
                # Only closed scalar counters/booleans, NEVER map pointers.
                detail = ",".join(str(result[k]) for k in expected)
                raise ValueError("UVMLifecycleProbeRejected:final_counts:" + detail)
        finally:
            if fd is not None:
                os.close(fd)
    original()
    return dict(
        profile=PROFILE,
        boot_id=boot_id,
        driver_version="580.178.04",
        **result,
        online_CPU_count=len(trace.cpus),
        own_trace_fds_closed=trace.closed,
        GPU_registered_or_program_executed=False,
        RM_clients_covered=False,
        actual_kernel_deferred_path_exercised=False,
        probe_miss_accounting_complete=True,
        coverage=coverage,
        perf_anchor_CPU=trace.cpus[0],
        close_thread_singleton_CPU=trace.cpus[-1],
        original_user_allocation_or_S1_or_central_acceptance=False,
        physical_or_release_or_settlement_authority=False,
    )
