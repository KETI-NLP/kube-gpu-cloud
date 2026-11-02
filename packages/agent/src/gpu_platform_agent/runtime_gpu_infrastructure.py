"""Original explicit GPU system participants, never discovered trust or return.

Trusted installation only. Own original process/cgroup handles; never replace
them after service/Pod restart. Read-only Kubernetes and original PID1 stream.
No incoming callback, name/root whitelist, service stop, key or accounting.
"""

import json
import os
import re
import stat
from typing import Any

from gpu_platform_evidence import canonical
from gpu_platform_evidence import runtime_gpu_infrastructure as contract
from gpu_platform_evidence.allocation_lifecycle import NodeScope

from gpu_platform_agent.cgroup_device_infrastructure import InfrastructureDeviceBoundaryPolicy
from gpu_platform_agent.kubernetes_http import KubernetesHTTPS
from gpu_platform_agent.oci_deadline import bounded_read
from gpu_platform_agent.runtime_creator_lease import OriginalDaemonCreator
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_gpu_slice import managed_parent
from gpu_platform_agent.runtime_sandbox_kernel import CgroupHandle, CgroupIdentity
from gpu_platform_agent.scoped_runc import executable_sha256, file_identity
from gpu_platform_agent.systemd_private_manager import PrivateSystemdManager, thread_namespaces


class GPUInfrastructureError(ValueError):
    def __init__(self):
        super().__init__("OriginalGPUInfrastructureRejected")


def check(value):
    if not value:
        raise GPUInfrastructureError()


class _InfrastructureExecutable:
    """Hash one root-owned bounded ELF, hold SAME inode, reject all file drift.

    Avoid hashing the 76MiB DCGM executable for each of its thread FD aliases.
    Not an arbitrary cached caller hash or a process-restart adoption.
    """

    def __init__(self, original):
        self.fd = None
        try:
            self.original, self.owner_pid = original, os.getpid()
            self.fd = os.open(f"/proc/{original.pid}/exe", os.O_RDONLY | os.O_CLOEXEC)
            info = os.fstat(self.fd)
            check(stat.S_ISREG(info.st_mode) and info.st_uid == 0 and not info.st_mode & 0o022)
            self.identity = file_identity(info)
            check(executable_sha256(self.fd, 128 * 1024 * 1024) == original.executable_sha256)
            self.pin = original, self.owner_pid, self.fd, self.identity
            self.current(self.fd, original.pid)
        except Exception:
            self.close()
            raise GPUInfrastructureError() from None

    def current(self, fd, pid):
        check(self.fd is not None and self.owner_pid == os.getpid())
        assert self.fd is not None
        check(self.pin == (self.original, self.owner_pid, self.fd, self.identity))
        check(pid == self.original.pid)
        check(file_identity(os.fstat(self.fd)) == file_identity(os.fstat(fd)) == self.identity)
        return self.original.executable_sha256

    def close(self):
        if self.fd is not None:
            os.close(self.fd)
            self.fd = None


class InfrastructureKernelProcessHandle(KernelProcessHandle):
    """Same existing pidfd/incarnation checks, bounded 128MiB DCGM ELF support."""

    def __init__(self, original):
        self.executable = None
        try:
            self.executable = _InfrastructureExecutable(original)
            self.executable_pin = self.executable
            super().__init__(original)
        except Exception:
            self.close()
            raise GPUInfrastructureError() from None

    def _read_identity(self):
        check(
            self.executable is self.executable_pin
            and type(self.executable) is _InfrastructureExecutable
        )
        return ShimIdentity._inspect(
            self.original.pid,
            lambda: bounded_read("/proc/sys/kernel/random/boot_id").decode("ascii").strip(),
            maximum_executable=128 * 1024 * 1024,
            executable_pin=self.executable,
        )

    def close(self):
        if hasattr(self, "fd"):
            super().close()
        if self.executable is not None:
            self.executable.close()


def process_identity(value):
    v = dict(value)
    v["namespaces"] = tuple(tuple(pair) for pair in v["namespaces"])
    return ShimIdentity(**v)


class OriginalGPUInfrastructure:
    def __init__(self, owner, declaration, *, kubernetes, manager, node_name):
        self.handles: Any = []
        self.closed = False
        self.bound = False
        try:
            check(type(owner) is OriginalDaemonCreator)
            check(type(kubernetes) is KubernetesHTTPS and type(manager) is PrivateSystemdManager)
            check(type(node_name) is str and re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,251}", node_name))
            check(type(kubernetes.config) is dict)
            contract.declaration(declaration)
            self.raw = canonical(declaration)
            check(len(self.raw) <= 65536)
            self.owner, self.kubernetes, self.manager, self.pid = (
                owner,
                kubernetes,
                manager,
                os.getpid(),
            )
            self.node_name, self.transport, self.config_raw = (
                node_name,
                kubernetes.http,
                canonical(kubernetes.config),
            )
            self.scope = NodeScope(**declaration["scope"])
            check(self.scope == owner.scope)
            init = manager.policy.original
            check(manager.host and not manager.recovery)
            check(init.pid == 1 and init.boot_id == self.scope.boot_id)
            check(init.namespaces[1:] == owner.creator_identity.namespaces[1:])
            check(thread_namespaces() == owner.creator_identity.namespaces)
            check(owner.gpu_infrastructure is None and owner.gpu_boundary_installer is None)
            parent = managed_parent(self.scope)
            for m in declaration["participants"]:
                original = process_identity(m["process"])
                check(original.pid not in {owner.creator_identity.pid, owner.daemon_identity.pid})
                check(original.cgroup != parent and not original.cgroup.startswith(parent + "/"))
                process = InfrastructureKernelProcessHandle(original)
                self.handles.append((m["role"], process, None))
                group = CgroupHandle(original.cgroup, CgroupIdentity(**m["cgroup"]))
                self.handles[-1] = m["role"], process, group
            self.handles = tuple(self.handles)
            self.pin = (
                self.owner,
                self.kubernetes,
                self.manager,
                self.raw,
                self.pid,
                self.scope,
                self.handles,
                self.node_name,
                self.transport,
                self.config_raw,
            )
            self.current()
            with owner.metadata:
                check(owner.gpu_infrastructure is None and owner.gpu_boundary_installer is None)
                owner.gpu_infrastructure = self
                self.bound = True
            self.current()
        except Exception:
            try:
                self.close()
            finally:
                raise GPUInfrastructureError() from None

    def __repr__(self):
        return "OriginalGPUInfrastructure()"

    def declaration(self):
        return json.loads(self.raw)

    def _bound(self):
        check(not self.closed and self.pid == os.getpid())
        check(type(self) is OriginalGPUInfrastructure)
        check(
            self.pin
            == (
                self.owner,
                self.kubernetes,
                self.manager,
                self.raw,
                self.pid,
                self.scope,
                self.handles,
                self.node_name,
                self.transport,
                self.config_raw,
            )
        )
        check(
            type(self.kubernetes) is KubernetesHTTPS and type(self.manager) is PrivateSystemdManager
        )
        check(
            self.kubernetes.http is self.transport
            and canonical(self.kubernetes.config) == self.config_raw
        )
        check(getattr(self.kubernetes.request, "__func__", None) is KubernetesHTTPS.request)
        check(getattr(self.kubernetes._request, "__func__", None) is KubernetesHTTPS._request)
        check(
            getattr(self.kubernetes._request_with_status, "__func__", None)
            is KubernetesHTTPS._request_with_status
        )
        check(
            getattr(self.manager.gpu_infrastructure_unit, "__func__", None)
            is PrivateSystemdManager.gpu_infrastructure_unit
        )
        if self.bound:
            check(self.owner.gpu_infrastructure is self)
        else:
            check(
                self.owner.gpu_infrastructure is None and self.owner.gpu_boundary_installer is None
            )

    def _local(self):
        self._bound()
        self.owner.current()
        check(thread_namespaces() == self.owner.creator_identity.namespaces)
        self.manager._current()
        for m, (role, process, group) in zip(
            self.declaration()["participants"], self.handles, strict=True
        ):
            check(role == m["role"] and type(process) is InfrastructureKernelProcessHandle)
            check(type(group) is CgroupHandle and group.group == m["process"]["cgroup"])
            check(process.inspect() == process_identity(m["process"]))
            check(group.inspect() == CgroupIdentity(**m["cgroup"]))

    def _get(self, path):
        self._local()
        value = self.kubernetes.request("GET", path)
        self._local()  # original held objects after every remote IO
        return value

    def current(self):
        try:
            self._local()
            cluster = self._get("/api/v1/namespaces/kube-system")
            check(cluster["metadata"]["uid"] == self.scope.cluster_uid)
            check(not cluster["metadata"].get("deletionTimestamp"))
            node = self._get("/api/v1/nodes/" + self.node_name)
            check(node["metadata"]["name"] == self.node_name)
            check(node["metadata"]["uid"] == self.scope.node_uid)
            check(node["status"]["nodeInfo"]["bootID"] == self.scope.boot_id)
            check(not node["metadata"].get("deletionTimestamp"))
            for m in self.declaration()["participants"]:
                b, p = m["binding"], m["process"]
                if m["role"] == "nvidia-persistenced":
                    unit = self.manager.gpu_infrastructure_unit()
                    self._local()
                    check(
                        unit
                        == dict(
                            Id=b["unit"],
                            InvocationID=b["invocation"],
                            ActiveState="active",
                            SubState="running",
                            MainPID=p["pid"],
                            ControlGroup=p["cgroup"],
                        )
                    )
                    continue
                ns = self._get("/api/v1/namespaces/" + b["namespace"])
                check(
                    ns["metadata"]["uid"] == b["namespace_uid"]
                    and not ns["metadata"].get("deletionTimestamp")
                )
                pod = self._get("/api/v1/namespaces/" + b["namespace"] + "/pods/" + b["pod_name"])
                check(
                    pod["metadata"]["uid"] == b["pod_uid"]
                    and not pod["metadata"].get("deletionTimestamp")
                )
                check(pod["spec"]["nodeName"] == node["metadata"]["name"])
                owners = [
                    v for v in pod["metadata"]["ownerReferences"] if v.get("controller") is True
                ]
                check(len(owners) == 1 and owners[0]["kind"] == "DaemonSet")
                check(
                    owners[0]["uid"] == b["daemonset_uid"]
                    and owners[0]["name"] == b["daemonset_name"]
                )
                ds = self._get(
                    "/apis/apps/v1/namespaces/"
                    + b["namespace"]
                    + "/daemonsets/"
                    + b["daemonset_name"]
                )
                check(
                    ds["metadata"]["uid"] == b["daemonset_uid"]
                    and not ds["metadata"].get("deletionTimestamp")
                )
                containers = [
                    c
                    for c in pod["status"]["containerStatuses"]
                    if c["name"] == b["container_name"]
                ]
                check(len(containers) == 1)
                c = containers[0]
                check(
                    c["ready"] is True
                    and c["containerID"] == b["container_id"]
                    and c["imageID"] == b["image_id"]
                )
                check(set(c["state"]) == {"running"})
            self._local()
            return self.declaration()
        except Exception:
            raise GPUInfrastructureError() from None

    def policy(self, protected_majors, ancestor_id):
        self.current()
        return InfrastructureDeviceBoundaryPolicy(protected_majors, 2, ancestor_id, self.raw)

    def matches_policy(self, policy):
        check(
            type(policy) is InfrastructureDeviceBoundaryPolicy
            and policy.infrastructure_raw == self.raw
        )
        self.current()

    def permits_FD(self, pid, tid, group, major, minor):
        """Exact original TGID/group and explicit rdev, never a name/UID skip.

        Surrounding whole-host scan rechecks SAME handles/metadata before/after;
        each protected FD also checks the original process/cgroup locally.
        """
        self._bound()
        check(type(pid) is type(tid) is int and 0 < pid < 2**31 and 0 < tid < 2**31)
        for m, (_, process, held) in zip(
            self.declaration()["participants"], self.handles, strict=True
        ):
            if pid == m["process"]["pid"]:
                check(group == m["process"]["cgroup"])
                check(process.inspect() == process_identity(m["process"]))
                check(held.inspect() == CgroupIdentity(**m["cgroup"]))
                return [major, minor] in m["devices"]
        return False

    def close(self):
        # Close only our read-only handles. Never stop a service or clear owner
        # custody/claims: future current() remains denied, committed raw survives.
        if self.closed:
            return
        self.closed = True
        failure: BaseException | None = None
        for _, process, group in self.handles:
            for held in (group, process):
                if held is not None:
                    try:
                        held.close()
                    except BaseException as error:
                        if failure is None:
                            failure = error
        if failure is not None:
            raise failure  # No retry, owner rebinding, service stop or GPU return.


def original_infrastructure(owner, policy):
    from gpu_platform_agent.cgroup_device_boundary import DeviceBoundaryPolicy

    value = owner.gpu_infrastructure
    if type(policy) is DeviceBoundaryPolicy:
        check(value is None)  # no downgrade that silently drops existing participants
        return None
    check(
        type(policy) is InfrastructureDeviceBoundaryPolicy
        and type(value) is OriginalGPUInfrastructure
    )
    check(value.owner is owner)
    value.matches_policy(policy)
    return value
