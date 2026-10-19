"""Pinned NVIDIA 580.178.04 RM user-client census candidate, NOT authority.

No compute/graphics/MPS union and no automatic fallback from NVML ALL. Creates
only its own temporary root/device/subdevice metadata handles (explicit-only
VA spaces), issues a closed GET whitelist and frees its own root. No channels,
VASpace/memory allocation, reset, policy setters, claims, facts or accounting.

ABI/semantics: NVIDIA open-gpu-kernel-modules tag 580.178.04, MIT, nvos.h,
class/cl0080.h, class/cl2080.h, ctrl0000gpu.h, ctrl2080gpu.h, gpu_rmapi.c.
GET_PIDS(Subdevice) includes context-less Subdevice user clients, but excludes internal
and kernel clients. Saturation, MIG, PID churn or incomplete readback reject.
This diagnostic alone never proves global quiescence or physical return.
"""

import ctypes as c
import fcntl
import os
import re
import stat
import threading
from pathlib import Path
from uuid import UUID

PROFILE = "gpu-platform-rm-user-client-probe/v1"
ABI_DRIVER = "580.178.04"
U, Q = c.c_uint32, c.c_uint64
BAD = 0xFFFFFFFF


def check(value):
    if not value:
        raise ValueError("RMClientProbeRejected")


class Alloc(c.Structure):
    _fields_ = [
        ("root", U),
        ("parent", U),
        ("new", U),
        ("klass", U),
        ("params", Q),
        ("size", U),
        ("status", U),
    ]


class Control(c.Structure):
    _fields_ = [
        ("root", U),
        ("object", U),
        ("cmd", U),
        ("flags", U),
        ("params", Q),
        ("size", U),
        ("status", U),
    ]


class Free(c.Structure):
    _fields_ = [("root", U), ("parent", U), ("object", U), ("status", U)]


class Root(c.Structure):
    _fields_ = [("client", U), ("pid", U), ("name", c.c_char * 100), ("os_pid", Q)]


class Device(c.Structure):
    _fields_ = [
        ("id", U),
        ("share", U),
        ("target_client", U),
        ("target_device", U),
        ("flags", U),
        ("va_size", Q),
        ("va_start", Q),
        ("va_limit", Q),
        ("va_mode", U),
    ]


class Subdevice(c.Structure):
    _fields_ = [("id", U)]


class Attached(c.Structure):
    _fields_ = [("ids", U * 32)]


class IdInfo(c.Structure):
    _fields_ = [
        ("id", U),
        ("flags", U),
        ("device", U),
        ("subdevice", U),
        ("sli", U),
        ("board", U),
        ("instance", U),
        ("numa", c.c_int32),
    ]


class Gid(c.Structure):
    _fields_ = [("index", U), ("flags", U), ("length", U), ("data", c.c_ubyte * 256)]


class Info(c.Structure):
    _fields_ = [("index", U), ("data", U)]


class Infos(c.Structure):
    _fields_ = [("count", U), ("rows", Info * 70)]


class Pids(c.Structure):
    _fields_ = [("id_type", U), ("id", U), ("count", U), ("pids", U * 950)]


class PidInfo(c.Structure):
    _fields_ = [
        ("pid", U),
        ("index", U),
        ("result", U),
        ("memory", Q * 6),
        ("compute_instance", U),
        ("gpu_instance", U),
    ]


class PidInfos(c.Structure):
    _fields_ = [("count", U), ("rows", PidInfo * 200)]


def abi():
    expected = [
        (Alloc, 32),
        (Control, 32),
        (Free, 16),
        (Root, 120),
        (Device, 56),
        (Subdevice, 4),
        (Attached, 128),
        (IdInfo, 32),
        (Gid, 268),
        (Info, 8),
        (Infos, 564),
        (Pids, 3812),
        (PidInfo, 72),
        (PidInfos, 14408),
    ]
    check(c.sizeof(c.c_void_p) == 8)
    check(all(c.sizeof(kind) == size for kind, size in expected))
    check(Alloc.params.offset == Control.params.offset == 16)
    check(Device.va_size.offset == 24 and PidInfo.memory.offset == 16)
    check(PidInfos.rows.offset == 8 and Root.os_pid.offset == 112)
    return {kind.__name__: size for kind, size in expected}


def _ioctl(fd, number, value):
    check((number, type(value)) in {(0x2B, Alloc), (0x2A, Control), (0x29, Free)})
    request = (3 << 30) | (c.sizeof(value) << 16) | (ord("F") << 8) | number
    fcntl.ioctl(fd, request, value)
    if value.status != 0:
        # Public API numbers/status only, never pointer values or caller data.
        operation = (
            value.klass if type(value) is Alloc else value.cmd if type(value) is Control else 0
        )
        raise ValueError(
            f"RMClientProbeStatusRejected:{number:02x}:{operation:08x}:{value.status:08x}"
        )


def _birth(pid):
    with open(f"/proc/{pid}/stat", "rb") as stream:
        value = stream.read(65537)
    check(len(value) <= 65536 and value.startswith(str(pid).encode() + b" ("))
    fields = value.rpartition(b") ")[2].split()
    check(len(fields) >= 20 and fields[19].isdigit())
    return int(fields[19])


class _Session:
    def __init__(self, fd, current):
        self.fd, self.current, self.root = fd, current, 0

    def alloc(self, parent, new, klass, body):
        check(klass in (0x41, 0x80, 0x2080))
        check(
            (klass == 0x41 and not self.root and parent == new == 0)
            or (klass == 0x80 and parent == self.root and new == 0x1001)
            or (klass == 0x2080 and parent == 0x1001 and new == 0x1002)
        )
        self.current()
        value = Alloc(self.root, parent, new, klass, c.addressof(body), c.sizeof(body), BAD)
        _ioctl(self.fd, 0x2B, value)
        check(value.root == self.root and value.parent == parent and value.klass == klass)
        check(value.params == c.addressof(body) and value.size == c.sizeof(body))
        if klass == 0x41:
            check(value.new not in (0, 0x1001, 0x1002))
            self.root = value.new  # Retain cleanup BEFORE the next current check.
        else:
            check(value.new == new)
        self.current()

    def get(self, obj, command, body):
        allowed = {
            0x201: (Attached, self.root),
            0x205: (IdInfo, self.root),
            0x2080014A: (Gid, 0x1002),
            0x20800102: (Infos, 0x1002),
            0x2080018D: (Pids, 0x1002),
            0x2080018E: (PidInfos, 0x1002),
        }
        check(self.root and allowed.get(command) == (type(body), obj))
        if command == 0x2080018D:
            # Public R580 ioctl dispatch is NOT the generic Device-class helper.
            # Keep the supported v1 Subdevice request exact, never a fallback.
            check(body.id_type == 0 and body.id == 0x2080 and body.count == 950)
            check(all(pid == 0 for pid in body.pids))
        self.current()
        value = Control(self.root, obj, command, 0, c.addressof(body), c.sizeof(body), BAD)
        _ioctl(self.fd, 0x2A, value)
        check(
            value.root == self.root
            and value.object == obj
            and value.cmd == command
            and value.flags == 0
            and value.params == c.addressof(body)
            and value.size == c.sizeof(body)
        )
        self.current()

    def pids(self):
        value = Pids(0, 0x2080, 950)
        self.get(0x1002, 0x2080018D, value)
        check(value.id_type == 0 and value.id == 0x2080 and 0 < value.count < 950)
        pids = list(value.pids[: value.count])
        check(len(pids) == len(set(pids)) and all(0 < p < 2**31 for p in pids))
        check(os.getpid() in pids)  # Our own subdevice must be visible.
        return sorted(pids)

    def close(self):
        if self.root:
            # SAME own root only; cleanup is not conditional on renewed access.
            value = Free(self.root, 0, self.root, BAD)
            _ioctl(self.fd, 0x29, value)
            check(value.root == self.root and value.parent == 0 and value.object == self.root)
            self.root = 0


def probe(*, boot_id, driver_version, gpu_uuid, current):
    """Candidate diagnostic for this ABI/single unpartitioned GPU, no release bit.

    current must re-read existing permission/target context; no cached positive
    return is accepted. A new invocation is a NEW observation, never recovery
    of an earlier session, client, allocation or missing signed source history.
    """
    check(type(boot_id) is str and str(UUID(boot_id)) == boot_id)
    check(driver_version == ABI_DRIVER and callable(current))
    check(type(gpu_uuid) is str and gpu_uuid.startswith("GPU-"))
    check(str(UUID(gpu_uuid[4:])) == gpu_uuid[4:])
    check(os.getuid() == os.geteuid() == os.getgid() == 0)
    sizes = abi()
    pid, thread = os.getpid(), threading.get_native_id()

    def original():
        check(os.getpid() == pid and threading.get_native_id() == thread)
        check(current() is None)
        check(Path("/proc/sys/kernel/random/boot_id").read_text().strip() == boot_id)
        version = Path("/proc/driver/nvidia/version").read_text()
        check(re.search(r"\b" + re.escape(driver_version) + r"\b", version))
        check(os.stat("/proc/self/ns/pid").st_ino == os.stat("/proc/1/ns/pid").st_ino)

    original()
    fd = os.open("/dev/nvidiactl", os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW)
    session = _Session(fd, original)
    gpu_fd = None
    try:
        device_stat = os.fstat(fd)
        check(
            stat.S_ISCHR(device_stat.st_mode)
            and device_stat.st_uid == 0
            and os.major(device_stat.st_rdev) == 195
            and os.minor(device_stat.st_rdev) == 255
        )
        session.alloc(0, 0, 0x41, Root())
        attached = Attached()
        attached.ids[:] = [BAD] * 32
        session.get(session.root, 0x201, attached)
        ids = list(attached.ids)
        check(ids[0] != BAD and ids[1:] == [BAD] * 31)
        info = IdInfo(ids[0])
        session.get(session.root, 0x205, info)
        check(info.id == ids[0] and info.device == info.subdevice == info.instance == 0)
        # The vendor's osIsGpuAccessible checks a CURRENT open GPU file, not
        # root uid alone. Open the pinned single-GPU node normally; never
        # bypass cgroup/DAC checks or attach an unrelated GPU to this FD.
        gpu_fd = os.open("/dev/nvidia0", os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW)
        gpu_stat = os.fstat(gpu_fd)
        check(
            gpu_fd != fd
            and stat.S_ISCHR(gpu_stat.st_mode)
            and gpu_stat.st_uid == 0
            and os.major(gpu_stat.st_rdev) == 195
            and os.minor(gpu_stat.st_rdev) == 0
        )
        # Explicit VA spaces only: no implicit VA/channel/memory allocations.
        session.alloc(session.root, 0x1001, 0x80, Device(info.device, va_mode=2))
        session.alloc(0x1001, 0x1002, 0x2080, Subdevice(info.subdevice))
        gid = Gid()
        session.get(0x1002, 0x2080014A, gid)
        check(gid.index == gid.flags == 0 and 0 < gid.length <= 256)
        check(bytes(gid.data[: gid.length]).rstrip(b"\0").decode("ascii") == gpu_uuid)
        mode = Infos()
        mode.count, mode.rows[0].index, mode.rows[0].data = 1, 0x2A, BAD
        session.get(0x1002, 0x20800102, mode)
        # Positive driver mode: MIG unsupported(0) or disabled(2). An API
        # failure/unknown/pending mode is NOT converted into no partitioning.
        check(mode.count == 1 and mode.rows[0].index == 0x2A and mode.rows[0].data in (0, 2))
        pids = session.pids()
        births = {p: _birth(p) for p in pids}
        rows = []
        for start in range(0, len(pids), 200):
            batch = pids[start : start + 200]
            values = PidInfos()
            values.count = len(batch)
            for row, p in zip(values.rows, batch, strict=False):
                row.pid, row.index, row.result = p, 0, BAD
            session.get(0x1002, 0x2080018E, values)
            check(values.count == len(batch))
            for row, p in zip(values.rows[: values.count], batch, strict=True):
                check(row.pid == p and row.index == row.result == 0)
                check(row.compute_instance == row.gpu_instance == BAD)
                check(all(v != 2**64 - 1 for v in row.memory))
                rows.append(dict(pid=p, memory=list(row.memory), start_ticks=births[p]))
        check(session.pids() == pids and {p: _birth(p) for p in pids} == births)
        check(os.fstat(fd) == device_stat)
        check(os.fstat(gpu_fd) == gpu_stat)
        original()
    finally:
        try:
            session.close()
        finally:
            try:
                if gpu_fd is not None:
                    os.close(gpu_fd)
            finally:
                os.close(fd)
    original()
    return dict(
        profile=PROFILE,
        boot_id=boot_id,
        driver_version=driver_version,
        gpu_uuid=gpu_uuid,
        ABI=sizes,
        query_class=0x2080,
        observer_pid=pid,
        user_clients=rows,
        MIG_mode=mode.rows[0].data,
        internal_kernel_clients_included=False,
        metadata_session_closed=True,
        physical_or_execution_or_accounting_authority=False,
    )
