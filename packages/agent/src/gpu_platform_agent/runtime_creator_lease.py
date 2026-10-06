"""Original creator RPC serialization with cross-thread source callbacks.

Requires the independently installed v5 creator ingress. Kernel handles/this
coordinator are NOT member/native/OS/allocation/fence authority. No spawn,
discovery, credentials, journal, timeout, retry, native cancel or owned cleanup.
"""

import os
import threading
from contextlib import contextmanager

from gpu_platform_evidence.allocation_lifecycle import NodeScope

from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget, SandboxSourceTarget
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget


class CreatorLeaseError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalCreatorLeaseRejected")


def check(value):
    if not value:
        raise CreatorLeaseError()


_MEMBER = object()  # Construction marker, NOT a credential or authority.


class OriginalDaemonCreator:
    """One installed original creator/daemon, shared by its member leases.

    Keep this SAME object over metadata worker restarts. The separate RPC lock
    is held over daemon IO; the metadata lock is NOT. A daemon callback can thus
    enter its existing creation lease on another thread while RPC waits for it.
    The trusted original creator must route ALL admission RPCs through rpc().
    v5 ingress excludes foreign processes, not hostile Root/delegated sockets.
    """

    def __init__(self, creator, daemon_handle, scope):
        try:
            check(type(creator) is type(daemon_handle) is KernelProcessHandle)
            check(type(scope) is NodeScope)
            self.creator, self.daemon_handle, self.scope = creator, daemon_handle, scope
            self.pid = os.getpid()
            self.creator_identity, self.daemon_identity = creator.inspect(), daemon_handle.inspect()
            check(self.creator_identity.pid == self.pid)
            check(
                self.creator_identity.uid == os.getuid()
                and self.creator_identity.gid == os.getgid()
            )
            check(self.daemon_identity.parent_pid == self.pid)
            check(self.creator_identity.boot_id == self.daemon_identity.boot_id == scope.boot_id)
            check(self.creator_identity.namespaces == self.daemon_identity.namespaces)
            check(self.creator_identity.cgroup == self.daemon_identity.cgroup)
            check(
                (self.daemon_identity.uid, self.daemon_identity.gid) == (os.getuid(), os.getgid())
            )
            self.metadata = threading.RLock()
            self.operations = threading.Lock()
            self._closed = self._lost = False
            self.active_thread = self.active_member = None
            self.policy = self._policy()
            self.current()
        except Exception:
            raise CreatorLeaseError() from None

    def __repr__(self):
        return "OriginalDaemonCreator()"

    def _policy(self):
        return (
            self.creator,
            self.daemon_handle,
            self.scope,
            self.creator_identity,
            self.daemon_identity,
            self.pid,
            self.metadata,
            self.operations,
        )

    def _current(self):
        check(os.getpid() == self.pid and not self._closed and not self._lost)
        check(self.policy == self._policy())
        check(self.creator.inspect() == self.creator_identity)
        check(self.daemon_handle.inspect() == self.daemon_identity)

    def current(self):
        try:
            check(os.getpid() == self.pid)
            with self.metadata:
                self._current()
        except Exception:
            raise CreatorLeaseError() from None

    def member(self, target):
        self.current()
        check(type(target) is SandboxMemberTarget and target.scope == self.scope)
        return OriginalSandboxCreationLease(self, target, _seal=_MEMBER)

    def application(self, target):
        """Bind an installation-supplied original GPU target, not a CRI request.

        The authenticated original store/enrollment must already have derived
        this target. This metadata lease is not allocation/current authority,
        a pre-CID plan, enrollment, a global hardware lock or recovery adoption.
        GPU and CPU RPCs share this SAME creator; no second daemon/lock is made.
        """
        self.current()
        check(type(target) is RuntimeTarget and target.scope == self.scope)
        return OriginalGPUCreationLease(self, target, _seal=_MEMBER)

    def close(self):
        """Close metadata admission only, even after lost current/authority.

        Do not wait for RPC (which may wait for a callback), close borrowed
        kernel handles or cancel accepted native work. Existing signed Owned
        cleanup/recovery is independent of this fresh-admission coordinator.
        """
        check(os.getpid() == self.pid)
        with self.metadata:
            self._closed = True


class _OriginalCreationLease:
    """Shared original RPC/callback machinery; not a public generic target."""

    def __init__(self, owner, target, *, _seal=None):
        check(_seal is _MEMBER and type(owner) is OriginalDaemonCreator)
        check(type(target) is self._kind() and target.scope == owner.scope)
        self.owner, self.target, self.sha256 = owner, target, target.sha256
        self._lost = False
        self.policy = owner, target, self.sha256, type(self)
        self.current()

    def __repr__(self):
        return type(self).__name__ + "()"

    def _kind(self):
        check(type(self) in {OriginalSandboxCreationLease, OriginalGPUCreationLease})
        return SandboxMemberTarget if type(self) is OriginalSandboxCreationLease else RuntimeTarget

    def _current(self):
        self.owner._current()
        check(not self._lost and self.policy == (self.owner, self.target, self.sha256, type(self)))
        check(type(self.target) is self._kind())
        check(self.target.sha256 == self.sha256 and self.target.scope == self.owner.scope)

    def current(self):
        try:
            check(os.getpid() == self.owner.pid)
            with self.owner.metadata:
                self._current()
        except Exception:
            raise CreatorLeaseError() from None

    def check_service(self, creator, daemon_handle, target):
        self.current()
        check(creator is self.owner.creator and daemon_handle is self.owner.daemon_handle)
        check(type(target) is self._kind() and target.sha256 == self.sha256)

    def _target(self, target):
        from gpu_platform_agent.runtime_sandbox_execution import SandboxExecutionTarget

        if self._kind() is SandboxMemberTarget and type(target) in {
            SandboxSourceTarget,
            SandboxExecutionTarget,
        }:
            target = target.member
        check(type(target) is self._kind() and target.sha256 == self.sha256)

    @contextmanager
    def __call__(self, target):
        """Existing creation_lease callback, reentrant ONLY for metadata.

        Unlike rpc(), it does not acquire the RPC lock. Any callback failure
        consumes this member's preparation; no fresh member/worker recapture.
        """
        check(os.getpid() == self.owner.pid)
        self._target(target)
        with self.owner.metadata:
            try:
                self._current()
                yield
                self._target(target)
                self._current()
            except BaseException as error:
                self._lost = True
                if isinstance(error, Exception):
                    raise CreatorLeaseError() from None
                raise

    @contextmanager
    def rpc(self, target):
        """Serialize creator daemon IO without blocking its source callbacks.

        A raised/lost response leaves effects uncertain, consumes the original
        coordinator and prevents admission replay. No physical release follows.
        """
        check(os.getpid() == self.owner.pid)
        self._target(target)
        with self.owner.metadata:
            self.current()
            check(self.owner.active_thread != threading.get_ident())  # Reject nested RPC, not hang.
        with self.owner.operations:
            with self.owner.metadata:
                self.current()
                check(self.owner.active_thread is self.owner.active_member is None)
                self.owner.active_thread, self.owner.active_member = (
                    threading.get_ident(),
                    self.sha256,
                )
            try:
                yield
                with self.owner.metadata:
                    self._target(target)
                    self._current()
                    check(
                        self.owner.active_thread == threading.get_ident()
                        and self.owner.active_member == self.sha256
                    )
            except BaseException as error:
                with self.owner.metadata:
                    self._lost = self.owner._lost = True
                if isinstance(error, Exception):
                    raise CreatorLeaseError() from None
                raise
            finally:
                with self.owner.metadata:
                    self.owner.active_thread = self.owner.active_member = None


class OriginalSandboxCreationLease(_OriginalCreationLease):
    """Same original CPU member reference, including its source/execution wrappers."""


class OriginalGPUCreationLease(_OriginalCreationLease):
    """Exact original GPU RuntimeTarget only; no CPU fallback or current grant."""
