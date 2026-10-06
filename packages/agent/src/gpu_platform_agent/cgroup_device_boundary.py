"""Compiled GPU-major boundary for an ORIGINAL managed cgroup subtree.

This is a kernel enforcement primitive for the allocator, NOT an allocator,
current provider, physical-release witness or permission to attach at host root.
The installer must independently pin the full host cgroup namespace/hierarchy,
original parent FD/inode/absolute level and complete driver device majors. It
must retain original intent/result in the existing authority journal and assess
all affected host users BEFORE attachment. Already-open FDs/context/DMA are not
revoked. No maps, mutable ownership state, monitor exceptions, detach or retry.
"""

import hashlib
import json
import struct
from dataclasses import asdict, dataclass

from gpu_platform_agent.cgroup_devices import check

ANCESTOR_HELPER = 123  # BPF_FUNC_get_current_ancestor_cgroup_id, Linux UAPI.


@dataclass(frozen=True)
class DeviceBoundaryPolicy:
    protected_majors: tuple[int, ...]
    ancestor_level: int
    ancestor_id: int

    def __post_init__(self):
        check(type(self.protected_majors) is tuple and 0 < len(self.protected_majors) <= 16)
        check(all(type(v) is int and 1 < v < 2**31 and v != 5 for v in self.protected_majors))
        check(tuple(sorted(set(self.protected_majors))) == self.protected_majors)
        # Level zero is the host root and would authorize the entire host.
        # Neither a process-local cgroup namespace level nor a path is approval.
        check(type(self.ancestor_level) is int and 1 <= self.ancestor_level <= 64)
        check(type(self.ancestor_id) is int and 1 < self.ancestor_id < 2**64)

    @property
    def sha256(self):
        return hashlib.sha256(
            json.dumps(
                {"profile": "cgroup-managed-device-boundary/v1", **asdict(self)},
                sort_keys=True,
                separators=(",", ":"),
            ).encode()
        ).hexdigest()

    @property
    def instructions(self):
        # All jumps are forward; the sole helper reads actual task ancestry.
        # Device aliases/extra minors on a protected major cannot escape. This
        # layer does NOT select a GPU or override another ancestor restriction.
        rows = []
        labels, jumps = {}, []

        def emit(code, dst=0, src=0, offset=0, imm=0):
            rows.append((code, dst, src, offset, imm))

        def jump(code, dst, imm, label, src=0):
            jumps.append((len(rows), label))
            emit(code, dst, src, imm=imm)

        def label(name):
            labels[name] = len(rows)

        emit(0x61, 2, 1)  # access_type
        emit(0x54, 2, imm=65535)
        jump(0x15, 2, 1, "allow")  # block devices remain unaffected
        jump(0x55, 2, 2, "deny")  # reject unknown device types
        emit(0x61, 3, 1, offset=4)  # major
        for major in self.protected_majors:
            jump(0x15, 3, major, "protected")
        jump(0x05, 0, 0, "allow")
        label("protected")
        emit(0x61, 4, 1)
        emit(0x74, 4, imm=16)
        jump(0x15, 4, 0, "deny")
        jump(0x25, 4, 7, "deny")  # unknown access bits
        emit(0xB4, 1, imm=self.ancestor_level)
        emit(0x85, imm=ANCESTOR_HELPER)
        # Full 64-bit comparison: never truncate a kernfs/cgroup identity.
        low, high = self.ancestor_id & 0xFFFFFFFF, self.ancestor_id >> 32
        emit(0x18, 1, imm=low if low < 2**31 else low - 2**32)
        emit(0, imm=high if high < 2**31 else high - 2**32)
        jump(0x5D, 0, 0, "deny", src=1)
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
        return b"".join(
            struct.pack("=BBhi", code, dst | src << 4, offset, imm)
            for code, dst, src, offset, imm in rows
        )
