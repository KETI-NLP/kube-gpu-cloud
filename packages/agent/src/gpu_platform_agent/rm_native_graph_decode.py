"""Committed original native/page/import/SGT/DMA chain, NOT physical truth."""

import struct
from dataclasses import dataclass, field

from gpu_platform_agent import rm_allocation_inventory as allocation
from gpu_platform_agent import rm_native_graph_program as program
from gpu_platform_agent import rm_os_descriptor_routes as os_routes
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError

MODE = program.MODE
FRAME_SIZES = (*allocation.FRAME_SIZES, *(128,) * 5, *((program.LIMIT + 1) * 8,) * 5)


def check(value):
    if not value:
        raise DiagnosticError("rm-native-resource-chain")


@dataclass(frozen=True, repr=False)
class Resource:
    kind: str
    generation: tuple[str, int]
    parent_kind: str | None
    parent_generation: tuple[str, int] | None
    invocation: tuple[str, int] | None
    native_release_observed: bool
    unresolved: tuple[str, ...]


@dataclass(frozen=True, repr=False)
class TaskResource(Resource):
    task_generation: tuple[str, int] | None = None


@dataclass(frozen=True, repr=False)
class Inventory:
    allocations: allocation.Inventory = field(repr=False)
    resources: tuple[Resource, ...] = field(repr=False)
    backing_identity_verified: bool = field(default=False, init=False)
    process_birth_verified: bool = field(default=False, init=False)
    complete_GPU_inventory: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class RoutedInventory(Inventory):
    os_descriptors: tuple[os_routes.Route, ...] = field(repr=False)


def decode(projection, scope, *, current, _capacity=256, _task_origins=None, _allocations=None):
    from gpu_platform_agent.rm_typed_capacity import frames as layouts

    sizes = layouts("graph", _capacity)
    check(
        type(projection) is dict
        and set(projection) == {"mode", "frames", "status"}
        and projection["mode"] == MODE
    )
    frames = projection["frames"]
    check(type(frames) is tuple and len(frames) == len(FRAME_SIZES))
    check(all(type(r) is bytes and len(r) == n for r, n in zip(frames, sizes, strict=True)))
    native = allocation.decode(
        dict(mode=allocation.MODE, frames=frames[:3], status=projection["status"]),
        scope,
        current=current,
        _capacity=_capacity,
    )
    if _allocations is not None:
        # The enclosing SAME-Raw task decoder owns this object. Validate the
        # entire native/descriptor prefix before sharing it; never substitute
        # a merely equal second batch downstream as original object custody.
        # This local parse comparison authenticates neither source nor COMMIT.
        check(type(_allocations) is allocation.Inventory and _allocations == native)
        native = _allocations
    resources = []
    if _task_origins is not None:
        from gpu_platform_agent.rm_task_generations_decode import Inventory as Tasks

        check(
            _capacity == 1024
            and type(_task_origins) is Tasks
            and _task_origins.allocations is native
        )
    # Only the explicit task-page lane has the corrected exact public route.
    # Old modes/Raw/Gap are not silently reinterpreted or re-signed.
    routes = () if _task_origins is None else os_routes.classify(native)
    virtual_requests = {r.invocation for r in routes}
    tables: list[dict[int, Resource]] = []
    imports = set()
    for index, kind in enumerate(program.KINDS):
        head, raw = frames[3 + index], frames[8 + index]
        check(head[:64] == head[64:])
        zero, count, entered, returned, frees, freed, errors, _ = struct.unpack("<8Q", head[:64])
        check(
            zero == errors == 0
            and count == entered == returned <= program.LIMIT
            and frees == freed <= count
        )
        check(raw[:8] == bytes(8) and raw[(count + 1) * 8 :] == bytes((program.LIMIT - count) * 8))
        table: dict[int, Resource] = {}
        tables.append(table)
        for token in range(1, count + 1):
            word = struct.unpack_from("<Q", raw, token * 8)[0]
            phase, parent_kind, parent = word & 255, (word >> 8) & 15, word >> 12
            check(phase in {3, 27})
            issues = []
            invocation = None
            pk = None
            pg = None
            task_generation = None
            if index < 3:
                check(parent_kind == 0)
                if parent > 1024 and _task_origins is not None:
                    check(index < 2 and 1 <= parent - 1024 <= len(_task_origins.tasks))
                    task_generation = _task_origins.tasks[parent - 1025].generation
                    issues.append("native-invocation-not-observed")
                else:
                    check(1 <= parent <= len(native.native.calls))
                    call = native.native.calls[parent - 1]
                    invocation = call.token
                    if index == 2:
                        check(call.kind in {1, 2, 4, 5, 9} and call.before[3] == 0x71)
                        imports.add(call.token)
                    if not call.successful:
                        issues.append("native-call-failed")
            else:
                check(parent_kind in ({0, 3} if index == 3 else {0, 1, 2, 3}))
                check((parent_kind == 0) == (parent == 0))
                if parent_kind == 0:
                    issues.append("preexisting-or-unobserved-backing")
                else:
                    source_index = 2 if index == 3 else {1: 0, 2: 1, 3: 3}[parent_kind]
                    source = tables[source_index].get(parent)
                    check(source is not None)
                    assert source is not None
                    pk, pg, invocation = source.kind, source.generation, source.invocation
                    task_generation = (
                        source.task_generation if type(source) is TaskResource else None
                    )
                    issues.extend(source.unresolved)
            args = (
                kind,
                (scope.capture_epoch, token),
                pk,
                pg,
                invocation,
                phase == 27,
                tuple(sorted(set(issues))),
            )
            row = Resource(*args) if _task_origins is None else TaskResource(*args, task_generation)
            table[token] = row
            resources.append(row)
        check(sum(r.native_release_observed for r in table.values()) == freed)
    check(
        all(
            c.token in imports or c.token in virtual_requests
            for c in native.native.calls
            if c.successful and c.after[3] == 0x71 and c.kind in {1, 2, 4, 5, 9}
        )
    )
    fresh = current()
    check(type(fresh) is type(scope) and fresh == scope)
    if _task_origins is not None:
        return RoutedInventory(native, tuple(resources), routes)
    return Inventory(native, tuple(resources))
