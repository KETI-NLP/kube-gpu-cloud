"""After-cut calls of an originally held process, not a PID snapshot adoption."""

from dataclasses import dataclass, field

from gpu_platform_evidence.runtime_task_process_window import (
    DERIVED_LINEAGE_PROFILE,
    LARGE_LINEAGE_PROFILE,
    LINEAGE_PROFILE,
    window,
)

from gpu_platform_agent import rm_task_file_decode as combined
from gpu_platform_agent import rm_task_lineage_decode as lineage
from gpu_platform_agent.runtime_rm_cleanup_probe import check


@dataclass(frozen=True, repr=False)
class ImportLifetime:
    """Same captured generation, NOT FD absence, ownership or delegation closure."""

    invocation: tuple[str, int]
    buffer_generation: tuple[str, int] | None
    file_release_callback_returned: bool | None
    exporter_release_callback_returned: bool | None


@dataclass(frozen=True, repr=False)
class UserView:
    process_sha256: str
    invocations: tuple[tuple[str, int], ...]
    task_generations: tuple[tuple[str, int], ...]
    imports: tuple[combined.Import, ...] = field(repr=False)
    import_lifetimes: tuple[ImportLifetime, ...] = field(default=(), repr=False)
    complete_FD_VMA_history: bool = field(default=False, init=False)
    delegation_closed: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def _import_lifetimes(inventory, imports):
    # Do not join by numeric FD/inode/ordinal alone or by the importing task.
    # A selected user may import another task's observed original file. Missing
    # birth remains unresolved, and the two final callbacks remain distinct.
    files = {row.generation: row for row in inventory.files.files}
    buffers = {row.generation: row for row in inventory.files.buffers.buffers}
    check(len(files) == len(inventory.files.files))
    check(len(buffers) == len(inventory.files.buffers.buffers) and files.keys() == buffers.keys())
    result = []
    for imported in imports:
        generation = imported.buffer_generation
        if generation is None:
            result.append(ImportLifetime(imported.invocation, None, None, None))
            continue
        check(generation in files and generation in buffers)
        file = files[generation].file_release_callback_returned
        exporter = buffers[generation].release_callback_returned
        check(type(file) is bool and type(exporter) is bool)
        check(not exporter or file)
        result.append(ImportLifetime(imported.invocation, generation, file, exporter))
    return tuple(result)


def select(inventory, cut, process, process_sha256):
    """Internal pure derivation; caller MUST hold original pidfd throughout read."""
    check(type(inventory) in {combined.Inventory, lineage.Inventory, lineage.LargeInventory})
    window(cut)
    descendant_mode = cut["profile"] in {
        LINEAGE_PROFILE,
        LARGE_LINEAGE_PROFILE,
        DERIVED_LINEAGE_PROFILE,
    }
    check(
        (cut["profile"], type(inventory))
        in {
            (LINEAGE_PROFILE, lineage.Inventory),
            (LARGE_LINEAGE_PROFILE, lineage.LargeInventory),
            (DERIVED_LINEAGE_PROFILE, lineage.LargeInventory),
            ("original-task-process-window/v1", combined.Inventory),
        }
    )
    check(type(process) is dict and type(process["pid"]) is int and process["pid"] > 1)
    check(inventory.files.buffers.worker == cut["observer_worker"])
    check(inventory.files.buffers.worker_start_ticks == cut["observer_start_ticks"])
    check(len(inventory.tasks.tasks) >= cut["task_count"])
    calls = inventory.tasks.allocations.native.calls
    count = cut["native_calls"]
    check(len(calls) >= count)
    check(all(c.end <= cut["native_clock"] for c in calls[:count]))
    check(all(c.begin > cut["native_clock"] for c in calls[count:]))
    if descendant_mode:
        origin = cut["origin_task"]
        check(origin["worker"] == process["pid"] << 32 | process["pid"])
        task = inventory.tasks.tasks[origin["ordinal"] - 1]
        check(
            (task.worker, task.start_boottime_ns) == (origin["worker"], origin["start_boottime_ns"])
        )
        owned = {origin["ordinal"]}
        for ordinal, parent in enumerate(inventory.initiators, 1):
            if parent in owned:
                owned.add(ordinal)
        tokens = {
            i.invocation for i in inventory.tasks.invocations if i.task_generation[1] in owned
        }
        selected = {c.token for c in calls[count:] if c.token in tokens}
    else:
        selected = {c.token for c in calls[count:] if c.worker >> 32 == process["pid"]}
    bindings = tuple(i for i in inventory.tasks.invocations if i.invocation in selected)
    check(len(bindings) == len(selected))
    imports = tuple(i for i in inventory.imports if i.invocation in selected)
    return UserView(
        process_sha256,
        tuple(i.invocation for i in bindings),
        tuple(sorted({i.task_generation for i in bindings})),
        imports,
        _import_lifetimes(inventory, imports),
    )
