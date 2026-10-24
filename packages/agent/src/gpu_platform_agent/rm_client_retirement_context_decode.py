"""Explicit local42 candidate: retain original VMA/context AND client attempts.

Not an accepted S1 mode or a physical backend. Parse Root once, never replace
the original graph with an independently decoded/cached 31-frame prefix.
"""

from __future__ import annotations

import os
import threading
from dataclasses import dataclass, field

from gpu_platform_agent import rm_client_retirement_decode as retirement
from gpu_platform_agent import rm_mapping_context_custody_decode as context
from gpu_platform_agent.runtime_rm_cleanup_probe import check

MODE = "rm-native-client-retirement-context-candidate-1024"
FRAME_SIZES = (*context.FRAME_SIZES, *retirement.FRAME_SIZES[-3:])


@dataclass(frozen=True, repr=False, eq=False)
class Inventory:
    original: context.Inventory = field(repr=False)
    retirement: retirement.Inventory = field(repr=False)
    product_S1_profile_integrated: bool = field(default=False, init=False)
    original_source_authenticated: bool = field(default=False, init=False)
    complete_backing_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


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
        original = context.decode(
            dict(mode=context.MODE, frames=frames[:39], status=projection["status"]),
            scope,
            current=namespace,
        )
        observed = retirement._tables(original.original, frames[-3:], scope, current=namespace)
        check(current() == scope)
        return Inventory(original, observed)
    finally:
        active = False
