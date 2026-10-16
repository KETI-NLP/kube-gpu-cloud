"""Bounded positive-free observation correction with retained generation history.

Same normal public hooks/current/FD owner as the preceding diagnostic. The
packed master word is metadata, not a physical allocation or fence authority.
All earlier generations stay in write-once identity rows with monotonic flags.
"""

import ctypes as c
import struct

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
            rm_retirement=self.link + (self.map_fd,),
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
        check(fd in self.os_blocks.link_pin)
        value = c.create_string_buffer(size)
        self.os_blocks._fresh()
        self.os_blocks._bpf(
            1, struct.pack("=IIQQQ", fd, 0, c.addressof(key), c.addressof(value), 0)
        )
        self.os_blocks._fresh()
        return struct.unpack("=" + "Q" * (size // 8), value.raw)

    def history(self):
        check(self.locks is not None)
        before, rw = self.sample(), self.locks.sample()
        check(before["errors"] == rw["errors"] == 0)
        check(before["created_entries"] == before["created_returns"])
        check(rw["created_entries"] == rw["created_returns"])
        counter, master, history_fd, _ = self.os_blocks.link_pin
        count = self._read(counter, c.c_uint32(0), 8)[0]
        check(count <= LIMIT and count == before["captured_blocks"])
        latest, stages, typed = {}, [], []
        for token in range(1, count + 1):
            pointer, initial, flags = self._read(history_fd, c.c_uint32(token), 24)
            check(pointer != 0 and initial >> 4 == token and initial & 15 in {1, 9})
            check(flags in ({3, 11, 27} if initial & 8 == 0 else {7, 15, 31}))
            if pointer in latest:
                check(latest[pointer][1] in {27, 31})  # no older generation left active
            latest[pointer] = initial, flags
            stages.append(flags)
            if initial & 8:
                typed.append(flags)
        check(sum(bool(f & 8) for f in stages) == before["destroy_entries"])
        check(sum(bool(f & 16) for f in stages) == before["destroy_returns"])
        check(len(typed) == rw["captured_blocks"] == rw["created_returns"])
        check(sum(bool(f & 8) for f in typed) == rw["destroy_entries"])
        check(sum(bool(f & 16) for f in typed) == rw["destroy_returns"])
        found, previous = set(), None
        while True:
            pointer = self.os_blocks._next_key(previous)
            if pointer is None:
                break
            check(pointer in latest and pointer not in found and len(found) < LIMIT)
            initial, flags = latest[pointer]
            phase = 3 if flags & 16 else 2 if flags & 8 else 1
            check(self._read(master, c.c_uint64(pointer), 8)[0] == initial + phase - 1)
            found.add(pointer)
            previous = pointer
        check(found == set(latest))
        check(count == self._read(counter, c.c_uint32(0), 8)[0])
        check(before == self.sample() and rw == self.locks.sample())
        return dict(
            profile="runtime-rm-positive-free-generation-history/v1",
            generations=count,
            retained_address_rows=len(latest),
            retained_prior_generations=count - len(latest),
            positive_ordinary_free_returns=sum(f == 27 for f in stages),
            positive_RW_free_returns=sum(f == 31 for f in stages),
            pending_generations=sum(not f & 16 for f in stages),
            RW_original_counters=rw,
            metadata_history_verified=True,
            whole_GPU_or_fence_or_accounting_or_execution_authority=False,
        )

    def failures(self):
        check(self.locks is not None)
        result = self.os_blocks.failures()
        rw = self.locks.sample()
        history = None
        if result["errors_accounted"] == rw["errors"] == 0:
            history = self.history()  # incomplete/changed metadata must reject, not qualify
        check(result["original_OS"] == self.sample() and rw == self.locks.sample())
        return {
            **result,
            "profile": "runtime-rm-positive-free-generation-correction/v1",
            "RW_original_counters": rw,
            "generation_history": history,
            "generation_history_verified": history is not None,
            "whole_GPU_or_fence_or_accounting_or_execution_authority": False,
        }
