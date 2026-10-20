"""Observed original wake initiators, not complete process/delegation authority."""

import struct
from dataclasses import dataclass, field

from gpu_platform_evidence.runtime_gsp_diagnostic import TASK_LINEAGE_LARGE_MODE as LARGE_MODE
from gpu_platform_evidence.runtime_gsp_diagnostic import TASK_LINEAGE_MODE as MODE

from gpu_platform_agent import rm_task_file_decode as combined
from gpu_platform_agent.runtime_rm_cleanup_probe import check

FRAME_SIZES = (*combined.FRAME_SIZES[:19], combined.FRAME_SIZES[19] + 2048)


@dataclass(frozen=True, repr=False)
class Inventory:
    original: combined.Inventory = field(repr=False)
    initiators: tuple[int, ...]
    process_birth_verified: bool = field(default=False, init=False)
    complete_FD_VMA_history: bool = field(default=False, init=False)
    delegation_closed: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)

    @property
    def tasks(self):
        return self.original.tasks

    @property
    def files(self):
        return self.original.files

    @property
    def births(self):
        return self.original.births

    @property
    def imports(self):
        return self.original.imports


@dataclass(frozen=True, repr=False)
class LargeInventory(Inventory):
    """Distinct fixed-layout provenance; cannot consume an old 256-call cut."""


def decode(projection, scope, *, current, _task_pages=False):
    from gpu_platform_agent.rm_typed_capacity import frames as layouts

    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(type(projection["mode"]) is str and projection["mode"] in {MODE, LARGE_MODE})
    capacity = 1024 if projection["mode"] == LARGE_MODE else 256
    sizes = layouts("lineage", capacity)
    frames = projection["frames"]
    check(type(frames) is tuple and len(frames) == len(FRAME_SIZES))
    check(all(type(f) is bytes and len(f) == s for f, s in zip(frames, sizes, strict=True)))
    raw = frames[19]
    rows = tuple(struct.iter_unpack("<3Q", raw[128:6272]))
    # Pure derived legacy projection only. The original signed Raw is never
    # changed, re-signed, or replaced by these compatibility decoder inputs.
    original = combined.decode(
        dict(
            mode=combined.MODE,
            frames=(
                *frames[:19],
                raw[:128] + b"".join(struct.pack("<2Q", *r[:2]) for r in rows) + raw[6272:],
            ),
            status=projection["status"],
        ),
        scope,
        current=current,
        _capacity=capacity,
        _task_pages=_task_pages,
    )
    count = len(original.tasks.tasks)
    check(all(parent == 0 for _, _, parent in rows[count:]))
    parents = tuple(r[2] for r in rows[:count])
    for ordinal, parent in enumerate(parents, 1):
        check(0 <= parent < ordinal)
        if parent:
            check(
                original.tasks.tasks[parent - 1].start_boottime_ns
                <= original.tasks.tasks[ordinal - 1].start_boottime_ns
            )
    fresh = current()
    check(type(fresh) is type(scope) and fresh == scope)
    return (Inventory if capacity == 256 else LargeInventory)(original, parents)
