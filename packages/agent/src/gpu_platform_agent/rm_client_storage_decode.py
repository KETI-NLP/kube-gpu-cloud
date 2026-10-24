"""Explicit41 diagnostic, one original Root parse; storage is NOT retirement.

Export only bounded public ordinals/intervals. Missing phases remain unresolved;
no pointer/handle/PID joins, cached Roots, reconstructed history or wire fallback.
"""

from __future__ import annotations

import os
import struct
import threading
from dataclasses import dataclass, field

from gpu_platform_agent import rm_client_storage_program as program
from gpu_platform_agent import rm_mapping_context_custody_decode as context
from gpu_platform_agent import rm_root_free_decode as roots
from gpu_platform_agent.runtime_rm_cleanup_probe import check

MODE = "rm-native-client-storage-context-candidate-1024"
FRAME_SIZES = (*context.FRAME_SIZES, 64, program.LIMIT * program.ROW_BYTES)


@dataclass(frozen=True, repr=False, eq=False)
class Storage:
    ordinal: int
    original_Root: roots.RootObservation = field(repr=False)
    born: int
    free_entered: int | None
    free_returned: int | None
    freed_on_other_worker: bool
    predecessor: Storage | None = field(repr=False)
    unresolved: tuple[str, ...]
    native_references_retired: bool = field(default=False, init=False)
    firmware_completion_verified: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False, eq=False)
class Inventory:
    original: context.Inventory = field(repr=False)
    storage: tuple[Storage, ...] = field(repr=False)
    unobserved_roots: tuple[roots.RootObservation, ...] = field(repr=False)
    product_S1_profile_integrated: bool = field(default=False, init=False)
    original_source_authenticated: bool = field(default=False, init=False)
    complete_backing_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def _tables(original, head, raw, scope):
    check(type(original) is context.Inventory)
    check(type(head) is type(raw) is bytes)
    check((len(head), len(raw)) == FRAME_SIZES[-2:])
    check(head[:32] == head[32:])
    born_count, entry_count, return_count, clock = struct.unpack_from("<4Q", head)
    check(0 <= return_count <= entry_count <= born_count <= program.LIMIT)
    check(
        clock <= program.LIMIT * 3
        and raw[born_count * program.ROW_BYTES :]
        == bytes((program.LIMIT - born_count) * program.ROW_BYTES)
    )
    root_map = {r.invocation: r for r in original.original.roots}
    check(len(root_map) == len(original.original.roots))
    values: list[Storage] = []
    events: list[int] = []
    entries = returns = 0
    successors: set[int] = set()
    selected: set[int] = set()
    for index in range(born_count):
        phase, native, birth, entry, returned, other, previous, reserved = struct.unpack_from(
            "<8I", raw, index * program.ROW_BYTES
        )
        check(phase in {1, 3, 7} and other in {0, 1} and reserved == 0)
        check(0 < birth <= clock and 0 <= previous <= index)
        check((scope.capture_epoch, native) in root_map and native not in selected)
        selected.add(native)
        root = root_map[(scope.capture_epoch, native)]
        # Native ordinal is NOT birth ordinal: intervening original calls are legal.
        check(birth < entry <= clock if phase in {3, 7} else entry == 0)
        check(entry < returned <= clock if phase == 7 else returned == 0)
        check(phase != 1 or other == 0)
        predecessor = values[previous - 1] if previous else None
        if predecessor is not None:
            check(previous not in successors and predecessor.free_returned is not None)
            check(predecessor.free_returned < birth)
            successors.add(previous)
        entries += int(phase in {3, 7})
        returns += int(phase == 7)
        events.extend(v for v in (birth, entry, returned) if v)
        issues = [
            "original-source-and-producer-custody-unqualified",
            "RM-reference-tree-and-target-firmware-completion-unresolved",
            "independent-backing-end-and-fence-unresolved",
        ]
        if phase == 1:
            issues.append("storage-free-entry-unobserved")
        if phase != 7:
            issues.append("storage-free-return-unobserved")
        values.append(
            Storage(
                index + 1,
                root,
                birth,
                entry or None,
                returned or None,
                bool(other),
                predecessor,
                tuple(issues),
            )
        )
    check(entries == entry_count and returns == return_count)
    check(len(events) == len(set(events)) == clock and set(events) == set(range(1, clock + 1)))
    missing = tuple(r for r in original.original.roots if r.invocation[1] not in selected)
    return tuple(values), missing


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
        storage, missing = _tables(original, frames[-2], frames[-1], scope)
        check(current() == scope)
        return Inventory(original, storage, missing)
    finally:
        active = False
