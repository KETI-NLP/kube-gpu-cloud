"""Original native BinaryName Owned worker with request-scoped signed custody.

An independently retained shim pidfd authenticates before restore. Idle service
does NOT hold dispatch flocks, so the scoped endpoint broker can review them.
Every effect uses the SAME original joint/native/central current paths. No fresh
admission, listener bind, PID discovery, creation replay or accounting.
"""

import json
import os
from contextlib import contextmanager

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent.runtime_cri import CRIInvocation
from gpu_platform_agent.runtime_cri_owner import CRIOwner
from gpu_platform_agent.runtime_cri_peer import (
    CRIShimAuthorizer,
    ProcessHandle,
    SandboxCRIShimAuthorizer,
    _caller_policy,
    _caller_scope,
)
from gpu_platform_agent.runtime_gpu_host_plan import check
from gpu_platform_agent.runtime_handler import RuntimeHandler, SandboxRuntimeHandler
from gpu_platform_agent.runtime_host_owned import restore_owned_host
from gpu_platform_agent.runtime_kubelet_outcome import owned_review

OPERATIONS = frozenset({"state", "terminate", "kill", "delete"})


class JointOwnedCRIShimAuthorizer:
    """Exact original CID/shim; authenticate FIRST, then restore on each request.

    No fallback boolean port. The supplied retained handle is borrowed; only
    our duplicate closes. Ordinary kernel/current failure denies publication.
    """

    def __init__(
        self,
        journal,
        plan,
        *,
        actor,
        permission_remotes,
        sandbox_permission_remote,
        clock,
        expected_snapshot_sha256,
        container_id,
        original_handle,
        caller_executable_sha256,
        argv_prefix,
        link_pin_port=None,
    ):
        self.shim = None
        self.pid, self.closed = os.getpid(), False
        try:
            check(type(original_handle) is ProcessHandle)
            sha(container_id)
            sha(expected_snapshot_sha256)
            _caller_policy(caller_executable_sha256, argv_prefix)
            self.journal, self.plan, self.actor = journal, plan, actor
            self.remotes = dict(permission_remotes)
            self.sandbox_remote, self.clock = sandbox_permission_remote, clock
            self.snapshot = journal.host_read()
            check(digest(self.snapshot) == expected_snapshot_sha256)
            self.cid, self.original_handle = container_id, original_handle
            self.caller_sha256, self.argv_prefix = caller_executable_sha256, argv_prefix
            self.link = link_pin_port
            with self._restore() as owner:
                handler = self._select(owner)
                self.original = handler.original_shim
                check(original_handle.inspect() == self.original)
                self.target = handler.target_sha256
                self.custody = handler.custody_sha256
                owner._permissions()
                # Immutable original references, NEVER cached permission bits.
                self.permission_refs = tuple(
                    (p.remote, canonical(p.ref))
                    for h in [
                        owner.sandbox.runtime.handler,
                        *(n.handler for n in owner.gpu.nodes.values()),
                    ]
                    for p in [h.authority.current_reader]
                )
                fd = original_handle.fd
                check(type(fd) is int and fd >= 0)
                self.shim = ProcessHandle(self.original, kernel_fd=fd)
                check(original_handle.inspect() == self.shim.inspect())
            self.policy = self._policy()
            self.current()
        except Exception:
            if self.shim is not None:
                self.shim.close()
            raise ValueError("RuntimeOriginalOwnedCRIWorkerRejected") from None

    def _policy(self):
        return (
            self.journal,
            self.plan,
            self.actor,
            tuple(self.remotes.items()),
            self.sandbox_remote,
            self.clock,
            digest(self.snapshot),
            self.cid,
            self.original_handle,
            self.shim,
            self.original,
            self.target,
            self.custody,
            self.permission_refs,
            self.caller_sha256,
            self.argv_prefix,
            self.link,
            self.pid,
        )

    def current(self):
        check(self.pid == os.getpid() and not self.closed and self._policy() == self.policy)
        self.clock()  # Existing approved actor/private credential custody only.
        check(self.journal.host_read() == self.snapshot)
        check(self.original_handle.inspect() == self.original)
        check(self.shim is not None and self.shim.inspect() == self.original)

    def _restore(self):
        return restore_owned_host(
            self.journal,
            self.plan,
            actor=self.actor,
            permission_remotes=self.remotes,
            sandbox_permission_remote=self.sandbox_remote,
            clock=self.clock,
            link_pin_port=self.link,
        )

    def _select(self, owner):
        found = [
            h
            for h in [owner.sandbox.runtime.handler, *(n.handler for n in owner.gpu.nodes.values())]
            if h.native.target.container_id == self.cid
        ]
        check(len(found) == 1)
        handler = found[0]
        check(type(handler) in {RuntimeHandler, SandboxRuntimeHandler})
        check(handler.native.cri is not None)
        return handler

    def __call__(self, *_):
        raise ValueError("RuntimeOriginalOwnedCRIWorkerRejected")

    def reject_resolver(self, _):
        # CRIServer must use our exact resolve_scope branch. Resolving a handler
        # before original peer authentication is never a compatible fallback.
        raise ValueError("RuntimeOriginalOwnedCRIWorkerRejected")

    @contextmanager
    def resolve_scope(self, identity, call, resolve_handler, *, peer_fd):
        try:
            self.current()  # Before any inherited/native mutex or restoration IO.
            check(type(call) is CRIInvocation and call.operation in OPERATIONS)
            check(call.container_id == self.cid and resolve_handler == self.reject_resolver)
            with _caller_scope(
                self.shim,
                identity,
                call,
                self.caller_sha256,
                self.argv_prefix,
                peer_fd=peer_fd,
            ) as caller_current:
                caller_current()
                self.current()
                with self._restore() as owner:
                    handler = self._select(owner)
                    check(
                        handler.target_sha256 == self.target
                        and handler.custody_sha256 == self.custody
                    )
                    check(handler.original_shim == self.original)
                    auth: CRIShimAuthorizer | SandboxCRIShimAuthorizer
                    if type(handler) is SandboxRuntimeHandler:
                        auth = SandboxCRIShimAuthorizer(
                            handler,
                            self.caller_sha256,
                            self.argv_prefix,
                            original_handle=self.shim,
                        )
                    else:
                        auth = CRIShimAuthorizer(
                            self.original,
                            self.caller_sha256,
                            self.argv_prefix,
                            permissions=handler.authority.current_reader,
                            original_handle=self.shim,
                        )
                    try:
                        with auth.resolve_scope(
                            identity,
                            call,
                            lambda _: handler,
                            peer_fd=peer_fd,
                        ) as (resolved, original_current):
                            check(resolved is handler)

                            def current():
                                self.current()
                                caller_current()
                                owner.current()
                                original_current()  # SAME operation/native/central lease.

                            current()
                            yield handler, current
                            current()
                    finally:
                        auth.close()
                caller_current()
                self.current()
        except Exception:
            raise ValueError("RuntimeOriginalOwnedCRIWorkerRejected") from None

    def close(self):
        check(self.pid == os.getpid())
        if not self.closed:
            self.closed = True
            if self.shim is not None:
                self.shim.close()

    @contextmanager
    def publication_scope(self, identity, call, *, peer_fd):
        """Fresh Owned review, then caller PID objects through metadata send.

        No native dispatch/grant here. Original receipt is already immutable.
        Native flocks MUST be released before ACK can reach the endpoint, whose
        post-RPC review independently opens the same journals. Legacy services
        retain their existing lease-through-send semantics unchanged.
        """
        self.current()
        check(
            type(call) is CRIInvocation
            and call.operation in OPERATIONS
            and call.container_id == self.cid
        )
        with _caller_scope(
            self.shim, identity, call, self.caller_sha256, self.argv_prefix, peer_fd=peer_fd
        ) as caller_current:
            # Effect/final native current ran under the original lease. ACK is
            # metadata, not another native grant. Repeat ALL central Owned
            # rights with fresh nonce, no expensive second native restoration.
            for remote, raw in self.permission_refs:
                ref = json.loads(raw)
                operation = call.operation if ref["target_sha256"] == self.target else "state"
                self.current()
                caller_current()
                owned_review(remote.inspect(ref, operation, "Owned"))
                caller_current()
                self.current()
            self.current()
            caller_current()
            yield
            caller_current()
            self.current()


class JointOwnedCRIOwner(CRIOwner):
    """Inherited original listener; request scopes own ALL native flocks.

    Caller drains/closes the service before closing its authorizer. Original
    manager listener/shim handles remain borrowed and survive metadata restart.
    """

    def __init__(self, listener, path, parent_pin, socket_pin, *, authorizer, workers=4):
        check(type(authorizer) is JointOwnedCRIShimAuthorizer)
        self.authorizer = authorizer
        super().__init__(
            listener,
            path,
            parent_pin,
            socket_pin,
            resolve_handler=authorizer.reject_resolver,
            authorize=authorizer,
            workers=workers,
        )

    def _current(self):
        super()._current()
        check(self.server.authorize is self.authorizer)
        check(self.server.resolve_handler == self.authorizer.reject_resolver)
        self.authorizer.current()  # NO native journal restoration during idle polling.
