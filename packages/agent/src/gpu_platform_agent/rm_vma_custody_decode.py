"""Same original Root/file/mmap/callback Raw, only AFTER original COMMIT.

No reconstruction of absent callbacks, clone parents or allocation identity.
"""

from __future__ import annotations

import os
import threading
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
    """New explicit Raw, durably COMMITted before this bounded pure decode.

    Fresh LIVE scope checks bracket ALL interpretation. Child decoders only
    compare namespace identity while this same-thread frame is active; they
    perform no effects, live IO, grants or publication. The local callback is
    NOT a current-permission provider and expires even on parse/postcheck loss.
    No journal state, signature result or authority is cached across calls.
    """
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] == VMA_JOINT_MODE)
    fs = projection["frames"]
    check(type(fs) is tuple and all(type(f) is bytes for f in fs))
    check(tuple(map(len, fs)) == frame_sizes(VMA_JOINT_MODE))
    check(current() == scope)
    owner = os.getpid(), threading.get_ident()
    active = True

    def namespace():
        check(active and owner == (os.getpid(), threading.get_ident()))
        return scope

    try:
        original = root.decode(
            dict(mode=ROOT_FREE_MODE, frames=fs[:-6], status=projection["status"]),
            scope,
            current=namespace,
        )
        files = original.original.original.files
        mmaps = mmap.tables(fs[-6], fs[-5], files, scope, current=namespace)
        observed = joint.tables(fs[-4], fs[-3], fs[-2], fs[-1], mmaps, scope, current=namespace)
        # Potentially revoked/expired permission or changed original holder
        # during CPU work denies the result BEFORE any caller can accept it.
        check(current() == scope)
        return JointInventory(original, mmaps, observed)
    finally:
        active = False
