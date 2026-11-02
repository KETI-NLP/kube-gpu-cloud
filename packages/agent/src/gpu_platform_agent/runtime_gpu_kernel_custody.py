"""Actual original GPU boundary/host FD readback, not a return witness.

Requires independently approved ORIGINAL host init, root/parent cgroup handles,
root program pin/policy and same creator lease. Never discovers an installation
from an incoming request, attaches a device policy from it or treats an absent FD as release.
Foreign GPU FDs fail admission. Explicit original infrastructure is not a root
whitelist, allocation, driver-context absence or physical-return witness.
"""

import os
from dataclasses import asdict

from gpu_platform_evidence import digest

from gpu_platform_agent.cgroup_device_boundary import DeviceBoundaryPolicy
from gpu_platform_agent.cgroup_device_infrastructure import InfrastructureDeviceBoundaryPolicy
from gpu_platform_agent.cgroup_device_link import OriginalCgroupDeviceLink
from gpu_platform_agent.cgroup_devices import (
    BpfDeviceKernel,
    DevicePolicy,
    ProgramPin,
    matches_policy_tag,
)
from gpu_platform_agent.oci_deadline import bounded_read, host_start_ticks
from gpu_platform_agent.runtime_creator_lease import (
    OriginalGPUCreationLease,
    OriginalGPUPlanCreationLease,
)
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_gpu_fd_policy import inspect as inspect_fd_policy
from gpu_platform_agent.runtime_gpu_infrastructure import original_infrastructure
from gpu_platform_agent.runtime_gpu_mappings import (
    admission_device_descriptors,
)
from gpu_platform_agent.runtime_gpu_mappings import device_mappings as device_mappings
from gpu_platform_agent.runtime_gpu_mappings import host_task_inventory as host_task_inventory
from gpu_platform_agent.runtime_gpu_slice import managed_parent
from gpu_platform_agent.runtime_sandbox_kernel import CgroupHandle
from gpu_platform_agent.scoped_runc import file_bytes, opened
from gpu_platform_agent.strict_json import decode_json

# Existing diagnostic/proc-contract export. The production admission census
# below uses global kernel task/file/VMA cuts, not this legacy task reader.
device_descriptors = admission_device_descriptors


class GPUKernelCustodyError(ValueError):
    def __init__(self):
        super().__init__("RuntimeGPUKernelCustodyRejected")


def check(value):
    if not value:
        raise GPUKernelCustodyError()


def group_record(original):
    return {k: v for k, v in asdict(original).items() if k != "group"}


def original_handles(
    lease, host_init, init_identity, root, parent, policy, namespace, *, owner_only=False
):
    """Shared pre-effect identity checks, without discovering/attaching a program."""
    check(os.getuid() == os.getgid() == 0)
    owner = lease.owner
    owner.current() if owner_only else lease.current()
    original_infrastructure(owner, policy)
    init = host_init.inspect()
    check(init == init_identity and init.pid == 1 and init.parent_pid == 0)
    check(init.uid == init.gid == 0 and init.boot_id == owner.scope.boot_id)
    check(init.namespaces[1:] == owner.creator.inspect().namespaces[1:])
    check(os.stat("/proc/thread-self/ns/cgroup").st_ino == namespace)
    check(root.group == "/" and root.inspect().inode == 1)
    check(parent.group == managed_parent(owner.scope))
    check(policy.ancestor_level == 2)
    check(parent.inspect().inode == policy.ancestor_id)
    check(len(parent.group.split("/")) - 1 == policy.ancestor_level)
    controller = owner.creator.inspect()
    check(controller.uid == controller.gid == 0)
    check(controller.cgroup == parent.group or controller.cgroup.startswith(parent.group + "/"))
    original_infrastructure(owner, policy)


def _foreign_fds(owner, policy, protected, owned_group):
    # Shared exact census; preflight is NOT an installed boundary or a grant.
    from gpu_platform_agent.runtime_host_metadata import HostMetadataObservation

    infrastructure = original_infrastructure(owner, policy)
    trusted = {owner.creator_identity.pid, owner.daemon_identity.pid}
    infrastructure_checks = set()

    def permitted(pid, tid, group, major, minor):
        if infrastructure is None:
            return False
        key = pid, group, major, minor
        if key not in infrastructure_checks:
            check(infrastructure.permits_FD(pid, tid, group, major, minor))
            infrastructure_checks.add(key)
        # This deduplicates identical aliases in ONE complete census only.
        # Whole current/held infrastructure is rechecked after the census;
        # nothing is granted or persisted between the metadata checks.
        return True

    with HostMetadataObservation(protected) as observation:
        tables = observation.collect()
        check(0 < len(tables) <= 65536)
        examined, mappings, references = 0, 0, {}
        for (pid, tid), table in tables.items():
            check(type(table.fd_count) is type(table.vma_count) is int)
            check(type(table.fd_table_observed) is type(table.vma_table_observed) is bool)
            if not (table.fd_table_observed and table.vma_table_observed):
                # Raw-derived transient rows, not a task/empty opposite table.
                # No permission, non-GPU lifetime, absence or physical return
                # is asserted without positive CLOSING task identity. Opening
                # task facts are retained as historical, not a current grant.
                check((pid, tid) not in observation.closing_tasks)
                check(not table.fds and not table.vmas)
                check(table.fd_count > 0 or table.vma_count > 0 or (pid, tid) in observation.tasks)
                check(table.fd_table_observed or table.fd_count == 0)
                check(table.vma_table_observed or table.vma_count == 0)
            examined += table.fd_count
            mappings += table.vma_count
            check(0 <= examined <= 1048576 and 0 <= mappings <= 1048576)
            # Every closing task/table and published row was covered.
            # Historical rows preserve UNKNOWN opposite-kind provenance;
            # they neither authorize an actor nor prove a physical lifetime.
            # Protected holders require positive closing task identity and
            # the same existing permission/cgroup checks below.
            if not table.fds and not table.vmas:
                continue
            try:
                base = f"/proc/{pid}/task/{tid}"
                before = bounded_read(base + "/stat")
                birth = host_start_ticks(before, tid)
                raw_group = bounded_read(base + "/cgroup")
                check(
                    raw_group.startswith(b"0::/")
                    and raw_group.count(b"\n") == 1
                    and raw_group.endswith(b"\n")
                )
                group = raw_group[3:-1].decode("ascii")
                for _name, _device, _inode, major, minor in (*table.fds, *table.vmas):
                    check(
                        pid in trusted
                        or owned_group is not None
                        and (group == owned_group or group.startswith(owned_group + "/"))
                        or infrastructure is not None
                        and permitted(pid, tid, group, major, minor)
                    )
                check(host_start_ticks(bounded_read(base + "/stat"), tid) == birth)
                check(bounded_read(base + "/cgroup") == raw_group)
                references[pid, tid] = birth, raw_group
            except FileNotFoundError:
                check(False)
        original_infrastructure(owner, policy)
        # Full ns-birth/presence/sharing bookend comes AFTER permission checks.
        observation.finish()
        for (pid, tid), (birth, group) in references.items():
            try:
                base = f"/proc/{pid}/task/{tid}"
                check(host_start_ticks(bounded_read(base + "/stat"), tid) == birth)
                check(bounded_read(base + "/cgroup") == group)
            except FileNotFoundError:
                check(False)
        observation.current()


def preflight_host_fds(lease, host_init, root, parent, policy):
    """Same original host census BEFORE claiming/installing a root boundary.

    No boundary program load/attach, slot, journal write or receipt. Explicit
    infrastructure may use short-lived read-only metadata iterators, not gates.
    Installed custody still repeats the full census before an actual GPU grant.
    """
    try:
        check(type(lease) in {OriginalGPUCreationLease, OriginalGPUPlanCreationLease})
        check(type(host_init) is KernelProcessHandle and type(root) is type(parent) is CgroupHandle)
        check(type(policy) in {DeviceBoundaryPolicy, InfrastructureDeviceBoundaryPolicy})
        init = host_init.inspect()
        namespace = os.stat("/proc/thread-self/ns/cgroup").st_ino

        def current():
            original_handles(lease, host_init, init, root, parent, policy, namespace)

        current()
        _foreign_fds(lease.owner, policy, set(policy.protected_majors), None)
        current()
    except Exception:
        raise GPUKernelCustodyError() from None


class OriginalGPUKernelCustody:
    def __init__(
        self,
        creation_lease,
        host_init,
        root,
        parent,
        policy,
        program,
        *,
        kernel=None,
        original_link=None,
    ):
        try:
            check(type(creation_lease) in {OriginalGPUCreationLease, OriginalGPUPlanCreationLease})
            check(
                type(host_init) is KernelProcessHandle
                and type(root) is type(parent) is CgroupHandle
            )
            check(
                type(policy) in {DeviceBoundaryPolicy, InfrastructureDeviceBoundaryPolicy}
                and type(program) is ProgramPin
            )
            self.lease, self.host_init, self.root, self.parent = (
                creation_lease,
                host_init,
                root,
                parent,
            )
            self.policy, self.program = policy, program
            self.kernel = BpfDeviceKernel() if kernel is None else kernel
            check(type(self.kernel) is BpfDeviceKernel)
            check(original_link is None or type(original_link) is OriginalCgroupDeviceLink)
            self.original_link = self.link_pin = original_link
            self.pid = os.getpid()
            self.init_identity = host_init.inspect()
            self.namespace = os.stat("/proc/thread-self/ns/cgroup").st_ino
            self.pin = (
                creation_lease,
                host_init,
                self.init_identity,
                root,
                root.original,
                parent,
                parent.original,
                policy,
                program,
                self.kernel,
                self.original_link,
                self.pid,
                self.namespace,
            )
            self._original()
        except Exception:
            raise GPUKernelCustodyError() from None

    def _original(self):
        check(os.getpid() == self.pid and os.getuid() == os.getgid() == 0)
        check(
            self.pin
            == (
                self.lease,
                self.host_init,
                self.init_identity,
                self.root,
                self.root.original,
                self.parent,
                self.parent.original,
                self.policy,
                self.program,
                self.kernel,
                self.original_link,
                self.pid,
                self.namespace,
            )
        )
        original_handles(
            self.lease,
            self.host_init,
            self.init_identity,
            self.root,
            self.parent,
            self.policy,
            self.namespace,
        )
        # Immutable kernel ID/time/owner AND compiler tag. A tag alone is NOT
        # provenance/authority; the installer supplies the original loaded pin.
        check(self.program.owner == 0)
        check(matches_policy_tag(self.program, self.policy))
        self._link_current()
        self.kernel.current(self.root.fd, self.program)
        self._link_current()

    def _link_current(self):
        check(self.original_link is self.link_pin)
        if self.original_link is not None:
            check(type(self.original_link) is OriginalCgroupDeviceLink)
            check(self.original_link.port.kernel is self.kernel)
            check(self.original_link.group_fd == self.root.fd)
            check(self.original_link.program == self.program)
            self.original_link.current()

    def record(self):
        self._original()
        return {
            "policy_sha256": self.policy.sha256,
            "root": group_record(self.root.original),
            "parent": group_record(self.parent.original),
            "program": asdict(self.program),
            "creator_sha256": self.lease.owner.creator_identity.sha256,
            "namespace_inode": self.namespace,
        }

    def _foreign_fds(self, protected, owned_group):
        # Full ORIGINAL host PID namespace is mandatory above. No PID/cgroup
        # reconstruction is returned as an allocation or historical release.
        return _foreign_fds(self.lease.owner, self.policy, protected, owned_group)

    def inspect(self, node, *, before_grant=False):
        try:
            self._original()
            native, target = node.handler.native, node.handler.native.target
            check(node.handler.installer.plan.gpu_managed)
            check(node.handler.installer.plan.anchor_group.startswith(self.parent.group + "/"))
            self.lease._target(target)
            check(target.scope == self.lease.owner.scope)
            check(native.gpu_spec.target_sha256 == target.sha256)
            majors = {
                n.major for n in native.gpu_spec.mapping.nodes if n.path.startswith("/dev/nvidia")
            }
            check(majors <= set(self.policy.protected_majors))
            # The current complete original OCI/image/device/command policy is
            # read, not rewritten. FD-sharing profiles are not silently accepted.
            with opened(native.bundle, directory=True) as fd:
                native.bundle_pin.matches(fd)
            with opened(native.bundle + "/config.json", directory=False) as fd:
                raw = file_bytes(fd, 1048576)
            native.gpu_spec.spec(raw, target, bundle=native.bundle)
            inspect_fd_policy(
                decode_json(raw, "original GPU allocation OCI"),
                target.binding.nodes[target.rank].architecture,
            )
            node.device._owned()
            group = node.device.path.removeprefix("/sys/fs/cgroup")
            check(group.startswith(self.parent.group + "/"))
            with opened(node.device.path, directory=True) as fd:
                self.kernel.current_effective(self.root.fd, fd, self.program)
            self._foreign_fds(set(self.policy.protected_majors), None if before_grant else group)
            self._original()  # same controller/root after driver/host reads
            return self.record()
        except Exception:
            raise GPUKernelCustodyError() from None

    def inspect_end(self, node):
        """Original deny+anchor+host census, never driver/physical-return fact.

        Requires the SAME live original creator and original anchor kernel
        custody; no whole-owner adoption, disappeared group, monitor whitelist
        or default-positive reader. This method mutates no OS resource.
        """
        from gpu_platform_agent.runtime_gpu_allocation_end import census
        from gpu_platform_agent.runtime_gpu_deadline_kernel import (
            GPUAnchorSnapshot,
            GPUDeadlineAnchorCustody,
            GPUDeadlineKernelCustody,
            GPUKernelSnapshot,
        )
        from gpu_platform_agent.runtime_kernel_end import anchor_only

        try:
            self._original()
            target, authority = node.handler.native.target, node.handler.authority
            self.lease._target(target)
            state = authority.journal.state()
            deny = state["operations"]["device-deny"]
            check(deny["exit_code"] == 0 and deny["policy_sha256"] == DevicePolicy(()).sha256)
            check(deny["program"]["owner"] == 0)
            check(matches_policy_tag(ProgramPin(**deny["program"]), DevicePolicy(())))
            check(deny["plan_sha256"] == node.device.plan_sha256)
            check(deny["cgroup"] == state["gpu_allocation_open"]["cgroup"])
            held = authority.gpu_deadline_kernel_custody or authority.gpu_deadline_anchor_custody
            check(type(held) in {GPUDeadlineKernelCustody, GPUDeadlineAnchorCustody})
            check(held.owner_pid == os.getpid() and held.reader is node.device.reader)
            key = "deadline_kernel" if type(held) is GPUDeadlineKernelCustody else "deadline_anchor"
            check(held.original.record() == state[key])
            original = held.original
            check(
                type(original)
                is (GPUKernelSnapshot if key == "deadline_kernel" else GPUAnchorSnapshot)
            )
            check(original.target_sha256 == target.sha256)
            check(original.plan_sha256 == node.device.plan_sha256)
            check(original.anchor.cgroup == node.handler.installer.plan.anchor_group)
            check("deadline-stop-anchor" not in state["operations"])

            def current():
                self._original()
                check(
                    held
                    is (
                        authority.gpu_deadline_kernel_custody
                        or authority.gpu_deadline_anchor_custody
                    )
                )
                check(held._policy() == held.policy)
                check(type(held.anchor) is KernelProcessHandle and type(held.group) is CgroupHandle)
                check(held.original.record() == state[key])
                check(held.anchor.inspect() == original.anchor)
                check(held.group.inspect() == original.cgroup)
                anchor_only(held.group, held.anchor)
                check(
                    held.reader.anchor_process(original.service_invocation)
                    == {
                        "pid": original.anchor.pid,
                        "cgroup": original.anchor.cgroup,
                        "boot_id": original.anchor.boot_id,
                    }
                )
                node.device._owned()
                with opened(node.device.path, directory=True) as fd:
                    check(node.device._group(fd) == deny["cgroup"])
                    self.kernel.current_effective(self.root.fd, fd, self.program)
                    node.device.kernel.current(fd, ProgramPin(**deny["program"]))

            current()
            result = census(
                set(self.policy.protected_majors),
                original.anchor.cgroup,
                original.anchor.pid,
                infrastructure=original_infrastructure(self.lease.owner, self.policy),
            )
            current()  # Original anchor/root/deny after slow whole-host reads.
            return result | {
                "boundary": self.record(),
                "deny_program": deny["program"],
                "anchor_invocation": original.service_invocation,
                "anchor_sha256": digest(original.record()),
            }
        except Exception:
            raise GPUKernelCustodyError() from None

    def inspect_retired_end(self, node):
        """Positive original pidfd exit + retained kernel cgroup end, not return.

        Explicit recovery operation, never fallback from failed live readback.
        Original owner/root/link/claim remain held. Missing/replaced handles or
        caller-supplied successful bits cannot reconstruct this custody.
        """
        check(
            getattr(self._inspect_retired_end, "__func__", None)
            is OriginalGPUKernelCustody._inspect_retired_end
        )
        return self._inspect_retired_end(node, operating=False)

    def inspect_operating_retired_end(self, node):
        """Original member lifetime + grant end, NOT global backing inventory.

        Positive SAME pidfd/cgroup/root/BPF/creator custody is retained. An
        operating policy must have been selected before the original grant.
        No caller chooses a weakened physical witness; the legacy method
        above still performs the complete host census and returns its old shape.
        """
        check(
            getattr(self._inspect_retired_end, "__func__", None)
            is OriginalGPUKernelCustody._inspect_retired_end
        )
        return self._inspect_retired_end(node, operating=True)

    def _inspect_retired_end(self, node, *, operating):
        from gpu_platform_agent.runtime_gpu_deadline_kernel import (
            GPUAnchorSnapshot,
            GPUDeadlineAnchorCustody,
            GPUDeadlineKernelCustody,
            GPUKernelSnapshot,
        )
        from gpu_platform_agent.runtime_kernel_end import cgroup_end, pidfd_exit

        try:
            check(type(operating) is bool)
            self._original()
            target, authority = node.handler.native.target, node.handler.authority
            self.lease._target(target)
            state = authority.journal.state()
            if operating:
                check(state.get("gpu_operating_policy") is not None)
            held = authority.gpu_deadline_kernel_custody or authority.gpu_deadline_anchor_custody
            check(type(held) in {GPUDeadlineKernelCustody, GPUDeadlineAnchorCustody})
            key = "deadline_kernel" if type(held) is GPUDeadlineKernelCustody else "deadline_anchor"
            original = held.original
            check(
                type(original)
                is (GPUKernelSnapshot if key == "deadline_kernel" else GPUAnchorSnapshot)
            )
            check(original.record() == state[key])
            check(
                original.target_sha256 == target.sha256
                and original.plan_sha256 == node.device.plan_sha256
            )
            check(original.anchor.cgroup == node.handler.installer.plan.anchor_group)

            def current():
                self._original()
                check(
                    held
                    is (
                        authority.gpu_deadline_kernel_custody
                        or authority.gpu_deadline_anchor_custody
                    )
                )
                check(held.owner_pid == os.getpid() and held.reader is node.device.reader)
                check(held._policy() == held.policy and held.original.record() == state[key])
                check(type(held.anchor) is KernelProcessHandle and type(held.group) is CgroupHandle)
                check(
                    held.anchor.original == original.anchor
                    and held.group.original == original.cgroup
                )
                exited, member = pidfd_exit(held.anchor), cgroup_end(held.group)
                check(group_record(original.cgroup) == state["gpu_allocation_open"]["cgroup"])
                deny_program = None
                if member["state"] == "Empty":
                    deny = state["operations"]["device-deny"]
                    check(
                        deny["exit_code"] == 0 and deny["policy_sha256"] == DevicePolicy(()).sha256
                    )
                    check(deny["plan_sha256"] == original.plan_sha256)
                    check(deny["cgroup"] == state["gpu_allocation_open"]["cgroup"])
                    deny_program = deny["program"]
                    check(deny_program["owner"] == 0)
                    check(matches_policy_tag(ProgramPin(**deny_program), DevicePolicy(())))
                    self.kernel.current_effective(self.root.fd, held.group.fd, self.program)
                    node.device.kernel.current(held.group.fd, ProgramPin(**deny_program))
                self._original()
                return exited, member, deny_program

            before = current()
            if operating:
                result = {}
            else:
                from gpu_platform_agent.runtime_gpu_allocation_end import census

                result = census(
                    set(self.policy.protected_majors),
                    original.anchor.cgroup,
                    None,
                    infrastructure=original_infrastructure(self.lease.owner, self.policy),
                )
            check(current() == before)
            exited, member, deny_program = before
            return result | {
                "boundary": self.record(),
                "deny_program": deny_program,
                "anchor_invocation": original.service_invocation,
                "anchor_sha256": digest(original.record()),
                "original_anchor": original.record(),
                "anchor_exit": exited,
                "member_end": member,
            }
        except Exception:
            raise GPUKernelCustodyError() from None
