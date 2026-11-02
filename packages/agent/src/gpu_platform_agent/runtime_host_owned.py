"""Joint ORIGINAL CPU/GPU Owned recovery; no new creator or release authority.

Both original signed journals stay in their existing custody and all effects
use their original handlers. No discovery, adoption, source admission, launch,
shared parent/root teardown, Unknown retry, GPU return or accounting here.
"""

import os
from contextlib import ExitStack, contextmanager

from gpu_platform_evidence import digest

from gpu_platform_agent.runtime_gpu_app_cleanup import (
    STAGES,
    all_member_leases,
    cleanup_apps,
    prerequisite,
)
from gpu_platform_agent.runtime_gpu_current import check
from gpu_platform_agent.runtime_gpu_owned_graph import OwnedGPUHostGraph, restore_owned_graph
from gpu_platform_agent.runtime_sandbox_host_recovery import OwnedSandboxHost, restore_owned_sandbox
from gpu_platform_agent.scoped_runtime_guard import aware, validate_current


class HostOwnedRecoveryError(ValueError):
    def __init__(self):
        super().__init__("RuntimeHostOwnedRecoveryRejected")


def _member(target):
    """Same original workload/Pod, NOT equal CID/spec/allocation or new grant."""
    return (
        target.binding.model_dump_json(),
        target.group_id,
        target.generation,
        target.rank,
        target.boot_id,
        target.pod_uid,
        target.start_before,
        target.scope,
    )


def _sandbox_permissions(sandbox, operation="state"):
    check(type(sandbox) is OwnedSandboxHost)
    sandbox.current()
    h = sandbox.runtime.handler
    with h.authority.lease(h.native.target, operation) as lease:
        h._binding()
        validate_current(lease.current(), h.native.target, launch=False, now=aware(h.clock()))
    sandbox.current()


def cleanup_sandbox(sandbox, *, _owner=None):
    """Existing CPU stages, shared by joint cleanup and original CPU-only S1.

    CPU-only callers must have NO recorded GPU inventory, not a failed GPU
    verification. The original handler retains all effects/Unknown semantics.
    """
    check(type(sandbox) is OwnedSandboxHost)
    if _owner is not None:
        from gpu_platform_agent.runtime_initial_joint_cleanup import OriginalInitialSandboxCleanup

        check(type(_owner) in {OwnedHostRecovery, OriginalInitialSandboxCleanup})
        check(_owner.sandbox is sandbox)

    def permissions(operation="state"):
        sandbox.current()
        if _owner is not None:
            _owner._permissions(sandbox_operation=operation)
        else:
            check("gpu_references" not in sandbox.snapshot["operations"])
            _sandbox_permissions(sandbox, operation)
        sandbox.current()

    h = sandbox.runtime.handler
    with h.authority.lease(h.native.target, "state"):
        permissions()
        results = []
        for operation in STAGES:
            status = prerequisite(h.authority.journal.state())
            check("device-deny" not in status["required_operations"])
            if operation not in status["pending_operations"]:
                continue
            permissions(operation)
            answer = (
                sandbox.stop_deadline(operation.removeprefix("deadline-stop-"))
                if operation.startswith("deadline-stop-")
                else sandbox.invoke(operation)
            )
            results.append(answer)
            permissions(operation)
            check(h.authority.journal.state()["operations"][operation]["exit_code"] == 0)
        permissions()
        receipt = prerequisite(h.authority.journal.state())
        return dict(
            sandbox_reference_sha256=digest(sandbox.reference),
            sandbox_receipt=receipt,
            sandbox_results=results,
            original_app_cleanup_recorded=receipt["original_app_cleanup_recorded"],
            parent_stopped=False,
            root_detached=False,
            physical_release_verified=False,
            settlement_authorized=False,
        )


class OwnedHostRecovery:
    def __init__(self, gpu, sandbox, *, clock):
        check(type(gpu) is OwnedGPUHostGraph and type(sandbox) is OwnedSandboxHost)
        check(callable(clock))
        self.gpu, self.sandbox, self.clock = gpu, sandbox, clock
        self.pid, self.closed = os.getpid(), False
        self.pin = self._policy()
        self.current()

    def _policy(self):
        return (
            self.gpu,
            self.sandbox,
            self.clock,
            self.pid,
            digest(self.gpu.snapshot),
            digest(self.sandbox.reference),
        )

    def current(self):
        try:
            check(not self.closed and self.pid == os.getpid() and self.pin == self._policy())
            g, s = self.gpu, self.sandbox
            check(g.journal is s.journal and g.plan == s.plan and g.actor == s.actor)
            check(g.snapshot == s.snapshot)
            check(not g.root_control_only and not g.installation_control_only)
            g.current()
            s.current()
            check(g.nodes and set(g.nodes) == set(g.refs))
            cpu_target = s.runtime.handler.native.target
            member = _member(cpu_target.member)
            cids = set()
            for node in g.nodes.values():
                check(_member(node.handler.native.target) == member)
                cid = node.handler.native.target.container_id
                check(cid != cpu_target.container_id and cid not in cids)
                cids.add(cid)
                node._binding(node.target_sha256, node.custody_sha256)
            s.current()
            g.current()
        except Exception:
            raise HostOwnedRecoveryError() from None

    def _permissions(self, *, gpu_operation="state", sandbox_operation="state"):
        """Fresh all-member rights before/after every existing effect.

        GPU-only stages require CPU Owned state rights, not CPU device rights.
        CPU effects additionally require their exact operation's Owned rights.
        Original readers independently enforce native control access/currentness.
        """
        self.current()
        self.gpu._permissions(gpu_operation)
        h = self.sandbox.runtime.handler
        with h.authority.lease(h.native.target, sandbox_operation) as lease:
            h._binding()
            validate_current(
                lease.current(), h.native.target, launch=False, now=aware(self.clock())
            )
        self.current()

    @contextmanager
    def _leases(self):
        # Consistent borrower -> GPU root -> CPU order. Nested existing
        # cleanup/handler leases are reentrant. No new mutex/store or inversion.
        with all_member_leases(self.gpu):
            h = self.sandbox.runtime.handler
            with h.authority.lease(h.native.target, "state"):
                self.current()
                yield

    def cleanup(self):
        """GPU apps before CPU sandbox; partial durable receipts survive failure.

        No CPU effect until every GPU app prerequisite is known. Unknown remains
        unresolved, including an Unknown original creation despite kill/delete.
        Closing this session never dispatches cleanup automatically.
        """
        try:
            with self._leases():
                self._permissions()
                gpu = cleanup_apps(self.gpu, _owner=self)
                check(gpu["original_app_cleanup_recorded"])
                cpu = cleanup_sandbox(self.sandbox, _owner=self)
                self._permissions()
                return cpu | dict(
                    inventory_sha256=gpu["inventory_sha256"],
                    gpu=gpu,
                )
        except Exception:
            raise HostOwnedRecoveryError() from None

    def cri_view(self, execution_sha256, *, allow_unconfirmed_start=False):
        """Private read-only first wire, never recreate/resend after restart."""
        from gpu_platform_agent.runtime_host_cri_custody import owned_view

        try:
            return owned_view(
                self, execution_sha256, allow_unconfirmed_start=allow_unconfirmed_start
            )
        except Exception:
            raise HostOwnedRecoveryError() from None


@contextmanager
def restore_owned_host(
    journal,
    plan,
    *,
    actor,
    permission_remotes,
    sandbox_permission_remote,
    clock,
    link_pin_port=None,
):
    """All original flocks or no yielded session; S1 is borrowed, never closed.

    Missing legacy CPU reference, open/foreign GPU inventory or changed original
    identity fail closed. No replacement first creator/source/claim or scanning.
    """
    try:
        with _restore_owned_host(
            journal,
            plan,
            actor=actor,
            permission_remotes=permission_remotes,
            sandbox_permission_remote=sandbox_permission_remote,
            clock=clock,
            link_pin_port=link_pin_port,
        ) as owner:
            yield owner
    except Exception:
        # The existing GPU context closes/relabels a client-side exception on
        # unwind. Keep the whole-owner public error closed and consistent too.
        raise HostOwnedRecoveryError() from None


@contextmanager
def _restore_owned_host(
    journal,
    plan,
    *,
    actor,
    permission_remotes,
    sandbox_permission_remote,
    clock,
    link_pin_port,
):
    with ExitStack() as stack:
        try:
            gpu = stack.enter_context(
                restore_owned_graph(
                    journal,
                    plan,
                    actor=actor,
                    permission_remotes=permission_remotes,
                    clock=clock,
                    link_pin_port=link_pin_port,
                )
            )
            sandbox = stack.enter_context(
                restore_owned_sandbox(
                    journal,
                    plan,
                    actor,
                    permission_remote=sandbox_permission_remote,
                    clock=clock,
                )
            )
            owner = OwnedHostRecovery(gpu, sandbox, clock=clock)
            owner._permissions()
        except Exception:
            raise HostOwnedRecoveryError() from None
        try:
            yield owner
        finally:
            owner.closed = True
