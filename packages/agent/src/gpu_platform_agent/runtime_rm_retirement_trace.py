"""Bounded positive-free observation correction with retained generation history.

Same normal public hooks/current/FD owner as the preceding diagnostic. The
packed master word is metadata, not a physical allocation or fence authority.
All earlier generations stay in write-once identity rows with monotonic flags.
"""

import ctypes as c
import struct
from typing import cast

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_generation_trace import _OS, _RW, RMGenerationTrace
from gpu_platform_agent.runtime_rm_os_block_sizes import RMOSBlockSizeTrace
from gpu_platform_agent.runtime_rm_os_block_trace import RMOSBlockTrace
from gpu_platform_agent.runtime_rm_os_error_trace import RMOSErrorTrace
from gpu_platform_agent.runtime_target_driver_trace import LIMIT, instructions


class _RetirementOS(_OS):
    THREAD_VALUE_BYTES = 32
    FAILURE_VALUE_BYTES = 24
    MAP_SHAPES = ((2, 4, 8, 1, 0), (1, 8, 8, LIMIT, 0), (2, 4, 24, LIMIT + 1, 0), (1, 8, 32, 64, 0))
    extra_failure = RMOSErrorTrace.extra_failure
    _next_key = RMOSBlockSizeTrace._next_key

    def sample(self):
        return {**super().sample(), "profile": "runtime-target-rm-positive-free-generations/v1"}

    def instructions(self, kind):
        return instructions(
            self.map_fd,
            self.threads_fd,
            self.objects_fd,
            self.group_id,
            self.level,
            kind,
            rm=True,
            all_rm_blocks=True,
            rm_error_sites_fd=self.failure_fd,
            rm_retirement=cast(tuple[int, ...], self.link) + (self.map_fd,),
        )


class _RetirementRW(_RW):
    def extra_maps(self):
        self.objects_fd = self.link_pin[1]
        self.borrow_pins = (self.map_fd, self.threads_fd, self.objects_fd)

    def instructions(self, kind):
        return instructions(
            self.map_fd,
            self.threads_fd,
            self.objects_fd,
            self.group_id,
            self.level,
            kind,
            rm=True,
            rm_rwlock=True,
            rm_retirement=self.link_pin + (self.os_owner.map_fd,),
        )

    def sample(self):
        return {**RMOSBlockTrace.sample(self), "profile": "runtime-target-rm-positive-RW-free/v1"}


class RMRetirementTrace(RMGenerationTrace):
    OS_TYPE, RW_TYPE = _RetirementOS, _RetirementRW

    def _read(self, fd, key, size):
        check(fd in cast(tuple[int, ...], self.os_blocks.link_pin))
        value = c.create_string_buffer(size)
        self.os_blocks._fresh()
        self.os_blocks._bpf(
            1, struct.pack("=IIQQQ", fd, 0, c.addressof(key), c.addressof(value), 0)
        )
        self.os_blocks._fresh()
        return struct.unpack("=" + "Q" * (size // 8), value.raw)

    def history(self):
        from gpu_platform_agent.runtime_rm_retained_history import verify

        check(self.locks is not None)
        return verify(
            self.sample,
            cast(_RetirementRW, self.locks).sample,
            self._read,
            cast(_RetirementOS, self.os_blocks)._next_key,
            self.os_blocks.link_pin,
        )

    def state(self):
        from gpu_platform_agent.runtime_rm_retained_history import snapshot

        before = self.sample()
        history = self.history()
        check(before == self.sample())
        return snapshot(before, history)

    def failures(self):
        check(self.locks is not None)
        result = self.os_blocks.failures()
        rw = cast(_RetirementRW, self.locks).sample()
        history = None
        if result["errors_accounted"] == rw["errors"] == 0:
            history = self.history()  # incomplete/changed metadata must reject, not qualify
        check(
            result["original_OS"] == self.sample()
            and rw == cast(_RetirementRW, self.locks).sample()
        )
        return {
            **result,
            "profile": "runtime-rm-positive-free-generation-correction/v1",
            "RW_original_counters": rw,
            "generation_history": history,
            "generation_history_verified": history is not None,
            "whole_GPU_or_fence_or_accounting_or_execution_authority": False,
        }
