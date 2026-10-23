"""Bounded SAME-Raw context tables, not source/COMMIT or physical authority.

References stay attached to the enclosing original task/resource/file objects.
Three original clocks are never numerically joined: this table orders only
setter/resolver events. A successful binding is not an installed mmap or fence.
"""

import struct
from dataclasses import dataclass, field

from gpu_platform_agent import rm_native_graph_decode as graph
from gpu_platform_agent import rm_native_graph_program as graph_program
from gpu_platform_agent import rm_task_generations_decode as tasks_decoder
from gpu_platform_agent import rm_vma_mmap_decode as mmap_decoder
from gpu_platform_agent.rm_unix_file_decode import PrivateFile
from gpu_platform_agent.runtime_rm_cleanup_probe import check


@dataclass(frozen=True, repr=False, eq=False)
class Attempt:
    generation: tuple[str, int]
    original_task: tasks_decoder.Task = field(repr=False)
    original_resource: graph.Resource | None = field(repr=False)
    original_file: PrivateFile | None = field(repr=False)
    entered: int
    resolved: int | None
    returned: int | None
    setter_status: int | None
    control_path: bool | None
    binding_observed: bool
    unresolved: tuple[str, ...]
    mapping_installed: bool = field(default=False, init=False)
    complete_backing_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False, eq=False)
class Inventory:
    original_graph: graph.RoutedInventory = field(repr=False)
    original_tasks: tasks_decoder.Inventory = field(repr=False)
    original_files: tuple[PrivateFile, ...] = field(repr=False)
    attempts: tuple[Attempt, ...] = field(repr=False)
    unresolved: tuple[tuple[tuple[str, int], str], ...]
    complete_backing_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def tables(head, raw, original_graph, original_tasks, original_files, scope, *, current):
    check(current() == scope)
    check(
        type(original_graph) is graph.RoutedInventory
        and type(original_tasks) is tasks_decoder.Inventory
    )
    check(original_graph.allocations is original_tasks.allocations)
    check(type(original_files) is tuple and len(original_files) <= 64)
    check(type(original_tasks.tasks) is tuple and len(original_tasks.tasks) <= 256)
    check(
        all(
            type(t) is tasks_decoder.Task and t.generation == (scope.capture_epoch, i)
            for i, t in enumerate(original_tasks.tasks, 1)
        )
    )
    check(
        all(
            type(f) is PrivateFile and f.generation == (scope.capture_epoch, i)
            for i, f in enumerate(original_files, 1)
        )
    )
    check(
        all(
            f.birth_task_generation in {t.generation for t in original_tasks.tasks}
            for f in original_files
        )
    )
    resources = {}
    check(type(original_graph.resources) is tuple and len(original_graph.resources) <= 5 * 1024)
    for resource in original_graph.resources:
        check(type(resource) in {graph.Resource, graph.TaskResource})
        kind, generation = resource.kind, resource.generation
        check(kind in graph_program.KINDS and type(generation) is tuple and len(generation) == 2)
        check(
            generation[0] == scope.capture_epoch
            and type(generation[1]) is int
            and 1 <= generation[1] <= 1024
        )
        key = kind, generation[1]
        check(key not in resources)
        resources[key] = resource
    check(type(head) is type(raw) is bytes and len(head) == 64 and len(raw) == 48 * 64)
    check(head[:32] == head[32:])
    count, clock, pending, returned = struct.unpack_from("<4Q", head)
    check(
        returned <= count <= 64
        and pending == count - returned
        and count + returned <= clock <= count * 3
    )
    rows = list(struct.iter_unpack("<12I", raw))
    check(all(row == (0,) * 12 for row in rows[count:]))
    attempts: list[Attempt] = []
    unresolved: list[tuple[tuple[str, int], str]] = []
    clocks: list[int] = []
    completed = 0
    for index, row in enumerate(rows[:count], 1):
        ordinal, phase, file, kind, resource, entry, resolve, end, status, flags, task, control = (
            row
        )
        check(ordinal == index and phase in {1, 3, 5} and 1 <= task <= len(original_tasks.tasks))
        check(
            0 <= file <= len(original_files) and 0 <= kind <= 3 and (kind == 0) == (resource == 0)
        )
        original_resource = None
        if kind:
            key = graph_program.KINDS[kind - 1], resource
            check(key in resources)
            original_resource = resources[key]
        original_file = None if file == 0 else original_files[file - 1]
        check(control in {0, 1, 2} and 0 < entry <= clock)
        check(resolve == 0 or control in {1, 2} and entry < resolve <= clock)
        check(file == 0 or resolve > 0)
        if phase == 1:
            check(end == status == flags == 0)
        else:
            check(0 < resolve and resolve < end <= clock and control in {1, 2})
            completed += 1
            if phase == 5:
                check(status != 0 and flags == 0)
            else:
                check(
                    status == 0
                    and flags == (int(kind == 0) | int(file == 0) * 2 | int(control == 1) * 4)
                )
        generation = scope.capture_epoch, index
        issues = []
        for missing, reason in (
            (phase == 1, "original-setter-return-unobserved"),
            (resolve == 0, "original-resolver-return-unobserved"),
            (kind == 0, "allocation-generation-unobserved"),
            (file == 0, "private-file-generation-unobserved"),
            (control == 0, "control-path-unobserved"),
            (control == 1, "non-control-mapping-unresolved"),
            (phase == 5, "mapping-context-setter-failed"),
        ):
            if missing:
                issues.append(reason)
        if original_resource is not None:
            issues.extend(original_resource.unresolved)
        attempt = Attempt(
            generation,
            original_tasks.tasks[task - 1],
            original_resource,
            original_file,
            entry,
            resolve or None,
            end or None,
            status if end else None,
            None if control == 0 else control == 2,
            phase == 3 and flags == 0,
            tuple(issues),
        )
        attempts.append(attempt)
        unresolved.extend((generation, reason) for reason in issues)
        clocks.extend(n for n in (entry, resolve, end) if n)
    check(completed == returned and len(clocks) == len(set(clocks)) == clock)
    check(set(clocks) == set(range(1, clock + 1)))
    check(current() == scope)
    return Inventory(
        original_graph, original_tasks, original_files, tuple(attempts), tuple(unresolved)
    )


@dataclass(frozen=True, repr=False, eq=False)
class MappingLink:
    original_mmap: mmap_decoder.Attempt = field(repr=False)
    original_context: Attempt | None = field(repr=False)
    same_context_return_observed: bool
    mapping_context_link_observed: bool
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False, eq=False)
class MappingInventory:
    original_contexts: Inventory = field(repr=False)
    original_mmaps: mmap_decoder.Inventory = field(repr=False)
    links: tuple[MappingLink, ...] = field(repr=False)
    complete_backing_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def mmap_tables(head, raw, contexts, scope, *, current):
    """NEW-mode pure compatibility view; never rewrite/re-sign original Raw.

    Legacy tables continue rejecting nonzero reserved words. This explicit
    wrapper interprets those words as entry/return context tokens, preserving
    the unmodified input and enclosing original decoded object identities.
    """
    check(current() == scope)
    check(type(contexts) is Inventory)
    check(type(raw) is bytes and len(raw) == 2048)
    check(type(head) is bytes and len(head) == 64)
    count = struct.unpack_from("<Q", head)[0]
    check(count <= 64)
    rows = list(struct.iter_unpack("<8I", raw))
    view = bytearray(raw)
    for i, row in enumerate(rows[:count]):
        entered, returned = row[6:]
        check(0 <= entered <= len(contexts.attempts))
        check(returned == (entered if row[1] != 1 else 0))
        struct.pack_into("<2I", view, i * 32 + 24, 0, 0)
    original = mmap_decoder.tables(
        head, bytes(view), contexts.original_files, scope, current=current
    )
    links = []
    for attempt, row in zip(original.attempts, rows[:count], strict=True):
        token = row[6]
        context = None if token == 0 else contexts.attempts[token - 1]
        if context is not None:
            check(type(context) is Attempt and context.generation == (scope.capture_epoch, token))
            check(context.binding_observed and context.original_file is attempt.original_file)
        returned = bool(token and attempt.returned is not None)
        links.append(MappingLink(attempt, context, returned, returned and attempt.mapping_observed))
    check(current() == scope)
    return MappingInventory(contexts, original, tuple(links))
