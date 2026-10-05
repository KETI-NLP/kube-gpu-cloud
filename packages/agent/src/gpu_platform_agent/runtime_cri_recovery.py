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

from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_gpu_node
from gpu_platform_agent.runtime_cri_owner import CRIOwner
from gpu_platform_agent.runtime_cri_peer import CRIShimAuthorizer, ProcessHandle
from gpu_platform_agent.runtime_permission_reader import (
    CentralRuntimePermissions,
    RuntimePermissionRemote,
)
from gpu_platform_agent.scoped_runc import DirectoryPin, opened


class CRIRecoveryError(ValueError):
    def __init__(self):
        super().__init__("RuntimeCRIRecoveryRejected")


def check(value):
    if not value:
        raise CRIRecoveryError()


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
            p,
            p.remote,
            p.original_reader,
            p.program,
            dict(p.ref),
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
                p,
                p.remote,
                p.original_reader,
                p.program,
                p.ref,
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
        with runtime_gpu_node.restore(
            directory,
            bootstrap_sha256,
            current_reader=current_reader,
            head_reader=head_reader,
            recovery_only=recovery_only,
            os_reader=os_reader,
            clock=clock,
            kernel=kernel,
        ) as node:
            try:
                h = node.handler
                check(h.original_shim == original and h.native.cri is not None)
                p = CentralRuntimePermissions(
                    h.authority,
                    h.native.target,
                    permission_remote,
                    original.sha256,
                    program=h.native.gpu_spec.program,
                )
                # Current central Owned policy before service activation, bracketed
                # by the same held original kernel object. Not an allocation grant.
                p.authorize(original.sha256, h.target_sha256, h.custody_sha256, "state")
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
