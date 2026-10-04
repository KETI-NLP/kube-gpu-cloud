"""Transient non-TTY shim fd0/1/2, never custody/authority or global dup2."""

import fcntl
import os
import stat
import threading
from contextlib import ExitStack, contextmanager


class CRIStdioError(ValueError):
    def __init__(self):
        super().__init__("RuntimeCRIStdioRejected")


def check(value):
    if not value:
        raise CRIStdioError()


def identity(fd, index):
    check(type(fd) is int and fd >= 0)
    info, flags = os.fstat(fd), fcntl.fcntl(fd, fcntl.F_GETFL)
    check(not flags & os.O_PATH and not os.isatty(fd))
    check(
        stat.S_ISREG(info.st_mode)
        or stat.S_ISFIFO(info.st_mode)
        or stat.S_ISSOCK(info.st_mode)
        or stat.S_ISCHR(info.st_mode)
        and info.st_rdev == os.makedev(1, 3)
    )
    access = flags & os.O_ACCMODE
    check(access != (os.O_WRONLY if index == 0 else os.O_RDONLY))
    return info.st_dev, info.st_ino, info.st_mode, info.st_rdev, flags


class _Stdio:
    def __init__(self, native, fds, stack):
        check(type(fds) is tuple and len(fds) == 3)
        self.native = native
        self.pid, self.thread = os.getpid(), threading.get_ident()
        # Validate ALL originals before dup may fill another closed fd slot.
        before = tuple(identity(fd, i) for i, fd in enumerate(fds))
        duplicates = []
        for index, fd in enumerate(fds):
            duplicate = os.dup(fd)
            stack.callback(os.close, duplicate)
            check(identity(duplicate, index) == before[index])
            duplicates.append(duplicate)
        self.fds = tuple(duplicates)
        self.identities = tuple(identity(fd, i) for i, fd in enumerate(self.fds))

    def descriptors(self, native):
        check(native is self.native and os.getpid() == self.pid)
        check(threading.get_ident() == self.thread)
        check(tuple(identity(fd, i) for i, fd in enumerate(self.fds)) == self.identities)
        return self.fds


@contextmanager
def borrow_stdio(fds):
    """Capture caller I/O BEFORE opening internal receipt/socket descriptors."""
    try:
        with ExitStack() as stack:
            value = _Stdio(None, fds, stack)
            yield value.descriptors(None)
    except Exception:
        raise CRIStdioError() from None


@contextmanager
def bind_stdio(native, fds):
    """Trusted local transport only, inside the ORIGINAL runtime lease.

    Duplicate caller-owned fds so only our copies close; never change fd0/1/2
    of the persistent owner. Context-local values cannot bleed between threads.
    Received handles are I/O only: no GPU/control device, TTY or extra handles.
    Nothing is included in bootstrap/custody or replayed from a prior Create.
    """
    from gpu_platform_agent.scoped_runc import ScopedRunc

    token = None
    try:
        check(type(native) is ScopedRunc and native.cri is not None)
        check(native._cri_stdio.get() is None)
        with ExitStack() as stack:
            value = _Stdio(native, fds, stack)
            token = native._cri_stdio.set(value)
            try:
                yield
            finally:
                native._cri_stdio.reset(token)
    except Exception:
        raise CRIStdioError() from None


def bound_descriptors(native):
    value = native._cri_stdio.get()
    if value is None:
        return None  # Existing in-process shim inheritance remains unchanged.
    check(type(value) is _Stdio)
    return value.descriptors(native)
