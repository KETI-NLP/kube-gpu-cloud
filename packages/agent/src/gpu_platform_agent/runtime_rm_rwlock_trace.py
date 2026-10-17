"""Typed public RM lock lifecycle paired privately with OS observation.

Exact void* os_alloc_rwlock output -> SAME os_free_rwlock entry/return.
Historical phase3 is retained solely in this bounded transient diagnostic map;
address reuse, ambiguous repeats or restart reject rather than adopt it.
Never a release/fence/all-GPU fact, accountant, durable source or production gate.
"""

import ctypes as c
import struct
from collections import Counter
from contextlib import ExitStack

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_os_block_callers import RMOSBlockCallerTrace
from gpu_platform_agent.runtime_rm_os_block_sizes import RMOSBlockSizeTrace
from gpu_platform_agent.runtime_rm_os_block_trace import RMOSBlockTrace
from gpu_platform_agent.runtime_target_driver_trace import LIMIT, instructions


def _phases(trace):
    """Private owned-map keys: never serialize/return them in an external report."""
    rows: dict[int, int]
    rows, previous = {}, None
    while True:
        key = trace._next_key(previous)
        if key is None:
            break
        check(key not in rows and len(rows) < LIMIT)
        pointer, value = c.c_uint64(key), c.create_string_buffer(trace.OBJECT_VALUE_BYTES)
        trace._fresh()
        trace._bpf(
            1,
            struct.pack("=IIQQQ", trace.objects_fd, 0, c.addressof(pointer), c.addressof(value), 0),
        )
        trace._fresh()
        rows[key] = struct.unpack_from("=Q", value.raw)[0]
        previous = key
    return rows


class RMRWLockTrace(RMOSBlockTrace):
    OBJECT_VALUE_BYTES = 8
    _next_key = RMOSBlockSizeTrace._next_key

    def __init__(self, current, group_id, level, *, thread_bound=False):
        super().__init__(current, group_id, level, thread_bound=thread_bound)
        self.CREATE_FUNCTION, self.DESTROY_FUNCTION = b"os_alloc_rwlock\0", b"os_free_rwlock\0"
        self.scope_pin = self._scope()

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
        )

    def _snapshot(self):
        before = super().sample()
        check(before["errors"] == 0 and before["created_entries"] == before["created_returns"])
        phases = _phases(self)
        after = super().sample()
        check(before == after)
        counts = Counter(phases.values())
        check(set(counts) <= {1, 2, 3} and len(phases) == before["captured_blocks"])
        check(counts[3] == before["destroy_returns"])
        check(counts[2] == before["destroy_entries"] - before["destroy_returns"])
        result = {
            **before,
            "profile": "runtime-target-rm-rwlock-lifecycle/v1",
            "positive_typed_free_returns": counts[3],
            "retained_history_is_return_or_execution_authority": False,
        }
        return result, phases

    def sample(self):
        return self._snapshot()[0]


class RMOSRWLockComparison:
    """Operator-only same original map comparison; NEVER rewrite the OS counts."""

    def __init__(self, current, group_id, level):
        self.os_blocks = RMOSBlockCallerTrace(current, group_id, level)
        self.locks = RMRWLockTrace(current, group_id, level)
        self.stack, self.started = ExitStack(), False

    @property
    def closed(self):
        return self.os_blocks.closed and self.locks.closed

    def __enter__(self):
        check(not self.started)
        self.started = True
        try:
            self.stack.enter_context(self.os_blocks)
            self.stack.enter_context(self.locks)
        except BaseException:
            self.stack.close()
            raise
        return self

    def __exit__(self, *exc):
        return self.stack.__exit__(*exc)

    def coverage(self):
        return self.os_blocks.coverage()  # Original operator protocol expects these4.

    def sample(self):
        original = self.os_blocks.sample()
        locks, phases = self.locks._snapshot()
        os_phases = _phases(self.os_blocks)
        check(self.os_blocks.sample() == original and self.locks.sample() == locks)
        check(set(os_phases.values()) <= {1, 2})
        check(len(os_phases) == original["pending_blocks"])
        completed = {key for key, phase in phases.items() if phase == 3}
        matched = set(os_phases) & completed
        coverage = self.locks.coverage()  # Same owned public wrappers, identity/missed checked.
        check(
            len(coverage) == 4
            and all(r["kernel_probe_missed"] == r["BPF_recursion_missed"] == 0 for r in coverage)
        )
        return {
            **original,
            "profile": "own-rm-os-rwlock-comparison/v1",
            "RW_locks": locks,
            "RW_coverage": coverage,
            "OS_pending_with_same_positive_typed_free": len(matched),
            "OS_pending_without_same_positive_typed_free": len(os_phases) - len(matched),
            "comparison_is_whole_GPU_return_or_settlement_authority": False,
        }
