"""Exact cgroup-device link ownership; NEVER legacy PROG_DETACH or adoption.

The original owner retains the returned FD across worker restarts. Last-FD
close can remove a link; that is not a physical-return receipt. Whole-owner
loss is Unknown, not permission to discover another link or attach again.
No bpffs mount/pin, host path writes, network, key, store or accounting here.
"""

import ctypes
import os
import struct
from dataclasses import dataclass
from threading import RLock

from gpu_platform_agent.cgroup_devices import (
    ALLOW_MULTI,
    ATTACH_TYPE,
    MAX_PROGRAMS,
    BpfDeviceKernel,
    ProgramPin,
    check,
)

LINK_TYPE = 3  # BPF_LINK_TYPE_CGROUP
LINK_CREATE = 28
LINK_DETACH = 34


@dataclass(frozen=True)
class LinkPin:
    link_id: int
    program_id: int
    cgroup_id: int
    attach_type: int = ATTACH_TYPE

    def __post_init__(self):
        check(all(type(v) is int and 0 < v < 2**32 for v in (self.link_id, self.program_id)))
        check(type(self.cgroup_id) is int and 0 < self.cgroup_id < 2**64)
        check(type(self.attach_type) is int and self.attach_type == ATTACH_TYPE)


class BpfCgroupDeviceLink:
    """Closed UAPI port. Only NEW original attachment, never legacy conversion."""

    def __init__(self, kernel):
        check(type(kernel) is BpfDeviceKernel)
        self.kernel = self.kernel_pin = kernel

    def _call(self, command, raw):
        check(self.kernel is self.kernel_pin and type(self.kernel) is BpfDeviceKernel)
        check(type(command) is int and command in {15, LINK_CREATE, LINK_DETACH})
        buffer = ctypes.create_string_buffer(raw, len(raw))
        result = self.kernel.libc.syscall(
            ctypes.c_long(self.kernel.number),
            ctypes.c_int(command),
            ctypes.byref(buffer),
            ctypes.c_uint(len(raw)),
        )
        check(result >= 0)
        return result, bytes(buffer)

    def info(self, fd):
        check(type(fd) is int and 0 <= fd < 2**32)
        info = ctypes.create_string_buffer(32)
        _, raw = self._call(15, struct.pack("=IIQ", fd, 32, ctypes.addressof(info)))
        check(struct.unpack_from("=I", raw, 4)[0] >= 32)
        kind, link_id, program_id, cgroup_id, attach_type = struct.unpack("=III4xQI4x", bytes(info))
        check(kind == LINK_TYPE and attach_type == ATTACH_TYPE)
        check(all(0 < v < 2**32 for v in (link_id, program_id)))
        return link_id, program_id, cgroup_id, attach_type

    def create(self, group_fd, program_fd, *, before_effect):
        check(callable(before_effect))
        kernel = self.kernel
        group = kernel.group(group_fd)
        pin = kernel.info(program_fd)
        check(pin.owner == os.getuid())
        before_effect()
        # Recheck AFTER slow permission/identity IO; never retrofit a legacy
        # attachment of this program or replace another owner's exclusive slot.
        check(kernel.group(group_fd) == group and kernel.info(program_fd) == pin)
        flags, programs = kernel.query(group_fd)
        check(flags in {0, ALLOW_MULTI} and (not programs or flags == ALLOW_MULTI))
        check(len(programs) < MAX_PROGRAMS and pin.program_id not in programs)
        fd, _ = self._call(LINK_CREATE, struct.pack("=IIII", program_fd, group_fd, ATTACH_TYPE, 0))
        try:
            values = self.info(fd)
            original = LinkPin(*values)
            check(original.program_id == pin.program_id and original.cgroup_id == group[1])
            held = OriginalCgroupDeviceLink(self, fd, group_fd, group, pin, original)
            held.current()
            return held
        except BaseException:
            # Own newly returned FD only. Attempt remains Unknown in caller's
            # journal even if last-FD close removes the unreported attachment.
            os.close(fd)
            raise


class OriginalCgroupDeviceLink:
    """Same original object FD, not link-ID discovery or a positive provider."""

    def __init__(self, port, fd, group_fd, group, program, link):
        check(type(port) is BpfCgroupDeviceLink and type(program) is ProgramPin)
        check(type(link) is LinkPin and type(fd) is int and fd >= 0)
        self.port, self.fd, self.group_fd = port, fd, group_fd
        self.group, self.program, self.link = group, program, link
        self.pid, self.lock, self.closed = os.getpid(), RLock(), False
        self.attempted, self.result = False, None
        self.pin = self._policy()

    def _policy(self):
        return (
            self.port,
            self.fd,
            self.group_fd,
            self.group,
            self.program,
            self.link,
            self.pid,
            self.lock,
        )

    def _identity(self, *, detached=False):
        check(not self.closed and os.getpid() == self.pid and self.pin == self._policy())
        check(type(self.port) is BpfCgroupDeviceLink)
        check(self.port.kernel.group(self.group_fd) == self.group)
        expected_group = 0 if detached else self.link.cgroup_id
        check(
            self.port.info(self.fd)
            == (self.link.link_id, self.program.program_id, expected_group, ATTACH_TYPE)
        )

    def current(self):
        with self.lock:
            check(not self.attempted)
            self._identity()
            self.port.kernel.current(self.group_fd, self.program)
            self._identity()
            return self.link

    def detach(self, *, before_effect):
        """Native primitive only: caller must first retain durable intent.

        LINK_DETACH always names this original kernel object, including a race
        where another privileged actor removes it and installs an exclusive
        legacy program. Repeated query is NOT the atomic safety mechanism.
        A lost syscall/readback is Unknown, never retried or resolved by query.
        """
        check(callable(before_effect))
        with self.lock:
            if self.result is not None:
                self._identity(detached=True)
                return {**self.result, "native_invoked": False}
            check(not self.attempted)
            self.current()
            before_effect()
            self.current()
            self.attempted = True
            result, _ = self.port._call(LINK_DETACH, struct.pack("=I", self.fd))
            check(result == 0)
            self._identity(detached=True)
            self.result = dict(
                native_invoked=True,
                original_link_detach_syscall_observed=True,
                physical_release_verified=False,
                settlement_authorized=False,
            )
            return dict(self.result)

    def close(self):
        """Owner lifecycle only; last-FD close is an effect, NEVER a receipt."""
        with self.lock:
            check(os.getpid() == self.pid and self.pin == self._policy())
            if not self.closed:
                os.close(self.fd)
                self.closed = True
