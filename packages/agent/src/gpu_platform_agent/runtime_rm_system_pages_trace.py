"""Same opaque allocation's OS system-page free, NOT whole GPU return.

NVIDIA580 nv-vm.c: NV_STATUS nv_alloc_system_pages(nv_state_t *, nv_alloc_t *)
and void nv_free_system_pages(nv_alloc_t *). Observe public argument identity,
successful creation and positive free return. NEVER read nv_alloc_t fields.
Unlike nv_free_pages' NV_OK (which may defer release), this boundary performs
the system-page free loop. Contiguous/imported/preexisting/DMA/firmware work
and a complete target resource graph remain outside this component's scope.
"""

from collections import Counter

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_os_block_sizes import RMOSBlockSizeTrace
from gpu_platform_agent.runtime_rm_os_block_trace import RMOSBlockTrace
from gpu_platform_agent.runtime_rm_rwlock_trace import _phases
from gpu_platform_agent.runtime_target_driver_trace import instructions


class RMSystemPagesTrace(RMOSBlockTrace):
    OBJECT_VALUE_BYTES = 8
    _next_key = RMOSBlockSizeTrace._next_key

    def __init__(self, current, group_id, level):
        super().__init__(current, group_id, level)
        self.CREATE_FUNCTION = b"nv_alloc_system_pages\0"
        self.DESTROY_FUNCTION = b"nv_free_system_pages\0"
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
            rm_system_pages=True,
        )

    def sample(self):
        before = super().sample()
        check(before["errors"] == 0 and before["created_entries"] == before["created_returns"])
        phases = _phases(self)
        after = super().sample()
        check(before == after)
        counts = Counter(phases.values())
        check(set(counts) <= {1, 2, 3} and len(phases) == before["captured_blocks"])
        check(counts[3] == before["destroy_returns"])
        check(counts[2] == before["destroy_entries"] - before["destroy_returns"])
        return {
            **before,
            "profile": "runtime-target-rm-system-pages-lifecycle/v1",
            "positive_system_page_free_returns": counts[3],
            "page_count_or_bytes_verified": False,
            "DMA_or_whole_GPU_return_verified": False,
        }


class RMContiguousPagesTrace(RMSystemPagesTrace):
    """Same public opaque ABI, distinct closed functions/profile, no DMA claim."""

    def __init__(self, current, group_id, level):
        super().__init__(current, group_id, level)
        self.CREATE_FUNCTION = b"nv_alloc_contig_pages\0"
        self.DESTROY_FUNCTION = b"nv_free_contig_pages\0"
        self.scope_pin = self._scope()

    def sample(self):
        result = super().sample()
        result["profile"] = "runtime-target-rm-contiguous-pages-lifecycle/v1"
        result["positive_contiguous_page_free_returns"] = result.pop(
            "positive_system_page_free_returns"
        )
        return result
