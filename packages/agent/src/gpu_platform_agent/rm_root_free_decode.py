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
class Inventory:
    original: context.Inventory = field(repr=False)
    close_spans: tuple = field(repr=False)
    outer_spans: tuple = field(repr=False)
    roots: tuple = field(repr=False)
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
    roots = outer.bindings(outer_spans, original)
    copies, receipts, unresolved = free.records(
        fs[28:], scope, original, outer_spans, close_spans, current=current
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
