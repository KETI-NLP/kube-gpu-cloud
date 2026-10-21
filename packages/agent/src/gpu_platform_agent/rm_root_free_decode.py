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
class RootObservation(outer.RootBinding):
    """Same Raw's matched RX observations, not complete Root/firmware retirement.

    Keep every original unresolved reason. A typed response, an exact consumer
    and zero statuses are different observations; none grants source authority.
    """

    matched_responses: tuple[free.Observation, ...] = field(default=(), repr=False)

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
