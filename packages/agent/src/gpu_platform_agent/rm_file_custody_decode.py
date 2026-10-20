"""File birth/get/release, only after original S1 Raw COMMIT; no authority."""

import struct
from dataclasses import dataclass, field

from gpu_platform_agent import rm_buffer_custody_decode as buffer
from gpu_platform_agent.rm_file_custody_program import MODE

FRAME_SIZES = (*buffer.FRAME_SIZES, 128, 4100)


@dataclass(frozen=True, repr=False)
class File:
    generation: tuple[str, int]
    file_release_callback_returned: bool


@dataclass(frozen=True, repr=False)
class Inventory:
    buffers: buffer.Inventory = field(repr=False)
    files: tuple[File, ...] = field(repr=False)
    process_birth_verified: bool = field(default=False, init=False)
    delegation_closed: bool = field(default=False, init=False)
    complete_GPU_inventory: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current, _tasks=None, _capacity=256, _task_pages=False):
    from gpu_platform_agent.rm_typed_capacity import frames as layouts

    sizes = layouts("file", _capacity)
    check = buffer.check
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] == MODE)
    frames = projection["frames"]
    check(type(frames) is tuple and len(frames) == len(FRAME_SIZES))
    check(all(type(f) is bytes and len(f) == s for f, s in zip(frames, sizes, strict=True)))
    original = buffer.decode(
        dict(mode=buffer.MODE, frames=frames[:17], status=projection["status"]),
        scope,
        current=current,
        _tasks=_tasks,
        _capacity=_capacity,
        _task_pages=_task_pages,
    )
    check(frames[17][:64] == frames[17][64:])
    header = struct.unpack("<8Q", frames[17][:64])
    check(header[0] == header[1] == header[4] == header[5] == header[6] == header[7] == 0)
    check(header[2] == header[3] <= len(original.buffers))
    phases = [v for (v,) in struct.iter_unpack("<I", frames[18])]
    count = len(original.buffers)
    check(phases[0] == 0 and all(v == 0 for v in phases[count + 1 :]))
    check(all(v in {3, 27} for v in phases[1 : count + 1]))
    check(sum(v == 27 for v in phases) == header[2])
    check(
        all(
            not b.release_callback_returned or phases[i] == 27
            for i, b in enumerate(original.buffers, 1)
        )
    )
    files = tuple(File(b.generation, phases[i] == 27) for i, b in enumerate(original.buffers, 1))
    check(current() == scope)
    return Inventory(original, files)
