"""Committed original MQI/copy/expected-poll metadata, never queue birth/fence.

The legacy projection is derived AFTER COMMIT from the explicit compact schema;
it is not a rewritten legacy Raw or a new signature over historical evidence.
"""

import struct
from collections import Counter
from dataclasses import dataclass, field, replace

from gpu_platform_evidence.runtime_gsp_diagnostic import (
    CLIENT_CONTEXT_MODE,
    CONTROL_COPY_MODE,
    CONTROL_QUEUE_COMPACT_MODE,
    CONTROL_QUEUE_MODE,
    CONTROL_QUEUE_MODES,
    frame_sizes,
)

from gpu_platform_agent import rm_control_copy_decode as copies
from gpu_platform_agent import rm_control_copy_program as copying
from gpu_platform_agent import rm_control_queue_program as program
from gpu_platform_agent.runtime_rm_cleanup_probe import check


@dataclass(frozen=True, repr=False)
class UnboundEvent:
    token: tuple[str, tuple[str, int]]
    task_generation: tuple[str, int]
    kind: str
    observed_queue: tuple[str, str, int] | None
    native_or_return_adopted: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class Receipt:
    token: tuple[str, tuple[str, int]]
    invocation: tuple[str, int]
    task_generation: tuple[str, int]
    observed_queue: tuple[str, str, int]
    function: int
    sequence: int
    before_copy_clock: int
    after_copy_clock: int
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class ExpectedResponse:
    receipt: tuple[str, tuple[str, int]]
    invocation: tuple[str, int]
    tx: tuple[str, int]
    rx: tuple[str, int]
    observed_queue: tuple[str, str, int]
    original_outer_scalars_match: bool
    rpc_result: int
    control_status: int
    returned_rmctrl_flags: int
    returned_rmctrl_access_right: int
    payload_identity_verified: bool = field(default=False, init=False)
    queue_incarnation_verified: bool = field(default=False, init=False)
    firmware_completion_verified: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, repr=False)
class Inventory:
    original: copies.Inventory = field(repr=False)
    copy_queues: tuple[tuple[tuple[str, int], tuple[str, str, int]], ...]
    unbound_events: tuple[UnboundEvent, ...]
    receipts: tuple[Receipt, ...]
    expected_responses: tuple[ExpectedResponse, ...]
    unresolved: tuple[tuple[tuple[str, tuple[str, int]], str], ...]
    successful_queue_initialization_proven: bool = field(default=False, init=False)
    exhaustive_reset_observation: bool = field(default=False, init=False)
    queue_incarnation_verified: bool = field(default=False, init=False)
    original_source_authenticated: bool = field(default=False, init=False)
    complete_GPU_inventory: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current):
    check(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    check(projection["mode"] in CONTROL_QUEUE_MODES)
    compact = projection["mode"] == CONTROL_QUEUE_COMPACT_MODE
    fs = projection["frames"]
    check(type(fs) is tuple and all(type(f) is bytes for f in fs))
    check(tuple(map(len, fs)) == frame_sizes(CONTROL_QUEUE_MODE))
    check(current() == scope)
    check(fs[29] == bytes(64))  # ANY observed selected global transition is a Gap
    check(fs[27][:8] == fs[27][8:])
    maximum = struct.unpack_from("<Q", fs[27])[0]
    check(maximum <= 128)
    check(fs[24][:64] == fs[24][64:])
    head = list(struct.unpack_from("<8Q", fs[24]))
    count, mixed = head[0], head[7]
    limit = program.COMPACT_UNBOUND_LIMIT if compact else program.UNBOUND_LIMIT
    width = program.COMPACT_UNBOUND_BYTES if compact else program.UNBOUND_BYTES
    check(count <= copying.LIMIT and mixed <= limit)
    check(fs[26][mixed * width :] == bytes((limit - mixed) * width))
    context = copies.context.decode(
        dict(mode=CLIENT_CONTEXT_MODE, frames=fs[:24], status=projection["status"]),
        scope,
        current=current,
    )
    tasks = context.original.original.original.original.lineage.tasks

    def queue(ordinal):
        check(type(ordinal) is int and 0 < ordinal <= maximum)
        return ("observed-MQI", scope.capture_epoch, ordinal)

    derived = bytearray(copying.LIMIT * copying.UNBOUND_BYTES)
    nentries, nobligations = 0, 0
    events = []
    unbound_copies = []
    for i in range(mixed):
        if compact:
            packed = struct.unpack_from("<I", fs[26], i * 4)[0]
            check(packed >> 21 == 0)
            task_id, kind, qid = packed & 511, (packed >> 9) & 15, (packed >> 13) & 255
        else:
            task_id, flags = struct.unpack_from("<2I", fs[26], i * 8)
            kind, qid = flags & 255, flags >> 8
        check(0 < task_id <= len(tasks.tasks))
        check(kind in {copying.TX, copying.RX, program.UNBOUND_RECEIPT, program.OTHER_PARENT})
        task = tasks.tasks[task_id - 1]
        if kind == program.OTHER_PARENT:
            check(qid == 0)
            q = None
        else:
            q = queue(qid)
        if kind in {copying.TX, copying.RX}:
            if compact:
                unbound_copies.append(
                    copies.UnboundEntry(
                        (scope.capture_epoch, nentries + 1),
                        task.generation,
                        "tx" if kind == copying.TX else "rx",
                    )
                )
            else:
                check(nentries < copying.LIMIT)
                struct.pack_into("<Q2I", derived, nentries * 16, task.worker, task_id, kind)
            nentries += 1
            meaning = "tx-entry" if kind == copying.TX else "rx-entry"
        else:
            nobligations += 1
            meaning = (
                "poll-without-native"
                if kind == program.UNBOUND_RECEIPT
                else "unclassified-helper-parent"
            )
        events.append(
            UnboundEvent(
                ("control-queue-unbound", (scope.capture_epoch, i + 1)), task.generation, meaning, q
            )
        )
    # v2 validates EVERY mixed entry above without imposing the older copy-only
    # 384-row projection limit. Its complete immutable TX/RX view is attached
    # after strict bound-copy decode; no entry is dropped or reclassified.
    head[7] = 0 if compact else nentries
    parent_header = struct.pack("<8Q", *head)
    original = copies.decode(
        dict(
            mode=CONTROL_COPY_MODE,
            frames=(*fs[:24], parent_header + parent_header, fs[25], bytes(derived)),
            status=projection["status"],
        ),
        scope,
        current=current,
    )
    if compact:
        original = replace(original, unbound_entries=tuple(unbound_copies))
    check(fs[28][count * 4 :] == bytes((copying.LIMIT - count) * 4))
    bindings = []
    for i in range(count):
        packed = struct.unpack_from("<I", fs[28], i * 4)[0]
        check(packed >> 16 == 0 and packed & 255 == packed >> 8)
        bindings.append((original.copies[i].generation, queue(packed & 255)))
    check(fs[30][:32] == fs[30][32:])
    reserved, complete, unknown, zero = struct.unpack_from("<4Q", fs[30])
    check(reserved == complete <= program.RECEIPT_LIMIT and unknown == nobligations and zero == 0)
    check(
        fs[31][reserved * program.RECEIPT_BYTES :]
        == bytes((program.RECEIPT_LIMIT - reserved) * program.RECEIPT_BYTES)
    )
    native = tasks.allocations.native
    task_bindings = {r.invocation: r.task_generation for r in tasks.invocations}
    receipts = []
    for i in range(reserved):
        clocks, call_id, task_id, function, sequence, published = struct.unpack_from(
            "<6I", fs[31], i * program.RECEIPT_BYTES
        )
        before, after = clocks & 65535, clocks >> 16
        check(0 <= before <= after <= 2 * count)
        qid = published & 255
        check(published == (1 << 16) + qid)
        q = queue(qid)
        check(0 < call_id <= len(native.calls) and 0 < task_id <= len(tasks.tasks))
        call, task = native.calls[call_id - 1], tasks.tasks[task_id - 1]
        check(task_bindings[call.token] == task.generation and task.worker == call.worker)
        receipts.append(
            Receipt(
                ("control-queue-receipt", (scope.capture_epoch, i + 1)),
                call.token,
                task.generation,
                q,
                function,
                sequence,
                before,
                after,
            )
        )

    provisional = []
    unresolved = [
        (event.token, "unbound-" + event.kind + "-not-native-completion") for event in events
    ]
    for receipt in receipts:
        if receipt.function != 76:
            unresolved.append(
                (receipt.token, "non-control-receipt-not-new-lifetime-classification")
            )
            continue
        candidates: dict[str, list[tuple[copies.Copy, bytes]]] = {"tx": [], "rx": []}
        for i, c in enumerate(original.copies):
            row = fs[25][i * copying.RECORD_BYTES : (i + 1) * copying.RECORD_BYTES]
            first = struct.unpack_from("<Q", row, 40)[0]
            if (
                c.invocation != receipt.invocation
                or bindings[i][1] != receipt.observed_queue
                or first > receipt.after_copy_clock
            ):
                continue
            prefix = row[64:184]
            sequence = struct.unpack_from("<I", prefix, 72)[0]
            if c.control_header_observed and c.reserved_was_zero and sequence == receipt.sequence:
                candidates[c.direction].append((c, row))
        if len(candidates["tx"]) != 1 or len(candidates["rx"]) != 1:
            unresolved.append((receipt.token, "missing-or-ambiguous-original-control-TX-RX"))
            continue
        (tx, a), (rx, z) = candidates["tx"][0], candidates["rx"][0]
        tx_end, rx_start, rx_end = (
            struct.unpack_from("<Q", a, 48)[0],
            struct.unpack_from("<Q", z, 40)[0],
            struct.unpack_from("<Q", z, 48)[0],
        )
        if not tx_end < rx_start or rx_end > receipt.before_copy_clock:
            unresolved.append((receipt.token, "copy-overlap-or-RX-not-before-original-recognition"))
            continue
        # Public rpc.c initializes TX rmctrlFlags/accessRight to zero and
        # consumes them from RX as returned cache metadata. They are NOT
        # echoed request identity or a grant to this observer. Retain both
        # output words uninterpreted; keep hClient/hObject/cmd, paramsSize
        # and rmapiRpcFlags equality (including serialization) mandatory.
        if a[144:156] != z[144:156] or a[160:168] != z[160:168] or a[168:176] != bytes(8):
            unresolved.append(
                (receipt.token, "control-scalars-or-serialization-changed-between-TX-RX")
            )
            continue
        check(rx.control_status is not None)
        assert rx.control_status is not None
        provisional.append(
            ExpectedResponse(
                receipt.token,
                receipt.invocation,
                tx.generation,
                rx.generation,
                receipt.observed_queue,
                tx.original_control_scalars_match and rx.original_control_scalars_match,
                struct.unpack_from("<I", z, 128)[0],
                rx.control_status,
                struct.unpack_from("<I", z, 168)[0],
                struct.unpack_from("<I", z, 172)[0],
            )
        )
    uses = Counter(p.rx for p in provisional)
    responses = []
    for response in provisional:
        if uses[response.rx] != 1:
            unresolved.append((response.receipt, "duplicate-recognition-of-same-original-RX"))
        else:
            responses.append(response)
    fresh = current()
    check(type(fresh) is type(scope) and fresh == scope)
    return Inventory(
        original,
        tuple(bindings),
        tuple(events),
        tuple(receipts),
        tuple(responses),
        tuple(unresolved),
    )
