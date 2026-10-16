"""Prospective overapproximation of target RM OS allocations, NOT authority.

Track every successful os_alloc_mem output in the original cgroup subtree,
including non-root blocks, until that SAME block's os_free_mem return on any
thread. No resource type, private layout, shared-ref count or GPU-memory meaning
is inferred from its address/size. Allocations from other entry points, pools,
preexisting shared resources, DMA and firmware work remain outside this scope.
Neither balanced counters nor root exit prove whole GPU physical return.
The official S1/actor/physical issuer and ALL gates are deliberately unchanged.
"""

import ctypes
import struct

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_target_driver_trace import LIMIT, TargetTrace, instructions


class RMOSBlockTrace(TargetTrace):
    def __init__(self, current, group_id, level, *, thread_bound=False):
        super().__init__(current, group_id, level, rm=True, thread_bound=thread_bound)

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
        )

    def sample(self):
        self._fresh()
        key, value = ctypes.c_uint32(0), ctypes.create_string_buffer(64)
        self._bpf(
            1,
            struct.pack(
                "=IIQQQ", self.map_fd, 0, ctypes.addressof(key), ctypes.addressof(value), 0
            ),
        )
        raw = struct.unpack("=QQQQQQQQ", value.raw)
        check(raw[0] == 0 and raw[1] <= LIMIT and raw[5] <= raw[4] <= raw[1] <= raw[3] <= raw[2])
        self._fresh()
        return dict(
            profile="runtime-target-rm-os-blocks/v1",
            captured_blocks=raw[1],
            created_entries=raw[2],
            created_returns=raw[3],
            destroy_entries=raw[4],
            destroy_returns=raw[5],
            errors=raw[6],
            pending_blocks=raw[1] - raw[5],
            physical_release_verified=False,
            accounting_or_execution_authority=False,
        )
