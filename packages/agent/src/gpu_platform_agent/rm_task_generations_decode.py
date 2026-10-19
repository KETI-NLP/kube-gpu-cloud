"""Committed original task initial-wake -> native call, no numeric PID join."""

import struct
from dataclasses import dataclass, field

from gpu_platform_agent import rm_allocation_inventory as allocation
from gpu_platform_agent.rm_task_generations_program import LIMIT, MODE

FRAME_SIZES = (*allocation.FRAME_SIZES, 128 + LIMIT * 16 + LIMIT * 4)


@dataclass(frozen=True, repr=False)
class Task:
    generation: tuple[str, int]
    worker: int
    start_boottime_ns: int


@dataclass(frozen=True, repr=False)
class Invocation:
    invocation: tuple[str, int]
    task_generation: tuple[str, int]


@dataclass(frozen=True, repr=False)
class Inventory:
    allocations: allocation.Inventory = field(repr=False)
    tasks: tuple[Task, ...] = field(repr=False)
    invocations: tuple[Invocation, ...] = field(repr=False)
    user_process_bound: bool = field(default=False, init=False)
    process_birth_verified: bool = field(default=False, init=False)
    complete_FD_VMA_history: bool = field(default=False, init=False)
    complete_GPU_inventory: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current, _capacity=256):
    from gpu_platform_agent.rm_typed_capacity import frames as layouts

    sizes = layouts("tasks", _capacity)
    check = allocation.check
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] == MODE)
    frames = projection["frames"]
    check(type(frames) is tuple and len(frames) == len(FRAME_SIZES))
    check(all(type(f) is bytes and len(f) == s for f, s in zip(frames, sizes, strict=True)))
    native = allocation.decode(
        dict(mode=allocation.MODE, frames=frames[:3], status=projection["status"]),
        scope,
        current=current,
        _capacity=_capacity,
    )
    raw = frames[3]
    check(raw[:64] == raw[64:128])
    head = struct.unpack("<8Q", raw[:64])
    check(all(head[i] == 0 for i in (0, 3, 4, 5, 6, 7)))
    count = head[1]
    check(count == head[2] <= LIMIT)
    rows = list(struct.iter_unpack("<2Q", raw[128 : 128 + LIMIT * 16]))
    check(all(row == (0, 0) for row in rows[count:]))
    tasks = []
    for i, (worker, started) in enumerate(rows[:count], 1):
        check(0 < worker >> 32 < 2**31 - 1 and 0 < worker & 0xFFFFFFFF < 2**31 - 1)
        check(started > 0)
        tasks.append(Task((scope.capture_epoch, i), worker, started))
    check(len({(t.worker, t.start_boottime_ns) for t in tasks}) == len(tasks))
    ordinals = [i for (i,) in struct.iter_unpack("<I", raw[128 + LIMIT * 16 :])]
    calls = native.native.calls
    check(all(i == 0 for i in ordinals[len(calls) :]))
    bindings = []
    for call, ordinal in zip(calls, ordinals[: len(calls)], strict=True):
        check(1 <= ordinal <= len(tasks))
        task = tasks[ordinal - 1]
        check(task.worker == call.worker)
        bindings.append(Invocation(call.token, task.generation))
    fresh = current()
    check(type(fresh) is type(scope) and fresh == scope)
    return Inventory(native, tuple(tasks), tuple(bindings))
