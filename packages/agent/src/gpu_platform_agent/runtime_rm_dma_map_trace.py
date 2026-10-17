"""Original public DMA map/unmap ABI and backing link; NEVER whole return.

NVIDIA580 nv-dma.c: map_alloc's sixth void** input/output replaces the opaque
backing allocation with a DMA mapping on success. unmap_alloc's fourth void**
input identifies that SAME mapping. Both NV_STATUS returns must succeed.
Imported SGTs may remain mapped by the EXPORTER; a local unmap success cannot
prove exporter/peer/MMIO/whole DMA completion. No private structure reads.
"""

import ctypes as c
import struct
from collections import Counter

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_os_block_sizes import RMOSBlockSizeTrace
from gpu_platform_agent.runtime_rm_os_block_trace import RMOSBlockTrace
from gpu_platform_agent.runtime_rm_rwlock_trace import _phases
from gpu_platform_agent.runtime_target_driver_trace import LIMIT, instructions


def _rows(trace):
    rows: dict[int, tuple[int, ...]]
    rows, previous = {}, None
    while True:
        key = trace._next_key(previous)
        if key is None:
            return rows
        check(key not in rows and len(rows) < LIMIT)
        pointer, value = c.c_uint64(key), c.create_string_buffer(32)
        trace._fresh()
        trace._bpf(
            1,
            struct.pack("=IIQQQ", trace.objects_fd, 0, c.addressof(pointer), c.addressof(value), 0),
        )
        trace._fresh()
        rows[key] = struct.unpack("=4Q", value.raw)
        previous = key


class RMDMAMapTrace(RMOSBlockTrace):
    THREAD_VALUE_BYTES = 48
    OBJECT_VALUE_BYTES = 32
    _next_key = RMOSBlockSizeTrace._next_key
    extra_maps = RMOSBlockSizeTrace.extra_maps

    def __init__(self, current, group_id, level):
        super().__init__(current, group_id, level)
        self.CREATE_FUNCTION = b"nv_dma_map_alloc\0"
        self.DESTROY_FUNCTION = b"nv_dma_unmap_alloc\0"
        self.scope_pin = self._scope()

    def _scope(self):
        return (*super()._scope(), self.OBJECT_VALUE_BYTES)

    def instructions(self, kind):
        return instructions(
            self.map_fd,
            self.threads_fd,
            self.objects_fd,
            self.group_id,
            self.level,
            kind,
            rm=True,
            rm_dma=True,
        )

    def sample(self):
        before = super().sample()
        check(before["errors"] == 0 and before["created_entries"] == before["created_returns"])
        rows = _rows(self)
        check(before == super().sample() and len(rows) == before["captured_blocks"])
        phases = Counter(row[0] for row in rows.values())
        check(set(phases) <= {1, 2, 3})
        check(all(row[1] > 0 and row[2] > 0 for row in rows.values()))
        check(
            phases[3] == before["destroy_returns"]
            and phases[2] == before["destroy_entries"] - before["destroy_returns"]
        )
        return {
            **before,
            "profile": "runtime-target-rm-DMA-map-lifecycle/v1",
            "positive_local_unmap_returns": phases[3],
            "null_backing_inputs": sum(row[3] == 0 for row in rows.values()),
            "imported_exporter_or_peer_unmap_verified": False,
            "whole_DMA_return_verified": False,
        }


def linked_sample(pages, dma):
    """Exact private backing key link, not equal counts or discovered resources."""
    from gpu_platform_agent.runtime_rm_system_pages_trace import (
        RMContiguousPagesTrace,
        RMSystemPagesTrace,
    )

    check(
        type(pages) in {RMSystemPagesTrace, RMContiguousPagesTrace} and type(dma) is RMDMAMapTrace
    )
    check(pages.owner == dma.owner and pages.group_id == dma.group_id and pages.level == dma.level)
    check(pages.current is dma.current and pages.cpus == dma.cpus)
    before_pages, before_dma = pages.sample(), dma.sample()
    page_phases, dma_rows = _phases(pages), _rows(dma)
    check(before_pages == pages.sample() and before_dma == dma.sample())
    check(
        len(page_phases) == before_pages["captured_blocks"]
        and len(dma_rows) == before_dma["captured_blocks"]
    )
    linked = [row for row in dma_rows.values() if row[3] in page_phases]
    return dict(
        profile="runtime-target-rm-page-DMA-link/v1",
        page_objects=len(page_phases),
        DMA_mapping_objects=len(dma_rows),
        exact_backing_links=len(linked),
        unlinked_or_preexisting_inputs=len(dma_rows) - len(linked),
        positive_unmapped_backings_with_positive_page_free=sum(
            row[0] == 3 and page_phases[row[3]] == 3 for row in linked
        ),
        whole_return_or_accounting_or_execution_authority=False,
    )
