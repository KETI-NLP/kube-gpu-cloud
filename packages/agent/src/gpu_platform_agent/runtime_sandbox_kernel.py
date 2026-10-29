"""Original CPU deadline kernel custody, not native execution/fence authority.

Read-only cgroup2 inode and original pidfd checks. The trusted installer supplies
the ORIGINAL snapshot; a unit-name/MainPID lookup cannot initialize ownership.
Serialization is for the existing signed custody, not another journal or key.
This component never grants the separate independent-deadline current bit.
"""

import ctypes
import os
import stat
from dataclasses import asdict, dataclass

from gpu_platform_evidence import digest
from gpu_platform_evidence import runtime_sandbox_kernel as contract
from gpu_platform_evidence.node_observation import sha

from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_sandbox_execution import SandboxExecutionTarget
from gpu_platform_agent.scoped_runc import opened, path_parts
from gpu_platform_agent.systemd_deadline import SystemdDeadlineReader

PROFILE = contract.PROFILE
ANCHOR_PROFILE = contract.ANCHOR_PROFILE
CGROUP2_MAGIC = 0x63677270


class SandboxKernelError(ValueError):
    def __init__(self):
        super().__init__("RuntimeSandboxKernelRejected")


def check(value):
    if not value:
        raise SandboxKernelError()


@dataclass(frozen=True)
class CgroupIdentity:
    device: int
    inode: int
    owner: int
    group: int
    mode: int

    def __post_init__(self):
        check(all(type(v) is int and v >= 0 for v in asdict(self).values()))
        check(self.inode > 0 and self.owner == self.group == 0)
        check(stat.S_ISDIR(self.mode) and not self.mode & 0o022)

    @classmethod
    def read(cls, fd):
        """Linux cgroup2 read only; no BPF/systemd/cgroup mutation."""
        check(type(fd) is int and fd >= 0)
        before = os.fstat(fd)
        fs = ctypes.create_string_buffer(256)  # Linux statfs on amd64/arm64.
        check(ctypes.CDLL(None, use_errno=True).fstatfs(ctypes.c_int(fd), ctypes.byref(fs)) == 0)
        check(ctypes.c_long.from_buffer(fs).value == CGROUP2_MAGIC)
        result = cls(before.st_dev, before.st_ino, before.st_uid, before.st_gid, before.st_mode)
        after = os.fstat(fd)
        check(result == cls(after.st_dev, after.st_ino, after.st_uid, after.st_gid, after.st_mode))
        return result


class CgroupHandle:
    """Held original inode AND fresh exact-path identity; no pathname rebase."""

    def __init__(self, group, original, *, kernel_fd=None):
        self.fd = None
        try:
            path_parts(group) if group != "/" else None
            check(type(original) is CgroupIdentity)
            self.group, self.original, self.owner_pid = group, original, os.getpid()
            self.policy = group, original, self.owner_pid
            if kernel_fd is None:
                with opened(
                    "/sys/fs/cgroup" + (group if group != "/" else ""), directory=True
                ) as fd:
                    check(CgroupIdentity.read(fd) == original)
                    self.fd = os.dup(fd)
            else:
                # Borrow the ORIGINAL held/received kernel object, never replace
                # it with a fresh path open. Validate before opening ANY path:
                # a closed descriptor must not alias our own subsequent open.
                check(type(kernel_fd) is int and kernel_fd > 2)
                check(CgroupIdentity.read(kernel_fd) == original)
                self.fd = os.dup(kernel_fd)
                check(CgroupIdentity.read(self.fd) == original)
            os.set_inheritable(self.fd, False)  # Own copy only; borrowed OFD unchanged.
            self.inspect()
        except BaseException as error:
            try:
                self.close()
            finally:
                if isinstance(error, Exception):
                    raise SandboxKernelError() from None
                raise error

    def inspect(self):
        try:
            check(self.owner_pid == os.getpid() and self.fd is not None)
            check((self.group, self.original, self.owner_pid) == self.policy)
            check(CgroupIdentity.read(self.fd) == self.original)
            with opened(
                "/sys/fs/cgroup" + (self.group if self.group != "/" else ""), directory=True
            ) as fd:
                check(CgroupIdentity.read(fd) == self.original)
            check(CgroupIdentity.read(self.fd) == self.original)
            return self.original
        except Exception:
            raise SandboxKernelError() from None

    def close(self):
        if self.fd is not None:
            fd, self.fd = self.fd, None
            os.close(fd)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


@dataclass(frozen=True, repr=False)
class SandboxKernelSnapshot:
    plan_sha256: str
    target_sha256: str
    service_invocation: str
    timer_invocation: str
    anchor: ShimIdentity
    cgroup: CgroupIdentity

    def __post_init__(self):
        sha(self.plan_sha256)
        sha(self.target_sha256)
        for pin in (self.service_invocation, self.timer_invocation):
            check(
                type(pin) is str
                and len(pin) == 32
                and pin != "0" * 32
                and all(c in "0123456789abcdef" for c in pin)
            )
        check(self.service_invocation != self.timer_invocation)
        check(type(self.anchor) is ShimIdentity and type(self.cgroup) is CgroupIdentity)
        check(self.anchor.uid == self.anchor.gid == 0 and self.anchor.parent_pid == 1)
        contract.snapshot(self.record())

    def record(self):
        value = asdict(self)
        value["anchor"]["namespaces"] = [list(pair) for pair in self.anchor.namespaces]
        return {"profile": PROFILE, **value}

    @property
    def sha256(self):
        return digest(self.record())

    @classmethod
    def from_record(cls, value):
        """Parse only; caller MUST verify original signed history before use."""
        try:
            check(type(value) is dict and set(value) == {"profile", *cls.__dataclass_fields__})
            check(value["profile"] == PROFILE and type(value["anchor"]) is dict)
            anchor = dict(value["anchor"])
            check(type(anchor.get("namespaces")) is list)
            check(all(type(p) is list for p in anchor["namespaces"]))
            anchor["namespaces"] = tuple(tuple(pair) for pair in anchor["namespaces"])
            result = cls(
                **{k: value[k] for k in cls.__dataclass_fields__ if k not in {"anchor", "cgroup"}},
                anchor=ShimIdentity(**anchor),
                cgroup=CgroupIdentity(**value["cgroup"]),
            )
            check(result.record() == value)
            return result
        except Exception:
            raise SandboxKernelError() from None


@dataclass(frozen=True, repr=False)
class SandboxAnchorSnapshot:
    plan_sha256: str
    target_sha256: str
    service_invocation: str
    anchor: ShimIdentity
    cgroup: CgroupIdentity

    def __post_init__(self):
        check(type(self.anchor) is ShimIdentity and type(self.cgroup) is CgroupIdentity)
        contract.anchor_snapshot(self.record())

    def record(self):
        value = asdict(self)
        value["anchor"]["namespaces"] = [list(pair) for pair in self.anchor.namespaces]
        return {"profile": ANCHOR_PROFILE, **value}

    @property
    def sha256(self):
        return digest(self.record())

    @classmethod
    def from_record(cls, value):
        try:
            contract.anchor_snapshot(value)
            data = {k: value[k] for k in cls.__dataclass_fields__}
            anchor = dict(data["anchor"])
            anchor["namespaces"] = tuple(tuple(pair) for pair in anchor["namespaces"])
            data["anchor"], data["cgroup"] = (
                ShimIdentity(**anchor),
                CgroupIdentity(**data["cgroup"]),
            )
            result = cls(**data)
            check(result.record() == value)
            return result
        except Exception:
            raise SandboxKernelError() from None

    def with_timer(self, invocation):
        return SandboxKernelSnapshot(
            self.plan_sha256,
            self.target_sha256,
            self.service_invocation,
            invocation,
            self.anchor,
            self.cgroup,
        )


class _SandboxKernelCustody:
    """Same retained CPU anchor/cgroup, read against original OS invocations.

    No implicit discovery/capture, positive callback, numerical PID adoption or
    native State call. Thus this reader cannot recurse into the execution guard.
    Loss/exit/replacement closes admission, never releases Unknown or GPU holds.
    """

    target_kind: type = SandboxExecutionTarget
    anchor_kind: type = SandboxAnchorSnapshot
    kernel_kind: type = SandboxKernelSnapshot

    def _policy(self):
        return (
            self.reader,
            self.original,
            self.owner_pid,
            type(self),
            self.target_kind,
            self.anchor_kind,
            self.kernel_kind,
        )

    def __init__(self, reader, original, *, group_fd=None):
        self.anchor = self.group = None
        try:
            check(type(reader) is SystemdDeadlineReader)
            check(type(original) in {self.kernel_kind, self.anchor_kind})
            check(type(reader.plan.target) is self.target_kind and not reader.plan.diagnostic)
            check(reader.plan.sha256 == original.plan_sha256)
            check(reader.plan.target.sha256 == original.target_sha256)
            check(original.anchor.boot_id == reader.plan.target.scope.boot_id)
            check(original.anchor.executable_sha256 == reader.plan.anchor_sha256)
            check(original.anchor.cgroup == reader.plan.anchor_group)
            self.reader, self.original, self.owner_pid = reader, original, os.getpid()
            self.policy = self._policy()
            self.anchor = KernelProcessHandle(original.anchor)
            self.group = CgroupHandle(
                original.anchor.cgroup,
                original.cgroup,
                **({} if group_fd is None else {"kernel_fd": group_fd}),
            )
            self.inspect(reader.plan.target)
        except BaseException as error:
            try:
                self.close()
            finally:
                if isinstance(error, Exception):
                    raise SandboxKernelError() from None
                raise error

    def inspect(self, target):
        try:
            check(self.owner_pid == os.getpid() and self._policy() == self.policy)
            check(
                type(target) is self.target_kind
                and self.anchor is not None
                and self.group is not None
            )
            assert self.anchor is not None and self.group is not None
            original, reader = self.original, self.reader
            check(
                target.sha256 == original.target_sha256
                and reader.plan.sha256 == original.plan_sha256
            )
            expected = {
                "pid": original.anchor.pid,
                "cgroup": original.anchor.cgroup,
                "boot_id": original.anchor.boot_id,
            }
            for _ in range(2):
                check(reader.anchor_process(original.service_invocation) == expected)
                if isinstance(original, SandboxKernelSnapshot):
                    check(reader.identity(reader.plan.timer) == original.timer_invocation)
                check(self.anchor.inspect() == original.anchor)
                check(self.group.inspect() == original.cgroup)
                # Root-owned system manager namespace, not a container/user manager.
                manager = ShimIdentity.inspect_kernel(1)
                check(
                    manager.boot_id == original.anchor.boot_id and manager.uid == manager.gid == 0
                )
                check(manager.namespaces == original.anchor.namespaces)
                check(reader.anchor_process(original.service_invocation) == expected)
                if isinstance(original, SandboxKernelSnapshot):
                    check(reader.identity(reader.plan.timer) == original.timer_invocation)
            check(reader.plan.sha256 == original.plan_sha256)
            return {
                "profile": original.record()["profile"],
                "snapshot_sha256": original.sha256,
                "target_sha256": target.sha256,
                "kernel_custody_matches": True,
                "independent_deadline_verified": False,
                "allocation_authority_verified": False,
                "physical_release_verified": False,
                "settlement_authorized": False,
            }
        except Exception:
            raise SandboxKernelError() from None

    def close(self):
        for name in ("group", "anchor"):
            handle = getattr(self, name)
            if handle is not None:
                setattr(self, name, None)
                handle.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


class SandboxDeadlineKernelCustody(_SandboxKernelCustody):
    def __init__(self, reader, original):
        check(type(original) is SandboxKernelSnapshot)
        super().__init__(reader, original)

    @classmethod
    def from_anchor(cls, held, invocation):
        """Transfer SAME original held handles; no second pidfd_open or lookup."""
        try:
            check(type(held) is SandboxDeadlineAnchorCustody)
            held.inspect(held.reader.plan.target)
            original = held.original.with_timer(invocation)
            result = object.__new__(cls)
            result.reader, result.original, result.owner_pid = held.reader, original, held.owner_pid
            result.policy = result._policy()
            result.anchor, result.group = held.anchor, held.group
            result.inspect(result.reader.plan.target)
            held.anchor = held.group = None  # Transfer only AFTER successful checks.
            return result
        except Exception:
            raise SandboxKernelError() from None


class SandboxDeadlineAnchorCustody(_SandboxKernelCustody):
    def __init__(self, reader, original, *, group_fd=None):
        check(type(original) is SandboxAnchorSnapshot)
        super().__init__(reader, original, group_fd=group_fd)

    @classmethod
    def capture(cls, reader, invocation):
        """FIRST effect readback only: installer must hold original dispatch lease.

        Never used by restore/Known retry. Invocation comes from this install's
        durable unit Observation, not caller data, PID discovery or a grant.
        """
        try:
            check(type(reader) is SystemdDeadlineReader)
            check(type(reader.plan.target) is SandboxExecutionTarget and not reader.plan.diagnostic)
            native = reader.anchor_process(invocation)
            anchor = ShimIdentity.inspect_kernel(native["pid"])
            check(anchor.cgroup == native["cgroup"] and anchor.boot_id == native["boot_id"])
            with opened("/sys/fs/cgroup" + anchor.cgroup, directory=True) as fd:
                group = CgroupIdentity.read(fd)
                original = SandboxAnchorSnapshot(
                    reader.plan.sha256, reader.plan.target.sha256, invocation, anchor, group
                )
                return cls(reader, original, group_fd=fd)
        except Exception:
            raise SandboxKernelError() from None
