"""Original creator's launch service and native routing-record publication.

Uses retained installer listeners/kernel incarnation and existing OriginalLaunch
and owner scheduler. No first-request approval, bind, provider/key/journal or
allocation/physical-release grant. Original manager owns original resources.
"""

import hashlib
import json
import os
import re
import stat
from uuid import uuid4

from gpu_platform_agent.runtime_cri_launch import OriginalLaunch
from gpu_platform_agent.runtime_cri_owner import _ListenerOwner
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.scoped_runc import DirectoryPin, file_bytes, file_identity, opened

PROFILE = "gpu-platform-runtime-cri-launch-client/v1"
ROOT = "/var/lib/gpu-platform/runtime-custody/native-launch"


class LaunchOwnerError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalLaunchOwnerRejected")


def check(value):
    if not value:
        raise LaunchOwnerError()


def pin(info):
    return dict(
        device=info.st_dev,
        inode=info.st_ino,
        owner=info.st_uid,
        group=info.st_gid,
        mode=info.st_mode,
    )


def wire(record):
    """Native Go Marshal canonical, not a change to signed source canonical."""
    raw = json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    for value, escape in (
        ("<", "\\u003c"),
        (">", "\\u003e"),
        ("&", "\\u0026"),
        ("\u2028", "\\u2028"),
        ("\u2029", "\\u2029"),
    ):
        raw = raw.replace(value, escape)
    return raw.encode("utf-8")


class OriginalLaunchOwner(_ListenerOwner):
    """Creator-enrolled ONE member, same bounded scheduler/drain as BinaryName.

    launch must already contain independently approved complete protobuf and
    retained group origin. listener creator MUST be the original retained kernel
    handle, not this worker's PID or the first connecting shim. Inherited sockets
    retain their original creator even if the owner worker restarts.
    """

    def __init__(self, launch, listener, path, parent_pin, socket_pin, *, creator, workers=4):
        try:
            check(type(launch) is OriginalLaunch and type(creator) is KernelProcessHandle)
            launch._current()
            identity = creator.inspect()
            check(identity.uid == os.getuid() and identity.gid == os.getgid())
            self.launch, self.creator = launch, creator
            self.policy = launch, creator, launch.control, launch.control.target
            self.published = None
            super().__init__(listener, path, parent_pin, socket_pin, server=launch, workers=workers)
        except Exception:
            raise LaunchOwnerError() from None

    def _current(self):
        super()._current()
        check(
            self.policy
            == (self.launch, self.creator, self.launch.control, self.launch.control.target)
        )
        check(self.server is self.launch)
        self.creator.inspect()
        self.launch.control._current()  # used is allowed after original handoff
        if self.published is not None:
            path, digest, identity, root, root_pin, directory, directory_pin = self.published
            with opened(root, directory=True) as fd:
                root_pin.matches(fd)
            with opened(directory, directory=True) as fd:
                directory_pin.matches(fd)
            with opened(path, directory=False) as fd:
                check(file_identity(os.fstat(fd)) == identity)
                check(hashlib.sha256(file_bytes(fd, 65536)).hexdigest() == digest)

    def client_record(self, namespace):
        try:
            self.launch._current()
            control = self.launch.control
            return transport_record(
                self,
                self.creator,
                namespace,
                control.target.container_id,
                control.handoff["directory"],
            )
        except Exception:
            raise LaunchOwnerError() from None

    def publish(self, namespace, *, root=ROOT):
        control = self.launch.control
        return publish_record(
            self,
            namespace,
            root=root,
            target=control.target,
            creation_lease=control.factory["creation_lease"],
        )


def transport_record(self, creator, namespace, cid, bundle):
    """Compile installation transport only; no source epoch/policy/grant."""
    try:
        self._current()
        check(
            type(namespace) is str and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}", namespace)
        )
        check(re.fullmatch(r"[0-9a-f]{64}", cid) and bundle.rsplit("/", 1)[-1] == cid)
        return transport_peer_record(self, creator) | dict(
            profile=PROFILE, namespace=namespace, container_id=cid, bundle=bundle
        )
    except Exception:
        raise LaunchOwnerError() from None


def transport_peer_record(self, creator):
    """Same original kernel transport pins; no routing/member/permission fields."""
    try:
        self._current()
        original = creator.inspect()
        check(len(self.path.encode()) <= 107)
        parent, name = self.path.rsplit("/", 1)
        with opened(parent, directory=True) as fd:
            self.parent_pin.matches(fd)
            self.socket_pin.matches(fd, name)
            socket = os.stat(name, dir_fd=fd, follow_symlinks=False)
            namespaces = [
                pin(os.stat(f"/proc/{original.pid}/ns/{n}")) for n in ("mnt", "pid", "user")
            ]
            record = dict(
                endpoint=self.path,
                parent=pin(os.fstat(fd)),
                socket=pin(socket) | {"changed_ns": socket.st_ctime_ns},
                peer_pid=original.pid,
                peer_start_ticks=original.start_ticks,
                peer_boot_id=original.boot_id,
                peer_executable_sha256=original.executable_sha256,
                peer_namespaces=namespaces,
            )
        check(creator.inspect() == original)
        self._current()
        return record
    except Exception:
        raise LaunchOwnerError() from None


def publish_record(self, namespace, *, root, target, creation_lease):
    """Original creation lease + exclusive complete immutable publication.

    Namespace directory must already be installed private0700. CAS accepts
    exact existing bytes only. Any partial/lost durability stays in place;
    no rewrite/unlink/re-enrollment or allocation/key creation on retry.
    """
    try:
        with creation_lease(target):
            return publish_transport_record(
                self, namespace, root=root, name=target.container_id + ".json"
            )
    except Exception:
        raise LaunchOwnerError() from None


def publish_transport_record(self, namespace, *, root, name):
    """Original caller holds its creation lease; same immutable metadata CAS.

    Internal shared publication primitive. CID and enrollment owners validate
    their own closed routing schema/name; no target/allocator/fence is invented.
    """
    try:
        check(re.fullmatch(r"(?:[a-f0-9]{64}|[a-f0-9-]{36})\.json", name))
        with self.mutex:
            raw = wire(self.client_record(namespace))
            check(0 < len(raw) <= 65536)
            root_pin = DirectoryPin.capture(root)
            directory = root + "/" + namespace
            # Validate the original destination BEFORE any publication.
            # A later tuple check must not leave a second routing record.
            check(self.published is None or self.published[0] == directory + "/" + name)
            with opened(directory, directory=True) as fd:
                info = os.fstat(fd)
                check(info.st_uid == os.getuid() and stat.S_IMODE(info.st_mode) == 0o700)
                with opened(root, directory=True) as current_root:
                    root_pin.matches(current_root)
                    check(stat.S_IMODE(os.fstat(current_root).st_mode) == 0o700)
                directory_pin = DirectoryPin.capture(directory)
                directory_pin.matches(fd)
                temporary = ".launch-" + uuid4().hex
                leaf = os.open(
                    temporary,
                    os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                    0o600,
                    dir_fd=fd,
                )
                try:
                    with os.fdopen(leaf, "wb", closefd=False) as stream:
                        stream.write(raw)
                        stream.flush()
                        os.fsync(leaf)
                    try:
                        os.link(
                            temporary, name, src_dir_fd=fd, dst_dir_fd=fd, follow_symlinks=False
                        )
                    except FileExistsError:
                        pass  # exact original bytes checked after temp cleanup
                    os.fsync(fd)
                finally:
                    os.close(leaf)
                    os.unlink(temporary, dir_fd=fd)  # only owned temp, never original record
                    os.fsync(fd)
                path = directory + "/" + name
                with opened(path, directory=False) as record_fd:
                    check(file_bytes(record_fd, 65536) == raw)
                    identity = file_identity(os.fstat(record_fd))
                current = (
                    path,
                    hashlib.sha256(raw).hexdigest(),
                    identity,
                    root,
                    root_pin,
                    directory,
                    directory_pin,
                )
                check(self.published is None or self.published == current)
                self.published = current
            self._current()
            return current[1]
    except Exception:
        raise LaunchOwnerError() from None
