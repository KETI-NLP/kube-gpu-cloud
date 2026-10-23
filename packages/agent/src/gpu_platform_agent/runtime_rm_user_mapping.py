"""Own one 16KiB sysmem CPU VMA, never GPU execution/return authority.

NVIDIA580.178.04 nvos.h, nv_escape.h and Unix NVOS33-with-FD wrapper.
All FDs/root/memory are born here; no caller FD, address, flag or handle input.
This component may run inside an already armed original observer's task window;
it does not create a source, observer, signature, allocation/fence fact or usage.
"""

import ctypes as c
import errno
import fcntl
import mmap
import os
import stat
import threading
from uuid import UUID

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_client_probe import (
    BAD,
    Attached,
    Device,
    Free,
    Gid,
    IdInfo,
    Infos,
    Root,
    Subdevice,
    _ioctl,
    _Session,
)
from gpu_platform_agent.runtime_rm_shared_probe import BYTES, _allocate, _register_fd

U, Q = c.c_uint32, c.c_uint64
CACHE_DEFAULT = 6 << 23  # escape.c initializes the caching type before MapMemory.
# nvos.h MAPPING bits16:15, DIRECT=1; mapping_cpu.c memMap_IMPL sets
# DIRECT after successful own sysmem memdescMap. Require the exact response,
# not a mask accepting arbitrary flags or the old incomplete cache-only value.
SYSMEM_MAP_FLAGS = CACHE_DEFAULT | (1 << 15)


class Map(c.Structure):
    _fields_ = [
        ("root", U),
        ("device", U),
        ("memory", U),
        ("offset", Q),
        ("length", Q),
        ("address", Q),
        ("status", U),
        ("flags", U),
    ]


class MapFD(c.Structure):
    _fields_ = [("params", Map), ("fd", c.c_int)]


class Unmap(c.Structure):
    _fields_ = [
        ("root", U),
        ("device", U),
        ("memory", U),
        ("address", Q),
        ("status", U),
        ("flags", U),
    ]


def abi():
    check(c.sizeof(c.c_void_p) == 8 and c.sizeof(c.c_int) == 4)
    check(c.sizeof(Map) == 48 and Map.offset.offset == 16 and Map.status.offset == 40)
    check(c.sizeof(MapFD) == 56 and MapFD.fd.offset == 48)
    check(c.sizeof(Unmap) == 32 and Unmap.address.offset == 16)
    return dict(Map=48, MapFD=56, Unmap=32, map_ioctl=0x4E, unmap_ioctl=0x4F, bytes=BYTES)


def _identity(fd):
    info = os.fstat(fd)
    check(stat.S_ISCHR(info.st_mode) and info.st_uid == 0)
    check(fcntl.fcntl(fd, fcntl.F_GETFD) & fcntl.FD_CLOEXEC)
    return info.st_dev, info.st_ino, info.st_rdev


def _call(fd, number, value):
    check(type(fd) is int and 0 <= fd < 2**31)
    check((number, type(value)) in {(0x4E, MapFD), (0x4F, Unmap)})
    result = fcntl.ioctl(fd, (3 << 30) | (c.sizeof(value) << 16) | (ord("F") << 8) | number, value)
    check(result == 0)


class OwnRMUserMapping:
    def __init__(self, gpu_uuid, current):
        abi()
        check(type(gpu_uuid) is str and gpu_uuid.startswith("GPU-") and callable(current))
        check(str(UUID(gpu_uuid[4:])) == gpu_uuid[4:])
        self.gpu_uuid, self.current = gpu_uuid, current
        self.owner = os.getpid(), threading.get_native_id()
        self._parameters = gpu_uuid, current, self.owner
        self.control_fd = self.gpu_fd = self.map_fd = self.session = None
        self._pins = {}
        self._root = self._unmap = self._mapping = self._uncertain_mapping = None
        self._unmap_intent = None
        self.started = self.closed = self.cleanup_failed = False
        self._clone_attempted = False  # One prospective clone; no new-wrapper retry.
        self.context_attempted = self.context_verified = self.mapped = False
        self.unprepared_attempted = self.unprepared_rejected = False
        self.VMA_close_completed = self.RM_unmap_completed = False

    def __repr__(self):
        return "<OwnRMUserMapping private owned resources>"

    def _owned(self):
        check(self.owner == (os.getpid(), threading.get_native_id()))
        check((self.gpu_uuid, self.current, self.owner) == self._parameters)

    def _fd(self, name):
        fd, identity = self._pins[name]
        check(getattr(self, name) == fd and _identity(fd) == identity)
        return fd

    def _fresh(self):
        self._owned()
        check(self.started and not self.closed)
        if self.session is not None:
            check(self.session.fd == self.control_fd and self.session.current is self._callback)
            # _Session retains a validated original root BEFORE post-io current().
            if self._root is None and self.session.root:
                self._root = self.session.root
            check(self.session.root == (self._root or 0))
        state = self.control_fd, self.gpu_fd, self.map_fd, self._root, self.session
        check(self.current() is None)
        self._owned()
        check(self.started and not self.closed)
        check(state == (self.control_fd, self.gpu_fd, self.map_fd, self._root, self.session))
        check((None if self._unmap is None else bytes(self._unmap)) == self._unmap_intent)
        if self.session is not None:
            check(self.session.root == (self._root or 0))
            check(self.session.fd == self.control_fd and self.session.current is self._callback)
        for name in self._pins:
            self._fd(name)

    def _open(self, name, path, minor):
        self._fresh()
        fd = os.open(path, os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC)
        setattr(self, name, fd)  # Own exact open before metadata/current failure.
        check(type(fd) is int and 0 <= fd < 2**31)
        check(all(fd != row[0] for row in self._pins.values()))
        identity = _identity(fd)
        check(os.major(identity[2]) == 195 and os.minor(identity[2]) == minor)
        self._pins[name] = fd, identity
        self._fresh()

    def __enter__(self):
        self._owned()
        check(not self.started and not self.closed)
        self.started = True
        try:
            self._open("control_fd", "/dev/nvidiactl", 255)
            self._open("gpu_fd", "/dev/nvidia0", 0)
            _register_fd(self.gpu_fd, self.control_fd, self._fresh)
            self._callback = self._fresh
            self.session = s = _Session(self.control_fd, self._callback)
            s.alloc(0, 0, 0x41, Root())
            attached = Attached()
            attached.ids[:] = [BAD] * 32
            s.get(s.root, 0x201, attached)
            check(attached.ids[0] != BAD and list(attached.ids[1:]) == [BAD] * 31)
            info = IdInfo(attached.ids[0])
            s.get(s.root, 0x205, info)
            check(
                info.id == attached.ids[0] and info.device == info.subdevice == info.instance == 0
            )
            s.alloc(s.root, 0x1001, 0x80, Device(0, va_mode=2))
            s.alloc(0x1001, 0x1002, 0x2080, Subdevice(0))
            gid = Gid()
            s.get(0x1002, 0x2080014A, gid)
            check(gid.index == gid.flags == 0 and 0 < gid.length <= 256)
            check(bytes(gid.data[: gid.length]).rstrip(b"\0").decode("ascii") == self.gpu_uuid)
            mode = Infos()
            mode.count, mode.rows[0].index, mode.rows[0].data = 1, 0x2A, BAD
            s.get(0x1002, 0x20800102, mode)
            check(mode.count == 1 and mode.rows[0].index == 0x2A and mode.rows[0].data in (0, 2))
            _allocate(self.gpu_fd, self._root, self._fresh)
            # A NEW control-device file receives the sysmem mmap context. Never
            # reuse a pre-arm actor file or use /dev/nvidia0 BAR/engine mappings.
            self._open("map_fd", "/dev/nvidiactl", 255)
            self.unprepared_attempted = True
            try:
                self._mapping = mmap.mmap(
                    self._fd("map_fd"), BYTES, flags=mmap.MAP_SHARED, prot=mmap.PROT_READ, offset=0
                )
            except OSError as error:
                # A distinct fixed negative action on this fresh context-less
                # file. Only known EINVAL permits preparing a new RM context.
                check(error.errno == errno.EINVAL)
            else:
                # Retain an unexpected successful VMA for original cleanup;
                # never call it a validated mapping or proceed to MAP_MEMORY.
                raise ValueError("OwnRMUnpreparedMappingUnexpectedlyAccepted")
            self._fresh()
            self.unprepared_rejected = True
            self.context_attempted = True  # Consume before unknown ioctl outcome.
            value = MapFD(Map(self._root, 0x1001, 0x1003, 0, BYTES, 0, BAD, 0), self.map_fd)
            _call(self.control_fd, 0x4E, value)
            p = value.params
            actual = (p.root, p.device, p.memory, p.offset, p.length, p.status, p.flags, value.fd)
            expected = (self._root, 0x1001, 0x1003, 0, BYTES, 0, SYSMEM_MAP_FLAGS, self.map_fd)
            fields = ("root", "device", "memory", "offset", "length", "status", "flags", "fd")
            changed = tuple(
                name
                for name, got, want in zip(fields, actual, expected, strict=True)
                if got != want
            )
            if changed:
                # Only public status/flags and fixed field NAMES. Never expose
                # actual/expected handles, FDs, offsets, lengths or RM token.
                # This diagnostic must not weaken the gate or retry the ioctl.
                raise ValueError(
                    f"OwnRMMapReadbackRejected:status={p.status:08x}:flags={p.flags:08x}:"
                    f"fields={','.join(changed)}"
                )
            # The RM token is private, NOT the later userspace mmap address.
            self._unmap = Unmap(self._root, 0x1001, 0x1003, p.address, BAD, p.flags)
            self._unmap_intent = bytes(self._unmap)
            self._fresh()
            self.context_verified = True
            self._mapping = mmap.mmap(
                self._fd("map_fd"), BYTES, flags=mmap.MAP_SHARED, prot=mmap.PROT_READ, offset=0
            )
            check(len(self._mapping) == BYTES)  # Do not read/write/fault the data.
            self._fresh()
            self.mapped = True
            return self
        except BaseException:
            self.close()
            raise

    def close(self):
        self._owned()
        if self.closed:
            return
        self.closed = True  # No retry/reentrant cleanup, even after response loss.
        errors = []
        mapping, self._mapping = self._mapping, None
        if mapping is not None:
            try:
                mapping.close()
                self.VMA_close_completed = True
            except BaseException as error:
                self._uncertain_mapping = mapping  # No implicit GC retry now.
                errors.append(error)
        value, self._unmap = self._unmap, None
        intent, self._unmap_intent = self._unmap_intent, None
        if value is not None:
            try:
                check(bytes(value) == intent)
                before = value.root, value.device, value.memory, value.address, value.flags
                _call(self._fd("control_fd"), 0x4F, value)
                check(
                    value.status == 0
                    and before
                    == (value.root, value.device, value.memory, value.address, value.flags)
                )
                self.RM_unmap_completed = True
            except BaseException as error:
                errors.append(error)
        # Context file closes before original root; partial/unknown map outcomes
        # are contained by these already-owned resources, never rediscovered.
        for name in ("map_fd", "root", "gpu_fd", "control_fd"):
            try:
                if name == "root":
                    root, self._root = self._root, None
                    if self.session is not None:
                        self.session.root = 0
                    if root:
                        value = Free(root, 0, root, BAD)
                        _ioctl(self._fd("control_fd"), 0x29, value)
                        check((value.root, value.parent, value.object) == (root, 0, root))
                else:
                    fd = getattr(self, name)
                    if fd is not None:
                        if name in self._pins:
                            self._fd(name)  # Never close a replaced identity.
                        setattr(self, name, None)  # Consume BEFORE close IO.
                        self._pins.pop(name, None)
                        os.close(fd)
            except BaseException as error:
                errors.append(error)
        self.cleanup_failed = bool(errors)
        if errors:
            raise RuntimeError("OwnRMUserMappingCleanupIncomplete") from None

    def __exit__(self, *_):
        self.close()

    def report(self):
        self._owned()
        check(self.closed and not self.cleanup_failed and self.mapped)
        check(self.VMA_close_completed and self.RM_unmap_completed)
        check(self.unprepared_rejected)
        return dict(
            profile="own-rm-sysmem-CPU-VMA/v1",
            ABI=abi(),
            original_post_open_resources_only=True,
            unprepared_mmap_rejected_with_EINVAL=True,
            mapped_without_data_access=True,
            owned_VMA_RM_context_root_FDs_closed=True,
            GPU_VA_or_channel_or_compute=False,
            whole_return_or_fence_or_accounting_authority=False,
        )
