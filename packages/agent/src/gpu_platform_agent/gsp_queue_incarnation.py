"""Replay observed storage birth/CAS tags; never queue or physical authority.

Zeroing a collection/workarea is NOT successful firmware queue creation. A
borrowed queue remains unresolved, however quiet or semantically complete its
RPC stream is. Raw pointers never cross this decoder's input or output.
"""

import struct
from dataclasses import dataclass, field

from gpu_platform_agent import gsp_queue_incarnation_program as program
from gpu_platform_agent import gsp_receipt_queue as receipts
from gpu_platform_agent import gsp_reply_recognition as reply
from gpu_platform_agent import rm_gsp_rpc_lifetimes as rpc
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from gpu_platform_agent.gsp_queue_custody import Queues

MODE = "rm-gsp-queue-incarnation"
FRAME_SIZES = (208, 32768, 36864, 8256, 1040, 1024, program.FRAME_BYTES, 4096, 2048)


@dataclass(frozen=True, repr=False)
class Incarnations:
    queues: Queues = field(repr=False)
    events: tuple[tuple[int, ...], ...] = field(repr=False)
    copy_bindings: tuple = field(repr=False)
    receipt_bindings: tuple = field(repr=False)
    unresolved: tuple = field(repr=False)
    qualified_recognition: reply.Recognition | None = field(repr=False)
    qualified_lifetimes: rpc.Lifetimes | None = field(repr=False)
    queue_lifetime_proven: bool = field(default=False, init=False)
    original_source_authenticated: bool = field(default=False, init=False)
    successful_queue_initialization_proven: bool = field(default=False, init=False)
    exhaustive_reset_observation: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current):
    def require(value):
        if not value:
            raise DiagnosticError("gsp-queue-incarnation-gap")

    require(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    require(projection["mode"] == MODE)
    frames = projection["frames"]
    require(type(frames) is tuple and len(frames) == 9)
    require(all(type(f) is bytes and len(f) == n for f, n in zip(frames, FRAME_SIZES, strict=True)))
    # Preserve ALL prior native/copy/MQI/current/receipt checks, without
    # treating their successful grouping as evidence of an observed birth.
    base = receipts.decode(
        dict(mode=receipts.MODE, frames=frames[:6], status=projection["status"]),
        scope,
        current=current,
    )
    raw = frames[6]
    require(raw[:32] == raw[-32:])
    count, complete, unknown, bad = struct.unpack_from("<4Q", raw)
    require(count == complete <= program.LIMIT and unknown <= count and bad == 0)
    require(raw[32 + count * 64 : -32] == bytes((program.LIMIT - count) * 64))
    maximum = struct.unpack_from("<Q", frames[4])[0]
    events, seen_words, missing = [], set(), 0
    states: dict[int, int] = {}
    for i in range(count):
        row = struct.unpack_from("<8Q", raw, 32 + i * 64)
        seq, qid, kind, before, after, flags, clock, phase = row
        require(seq == i + 1 and 0 < qid <= maximum and 1 <= kind <= 7 and phase == 2)
        require(before == states.get(qid, 0) and flags in {0, program.UNKNOWN})
        if flags:
            require(before == after == 0 and kind != 1)
            missing += 1
        else:
            old_phase = before & 7
            if kind == 1:
                require(before == 0 or old_phase == program.DEAD)
                require(after == seq * 8 + program.COLLECTION)
            else:
                require(before // 8 > 0)
                if kind == 2:
                    require(old_phase == program.COLLECTION and after == before + 4)
                elif kind == 3:
                    require(old_phase == program.SHARED and after == before - 3)
                elif kind == 6:
                    require(old_phase in {program.COLLECTION, program.SHARED, program.RETIRED})
                    require(after == before // 8 * 8 + program.DEAD)
                else:
                    require(old_phase == program.WORKING and after == before + 1)
            states[qid] = after
            seen_words.add((qid, after))
        events.append(row)
    require(missing == unknown)
    copies = len(base.bindings)
    nreceipts = len(base.recognition.receipts)
    require(frames[7][copies * 32 :] == bytes((128 - copies) * 32))
    require(frames[8][nreceipts * 16 :] == bytes((128 - nreceipts) * 16))
    copy_qids = struct.unpack_from("<128Q", frames[4], 16)
    receipt_qids = struct.unpack("<128Q", frames[5])
    bindings, receipt_bindings, unresolved = {}, {}, []

    def binding(qid, word):
        if word:
            require((qid, word) in seen_words)
        return (scope.capture_epoch, word // 8) if word & 7 == program.WORKING else None

    for i in range(copies):
        a, z, ap, zp = struct.unpack_from("<4Q", frames[7], i * 32)
        require(ap == zp == 2)
        first, last = binding(copy_qids[i], a), binding(copy_qids[i], z)
        token = (scope.capture_epoch, i + 1)
        value = first if a == z and first == last else None
        bindings[token] = value
        if value is None:
            unresolved.append(("copy", i + 1))
    for i, receipt in enumerate(base.recognition.receipts):
        word, phase = struct.unpack_from("<2Q", frames[8], i * 16)
        token = (scope.capture_epoch, i + 1)
        if not receipt.poll_parent:
            require(word == phase == receipt_qids[i] == 0)
            value = None
        else:
            require(phase == 2 and receipt_qids[i] > 0)
            value = binding(receipt_qids[i], word)
        receipt_bindings[token] = value
        if value is None:
            unresolved.append(("receipt", i + 1))
    qualified, graph = None, None
    if not unresolved and not unknown and copies:
        qualified = reply.decode(
            dict(mode=reply.MODE, frames=frames[:4], status=projection["status"]),
            scope,
            current=current,
            queue_bindings=bindings,
            receipt_bindings=receipt_bindings,
        )
        graph = rpc.replay(qualified.native, queue_bindings=bindings)
    try:
        require(current() == scope)
    except Exception:
        raise DiagnosticError("gsp-queue-incarnation-current") from None
    return Incarnations(
        base,
        tuple(events),
        tuple(bindings.items()),
        tuple(receipt_bindings.items()),
        tuple(unresolved),
        qualified,
        graph,
    )
