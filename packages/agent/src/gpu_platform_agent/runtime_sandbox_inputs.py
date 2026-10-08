"""Original CPU image/config captured before mount; verify only after caller auth.

Metadata current is not a native grant. No zero execution target, allocation,
mount, image extraction, spec rewrite, default provider/key or new journal.
"""

import hashlib
import os
import stat
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent.runtime_cri import CRINativeOptions
from gpu_platform_agent.runtime_image import ImageRootfs, archive_tree
from gpu_platform_agent.runtime_sandbox_execution import (
    DEADLINE_NAMINGS,
    CurrentSandboxRuntime,
    SandboxExecutionTarget,
    prepare,
    validate_preparation_current,
)
from gpu_platform_agent.runtime_sandbox_member import (
    OriginalSandboxMemberPreparation,
    SandboxSourceTarget,
)
from gpu_platform_agent.runtime_sandbox_user import SandboxUserPolicy
from gpu_platform_agent.scoped_runc import DirectoryPin, file_identity, opened
from gpu_platform_agent.scoped_runtime_guard import aware, validate_current
from gpu_platform_agent.strict_json import decode_json

FACTORY = {
    "creation_lease",
    "preparation",
    "cri",
    "binary",
    "binary_sha256",
    "runtime_root",
    "root_pin",
    "journal_directory",
    "key_file",
    "current_reader",
    "clock",
}


def validate_factory(factory):
    """Closed CPU inputs; optional SAME preparation remote/anchor/OS reader.

    The peer is derived from the held original shim, never supplied by a task.
    Legacy explicit native-only fixture/provider inputs remain byte compatible.
    """
    from gpu_platform_agent.runtime_permission_reader import RuntimePermissionRemote

    optional = {"permission_remote", "deadline_anchor_sha256", "os_reader", "host_reference"}
    check(type(factory) is dict and FACTORY <= set(factory) <= FACTORY | optional)
    if "host_reference" in factory:
        from gpu_platform_agent.runtime_sandbox_host_reference import (
            OriginalSandboxHostReferenceCapture,
        )

        check(type(factory["host_reference"]) is OriginalSandboxHostReferenceCapture)
        factory["host_reference"].current(factory["preparation"])
    from gpu_platform_agent.runtime_sandbox_current import InstalledSandboxCurrent
    from gpu_platform_agent.runtime_sandbox_installation import OriginalSandboxInstaller

    if type(factory["current_reader"]) in (InstalledSandboxCurrent, OriginalSandboxInstaller):
        check("deadline_anchor_sha256" in factory and "permission_remote" in factory)
        check("os_reader" not in factory)
        if type(factory["current_reader"]) is OriginalSandboxInstaller:
            factory["current_reader"].factory_current(factory)
        else:
            check(factory["current_reader"].preparation is factory["preparation"])
    if "permission_remote" in factory:
        check(type(factory["permission_remote"]) is RuntimePermissionRemote)
        check(factory["permission_remote"] is factory["preparation"].remote)
    if "deadline_anchor_sha256" in factory:
        sha(factory["deadline_anchor_sha256"])
        check("permission_remote" in factory)
    if "os_reader" in factory:
        from gpu_platform_agent.systemd_deadline import SystemdDeadlineReader

        check(
            "deadline_anchor_sha256" in factory
            and type(factory["os_reader"]) is SystemdDeadlineReader
        )


class SandboxInputsError(ValueError):
    def __init__(self):
        super().__init__("RuntimeSandboxInputsRejected")


def check(value):
    if not value:
        raise SandboxInputsError()


@dataclass(frozen=True, repr=False)
class DeferredSandboxInputs:
    target: SandboxSourceTarget
    preparation: OriginalSandboxMemberPreparation
    archive: str
    reference: str
    image_config: bytes
    expected_spec_sha256: str
    network_namespace: str
    cpu_milli: int
    memory_bytes: int
    bundle: str
    bundle_pin: DirectoryPin
    current_reader: Callable[[SandboxExecutionTarget, str], CurrentSandboxRuntime]
    clock: Callable[[], datetime]
    archive_pin: tuple
    deadline_anchor_sha256: str | None
    deadline_naming: str
    user_policy: SandboxUserPolicy | None
    _identity: tuple

    def __repr__(self):
        return "DeferredSandboxInputs()"

    def identity(self):
        return (
            self.target.sha256,
            self.preparation,
            self.preparation.creation_lease,
            self.archive,
            self.reference,
            self.image_config,
            self.expected_spec_sha256,
            self.network_namespace,
            self.cpu_milli,
            self.memory_bytes,
            self.bundle,
            self.bundle_pin,
            self.current_reader,
            self.clock,
            self.archive_pin,
            self.deadline_anchor_sha256,
            self.deadline_naming,
            None if self.user_policy is None else self.user_policy.record(),
            os.getpid(),
        )

    def admission_current(self):
        """Original NewAdmission metadata, never imposed on Known/Owned cleanup."""
        check(self._identity == self.identity())
        p = self.preparation
        check(type(p) is OriginalSandboxMemberPreparation and p.pid == os.getpid())
        check(p.target.sha256 == self.target.member.sha256)
        p._refresh()  # Caller holds the SAME original creator lease.
        check(p.graph.receipt is not None)
        assert p.graph.receipt is not None
        receipt = decode_json(p.graph.receipt, "original CPU member")
        check(digest(receipt) == self.target.receipt_sha256)
        check(receipt["container_id"] == self.target.container_id)
        now = aware(self.clock())
        check(
            p.target.binding.issued_at
            <= now
            < min(p.target.start_before, p.target.binding.expires_at)
        )

    def _current(self):
        self.admission_current()
        with opened(self.bundle, directory=True) as fd:
            self.bundle_pin.matches(fd)
        with opened(self.archive, directory=False) as fd:
            check(file_identity(os.fstat(fd)) == self.archive_pin)

    def bind(self, target, handoff, factory):
        check(target is self.target and type(handoff) is type(factory) is dict)
        check(set(handoff) == {"directory", "directory_pin", "creation_lease"})
        validate_factory(factory)
        check(factory.get("deadline_anchor_sha256") == self.deadline_anchor_sha256)
        check(handoff["directory"] == self.bundle and handoff["directory_pin"] == self.bundle_pin)
        check(factory["preparation"] is self.preparation)
        check(
            factory["creation_lease"]
            is handoff["creation_lease"]
            is self.preparation.creation_lease
        )
        check(type(factory["cri"]) is CRINativeOptions)
        check(factory["current_reader"] is self.current_reader and factory["clock"] is self.clock)
        self._current()

    def materialize(self, caller_scope):
        """Same post-mount worker, original spec hardening only after auth/approval."""
        from gpu_platform_agent.runtime_cri_peer import CRICallerScope

        check(type(caller_scope) is CRICallerScope and self.preparation.pid == os.getpid())
        check(caller_scope.call.operation == "create")
        check(caller_scope.call.container_id == self.target.container_id)

        def current():
            caller_scope()
            view = os.stat("/proc/thread-self/ns/mnt")
            check((view.st_dev, view.st_ino) == caller_scope.parent.namespaces[0])
            self._current()

        try:
            with self.preparation.creation_lease(self.preparation.target):
                current()
                image = ImageRootfs.prepare(
                    self.archive,
                    reference=self.reference,
                    architecture=self.target.binding.nodes[self.target.member.rank].architecture,
                    root=self.bundle + "/rootfs",
                )
                current()
                with opened(self.bundle, directory=True) as fd:
                    self.bundle_pin.matches(fd)
                    leaf = os.open(
                        "config.json", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd
                    )
                    try:
                        before = os.fstat(leaf)
                        check(stat.S_ISREG(before.st_mode) and before.st_nlink == 1)
                        check(before.st_uid == os.getuid() and not before.st_mode & 0o6022)
                        check(0 < before.st_size <= 1048576)
                        raw = os.read(leaf, 1048577)
                        check(len(raw) == before.st_size)
                        check(hashlib.sha256(raw).hexdigest() == self.expected_spec_sha256)
                        check(file_identity(os.fstat(leaf)) == file_identity(before))
                        target, policy = prepare(
                            self.preparation,
                            image=image,
                            image_config=self.image_config,
                            raw_spec=raw,
                            bundle=self.bundle,
                            network_namespace=self.network_namespace,
                            cpu_milli=self.cpu_milli,
                            memory_bytes=self.memory_bytes,
                            deadline_parent_group=self.deadline_parent_group(),
                            deadline_naming=self.deadline_naming,
                            user_policy=self.user_policy,
                        )
                        current()
                        self.execution_current(target)
                        current()
                        check(
                            file_identity(os.stat("config.json", dir_fd=fd, follow_symlinks=False))
                            == file_identity(before)
                        )
                        os.fchmod(leaf, 0o600)  # Exact approved bytes, never OCI rewriting.
                        os.fsync(leaf)
                        os.fsync(fd)
                        check(
                            file_identity(os.fstat(leaf))
                            == file_identity(
                                os.stat("config.json", dir_fd=fd, follow_symlinks=False)
                            )
                        )
                        check(stat.S_IMODE(os.fstat(leaf).st_mode) == 0o600)
                    finally:
                        os.close(leaf)
                current()
                self.execution_current(target)
                current()
                return target, policy
        except Exception:
            self.preparation.lost = True
            raise SandboxInputsError() from None

    def deadline_parent_group(self):
        if self.deadline_anchor_sha256 is None:
            return None
        from gpu_platform_agent.systemd_deadline import sandbox_service

        return "/system.slice/" + sandbox_service(
            self.target.member,
            self.target.receipt_sha256,
            self.target.container_id,
            naming=self.deadline_naming,
        )

    def execution_current(self, target):
        current, now = self.current_reader(target, "create"), aware(self.clock())
        if self.deadline_anchor_sha256 is None:
            validate_current(current, target, launch=True, now=now)
        else:
            check(self.deadline_parent_group() is not None)
            validate_preparation_current(current, target, now=now)


def capture(
    target,
    preparation,
    *,
    archive,
    reference,
    image_config,
    expected_spec_sha256,
    network_namespace,
    cpu_milli,
    memory_bytes,
    bundle,
    bundle_pin,
    current_reader,
    clock,
    deadline_anchor_sha256=None,
    deadline_naming="receipt-v1",
    user_policy=None,
):
    """Original accepted metadata only; no rootfs/config read before mounted caller."""
    try:
        check(
            type(target) is SandboxSourceTarget
            and type(preparation) is OriginalSandboxMemberPreparation
        )
        check(preparation.pid == os.getpid() and type(bundle_pin) is DirectoryPin)
        check(callable(current_reader) and callable(clock))
        check(type(image_config) is bytes and 0 < len(image_config) <= 1048576)
        if user_policy is not None:
            check(type(user_policy) is SandboxUserPolicy)
            check(user_policy.member_sha256 == target.member.sha256)
            from gpu_platform_agent.runtime_sandbox_execution import sandbox_program

            sandbox_program(image_config, user_policy)
        sha(expected_spec_sha256)
        check(deadline_naming in DEADLINE_NAMINGS)
        check(deadline_naming == "receipt-v1" or deadline_anchor_sha256 is not None)
        if deadline_anchor_sha256 is not None:
            sha(deadline_anchor_sha256)
        check(type(cpu_milli) is int and 1 <= cpu_milli <= 1000)
        check(type(memory_bytes) is int and 4 * 1024**2 <= memory_bytes <= 256 * 1024**2)
        check(type(network_namespace) is str and network_namespace.startswith("/"))
        check("\x00" not in network_namespace and len(network_namespace.encode()) <= 4096)
        with preparation.creation_lease(preparation.target):
            check(preparation.target.sha256 == target.member.sha256)
            preparation._refresh()  # Original admission BEFORE archive I/O too.
            check(preparation.graph.receipt is not None)
            assert preparation.graph.receipt is not None
            receipt = decode_json(preparation.graph.receipt, "original CPU member")
            check(digest(receipt) == target.receipt_sha256)
            check(receipt["container_id"] == target.container_id)
            check(
                target.binding.issued_at
                <= aware(clock())
                < min(target.member.start_before, target.binding.expires_at)
            )
            with opened(archive, directory=False) as fd:
                pin = file_identity(os.fstat(fd))
            _manifest, config, _tree = archive_tree(
                archive, reference, target.binding.nodes[target.member.rank].architecture
            )
            check(hashlib.sha256(image_config).hexdigest() == config)
            value = DeferredSandboxInputs(
                target,
                preparation,
                archive,
                reference,
                image_config,
                expected_spec_sha256,
                network_namespace,
                cpu_milli,
                memory_bytes,
                bundle,
                bundle_pin,
                current_reader,
                clock,
                pin,
                deadline_anchor_sha256,
                deadline_naming,
                user_policy,
                (),
            )
            from dataclasses import replace

            value = replace(value, _identity=value.identity())
            value._current()
            return value
    except Exception:
        raise SandboxInputsError() from None
