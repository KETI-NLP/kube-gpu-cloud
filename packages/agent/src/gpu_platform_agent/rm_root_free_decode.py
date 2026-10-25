"""Same S1 Raw's full declared native/Root/close/Free provenance, never GPU authority."""

from dataclasses import dataclass, field

from gpu_platform_evidence.runtime_gsp_diagnostic import (
    CLIENT_CONTEXT_MODE,
    ROOT_FREE_MODE,
    frame_sizes,
)

from gpu_platform_agent import rm_client_context_decode as context
from gpu_platform_agent import rm_close_free_decode as free
from gpu_platform_agent import rm_close_span_decode as inner
from gpu_platform_agent import rm_outer_close_decode as outer
from gpu_platform_agent.runtime_rm_cleanup_probe import check


@dataclass(frozen=True, repr=False)
class FileLineage:
    private_generation: tuple[str, int]
    birth_task_generation: tuple[str, int]
    birth_task_start_boottime_ns: int
    relation_to_invoking_task: str
    private_cleanup_return_observed: bool
    outer_close: outer.OuterClose | None = field(default=None, repr=False)

    @property
    def file_release_entry_observed(self) -> bool:
        """One original file's observed release entry, not whole FD/VMA closure."""
        return self.outer_close is not None

    @property
    def file_release_return_observed(self) -> bool:
        # A return (even status zero) may precede deferred RM/private cleanup.
        return self.outer_close is not None and self.outer_close.returned is not None


@dataclass(frozen=True, repr=False)
class RootLineage:
    """Same Raw's observed edges, NOT Unix inheritance/delegation closure.

    Task lineage, private-file cleanup and native reference retirement have
    different clocks. Never compare those counters or equate native retirement
    with a matched firmware response, backing release or a physical return.
    """

    invoking_task_generation: tuple[str, int]
    invoking_task_start_boottime_ns: int
    source: FileLineage | None
    stored_OS_info: FileLineage | None
    native_client_interval: tuple[int, int | None] | None
    native_reference_generations: tuple[tuple[str, int], ...]
    native_retirement_unobserved: tuple[tuple[str, int], ...]
    process_birth_verified: bool = field(default=False, init=False)
    complete_Unix_FD_lifetime: bool = field(default=False, init=False)
    firmware_completion_verified: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class RootObservation(outer.RootBinding):
    """Same Raw's matched RX observations, not complete Root/firmware retirement.

    Keep every original unresolved reason. A typed response, an exact consumer
    and zero statuses are different observations; none grants source authority.
    """

    matched_responses: tuple[free.Observation, ...] = field(default=(), repr=False)
    lineage: RootLineage | None = field(default=None, repr=False)

    @property
    def typed_response_observed(self) -> bool:
        return bool(self.matched_responses)

    @property
    def expected_consumer_observed(self) -> bool:
        return any(row.expected_consumer_observed for row in self.matched_responses)

    @property
    def successful_consumed_response_observed(self) -> bool:
        return any(
            row.expected_consumer_observed and row.rpc_result == row.parameter_status == 0
            for row in self.matched_responses
        )


def _lineages(context_inventory, outer_spans):
    """Derive only from the context decoder's original successful replay.

    No PID/handle joins, caller Root labels, previous batch or restart state.
    The same private generation is the same node for both observed routes;
    different files born in the same task remain distinct generations.
    """
    check(type(context_inventory) is context.Inventory)
    by_file = outer._original_spans(outer_spans, context_inventory)
    policy = context_inventory.original.original.original
    lineage = policy.original.lineage
    tasks = {t.generation: t for t in lineage.tasks.tasks}
    files = {f.generation: f for f in context_inventory.original.files}
    refs = policy.allocations.references

    def ancestors(generation):
        epoch, n = generation
        result: set[tuple[str, int]] = set()
        for _ in range(len(tasks)):
            parent = lineage.initiators[n - 1]
            check(type(parent) is int and 0 <= parent < n)
            if parent == 0:
                return result
            n = parent
            result.add((epoch, n))
        check(False)

    result = {}
    for root in context_inventory.roots:
        invoker = root.invoking_task_generation
        check(tasks[invoker].start_boottime_ns == root.invoking_task_start_boottime_ns)
        invoker_ancestors = ancestors(invoker)
        # Cache within this Root only: relationship is relative to its invoker.
        bound_files = {}
        for token in (root.source_private_generation, root.clientOSInfo_private_generation):
            if token is None or token in bound_files:
                continue
            original = files[token]
            born = original.birth_task_generation
            relation = (
                "same-observed-task"
                if born == invoker
                else "on-invoker-wake-initiator-chain"
                if born in invoker_ancestors
                else "invoker-on-file-birth-wake-initiator-chain"
                if invoker in ancestors(born)
                else "other-observed-task"
            )
            bound_files[token] = FileLineage(
                token,
                born,
                tasks[born].start_boottime_ns,
                relation,
                original.cleanup_returned is not None,
                by_file.get(token),
            )
        client = [c for c in refs.clients if c[0] == root.invocation[1]]
        check(len(client) <= 1)
        owned = tuple(r for r in refs.references if r[1] == root.invocation[1])
        result[root.invocation] = RootLineage(
            invoker,
            root.invoking_task_start_boottime_ns,
            bound_files.get(root.source_private_generation),
            bound_files.get(root.clientOSInfo_private_generation),
            None if not client else (client[0][1], client[0][2]),
            tuple((root.invocation[0], r[0]) for r in owned),
            tuple((root.invocation[0], r[0]) for r in owned if r[6] is None),
        )
    return result


@dataclass(frozen=True, repr=False)
class Inventory:
    original: context.Inventory = field(repr=False)
    close_spans: tuple = field(repr=False)
    outer_spans: tuple = field(repr=False)
    roots: tuple[RootObservation, ...] = field(repr=False)
    copies: tuple = field(repr=False)
    receipts: tuple = field(repr=False)
    unresolved: tuple
    original_source_authenticated: bool = field(default=False, init=False)
    firmware_completion_verified: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current):
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] == ROOT_FREE_MODE)
    fs = projection["frames"]
    check(type(fs) is tuple and all(type(f) is bytes for f in fs))
    check(tuple(map(len, fs)) == frame_sizes(ROOT_FREE_MODE))
    original = context.decode(
        dict(mode=CLIENT_CONTEXT_MODE, frames=fs[:24], status=projection["status"]),
        scope,
        current=current,
    )
    files = original.original.files
    close_spans, missing_inner = inner.tables(fs[24], fs[25], files, scope, current=current)
    outer_spans, missing_outer = outer.tables(fs[26], fs[27], files, scope, current=current)
    bindings = outer.bindings(outer_spans, original)
    lineages = _lineages(original, outer_spans)
    copies, receipts, unresolved = free.records(
        fs[28:], scope, original, outer_spans, close_spans, current=current
    )
    roots = tuple(
        RootObservation(
            binding.invocation,
            binding.source_private_generation,
            binding.client_private_generation,
            binding.source_close_return_observed,
            binding.client_close_return_observed,
            binding.unresolved,
            tuple(
                row
                for row in copies
                if row.direction == "rx"
                and row.typed_response_matched
                and row.original_Root_invocation == binding.invocation
                and row.private_generation
                in {binding.source_private_generation, binding.client_private_generation}
            ),
            lineages[binding.invocation],
        )
        for binding in bindings
    )
    check(current() == scope)
    return Inventory(
        original,
        close_spans,
        outer_spans,
        roots,
        copies,
        receipts,
        (*missing_inner, *missing_outer, *unresolved),
    )
