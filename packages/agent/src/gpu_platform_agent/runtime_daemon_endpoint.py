"""Original daemon endpoint receipt; no PID/endpoint discovery or GPU authority.

Installed before NewBundle. Receive only the authenticated original daemon's
post-Start ShimInstance receipt, under the SAME creator lease. Independent
boot/ELF/namespace policy is installer input, never derived from that packet.
"""

import hashlib
import os
import re
import stat

from gpu_platform_evidence.node_observation import sha, uuid

from gpu_platform_agent.runtime_cri_origin import ManagedShimEndpoint
from gpu_platform_agent.runtime_cri_transport import SocketPin
from gpu_platform_agent.runtime_sandbox_member import SandboxSourceTarget
from gpu_platform_agent.scoped_runc import DirectoryPin, file_identity, opened, path_parts
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget
from gpu_platform_agent.strict_json import decode_json


class OriginalEndpointError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalEndpointRejected")


def check(value):
    if not value:
        raise OriginalEndpointError()


class OriginalDaemonEndpointReceipt:
    """One independently installed member, one original endpoint publication.

    Not an RPC service. OriginalDaemonMember serializes accept/current under its
    metadata mutex and original creator lease. A failed publication is consumed;
    a worker restart must retain this SAME port, never re-capture a fresh shim.
    """

    def __init__(self, namespace, target, bundle, *, boot_id, executable_sha256, namespaces):
        check(type(target) in {RuntimeTarget, SandboxSourceTarget} and boot_id == target.boot_id)
        check(
            type(namespace) is str and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,127}", namespace)
        )
        path_parts(bundle)
        check(bundle.rsplit("/", 1)[-1] == target.container_id)
        uuid(boot_id)
        sha(executable_sha256)
        check(type(namespaces) is tuple and len(namespaces) == 3)
        check(
            all(
                type(p) is tuple and len(p) == 2 and all(type(v) is int and v >= 0 for v in p)
                for p in namespaces
            )
        )
        self.namespace, self.target, self.bundle = namespace, target, bundle
        self.boot_id, self.executable_sha256, self.namespaces = (
            boot_id,
            executable_sha256,
            namespaces,
        )
        self.pid = os.getpid()
        self.policy = (
            namespace,
            target.sha256,
            bundle,
            boot_id,
            executable_sha256,
            namespaces,
            self.pid,
        )
        self.attempted = False
        self.endpoint = self.original = None
        self.bootstrap_identity = self.socket_changed_ns = None
        # NO filesystem access: the original bundle/shim do not exist yet.
        self.current()

    def current(self):
        try:
            self._current()
        except Exception:
            raise OriginalEndpointError() from None

    def _current(self):
        check(self.pid == os.getpid())
        check(type(self.attempted) is bool)
        check(
            self.policy
            == (
                self.namespace,
                self.target.sha256,
                self.bundle,
                self.boot_id,
                self.executable_sha256,
                self.namespaces,
                self.pid,
            )
        )
        if self.attempted:
            check(type(self.endpoint) is ManagedShimEndpoint and self.original is not None)
            assert self.endpoint is not None
            check(self.endpoint == self.original)
            check(self.endpoint._current() == self.bootstrap_identity)
            check(
                os.stat(self.endpoint.socket_path, follow_symlinks=False).st_ctime_ns
                == self.socket_changed_ns
            )
        else:
            check(
                self.endpoint
                is self.original
                is self.bootstrap_identity
                is self.socket_changed_ns
                is None
            )

    def accept(self, value):
        self.current()
        check(not self.attempted)
        self.attempted = True  # Before I/O; loss never permits re-capture.
        try:
            check(
                type(value) is dict
                and set(value) == {"namespace", "container_id", "bundle", "address", "version"}
            )
            check(
                value["namespace"] == self.namespace
                and value["container_id"] == self.target.container_id
                and value["bundle"] == self.bundle
            )
            check(type(value["version"]) is int and value["version"] == 3)
            address = value["address"]
            check(type(address) is str and address.startswith("unix://"))
            path = address[len("unix://") :]
            path_parts(path)
            check(len(path.encode()) <= 107)
            bundle_pin = DirectoryPin.capture(self.bundle)
            with opened(self.bundle, directory=True) as directory:
                bundle_pin.matches(directory)
                fd = os.open(
                    "bootstrap.json",
                    os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                    dir_fd=directory,
                )
                try:
                    before = os.fstat(fd)
                    check(
                        stat.S_ISREG(before.st_mode)
                        and before.st_uid == os.getuid()
                        and before.st_nlink == 1
                        and not before.st_mode & 0o6022
                    )
                    check(0 < before.st_size <= 4096)
                    raw = os.read(fd, 4097)
                    identity = file_identity(before)
                    check(len(raw) == before.st_size and file_identity(os.fstat(fd)) == identity)
                    check(
                        file_identity(
                            os.stat("bootstrap.json", dir_fd=directory, follow_symlinks=False)
                        )
                        == identity
                    )
                finally:
                    os.close(fd)
            body = decode_json(raw, "original daemon endpoint")
            check(type(body) is dict and set(body) == {"version", "protocol", "address"})
            check(
                type(body["version"]) is int
                and body["version"] == value["version"]
                and body["protocol"] == "ttrpc"
                and body["address"] == address
            )
            endpoint = ManagedShimEndpoint(
                self.target.container_id,
                self.bundle,
                bundle_pin,
                hashlib.sha256(raw).hexdigest(),
                path,
                DirectoryPin.capture(path.rsplit("/", 1)[0]),
                SocketPin.capture(path),
                self.boot_id,
                self.executable_sha256,
                self.namespaces,
            )
            self.bootstrap_identity = identity
            self.socket_changed_ns = os.stat(path, follow_symlinks=False).st_ctime_ns
            self.endpoint = self.original = endpoint
            self.current()
            return endpoint
        except Exception:
            raise OriginalEndpointError() from None

    def __call__(self):
        self.current()
        check(type(self.endpoint) is ManagedShimEndpoint)
        return self.endpoint
