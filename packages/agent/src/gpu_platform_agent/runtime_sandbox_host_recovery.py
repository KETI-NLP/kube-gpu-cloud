"""Owned CPU restoration from the exact original S1 reference.

Explicit approved current actor + original signed reader/journal/central rights.
Not a replacement creator, CRI ingress, GPU graph, physical return or accountant.
Missing legacy references fail; no directory discovery or first-request adoption.
"""

import os
from contextlib import ExitStack, contextmanager

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import public_key

from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_gpu_host_plan import GPUHostPlan, check
from gpu_platform_agent.runtime_handler import SandboxRuntimeHandler
from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote
from gpu_platform_agent.runtime_sandbox_current import (
    InstalledSandboxCurrent,
    SandboxNativeInstallation,
)
from gpu_platform_agent.runtime_sandbox_host_reference import verify_reference
from gpu_platform_agent.runtime_sandbox_member import SandboxPreparationError
from gpu_platform_agent.scoped_runtime_guard import RECOVERY


class SandboxHostRecoveryError(ValueError):
    def __init__(self):
        super().__init__("RuntimeSandboxHostRecoveryRejected")


def _deny_admission(_target):
    # Only the existing recovery-only bootstrap API needs this callable.
    # There is no surviving original creator lease to supply or replace.
    # Owned never calls it; any admission attempt fails unconditionally.
    raise SandboxPreparationError()


class OwnedSandboxHost:
    def __init__(self, journal, plan, actor, reader, runtime, reference, snapshot):
        check(type(journal) is S1InstallJournal and type(plan) is GPUHostPlan)
        check(type(actor) is ShimIdentity and type(reader) is InstalledSandboxCurrent)
        check(type(runtime) is bootstrap.RestoredRuntime)
        check(type(runtime.handler) is SandboxRuntimeHandler)
        self.journal, self.plan, self.actor = journal, plan, actor
        self.reader, self.runtime = reader, runtime
        self.reference, self.snapshot = reference, snapshot
        self.pid, self.closed = os.getpid(), False
        self.pin = self._policy()
        self.current()

    def _policy(self):
        return (
            self.journal,
            self.plan,
            self.actor,
            self.reader,
            self.runtime,
            digest(self.reference),
            digest(self.snapshot),
            self.pid,
        )

    def current(self):
        try:
            check(not self.closed and self.pid == os.getpid() and self.pin == self._policy())
            check(self.journal.host_read() == self.snapshot)
            check(verify_reference(self.journal, self.plan) == self.reference)
            h = self.runtime.handler
            check(type(h) is SandboxRuntimeHandler)
            j = h.authority.journal
            check(str(j.directory) == self.reference["directory"])
            check(j.binding == self.reference["binding"])
            check(public_key(j.key) == self.reference["public_key"])
            check(h.plan_sha256 == self.reference["plan_sha256"])
            check(self.reader.installation.controller.sha256 == self.reference["creator_sha256"])
            check(h.authority.sandbox_installation_reader is self.reader)
            self.reader.check_binding()
            check(h.authority.sandbox_recovery_only and self.reader.active_controller == self.actor)
            h._binding()
            check(self.journal.host_read() == self.snapshot)
        except Exception:
            raise SandboxHostRecoveryError() from None

    def invoke(self, operation):
        check(type(operation) is str and operation in RECOVERY)
        self.current()
        # Native/central current rights, leases, idempotency and Unknown remain
        # in the SAME original handler. No retries or reconstructed outcome.
        answer = self.runtime.handler.invoke(operation)
        self.current()
        return answer

    def observe_state(self):
        self.current()
        answer = self.runtime.handler.observe_state()
        self.current()
        return answer

    def stop_deadline(self, role):
        self.current()
        answer = self.runtime.handler.stop_deadline(role)
        self.current()
        return answer


@contextmanager
def restore_owned_sandbox(journal, plan, actor, *, permission_remote, clock):
    """Borrow S1; hold only original CPU dispatch flock, close all on failure.

    No source/preparation API, deadline install, native launch or GPU effects.
    A caller composing a whole GPU installation must separately restore and
    validate its existing closed Owned GPU graph before any whole-group cleanup.
    """
    check(type(actor) is ShimIdentity and actor.pid == os.getpid())
    check(type(permission_remote) is RuntimePermissionRemote and callable(clock))
    with ExitStack() as stack:
        try:
            snapshot = journal.host_read()
            ref = verify_reference(journal, plan)
            body, _, _, _ = bootstrap.load(ref["directory"], ref["bootstrap_sha256"])
            preparation = bootstrap.recover_sandbox_preparation(
                ref["directory"],
                ref["bootstrap_sha256"],
                permission_remote=permission_remote,
                creation_lease=_deny_admission,
            )
            installation = SandboxNativeInstallation.from_record(
                body["sandbox_native_installation"]["installation"]
            )
            reader = InstalledSandboxCurrent(installation, preparation, recovery_controller=actor)
            stack.callback(reader.close)
            runtime = bootstrap.restore(
                ref["directory"],
                ref["bootstrap_sha256"],
                current_reader=reader,
                sandbox_preparation=preparation,
                permission_remote=permission_remote,
                recovery_only=True,
                clock=clock,
            )
            stack.callback(runtime.close)
            check(journal.host_read() == snapshot)
            session = OwnedSandboxHost(journal, plan, actor, reader, runtime, ref, snapshot)
        except Exception:
            raise SandboxHostRecoveryError() from None
        try:
            yield session
        finally:
            session.closed = True
