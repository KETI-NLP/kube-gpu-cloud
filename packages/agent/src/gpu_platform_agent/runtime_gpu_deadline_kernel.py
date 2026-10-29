"""Original GPU anchor/timer kernel custody; no CPU authority or fresh grant.

Capture only inside the winning first OS dispatch, restore only its signed
original snapshot. Share cgroup2/pidfd mechanics, not CPU target/custody policy.
"""

from dataclasses import asdict

from gpu_platform_evidence import runtime_gpu_deadline_kernel as contract

from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_sandbox_kernel import (
    CgroupIdentity,
    SandboxAnchorSnapshot,
    SandboxKernelSnapshot,
    _SandboxKernelCustody,
    check,
)
from gpu_platform_agent.scoped_runc import opened
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget
from gpu_platform_agent.systemd_deadline import SystemdDeadlineReader


def record(value, profile):
    result = asdict(value)
    result["anchor"]["namespaces"] = [list(pair) for pair in value.anchor.namespaces]
    return {"profile": profile, **result}


def decode(cls, value, validate):
    validate(value)
    fields = {n: value[n] for n in cls.__dataclass_fields__}
    anchor = fields["anchor"].copy()
    anchor["namespaces"] = tuple(tuple(pair) for pair in anchor["namespaces"])
    result = cls(
        **(
            fields
            | {"anchor": ShimIdentity(**anchor), "cgroup": CgroupIdentity(**fields["cgroup"])}
        )
    )
    check(result.record() == value)
    return result


class GPUKernelSnapshot(SandboxKernelSnapshot):
    def __post_init__(self):
        check(type(self.anchor) is ShimIdentity and type(self.cgroup) is CgroupIdentity)
        contract.snapshot(self.record())

    def record(self):
        return record(self, contract.PROFILE)

    @classmethod
    def from_record(cls, value):
        return decode(cls, value, contract.snapshot)


class GPUAnchorSnapshot(SandboxAnchorSnapshot):
    def __post_init__(self):
        check(type(self.anchor) is ShimIdentity and type(self.cgroup) is CgroupIdentity)
        contract.anchor_snapshot(self.record())

    def record(self):
        return record(self, contract.ANCHOR_PROFILE)

    @classmethod
    def from_record(cls, value):
        return decode(cls, value, contract.anchor_snapshot)

    def with_timer(self, invocation):
        return GPUKernelSnapshot(
            self.plan_sha256,
            self.target_sha256,
            self.service_invocation,
            invocation,
            self.anchor,
            self.cgroup,
        )


class _GPUKernelCustody(_SandboxKernelCustody):
    target_kind = RuntimeTarget
    anchor_kind = GPUAnchorSnapshot
    kernel_kind = GPUKernelSnapshot

    def __init__(self, reader, original, *, group_fd=None):
        check(type(reader) is SystemdDeadlineReader and reader.plan.gpu_managed)
        super().__init__(reader, original, group_fd=group_fd)


class GPUDeadlineAnchorCustody(_GPUKernelCustody):
    def __init__(self, reader, original, *, group_fd=None):
        check(type(original) is GPUAnchorSnapshot)
        super().__init__(reader, original, group_fd=group_fd)

    @classmethod
    def capture(cls, reader, invocation):
        check(type(reader) is SystemdDeadlineReader and reader.plan.gpu_managed)
        check(type(reader.plan.target) is RuntimeTarget and not reader.plan.diagnostic)
        native = reader.anchor_process(invocation)
        anchor = ShimIdentity.inspect_kernel(native["pid"])
        check(anchor.cgroup == native["cgroup"] and anchor.boot_id == native["boot_id"])
        with opened("/sys/fs/cgroup" + anchor.cgroup, directory=True) as fd:
            group = CgroupIdentity.read(fd)
            return cls(
                reader,
                GPUAnchorSnapshot(
                    reader.plan.sha256, reader.plan.target.sha256, invocation, anchor, group
                ),
                group_fd=fd,
            )


class GPUDeadlineKernelCustody(_GPUKernelCustody):
    def __init__(self, reader, original):
        check(type(original) is GPUKernelSnapshot)
        super().__init__(reader, original)

    @classmethod
    def from_anchor(cls, held, invocation):
        check(type(held) is GPUDeadlineAnchorCustody)
        held.inspect(held.reader.plan.target)
        original = held.original.with_timer(invocation)
        result = object.__new__(cls)
        result.reader, result.original, result.owner_pid = held.reader, original, held.owner_pid
        result.policy = result._policy()
        result.anchor, result.group = held.anchor, held.group
        result.inspect(result.reader.plan.target)
        held.anchor = held.group = None  # Transfer only after successful original readback.
        return result
