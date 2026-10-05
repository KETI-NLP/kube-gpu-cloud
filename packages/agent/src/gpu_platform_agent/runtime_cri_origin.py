"""First shim identity from an INSTALLER-pinned containerd v3 endpoint.

Not first-client parent adoption, socket-creator PID fallback, allocation or a
native-effect absence proof. The sole creator owns the bundle/endpoint pins and
serializes writers. Warm recovery must use its retained original ShimIdentity.
Only Connect is sent; no lifecycle RPC, journal, credential or accounting write.
"""

import hashlib
import os
import socket
import stat
import struct
import time
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass

from gpu_platform_evidence.node_observation import sha, uuid

from gpu_platform_agent.runtime_cri_peer import ProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_cri_transport import SocketPin
from gpu_platform_agent.scoped_runc import DirectoryPin, file_identity, opened, path_parts
from gpu_platform_agent.strict_json import decode_json

LIMIT = 4096
SECONDS = 5
SERVICE = b"containerd.task.v3.Task"
_ORIGIN_TOKEN = object()  # Internal construction marker, never a credential/grant.


class CRIOriginError(ValueError):
    def __init__(self):
        super().__init__("RuntimeCRIOriginRejected")


def check(value):
    if not value:
        raise CRIOriginError()


def _varint(value):
    out = bytearray()
    while value >= 128:
        out.append((value & 127) | 128)
        value >>= 7
    out.append(value)
    return bytes(out)


def _bytes(number, value):
    return _varint(number * 8 + 2) + _varint(len(value)) + value


def _fields(raw):
    """Closed Connect subset; reject duplicates, extensions and malformed wire."""
    check(type(raw) is bytes and len(raw) <= LIMIT)
    position, result = 0, {}

    def varint():
        nonlocal position
        value = 0
        for index in range(10):
            check(position < len(raw))
            octet = raw[position]
            position += 1
            check(index < 9 or octet <= 1)
            value |= (octet & 127) << (index * 7)
            if octet < 128:
                check(index == 0 or octet != 0)  # No overlong aliases.
                return value
        raise CRIOriginError()

    while position < len(raw):
        key = varint()
        number, wire = key >> 3, key & 7
        check(0 < number < 2**29 and number not in result)
        if wire == 0:
            value = varint()
        else:
            check(wire == 2)
            length = varint()
            check(position + length <= len(raw))
            value = raw[position : position + length]
            position += length
        result[number] = value
    return result


def _connect(channel, container_id, stream):
    """One bounded unary Connect on the SAME connection; no retry/downgrade."""
    payload = (
        _bytes(1, SERVICE)
        + _bytes(2, b"Connect")
        + _bytes(3, _bytes(1, container_id.encode("ascii")))
        + _varint(4 * 8)
        + _varint(SECONDS * 10**9)
    )
    began = time.monotonic()

    def remaining():
        left = SECONDS - (time.monotonic() - began)
        check(0 < left <= SECONDS)
        channel.settimeout(left)

    def exact(size):
        out = bytearray()
        while len(out) < size:
            remaining()
            part = channel.recv(size - len(out))
            check(part)
            out.extend(part)
        return bytes(out)

    remaining()
    channel.sendall(struct.pack(">IIBB", len(payload), stream, 1, 0) + payload)
    length, got_stream, kind, flags = struct.unpack(">IIBB", exact(10))
    check(0 < length <= LIMIT and (got_stream, kind, flags) == (stream, 2, 0))
    response = _fields(exact(length))
    check(set(response) <= {1, 2} and type(response.get(1, b"")) is bytes)
    status = _fields(response.get(1, b""))
    check(set(status) <= {1} and status.get(1, 0) == 0)
    value = _fields(response[2])
    check(set(value) <= {1, 2, 3})
    pid, task = value[1], value.get(2, 0)
    check(type(pid) is int and 0 < pid < 2**31)
    check(type(task) is int and 0 <= task < 2**31)
    check(type(value.get(3, b"")) is bytes)
    remaining()
    return pid  # task_pid/absence is deliberately NOT used as admission evidence.


def _listener(identity, path):
    """Service must own the original listening FD, not merely report a PID.

    Read the SERVICE network namespace's table, not the observer's. Accepted
    sockets may have the same path; only the one original LISTEN row qualifies.
    ProcessHandle must be held before/after these reusable /proc path reads.
    """
    # Network-wide socket inventory is larger than one process's 64KiB stat.
    # Keep a separate finite 1MiB bound; do not weaken the existing proc reader.
    fd = os.open(f"/proc/{identity.pid}/net/unix", os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        raw = bytearray()
        while len(raw) <= 1048576:
            part = os.read(fd, min(65536, 1048577 - len(raw)))
            if not part:
                break
            raw.extend(part)
        check(len(raw) <= 1048576)
    finally:
        os.close(fd)
    rows = []
    for line in raw.splitlines():
        fields = line.split()
        if len(fields) == 8 and fields[-1] == path.encode():
            if fields[3:6] == [b"00010000", b"0001", b"01"]:
                rows.append(fields)
    check(len(rows) == 1)
    inode = int(rows[0][6])
    check(inode > 0)
    found, count = False, 0
    with os.scandir(f"/proc/{identity.pid}/fd") as entries:
        for entry in entries:
            count += 1
            check(count <= 8192 and entry.name.isdecimal())
            try:
                info = entry.stat(follow_symlinks=True)  # Intentional kernel FD magic link.
            except FileNotFoundError:
                continue
            found |= stat.S_ISSOCK(info.st_mode) and info.st_ino == inode
    check(found)
    return inode


@dataclass(frozen=True)
class ManagedShimEndpoint:
    """Trusted original launch handoff, NEVER assembled from client argv.

    bootstrap_sha256 and all filesystem pins come from the sole creator's
    original containerd launch receipt under its creation lease. This reader
    does not discover/search/adopt another bundle or create a receipt. Node-root
    and endpoint writers are trusted/cooperating; hashes are not exclusivity.
    """

    container_id: str
    bundle: str
    bundle_pin: DirectoryPin
    bootstrap_sha256: str
    socket_path: str
    parent_pin: DirectoryPin
    socket_pin: SocketPin
    boot_id: str
    executable_sha256: str
    namespaces: tuple

    def __post_init__(self):
        sha(self.container_id)
        sha(self.bootstrap_sha256)
        sha(self.executable_sha256)
        uuid(self.boot_id)
        path_parts(self.bundle)
        path_parts(self.socket_path)
        check(self.bundle.rsplit("/", 1)[-1] == self.container_id)
        check(type(self.bundle_pin) is DirectoryPin and type(self.parent_pin) is DirectoryPin)
        check(type(self.socket_pin) is SocketPin)
        self.socket_pin.validate()
        check(type(self.namespaces) is tuple and len(self.namespaces) == 3)
        check(
            all(
                type(v) is tuple and len(v) == 2 and all(type(n) is int and n >= 0 for n in v)
                for v in self.namespaces
            )
        )

    def _current(self):
        with opened(self.bundle, directory=True) as directory:
            self.bundle_pin.matches(directory)
            fd = os.open(
                "bootstrap.json", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory
            )
            try:
                before = os.fstat(fd)
                check(stat.S_ISREG(before.st_mode) and before.st_uid == os.getuid())
                check(not before.st_mode & 0o6022 and before.st_nlink == 1)
                check(0 < before.st_size <= LIMIT)
                raw = os.read(fd, LIMIT + 1)
                check(
                    len(raw) == before.st_size
                    and file_identity(os.fstat(fd)) == file_identity(before)
                )
                check(
                    file_identity(
                        os.stat("bootstrap.json", dir_fd=directory, follow_symlinks=False)
                    )
                    == file_identity(before)
                )
                check(hashlib.sha256(raw).hexdigest() == self.bootstrap_sha256)
            finally:
                os.close(fd)
            body = decode_json(raw, "original containerd endpoint")
            check(type(body) is dict and set(body) == {"version", "address", "protocol"})
            check(type(body["version"]) is int and body["version"] == 3)
            check(body["protocol"] == "ttrpc" and body["address"] == "unix://" + self.socket_path)
        parent, leaf = self.socket_path.rsplit("/", 1)
        with opened(parent, directory=True) as fd:
            self.parent_pin.matches(fd)
            self.socket_pin.matches(fd, leaf)
        return file_identity(before)

    @contextmanager
    def scope(self):
        """BEFORE Task.Create, keep service pidfd/connection across first custody.

        SO_PEERPIDFD on this outgoing endpoint describes the listener creator,
        often a dead manager, NOT the service. Service provenance here is the
        explicit original endpoint handoff + approved ELF + live listener FD.
        Accepted BinaryName callers STILL require existing SO_PEERPIDFD checks.
        Connect cannot run inside Task.Create: the upstream container map mutex
        is held until its native BinaryName call finishes. Only the first pre-
        Create query uses RPC; later current() reads pidfd/listener/retained pins.
        Warm recovery must NOT call this method to replace an original shim.
        """
        try:
            with ExitStack() as stack:
                receipt = self._current()
                channel = stack.enter_context(socket.socket(socket.AF_UNIX, socket.SOCK_STREAM))
                channel.settimeout(SECONDS)
                channel.connect(self.socket_path)
                pid = _connect(channel, self.container_id, 1)
                identity = ShimIdentity.inspect(pid)
                check(
                    identity.boot_id == self.boot_id
                    and identity.executable_sha256 == self.executable_sha256
                )
                check(identity.uid == os.getuid() and identity.gid == os.getgid())
                check(identity.namespaces == self.namespaces)
                handle = stack.enter_context(ProcessHandle(identity))
                check(self._current() == receipt)
                inode = _listener(identity, self.socket_path)
                owner = os.getpid()

                def current():
                    check(os.getpid() == owner)
                    handle.inspect()
                    check(self._current() == receipt)
                    check(_listener(identity, self.socket_path) == inode)
                    check(self._current() == receipt)
                    handle.inspect()
                    return identity

                origin = ShimOrigin(
                    self,
                    identity,
                    current,
                    kernel_current=handle.inspect,
                    original_handle=handle,
                    _seal=_ORIGIN_TOKEN,
                )
                stack.callback(origin.close)
                current()
                yield origin
                current()
        except Exception:
            raise CRIOriginError() from None

    @contextmanager
    def member_scope(self, group_origin):
        """Same already-authenticated shared shim; NEVER another Connect RPC.

        Original manager retains the active group origin captured BEFORE first
        Create. New member bootstrap/bundle pins are separately original inputs.
        Avoid shared lease -> Connect -> native map mutex while another member's
        BinaryName worker awaits that SAME lease. No PID discovery/re-adoption.
        """
        try:
            check(type(group_origin) is ShimOrigin)
            parent = group_origin.endpoint
            check(
                self.socket_path == parent.socket_path
                and self.parent_pin == parent.parent_pin
                and self.socket_pin == parent.socket_pin
                and self.boot_id == parent.boot_id
                and self.executable_sha256 == parent.executable_sha256
                and self.namespaces == parent.namespaces
            )
            with ExitStack() as held:
                identity = group_origin.current()
                receipt = self._current()
                owner = os.getpid()

                def current():
                    check(owner == os.getpid())
                    check(group_origin.current() == identity)
                    check(self._current() == receipt)
                    check(group_origin.process_current() == identity)
                    return identity

                origin = ShimOrigin(
                    self,
                    identity,
                    current,
                    kernel_current=group_origin.process_current,
                    original_handle=group_origin.original_handle,
                    _seal=_ORIGIN_TOKEN,
                )
                held.callback(origin.close)
                current()
                yield origin
                current()
        except Exception:
            raise CRIOriginError() from None


class ShimOrigin:
    """Active BEFORE-Create manager handoff, not a serializable request grant.

    Only ManagedShimEndpoint.scope/member_scope supplies an instance. This object
    is process-local, held under the creator's lease, and expires with its scope.
    It carries no key/accounting/effect history and cannot restore a new shim.
    """

    def __init__(
        self, endpoint, identity, current, *, kernel_current=None, original_handle=None, _seal=None
    ):
        check(_seal is _ORIGIN_TOKEN)
        check(type(endpoint) is ManagedShimEndpoint and type(identity) is ShimIdentity)
        check(callable(current) and callable(kernel_current))
        check(original_handle is None or type(original_handle) is ProcessHandle)
        if original_handle is not None:
            check(original_handle.inspect() == identity)
        self.endpoint, self.identity, self._reader = endpoint, identity, current
        self._kernel_reader = kernel_current
        self.original_handle = original_handle
        self.owner_pid, self.closed = os.getpid(), False
        self.policy = (endpoint, identity, current, kernel_current, original_handle, self.owner_pid)

    def process_current(self):
        """Same retained kernel object only; NOT complete endpoint/permission current.

        Used after member metadata I/O already bracketed by full group current.
        Avoid opening/inspecting redundant process handles for each member.
        Closed/replaced original origin/reader remains rejected, not re-adopted.
        """
        try:
            check(not self.closed and self.owner_pid == os.getpid())
            check(
                (
                    self.endpoint,
                    self.identity,
                    self._reader,
                    self._kernel_reader,
                    self.original_handle,
                    self.owner_pid,
                )
                == self.policy
            )
            check(self._kernel_reader() == self.identity)
            return self.identity
        except Exception:
            raise CRIOriginError() from None

    def current(self):
        try:
            check(not self.closed and self.owner_pid == os.getpid())
            check(
                (
                    self.endpoint,
                    self.identity,
                    self._reader,
                    self._kernel_reader,
                    self.original_handle,
                    self.owner_pid,
                )
                == self.policy
            )
            check(self._reader() == self.identity)
            return self.identity
        except Exception:
            raise CRIOriginError() from None

    def close(self):
        self.closed = True
