"""Owned os_mem_copy diagnostic loader; no source/physical/accounting authority.

Reuse the original perf/BPF loader, link metadata and owned reverse cleanup.
Only a fixed socket-filter RUN atomically arms the private map: no live socket,
packet traffic, map reset, object discovery, pins, replace or arbitrary bytecode.
"""

import ctypes as c
import struct
from pathlib import Path
from typing import cast

from gpu_platform_agent import gsp_allocation_origin as origin
from gpu_platform_agent.gsp_free_copy_program import _CopyProgram
from gpu_platform_agent.gsp_raw_projection import project
from gpu_platform_agent.runtime_rm_cleanup_probe import _context, check
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _compiled_profile
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _UVMTrace

SYMBOL = b"os_mem_copy\0"


def preflight(*, boot_id, current):
    """Read-only exact compatibility BEFORE reserve, not verifier/FD authority."""
    from gpu_platform_agent.runtime_gsp_origin import PROFILE

    original, _, _ = _context(boot_id, current, driver=True)
    compiled = _compiled_profile(original)
    resolve_send(original)  # Private address discarded, never output.
    found = 0
    with Path("/sys/kernel/tracing/available_filter_functions").open() as stream:
        for index, line in enumerate(stream):
            check(index < 2_000_000 and len(line) < 4096)
            if line.split() == ["os_mem_copy", "[nvidia]"]:
                found += 1
    check(found == 1)
    original()
    return dict(
        profile=PROFILE,
        compiled_profile=compiled,
        readonly=True,
        capture_ready=False,
        ALL_readability_verified=False,
        original_source_authenticated=False,
        physical_authority=False,
        accounting_eligible=False,
        execution_enabled=False,
    )


def resolve_send(current):
    """Same loaded-module current guard, exact unique public symbols; no export."""
    check(current() is None)
    found: dict[str, list[int]] = {
        "GspMsgQueueSendCommand": [],
        "portMemCopy": [],
        "os_mem_copy": [],
    }
    with Path("/proc/kallsyms").open() as stream:
        for index, line in enumerate(stream):
            check(index < 2_000_000 and len(line) < 4096)
            fields = line.split()
            if len(fields) >= 3 and fields[2] in found:
                check(len(fields) == 4 and fields[1] in {"t", "T"} and fields[3] == "[nvidia]")
                check(len(fields[0]) == 16 and all(v in "0123456789abcdef" for v in fields[0]))
                value = int(fields[0], 16)
                check(2**32 <= value < 2**64 - 1000 and value % 4 == 0)
                found[fields[2]].append(value)
    check(all(len(v) == 1 for v in found.values()))
    check(len({v[0] for v in found.values()}) == len(found))
    check(current() is None)
    return found["GspMsgQueueSendCommand"][0]


def arm_instructions(state_fd, scope):
    """Fixed identity/zero-state guard + ONE CAS64(armed,0,1), no memory read."""
    check(type(state_fd) is int and 0 <= state_fd < 2**31 and type(scope) is origin.Scope)
    return _arm_initial_state(state_fd, origin.initial_state(scope))


def _arm_initial_state(state_fd, expected):
    """Internal fixed copy-map arm; no caller bytecode, reset or mutable seeds."""
    from gpu_platform_agent.gsp_free_copy_program import STATE_BYTES as FREE_STATE_BYTES

    check(type(state_fd) is int and 0 <= state_fd < 2**31)
    check(type(expected) is bytes and len(expected) in {origin.STATE_BYTES, FREE_STATE_BYTES})
    p = _CopyProgram()
    e, b = p.emit, p.branch
    e(0x62, dst=10, off=-4, imm=0)
    p.map(state_fd)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "rejected", dst=0, imm=0)
    e(0xBF, dst=7, src=0)
    for offset, (word,) in enumerate(struct.iter_unpack("<Q", expected)):
        e(0x79, dst=1, src=7, off=offset * 8)
        p.constant(2, word)
        b(0x5D, "rejected", dst=1, src=2)
    e(0xB7, imm=0)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=8, imm=0xF1)
    b(0x55, "rejected", dst=0, imm=0)
    e(0xB7, imm=1)
    e(0x95)
    p.label("rejected")
    e(0xB7, imm=0)
    e(0x95)
    # Avoid _CopyProgram.finish's observation-error store: rejected arm MUST
    # change zero bytes, never reset a pending phase or sticky error.
    for i, name, op, dst, src, imm in p.branches:
        p.code[i] = struct.pack("=BBhi", op, dst | src << 4, p.labels[name] - i - 1, imm)
    check(len(p.code) < 512)
    return b"".join(p.code)


class _OriginTrace(_UVMTrace):
    """Internal exact-scope trace, initially DISARMED even after both links live."""

    KERNEL_MODULE = "nvidia"
    STATE_BYTES = origin.STATE_BYTES

    def __init__(self, current, scope):
        check(type(scope) is origin.Scope)
        self.scope = scope
        self.initialized = self.arm_attempted = False
        self.close_result = None
        super().__init__(current, thread_bound=True)

    def __repr__(self):
        return "_OriginTrace(<private bounded diagnostic; no authority>)"

    def kinds(self):
        return ("return", "entry")

    def function(self, kind):
        check(kind in self.kinds())
        return SYMBOL

    def instructions(self, kind):
        return origin.instructions(cast(int, self.map_fd), self.scope, kind)

    def create_threads_map(self):
        return None  # One existing fixed state map, no second queue/worker map.

    def _extra_call(self, command, raw):
        self._owned()
        check(type(command) is int and command in {2, 10})
        data = c.create_string_buffer(raw, len(raw))
        result = self.libc.syscall(
            c.c_long(self.bpf_number), c.c_int(command), c.byref(data), c.c_uint(len(raw))
        )
        check(result == 0)
        return data.raw

    def extra_maps(self):
        check(not self.initialized and not self.events and not self.links)
        self.initialized = True  # Consumed BEFORE syscall, no reset/retry after uncertainty.
        key, value = c.c_uint32(0), c.create_string_buffer(self.initial_state())
        self._extra_call(
            2, struct.pack("=IIQQQ", self.map_fd, 0, c.addressof(key), c.addressof(value), 0)
        )
        self._fresh()
        code = self.arm_code()
        program, license = c.create_string_buffer(code), c.create_string_buffer(b"GPL\0")
        attr = struct.pack(
            "=IIQQIIQII16s",
            1,
            len(code) // 8,
            c.addressof(program),
            c.addressof(license),
            0,
            0,
            0,
            0,
            0,
            b"gp_gsp_arm",
        )
        self.arm_fd = self._keep(self._bpf(5, attr))

    def initial_state(self):
        return origin.initial_state(self.scope)

    def arm_code(self):
        return arm_instructions(self.map_fd, self.scope)

    def _map(self):
        self._owned()
        key, value = c.c_uint32(0), c.create_string_buffer(self.STATE_BYTES)
        self._bpf(1, struct.pack("=IIQQQ", self.map_fd, 0, c.addressof(key), c.addressof(value), 0))
        return value.raw

    def state(self):
        # Only the original generic loader uses this before arm; never a public
        # raw sampler or a way to bypass the signed consuming Read intent.
        check(not self.arm_attempted)
        self._fresh()
        raw = self._map()
        self._fresh()
        return raw

    def arm(self):
        self._fresh()
        check(self.started and self.initialized and not self.arm_attempted)
        check(self.coverage() == self.baseline_coverage)
        self.arm_attempted = True
        # RUN socket-filter once, repeat=1, flags=0, no live XDP/ctx/socket.
        packet = c.create_string_buffer(bytes(14))
        attr = struct.pack("=IIIIQQII", self.arm_fd, 0, 14, 0, c.addressof(packet), 0, 1, 0)
        result = self._extra_call(10, attr)
        check(struct.unpack_from("=I", result, 4)[0] == 1)
        self._fresh()

    def sample(self):
        self._fresh()
        check(self.arm_attempted)
        raw = self._map()
        # Do not discard copied raw merely because current scope changed after
        # the map read. Recorder checks current and durably records ScopeLost.
        rows = self._coverage_rows()
        return project(self.scope, raw), rows

    def final_links(self):
        # Local cleanup metadata does not require new sampling/admission rights.
        self._owned()
        return self._coverage_rows()

    def close(self):
        if self.closed:
            check(self.close_result is True)
            return
        self._owned()  # Foreign thread/fork must not poison the owner's cleanup receipt.
        try:
            super().close()
        except BaseException:
            self.close_result = False
            raise
        self.close_result = True
