"""Original CNI metadata binding, not allocation/native/OS authority.

The installer approves a concrete canonical CNI parent before CID assignment.
Only the same authenticated original daemon supplies its pre-store metadata.
Binding holds a real network namespace FD and never enters/unmounts it.
"""

import fcntl
import os
import re

from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent.runtime_member_graph import name
from gpu_platform_agent.runtime_provision import network_pin
from gpu_platform_agent.runtime_sandbox_member import OriginalSandboxMemberPreparation
from gpu_platform_agent.scoped_runc import opened, path_parts

PROFILE = "gpu-platform-original-sandbox-network/v1"
FIELDS = {
    "profile",
    "namespace",
    "container_id",
    "runtime",
    "pod_namespace",
    "pod_name",
    "pod_uid",
    "network_namespace",
    "sandbox_record_sha256",
}


class SandboxCNIError(ValueError):
    def __init__(self):
        super().__init__("RuntimeOriginalSandboxCNIRejected")


def check(value):
    if not value:
        raise SandboxCNIError()


def validate_original_network(preparation, container_id, value):
    """Closed ORIGINAL metadata identity only; does not accept the store graph."""
    check(type(preparation) is OriginalSandboxMemberPreparation)
    check(type(value) is dict and set(value) == FIELDS)
    check(all(type(v) is str for v in value.values()))
    check(value["profile"] == PROFILE and value["namespace"] == "k8s.io")
    sha(container_id)
    check(value["container_id"] == container_id)
    check(value["runtime"] == "io.containerd.gpu-platform.v1")
    check(value["pod_namespace"] == preparation.target.binding.namespace.name)
    check(value["pod_uid"] == preparation.target.pod_uid)
    name(value["pod_name"])
    sha(value["sandbox_record_sha256"])
    path_parts(value["network_namespace"])
    check(len(value["network_namespace"].encode()) <= 4096)
    return canonical(value)


class OriginalSandboxCNI:
    """One original CID/network under an explicitly installed parent pin.

    This is metadata custody on the EXISTING source plan, not a new journal,
    source key, CNI creator, allocator or positive current/native callback.
    Same worker restarts retain this object. Whole owner loss cannot re-adopt it.
    The parent must be canonical; configure the dedicated original daemon's
    NetNSMountsUnderStateDir instead of silently following /var/run aliases.
    """

    def __init__(self, *, member_sha256, directory, directory_pin):
        from gpu_platform_agent.runtime_sandbox_service import BundleParentPin

        try:
            sha(member_sha256)
            path_parts(directory)
            check(type(directory_pin) is BundleParentPin)
            check(len(directory.encode()) <= 4096)
            self.member_sha256, self.directory, self.directory_pin = (
                member_sha256,
                directory,
                directory_pin,
            )
            self.pid, self.closed = os.getpid(), False
            self.container_id = self.receipt = self.path = self.pin = self.fd = None
            self.preparation = None
            self.binding = None
            self.policy = self.identity()
            self.current()
        except Exception:
            raise SandboxCNIError() from None

    def __repr__(self):
        return "OriginalSandboxCNI()"

    def identity(self):
        return self.member_sha256, self.directory, self.directory_pin, self.pid

    def current(self):
        check(self.pid == os.getpid() and not self.closed and self.identity() == self.policy)
        with opened(self.directory, directory=True) as parent:
            self.directory_pin.matches(parent)
        if self.container_id is not None:
            check(self.fd is not None and self.pin is not None and self.path is not None)
            if self.fd is None:
                raise SandboxCNIError()
            check(type(self.preparation) is OriginalSandboxMemberPreparation)
            check(
                self.binding
                == (self.container_id, self.receipt, self.path, self.pin, self.fd, self.preparation)
            )
            check(fcntl.ioctl(self.fd, 0xB703) == 0x40000000)
            info = os.fstat(self.fd)
            check((info.st_dev, info.st_ino, info.st_uid, info.st_gid, info.st_mode) == self.pin)
            check(network_pin(self.path) == self.pin)

    def bind(self, preparation, container_id, value):
        check(self.pid == os.getpid())  # Never touch an inherited creator lock.
        try:
            check(type(preparation) is OriginalSandboxMemberPreparation)
            check(preparation.pid == os.getpid() and not preparation.recovery_only)
            with preparation.creation_lease(preparation.target):
                self.current()
                check(preparation.target.sha256 == self.member_sha256)
                raw = validate_original_network(preparation, container_id, value)
                preparation.before_store(value["pod_name"])
                if self.container_id is None:
                    # Consume before namespace I/O. A failed first bind is not
                    # retried against another path/CID/new namespace incarnation.
                    self.container_id, self.receipt = container_id, raw
                    self.preparation = preparation
                    path = value["network_namespace"]
                    parent, leaf = path.rsplit("/", 1)
                    check(parent == self.directory)
                    check(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", leaf))
                    with opened(path, directory=False) as fd:
                        check(fcntl.ioctl(fd, 0xB703) == 0x40000000)
                        info = os.fstat(fd)
                        check(info.st_uid == self.directory_pin.owner)
                        self.pin = (
                            info.st_dev,
                            info.st_ino,
                            info.st_uid,
                            info.st_gid,
                            info.st_mode,
                        )
                        self.fd, self.path = os.dup(fd), path
                        self.binding = (
                            self.container_id,
                            self.receipt,
                            self.path,
                            self.pin,
                            self.fd,
                            self.preparation,
                        )
                check(
                    self.container_id == container_id
                    and self.receipt == raw
                    and self.preparation is preparation
                )
                self.current()
                preparation._refresh()
                return self.path
        except Exception:
            raise SandboxCNIError() from None

    def bound_path(self, container_id):
        self.current()
        check(self.container_id == container_id and self.path is not None)
        return self.path

    def application_path(self, target, membership):
        """Same accepted sandbox/app store graph -> original held CNI path.

        First handoff only, not Owned restoration or an allocation/fence grant.
        Never read the incoming OCI to choose a sandbox, CID or namespace.
        """
        from gpu_platform_agent.runtime_member_graph import OriginalMemberGraph
        from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget
        from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget
        from gpu_platform_agent.strict_json import decode_json

        try:
            self.current()
            check(type(target) is RuntimeTarget and type(membership) is OriginalMemberGraph)
            check(membership.target.record() == (target.record() | {"spec_sha256": "0" * 64}))
            preparation = self.preparation
            check(type(preparation) is OriginalSandboxMemberPreparation)
            if preparation is None:
                raise SandboxCNIError()
            expected = SandboxMemberTarget(
                target.binding,
                target.group_id,
                target.generation,
                target.rank,
                target.boot_id,
                target.pod_uid,
                target.start_before,
            )
            check(preparation.target.sha256 == self.member_sha256 == expected.sha256)
            with preparation.creation_lease(preparation.target):
                preparation.current()
                membership.current()
                check(preparation.graph.receipt is not None and membership.receipt is not None)
                sandbox = decode_json(preparation.graph.receipt, "original sandbox store")
                application = decode_json(membership.receipt, "original application store")
                if not isinstance(self.receipt, bytes):
                    raise SandboxCNIError()
                network = decode_json(self.receipt, "original sandbox network")
                check(sandbox["container_id"] == application["sandbox_id"] == self.container_id)
                for key in (
                    "namespace",
                    "runtime",
                    "pod_namespace",
                    "pod_name",
                    "pod_uid",
                    "sandbox_record_sha256",
                ):
                    check(sandbox[key] == application[key] == network[key])
                self.current()
                preparation.current()
                membership.current()
                return self.path
        except Exception:
            raise SandboxCNIError() from None

    def close(self):
        check(self.pid == os.getpid())
        if not self.closed:
            self.closed = True
            if self.fd is not None:
                os.close(self.fd)  # Metadata FD only; not namespace destruction/return.
                self.fd = None
