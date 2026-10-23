"""Immutable original JOINT VMA event graph; local parser, never authority.

Only the joint callback/dup/free clock is ordered here. The original mmap
clock is independent and MUST NOT be compared or projected into it. Callers
must supply the same-seal original decoded mmap objects. This parser neither
authenticates a source/COMMIT nor proves backing, complete delegation or fence.
Event equality is identity-only: never recursively compare ancestry, or use
an equal-valued copy as custody. Public summaries must use generation IDs.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field

from gpu_platform_agent import rm_vma_mmap_decode as mmap
from gpu_platform_agent.rm_unix_file_decode import PrivateFile
from gpu_platform_agent.runtime_rm_cleanup_probe import check


@dataclass(frozen=True, repr=False, eq=False)
class Callback:
    generation: tuple[str, str, int]
    original_file: PrivateFile = field(repr=False)
    event: str
    origin: tuple[str, int] | None
    original: mmap.Attempt | Callback | Duplication | None = field(repr=False)
    opened_by: Callback | None = field(repr=False)
    entered: int
    returned: int | None
    private_is_null: bool
    ops_is_null: bool
    backing_identity_verified: bool = field(default=False, init=False)
    complete_FD_VMA_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False, eq=False)
class Duplication:
    generation: tuple[str, str, int]
    original_file: PrivateFile = field(repr=False)
    parent_origin: tuple[str, int]
    original_parent: mmap.Attempt | Callback | Duplication = field(repr=False)
    parent_open: Callback | None = field(repr=False)
    entered: int
    returned: int | None
    outcome: str | None
    private_is_null: bool
    ops_is_null: bool
    backing_identity_verified: bool = field(default=False, init=False)
    complete_FD_VMA_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False, eq=False)
class Retirement:
    generation: tuple[str, str, int]
    original_file: PrivateFile = field(repr=False)
    origin: tuple[str, int]
    original: mmap.Attempt | Callback | Duplication = field(repr=False)
    original_close: Callback | None = field(repr=False)
    entered: int
    returned: int | None
    unopened_duplicate: bool
    backing_identity_verified: bool = field(default=False, init=False)
    complete_FD_VMA_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False, eq=False)
class Inventory:
    original: mmap.Inventory = field(repr=False)
    callbacks: tuple[Callback, ...] = field(repr=False)
    duplications: tuple[Duplication, ...] = field(repr=False)
    retirements: tuple[Retirement, ...] = field(repr=False)
    mmap_unresolved: tuple = field(repr=False)
    joint_unresolved: tuple[tuple[tuple[str, str, int], str], ...]
    backing_identity_verified: bool = field(default=False, init=False)
    complete_FD_VMA_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass
class _Mapping:
    original: mmap.Attempt | Callback | Duplication
    stage: str
    flags: tuple[bool, bool]
    opening: Callback | None = None
    closing: Callback | None = None


def tables(head, callback_rows, dup_rows, free_rows, original, scope, *, current):
    check(current() == scope)
    check(type(original) is mmap.Inventory)
    check(type(original.files) is type(original.attempts) is type(original.unresolved) is tuple)
    check(len(original.files) <= 64 and len(original.attempts) <= 64)
    check(
        all(
            type(f) is PrivateFile and f.generation == (scope.capture_epoch, i)
            for i, f in enumerate(original.files, 1)
        )
    )
    states: dict[tuple[int, int], _Mapping] = {}
    for i, a in enumerate(original.attempts, 1):
        check(type(a) is mmap.Attempt and a.generation == (scope.capture_epoch, i))
        check(any(a.original_file is f for f in original.files))
        if a.mapping_observed:
            check(a.returned is not None and a.mmap_status == 0)
            check(type(a.private_is_null) is type(a.ops_is_null) is bool)
            states[(0, i)] = _Mapping(a, "active", (bool(a.private_is_null), bool(a.ops_is_null)))
    check(type(head) is bytes and len(head) == 192 and head[:96] == head[96:])
    h = struct.unpack_from("<12Q", head)
    check(h[10] == h[11] == 0)
    groups = ((h[0], h[2], h[3]), (h[4], h[5], h[6]), (h[7], h[8], h[9]))
    check(all(r <= n <= 64 and p == n - r for n, p, r in groups))
    clock = h[1]
    check(clock == sum(n + r for n, _, r in groups) <= 384)
    events = []
    for domain, raw, (count, _, returned) in zip(
        ("callback", "dup", "free"), (callback_rows, dup_rows, free_rows), groups, strict=True
    ):
        check(type(raw) is bytes and len(raw) == 2048)
        rows = list(struct.iter_unpack("<8I", raw))
        check(all(row == (0,) * 8 for row in rows[count:]))
        check(sum(row[3] != 0 for row in rows[:count]) == returned)
        for index, row in enumerate(rows[:count], 1):
            file, phase, entry, end, a, b, c, d = row
            check(1 <= file <= len(original.files) and phase in {1, 3})
            check(0 < entry <= clock and (entry < end <= clock if phase == 3 else end == 0))
            if domain == "callback":
                check(a in {1, 2} and b in {0, 1, 2, 3} and d in {1, 3, 5, 7})
                check(c == 0 if b == 3 else 1 <= c <= 64)
                check(a != 1 or (b == 1 and c == index) or b == 2)
            elif domain == "dup":
                check(a in {0, 1, 2} and 1 <= b <= 64 and d == 0)
                check(c in {1, 2} if phase == 3 else c == 0)
            else:
                check(a in {0, 1, 2} and 1 <= b <= 64 and c in {5, 19} and d == 0)
                check(c != 5 or a == 2)
            events.append((entry, domain, index, False, row))
            if end:
                events.append((end, domain, index, True, row))
    check(len(events) == len({e[0] for e in events}) == clock)
    check({e[0] for e in events} == set(range(1, clock + 1)))
    callbacks: dict[int, Callback] = {}
    duplications: dict[int, Duplication] = {}
    retirements: dict[int, Retirement] = {}
    namespaces = ("mmap", "open", "dup")

    def target(kind, ordinal, file):
        check((kind, ordinal) in states)
        value = states[(kind, ordinal)]
        check(value.original.original_file is original.files[file - 1])
        return value

    for _, domain, index, returning, row in sorted(events):
        file, _, entry, end, a, b, c, d = row
        generation = (scope.capture_epoch, domain, index)
        source_file = original.files[file - 1]
        if domain == "callback":
            flags = (bool(d & 2), bool(d & 4))
            origin = None if b == 3 else (namespaces[b], c)
            if not returning:
                prior, opener = None, None
                if a == 1 and b == 1:
                    check((1, index) not in states)
                elif b != 3:
                    selected = target(b, c, file)
                    check(selected.flags == flags)
                    check(selected.stage == ("provisional" if a == 1 else "active"))
                    prior = selected.original
                    opener = selected.opening if a == 2 else None
                value = Callback(
                    generation,
                    source_file,
                    "open" if a == 1 else "close",
                    origin,
                    prior,
                    opener,
                    entry,
                    end or None,
                    *flags,
                )
                callbacks[index] = value
                if a == 1 and b == 1:
                    states[(1, index)] = _Mapping(value, "open-pending", flags, opening=value)
                elif b != 3:
                    selected = target(b, c, file)
                    selected.stage = "open-pending" if a == 1 else "close-pending"
                    if a == 1:
                        selected.opening = value
                    else:
                        selected.closing = value
            elif b != 3:
                selected = target(b, c, file)
                check(selected.stage == ("open-pending" if a == 1 else "close-pending"))
                check((selected.opening if a == 1 else selected.closing) is callbacks[index])
                selected.stage = "active" if a == 1 else "closed"
        elif domain == "dup":
            if not returning:
                parent = target(a, b, file)
                check(parent.stage == "active")
                duplications[index] = Duplication(
                    generation,
                    source_file,
                    (namespaces[a], b),
                    parent.original,
                    parent.opening,
                    entry,
                    end or None,
                    None if c == 0 else "null" if c == 1 else "child-observed",
                    *parent.flags,
                )
            elif c == 2:
                parent = target(a, b, file)
                value_dup = duplications[index]
                check(parent.stage == "active" and parent.original is value_dup.original_parent)
                check((2, index) not in states)
                states[(2, index)] = _Mapping(value_dup, "provisional", parent.flags)
        else:
            selected = target(a, b, file)
            if not returning:
                check(selected.stage == ("provisional" if c == 5 else "closed"))
                check(c != 19 or selected.closing is not None)
                retirements[index] = Retirement(
                    generation,
                    source_file,
                    (namespaces[a], b),
                    selected.original,
                    selected.closing,
                    entry,
                    end or None,
                    c == 5,
                )
                selected.stage = "free-pending"
            else:
                check(selected.stage == "free-pending")
                check(selected.original is retirements[index].original)
                selected.stage = "retired"

    unresolved = [
        ((scope.capture_epoch, "joint", 0), "external-delegation-backing-and-GSP-fence-unverified")
    ]
    for cb in callbacks.values():
        if cb.event == "open" and cb.original is None:
            unresolved.append((cb.generation, "open-original-parent-unobserved"))
        if cb.event == "close" and cb.original is None:
            unresolved.append((cb.generation, "close-original-mapping-unobserved"))
        if cb.returned is None:
            unresolved.append((cb.generation, "callback-return-unobserved"))
    for du in duplications.values():
        if du.returned is None:
            unresolved.append((du.generation, "dup-return-unobserved"))
    for fr in retirements.values():
        unresolved.append((fr.generation, "public-VMA-free-is-not-GSP-or-physical-fence"))
        if fr.returned is None:
            unresolved.append((fr.generation, "free-return-unobserved"))
    for (kind, ordinal), selected in states.items():
        if selected.stage != "retired":
            unresolved.append(((scope.capture_epoch, namespaces[kind], ordinal), selected.stage))
    check(current() == scope)
    return Inventory(
        original,
        tuple(callbacks[i] for i in range(1, h[0] + 1)),
        tuple(duplications[i] for i in range(1, h[4] + 1)),
        tuple(retirements[i] for i in range(1, h[7] + 1)),
        original.unresolved,
        tuple(unresolved),
    )
