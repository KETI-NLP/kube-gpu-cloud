"""Original CPU installation composition, before CID and without native grant.

Owns four private listeners and the existing enrollment/source/control owners.
The installer supplies original creator/daemon handles, current preparation and
lease, approved image/OCI/native policy and existing key/journal. No discovery,
new accountant/authority, daemon spawn, host namespace entry or unlink/rebind.
"""

import os
import socket
import stat
import threading
import time
from dataclasses import dataclass

from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_cri_transport import PROFILE, SocketPin
from gpu_platform_agent.runtime_daemon_endpoint import OriginalDaemonEndpointReceipt
from gpu_platform_agent.runtime_daemon_enrollment import OriginalDaemonEnrollmentOwner
from gpu_platform_agent.runtime_daemon_supply import OriginalDaemonOwner
from gpu_platform_agent.runtime_sandbox_inputs import validate_factory
from gpu_platform_agent.runtime_sandbox_installation import OriginalSandboxInstaller
from gpu_platform_agent.runtime_sandbox_launch import OriginalSandboxLaunchInputs
from gpu_platform_agent.runtime_sandbox_oci import SandboxOCIApproval
from gpu_platform_agent.runtime_sandbox_source import (
    OriginalDaemonSandboxMember,
    OriginalSandboxSourcePlan,
)
from gpu_platform_agent.scoped_runc import DirectoryPin, opened, path_parts


class SandboxServiceError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalSandboxServiceRejected")


def check(value):
    if not value:
        raise SandboxServiceError()


@dataclass(frozen=True, repr=False)
class BundleParentPin:
    """Read-only bundle PARENT identity, never a private listener/leaf pin.

    Original containerd v2.2.3 creates this parent 0711. No group/world
    writes, chmod, discovery or authority; actual CID leaves remain private.
    """

    device: int
    inode: int
    owner: int
    mode: int

    def __post_init__(self):
        check(
            all(type(v) is int and v >= 0 for v in (self.device, self.inode, self.owner, self.mode))
        )
        check(stat.S_ISDIR(self.mode) and stat.S_IMODE(self.mode) in {0o700, 0o711, 0o755})

    @classmethod
    def capture(cls, path):
        with opened(path, directory=True) as fd:
            info = os.fstat(fd)
            check(info.st_uid == os.getuid())
            return cls(info.st_dev, info.st_ino, info.st_uid, info.st_mode)

    def matches(self, fd):
        check(type(self) is BundleParentPin)
        info = os.fstat(fd)
        check(
            (info.st_dev, info.st_ino, info.st_uid, info.st_mode)
            == (self.device, self.inode, self.owner, self.mode)
        )
        check(self.owner == os.getuid())


@dataclass(frozen=True, repr=False)
class SandboxServiceLayout:
    directory: str
    directory_pin: DirectoryPin
    source_root: str
    source_root_pin: DirectoryPin
    launch_root: str
    launch_root_pin: DirectoryPin
    bundle_root: str
    bundle_root_pin: BundleParentPin | DirectoryPin

    def __post_init__(self):
        for name in ("directory", "source_root", "launch_root", "bundle_root"):
            path_parts(getattr(self, name))
            allowed = (BundleParentPin, DirectoryPin) if name == "bundle_root" else (DirectoryPin,)
            check(type(getattr(self, name + "_pin")) in allowed)


class OriginalSandboxService:
    """Installer-owned one member, actual private listener/owner composition.

    Metadata worker restart reuses the SAME object/listeners/plan. Whole manager
    loss must use existing signed custody recovery; socket files are NOT adopted.
    Neither this service nor a process-local lock establishes sole-creator/fence
    authority. The original installation still supplies that existing lease.
    """

    def __init__(
        self,
        *,
        factory,
        launch,
        layout,
        creator,
        daemon_handle,
        options,
        shim_executable_sha256,
        shim_namespaces,
    ):
        self.pid, self.closed = os.getpid(), False
        self.ports: dict[str, tuple] = {}
        self.owner, self.plan, self.thread = None, None, None
        self.composition = None
        self.stop, self.errors = threading.Event(), []
        self.lock = threading.RLock()
        try:
            validate_factory(factory)
            check(type(factory["current_reader"]) is OriginalSandboxInstaller)
            check(type(layout) is SandboxServiceLayout and type(launch) is dict)
            check(type(creator) is type(daemon_handle) is KernelProcessHandle)
            original = creator.inspect()
            from gpu_platform_agent.runtime_creator_lease import OriginalSandboxCreationLease

            if type(factory["creation_lease"]) is OriginalSandboxCreationLease:
                factory["creation_lease"].check_service(
                    creator, daemon_handle, factory["preparation"].target
                )
            check(
                original.pid == self.pid
                and original.boot_id == factory["preparation"].target.boot_id
            )
            check(original.namespaces == factory["current_reader"].controller.namespaces)
            check(original.uid == os.getuid() and original.gid == os.getgid())
            check(daemon_handle.inspect().boot_id == original.boot_id)
            check(type(options) is bytes and 0 < len(options) <= 32768)
            sha(shim_executable_sha256)
            check(type(shim_namespaces) is tuple and len(shim_namespaces) == 3)
            check(
                all(
                    type(p) is tuple and len(p) == 2 and all(type(v) is int and v >= 0 for v in p)
                    for p in shim_namespaces
                )
            )
            self.factory, self.launch, self.layout = dict(factory), dict(launch), layout
            self.creator, self.daemon_handle, self.options = creator, daemon_handle, options
            self.shim_sha, self.shim_namespaces = shim_executable_sha256, shim_namespaces
            self.creator_identity = original
            self.directories = tuple(
                (getattr(layout, n), getattr(layout, n + "_pin"))
                for n in ("directory", "source_root", "launch_root", "bundle_root")
            ) + tuple(
                (p, DirectoryPin.capture(p))
                for p in (
                    layout.source_root + "/k8s.io",
                    layout.source_root + "/enrollment",
                    layout.source_root + "/enrollment/k8s.io",
                    layout.launch_root + "/k8s.io",
                )
            )
            self.policy = self._policy()
            self.current()
            # Fixed installer-owned names; no incoming CID/PID/path selection.
            with self.factory["creation_lease"](self.factory["preparation"].target):
                self.factory["current_reader"].admission_access()
                for name in ("native", "launch", "source", "enroll"):
                    self._listen(name)
                self.assembly = OriginalSandboxLaunchInputs(
                    factory=self.factory,
                    **self.launch,
                    native_inputs=self.ports["native"],
                    launch_inputs=self.ports["launch"],
                    launch_root=layout.launch_root,
                )
                self.plan = OriginalSandboxSourcePlan(
                    self.factory["preparation"],
                    build_member=self._build,
                    creator=creator,
                    daemon_handle=daemon_handle,
                    source_root=layout.source_root,
                    producer=(
                        self.assembly.expected_spec_sha256
                        if type(self.assembly.expected_spec_sha256) is SandboxOCIApproval
                        and self.assembly.expected_spec_sha256.deadline_naming == "original-cid-v1"
                        else None
                    ),
                )
                self.owner = OriginalDaemonEnrollmentOwner(self.plan, *self.ports["enroll"])
                self.composition = self.assembly, self.plan, self.owner, dict(self.ports)
                self.current()
        except BaseException as error:
            self.close()
            if isinstance(error, Exception):
                raise SandboxServiceError() from None
            raise

    def _policy(self):
        return (
            dict(self.factory),
            dict(self.launch),
            self.layout,
            self.creator,
            self.daemon_handle,
            self.options,
            self.shim_sha,
            self.shim_namespaces,
            self.creator_identity,
            self.pid,
            self.directories,
        )

    def current(self):
        check(self.pid == os.getpid() and not self.closed and self.policy == self._policy())
        validate_factory(self.factory)
        check(self.creator.inspect() == self.creator_identity)
        check(self.daemon_handle.inspect().boot_id == self.creator_identity.boot_id)
        self.factory["preparation"]._original()
        if self.composition is not None:
            check(self.composition == (self.assembly, self.plan, self.owner, self.ports))
            check(self.assembly._identity == self.assembly.identity())
        for path, pin in self.directories:
            with opened(path, directory=True) as fd:
                pin.matches(fd)
                info = os.fstat(fd)
                check(info.st_uid == os.getuid() and info.st_gid == os.getgid())
                if type(pin) is DirectoryPin:
                    check(stat.S_IMODE(info.st_mode) == 0o700)
        for listener, path, parent, pin in self.ports.values():
            check(listener.getsockname() == path)
            check(listener.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN) == 1)
            check(not listener.getblocking())
            with opened(self.layout.directory, directory=True) as fd:
                parent.matches(fd)
                pin.matches(fd, path.rsplit("/", 1)[-1])

    def _listen(self, name):
        self.current()
        path = self.layout.directory + "/" + name
        check(len(path.encode()) <= 107)
        listener = socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        try:
            listener.bind(path)  # Atomic reject on ANY existing inode; never unlink/rebind.
            before = os.stat(path, follow_symlinks=False)
            check(stat.S_ISSOCK(before.st_mode) and before.st_uid == os.getuid())
            os.chmod(path, 0o600, follow_symlinks=False)
            after = os.stat(path, follow_symlinks=False)
            check((before.st_dev, before.st_ino) == (after.st_dev, after.st_ino))
            listener.listen(8)
            listener.setblocking(False)
            self.ports[name] = (listener, path, self.layout.directory_pin, SocketPin.capture(path))
            self.current()
        except BaseException:
            listener.close()  # Only the new FD, not an original socket/record or effect.
            raise

    def _build(self, target, preparation):
        self.current()
        check(self.composition is not None)
        check(preparation is self.factory["preparation"])
        endpoint = OriginalDaemonEndpointReceipt(
            "k8s.io",
            target,
            self.layout.bundle_root + "/" + target.container_id,
            boot_id=target.boot_id,
            executable_sha256=self.shim_sha,
            namespaces=self.shim_namespaces,
        )
        member = OriginalDaemonSandboxMember(
            target=target,
            options=self.options,
            endpoint_reader=endpoint,
            preparation=preparation,
            creator=self.creator,
            launch_inputs=self.assembly,
        )
        return member, OriginalDaemonOwner(
            member, *self.ports["source"], daemon_handle=self.daemon_handle
        )

    def client_record(self):
        """Existing BinaryName receipt schema, metadata only; installer persists it."""
        self.current()
        from dataclasses import asdict

        _listener, path, parent, pin = self.ports["native"]
        return dict(
            profile=PROFILE,
            socket_path=path,
            parent_pin=asdict(parent),
            socket_pin=asdict(pin),
            peer_uid=pin.owner,
            peer_gid=pin.group,
        )

    def _serve(self):
        try:
            assert self.owner is not None
            self.owner.run(self.stop)
        except Exception:
            self.errors.append(True)  # No private source/credential exception retention.

    def start(self):
        check(self.pid == os.getpid())
        with self.lock:
            self.current()
            check(self.thread is None or not self.thread.is_alive())
            check(not self.errors and self.owner is not None)
            assert self.owner is not None
            self.owner.publish()  # Existing immutable enrollment record/CAS.
            self.stop.clear()
            self.thread = threading.Thread(target=self._serve)
            self.thread.start()
            until = time.monotonic() + 5
            while not self.owner.accept_ready.is_set():
                check(self.thread.is_alive() and not self.errors and time.monotonic() < until)
                self.stop.wait(0.001)

    def stop_worker(self):
        """Drain enrollment only; retain listeners/member/native custody for restart."""
        check(self.pid == os.getpid())
        with self.lock:
            self.stop.set()
            if self.thread is not None:
                self.thread.join()  # No timeout/cancel of accepted metadata/native work.

    def close(self):
        check(self.pid == os.getpid())
        with self.lock:
            if self.closed:
                return
            self.stop_worker()
            if self.owner is not None:
                self.owner.close()
            if self.plan is not None:
                self.plan.close()
            for port in self.ports.values():
                port[0].close()
            self.closed = True  # Preserve original files/records/bound node; no physical release.
