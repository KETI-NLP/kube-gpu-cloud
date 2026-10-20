"""Committed task-tagged pages, not late native matches or GPU authority."""

from __future__ import annotations

from dataclasses import dataclass, field

from gpu_platform_evidence.runtime_gsp_diagnostic import (
    TASK_LINEAGE_LARGE_MODE,
    TASK_PAGE_MODE,
    frame_sizes,
)

from gpu_platform_agent import rm_page_guard_decode as guards
from gpu_platform_agent import rm_task_lineage_decode as lineage
from gpu_platform_agent.runtime_rm_cleanup_probe import check


@dataclass(frozen=True, repr=False)
class Inventory:
    lineage: lineage.LargeInventory = field(repr=False)
    guard_diagnostic: dict = field(repr=False)
    user_process_bound: bool = field(default=False, init=False)
    complete_GPU_inventory: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current):
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] == TASK_PAGE_MODE)
    frames = projection["frames"]
    check(type(frames) is tuple and all(type(f) is bytes for f in frames))
    check(tuple(map(len, frames)) == frame_sizes(TASK_PAGE_MODE))
    original = dict(projection, mode=TASK_LINEAGE_LARGE_MODE, frames=frames[:20])
    report = guards.diagnose_native(original, frames[20:], scope, current=current)
    result = lineage.decode(original, scope, current=current, _task_pages=True)
    check(type(result) is lineage.LargeInventory)
    return Inventory(result, report)
