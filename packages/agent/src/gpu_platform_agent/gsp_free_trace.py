"""Owned bounded Free-copy loader; NOT a qualified source or physical witness.

Reuse original os_mem_copy FD/link/arm/cleanup and raw projection. Seeds remain
untrusted diagnostic labels: no discovery, generation/queue authentication,
source registration, S1 reconstruction, ACK, claim, release or accounting.
This port does NOT enable original execution or bypass the mandatory inventory.
"""

from typing import cast

from gpu_platform_agent import gsp_free_copy_program as free
from gpu_platform_agent.gsp_origin_trace import _arm_initial_state, _OriginTrace
from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_uvm_lifecycle_probe import _UVMTrace


class _FreeTrace(_OriginTrace):
    """Same private FD owner; two global copy hooks, one400byte map, one arm.

    Request/response96byte each. Source/return matching, exact target+RPC
    sequence, bounded nested workers and sticky errors are the existing emitted
    Free program's policy. Pointer-shaped state never leaves raw projection.
    A failed owner cannot recover/adopt/rearm FDs even with identical labels.
    """

    STATE_BYTES = free.STATE_BYTES

    def __init__(self, current, seed):
        check(type(seed) is free.Seed and callable(current))
        self.scope = seed
        self.initialized = self.arm_attempted = False
        self.close_result = None
        _UVMTrace.__init__(self, current, thread_bound=True)

    def __repr__(self):
        return "_FreeTrace(<bounded copied-Free diagnostic; no source/physical authority>)"

    def instructions(self, kind):
        return free.instructions(cast(int, self.map_fd), self.scope, kind)

    def initial_state(self):
        return free.initial_state(self.scope)

    def arm_code(self):
        return _arm_initial_state(self.map_fd, self.initial_state())
