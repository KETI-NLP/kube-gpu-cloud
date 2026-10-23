"""Original safe callback rows; open parent/backing is NEVER inferred.

Local table parser only. The capture must supply same-seal original mmap/file
objects; this function alone does not authenticate a committed source record.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field

from gpu_platform_agent import rm_vma_mmap_decode as mmap
from gpu_platform_agent.rm_unix_file_decode import PrivateFile
from gpu_platform_agent.runtime_rm_cleanup_probe import check


@dataclass(frozen=True, repr=False)
class Callback:
    generation: tuple[str, int]
    event: str
    original_file: PrivateFile = field(repr=False)
    origin: tuple[str, int] | None
    original_mmap: mmap.Attempt | None = field(repr=False)
    original_open: Callback | None = field(repr=False)
    entered: int
    returned: int | None
    private_is_null: bool
    ops_is_null: bool
    clone_parent_verified: bool = field(default=False, init=False)
    backing_identity_verified: bool = field(default=False, init=False)
    complete_FD_VMA_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class Inventory:
    original: mmap.Inventory = field(repr=False)
    callbacks: tuple[Callback, ...] = field(repr=False)
    unresolved: tuple[tuple[tuple[str, str, int], str], ...]
    complete_FD_VMA_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def tables(head, raw, original, scope, *, current):
    check(current() == scope)
    check(type(original) is mmap.Inventory)
    check(type(original.files) is type(original.attempts) is tuple)
    check(len(original.files) <= 64 and len(original.attempts) <= 64)
    check(
        all(
            type(f) is PrivateFile and f.generation == (scope.capture_epoch, i)
            for i, f in enumerate(original.files, 1)
        )
    )
    check(
        all(
            type(a) is mmap.Attempt
            and a.generation == (scope.capture_epoch, i)
            and any(a.original_file is f for f in original.files)
            for i, a in enumerate(original.attempts, 1)
        )
    )
    check(type(head) is type(raw) is bytes and len(head) == 64 and len(raw) == 2048)
    check(head[:32] == head[32:])
    count, clock, pending, returned = struct.unpack_from("<4Q", head)
    check(returned <= count <= 64 and pending == count - returned and clock == count + returned)
    rows = list(struct.iter_unpack("<8I", raw))
    check(all(row == (0,) * 8 for row in rows[count:]))
    callbacks: list[Callback] = []
    clocks: list[int] = []
    closed: set[tuple[str, int]] = set()
    unresolved: list[tuple[tuple[str, str, int], str]] = []
    for index, (file, phase, entry, end, kind, source, ordinal, flags) in enumerate(
        rows[:count], 1
    ):
        check(1 <= file <= len(original.files) and phase in {1, 3} and kind in {1, 2})
        check(source in {0, 1, 2} and flags in {1, 3, 5, 7})
        check(0 < entry <= clock and (entry < end <= clock if phase == 3 else end == 0))
        original_file = original.files[file - 1]
        initial, opened = None, None
        origin = None
        if kind == 1:
            check(source == 1 and ordinal == index)
            origin = ("open", index)
        elif source == 0:
            check(1 <= ordinal <= len(original.attempts))
            initial = original.attempts[ordinal - 1]
            check(
                initial.mapping_observed
                and initial.returned is not None
                and initial.mmap_status == 0
            )
            check(initial.original_file is original_file)
            check(
                (initial.private_is_null, initial.ops_is_null) == (bool(flags & 2), bool(flags & 4))
            )
            origin = ("mmap", ordinal)
        elif source == 1:
            check(1 <= ordinal < index)
            opened = callbacks[ordinal - 1]
            check(
                opened.event == "open" and opened.returned is not None and opened.returned < entry
            )
            check(opened.original_file is original_file)
            check(
                (opened.private_is_null, opened.ops_is_null) == (bool(flags & 2), bool(flags & 4))
            )
            origin = ("open", ordinal)
        else:
            check(ordinal == 0)  # unobserved/retired close never adopts a mapping
        if kind == 2 and origin is not None:
            check(origin not in closed)
            closed.add(origin)
        callback = Callback(
            (scope.capture_epoch, index),
            "open" if kind == 1 else "close",
            original_file,
            origin,
            initial,
            opened,
            entry,
            end or None,
            bool(flags & 2),
            bool(flags & 4),
        )
        callbacks.append(callback)
        clocks.extend(n for n in (entry, end) if n)
        key = (scope.capture_epoch, "callback", index)
        if kind == 1:
            unresolved.append((key, "open-callback-parent-and-backing-unverified"))
        elif origin is None:
            unresolved.append((key, "close-original-mapping-unobserved"))
        if end == 0:
            unresolved.append((key, "callback-return-unobserved"))
        unresolved.append((key, "callback-return-is-not-complete-FD-VMA-or-physical-fence"))
    check(sum(c.returned is not None for c in callbacks) == returned)
    check(len(clocks) == len(set(clocks)) == clock and set(clocks) == set(range(1, clock + 1)))
    for index, a in enumerate(original.attempts, 1):
        if a.mapping_observed and ("mmap", index) not in closed:
            unresolved.append(((scope.capture_epoch, "mmap", index), "close-entry-unobserved"))
    for c in callbacks:
        if c.event == "open" and ("open", c.generation[1]) not in closed:
            unresolved.append(
                ((scope.capture_epoch, "callback", c.generation[1]), "close-entry-unobserved")
            )
    check(current() == scope)
    return Inventory(original, tuple(callbacks), tuple(unresolved))
