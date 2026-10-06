"""Original PID1 cgroup namespace view for trusted installation, NOT authority.

A private Pod cgroup namespace can render host PID1's path with '..'. Never
normalize that into a grant or weaken ShimIdentity. Enter only the independently
approved ORIGINAL kernel namespace, using held FDs, and restore the same thread.
No cgroup writes, mount/PID/user/net namespace entry, unit, journal or execution.
Initialize before spawning service workers; close them before leaving the view.
"""

import fcntl
import hashlib
import os
import stat
import threading
from dataclasses import dataclass

from gpu_platform_evidence.node_observation import sha, uuid

CLONE_NEWCGROUP = 0x02000000
NS_GET_NSTYPE = 0xB703


class CgroupViewError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalCgroupViewRejected")


def check(value):
    if not value:
        raise CgroupViewError()


def _namespace(fd):
    info = os.fstat(fd)
    check(info.st_uid == info.st_gid == 0)
    check(fcntl.ioctl(fd, NS_GET_NSTYPE) == CLONE_NEWCGROUP)
    return info.st_dev, info.st_ino


def _view():
    info = os.stat("/proc/thread-self/ns/cgroup")
    return info.st_dev, info.st_ino


def _other_views():
    return tuple(
        (s.st_dev, s.st_ino)
        for s in (os.stat("/proc/thread-self/ns/" + n) for n in ("mnt", "pid", "user", "net"))
    )


def _admin():
    with open("/proc/thread-self/status") as stream:
        rows = [row for row in stream if row.startswith("CapEff:")]
    check(len(rows) == 1)
    value = rows[0].split()[1]
    check(len(value) == 16 and all(c in "0123456789abcdef" for c in value))
    check(int(value, 16) & (1 << 21))  # Needed only when the actual view differs.


@dataclass(frozen=True, repr=False)
class OriginalCgroupViewPolicy:
    """Independent installer kernel readback, never incoming Pod metadata."""

    boot_id: str
    manager_sha256: str
    namespace: tuple[int, int]

    def __post_init__(self):
        try:
            uuid(self.boot_id)
            sha(self.manager_sha256)
            check(type(self.namespace) is tuple and len(self.namespace) == 2)
            check(all(type(v) is int and v >= 0 for v in self.namespace))
            check(self.namespace[1] > 0)
        except Exception:
            raise CgroupViewError() from None


def _manager(policy):
    with open("/proc/sys/kernel/random/boot_id") as stream:
        check(stream.read(128).strip() == policy.boot_id)
    # Deliberate kernel executable link, NOT any installer/request-supplied path.
    fd = os.open("/proc/1/exe", os.O_RDONLY | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        check(stat.S_ISREG(before.st_mode) and before.st_uid == before.st_gid == 0)
        check(before.st_nlink == 1 and not before.st_mode & 0o022)
        check(0 < before.st_size <= 64 * 1024 * 1024)
        digest = hashlib.sha256()
        size = 0
        while part := os.read(fd, 65536):
            size += len(part)
            check(size <= before.st_size)
            digest.update(part)
        check(size == before.st_size and before == os.fstat(fd))
        check(digest.hexdigest() == policy.manager_sha256)
    finally:
        os.close(fd)
    for name in ("pid", "user"):
        current = os.stat("/proc/thread-self/ns/" + name)
        original = os.stat("/proc/1/ns/" + name)
        check((current.st_dev, current.st_ino) == (original.st_dev, original.st_ino))


class OriginalCgroupView:
    """One invoking thread, one original namespace, no adoption or fallback.

    This is OS input preparation only. Root/SYS_ADMIN/view success never supplies
    positive runtime/current/allocation/fence bits. Existing central checks,
    creator lease, native provider and signed first/restore custody stay required.
    """

    def __init__(self, policy):
        check(type(policy) is OriginalCgroupViewPolicy)
        self.policy = policy
        self.pin = policy
        self.pid, self.tid = os.getpid(), threading.get_native_id()
        self.original: int | None = None
        self.target: int | None = None
        self.held: dict[int, tuple] = {}
        self.entered = self.closed = False
        self.changed = False

    def _thread(self):
        check(self.pid == os.getpid() and self.tid == threading.get_native_id())

    def _owner(self):
        self._thread()
        check(self.policy == self.pin and not self.closed)

    def _pins(self):
        check(self.original is not None and self.target is not None)
        check(self.original in self.held and self.target in self.held)
        check(_namespace(self.original) == self.before)
        check(_namespace(self.target) == self.pin.namespace)

    def _open(self, path):
        fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC)
        info = os.fstat(fd)
        self.held[fd] = info.st_dev, info.st_ino, info.st_mode
        return fd

    def __enter__(self):
        self._owner()
        check(not self.entered and self.original is self.target is None)
        try:
            check(os.geteuid() == os.getuid() == os.getegid() == os.getgid() == 0)
            _manager(self.policy)
            self.other = _other_views()
            self.original = self._open("/proc/thread-self/ns/cgroup")
            self.target = self._open("/proc/1/ns/cgroup")
            self.before = _namespace(self.original)
            self._pins()
            check(_view() == self.before)
            if self.before != self.policy.namespace:
                _admin()
                assert self.target is not None
                # Arm restoration BEFORE the syscall: a signal can interrupt the
                # return path after the kernel has already changed this thread.
                self.changed = True
                os.setns(self.target, CLONE_NEWCGROUP)
            self.entered = True
            self.current()
            return self
        except BaseException:
            try:
                self._restore()
            finally:
                self._close()
            raise CgroupViewError() from None

    def current(self):
        self._owner()
        check(self.entered)
        self._pins()
        check(_view() == self.policy.namespace and _other_views() == self.other)
        _manager(self.policy)

    def _restore(self):
        self._thread()
        check(not self.closed)
        if self.changed:
            # A changed policy/lost target must not prevent restoring our OWN view.
            check(self.original is not None and self.original in self.held)
            assert self.original is not None
            info = os.fstat(self.original)
            check((info.st_dev, info.st_ino, info.st_mode) == self.held[self.original])
            check(_namespace(self.original) == self.before)
            os.setns(self.original, CLONE_NEWCGROUP)
            check(_view() == self.before and _other_views() == self.other)
            self.changed = False

    def _close(self):
        # Fields are not ownership: never close a caller's replacement FD.
        for fd, pin in self.held.items():
            try:
                info = os.fstat(fd)
            except OSError:
                continue
            if (info.st_dev, info.st_ino, info.st_mode) == pin:
                os.close(fd)
        self.held.clear()
        for name in ("original", "target"):
            setattr(self, name, None)
        self.closed = True

    def __exit__(self, *_):
        self._thread()  # No foreign thread/fork may close the original handles.
        check(not self.closed)
        rejected = False
        try:
            try:
                self.current()
            except BaseException:
                rejected = True
            self._restore()
        except BaseException:
            raise CgroupViewError() from None
        finally:
            self._close()
        check(not rejected)
