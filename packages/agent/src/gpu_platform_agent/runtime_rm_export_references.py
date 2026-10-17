"""Own public RM export/import references, NOT Linux DMA-BUF or authority.

NVIDIA580 ctrl0000unix.h: export24/import20 and Control32. The kernel expects
an already opened own nvidiactl FD, NOT an output FD/EMPTY_FD library shortcut.
Only the probe's new memory0x1003/device0x1001; no foreign FD/handle or retry.
"""

import ctypes as c
import fcntl
import os
import threading
from typing import cast

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_client_probe import BAD, Control, _ioctl, _Session

U = c.c_uint32


class Object(c.Structure):
    _fields_ = [("kind", U), ("device", U), ("parent", U), ("handle", U)]


class Export(c.Structure):
    _fields_ = [("object", Object), ("fd", c.c_int32), ("flags", U)]


class Import(c.Structure):
    _fields_ = [("fd", c.c_int32), ("object", Object)]


def abi():
    check(c.sizeof(Object) == 16 and Object.device.offset == 4)
    check(c.sizeof(Export) == 24 and Export.fd.offset == 16 and Export.flags.offset == 20)
    check(c.sizeof(Import) == 20 and Import.object.offset == 4 and c.sizeof(Control) == 32)
    return dict(Object=16, Export=24, Import=20, Control=32)


def _control(session, command, body):
    check(type(session) is _Session and type(session.root) is int and 0 < session.root < 2**32)
    check((command, type(body)) in {(0x3D05, Export), (0x3D06, Import)})
    check(
        (body.object.kind, body.object.device, body.object.parent, body.object.handle)
        == (1, 0x1001, 0x1001, 0x1003)
    )
    check(body.fd >= 0 and (type(body) is not Export or body.flags == 0))
    before = bytes(body)
    root, fd, current = session.root, session.fd, session.current
    check(current() is None and (session.root, session.fd, session.current) == (root, fd, current))
    value = Control(root, root, command, 0, c.addressof(body), c.sizeof(body), BAD)
    expected = (value.root, value.object, value.cmd, value.flags, value.params, value.size)
    _ioctl(fd, 0x2A, value)
    check(
        (value.root, value.object, value.cmd, value.flags, value.params, value.size) == expected
        and value.status == 0
        and bytes(body) == before
    )
    check(current() is None and (session.root, session.fd, session.current) == (root, fd, current))


class _OwnReferenceFDs:
    """Original session/owner and consume-before-close pair, no FD discovery."""

    def __init__(self, source, destination, gpu_fd):
        abi()
        check(type(source) is type(destination) is _Session and source is not destination)
        check(source.fd == destination.fd and source.current is destination.current)
        check(callable(source.current))
        check(
            all(type(v) is int and 0 <= v < 2**31 for v in (source.fd, gpu_fd))
            and source.fd != gpu_fd
        )
        check(
            all(type(v) is int and 0 < v < 2**32 for v in (source.root, destination.root))
            and source.root != destination.root
        )
        self.source, self.destination = source, destination
        self.control_fd, self.gpu_fd = source.fd, gpu_fd
        self.source_root, self.destination_root = source.root, destination.root
        self.current = source.current
        self.owner = (os.getpid(), threading.get_native_id())
        self.original = self.duplicate = None
        self.cleanup_failed = False
        self.started = self.closed = self.dup_completed = False

    def _owned(self):
        check(self.owner == (os.getpid(), threading.get_native_id()))

    def _bound(self):
        self._owned()
        check(self.source.fd == self.destination.fd == self.control_fd)
        check(self.source.current is self.destination.current is self.current)

    def _duplicate_original(self):
        fd = self.original
        duplicate = fcntl.fcntl(cast(int, fd), fcntl.F_DUPFD_CLOEXEC, 0)
        check(
            type(duplicate) is int
            and duplicate >= 0
            and duplicate not in {fd, self.control_fd, self.gpu_fd}
        )
        self.duplicate = duplicate
        check(fcntl.fcntl(duplicate, fcntl.F_GETFD) & fcntl.FD_CLOEXEC)
        check(self.current() is None)
        self.dup_completed = True

    def _close(self, name):
        self._owned()
        check(name in {"original", "duplicate"})
        fd = getattr(self, name)
        setattr(self, name, None)
        if fd is not None:
            try:
                os.close(fd)
            except BaseException:
                self.cleanup_failed = True
                raise

    def close_original(self):
        self._close("original")

    def close_duplicate(self):
        self._close("duplicate")

    def close(self):
        self._owned()
        if self.closed:
            return
        try:
            self.close_original()
        finally:
            try:
                self.close_duplicate()
            finally:
                self.closed = True

    def __exit__(self, *_):
        self.close()


class OwnExportReferences(_OwnReferenceFDs):
    """One original open/export/import/dup; consume each FD before close IO."""

    def __init__(self, source, destination, gpu_fd):
        super().__init__(source, destination, gpu_fd)
        self.exported = self.import_attempted = self.imported = False

    def __enter__(self):
        self._bound()
        check(not self.started and not self.closed)
        self.started = True
        try:
            check(
                self.current() is None
                and self.source.root == self.source_root
                and self.destination.root == self.destination_root
            )
            from gpu_platform_agent.runtime_rm_shared_probe import _device

            fd = _device("/dev/nvidiactl", 255)
            check(type(fd) is int and fd >= 0 and fd not in {self.control_fd, self.gpu_fd})
            self.original = fd
            check(fcntl.fcntl(fd, fcntl.F_GETFD) & fcntl.FD_CLOEXEC)
            check(self.current() is None)
            _control(self.source, 0x3D05, Export(Object(1, 0x1001, 0x1001, 0x1003), fd, 0))
            self.exported = True
            self._duplicate_original()
            return self
        except BaseException:
            self.close()
            raise

    def import_once(self):
        self._bound()
        check(self.started and self.exported and not self.closed and not self.import_attempted)
        self.import_attempted = True
        check(self.destination.root == self.destination_root and self.original is not None)
        _control(self.destination, 0x3D06, Import(self.original, Object(1, 0x1001, 0x1001, 0x1003)))
        self.imported = True

    def report(self):
        self._owned()
        check(
            self.closed
            and self.original is self.duplicate is None
            and self.exported
            and self.imported
            and self.dup_completed
            and not self.cleanup_failed
        )
        return dict(
            profile="own-rm-export-import-references/v1",
            ABI=abi(),
            exported=True,
            imported=True,
            own_duplicate_syscall_completed=True,
            owned_reference_FDs_closed=True,
            Linux_DMA_BUF=False,
            whole_return_or_accounting_or_execution_authority=False,
        )
