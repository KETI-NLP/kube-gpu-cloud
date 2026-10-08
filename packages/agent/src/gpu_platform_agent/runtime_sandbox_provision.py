"""CPU first factory on ORIGINAL claim/bootstrap/dispatch custody.

Only the installed sole creator with an already authenticated, held original
kernel caller may call this post-mount factory. No image extraction, OCI rewrite,
mount, native effect, key generation, positive provider or new accountant here.
Partial publication consumes the original claim; recovery uses its old journal.
Source Publish/precreate supplies these same inputs; it is not native authority.
"""

import os

from gpu_platform_evidence import digest

from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.oci_deadline import OCIDeadline
from gpu_platform_agent.runtime_cri import CRINativeOptions
from gpu_platform_agent.runtime_cri_peer import CRICallerScope, ShimIdentity
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from gpu_platform_agent.runtime_handler import SandboxRuntimeHandler
from gpu_platform_agent.runtime_permission_reader import (
    CentralRuntimePermissions,
    RuntimePermissionRemote,
    reference,
    sandbox_permission_binding,
)
from gpu_platform_agent.runtime_provision import ProvisionError, check, claim_custody
from gpu_platform_agent.runtime_sandbox_current import InstalledSandboxCurrent
from gpu_platform_agent.runtime_sandbox_execution import (
    SandboxExecutionTarget,
    SandboxSpec,
    validate_preparation_current,
)
from gpu_platform_agent.runtime_sandbox_member import OriginalSandboxMemberPreparation
from gpu_platform_agent.scoped_runc import (
    DirectoryPin,
    ScopedRunc,
    file_bytes,
    opened,
    sealed_binary,
)
from gpu_platform_agent.scoped_runtime_guard import aware, validate_current
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_agent.systemd_deadline import DeadlinePlan, SystemdDeadlineReader
from gpu_platform_agent.systemd_deadline_install import SystemdDeadlineInstaller


def create_sandbox(
    target,
    policy,
    preparation,
    *,
    original_shim,
    caller_scope,
    cri,
    binary,
    binary_sha256,
    runtime_root,
    root_pin,
    bundle_pin,
    journal_directory,
    key_file,
    current_reader,
    clock,
    permission_remote=None,
    deadline_anchor_sha256=None,
    os_reader=None,
    host_reference=None,
):
    """Retain first custody only, using the SAME original creator lease.

    Current CPU permission/ownership/source must pass before the one-shot claim
    and after each I/O. A configured original OS plan permits effects-free
    preparation before independent enforcement exists; native launch still
    requires it. Legacy native-only admission is unchanged. Preparation/ACK is
    not that authority. A typed caller must be authenticated BEFORE any image or
    provisioning call, not fabricated from request argv/PID or metadata.
    """
    authority = None
    try:
        check(type(target) is SandboxExecutionTarget and type(policy) is SandboxSpec)
        check(type(preparation) is OriginalSandboxMemberPreparation)
        check(preparation.pid == os.getpid())  # Before inherited thread-owned locks.
        if host_reference is not None:
            from gpu_platform_agent.runtime_sandbox_host_reference import (
                OriginalSandboxHostReferenceCapture,
            )

            check(type(host_reference) is OriginalSandboxHostReferenceCapture)
            check(host_reference.preparation is preparation)
        check(type(original_shim) is ShimIdentity and type(caller_scope) is CRICallerScope)
        check(type(cri) is CRINativeOptions and callable(current_reader) and callable(clock))
        plan = (
            None if deadline_anchor_sha256 is None else DeadlinePlan(target, deadline_anchor_sha256)
        )
        installed = type(current_reader) is InstalledSandboxCurrent
        if installed:
            check(plan is not None and current_reader.preparation is preparation)
            check(os_reader is None)  # Never replace authenticated PID1 with busctl/callback.
        if plan is None:
            check(os_reader is None and policy.deadline_parent_group is None)
        else:
            check(permission_remote is not None)
            check(policy.deadline_parent_group == "/system.slice/" + plan.service)
            if not installed:
                os_reader = SystemdDeadlineReader(plan) if os_reader is None else os_reader
                check(
                    type(os_reader) is SystemdDeadlineReader
                    and os_reader.plan.sha256 == plan.sha256
                )
        if permission_remote is not None:
            from gpu_platform_agent.authority_relay import AuthorityRemote

            check(type(permission_remote) is RuntimePermissionRemote)
            check(permission_remote is preparation.remote)
            check(type(permission_remote.transport) is AuthorityRemote)
            remote_pin = (
                permission_remote.transport,
                permission_remote.transport.server,
                permission_remote.transport.kind,
            )
        check(type(root_pin) is type(bundle_pin) is DirectoryPin)
        check(preparation.target.sha256 == target.member.sha256)
        check(original_shim.boot_id == target.member.boot_id)
        check(caller_scope.parent == original_shim and caller_scope.call.operation == "create")
        caller_scope.call._binding(target, policy.bundle, cri)
        caller_scope()

        def caller_current():
            caller_scope()
            # Same ORIGINAL mounted view, not identical bytes in another ns.
            # Per-thread read only; no setns/mount or host namespace change.
            view = os.stat("/proc/thread-self/ns/mnt")
            check((view.st_dev, view.st_ino) == original_shim.namespaces[0])

        caller_current()
        if host_reference is not None:
            host_reference.current(preparation)  # Only AFTER original caller authentication.
        if installed:
            current_reader.original_view(original_shim)
            os_reader = current_reader.os_reader(plan)  # Actual OS I/O only AFTER caller auth.
        with preparation.creation_lease(preparation.target):
            preparation._refresh()
            receipt = decode_json(preparation.graph.receipt, "original sandbox receipt")
            check(digest(receipt) == target.receipt_sha256)
            check(receipt["container_id"] == target.container_id)
            native = ScopedRunc(
                target,
                authority=object(),
                binary=binary,
                binary_sha256=binary_sha256,
                root=runtime_root,
                root_pin=root_pin,
                bundle=policy.bundle,
                bundle_pin=bundle_pin,
                sandbox_spec=policy,
                cri=cri,
                oci_deadline=None
                if plan is None
                else OCIDeadline(plan, policy.deadline_parent_group),
            )
            if installed:
                current_reader.installation.native(native)  # Reject mismatched inputs BEFORE claim.
            permission_policy = (
                None
                if permission_remote is None
                else sandbox_permission_binding(
                    target, native.custody_sha256, permission_remote, original_shim.sha256
                )
            )
            began = aware(clock())

            def validate(state, now):
                if plan is None:
                    validate_current(state, target, launch=True, now=now)
                else:
                    check(os_reader.plan.sha256 == plan.sha256)
                    validate_preparation_current(state, target, now=now)

            def current():
                if permission_remote is not None:
                    check(
                        remote_pin
                        == (
                            permission_remote.transport,
                            permission_remote.transport.server,
                            permission_remote.transport.kind,
                        )
                    )
                caller_current()
                preparation._refresh()
                reader = current_reader if authority is None else authority.current_reader
                state = reader(target, "create")
                now = aware(clock())
                check(began <= now)
                validate(state, now)
                caller_current()
                preparation._refresh()
                with opened(runtime_root, directory=True) as fd:
                    root_pin.matches(fd)
                with opened(policy.bundle, directory=True) as fd:
                    bundle_pin.matches(fd)
                    leaf = os.open(
                        "config.json", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd
                    )
                    try:
                        policy.spec(file_bytes(leaf, 1048576), target, bundle=policy.bundle)
                    finally:
                        os.close(leaf)
                caller_current()
                preparation._refresh()
                fresh = reader(target, "create")
                after = aware(clock())
                check(now <= after)
                validate(fresh, after)
                caller_current()

            current()
            with sealed_binary(binary, binary_sha256):
                pass  # Approved original ELF verified; never executed by this factory.
            if plan is not None:
                with sealed_binary(plan.anchor, plan.anchor_sha256):
                    pass
            key = bootstrap.key_at(key_file)  # Existing installer key ONLY.
            with opened(policy.bundle, directory=True) as fd:
                bundle_pin.matches(fd)
                try:
                    os.stat("init.pid", dir_fd=fd, follow_symlinks=False)
                except FileNotFoundError:
                    pass
                else:
                    raise ProvisionError()
            current()
            if permission_remote is not None:
                # No journal exists yet: first admission has exactly one phase.
                permission_remote.inspect(
                    reference(target, native.custody_sha256), "create", "NewAdmission"
                )
                current()  # Re-read native/caller/clock AFTER central I/O.
            claim_custody(policy.bundle, bundle_pin, target, native, journal_directory, key_file)
            current()
            authority = RuntimeDispatchAuthority(
                journal_directory,
                target,
                native.custody_sha256,
                key,
                current_reader=current_reader,
                sandbox_preparation=preparation,
                sandbox_deadline_plan=plan,
                create=True,
            )
            native.authority = authority
            if installed:
                current_reader.bind(authority, native, plan)
            if plan is not None:
                from gpu_platform_agent.runtime_sandbox_process import SandboxNativeCurrentReader

                SandboxNativeCurrentReader(authority, native, clock=clock)
            if permission_remote is not None:
                # Must precede handler construction: CPU handler pins its reader.
                permissions = CentralRuntimePermissions(
                    authority, target, permission_remote, original_shim.sha256
                )
                check(permissions.cpu_binding == permission_policy)
            installer = (
                None
                if plan is None
                else SystemdDeadlineInstaller(authority, os_reader, clock=clock)
            )
            handler = SandboxRuntimeHandler(
                authority, native, original_shim, clock=clock, installer=installer
            )
            with authority.lease(target, "state"):
                current()
            receipt = bootstrap.retain(handler, key_file=key_file)
            if host_reference is not None:
                # SAME original receipt and S1 store, before returning the
                # first handler to deadline installation or native dispatch.
                host_reference.retain(handler, receipt)
            with authority.lease(target, "state"):
                current()
            return handler, receipt
    except Exception:
        if authority is not None:
            authority.close()
        # Never unlink a partial claim/bootstrap/history or create another root.
        raise ProvisionError() from None
