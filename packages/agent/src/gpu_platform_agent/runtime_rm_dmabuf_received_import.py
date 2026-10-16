"""Trusted original child only: import its verified received FD into a NEW root.

No authority or public input. The closed recipient validates SCM_RIGHTS metadata
BEFORE constructing this object. No inherited/exporter's session is adopted.
One own root is the cleanup container even after an ambiguous import response.
"""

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
from gpu_platform_agent.runtime_rm_dmabuf_import import _allocate_import
from gpu_platform_agent.runtime_rm_dmabuf_references import _identity


class ReceivedDMABufImport:
    def __init__(self, fd, identity, gpu_uuid, current):
        check(type(fd) is int and 0 <= fd < 2**31 and callable(current))
        check(
            type(identity) is tuple
            and len(identity) == 3
            and all(type(v) is int and v >= 0 for v in identity)
            and identity[2] == 16384
        )
        check(type(gpu_uuid) is str and gpu_uuid.startswith("GPU-"))
        check(str(UUID(gpu_uuid[4:])) == gpu_uuid[4:])
        self.fd, self.identity, self.gpu_uuid, self.current = fd, identity, gpu_uuid, current
        self.owner = os.getpid(), threading.get_native_id()
        self.control_fd = self.gpu_fd = self.session = None
        self.root_identity = None
        self.started = self.attempted = self.created = self.closed = self.cleanup_failed = False
        self._fresh()
        check(_identity(fd) == identity)

    def _fresh(self):
        check(self.owner == (os.getpid(), threading.get_native_id()))
        check(self.current() is None)
        check(self.owner == (os.getpid(), threading.get_native_id()))
        if self.session is not None:
            check(
                self.session.fd == self.control_fd and self.session.current is self._session_current
            )
            check(self.root_identity is None or self.session.root == self.root_identity)

    def _device(self, path, minor):
        self._fresh()
        fd = os.open(path, os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC)
        # Retain the exact known open BEFORE metadata/current checks.
        if minor == 255:
            self.control_fd = fd
        else:
            self.gpu_fd = fd
        info = os.fstat(fd)
        check(stat.S_ISCHR(info.st_mode) and info.st_uid == 0)
        check(os.major(info.st_rdev) == 195 and os.minor(info.st_rdev) == minor)
        self._fresh()
        return fd

    def __enter__(self):
        check(self.owner == (os.getpid(), threading.get_native_id()))
        check(not self.started and not self.closed)
        self.started = True
        self._fresh()
        check(_identity(self.fd) == self.identity)
        try:
            self._device("/dev/nvidiactl", 255)
            self._device("/dev/nvidia0", 0)
            self._session_current = self._fresh
            self.session = s = _Session(self.control_fd, self._session_current)
            s.alloc(0, 0, 0x41, Root())
            self.root_identity = s.root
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
            check(_identity(self.fd) == self.identity)
            self.attempted = True
            _allocate_import(self.control_fd, s.root, self.fd, self._fresh)
            self._fresh()
            self.created = True
            return self
        except BaseException:
            self.close()
            raise

    def close(self):
        check(self.owner == (os.getpid(), threading.get_native_id()))
        if self.closed:
            return
        errors = []
        if self.session is not None:
            root = self.root_identity if self.root_identity is not None else self.session.root
            self.root_identity, self.session.root = None, 0
            if root:
                try:
                    value = Free(root, 0, root, BAD)
                    _ioctl(self.control_fd, 0x29, value)
                    check((value.root, value.parent, value.object) == (root, 0, root))
                except BaseException as error:
                    errors.append(error)
        for name in ("gpu_fd", "control_fd"):
            owned = getattr(self, name)
            setattr(self, name, None)
            if owned is not None:
                try:
                    os.close(owned)
                except BaseException as error:
                    errors.append(error)
        self.closed = True
        self.cleanup_failed = bool(errors)
        if errors:
            raise RuntimeError("ReceivedDMABufImportCleanupIncomplete") from errors[0]

    def __exit__(self, *_):
        self.close()
