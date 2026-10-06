"""Actual original GPU boundary/host FD readback, not a return witness.

Requires independently approved ORIGINAL host init, root/parent cgroup handles,
root program pin/policy and same creator lease. Never discovers an installation
from an incoming request, attaches a program or treats an absent FD as release.
Foreign GPU FDs fail admission even for host monitors: no implicit root whitelist.
"""

import hashlib
import os
import stat
from dataclasses import asdict

from gpu_platform_evidence import digest
from gpu_platform_evidence.allocation_lifecycle import NodeScope

from gpu_platform_agent.cgroup_device_boundary import DeviceBoundaryPolicy
from gpu_platform_agent.cgroup_devices import BpfDeviceKernel, ProgramPin
from gpu_platform_agent.oci_deadline import bounded_read
from gpu_platform_agent.runtime_creator_lease import (
    OriginalGPUCreationLease,
    OriginalGPUPlanCreationLease,
)
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_gpu_fd_policy import inspect as inspect_fd_policy
from gpu_platform_agent.runtime_sandbox_kernel import CgroupHandle
from gpu_platform_agent.scoped_runc import file_bytes, opened
from gpu_platform_agent.strict_json import decode_json


class GPUKernelCustodyError(ValueError):
    def __init__(self):
        super().__init__("RuntimeGPUKernelCustodyRejected")


def check(value):
    if not value:
        raise GPUKernelCustodyError()


def group_record(original):
    return {k: v for k, v in asdict(original).items() if k != "group"}


def managed_parent(scope):
    """Dedicated ORIGINAL installer slice; never allow a whole host slice.

    Name only, NOT installation/ownership authority. The installer must create
    and retain its original inode/lease; it cannot adopt an existing Unknown.
    Member deadline anchors need explicit routing into this same slice.
    """
    check(type(scope) is NodeScope)
    token = digest({"profile": "runtime-gpu-managed-parent/v1", "scope": asdict(scope)})
    return "/system.slice/gpu-platform-gpu-" + token + ".slice"


class OriginalGPUKernelCustody:
    def __init__(self, creation_lease, host_init, root, parent, policy, program, *, kernel=None):
        try:
            check(type(creation_lease) in {OriginalGPUCreationLease, OriginalGPUPlanCreationLease})
            check(
                type(host_init) is KernelProcessHandle
                and type(root) is type(parent) is CgroupHandle
            )
            check(type(policy) is DeviceBoundaryPolicy and type(program) is ProgramPin)
            self.lease, self.host_init, self.root, self.parent = (
                creation_lease,
                host_init,
                root,
                parent,
            )
            self.policy, self.program = policy, program
            self.kernel = BpfDeviceKernel() if kernel is None else kernel
            check(type(self.kernel) is BpfDeviceKernel)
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
                self.pid,
                self.namespace,
            )
        )
        self.lease.current()
        owner = self.lease.owner
        init = self.host_init.inspect()
        check(init == self.init_identity and init.pid == 1 and init.parent_pid == 0)
        check(init.uid == init.gid == 0 and init.boot_id == owner.scope.boot_id)
        check(init.namespaces[1:] == owner.creator.inspect().namespaces[1:])
        check(os.stat("/proc/thread-self/ns/cgroup").st_ino == self.namespace)
        check(self.root.group == "/" and self.root.inspect().inode == 1)
        check(self.parent.group == managed_parent(owner.scope))
        check(self.policy.ancestor_level == 2)
        parent = self.parent.inspect()
        check(parent.inode == self.policy.ancestor_id and self.parent.group != "/")
        check(len(self.parent.group.split("/")) - 1 == self.policy.ancestor_level)
        controller = owner.creator.inspect()
        check(controller.uid == controller.gid == 0)
        check(
            controller.cgroup == self.parent.group
            or controller.cgroup.startswith(self.parent.group + "/")
        )
        # Immutable kernel ID/time/owner AND compiler tag. A tag alone is NOT
        # provenance/authority; the installer supplies the original loaded pin.
        check(self.program.owner == 0)
        check(self.program.tag == hashlib.sha1(self.policy.instructions).hexdigest()[:16])
        self.kernel.current(self.root.fd, self.program)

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
        entries = os.listdir("/proc")
        pids = [int(v) for v in entries if v.isdecimal()]
        check(len(pids) <= 65536)
        trusted = {self.lease.owner.creator_identity.pid, self.lease.owner.daemon_identity.pid}
        examined = 0
        for pid in pids:
            try:
                base = f"/proc/{pid}"
                before = bounded_read(base + "/stat")
                names = os.listdir(base + "/fd")
                for name in names:
                    check(name.isdecimal())
                    examined += 1
                    check(examined <= 1048576)
                    try:
                        info = os.stat(base + "/fd/" + name)  # deliberate kernel FD magic link
                    except FileNotFoundError:
                        continue  # closed FD, never a physical-return assertion
                    if not stat.S_ISCHR(info.st_mode) or os.major(info.st_rdev) not in protected:
                        continue
                    group = bounded_read(base + "/cgroup").decode("ascii")
                    check(
                        group.startswith("0::/") and group.count("\n") == 1 and group.endswith("\n")
                    )
                    group = group[3:-1]
                    check(
                        pid in trusted
                        or owned_group is not None
                        and (group == owned_group or group.startswith(owned_group + "/"))
                    )
                    # Birth cannot change while a GPU FD is classified.
                    after = bounded_read(base + "/stat")
                    check(
                        before.rpartition(b") ")[2].split()[19]
                        == after.rpartition(b") ")[2].split()[19]
                    )
            except FileNotFoundError:
                # A vanished process cannot acquire another GPU FD; new opens
                # outside approved parent are already denied by the ROOT gate.
                continue

    def inspect(self, node, *, before_grant=False):
        try:
            self._original()
            native, target = node.handler.native, node.handler.native.target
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
