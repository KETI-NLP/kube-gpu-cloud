"""Committed close-bound Free observations; no source/fence/accounting grants.

The original outer Raw must be supplied, not a caller's Root/handle labels.
The extra opaque table is a separate explicit observer record, NOT accepted
by product S1/transport yet. Missing/ambiguous correspondence stays unresolved.
"""

import hashlib
import struct
from dataclasses import dataclass, field

from gpu_platform_agent import gsp_free_diagnostic as wire
from gpu_platform_agent import rm_close_free_program as program
from gpu_platform_agent import rm_outer_close_decode as parent
from gpu_platform_agent.rm_close_free_trace import FRAME_SIZES
from gpu_platform_agent.runtime_rm_cleanup_probe import check


@dataclass(frozen=True, repr=False)
class Observation:
    ordinal: int
    private_generation: tuple[str, int]
    close_kind: int
    direction: str
    entered: int
    returned: int | None
    queue: tuple[str, str, int]
    raw_sha256: str
    rpc_sequence: int
    rpc_result: int
    parameter_status: int
    original_Root_invocation: tuple[str, int] | None
    typed_response_matched: bool = False
    expected_consumer_observed: bool = False
    firmware_completion_verified: bool = field(default=False, init=False)
    original_source_authenticated: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class Inventory:
    original: parent.Inventory = field(repr=False)
    copies: tuple[Observation, ...] = field(repr=False)
    receipts: tuple[tuple[int, ...], ...] = field(repr=False)
    unresolved: tuple[tuple[int, str], ...]
    product_S1_profile_integrated: bool = field(default=False, init=False)
    firmware_completion_verified: bool = field(default=False, init=False)
    original_source_authenticated: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, frames, scope, *, current):
    original = parent.decode(projection, scope, current=current)
    context = original.original.original.original.original
    result = records(
        frames, scope, context, original.spans, original.original.spans, current=current
    )
    return Inventory(original, *result)


def records(frames, scope, context, outer_spans, inner_spans, *, current):
    """Interpret only already-COMMITted tables with the original Root context."""
    check(type(frames) is tuple and all(type(f) is bytes for f in frames))
    check(tuple(map(len, frames)) == FRAME_SIZES and frames[0][:64] == frames[0][64:])
    count, returned, error, clock, errors, pending, error_count, receipts = struct.unpack_from(
        "<8Q", frames[0]
    )
    check(returned <= count <= program.LIMIT and pending == count - returned)
    check(
        error == errors == error_count == 0
        and clock == count + returned
        and receipts <= program.RECEIPTS
    )
    pages = context.original.original.original.original
    native = pages.lineage.tasks.allocations.native
    calls = {c.token: c for c in native.calls}
    # Every Root candidate comes from the SAME successful original native
    # allocation AND its constructor-observed source/client private generations.
    roots = [r for r in context.roots if r.root_creation_succeeded]
    outer = {s.private_generation: s for s in outer_spans}
    inner = {s.private_generation: s for s in inner_spans}
    check(
        frames[1][count * program.ROW_BYTES :] == bytes((program.LIMIT - count) * program.ROW_BYTES)
    )
    check(
        frames[2][receipts * program.RECEIPT_BYTES :]
        == bytes((program.RECEIPTS - receipts) * program.RECEIPT_BYTES)
    )
    observed = []
    events: list[int] = []
    unresolved = []
    targets = []
    for i in range(count):
        row = frames[1][i * program.ROW_BYTES : (i + 1) * program.ROW_BYTES]
        phase, gen, kind, direction, entered, end, qid, reserved = struct.unpack_from("<8I", row)
        check(
            phase in {1, 3}
            and 1 <= gen <= 64
            and kind in {1, 2}
            and direction in {1, 2}
            and reserved == 0
        )
        check(0 < entered <= clock and (entered < end <= clock if phase == 3 else end == 0))
        check(1 <= qid <= 128)
        token = (scope.capture_epoch, gen)
        span = (outer if kind == 1 else inner).get(token)
        check(span is not None)
        raw = row[32:128]
        check(row[128:] == raw if phase == 3 else row[128:] == bytes(96))
        client, object_parent, obj, status = struct.unpack_from("<4I", raw, 80)
        check(client > 0 and obj > 0)
        # Validation labels are derived from captured scalar bytes solely to
        # reuse the strict public envelope/checksum decoder. They attest nothing.
        binding = wire.Binding(
            scope.cluster_uid,
            scope.node_uid,
            scope.boot_id,
            scope.source_uid,
            scope.execution_uid,
            scope.capture_epoch,
            scope.capture_epoch,
            scope.source_revision,
            scope.epoch,
            gen,
            i + 1,
            client,
            object_parent,
            obj,
        )
        direction_name = "tx" if direction == 1 else "rx"
        # A missing return is not claimed by setting Copy.returned=False: decode
        # the entry envelope only, and keep the observed return separately.
        value = wire.decode(
            wire.Copy(binding, i + 1, direction_name, wire.CALLSITES[direction_name], raw), binding
        )
        candidates = [
            r
            for r in roots
            if token in {r.source_private_generation, r.clientOSInfo_private_generation}
            and client == obj == calls[r.invocation].after[2]
            and object_parent == 0
        ]
        invocation = candidates[0].invocation if len(candidates) == 1 else None
        if invocation is None:
            unresolved.append((i + 1, "original-Root-generation-unbound-or-ambiguous"))
        if phase != 3:
            unresolved.append((i + 1, "original-copy-return-unobserved"))
        events.extend(n for n in (entered, end) if n)
        observed.append(
            Observation(
                i + 1,
                token,
                kind,
                direction_name,
                entered,
                end or None,
                ("observed-MQI", scope.capture_epoch, qid),
                hashlib.sha256(raw).hexdigest(),
                value.rpc_sequence,
                value.rpc_result,
                status,
                invocation,
            )
        )
        targets.append((client, object_parent, obj))
    check(len(events) == len(set(events)) == clock and set(events) == set(range(1, clock + 1)))
    check(sum(r.returned is not None for r in observed) == returned)
    polls = []
    for i in range(receipts):
        gen, kind, qid, function, sequence, copy_clock = struct.unpack_from(
            "<6I", frames[2], i * 24
        )
        check(
            1 <= gen <= 64
            and kind in {1, 2}
            and 1 <= qid <= 128
            and function == 10
            and copy_clock <= clock
        )
        check((scope.capture_epoch, gen) in (outer if kind == 1 else inner))
        polls.append((gen, kind, qid, function, sequence, copy_clock))
    result = []
    from dataclasses import replace

    for row in observed:
        if row.direction == "tx":
            result.append(row)
            continue
        candidates = [
            tx
            for tx in observed
            if tx.direction == "tx"
            and tx.private_generation == row.private_generation
            and tx.close_kind == row.close_kind
            and tx.queue == row.queue
            and tx.rpc_sequence == row.rpc_sequence
            and targets[tx.ordinal - 1] == targets[row.ordinal - 1]
            and tx.original_Root_invocation is not None
            and tx.original_Root_invocation == row.original_Root_invocation
        ]
        # Multiple/wrapped/reused sequences are not resolved by choosing nearest.
        peers = [
            rx
            for rx in observed
            if rx.direction == "rx"
            and rx.private_generation == row.private_generation
            and rx.close_kind == row.close_kind
            and rx.queue == row.queue
            and rx.rpc_sequence == row.rpc_sequence
            and targets[rx.ordinal - 1] == targets[row.ordinal - 1]
        ]
        matched = (
            len(candidates) == 1
            and len(peers) == 1
            and candidates[0].returned is not None
            and row.returned is not None
            and candidates[0].returned < row.entered
        )
        matching_polls = [
            p
            for p in polls
            if p[:3] == (row.private_generation[1], row.close_kind, row.queue[2])
            and p[4] == row.rpc_sequence
            and row.returned is not None
            and p[5] == row.returned
        ]
        consumer = matched and len(matching_polls) == 1
        if not matched:
            unresolved.append((row.ordinal, "typed-original-Root-request-ambiguous-or-missing"))
        if not consumer:
            unresolved.append(
                (row.ordinal, "expected-original-Root-response-consumer-missing-or-ambiguous")
            )
        if row.rpc_result or row.parameter_status:
            unresolved.append((row.ordinal, "Root-Free-response-status-nonzero"))
        unresolved.append(
            (row.ordinal, "qualified-source-queue-incarnation-and-full-GPU-end-unresolved")
        )
        result.append(
            replace(row, typed_response_matched=matched, expected_consumer_observed=consumer)
        )
    check(current() == scope)
    return tuple(result), tuple(polls), tuple(unresolved)
