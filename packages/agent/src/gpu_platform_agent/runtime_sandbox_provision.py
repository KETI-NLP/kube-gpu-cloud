"""CPU first factory on ORIGINAL claim/bootstrap/dispatch custody.

Only the installed sole creator with an already authenticated, held original
kernel caller may call this post-mount factory. No image extraction, OCI rewrite,
mount, native effect, key generation, positive provider or new accountant here.
Partial publication consumes the original claim; recovery uses its old journal.
This is not yet the source Publish/precreate/launch-owner assembly.
"""

import os

from gpu_platform_evidence import digest

from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.runtime_cri import CRINativeOptions
from gpu_platform_agent.runtime_cri_peer import CRICallerScope, ShimIdentity
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from gpu_platform_agent.runtime_handler import SandboxRuntimeHandler
from gpu_platform_agent.runtime_provision import ProvisionError, check, claim_custody
from gpu_platform_agent.runtime_sandbox_execution import SandboxExecutionTarget, SandboxSpec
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
):
    """Retain first custody only, using the SAME original creator lease.

    Current CPU permission/ownership/source/independent OS deadline must all
    pass before the one-shot claim and after each I/O. Preparation/ACK is not
    that authority. A typed caller must be authenticated BEFORE any image or
    provisioning call, not fabricated from request argv/PID or metadata.
    """
    authority = None
    try:
        check(type(target) is SandboxExecutionTarget and type(policy) is SandboxSpec)
        check(type(preparation) is OriginalSandboxMemberPreparation)
        check(preparation.pid == os.getpid())  # Before inherited thread-owned locks.
        check(type(original_shim) is ShimIdentity and type(caller_scope) is CRICallerScope)
        check(type(cri) is CRINativeOptions and callable(current_reader) and callable(clock))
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
            )
            began = aware(clock())

            def current():
                caller_current()
                preparation._refresh()
                state = current_reader(target, "create")
                now = aware(clock())
                check(began <= now)
                validate_current(state, target, launch=True, now=now)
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
                fresh = current_reader(target, "create")
                after = aware(clock())
                check(now <= after)
                validate_current(fresh, target, launch=True, now=after)
                caller_current()

            current()
            with sealed_binary(binary, binary_sha256):
                pass  # Approved original ELF verified; never executed by this factory.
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
            claim_custody(policy.bundle, bundle_pin, target, native, journal_directory, key_file)
            current()
            authority = RuntimeDispatchAuthority(
                journal_directory,
                target,
                native.custody_sha256,
                key,
                current_reader=current_reader,
                sandbox_preparation=preparation,
                create=True,
            )
            native.authority = authority
            handler = SandboxRuntimeHandler(authority, native, original_shim, clock=clock)
            with authority.lease(target, "state"):
                current()
            receipt = bootstrap.retain(handler, key_file=key_file)
            with authority.lease(target, "state"):
                current()
            return handler, receipt
    except Exception:
        if authority is not None:
            authority.close()
        # Never unlink a partial claim/bootstrap/history or create another root.
        raise ProvisionError() from None
