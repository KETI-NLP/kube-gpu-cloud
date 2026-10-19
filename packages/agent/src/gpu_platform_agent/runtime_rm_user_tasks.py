"""After-cut calls of an originally held process, not a PID snapshot adoption."""

from dataclasses import dataclass, field

from gpu_platform_evidence.runtime_task_process_window import window

from gpu_platform_agent import rm_task_file_decode as combined
from gpu_platform_agent.runtime_rm_cleanup_probe import check


@dataclass(frozen=True, repr=False)
class UserView:
    process_sha256: str
    invocations: tuple[tuple[str, int], ...]
    task_generations: tuple[tuple[str, int], ...]
    imports: tuple[combined.Import, ...] = field(repr=False)
    complete_FD_VMA_history: bool = field(default=False, init=False)
    delegation_closed: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def select(inventory, cut, process, process_sha256):
    """Internal pure derivation; caller MUST hold original pidfd throughout read."""
    check(type(inventory) is combined.Inventory)
    window(cut)
    check(type(process) is dict and type(process["pid"]) is int and process["pid"] > 1)
    check(inventory.files.buffers.worker == cut["observer_worker"])
    check(inventory.files.buffers.worker_start_ticks == cut["observer_start_ticks"])
    check(len(inventory.tasks.tasks) >= cut["task_count"])
    calls = inventory.tasks.allocations.native.calls
    count = cut["native_calls"]
    check(len(calls) >= count)
    check(all(c.end <= cut["native_clock"] for c in calls[:count]))
    check(all(c.begin > cut["native_clock"] for c in calls[count:]))
    selected = {c.token for c in calls[count:] if c.worker >> 32 == process["pid"]}
    bindings = tuple(i for i in inventory.tasks.invocations if i.invocation in selected)
    check(len(bindings) == len(selected))
    return UserView(
        process_sha256,
        tuple(i.invocation for i in bindings),
        tuple(sorted({i.task_generation for i in bindings})),
        tuple(i for i in inventory.imports if i.invocation in selected),
    )
