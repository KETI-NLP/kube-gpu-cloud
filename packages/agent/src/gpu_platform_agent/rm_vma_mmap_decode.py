"""Local safe mmap tables, not a new committed wire/source profile.

The eventual capture must supply SAME-seal tables and original decoded files.
This parser alone establishes neither provenance nor complete FD/VMA custody.
"""

import struct
from dataclasses import dataclass, field

from gpu_platform_agent.rm_unix_file_decode import PrivateFile
from gpu_platform_agent.runtime_rm_cleanup_probe import check


@dataclass(frozen=True, repr=False)
class Attempt:
    generation: tuple[str, int]
    original_file: PrivateFile = field(repr=False)
    entered: int
    returned: int | None
    mmap_status: int | None
    mapping_observed: bool
    private_is_null: bool | None
    ops_is_null: bool | None
    backing_identity_verified: bool = field(default=False, init=False)
    complete_FD_VMA_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class Inventory:
    files: tuple[PrivateFile, ...] = field(repr=False)
    attempts: tuple[Attempt, ...] = field(repr=False)
    unresolved: tuple[tuple[tuple[str, int], str], ...]
    complete_FD_VMA_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def tables(head, raw, files, scope, *, current):
    check(current() == scope)
    check(type(head) is type(raw) is bytes and len(head) == 64 and len(raw) == 2048)
    check(head[:32] == head[32:])
    check(type(files) is tuple and len(files) <= 64)
    check(
        all(
            type(f) is PrivateFile and f.generation == (scope.capture_epoch, i)
            for i, f in enumerate(files, 1)
        )
    )
    count, clock, pending, returned = struct.unpack_from("<4Q", head)
    check(returned <= count <= 64 and pending == count - returned and clock == count + returned)
    rows = list(struct.iter_unpack("<8I", raw))
    check(all(row == (0,) * 8 for row in rows[count:]))
    attempts: list[Attempt] = []
    unresolved: list[tuple[tuple[str, int], str]] = []
    clocks: list[int] = []
    for index, (file, phase, entered, end, status, flags, r0, r1) in enumerate(rows[:count], 1):
        check(1 <= file <= len(files) and phase in {1, 3, 5} and r0 == r1 == 0)
        check(0 < entered <= clock)
        check((end == status == flags == 0) if phase == 1 else entered < end <= clock)
        check((status == 0 and flags in {1, 3, 5, 7}) if phase == 3 else flags == 0)
        check(phase != 5 or status != 0)
        generation = (scope.capture_epoch, index)
        attempts.append(
            Attempt(
                generation,
                files[file - 1],
                entered,
                end or None,
                (status - 2**32 if status & 2**31 else status) if end else None,
                phase == 3,
                bool(flags & 2) if phase == 3 else None,
                bool(flags & 4) if phase == 3 else None,
            )
        )
        clocks.extend(n for n in (entered, end) if n)
        if phase == 1:
            unresolved.append((generation, "original-mmap-return-unobserved"))
        elif phase == 3:
            unresolved.append((generation, "opaque-private-is-not-verified-backing-identity"))
            unresolved.append((generation, "clone-open-close-and-external-VMA-custody-unresolved"))
    check(sum(a.returned is not None for a in attempts) == returned)
    check(len(clocks) == len(set(clocks)) == clock and set(clocks) == set(range(1, clock + 1)))
    observed = {id(a.original_file) for a in attempts}
    unresolved.extend(
        (f.generation, "original-mmap-entry-unobserved") for f in files if id(f) not in observed
    )
    check(current() == scope)
    return Inventory(files, tuple(attempts), tuple(unresolved))
