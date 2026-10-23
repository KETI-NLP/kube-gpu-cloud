"""Explicit39-frame candidate after SAME original COMMIT, never authority.

One original Root parse, original graph/task/private files, prospective context
and mmap references, then existing joint VMA graph. Live checks bracket pure
work; namespace callback is frame/thread-bound and cannot become a permission
provider. No mode registry, source creation or central accounting is added here.
"""

from __future__ import annotations

import os
import threading
from dataclasses import dataclass, field

from gpu_platform_evidence.runtime_gsp_diagnostic import (
    ROOT_FREE_MODE,
    VMA_CONTEXT_MODE,
    frame_sizes,
)

from gpu_platform_agent import rm_mapping_context_decode as context
from gpu_platform_agent import rm_root_free_decode as root
from gpu_platform_agent import rm_vma_joint_decode as joint
from gpu_platform_agent.runtime_rm_cleanup_probe import check

MODE = VMA_CONTEXT_MODE
FRAME_SIZES = frame_sizes(VMA_CONTEXT_MODE)


@dataclass(frozen=True, repr=False, eq=False)
class Inventory:
    original: root.Inventory = field(repr=False)
    mapping: context.MappingInventory = field(repr=False)
    joint: joint.Inventory = field(repr=False)
    complete_FD_VMA_lifetime: bool = field(default=False, init=False)
    complete_backing_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)

    @property
    def mmaps(self):
        return self.mapping.original_mmaps


def decode(projection, scope, *, current):
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] == MODE)
    frames = projection["frames"]
    check(type(frames) is tuple and all(type(f) is bytes for f in frames))
    check(tuple(map(len, frames)) == FRAME_SIZES)
    check(current() == scope)
    owner = os.getpid(), threading.get_ident()
    active = True

    def namespace():
        check(active and owner == (os.getpid(), threading.get_ident()))
        return scope

    try:
        original = root.decode(
            dict(mode=ROOT_FREE_MODE, frames=frames[:-8], status=projection["status"]),
            scope,
            current=namespace,
        )
        lineage = original.original.original.original.original.original.lineage.original
        observed = context.tables(
            frames[-2],
            frames[-1],
            lineage.files.buffers.graph,
            lineage.tasks,
            original.original.original.files,
            scope,
            current=namespace,
        )
        mapped = context.mmap_tables(frames[-8], frames[-7], observed, scope, current=namespace)
        events = joint.tables(
            frames[-6],
            frames[-5],
            frames[-4],
            frames[-3],
            mapped.original_mmaps,
            scope,
            current=namespace,
        )
        check(current() == scope)
        return Inventory(original, mapped, events)
    finally:
        active = False
