"""Kernel incarnation checks for an explicitly bound ORIGINAL shim caller.

No shim discovery/adoption, credential issuance, journal, allocation or fence.
The installer supplies the original shim identity and fixed caller argv prefix.
Interpreter identity/argv is NOT Python code provenance or GPU ownership.
"""

import ctypes
import fcntl
import os
import select
import socket
from contextlib import contextmanager
from dataclasses import asdict, dataclass

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import sha, uuid

from gpu_platform_agent.oci_deadline import bounded_read, start_ticks
from gpu_platform_agent.runtime_cri import CRIInvocation
from gpu_platform_agent.runtime_permission_reader import CentralRuntimePermissions
from gpu_platform_agent.scoped_runc import (
    _validated_file,
    executable_sha256,
    file_identity,
    path_parts,
)
from gpu_platform_agent.systemd_deadline import local_boot


class CRIPeerError(ValueError):
    def __init__(self):
        super().__init__("RuntimeCRIShimPeerRejected")


def check(value):
    if not value:
        raise CRIPeerError()


def _socket_pidfd(connection):
    return connection.getsockopt(socket.SOL_SOCKET, 77)


_CALLER_TOKEN = object()  # Process-local construction marker, NOT a credential.


class CRICallerScope:
    """Only a held original kernel caller can supply this first-factory guard."""

    def __init__(self, parent, call, reader, *, _seal=None):
        check(_seal is _CALLER_TOKEN and type(parent) is ShimIdentity)
        check(type(call) is CRIInvocation and callable(reader))
        self.parent, self.call, self.reader = parent, call, reader
        self.owner_pid, self.closed = os.getpid(), False
        self.policy = parent, call, reader, self.owner_pid

    def __call__(self):
        check(not self.closed and self.owner_pid == os.getpid())
        check((self.parent, self.call, self.reader, self.owner_pid) == self.policy)
        self.reader()

    def close(self):
        self.closed = True

    def __enter__(self):
        self()
        return self

    def __exit__(self, *_):
        self.close()


@contextmanager
def socket_peer_handle(connection):
    """Original socket peer PID object, NOT pidfd_open of its reusable PID.

    Linux SO_PEERPIDFD=77. Unsupported/denied kernels fail closed; no fallback.
    Own only this newly returned CLOEXEC handle, not request-supplied rights.
    """
    fd = None
    try:
        check(type(connection) is socket.socket and connection.family == socket.AF_UNIX)
        check(connection.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) == socket.SOCK_SEQPACKET)
        fd = _socket_pidfd(connection)
        check(type(fd) is int and fd >= 0 and not os.get_inheritable(fd))
        yield fd
    except Exception:
        raise CRIPeerError() from None
    finally:
        if fd is not None:
            os.close(fd)


@dataclass(frozen=True)
class ShimIdentity:
    """Installation readback, not a grant; restore must retain this exact value."""

    pid: int
    parent_pid: int
    start_ticks: int
    boot_id: str
    uid: int
    gid: int
    executable_sha256: str
    cgroup: str
    namespaces: tuple

    def __post_init__(self):
        check(type(self.pid) is int and 0 < self.pid < 2**31)
        check(type(self.parent_pid) is int and 0 <= self.parent_pid < 2**31)
        check(type(self.start_ticks) is int and 0 <= self.start_ticks < 2**64)
        check(all(type(v) is int and 0 <= v < 2**32 for v in (self.uid, self.gid)))
        check(
            self.start_ticks > 0
            or (self.pid == 1 and self.parent_pid == 0 and self.uid == self.gid == 0)
        )
        uuid(self.boot_id)
        sha(self.executable_sha256)
        path_parts(self.cgroup) if self.cgroup != "/" else None
        check(type(self.namespaces) is tuple and len(self.namespaces) == 3)
        check(
            all(
                type(pair) is tuple
                and len(pair) == 2
                and all(type(v) is int and v >= 0 for v in pair)
                for pair in self.namespaces
            )
        )

    @property
    def sha256(self):
        return digest({"profile": "runtime-cri-shim-incarnation/v1", **asdict(self)})

    @classmethod
    def inspect(cls, pid):
        """Read exact supplied PID, never find a shim by name/labels/ancestor scan."""
        return cls._inspect(pid, local_boot)

    @classmethod
    def inspect_kernel(cls, pid):
        """Transport installer always uses actual kernel boot, not source policy.

        Fixed 128MiB transport bound admits the actual node kubelet ELF; the
        source-policy inspect() retains its separate 64MiB bound. Same exact
        incarnation checks; no boot reader/size/provider selected by the caller.
        This is listener custody, not source membership/allocation authority.
        """
        return cls._inspect(
            pid,
            lambda: bounded_read("/proc/sys/kernel/random/boot_id").decode("ascii").strip(),
            maximum_executable=128 * 1024 * 1024,
        )

    @classmethod
    def _inspect(
        cls, pid, boot_reader, *, maximum_executable=64 * 1024 * 1024, executable_pin=None
    ):
        try:
            check(type(pid) is int and 0 < pid < 2**31)
            boot = boot_reader()
            before = bounded_read(f"/proc/{pid}/stat")
            ticks = start_ticks(before, pid)
            fields = before.rpartition(b") ")[2].split()
            check(fields[0] not in {b"Z", b"X", b"x"})
            parent = int(fields[1])
            status = {}
            for line in bounded_read(f"/proc/{pid}/status").splitlines():
                name, _, values = line.partition(b":")
                if name in {b"Uid", b"Gid", b"Tgid"}:
                    check(name not in status)
                    status[name] = tuple(int(v) for v in values.split())
            check(status[b"Tgid"] == (pid,))
            check(all(len(status[n]) == 4 and len(set(status[n])) == 1 for n in (b"Uid", b"Gid")))
            cg = bounded_read(f"/proc/{pid}/cgroup")
            check(cg.startswith(b"0::/") and cg.endswith(b"\n") and cg.count(b"\n") == 1)
            namespaces = tuple(
                (s.st_dev, s.st_ino)
                for s in (os.stat(f"/proc/{pid}/ns/{n}") for n in ("mnt", "pid", "user"))
            )
            # Intentional kernel magic link, never a user-selected executable path.
            fd = os.open(f"/proc/{pid}/exe", os.O_RDONLY | os.O_CLOEXEC)
            try:
                check(maximum_executable in {64 * 1024 * 1024, 128 * 1024 * 1024})
                if executable_pin is None:
                    executable = executable_sha256(fd, maximum_executable)
                else:
                    if type(executable_pin) is _SealedKernelExecutable:
                        executable = executable_pin.current(fd, pid, maximum_executable)
                    else:
                        from gpu_platform_agent.runtime_gpu_infrastructure import (
                            _InfrastructureExecutable,
                        )

                        check(type(executable_pin) is _InfrastructureExecutable)
                        executable = executable_pin.current(fd, pid)
            finally:
                os.close(fd)
            check(start_ticks(bounded_read(f"/proc/{pid}/stat"), pid) == ticks)
            check(boot_reader() == boot)
            return cls(
                pid,
                parent,
                ticks,
                boot,
                status[b"Uid"][0],
                status[b"Gid"][0],
                executable,
                cg[3:-1].decode("ascii"),
                namespaces,
            )
        except Exception:
            raise CRIPeerError() from None


class _SealedKernelExecutable:
    """One original held, fully sealed ELF; immutable bytes, NOT permission.

    No global cache or PID lookup on reuse. A held descriptor prevents inode
    reuse; WRITE/GROW/SHRINK/SEAL are rechecked by the existing file validator.
    Ordinary linked executables never enter this optimization.
    """

    original: ShimIdentity
    owner_pid: int
    fd: int | None
    identity: tuple
    sha256: str
    pin: tuple

    @classmethod
    def capture(cls, original):
        check(cls is _SealedKernelExecutable and type(original) is ShimIdentity)
        fd: int | None = os.open(f"/proc/{original.pid}/exe", os.O_RDONLY | os.O_CLOEXEC)
        try:
            assert fd is not None
            before = os.fstat(fd)
            if before.st_nlink != 0:
                return None  # Keep the existing fresh whole-ELF hash path.
            sha256 = executable_sha256(fd, 128 * 1024 * 1024)
            check(sha256 == original.executable_sha256)
            check(file_identity(before) == file_identity(os.fstat(fd)))
            value = cls()
            value.original, value.owner_pid = original, os.getpid()
            value.fd = fd
            value.identity, value.sha256 = file_identity(before), sha256
            value.pin = original, value.owner_pid, fd, value.identity, sha256
            value.current(fd, original.pid, 128 * 1024 * 1024)
            fd = None
            return value
        finally:
            if fd is not None:
                os.close(fd)

    def current(self, fd, pid, maximum):
        check(type(self) is _SealedKernelExecutable and self.fd is not None)
        assert self.fd is not None
        check(self.owner_pid == os.getpid() and pid == self.original.pid)
        check(self.pin == (self.original, self.owner_pid, self.fd, self.identity, self.sha256))
        check(maximum in {64 * 1024 * 1024, 128 * 1024 * 1024})
        for descriptor in (self.fd, fd):
            check(not os.get_inheritable(descriptor))
            check(fcntl.fcntl(descriptor, fcntl.F_GETFL) & os.O_ACCMODE == os.O_RDONLY)
            info = _validated_file(descriptor, maximum, executable=True, sealed_executable=True)
            check(info.st_nlink == 0 and file_identity(info) == self.identity)
        return self.sha256

    def close(self):
        if self.fd is not None:
            fd, self.fd = self.fd, None
            os.close(fd)


class ProcessHandle:
    """Hold one original kernel PID object; never fall back to a reusable PID."""

    def __init__(self, original, *, kernel_fd=None):
        self.fd = None
        try:
            check(type(original) is ShimIdentity)
            self.original, self.owner_pid = original, os.getpid()
            if kernel_fd is None:
                func = ctypes.CDLL(None, use_errno=True).pidfd_open
                func.argtypes, func.restype = [ctypes.c_int, ctypes.c_uint], ctypes.c_int
                fd = func(original.pid, 0)
            else:
                check(type(kernel_fd) is int and kernel_fd >= 0)
                fd = os.dup(kernel_fd)
            check(fd >= 0)
            self.fd = fd
            os.set_inheritable(fd, False)
            s = os.fstat(fd)
            self.fd_identity = (s.st_dev, s.st_ino, s.st_mode)
            self.inspect()
        except BaseException as error:
            try:
                self.close()
            finally:
                if isinstance(error, Exception):
                    raise CRIPeerError() from None
                raise error

    def inspect(self):
        try:
            check(self.fd is not None and self.owner_pid == os.getpid())
            fd = self.fd
            assert fd is not None
            s = os.fstat(fd)
            check((s.st_dev, s.st_ino, s.st_mode) == self.fd_identity)
            poll = select.poll()
            poll.register(fd, select.POLLIN)
            check(not poll.poll(0))
            rows = bounded_read(f"/proc/self/fdinfo/{fd}").splitlines()
            pids = [row.split(b":", 1)[1].strip() for row in rows if row.startswith(b"Pid:")]
            check(pids == [str(self.original.pid).encode()])
            check(self._read_identity() == self.original)
            check(not poll.poll(0))
            return self.original
        except Exception:
            raise CRIPeerError() from None

    def _read_identity(self):
        return ShimIdentity.inspect(self.original.pid)

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


class KernelProcessHandle(ProcessHandle):
    """Same held PID object for original listener transport installation only.

    Fixed actual kernel inspector, never an injected current/positive provider.
    Ownership stays with the original manager across owner-service restarts.
    """

    def _read_identity(self):
        if not hasattr(self, "_sealed_executable"):
            self._sealed_executable = _SealedKernelExecutable.capture(self.original)
            self._sealed_executable_pin = self._sealed_executable
        check(self._sealed_executable is self._sealed_executable_pin)
        if self._sealed_executable is None:
            return ShimIdentity.inspect_kernel(self.original.pid)
        check(type(self._sealed_executable) is _SealedKernelExecutable)
        return ShimIdentity._inspect(
            self.original.pid,
            lambda: bounded_read("/proc/sys/kernel/random/boot_id").decode("ascii").strip(),
            maximum_executable=128 * 1024 * 1024,
            executable_pin=self._sealed_executable,
        )

    def close(self):
        try:
            sealed = getattr(self, "_sealed_executable", None)
            if sealed is not None:
                sealed.close()
        finally:
            super().close()


def _caller_policy(executable_sha256, argv_prefix):
    sha(executable_sha256)
    check(type(argv_prefix) is tuple and 1 <= len(argv_prefix) <= 8)
    check(all(type(v) is str and v and "\x00" not in v for v in argv_prefix))
    check(sum(len(v.encode()) for v in argv_prefix) <= 32768)
    path_parts(argv_prefix[0])


@contextmanager
def _caller_scope(shim, identity, call, executable_sha256, argv_prefix, *, peer_fd):
    """One original accepted kernel child, shared by first and retained custody."""
    _caller_policy(executable_sha256, argv_prefix)
    check(type(call) is CRIInvocation)
    check(type(identity) is tuple and len(identity) == 3)
    check(all(type(v) is int for v in identity))
    check(type(peer_fd) is int and peer_fd >= 0)
    parent = shim.inspect()
    child = ShimIdentity.inspect(identity[0])
    check((child.uid, child.gid) == identity[1:] == (parent.uid, parent.gid))
    check(child.parent_pid == parent.pid and child.boot_id == parent.boot_id)
    check(child.cgroup == parent.cgroup and child.namespaces == parent.namespaces)
    check(child.executable_sha256 == executable_sha256)
    with ProcessHandle(child, kernel_fd=peer_fd) as handle:

        def recheck():
            shim.inspect()
            handle.inspect()
            raw = bounded_read(f"/proc/{child.pid}/cmdline")
            check(raw.endswith(b"\x00") and 0 < len(raw) <= 65536)
            argv = tuple(v.decode("utf-8") for v in raw[:-1].split(b"\x00"))
            check(argv[: len(argv_prefix)] == argv_prefix)
            check(CRIInvocation.parse(argv[len(argv_prefix) :]) == call)
            shim.inspect()
            handle.inspect()

        recheck()
        guard = CRICallerScope(parent, call, recheck, _seal=_CALLER_TOKEN)
        try:
            yield guard
        finally:
            guard.close()


class CRIShimAuthorizer:
    """Exact parent/child incarnation + current CENTRAL scope under original lease.

    Parent is NOT guessed from the first connecting client. The sole creator
    supplies its original installed shim identity and binds its digest to the
    existing CentralRuntimePermissions. Both pidfds remain held across effects.
    Neither caller PID/UID nor a successful permission snapshot grants native
    allocation, independent deadline, fence, physical return or settlement.
    """

    def __init__(
        self, original, caller_executable_sha256, argv_prefix, *, permissions, original_handle=None
    ):
        self.shim = None
        try:
            check(type(original) is ShimIdentity)
            _caller_policy(caller_executable_sha256, argv_prefix)
            check(type(permissions) is CentralRuntimePermissions)
            check(permissions.peer_sha256 == original.sha256)
            check(permissions.target.boot_id == original.boot_id)
            check(original_handle is None or type(original_handle) is ProcessHandle)
            if original_handle is not None:
                check(original_handle.inspect() == original)
            self.original_handle = original_handle
            self.permissions, self.caller_sha256, self.argv_prefix = (
                permissions,
                caller_executable_sha256,
                argv_prefix,
            )
            self.policy = (permissions, caller_executable_sha256, argv_prefix, original_handle)
            self.permission_policy = (
                permissions.authority,
                permissions.target,
                permissions.remote,
                permissions.original_reader,
                permissions.program,
                dict(permissions.ref),
                permissions.peer_sha256,
            )
            if original_handle is None:
                self.shim = ProcessHandle(original)
            else:
                # Closing between inspect and dup must NOT turn None into the
                # legacy pidfd_open branch. Preserve one concrete held FD only.
                retained_fd = original_handle.fd
                check(type(retained_fd) is int and retained_fd >= 0)
                self.shim = ProcessHandle(original, kernel_fd=retained_fd)
            if original_handle is not None:
                check(original_handle.inspect() == original)
        except Exception:
            self.close()
            raise CRIPeerError() from None

    def __call__(self, *_):
        # Do not degrade to before/after callbacks without the held call scope.
        raise CRIPeerError()

    def _policy_current(self):
        check(
            (self.permissions, self.caller_sha256, self.argv_prefix, self.original_handle)
            == self.policy
        )
        p = self.permissions
        check(
            self.permission_policy
            == (
                p.authority,
                p.target,
                p.remote,
                p.original_reader,
                p.program,
                p.ref,
                p.peer_sha256,
            )
        )

    @contextmanager
    def scope(self, identity, handler, call, *, peer_fd):
        """Compatibility port for an already resolved original handler."""
        with self.resolve_scope(identity, call, lambda _: handler, peer_fd=peer_fd) as (_, again):
            yield again

    @contextmanager
    def resolve_scope(self, identity, call, resolve_handler, *, peer_fd):
        """Authenticate BEFORE invoking an installation-owned resolver.

        Hold the original lease and both kernel PID objects through resolver
        I/O, binding checks and native effect. Resolution is not permission to
        create a new journal/target or infer allocation from a connecting peer.
        """
        from gpu_platform_agent.runtime_handler import RuntimeHandler

        try:
            check(self.shim is not None and type(call) is CRIInvocation)
            check(callable(resolve_handler))
            shim = self.shim
            assert shim is not None
            p = self.permissions
            check(call.container_id == p.target.container_id)
            with (
                p.authority.lease(p.target, call.operation),
                _caller_scope(
                    shim, identity, call, self.caller_sha256, self.argv_prefix, peer_fd=peer_fd
                ) as kernel_current,
            ):
                handler = None

                def recheck():
                    check(self.shim is shim)
                    self._policy_current()
                    parent = shim.inspect()
                    if self.original_handle is not None:
                        check(self.original_handle.inspect() == parent)
                    kernel_current()
                    if handler is not None:
                        check(
                            type(handler) is RuntimeHandler
                            and handler.authority is p.authority
                            and handler.target_sha256 == p.target.sha256
                            and handler.custody_sha256 == p.ref["custody_sha256"]
                        )
                        handler._binding()
                        call.binding(handler.native)
                    check(
                        p.authorize(
                            parent.sha256,
                            p.target.sha256,
                            p.ref["custody_sha256"],
                            call.operation,
                        )
                        is None
                    )
                    # Slow central I/O cannot carry a stale incarnation forward.
                    check(self.shim is shim)
                    self._policy_current()
                    if self.original_handle is not None:
                        check(self.original_handle.inspect() == parent)
                    kernel_current()

                recheck()
                handler = resolve_handler(call.container_id)
                check(type(handler) is RuntimeHandler)
                # Neither slow resolver I/O nor binding reads may carry
                # revoked permission/replaced process identity into Create.
                recheck()
                yield handler, recheck
        except Exception:
            raise CRIPeerError() from None

    def close(self):
        if self.shim is not None:
            self.shim.close()
            self.shim = None


class SandboxCRIShimAuthorizer:
    """Original held pause shim/caller + CPU current on the existing lease.

    Installation resolves an ALREADY bound CPU handler. Authentication happens
    before that resolver, and current/identity bracket every I/O and effect.
    This does not manufacture a first factory, permission, deadline or journal.
    Missing CPU native authority cannot be replaced by the GPU callback port.
    """

    def __init__(self, handler, caller_executable_sha256, argv_prefix, *, original_handle):
        from gpu_platform_agent.runtime_handler import SandboxRuntimeHandler

        self.shim = None
        try:
            check(type(handler) is SandboxRuntimeHandler)
            check(type(original_handle) is ProcessHandle)
            _caller_policy(caller_executable_sha256, argv_prefix)
            handler._binding()
            check(original_handle.inspect() == handler.original_shim)
            self.handler, self.original_handle = handler, original_handle
            self.caller_sha256, self.argv_prefix = caller_executable_sha256, argv_prefix
            self.owner_pid = os.getpid()
            self.policy = (
                handler,
                original_handle,
                caller_executable_sha256,
                argv_prefix,
                self.owner_pid,
            )
            fd = original_handle.fd
            check(type(fd) is int and fd >= 0)  # Never fall back to pidfd_open.
            self.shim = ProcessHandle(handler.original_shim, kernel_fd=fd)
            check(original_handle.inspect() == self.shim.inspect())
        except Exception:
            self.close()
            raise CRIPeerError() from None

    def __call__(self, *_):
        raise CRIPeerError()  # No before/after boolean callback downgrade.

    def _policy_current(self):
        check(self.owner_pid == os.getpid() and self.shim is not None)
        check(
            self.policy
            == (
                self.handler,
                self.original_handle,
                self.caller_sha256,
                self.argv_prefix,
                self.owner_pid,
            )
        )
        self.handler._binding()
        check(self.original_handle.inspect() == self.handler.original_shim)

    @contextmanager
    def resolve_scope(self, identity, call, resolve_handler, *, peer_fd):
        from gpu_platform_agent.scoped_runtime_guard import LAUNCH, aware, validate_current

        try:
            self._policy_current()  # Before taking any inherited mutex.
            check(type(call) is CRIInvocation and callable(resolve_handler))
            handler = self.handler
            check(call.container_id == handler.native.target.container_id)
            shim = self.shim
            assert shim is not None
            with (
                handler.authority.lease(handler.native.target, call.operation) as lease,
                _caller_scope(
                    shim, identity, call, self.caller_sha256, self.argv_prefix, peer_fd=peer_fd
                ) as kernel_current,
            ):
                # Fix this phase for the WHOLE call, including after effect.
                # A new Known receipt cannot downgrade its own current checks.
                new_admission = call.operation in LAUNCH and lease.lookup() is None

                def recheck():
                    self._policy_current()
                    check(self.handler is handler and self.shim is shim)
                    check(shim.inspect() == handler.original_shim)
                    kernel_current()
                    call.binding(handler.native)
                    if new_admission and handler.installer is not None:
                        # Resolver admission precedes handler.invoke(). Connect
                        # only this original installer's successful receipts;
                        # current_launch still reads OS metadata and native rights.
                        handler.authority.native_deadline_gate = handler.installer.launch_gate()
                    current = lease.current_launch() if new_admission else lease.current()
                    validate_current(
                        current,
                        handler.native.target,
                        launch=new_admission,
                        now=aware(handler.clock()),
                    )
                    # Central/native reads cannot carry a replaced original
                    # caller or mutated custody into the resolver/effect.
                    self._policy_current()
                    check(self.handler is handler and self.shim is shim)
                    kernel_current()

                recheck()
                check(resolve_handler(call.container_id) is handler)
                recheck()
                yield handler, recheck
                recheck()
        except Exception:
            raise CRIPeerError() from None

    def close(self):
        if self.shim is not None:
            self.shim.close()
            self.shim = None
        # Only our held duplicate. Original listener/handle/native journal/
        # factory/Unknown/accounting remain with the original installer.


class CRIFirstCreateAuthorizer:
    """Pre-Create manager handoff -> authenticated FIRST original factory.

    The original manager enters ManagedShimEndpoint.scope BEFORE Task.Create,
    supplies approved OCI/factory inputs and keeps that origin scope until the
    first call finishes. Its ORIGINAL creation lease protects capture/current
    and the first worker/factory, not a cross-thread wait for BinaryName. Never
    adopted from the client.
    Kernel/closed routing checks precede handoff writes. The existing factory
    performs provider/current and central NewAdmission BEFORE its original claim.
    After factory, delegate to the existing journal-bound CRIShimAuthorizer.
    No new authority/key/store/accounting or positive allocation provider.
    """

    def __init__(
        self,
        origin,
        caller_executable_sha256,
        argv_prefix,
        *,
        target,
        handoff,
        factory,
        input_plan=None,
    ):
        from gpu_platform_evidence.runtime_allocation import INTENT

        from gpu_platform_agent.runtime_cri import CRINativeOptions
        from gpu_platform_agent.runtime_cri_mount_inputs import DeferredCRIInputs
        from gpu_platform_agent.runtime_cri_origin import ShimOrigin
        from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote
        from gpu_platform_agent.runtime_sandbox_inputs import DeferredSandboxInputs
        from gpu_platform_agent.runtime_sandbox_member import SandboxSourceTarget
        from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget

        original_handle = None
        try:
            check(
                type(origin) is ShimOrigin and type(target) in {RuntimeTarget, SandboxSourceTarget}
            )
            sandbox = type(target) is SandboxSourceTarget
            if not sandbox:
                check(
                    target.spec_sha256 == "0" * 64 and target.allocation_binding_profile == INTENT
                )
            check(type(handoff) is dict and type(factory) is dict)
            _caller_policy(caller_executable_sha256, argv_prefix)
            endpoint = origin.endpoint
            check(
                endpoint.container_id == target.container_id and endpoint.boot_id == target.boot_id
            )
            check(handoff["directory"] == endpoint.bundle)
            check(handoff["directory_pin"] == endpoint.bundle_pin)
            lease = factory["creation_lease"]
            check(callable(lease) and handoff["creation_lease"] is lease)
            check(type(factory["cri"]) is CRINativeOptions)
            if sandbox:
                check(type(input_plan) is DeferredSandboxInputs)
                check(type(origin.original_handle) is ProcessHandle)
            else:
                check(type(factory["permission_remote"]) is RuntimePermissionRemote)
            check(not factory.keys() & {"peer_sha256", "original_shim", "caller_scope"})
            with lease(target):
                original = origin.current()
                if input_plan is not None:
                    check(
                        type(input_plan)
                        is (DeferredSandboxInputs if sandbox else DeferredCRIInputs)
                    )
                    input_plan.bind(target, handoff, factory)
                if sandbox:
                    # Duplicate the ORIGINAL already-held endpoint handle. Not
                    # pidfd_open of a first caller's parent or a reusable PID.
                    original_fd = origin.original_handle.fd
                    check(type(original_fd) is int and original_fd >= 0)
                    original_handle = ProcessHandle(original, kernel_fd=original_fd)
                    check(origin.original_handle.inspect() == original_handle.inspect() == original)
            self.origin, self.target, self.original = origin, target, original
            self.caller_sha256, self.argv_prefix = caller_executable_sha256, argv_prefix
            self.handoff, self.factory = dict(handoff), dict(factory)
            self.creation_lease, self.owner_pid = lease, os.getpid()
            self.input_plan = input_plan
            self.original_handle = original_handle
            self.policy = (
                origin,
                target,
                original,
                caller_executable_sha256,
                argv_prefix,
                lease,
                self.owner_pid,
                input_plan,
                original_handle,
            )
            self.inputs = dict(handoff), dict(factory)
            self.started, self.closed = False, False
            self.node = self.receipt = self.bound = None
        except Exception:
            if original_handle is not None:
                original_handle.close()
            raise CRIPeerError() from None

    def __call__(self, *_):
        raise CRIPeerError()  # Never a truthy callback/fallback port.

    def _current(self):
        check(not self.closed and self.owner_pid == os.getpid())
        check(
            (
                self.origin,
                self.target,
                self.original,
                self.caller_sha256,
                self.argv_prefix,
                self.creation_lease,
                self.owner_pid,
                self.input_plan,
                self.original_handle,
            )
            == self.policy
        )
        check((self.handoff, self.factory) == self.inputs)
        if self.original_handle is not None:
            check(self.original_handle.inspect() == self.original)

    def _create(self, factory_guard):
        from gpu_platform_agent.runtime_cri_bundle import create_cri_node
        from gpu_platform_agent.runtime_sandbox_member import SandboxSourceTarget

        handoff = self.handoff
        if type(self.target) is SandboxSourceTarget:
            from gpu_platform_agent.runtime_bootstrap import RestoredRuntime
            from gpu_platform_agent.runtime_sandbox_provision import create_sandbox

            self.input_plan.bind(self.target, handoff, self.factory)
            target, policy = self.input_plan.materialize(factory_guard)
            factory_guard()
            inputs = {
                k: v for k, v in self.factory.items() if k not in {"creation_lease", "preparation"}
            }
            handler, receipt = create_sandbox(
                target,
                policy,
                self.factory["preparation"],
                original_shim=self.original,
                caller_scope=factory_guard,
                bundle_pin=handoff["directory_pin"],
                **inputs,
            )
            return RestoredRuntime(handler), receipt, self.original
        if self.input_plan is not None:
            self.input_plan.bind(self.target, handoff, self.factory)
            program, image = self.input_plan.materialize(factory_guard)
            factory_guard()
            handoff = handoff | {"program": program, "image": image}
        return create_cri_node(
            self.target,
            origin=self.origin,
            handoff=handoff,
            factory=self.factory,
            caller_scope=factory_guard,
        )

    def resolve_handler(self, container_id):
        """Only the SAME published local object; no lookup/provision/restore."""
        self._current()
        check(self.node is not None and container_id == self.target.container_id)
        assert self.node is not None
        return self.node.handler

    @contextmanager
    def _first_lease(self):
        from gpu_platform_agent.runtime_creator_lease import (
            OriginalGPUCreationLease,
            OriginalGPUPlanCreationLease,
        )

        lease = self.creation_lease
        if type(lease) in {OriginalGPUCreationLease, OriginalGPUPlanCreationLease}:
            # Decide first vs bound AFTER waiting for the original metadata
            # lock. A competing first Create may have bound the authorizer
            # while we waited. Known/Owned must not request new admission.
            with lease.owner.metadata:
                if self.bound is not None:
                    yield
                else:
                    with lease(self.target):
                        yield
        else:
            with lease(self.target):
                yield

    @contextmanager
    def resolve_scope(self, identity, call, resolve_handler, *, peer_fd):
        try:
            self._current()
            check(type(call) is CRIInvocation and callable(resolve_handler))
            if self.bound is not None:
                # SAME bound authorizer/kernel/caller/central signed custody.
                # Fresh native effects still take authority's host deny check;
                # Known/Unresolved/Owned never reacquire a creation/source lease.
                with self.bound.resolve_scope(
                    identity, call, resolve_handler, peer_fd=peer_fd
                ) as resolved:
                    check(resolved[0] is self.resolve_handler(call.container_id))
                    yield resolved
                return
            # The original provider serializes first genesis against other CRI,
            # endpoint/spec writers and revocation, not a newly invented mutex.
            with self._first_lease():
                self._current()
                if self.bound is not None:
                    with self.bound.resolve_scope(
                        identity, call, resolve_handler, peer_fd=peer_fd
                    ) as resolved:
                        check(resolved[0] is self.resolve_handler(call.container_id))
                        yield resolved
                    return
                check(not self.started and call.operation == "create")
                call._binding(self.target, self.handoff["directory"], self.factory["cri"])
                check(self.origin.current() == self.original)
                original_fd = None if self.original_handle is None else self.original_handle.fd
                if self.original_handle is not None:
                    check(type(original_fd) is int and original_fd >= 0)
                with (
                    ProcessHandle(self.original, kernel_fd=original_fd) as shim,
                    _caller_scope(
                        shim, identity, call, self.caller_sha256, self.argv_prefix, peer_fd=peer_fd
                    ) as kernel_current,
                ):
                    self._current()
                    kernel_current()
                    check(self.origin.current() == self.original)
                    # From here uncertainty cannot be retried with another
                    # genesis. Retained original bootstrap/journal owns recovery.
                    self.started = True

                    def factory_current():
                        self._current()
                        check(self.origin.current() == self.original)
                        kernel_current()
                        if self.input_plan is not None:
                            self.input_plan.admission_current()

                    with CRICallerScope(
                        self.original, call, factory_current, _seal=_CALLER_TOKEN
                    ) as factory_guard:
                        self.node, self.receipt, original = self._create(factory_guard)
                        if "gpu_host_runtime" in self.factory or self.handoff.get(
                            "gpu_managed", False
                        ):
                            from gpu_platform_agent.cgroup_device_boundary import (
                                DeviceBoundaryPolicy,
                            )
                            from gpu_platform_agent.cgroup_device_infrastructure import (
                                InfrastructureDeviceBoundaryPolicy,
                            )
                            from gpu_platform_agent.runtime_gpu_host_runtime import (
                                OriginalGPUHostRuntime,
                            )

                            runtime = self.factory.get("gpu_host_runtime")
                            policy = self.factory.get("gpu_kernel_policy")
                            check(
                                type(runtime) is OriginalGPUHostRuntime
                                and type(policy)
                                in {DeviceBoundaryPolicy, InfrastructureDeviceBoundaryPolicy}
                            )
                            assert runtime is not None
                            check(
                                self.original_handle is None
                                and self.handoff.get("gpu_managed") is True
                            )
                            runtime.prepare_native(
                                self.node,
                                self.creation_lease,
                                policy,
                                caller_scope=factory_guard,
                                bootstrap_sha256=self.receipt,
                            )
                        if (
                            self.original_handle is not None
                            and self.node.handler.installer is not None
                        ):
                            # Prepared original node/bootstrap is retained BEFORE
                            # OS effects. Failure cannot restart genesis or erase
                            # an Unresolved unit result. Never an incoming flag.
                            for role in ("anchor", "timer"):
                                factory_guard()
                                self.node.handler.install_deadline(role)
                                factory_guard()
                    kernel_current()
                    self._current()
                    check(original == self.original == self.node.handler.original_shim)
                    check(self.origin.current() == self.original)
                    if self.original_handle is not None:
                        self.bound = SandboxCRIShimAuthorizer(
                            self.node.handler,
                            self.caller_sha256,
                            self.argv_prefix,
                            original_handle=self.original_handle,
                        )
                    else:
                        self.bound = CRIShimAuthorizer(
                            original,
                            self.caller_sha256,
                            self.argv_prefix,
                            permissions=self.node.handler.authority.current_reader,
                        )
                    with self.bound.resolve_scope(
                        identity, call, lambda _: self.node.handler, peer_fd=peer_fd
                    ) as (handler, current):

                        def recheck():
                            self._current()
                            check(self.origin.current() == self.original)
                            kernel_current()
                            current()

                        recheck()
                        yield handler, recheck
                        recheck()
        except Exception:
            raise CRIPeerError() from None

    def close(self):
        self.closed = True
        if self.bound is not None:
            self.bound.close()
        if self.original_handle is not None:
            self.original_handle.close()
        # Manager owns the original node/journal and origin scope. No cancellation,
        # claim/bootstrap deletion, rollback, Unknown or accounting mutation here.
