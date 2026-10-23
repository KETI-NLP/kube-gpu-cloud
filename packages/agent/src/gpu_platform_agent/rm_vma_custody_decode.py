"""Same original Root/file/mmap/callback Raw, only AFTER original COMMIT.

No reconstruction of absent callbacks, clone parents or allocation identity.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from gpu_platform_evidence.runtime_gsp_diagnostic import (
    ROOT_FREE_MODE,
    VMA_CUSTODY_MODE,
    VMA_JOINT_MODE,
    frame_sizes,
)

from gpu_platform_agent import rm_root_free_decode as root
from gpu_platform_agent import rm_vma_callback_decode as callbacks
from gpu_platform_agent import rm_vma_joint_decode as joint
from gpu_platform_agent import rm_vma_mmap_decode as mmap
from gpu_platform_agent.runtime_rm_cleanup_probe import check


@dataclass(frozen=True, repr=False)
class Inventory:
    original: root.Inventory = field(repr=False)
    mmaps: mmap.Inventory = field(repr=False)
    callbacks: callbacks.Inventory = field(repr=False)
    complete_FD_VMA_history: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current):
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] == VMA_CUSTODY_MODE)
    fs = projection["frames"]
    check(type(fs) is tuple and all(type(f) is bytes for f in fs))
    check(tuple(map(len, fs)) == frame_sizes(VMA_CUSTODY_MODE))
    original = root.decode(
        dict(mode=ROOT_FREE_MODE, frames=fs[:-4], status=projection["status"]),
        scope,
        current=current,
    )
    files = original.original.original.files
    mmaps = mmap.tables(fs[-4], fs[-3], files, scope, current=current)
    observed = callbacks.tables(fs[-2], fs[-1], mmaps, scope, current=current)
    check(current() == scope)
    return Inventory(original, mmaps, observed)


@dataclass(frozen=True, repr=False, eq=False)
class JointInventory:
    original: root.Inventory = field(repr=False)
    mmaps: mmap.Inventory = field(repr=False)
    joint: joint.Inventory = field(repr=False)
    complete_FD_VMA_history: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode_joint(projection, scope, *, current):
    """New explicit original Raw only; caller must first durably COMMIT it."""
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] == VMA_JOINT_MODE)
    fs = projection["frames"]
    check(type(fs) is tuple and all(type(f) is bytes for f in fs))
    check(tuple(map(len, fs)) == frame_sizes(VMA_JOINT_MODE))
    original = root.decode(
        dict(mode=ROOT_FREE_MODE, frames=fs[:-6], status=projection["status"]),
        scope,
        current=current,
    )
    files = original.original.original.files
    mmaps = mmap.tables(fs[-6], fs[-5], files, scope, current=current)
    observed = joint.tables(fs[-4], fs[-3], fs[-2], fs[-1], mmaps, scope, current=current)
    check(current() == scope)
    return JointInventory(original, mmaps, observed)
