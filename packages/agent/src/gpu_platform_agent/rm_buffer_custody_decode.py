"""Committed buffer birth -> actual lookup -> original typed/native imports.

Worker incarnation is a captured component, not original live source authority.
No FD-count closure, delegated ownership, physical/fence or settlement promotion.
"""

import struct
from dataclasses import dataclass, field

from gpu_platform_agent import rm_buffer_custody_program as program
from gpu_platform_agent import rm_native_graph_decode as native_graph
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError

MODE = program.MODE
FRAME_SIZES = (112, 32768, 16384, *(128,) * 5, *(4100,) * 5, 392, 4100, 2048, 56)


def check(value):
    if not value:
        raise DiagnosticError("rm-buffer-custody")


@dataclass(frozen=True, repr=False)
class Buffer:
    generation: tuple[str, int]
    release_callback_returned: bool


@dataclass(frozen=True, repr=False)
class Import:
    invocation: tuple[str, int]
    buffer_generation: tuple[str, int] | None
    unresolved: tuple[str, ...]


@dataclass(frozen=True, repr=False)
class Inventory:
    graph: native_graph.Inventory = field(repr=False)
    buffers: tuple[Buffer, ...] = field(repr=False)
    imports: tuple[Import, ...] = field(repr=False)
    worker: int
    worker_start_ticks: int
    backing_identity_verified: bool = field(default=False, init=False)
    process_birth_verified: bool = field(default=False, init=False)
    complete_GPU_inventory: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current, _tasks=None, _capacity=256, _task_pages=False):
    from gpu_platform_agent.rm_typed_capacity import frames as layouts

    sizes = layouts("buffer", _capacity)
    check(
        type(_task_pages) is bool and (not _task_pages or _tasks is not None and _capacity == 1024)
    )
    check(
        type(projection) is dict
        and set(projection) == {"mode", "frames", "status"}
        and projection["mode"] == MODE
    )
    frames = projection["frames"]
    check(type(frames) is tuple and len(frames) == len(FRAME_SIZES))
    check(all(type(f) is bytes and len(f) == size for f, size in zip(frames, sizes, strict=True)))
    expanded = (
        *frames[:8],
        *[
            b"".join(struct.pack("<Q", v) for (v,) in struct.iter_unpack("<I", raw))
            for raw in frames[8:13]
        ],
    )
    if _tasks is not None:
        from gpu_platform_agent.rm_task_generations_decode import Inventory as Tasks

        check(type(_tasks) is Tasks)
    original = native_graph.decode(
        dict(mode=native_graph.MODE, frames=expanded, status=projection["status"]),
        scope,
        current=current,
        _capacity=_capacity,
        _task_origins=_tasks if _task_pages else None,
        _allocations=None if _tasks is None else _tasks.allocations,
    )
    if _tasks is not None:
        check(_tasks.allocations is original.allocations)
    count = struct.unpack_from("<Q", frames[13], 384)[0]
    check(count <= program.LIMIT)
    headers = []
    for i in range(3):
        raw = frames[13][i * 128 : (i + 1) * 128]
        check(raw[:64] == raw[64:])
        values = struct.unpack("<8Q", raw[:64])
        check(values[0] == values[4] == values[5] == values[6] == values[7] == 0)
        check(values[2] == values[3] <= program.LIMIT)
        check(values[1] == (count if i == 0 else 0))
        headers.append(values)
    check(headers[0][2] == count and headers[2][2] <= count)
    phases = [v for (v,) in struct.iter_unpack("<I", frames[14])]
    check(phases[0] == 0 and all(v == 0 for v in phases[count + 1 :]))
    check(all(v in {3, 27} for v in phases[1 : count + 1]))
    check(sum(v == 27 for v in phases) == headers[2][2])
    buffers = tuple(Buffer((scope.capture_epoch, i), phases[i] == 27) for i in range(1, count + 1))
    worker, ticks, uid, gid, pidns, userns, group = struct.unpack("<7Q", frames[16])
    check(1 < worker >> 32 < 2**31 and 0 < worker & 0xFFFFFFFF < 2**31 and ticks > 0)
    check(uid == gid == 0 and pidns > 0 and userns > 0 and group == scope.group_id)
    calls = original.allocations.native.calls
    gets = [v for (v,) in struct.iter_unpack("<Q", frames[15])]
    check(all(v == 0 for v in gets[len(calls) :]) and sum(v != 0 for v in gets) == headers[1][2])
    imports = []
    for index, value in enumerate(gets[: len(calls)]):
        if not value:
            continue
        call = calls[index]
        check(value & 255 == 3 and value >> 8 <= count)
        check(call.kind in {1, 2, 4, 5, 9} and call.before[3] == 0x71)
        if _tasks is None:
            check(call.worker == worker)
        else:
            check(any(i.invocation == call.token for i in _tasks.invocations))
        number = value >> 8
        issues = [] if number else ["buffer-birth-not-observed"]
        if not call.successful:
            issues.append("native-call-failed")
        imports.append(
            Import(call.token, (scope.capture_epoch, number) if number else None, tuple(issues))
        )
    observed = {r.invocation for r in imports}
    check(all(r.invocation in observed for r in original.resources if r.kind == "import"))
    fresh = current()
    check(type(fresh) is type(scope) and fresh == scope)
    return Inventory(original, buffers, tuple(imports), worker, ticks)
