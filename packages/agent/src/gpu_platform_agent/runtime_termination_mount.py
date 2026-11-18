"""Independent kubelet termination-file class, not native/allocation authority.

Only this one unpredictable host-path field may be late-bound. All other CRI
residue stays independently approved. Original complete wire stays in S1.
No mkdir/write/unlink, packet synthesis, path discovery or content approval.
"""

import fcntl
import json
import os
import re
import stat
from contextlib import ExitStack

from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import shape, uuid
from gpu_platform_evidence.runtime_cri_wire import create_opaque, message

from gpu_platform_agent.scoped_runc import opened, path_parts

PROFILE = "gpu-platform-current-kubelet-termination-file/v1"
DESTINATION = "/dev/termination-log"


class TerminationMountError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalTerminationMountRejected")


def check(value):
    if not value:
        raise TerminationMountError()


def declaration(value, *, owner_uid=None):
    value = json.loads(canonical(value))
    shape(value, "profile pods_directory pods_directory_pin")
    check(value["profile"] == PROFILE)
    path_parts(value["pods_directory"])
    pin = value["pods_directory_pin"]
    shape(pin, "device inode owner mode")
    check(all(type(v) is int and v >= 0 for v in pin.values()))
    check(pin["inode"] > 0 and pin["owner"] == (os.getuid() if owner_uid is None else owner_uid))
    check(stat.S_ISDIR(pin["mode"]) and not pin["mode"] & 0o022)
    return value


def residue(raw, policy, pod_uid, *, approved=False):
    """Pure one-field rule, not adoption of incoming remaining opaque bytes."""
    uuid(pod_uid)
    check(type(approved) is bool)
    if approved:
        return approved_residue(raw, policy)
    policy = declaration(policy)
    normalized = message("CreateContainerRequest").FromString(create_opaque(raw))
    mounts = [m for m in normalized.config.mounts if m.container_path == DESTINATION]
    check(len(mounts) == 1)
    mount = mounts[0]
    check(not mount.readonly and not mount.recursive_read_only)
    path_parts(mount.host_path)
    parent, leaf = mount.host_path.rsplit("/", 1)
    check(parent == policy["pods_directory"] + "/" + pod_uid + "/containers/engine")
    check(re.fullmatch(r"[0-9a-f]{8}", leaf))
    mount.ClearField("host_path")
    return normalized.SerializeToString(deterministic=True)


def approved_residue(raw, policy, *, owner_uid=None):
    """Independent blank-path policy before a Pod exists; NEVER an actual Create.

    Keep the original Pod-bound residue entry strict. No placeholder Pod UUID,
    path derivation, I/O or accepted incoming mount is needed for preparation.
    """
    declaration(policy, owner_uid=owner_uid)
    normalized = message("CreateContainerRequest").FromString(create_opaque(raw))
    mounts = [m for m in normalized.config.mounts if m.container_path == DESTINATION]
    check(len(mounts) == 1)
    mount = mounts[0]
    check(not mount.readonly and not mount.recursive_read_only and mount.host_path == "")
    return normalized.SerializeToString(deterministic=True)


def inode(info):
    # This log is intentionally writable by the program. Bytes/size/mtime are
    # NOT an immutable spec or source fact; only its original object is held.
    return info.st_dev, info.st_ino, info.st_uid, info.st_gid, info.st_mode


class OriginalTerminationMount:
    """Original O_PATH file + known parent FDs until owner metadata closes.

    Creation/start require the same current path/object. Owned query/stop must
    not depend on a Pod/log path still existing. Close only own checked copies;
    no log disappearance/exit/timeout is physical return or a release grant.
    """

    def __init__(self, policy, pod_uid, raw):
        residue(raw, policy, pod_uid)
        self.policy = declaration(policy)
        self.record = canonical(self.policy)
        self.pod_uid, self.pid, self.closed = pod_uid, os.getpid(), False
        self.path = next(
            m.host_path
            for m in message("CreateContainerRequest").FromString(raw).config.mounts
            if m.container_path == DESTINATION
        )
        self.stack, self.parents = ExitStack(), []
        self.fd = None
        try:
            root = self.policy["pods_directory"]
            for directory in (
                root,
                root + "/" + pod_uid,
                root + "/" + pod_uid + "/containers",
                self.path.rsplit("/", 1)[0],
            ):
                fd = self.stack.enter_context(opened(directory, directory=True))
                info = os.fstat(fd)
                check(info.st_uid == self.policy["pods_directory_pin"]["owner"])
                check(not info.st_mode & 0o022)
                self.parents.append((directory, fd, inode(info)))
            root_info = os.fstat(self.parents[0][1])
            pin = self.policy["pods_directory_pin"]
            check(
                (root_info.st_dev, root_info.st_ino, root_info.st_uid, root_info.st_mode)
                == (pin["device"], pin["inode"], pin["owner"], pin["mode"])
            )
            self.fd = os.open(
                self.path.rsplit("/", 1)[1],
                os.O_PATH | os.O_NOFOLLOW | os.O_CLOEXEC,
                dir_fd=self.parents[-1][1],
            )
            self.stack.callback(os.close, self.fd)
            info = os.fstat(self.fd)
            check(stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
            check(info.st_uid == os.getuid() and info.st_gid == os.getgid())
            check(stat.S_IMODE(info.st_mode) == 0o666)
            self.file_pin = inode(info)
            self.origin = (
                self.record,
                pod_uid,
                self.path,
                self.pid,
                self.stack,
                tuple(self.parents),
                self.fd,
                self.file_pin,
            )
            self.current()
        except BaseException:
            self.stack.close()
            raise

    def __repr__(self):
        return "OriginalTerminationMount()"

    def _held(self, *, closing=False):
        check(not self.closed and self.pid == os.getpid())
        check(
            self.origin
            == (
                canonical(self.policy),
                self.pod_uid,
                self.path,
                self.pid,
                self.stack,
                tuple(self.parents),
                self.fd,
                self.file_pin,
            )
        )
        for _path, fd, pin in self.parents:
            actual = inode(os.fstat(fd))
            check(actual[:2] == pin[:2] if closing else actual == pin)
        check(type(self.fd) is int)
        assert self.fd is not None
        actual = inode(os.fstat(self.fd))
        check(actual[:2] == self.file_pin[:2] if closing else actual == self.file_pin)
        check(fcntl.fcntl(self.fd, fcntl.F_GETFL) & os.O_PATH)
        check(fcntl.fcntl(self.fd, fcntl.F_GETFD) & fcntl.FD_CLOEXEC)

    def current(self):
        self._held()
        assert self.fd is not None
        for path, _fd, pin in self.parents:
            with opened(path, directory=True) as fresh:
                check(inode(os.fstat(fresh)) == pin)
        info = os.stat(self.path, follow_symlinks=False)
        check(inode(info) == self.file_pin and info.st_nlink == 1)
        check(os.fstat(self.fd).st_nlink == 1)

    def close(self):
        check(self.pid == os.getpid())
        if self.closed:
            return
        # Close our same inode copies even after unlink/chmod/chown. This is
        # metadata disposal only, not creation permission or physical return.
        self._held(closing=True)
        self.stack.close()
        self.closed = True
