"""Receive a first, already prepared shim bundle into ORIGINAL native custody.

Trusted SOLE creator only, before native Create. No OCI rewrite, copy/extraction,
new rootfs/CNI/container/accountant or adoption of Known/Unresolved executions.
The creator supplies approval and serializes ordinary CRI/writers/revocation;
missing PID/claim and hashes are NOT allocation/fence or absence-of-effect proof.
"""

import hashlib
import os
import stat
from dataclasses import replace

from gpu_platform_contracts.serving_command import WATCHDOG_SHA256
from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent.gpu_device_spec import GPUSpec
from gpu_platform_agent.oci_deadline import OCIDeadline
from gpu_platform_agent.runtime_image import ImageRootfs
from gpu_platform_agent.runtime_program import ServingProgram
from gpu_platform_agent.runtime_provision import (
    InitialBundle,
    ProvisionError,
    check,
    mount_source_pin,
    network_pin,
    resolved_environment,
    source_pin,
    storage_current,
)
from gpu_platform_agent.scoped_runc import DirectoryPin, file_identity, opened
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget
from gpu_platform_agent.strict_json import decode_json
from gpu_platform_agent.systemd_deadline import DeadlinePlan


def create_cri_node(target, *, origin, handoff, factory, caller_scope=None):
    """Trusted first creator: managed shim -> SAME handoff/factory/journal.

    No client-selected genesis or warm adoption. The original provider's lease
    must exclude all competing ordinary CRI creation/endpoint/OCI writers and
    revocation throughout; nested existing handoff/factory leases are required.
    Return the original identity for existing CentralRuntimePermissions and
    CRIShimAuthorizer, NOT a new source or evidence grant. No native call occurs.
    """
    from gpu_platform_evidence.runtime_allocation import INTENT

    from gpu_platform_agent.runtime_cri import CRINativeOptions
    from gpu_platform_agent.runtime_cri_origin import ShimOrigin
    from gpu_platform_agent.runtime_cri_peer import CRICallerScope
    from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote
    from gpu_platform_agent.runtime_provision import create_node

    result = None
    try:
        check(type(target) is RuntimeTarget and target.allocation_binding_profile == INTENT)
        check(type(origin) is ShimOrigin)
        endpoint = origin.endpoint
        check(endpoint.container_id == target.container_id)
        check(endpoint.boot_id == target.boot_id)
        check(type(handoff) is dict and type(factory) is dict)
        handoff, factory = dict(handoff), dict(factory)
        host_keys = {"gpu_host_runtime", "gpu_kernel_policy", "gpu_native_inputs"}
        managed = handoff.get("gpu_managed", False)
        check(type(managed) is bool)
        if managed or factory.keys() & host_keys:
            from gpu_platform_agent.cgroup_device_boundary import DeviceBoundaryPolicy
            from gpu_platform_agent.cgroup_device_infrastructure import (
                InfrastructureDeviceBoundaryPolicy,
            )
            from gpu_platform_agent.runtime_gpu_host_runtime import OriginalGPUHostRuntime

            check(managed and host_keys <= factory.keys())
            runtime = factory["gpu_host_runtime"]
            check(type(runtime) is OriginalGPUHostRuntime)
            check(
                type(factory["gpu_kernel_policy"])
                in {DeviceBoundaryPolicy, InfrastructureDeviceBoundaryPolicy}
            )
            from gpu_platform_agent.runtime_gpu_host_inputs import OriginalGPUHostNativeInputs

            native_inputs = factory["gpu_native_inputs"]
            check(type(native_inputs) is OriginalGPUHostNativeInputs)
            native_inputs.check_factory(target, factory)
            runtime.current()
            check(factory["creation_lease"].owner is runtime.owner)
        original_factory = dict(factory)
        factory = {k: v for k, v in factory.items() if k not in host_keys}
        check(
            handoff["directory"] == endpoint.bundle
            and handoff["directory_pin"] == endpoint.bundle_pin
        )
        lease = factory["creation_lease"]
        check(callable(lease) and handoff["creation_lease"] is lease)
        check(not factory.keys() & {"peer_sha256", "original_shim", "caller_scope"})
        check(type(factory["cri"]) is CRINativeOptions)
        check(type(factory["permission_remote"]) is RuntimePermissionRemote)
        # Connect already happened in the original manager BEFORE Task.Create.
        # Inside Create, another Connect waits on the upstream container map
        # mutex for this very native BinaryName call to finish.
        with lease(target):
            original = origin.current()
            if caller_scope is not None:
                check(type(caller_scope) is CRICallerScope)
                check(caller_scope.parent == original)
                check(caller_scope.call.container_id == target.container_id)
                check(caller_scope.call.operation == "create")
                caller_scope()
            bundle = handoff_bundle(target, **handoff)
            origin.current()
            if managed:
                factory["current_reader"] = native_inputs.materialize(
                    bundle, original, original_factory
                )
                factory.pop("os_reader", None)
                if native_inputs.allocation_head_inputs is not None:
                    factory["head_reader"] = native_inputs.head_reader
                origin.current()
            result = create_node(
                bundle,
                **factory,
                peer_sha256=original.sha256,
                original_shim=original,
                caller_scope=caller_scope,
            )
            origin.current()
        return *result, original
    except Exception:
        if result is not None:
            result[0].handler.authority.close()
        raise ProvisionError() from None


def handoff_bundle(
    target,
    *,
    creation_lease,
    program,
    image,
    allocation,
    mapping,
    mounts,
    network_namespace,
    api,
    directory,
    directory_pin,
    expected_spec_sha256=None,
    anchor_sha256,
    gpu_managed=False,
    network_membership=None,
    pod_mounts=None,
):
    """Input from the installed sole creator, NOT a shim argv-selected provider.

    A zero spec digest denotes first preparation. Legacy callers supply the
    approved incoming raw hash; the original managed GPU creation lease may
    instead bind the hash of the SAME incoming descriptor after the shim has
    written it. That observation is integrity, never semantic/native approval.
    The original directory pin must already be supplied by that creator. This
    method does not manufacture exclusivity. Its original creation lease must
    cover this handoff and create_node, keyed by original allocation/container,
    not by the changing spec digest. create_node's original exclusive claim is
    still mandatory; restart uses original bootstrap, never handoff again.

    The only write is hardening THIS validated config to 0600 and fsync. Content,
    PID, rootfs, managed mounts and netns are not created, rewritten or copied.
    Uncertain publication is retained; errors never remove original bytes.
    """
    try:
        check(type(target) is RuntimeTarget and target.spec_sha256 == "0" * 64)
        check(type(gpu_managed) is bool)
        check(target.binding.runtime_class is not None and callable(creation_lease))
        check(type(program) is ServingProgram and program.watchdog_sha256 == WATCHDOG_SHA256)
        check(type(image) is ImageRootfs and type(directory_pin) is DirectoryPin)
        if pod_mounts is not None:
            from gpu_platform_agent.runtime_pod_mounts import OriginalPodMounts

            check(gpu_managed and type(pod_mounts) is OriginalPodMounts)
            check(pod_mounts.execution.gpu_lease is creation_lease)
            check(pod_mounts.execution.network is network_namespace)
            check(pod_mounts.execution.upstream is api)
            pod_mounts.check(target, mounts)
        if expected_spec_sha256 is None:
            from gpu_platform_agent.runtime_creator_lease import (
                OriginalGPUCreationLease,
                OriginalGPUPlanCreationLease,
            )

            check(
                gpu_managed
                and type(creation_lease) in {OriginalGPUCreationLease, OriginalGPUPlanCreationLease}
            )
        else:
            sha(expected_spec_sha256)
        from gpu_platform_agent.runtime_sandbox_cni import OriginalSandboxCNI

        network = network_namespace if type(network_namespace) is OriginalSandboxCNI else None
        if network is None:
            check(network_membership is None)  # Never choose between two declared policies.
        else:
            from gpu_platform_agent.runtime_creator_lease import (
                OriginalGPUCreationLease,
                OriginalGPUPlanCreationLease,
            )

            check(
                gpu_managed
                and type(creation_lease) in {OriginalGPUCreationLease, OriginalGPUPlanCreationLease}
            )
        with creation_lease(target), opened(directory, directory=True) as fd:
            directory_pin.matches(fd)
            if network is not None:
                network_namespace = network.application_path(target, network_membership)
            for name in ("init.pid", "initial-custody.json"):
                try:
                    os.stat(name, dir_fd=fd, follow_symlinks=False)
                except FileNotFoundError:
                    pass
                else:
                    raise ProvisionError()
            leaf = os.open("config.json", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
            try:
                before = os.fstat(leaf)
                # Upstream writes 0666 subject to umask. Read-only group/other
                # bits inside the pinned 0700 bundle are allowed ONLY here;
                # the original native reader remains strictly owner-private.
                check(stat.S_ISREG(before.st_mode) and before.st_nlink == 1)
                check(before.st_uid == os.getuid() and not before.st_mode & 0o6022)
                check(0 < before.st_size <= 1048576)
                raw = os.read(leaf, 1048577)
                check(len(raw) == before.st_size)
                check(file_identity(os.fstat(leaf)) == file_identity(before))
                observed_spec_sha256 = hashlib.sha256(raw).hexdigest()
                if expected_spec_sha256 is not None:
                    check(observed_spec_sha256 == expected_spec_sha256)
                final = replace(target, spec_sha256=observed_spec_sha256)
                body = decode_json(raw, "original shim OCI")
                if pod_mounts is not None:
                    check(body["hostname"] == pod_mounts.hostname)
                root = body["root"]["path"]
                check(root == image.root or root == "rootfs")
                approval = GPUSpec.prepare(
                    final,
                    allocation,
                    mapping,
                    root=root,
                    mounts=mounts,
                    network_namespace=network_namespace,
                    program=program,
                    image=image,
                )
                plan = DeadlinePlan(final, anchor_sha256, gpu_managed=gpu_managed)
                pins = tuple(
                    (
                        m["source"],
                        source_pin(m["source"])
                        if pod_mounts is None
                        else mount_source_pin(m["source"], pod_mounts),
                    )
                    for m in decode_json(approval.mounts_json.encode(), "managed mounts")
                    if m["type"] == "bind"
                )
                net = network_pin(network_namespace)
                approval.spec(raw, final, bundle=directory)
                OCIDeadline(plan, plan.anchor_group).spec(raw)
                if plan.gpu_managed:
                    from gpu_platform_agent.runtime_gpu_fd_policy import inspect

                    inspect(body, final.binding.nodes[final.rank].architecture)
                check(body["process"]["terminal"] is False)
                check(
                    sorted(body["process"]["env"], key=lambda item: item.split("=", 1)[0])
                    == resolved_environment(api, final, program)
                )
                storage_current(api, final)
                if network is not None:
                    check(network.application_path(final, network_membership) == network_namespace)
                directory_pin.matches(fd)
                # Name and open descriptor must STILL refer to the original.
                check(
                    file_identity(os.stat("config.json", dir_fd=fd, follow_symlinks=False))
                    == file_identity(before)
                    == file_identity(os.fstat(leaf))
                )
                os.fchmod(leaf, 0o600)
                os.fsync(leaf)
                os.fsync(fd)
                hardened = os.fstat(leaf)
                check(stat.S_IMODE(hardened.st_mode) == 0o600 and hardened.st_nlink == 1)
                check(
                    file_identity(os.stat("config.json", dir_fd=fd, follow_symlinks=False))
                    == file_identity(hardened)
                )
            finally:
                os.close(leaf)
            result = InitialBundle(
                final, plan, approval, directory, directory_pin, pins, net, api, pod_mounts
            )
            result.current()
            if network is not None:
                check(network.application_path(final, network_membership) == network_namespace)
            from gpu_platform_agent.runtime_creator_lease import OriginalGPUPlanCreationLease

            if type(creation_lease) is OriginalGPUPlanCreationLease:
                creation_lease.bind_bundle(result)
            return result
    except Exception:
        raise ProvisionError() from None
