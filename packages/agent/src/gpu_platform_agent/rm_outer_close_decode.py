"""Same original file/private generations through nvidia_close, never GPU end.

An outer return can precede deferred cleanup. Its observed private phase is
immutable, even if that SAME private generation is later finally freed. Missing
inner callbacks are retained, not made a universal control-Root prerequisite.
"""

import struct
from dataclasses import dataclass, field

from gpu_platform_evidence.runtime_gsp_diagnostic import (
    CLOSE_SPAN_MODE,
    OUTER_CLOSE_MODE,
    frame_sizes,
)

from gpu_platform_agent import rm_client_context_decode as client_context
from gpu_platform_agent import rm_close_span_decode as parent
from gpu_platform_agent.rm_unix_file_decode import PrivateFile
from gpu_platform_agent.runtime_rm_cleanup_probe import check


@dataclass(frozen=True, repr=False)
class OuterClose:
    private_generation: tuple[str, int]
    entered: int
    returned: int | None
    close_status: int | None
    private_phase_at_return: int | None
    original_file: PrivateFile = field(repr=False)
    firmware_completion_verified: bool = field(default=False, init=False)
    complete_Unix_FD_lifetime: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class RootBinding:
    invocation: tuple[str, int]
    source_private_generation: tuple[str, int] | None
    client_private_generation: tuple[str, int] | None
    source_close_return_observed: bool
    client_close_return_observed: bool
    unresolved: tuple[str, ...]
    firmware_completion_verified: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class Inventory:
    original: parent.Inventory = field(repr=False)
    spans: tuple[OuterClose, ...] = field(repr=False)
    roots: tuple[RootBinding, ...] = field(repr=False)
    unresolved: tuple[tuple[tuple[str, int], str], ...]
    original_source_authenticated: bool = field(default=False, init=False)
    firmware_completion_verified: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current):
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] == OUTER_CLOSE_MODE)
    fs = projection["frames"]
    check(type(fs) is tuple and all(type(f) is bytes for f in fs))
    check(tuple(map(len, fs)) == frame_sizes(OUTER_CLOSE_MODE))
    original = parent.decode(
        dict(mode=CLOSE_SPAN_MODE, frames=fs[:-2], status=projection["status"]),
        scope,
        current=current,
    )
    context = original.original.original.original
    files = context.original.files
    spans, unresolved = tables(fs[-2], fs[-1], files, scope, current=current)
    roots = bindings(spans, context)
    check(current() == scope)
    return Inventory(original, spans, roots, unresolved)


def tables(head, raw, files, scope, *, current):
    """Original outer table, never later completion or a fabricated parent view."""
    check(type(head) is type(raw) is bytes and len(head) == 64 and len(raw) == 512)
    check(head[:32] == head[32:])
    count, clock, pending, returned = struct.unpack_from("<4Q", head)
    check(returned <= count <= 64 and pending == count - returned and clock == count + returned)
    rows = list(struct.iter_unpack("<2I", raw))
    check(all(row == (0, 0) for row in rows[len(files) :]))
    spans: list[OuterClose] = []
    events: list[int] = []
    unresolved: list[tuple[tuple[str, int], str]] = []
    for file, (packed, status) in zip(files, rows, strict=False):
        if packed == 0:
            check(status == 0)
            unresolved.append((file.generation, "original-file-close-entry-unobserved"))
            continue
        phase, entered, end, private = ((packed >> shift) & 255 for shift in (0, 8, 16, 24))
        check(phase in {1, 3} and 0 < entered <= clock)
        if phase == 1:
            check(end == private == status == 0)
            unresolved.append((file.generation, "original-file-close-return-unobserved"))
            result = None
        else:
            check(entered < end <= clock and private in {3, 7, 27})
            check(private != 7 or file.cleanup_entered)
            check(private != 27 or file.cleanup_returned is not None)
            result = status if status < 2**31 else status - 2**32
            if result != 0:
                unresolved.append((file.generation, "original-file-close-status-nonzero"))
            if private != 27:
                unresolved.append((file.generation, "private-free-not-returned-at-outer-return"))
        spans.append(
            OuterClose(file.generation, entered, end or None, result, private or None, file)
        )
        events.extend(n for n in (entered, end) if n)
        unresolved.append((file.generation, "typed-firmware-root-free-response-unresolved"))
    check(len(spans) == count and sum(s.returned is not None for s in spans) == returned)
    check(len(events) == len(set(events)) == clock and set(events) == set(range(1, clock + 1)))
    check(current() == scope)
    return tuple(spans), tuple(unresolved)


def _original_spans(spans, context):
    """Same decoded file objects, not equal epoch/ordinal labels from a replay."""
    check(type(context) is client_context.Inventory and type(spans) is tuple)
    check(type(context.original.files) is tuple)
    check(all(type(f) is PrivateFile for f in context.original.files))
    files = {f.generation: f for f in context.original.files}
    check(len(files) == len(context.original.files))
    by_file = {}
    for span in spans:
        check(type(span) is OuterClose and span.private_generation not in by_file)
        check(
            span.private_generation in files
            and span.original_file is files[span.private_generation]
        )
        check(span.original_file.generation == span.private_generation)
        by_file[span.private_generation] = span
    return by_file


def bindings(spans, context):
    by_file = _original_spans(spans, context)
    roots = []
    for root in context.roots:
        source = by_file.get(root.source_private_generation)
        client = by_file.get(root.clientOSInfo_private_generation)
        problems = list(root.unresolved)
        for label, span in (("source", source), ("client", client)):
            if span is None or span.returned is None:
                problems.append("original-Root-" + label + "-close-return-unobserved")
            elif span.close_status != 0 or span.private_phase_at_return != 27:
                problems.append("original-Root-" + label + "-cleanup-unresolved-at-outer-return")
        problems.append("typed-firmware-root-free-response-unresolved")
        roots.append(
            RootBinding(
                root.invocation,
                root.source_private_generation,
                root.clientOSInfo_private_generation,
                source is not None and source.returned is not None,
                client is not None and client.returned is not None,
                tuple(problems),
            )
        )
    return tuple(roots)
