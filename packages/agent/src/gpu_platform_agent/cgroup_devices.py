"""Fixed cgroup-v2 character-device BPF policy; not allocation/release authority.

Privileged provisioning supplies an owned cgroup FD. No wildcard, maps,
detach, replace/override, caller instructions, new store or automatic retry.
DevicePolicy has no helpers; DeviceBoundaryPolicy has one ancestry-read helper.
The installer MUST retain intent before attach and original program identity
before reporting success. Open GPU FDs/context/DMA are NOT revoked by this hook.
"""

import ctypes
import hashlib
import json
import os
import platform
import stat
import struct
from contextlib import contextmanager
from dataclasses import asdict, dataclass

PROG_TYPE = 15  # BPF_PROG_TYPE_CGROUP_DEVICE
ATTACH_TYPE = 6  # BPF_CGROUP_DEVICE
ALLOW_MULTI = 2  # Never ALLOW_OVERRIDE or REPLACE.
QUERY_EFFECTIVE = 1  # Read inherited programs, never attachment flags.
MAX_PROGRAMS = 64
CGROUP2_MAGIC = 0x63677270


class DevicePolicyError(ValueError):
    def __init__(self):
        super().__init__("CgroupDevicePolicyRejected")


def check(value):
    if not value:
        raise DevicePolicyError()


@dataclass(frozen=True, order=True)
class CharacterRule:
    major: int
    minor: int
    access: str

    def __post_init__(self):
        check(all(type(v) is int and 0 <= v < 2**31 for v in (self.major, self.minor)))
        check(type(self.access) is str and self.access in {"r", "w", "rw", "rwm"})

    @property
    def mask(self):
        return (
            (2 if "r" in self.access else 0)
            | (4 if "w" in self.access else 0)
            | (1 if "m" in self.access else 0)
        )


@dataclass(frozen=True)
class DevicePolicy:
    rules: tuple[CharacterRule, ...]

    def __post_init__(self):
        check(type(self.rules) is tuple and len(self.rules) <= 64)
        check(all(type(r) is CharacterRule for r in self.rules))
        check(tuple(sorted(self.rules)) == self.rules)
        check(len({(r.major, r.minor) for r in self.rules}) == len(self.rules))

    @property
    def sha256(self):
        body = {
            "profile": "cgroup-character-device-policy/v1",
            "rules": [asdict(r) for r in self.rules],
        }
        return hashlib.sha256(
            json.dumps(body, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()

    @property
    def instructions(self):
        # Only ctx loads, 32-bit moves/masks/shifts, conditional jumps and exit.
        # Device type is lower16; access bits are upper16 of access_type.
        rows = [(0x61, 2, 1, 0, 0), (0xBC, 3, 2, 0, 0), (0x54, 3, 0, 0, 65535)]
        rows += [
            (0x55, 3, 0, 4 + 7 * len(self.rules), 2),
            (0x74, 2, 0, 0, 16),
            (0x15, 2, 0, 2 + 7 * len(self.rules), 0),
            (0x61, 3, 1, 4, 0),
            (0x61, 4, 1, 8, 0),
        ]
        for rule in self.rules:
            rows += [
                (0x55, 3, 0, 6, rule.major),
                (0x55, 4, 0, 5, rule.minor),
                (0xBC, 5, 2, 0, 0),
                (0x54, 5, 0, 0, ~rule.mask),
                (0x55, 5, 0, 2, 0),
                (0xB4, 0, 0, 0, 1),
                (0x95, 0, 0, 0, 0),
            ]
        rows += [(0xB4, 0, 0, 0, 0), (0x95, 0, 0, 0, 0)]
        return b"".join(
            struct.pack("=BBhi", code, dst | src << 4, offset, imm)
            for code, dst, src, offset, imm in rows
        )


@dataclass(frozen=True)
class ProgramPin:
    program_id: int
    tag: str
    load_time_ns: int
    owner: int
    translated_bytes: int

    def __post_init__(self):
        check(type(self.program_id) is int and 0 < self.program_id < 2**32)
        check(
            type(self.tag) is str
            and len(self.tag) == 16
            and all(c in "0123456789abcdef" for c in self.tag)
        )
        check(type(self.load_time_ns) is int and 0 < self.load_time_ns < 2**64)
        check(type(self.owner) is int and 0 <= self.owner < 2**32)
        check(type(self.translated_bytes) is int and 0 < self.translated_bytes <= 65536)


def matches_policy_tag(program, policy):
    """Closed map-free compiler tag on SHA-1 and SHA-256 Linux kernels.

    Linux changed the digest behind the same eight-byte UAPI tag. Neither
    digest is ownership: callers must still verify the SAME ID/load-time/owner,
    original FD/link, scope, journal and current permissions. No kernel-version
    guess, foreign compiler, tag-only lookup or additional kernel effect here.
    """
    from gpu_platform_agent.cgroup_device_boundary import DeviceBoundaryPolicy
    from gpu_platform_agent.cgroup_device_infrastructure import InfrastructureDeviceBoundaryPolicy

    check(type(program) is ProgramPin)
    check(type(policy) in {DevicePolicy, DeviceBoundaryPolicy, InfrastructureDeviceBoundaryPolicy})
    raw = policy.instructions
    return program.tag in {
        hashlib.sha1(raw).hexdigest()[:16],
        hashlib.sha256(raw).hexdigest()[:16],
    }


class BpfDeviceKernel:
    """Linux UAPI only; no shell, bpftool, network, key or accounting dependency."""

    def __init__(self):
        check(platform.system() == "Linux")
        machine = platform.machine()
        check(machine in {"x86_64", "aarch64"})
        self.number = 321 if machine == "x86_64" else 280
        self.libc = ctypes.CDLL(None, use_errno=True)
        self.libc.syscall.restype = ctypes.c_long

    def _call(self, command, raw):
        check(type(command) is int and command in {5, 8, 13, 15, 16})
        buffer = ctypes.create_string_buffer(raw, len(raw))
        result = self.libc.syscall(
            ctypes.c_long(self.number),
            ctypes.c_int(command),
            ctypes.byref(buffer),
            ctypes.c_uint(len(raw)),
        )
        if result < 0:
            # Do not export kernel verifier text or private paths/instructions.
            raise DevicePolicyError()
        return result, bytes(buffer)

    def group(self, fd):
        check(type(fd) is int and fd >= 0)
        info = os.fstat(fd)
        check(
            stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o022
        )
        # Large enough for Linux statfs on both supported ABIs. Only f_type is read.
        fs = ctypes.create_string_buffer(256)
        check(self.libc.fstatfs(ctypes.c_int(fd), ctypes.byref(fs)) == 0)
        check(ctypes.c_long.from_buffer(fs).value == CGROUP2_MAGIC)
        return (info.st_dev, info.st_ino, info.st_uid, info.st_mode)

    @contextmanager
    def loaded(self, policy):
        from gpu_platform_agent.cgroup_device_boundary import DeviceBoundaryPolicy
        from gpu_platform_agent.cgroup_device_infrastructure import (
            InfrastructureDeviceBoundaryPolicy,
        )

        check(
            type(policy) in {DevicePolicy, DeviceBoundaryPolicy, InfrastructureDeviceBoundaryPolicy}
        )
        instructions = ctypes.create_string_buffer(policy.instructions)
        license = ctypes.create_string_buffer(b"GPL\x00")
        raw = struct.pack(
            "=IIQQIIQII16sII",
            PROG_TYPE,
            len(policy.instructions) // 8,
            ctypes.addressof(instructions),
            ctypes.addressof(license),
            0,
            0,
            0,
            0,
            0,
            b"gp_device",
            0,
            ATTACH_TYPE,
        )
        fd, _ = self._call(5, raw)
        try:
            pin = self.info(fd)
            check(pin.owner == os.getuid())
            yield fd, pin
        finally:
            os.close(fd)

    def info(self, fd):
        check(type(fd) is int and fd >= 0)
        info = ctypes.create_string_buffer(80)
        _, raw = self._call(15, struct.pack("=IIQ", fd, 80, ctypes.addressof(info)))
        check(struct.unpack_from("=I", raw, 4)[0] >= 80)
        kind, pid, tag, _, size, _, _, loaded, owner, maps = struct.unpack_from(
            "=II8sIIQQQII", bytes(info)
        )
        check(kind == PROG_TYPE and maps == 0)
        return ProgramPin(pid, tag.hex(), loaded, owner, size)

    def query(self, group_fd):
        return self._query(group_fd, effective=False)

    def effective(self, group_fd):
        """Read actual inherited programs; direct attachment alone is not enough."""
        return self._query(group_fd, effective=True)

    def _query(self, group_fd, *, effective):
        check(type(effective) is bool)
        self.group(group_fd)
        ids = (ctypes.c_uint32 * MAX_PROGRAMS)()
        _, raw = self._call(
            16,
            struct.pack(
                "=IIIIQII",
                group_fd,
                ATTACH_TYPE,
                QUERY_EFFECTIVE if effective else 0,
                0,
                ctypes.addressof(ids),
                MAX_PROGRAMS,
                0,
            ),
        )
        flags, count = struct.unpack_from("=I", raw, 12)[0], struct.unpack_from("=I", raw, 24)[0]
        check(count <= MAX_PROGRAMS)
        check(not effective or flags == 0)
        values = tuple(ids[:count])
        check(all(0 < pid < 2**32 for pid in values) and len(set(values)) == len(values))
        return flags, values

    def attach(self, group_fd, program_fd, *, before_effect):
        check(callable(before_effect))
        self.group(group_fd)
        before_flags, before = self.query(group_fd)
        check(before_flags in {0, ALLOW_MULTI} and len(before) < MAX_PROGRAMS)
        # A nonempty exclusive/override slot must NEVER be replaced.
        check(not before or before_flags == ALLOW_MULTI)
        pin = self.info(program_fd)
        check(pin.owner == os.getuid())
        check(pin.program_id not in before)
        before_effect()
        self._call(8, struct.pack("=IIII", group_fd, program_fd, ATTACH_TYPE, ALLOW_MULTI))
        self.current(group_fd, pin)
        return pin

    def current(self, group_fd, pin):
        check(type(pin) is ProgramPin)
        flags, programs = self.query(group_fd)
        check(flags == ALLOW_MULTI and pin.program_id in programs)
        fd, _ = self._call(13, struct.pack("=III", pin.program_id, 0, 0))
        try:
            check(self.info(fd) == pin)
        finally:
            os.close(fd)
        flags, programs = self.query(group_fd)
        check(flags == ALLOW_MULTI and pin.program_id in programs)
        return pin

    def current_effective(self, ancestor_fd, group_fd, pin):
        """Same original program must remain attached AND effective for the member.

        The caller holds the ORIGINAL FDs and cooperating journal lease through
        this read and its effect. This does not pin paths/namespaces/ownership,
        identify an allocation, revoke existing FDs, or certify physical return.
        No cached result, recovery adoption, attachment or fallback query.
        """
        ancestor, member = self.group(ancestor_fd), self.group(group_fd)
        check(ancestor != member)
        self.current(ancestor_fd, pin)
        for _ in range(2):
            _, programs = self.effective(group_fd)
            check(pin.program_id in programs)
        self.current(ancestor_fd, pin)
        check(self.group(ancestor_fd) == ancestor and self.group(group_fd) == member)
        return pin
