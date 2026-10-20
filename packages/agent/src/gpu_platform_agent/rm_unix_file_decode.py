"""Original committed nvfp generations; never numeric FD or whole GPU proof."""

import struct
from dataclasses import dataclass, field

from gpu_platform_evidence.runtime_gsp_diagnostic import (
    UNIX_FILE_MODE,
    UNIX_REGISTRATION_MODE,
    frame_sizes,
)

from gpu_platform_agent import rm_dispatch_window_decode as native
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent import rm_unix_registration_decode as registration
from gpu_platform_agent.runtime_rm_cleanup_probe import check


@dataclass(frozen=True, repr=False)
class PrivateFile:
    generation: tuple[str, int]
    birth_task_generation: tuple[str, int]
    born: int
    cleanup_returned: int | None
    cleanup_entered: bool
    complete_Unix_FD_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class Binding:
    invocation: tuple[str, int]
    source_private_generation: tuple[str, int] | None
    target_before: tuple[str, int] | None
    target_after: tuple[str, int] | None
    unresolved: tuple[str, ...]
    FD_number_generation_established: bool = field(default=False, init=False)
    complete_Unix_FD_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class Inventory:
    original: registration.Inventory = field(repr=False)
    files: tuple[PrivateFile, ...] = field(repr=False)
    bindings: tuple[Binding, ...] = field(repr=False)
    invocation_files: tuple[tuple[tuple[str, int], tuple[str, int] | None], ...] = field(repr=False)
    complete_Unix_FD_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current):
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] == UNIX_FILE_MODE)
    frames = projection["frames"]
    check(type(frames) is tuple and all(type(f) is bytes for f in frames))
    check(tuple(map(len, frames)) == frame_sizes(UNIX_FILE_MODE))
    check(frames[-2][:32] == frames[-2][32:])
    count, clock, pending_open, pending_free = struct.unpack("<4Q", frames[-2][:32])
    check(count <= 64 and clock <= 128 and pending_open == 0 and pending_free <= count)
    rows = list(struct.iter_unpack("<4I", frames[-1]))
    check(all(r == (0, 0, 0, 0) for r in rows[count:]))
    check(
        all(
            1 <= t <= 256
            and phase in {3, 7, 27}
            and 0 < born <= clock
            and (born < end <= clock if phase == 27 else end == 0)
            for t, phase, born, end in rows[:count]
        )
    )
    retired = sum(phase == 27 for _, phase, _, _ in rows[:count])
    check(
        clock == count + retired
        and pending_free == sum(phase == 7 for _, phase, _, _ in rows[:count])
    )
    events = [n for _, _, born, end in rows[:count] for n in (born, end) if n]
    check(len(events) == len(set(events)) == clock and set(events) == set(range(1, clock + 1)))
    native_rows = bytearray(frames[1])
    origins = []
    reserved = struct.unpack_from("<Q", frames[0], 8)[0]
    check(reserved <= 1024)
    for i in range(reserved):
        generation, marker = struct.unpack_from("<2I", native_rows, i * 128 + 120)
        check(marker == 1 and generation <= count)
        origins.append(
            (
                (scope.capture_epoch, i + 1),
                (scope.capture_epoch, generation) if generation else None,
            )
        )
        struct.pack_into("<Q", native_rows, i * 128 + 120, 0)
    legacy_frames = (frames[0], bytes(native_rows), *frames[2:-2])
    batch = native.decode(
        dict(mode=windows.LARGE_MODE, frames=legacy_frames[:2], status=projection["status"]),
        scope,
        current=current,
    )
    descriptors = bytearray(frames[2])
    indices = []
    for i, call in enumerate(batch.calls):
        values = list(struct.unpack_from("<8Q", descriptors, i * 64))
        selected = (call.command, call.parameter_bytes) == (0xC9, 4)
        check((values[6] == 5) == selected)
        if not selected:
            continue
        source, before, after = (values[n] >> 32 for n in (0, 1, 3))
        check(all(index <= count for index in (source, before, after)))
        check(((scope.capture_epoch, source) if source else None) == origins[i][1])
        indices.append((source, before, after))
        for n in (0, 1, 3):
            values[n] &= 0xFFFFFFFF
        values[6] = 4
        struct.pack_into("<8Q", descriptors, i * 64, *values)
    original = registration.decode(
        dict(
            mode=UNIX_REGISTRATION_MODE,
            frames=(*legacy_frames[:2], bytes(descriptors), *legacy_frames[3:]),
            status=projection["status"],
        ),
        scope,
        current=current,
    )
    tasks = original.original.original.lineage.tasks.tasks
    check(all(t <= len(tasks) for t, _, _, _ in rows[:count]))
    files = tuple(
        PrivateFile(
            (scope.capture_epoch, i), (scope.capture_epoch, task), born, end or None, phase != 3
        )
        for i, (task, phase, born, end) in enumerate(rows[:count], 1)
    )
    bindings = []
    for item, (source, before, after) in zip(original.registrations, indices, strict=True):
        if before and after:
            check(item.original_pointer_and_type_equal_at_boundaries[0] == (before == after))
        if item.rm_status == 0 and source and after:
            check(source != after)

        def token(index):
            return (scope.capture_epoch, index) if index else None

        unresolved = [
            "OS-FD-table-aliases-clientOSInfo-cached-ProcID-and-external-delegation-unresolved"
        ]
        if not source:
            unresolved.append("original-source-private-generation-unobserved")
        if item.after[0] and not after:
            unresolved.append("original-target-private-generation-unobserved")
        for index in {source, after} - {0}:
            if files[index - 1].cleanup_returned is None:
                unresolved.append("private-storage-cleanup-not-returned")
        bindings.append(
            Binding(item.invocation, token(source), token(before), token(after), tuple(unresolved))
        )
    fresh = current()
    check(type(fresh) is type(scope) and fresh == scope)
    return Inventory(original, files, tuple(bindings), tuple(origins))
