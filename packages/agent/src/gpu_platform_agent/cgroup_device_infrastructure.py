"""Immutable exact-TGID/cgroup/device infrastructure branch, no root wildcard.

Compile only. Installation requires SAME typed live infrastructure custody.
Saved policy reconstruction is permitted for Owned readback, not fresh trust.
"""

import json
import struct
from dataclasses import dataclass

from gpu_platform_evidence import canonical
from gpu_platform_evidence import runtime_gpu_infrastructure as contract

from gpu_platform_agent.cgroup_device_boundary import ANCESTOR_HELPER, DeviceBoundaryPolicy
from gpu_platform_agent.cgroup_devices import check

CGROUP_HELPER = 80
PID_TGID_HELPER = 14


@dataclass(frozen=True, repr=False)
class InfrastructureDeviceBoundaryPolicy:
    protected_majors: tuple[int, ...]
    ancestor_level: int
    ancestor_id: int
    infrastructure_raw: bytes

    def __post_init__(self):
        DeviceBoundaryPolicy(self.protected_majors, self.ancestor_level, self.ancestor_id)
        check(type(self.infrastructure_raw) is bytes and 0 < len(self.infrastructure_raw) <= 65536)
        check(canonical(self.infrastructure) == self.infrastructure_raw)
        contract.boundary(self.record())

    @property
    def infrastructure(self):
        return json.loads(self.infrastructure_raw)

    def record(self):
        return dict(
            protected_majors=list(self.protected_majors),
            ancestor_level=self.ancestor_level,
            ancestor_id=self.ancestor_id,
            infrastructure=self.infrastructure,
        )

    @property
    def sha256(self):
        return contract.boundary(self.record())

    @classmethod
    def from_record(cls, value):
        contract.boundary(value)
        return cls(
            tuple(value["protected_majors"]),
            value["ancestor_level"],
            value["ancestor_id"],
            canonical(value["infrastructure"]),
        )

    @property
    def instructions(self):
        contract.boundary(self.record())
        rows, labels, jumps = [], {}, []

        def emit(code, dst=0, src=0, offset=0, imm=0):
            rows.append((code, dst, src, offset, imm))

        def jump(code, dst, imm, label, src=0):
            jumps.append((len(rows), label))
            emit(code, dst, src, imm=imm)

        def label(name):
            labels[name] = len(rows)

        def imm64(dst, value):
            low, high = value & 0xFFFFFFFF, value >> 32
            emit(0x18, dst, imm=low if low < 2**31 else low - 2**32)
            emit(0, imm=high if high < 2**31 else high - 2**32)

        emit(0x61, 2, 1)
        emit(0x54, 2, imm=65535)
        jump(0x15, 2, 1, "allow")
        jump(0x55, 2, 2, "deny")
        emit(0x61, 7, 1, offset=4)
        emit(0x61, 8, 1, offset=8)
        emit(0x61, 9, 1)
        emit(0x74, 9, imm=16)
        for major in self.protected_majors:
            jump(0x15, 7, major, "protected")
        jump(0x05, 0, 0, "allow")
        label("protected")
        jump(0x15, 9, 0, "deny")
        jump(0x25, 9, 7, "deny")
        emit(0xB4, 1, imm=self.ancestor_level)
        emit(0x85, imm=ANCESTOR_HELPER)
        imm64(1, self.ancestor_id)
        jump(0x1D, 0, 0, "allow", src=1)
        emit(0xBF, 4, 9)
        emit(0x54, 4, imm=1)
        jump(0x55, 4, 0, "deny")  # no infrastructure mknod
        emit(0x85, imm=CGROUP_HELPER)
        emit(0xBF, 6, 0)
        emit(0x85, imm=PID_TGID_HELPER)
        emit(0x77, 0, imm=32)
        emit(0xBF, 5, 0)
        for index, m in enumerate(self.infrastructure["participants"]):
            following = "member" + str(index + 1)
            imm64(1, m["cgroup"]["inode"])
            jump(0x5D, 6, 0, following, src=1)
            jump(0x55, 5, m["process"]["pid"], following)
            for j, (major, minor) in enumerate(m["devices"]):
                after = "device" + str(index) + "_" + str(j)
                jump(0x55, 7, major, after)
                jump(0x15, 8, minor, "allow")
                label(after)
            label(following)
        jump(0x05, 0, 0, "deny")
        label("allow")
        emit(0xB4, imm=1)
        emit(0x95)
        label("deny")
        emit(0xB4)
        emit(0x95)
        for index, name in jumps:
            code, dst, src, _, imm = rows[index]
            offset = labels[name] - index - 1
            check(0 <= offset < 32768)
            rows[index] = code, dst, src, offset, imm
        check(len(rows) <= 512)
        return b"".join(
            struct.pack("=BBhi", code, dst | src << 4, offset, imm)
            for code, dst, src, offset, imm in rows
        )


def boundary_record(policy):
    if type(policy) is InfrastructureDeviceBoundaryPolicy:
        return policy.record()
    check(type(policy) is DeviceBoundaryPolicy)
    return dict(
        protected_majors=list(policy.protected_majors),
        ancestor_level=policy.ancestor_level,
        ancestor_id=policy.ancestor_id,
    )


def boundary_from_record(value):
    if "infrastructure" in value:
        return InfrastructureDeviceBoundaryPolicy.from_record(value)
    check(set(value) == {"protected_majors", "ancestor_level", "ancestor_id"})
    return DeviceBoundaryPolicy(
        tuple(value["protected_majors"]), value["ancestor_level"], value["ancestor_id"]
    )
