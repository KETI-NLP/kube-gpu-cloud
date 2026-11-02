"""Initial failed GPU installation + original CPU cleanup, NOT GPU native rights.

Reuse exact signed references, control-only graph, CPU handler/journal and
existing cleanup stages. No parent/root effects, fabricated Ready, native GPU
dispatch, new admission, Unknown retry, physical return or accounting.
"""

import os
from contextlib import ExitStack, contextmanager

from gpu_platform_evidence import digest, runtime_dispatch

from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.boundary_journal import SignedDispatchJournal
from gpu_platform_agent.runtime_gpu_app_cleanup import all_member_leases, app_receipts
from gpu_platform_agent.runtime_gpu_current import check
from gpu_platform_agent.runtime_gpu_owned_graph import OwnedGPUHostGraph, _restore_graph
from gpu_platform_agent.runtime_gpu_parent_stop import current_control_members
from gpu_platform_agent.runtime_host_owned import (
    HostOwnedRecoveryError,
    _member,
    _sandbox_permissions,
    cleanup_sandbox,
)
from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote
from gpu_platform_agent.runtime_sandbox_host_recovery import OwnedSandboxHost, restore_owned_sandbox


def needs_initial_cleanup(inventory):
    """Signed original routing only, never exception-based fallback/currentness.

    The factory rechecks all original locks/known pin/empty app records. An
    Unknown/missing pin cannot gain control by selecting this path.
    """
    check(inventory["closed"] and inventory["root"] is not None)
    ref = inventory["root"]
    _, key, _, _ = bootstrap.load(ref["directory"], ref["bootstrap_sha256"])
    with SignedDispatchJournal(
        ref["directory"], ref["binding"], key, contract=runtime_dispatch, create=False
    ) as raw:
        boundary = raw.state()["gpu_kernel_boundary"]
        return boundary is not None and boundary["ready"] is False


class OriginalInitialSandboxCleanup:
    """Concrete closed initial graph + CPU native owner, never an RPC provider."""

    def __init__(self, gpu, sandbox):
        check(type(gpu) is OwnedGPUHostGraph and type(sandbox) is OwnedSandboxHost)
        self.gpu, self.sandbox, self.pid, self.closed = gpu, sandbox, os.getpid(), False
        receipts = app_receipts(gpu)
        self.proof = dict(
            inventory_sha256=digest(gpu.inventory),
            member_heads={
                sha: dict(head=r["head"], sequence=r["sequence"]) for sha, r in receipts.items()
            },
        )
        check(all(r["original_app_cleanup_recorded"] for r in receipts.values()))
        self.pin = self._policy()
        self.current()

    def _policy(self):
        return (
            self.gpu,
            self.sandbox,
            self.pid,
            digest(self.gpu.snapshot),
            digest(self.sandbox.reference),
            digest(self.proof),
        )

    def current(self):
        check(not self.closed and os.getpid() == self.pid and self.pin == self._policy())
        g, s = self.gpu, self.sandbox
        check(g.journal is s.journal and g.plan == s.plan and g.actor == s.actor)
        check(g.snapshot == s.snapshot == g.journal.host_read())
        check(g.installation_control_only and g.root_control_only)
        g.no_app_dispatch()
        check(g.root_node is not None)
        boundary = g.root_node.handler.authority.journal.state()["gpu_kernel_boundary"]
        check(boundary["ready"] is False)
        s.current()
        target = s.runtime.handler.native.target
        cids = set()
        for node in g.nodes.values():
            other = node.handler.native.target
            check(_member(other) == _member(target.member))
            check(other.container_id != target.container_id and other.container_id not in cids)
            cids.add(other.container_id)
        current_control_members(g, self.proof)
        s.current()
        check(g.journal.host_read() == g.snapshot)

    def _permissions(self, *, sandbox_operation="state"):
        self.current()
        _sandbox_permissions(self.sandbox, sandbox_operation)
        self.current()

    def cleanup(self):
        try:
            with all_member_leases(self.gpu):
                h = self.sandbox.runtime.handler
                with h.authority.lease(h.native.target, "state"):
                    self._permissions()
                    result = cleanup_sandbox(self.sandbox, _owner=self)
                    self._permissions()
                    return result | dict(
                        inventory_sha256=digest(self.gpu.inventory),
                        gpu_members=app_receipts(self.gpu),
                        cleanup_scope="OriginalInitialInstallationSandbox",
                        GPU_native_effects=0,
                    )
        except Exception:
            raise HostOwnedRecoveryError() from None


@contextmanager
def restore_initial_sandbox(
    journal, plan, *, actor, permission_remotes, sandbox_permission_remote, clock, link_pin_port
):
    """Original borrower->root->CPU locks; no ordinary native fallback.

    CPU's existing checked clock also verifies all GPU control-only rights and
    signed empty app history around its own slow HTTP/native IO. That GPU
    reader keeps the BASE clock, so it cannot recursively create a positive.
    """
    check(type(sandbox_permission_remote) is RuntimePermissionRemote and callable(clock))
    with ExitStack() as stack:
        try:
            gpu = stack.enter_context(
                _restore_graph(
                    journal,
                    plan,
                    actor=actor,
                    permission_remotes=permission_remotes,
                    clock=clock,
                    link_pin_port=link_pin_port,
                    _installation_control_only=True,
                )
            )
            snapshot = gpu.snapshot
            boundary = gpu.root_node.handler.authority.journal.state()["gpu_kernel_boundary"]
            check(boundary["ready"] is False)
            receipts = app_receipts(gpu)
            proof = dict(
                inventory_sha256=digest(gpu.inventory),
                member_heads={
                    sha: dict(head=r["head"], sequence=r["sequence"]) for sha, r in receipts.items()
                },
            )

            def checked_clock():
                check(gpu.journal.host_read() == snapshot)
                current_control_members(gpu, proof)
                return clock()

            remote = RuntimePermissionRemote(
                sandbox_permission_remote.transport, clock=checked_clock
            )
            sandbox = stack.enter_context(
                restore_owned_sandbox(
                    journal, plan, actor, permission_remote=remote, clock=checked_clock
                )
            )
            owner = OriginalInitialSandboxCleanup(gpu, sandbox)
            owner._permissions()
        except Exception:
            raise HostOwnedRecoveryError() from None
        try:
            yield owner
        finally:
            owner.closed = True
