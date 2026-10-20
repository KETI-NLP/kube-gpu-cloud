"""Late CRI service recovery from original signed GPU custody and held shim.

No fresh creation, PID discovery, Connect, bind, record rewrite, key/journal,
allocation/fence provider or accounting. The installation retains its listener
and original shim pidfd; this service owns only duplicates and restored custody.
"""

import hashlib
import os
import threading
from contextlib import contextmanager
from datetime import UTC, datetime

from gpu_platform_evidence import digest

from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_gpu_node
from gpu_platform_agent.runtime_cri_owner import CRIOwner
from gpu_platform_agent.runtime_cri_peer import CRIShimAuthorizer, ProcessHandle
from gpu_platform_agent.runtime_gpu_current import InstalledGPUCurrent
from gpu_platform_agent.runtime_permission_reader import (
    CentralRuntimePermissions,
    RuntimePermissionRemote,
)
from gpu_platform_agent.runtime_sandbox_process import OriginalNativeCurrentReader
from gpu_platform_agent.scoped_runc import DirectoryPin, opened


class CRIRecoveryError(ValueError):
    def __init__(self):
        super().__init__("RuntimeCRIRecoveryRejected")


def check(value):
    if not value:
        raise CRIRecoveryError()


def permission_policy(p):
    """Freeze the existing composition across activation I/O; no new grant."""
    return (
        p,
        p.authority,
        p.target,
        p.remote,
        p.original_reader,
        p.program,
        dict(p.ref),
        p.peer_sha256,
        p.gpu_binding_pin,
        None if p.gpu_binding is None else digest(p.gpu_binding),
    )


class RecoveredCRIOwner(CRIOwner):
    """Existing bounded BinaryName service; context exit stops and drains it.

    serve() uses this instance's stop event. close() waits for already accepted
    effects, never cancels/retries them or closes manager-owned original FDs.
    """

    def __init__(
        self,
        node,
        directory,
        receipt,
        original_handle,
        authorizer,
        listener,
        path,
        parent_pin,
        socket_pin,
        *,
        workers,
    ):
        self.node, self.directory, self.receipt = node, directory, receipt
        self.original_handle, self.authorizer = original_handle, authorizer
        body = bootstrap.load(directory, receipt)[0]
        self.directory_pin = DirectoryPin(**body["directory_pin"])
        p = authorizer.permissions
        self.policy = (
            node,
            directory,
            receipt,
            original_handle,
            authorizer,
            permission_policy(p),
            node.handler,
        )
        self.stop = threading.Event()
        super().__init__(
            listener,
            path,
            parent_pin,
            socket_pin,
            resolve_handler=self._resolve,
            authorize=authorizer,
            workers=workers,
        )

    def _current(self):
        super()._current()
        p, h = self.authorizer.permissions, self.node.handler
        check(
            self.policy
            == (
                self.node,
                self.directory,
                self.receipt,
                self.original_handle,
                self.authorizer,
                permission_policy(p),
                h,
            )
        )
        check(self.server.authorize is self.authorizer)
        check(self.server.resolve_handler == self._resolve)
        check(p.authority is h.authority and h.authority.current_reader is p)
        check(self.original_handle.inspect() == h.original_shim)
        with h.authority.lease(h.native.target, "state"):
            self.node._binding(h.target_sha256, h.custody_sha256)
            with opened(self.directory, directory=True) as fd:
                self.directory_pin.matches(fd)
                bootstrap.lock_bound(fd, h.authority.journal)
                check(hashlib.sha256(bootstrap.read_at(fd)).hexdigest() == self.receipt)

    def _resolve(self, container_id):
        self._current()
        check(container_id == self.node.handler.native.target.container_id)
        return self.node.handler

    def run(self, stop=None):
        check(stop is None or stop is self.stop)
        return super().run(self.stop)

    def serve(self):
        return self.run()

    def close(self):
        # Do not acquire a possibly inherited lock in a forked process.
        check(os.getpid() == self.owner_pid)
        self.stop.set()
        with self.running:  # base run releases only AFTER the executor drained
            self._close_locked()


@contextmanager
def restore(
    directory,
    bootstrap_sha256,
    *,
    original_handle,
    permission_remote,
    caller_executable_sha256,
    argv_prefix,
    listener,
    path,
    parent_pin,
    socket_pin,
    current_reader,
    head_reader=None,
    recovery_only=False,
    os_reader=None,
    clock=lambda: datetime.now(UTC),
    kernel=None,
    workers=4,
):
    """Installation-only composition; no inputs may be resolved from peer argv.

    The mandatory pidfd was retained BEFORE the old owner stopped. Its identity
    must equal original_shim in the ORIGINAL signed receipt. No pidfd_open of a
    newly discovered/reusable PID or invocation of the first-create factory.
    recovery_only retains existing Known/Unresolved rules without source access.
    """
    owner = authorizer = None
    try:
        check(type(original_handle) is ProcessHandle)
        check(type(permission_remote) is RuntimePermissionRemote)
        original = original_handle.inspect()
        installed_gpu = type(current_reader) is InstalledGPUCurrent
        with runtime_gpu_node.restore(
            directory,
            bootstrap_sha256,
            current_reader=current_reader,
            head_reader=head_reader,
            recovery_only=recovery_only,
            os_reader=os_reader,
            # A marked GPU bootstrap constructs its own ORIGINAL central mask.
            # Legacy history still uses the existing explicit wrapper below;
            # passing this input there must not upgrade an unmarked bootstrap.
            permission_remote=permission_remote if installed_gpu else None,
            clock=clock,
            kernel=kernel,
        ) as node:
            try:
                h = node.handler
                check(h.original_shim == original and h.native.cri is not None)
                if installed_gpu:
                    p = h.authority.current_reader
                    check(type(p) is CentralRuntimePermissions)
                    check(p.authority is h.authority)
                    # Preserve the original native-process guard restored BELOW
                    # the single central AND mask; never accept a bare callback.
                    native_reader = p.original_reader
                    check(type(native_reader) is OriginalNativeCurrentReader)
                    check(native_reader is h.authority.gpu_native_reader)
                    check(
                        native_reader.authority is h.authority and native_reader.native is h.native
                    )
                    check(native_reader.original_reader is current_reader)
                    native_reader._check()
                    check(p.remote is permission_remote and p.peer_sha256 == original.sha256)
                    check(p.target == h.native.target and p.program is h.native.gpu_spec.program)
                    p.check_gpu_binding()
                    current_reader.check_binding()
                else:
                    p = CentralRuntimePermissions(
                        h.authority,
                        h.native.target,
                        permission_remote,
                        original.sha256,
                        program=h.native.gpu_spec.program,
                    )
                retained_policy = permission_policy(p)
                # Current central Owned policy before service activation, bracketed
                # by the same held original kernel object. Not an allocation grant.
                p.authorize(original.sha256, h.target_sha256, h.custody_sha256, "state")
                check(h.authority.current_reader is p)
                check(permission_policy(p) == retained_policy)
                if installed_gpu:
                    p.check_gpu_binding()
                    current_reader.check_binding()
                check(original_handle.inspect() == original)
                authorizer = CRIShimAuthorizer(
                    original,
                    caller_executable_sha256,
                    argv_prefix,
                    permissions=p,
                    original_handle=original_handle,
                )
                owner = RecoveredCRIOwner(
                    node,
                    directory,
                    bootstrap_sha256,
                    original_handle,
                    authorizer,
                    listener,
                    path,
                    parent_pin,
                    socket_pin,
                    workers=workers,
                )
                yield owner
            finally:
                # Order matters: drain -> own listener duplicate -> own pidfd ->
                # restored authority. Original listener/pidfd remain manager-owned.
                if owner is not None:
                    owner.close()
                if authorizer is not None:
                    authorizer.close()
    except Exception:
        raise CRIRecoveryError() from None
