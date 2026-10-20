"""Committed task -> original file/typed chain, not delegation closure."""

from __future__ import annotations

import struct
from dataclasses import dataclass, field

from gpu_platform_agent import rm_file_custody_decode as file
from gpu_platform_agent import rm_task_generations_decode as tasks
from gpu_platform_agent.rm_task_file_program import MODE

FRAME_SIZES = (*file.FRAME_SIZES, tasks.FRAME_SIZES[3] + 4100)


@dataclass(frozen=True, repr=False)
class Birth:
    buffer_generation: tuple[str, int]
    task_generation: tuple[str, int]


@dataclass(frozen=True, repr=False)
class Import:
    invocation: tuple[str, int]
    buffer_generation: tuple[str, int] | None
    task_generation: tuple[str, int]
    same_creator_task: bool


@dataclass(frozen=True, repr=False)
class Inventory:
    tasks: tasks.Inventory = field(repr=False)
    files: file.Inventory = field(repr=False)
    births: tuple[Birth, ...] = field(repr=False)
    imports: tuple[Import, ...] = field(repr=False)
    user_process_bound: bool = field(default=False, init=False)
    complete_FD_VMA_history: bool = field(default=False, init=False)
    delegation_closed: bool = field(default=False, init=False)
    complete_GPU_inventory: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current, _capacity=256, _task_pages=False):
    from gpu_platform_agent.rm_typed_capacity import frames as layouts

    sizes = layouts("task-file", _capacity)
    task_size = layouts("tasks", _capacity)[3]
    check = file.buffer.check
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] == MODE)
    frames = projection["frames"]
    check(type(frames) is tuple and len(frames) == len(FRAME_SIZES))
    check(all(type(f) is bytes and len(f) == s for f, s in zip(frames, sizes, strict=True)))
    task_frame = frames[19][:task_size]
    original_tasks = tasks.decode(
        dict(mode=tasks.MODE, frames=(*frames[:3], task_frame), status=projection["status"]),
        scope,
        current=current,
        _capacity=_capacity,
    )
    original_files = file.decode(
        dict(mode=file.MODE, frames=frames[:19], status=projection["status"]),
        scope,
        current=current,
        _tasks=original_tasks,
        _capacity=_capacity,
        _task_pages=_task_pages,
    )
    ordinals = [o for (o,) in struct.iter_unpack("<I", frames[19][task_size:])]
    count = len(original_files.files)
    check(ordinals[0] == 0 and all(o == 0 for o in ordinals[count + 1 :]))
    births = []
    for f, ordinal in zip(original_files.files, ordinals[1 : count + 1], strict=True):
        check(1 <= ordinal <= len(original_tasks.tasks))
        births.append(Birth(f.generation, original_tasks.tasks[ordinal - 1].generation))
    creators = {b.buffer_generation: b.task_generation for b in births}
    callers = {i.invocation: i.task_generation for i in original_tasks.invocations}
    imports = tuple(
        Import(
            i.invocation,
            i.buffer_generation,
            callers[i.invocation],
            i.buffer_generation in creators
            and creators[i.buffer_generation] == callers[i.invocation],
        )
        for i in original_files.buffers.imports
    )
    fresh = current()
    check(type(fresh) is type(scope) and fresh == scope)
    return Inventory(original_tasks, original_files, tuple(births), imports)
