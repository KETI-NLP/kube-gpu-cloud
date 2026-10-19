"""Observe exact R580 expected-response recognition, NOT GPU/end authority.

Fixed os_get_system_time entry under the history-completion helper, but ONLY its
direct synchronous poll caller is classified. History catch-up is NOT proof
that all previous/async RPCs completed. Read four fixed compiler-frame words,
never private history/queue structures, params or user memory. Parent addresses
are compared privately and discarded. Reuse original active native invocation.
Explicit receipt-queue mode additionally reads saved pRpc and its ONE public
MQI pointer field; never dereferences MQI or exports either address.
"""

import struct
from dataclasses import dataclass, field

from gpu_platform_agent import rm_dispatch_history as history
from gpu_platform_agent import rm_dispatch_windows as windows
from gpu_platform_agent import rm_gsp_call_decode as joint
from gpu_platform_agent import rm_gsp_rpc_lifetimes as lifetimes
from gpu_platform_agent.gsp_free_copy_program import _CopyProgram
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from gpu_platform_agent.runtime_rm_cleanup_probe import check

MODE = "rm-gsp-recognized-copies"
LIMIT = 128
RECORD_BYTES = 64
STATE_BYTES = 32
HELPER_RETURN = 44
POLL_RETURN = 280
TIMESTAMP_RETURN = 24
PARENT_UNCLASSIFIED, NATIVE_UNMATCHED = 1, 2


def instructions(
    master_fd,
    native_fd,
    active_fd,
    state_fd,
    records_fd,
    scope,
    targets,
    *,
    queue_maps=None,
    incarnation_maps=None,
):
    check(type(scope) is windows.Scope)
    fds = (master_fd, native_fd, active_fd, state_fd, records_fd)
    check(len(set(fds)) == 5 and all(type(fd) is int and 0 <= fd < 2**31 for fd in fds))
    check(type(targets) is tuple and len(targets) == len(set(targets)) == 3)
    check(all(type(p) is int and 2**32 <= p < 2**64 - 1000 and p % 4 == 0 for p in targets))
    if queue_maps is not None:
        check(type(queue_maps) is tuple and len(queue_maps) == 2)
        check(all(type(fd) is int and 0 <= fd < 2**31 for fd in queue_maps))
        check(len(set((*fds, *queue_maps))) == 7)
    if incarnation_maps is not None:
        check(
            queue_maps is not None
            and type(incarnation_maps) is tuple
            and len(incarnation_maps) == 2
        )
        check(all(type(fd) is int and 0 <= fd < 2**31 for fd in incarnation_maps))
        check(len(set((*fds, *queue_maps, *incarnation_maps))) == 9)
    p = _CopyProgram()
    e, b = p.emit, p.branch
    e(0xBF, dst=6, src=1)
    e(0x7A, dst=10, off=-40, imm=0)
    e(0x62, dst=10, off=-4, imm=0)
    p.map(master_fd)
    p.address(2, -4)
    e(0x85, imm=1)
    b(0x15, "return", dst=0, imm=0)
    e(0xBF, dst=7, src=0)

    def current():
        history._guard(p, scope)
        e(0xB7, dst=1, imm=scope.level)
        e(0x85, imm=123)
        p.constant(1, scope.group_id)
        b(0x5D, "exit", dst=0, src=1)

    def lookup(fd, offset):
        p.map(fd)
        p.address(2, offset)
        e(0x85, imm=1)

    current()
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=32)
    e(0x7A, dst=10, off=-40, imm=1)
    current()
    e(0x79, dst=1, src=6, off=30 * 8)
    p.constant(2, targets[2] + TIMESTAMP_RETURN)
    b(0x5D, "exit", dst=1, src=2)  # Other timestamp calls have no selected payload.
    e(0x79, dst=8, src=6, off=29 * 8)
    b(0x15, "error", dst=8, imm=0)
    e(0xBF, dst=1, src=8)
    e(0x57, dst=1, imm=15)
    b(0x55, "error", dst=1, imm=0)
    # One fixed selection frame, not an arbitrary stack walk. A failed
    # selection read is sticky Gap, not silent absence of a completion.
    p.read(-32, 8, 8, 8)
    e(0x79, dst=1, src=10, off=-32)
    p.constant(2, targets[0] + HELPER_RETURN)
    b(0x5D, "exit", dst=1, src=2)
    lookup(state_fd, -4)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=8, src=0)
    e(0x79, dst=1, src=8)
    b(0x35, "error", dst=1, imm=LIMIT)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=8, src=1, imm=1)
    b(0x35, "error", dst=1, imm=LIMIT)
    e(0x63, dst=10, src=1, off=-4)
    lookup(records_fd, -4)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=9, src=0)
    e(0x79, dst=1, src=9, off=56)
    b(0x55, "error", dst=1, imm=0)
    e(0x61, dst=1, src=10, off=-4)
    e(0x07, dst=1, imm=1)
    e(0x7B, dst=9, src=1)
    e(0x85, imm=14)
    e(0x7B, dst=10, src=0, off=-16)
    e(0x7B, dst=9, src=0, off=16)
    e(0x7A, dst=10, off=-24, imm=0)  # original native slot, never caller supplied
    lookup(active_fd, -16)
    b(0x15, "no-native", dst=0, imm=0)
    e(0x79, dst=1, src=0)
    b(0x15, "error", dst=1, imm=0)
    e(0x7B, dst=10, src=1, off=-24)
    e(0x7B, dst=9, src=1, off=8)
    e(0x07, dst=1, imm=-1)
    b(0x35, "error", dst=1, imm=windows.LIMIT)
    e(0x63, dst=10, src=1, off=-4)
    lookup(native_fd, -4)
    b(0x15, "error", dst=0, imm=0)
    e(0x79, dst=1, src=0, off=112)
    b(0x55, "error", dst=1, imm=1)
    e(0x79, dst=1, src=0, off=8)
    e(0x79, dst=2, src=10, off=-16)
    b(0x5D, "error", dst=1, src=2)
    b(0x05, "native-ready")
    p.label("no-native")
    e(0x62, dst=9, off=52, imm=NATIVE_UNMATCHED)
    p.label("native-ready")
    e(0x79, dst=1, src=7, off=40)
    e(0x7B, dst=9, src=1, off=24)  # READ existing clock, never renumber base events.
    e(0x79, dst=8, src=6, off=29 * 8)
    p.read(-32, 8, 8)  # timestamp's saved helper FP; private, discarded
    e(0x79, dst=8, src=10, off=-32)
    b(0x15, "error", dst=8, imm=0)
    e(0xBF, dst=1, src=8)
    e(0x57, dst=1, imm=15)
    b(0x55, "error", dst=1, imm=0)
    p.read(-32, 8, 8, 8)  # helper's saved parent LR, private comparison only
    e(0x79, dst=1, src=10, off=-32)
    p.constant(2, targets[1] + POLL_RETURN)
    b(0x5D, "other-parent", dst=1, src=2)
    if incarnation_maps is None:
        p.read(-32, 8, 8, 24)  # helper-saved caller x20 == expectedFunc
        e(0x61, dst=1, src=10, off=-32)
        e(0x63, dst=9, src=1, off=40)
        e(0x61, dst=1, src=6, off=24 * 8)  # preserved expectedSequence
        e(0x63, dst=9, src=1, off=44)
    else:
        e(0x7B, dst=10, src=8, off=-96)  # fixed helper FP, private scratch only
    e(0x62, dst=9, off=48, imm=1)
    if queue_maps is not None:
        # Exact public R580 compiler ABI: live x22 is 40 here, NOT pRpc.
        # The helper saved poll's original x22 at FP+40. Read only that
        # pointer and OBJRPC.pMessageQueueInfo at +1296. MQI is an opaque
        # private lookup key; never dereference/export it or allocate an ID.
        p.read(-48, 8, 8, 40)
        e(0x79, dst=8, src=10, off=-48)
        p.constant(1, 2**32)
        b(0xAD, "error", dst=8, src=1)
        e(0xBF, dst=1, src=8)
        e(0x57, dst=1, imm=7)
        b(0x55, "error", dst=1, imm=0)
        p.read(-48, 8, 8, 1296)
        e(0x79, dst=1, src=10, off=-48)
        p.constant(2, 2**32)
        b(0xAD, "error", dst=1, src=2)
        e(0x57, dst=1, imm=7)
        b(0x55, "error", dst=1, imm=0)
        lookup(queue_maps[0], -48)
        b(0x15, "error", dst=0, imm=0)
        e(0x79, dst=1, src=0)
        b(0x15, "error", dst=1, imm=0)
        b(0x25, "error", dst=1, imm=LIMIT)
        e(0x7B, dst=10, src=1, off=-56)
        e(0x79, dst=1, src=9)
        e(0x07, dst=1, imm=-1)
        e(0x63, dst=10, src=1, off=-60)
        lookup(queue_maps[1], -60)
        b(0x15, "error", dst=0, imm=0)
        e(0xBF, dst=8, src=0)
        e(0xB7, imm=0)
        e(0x79, dst=1, src=10, off=-56)
        e(0xDB, dst=8, src=1, imm=0xF1)
        b(0x55, "error", dst=0, imm=0)
        if incarnation_maps is not None:
            from gpu_platform_agent.gsp_queue_incarnation_program import stamp

            stamp(p, incarnation_maps, -56, -60, 0, 8, -72)
            # Bracket the expected-response metadata with the SAME life word.
            # A concurrent retirement/rebirth must not assign the new token
            # to metadata sampled in the old incarnation.
            e(0x79, dst=8, src=10, off=-96)
            p.read(-32, 8, 8, 24)
            e(0x61, dst=1, src=10, off=-32)
            e(0x63, dst=9, src=1, off=40)
            e(0x61, dst=1, src=6, off=24 * 8)
            e(0x63, dst=9, src=1, off=44)
            e(0x79, dst=1, src=10, off=-56)
            e(0x07, dst=1, imm=-1)
            e(0x63, dst=10, src=1, off=-72)
            lookup(incarnation_maps[0], -72)
            b(0x15, "error", dst=0, imm=0)
            e(0x79, dst=1, src=0)
            e(0x79, dst=2, src=10, off=-80)
            b(0x5D, "error", dst=1, src=2)
    b(0x05, "parent-ready")
    p.label("other-parent")
    e(0x61, dst=1, src=9, off=52)
    e(0x47, dst=1, imm=PARENT_UNCLASSIFIED)
    e(0x63, dst=9, src=1, off=52)
    # Do NOT read/retain x20/x24 from an unclassified parent (might be pointers).
    p.label("parent-ready")
    e(0x79, dst=1, src=10, off=-24)
    b(0x15, "binding-ready", dst=1, imm=0)
    lookup(active_fd, -16)
    b(0x15, "error", dst=0, imm=0)
    e(0x79, dst=1, src=0)
    e(0x79, dst=2, src=10, off=-24)
    b(0x5D, "error", dst=1, src=2)
    p.label("binding-ready")
    current()
    e(0x79, dst=1, src=7, off=40)
    e(0x7B, dst=9, src=1, off=32)
    e(0x62, dst=10, off=-4, imm=0)
    lookup(state_fd, -4)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=8, src=0)
    e(0x61, dst=1, src=9, off=52)
    b(0x15, "matched", dst=1, imm=0)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=8, src=1, off=16)
    p.label("matched")
    e(0xB7, imm=0)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=9, src=1, off=56, imm=0xF1)
    b(0x55, "error", dst=0, imm=0)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=8, src=1, off=8)
    b(0x05, "exit")
    p.label("error")
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=48, imm=0x40)
    p.label("exit")
    e(0x79, dst=1, src=10, off=-40)
    b(0x15, "return", dst=1, imm=0)
    e(0xB7, dst=1, imm=-1)
    e(0xDB, dst=7, src=1, off=32)
    p.label("return")
    e(0xB7, imm=0)
    e(0x95)
    for index, name, op, dst, src, imm in p.branches:
        p.code[index] = struct.pack("=BBhi", op, dst | src << 4, p.labels[name] - index - 1, imm)
    check(len(p.code) < 512)
    return b"".join(p.code)


@dataclass(frozen=True, repr=False)
class Receipt:
    token: tuple[str, tuple[str, int]]
    invocation: tuple[str, int] | None
    worker: int
    before_clock: int
    after_clock: int
    function: int
    rpc_sequence: int
    poll_parent: bool
    flags: int
    queue: tuple[str, int] | None = None


@dataclass(frozen=True, repr=False)
class Recognition:
    native: joint.Batch = field(repr=False)
    receipts: tuple[Receipt, ...] = field(repr=False)
    matched_pairs: tuple[tuple[tuple[str, tuple[str, int]], tuple[str, int]], ...]
    unresolved: tuple[tuple[str, tuple[str, int]], ...]
    original_source_authenticated: bool = field(default=False, init=False)
    queue_lifetime_proven: bool = field(default=False, init=False)
    firmware_reply_consumed: bool = field(default=False, init=False)
    allocation_parameters_observed: bool = field(default=False, init=False)
    RM_linearization_proven: bool = field(default=False, init=False)
    generation_authority: bool = field(default=False, init=False)
    complete_GPU_inventory: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current, queue_bindings=None, receipt_bindings=None):
    def require(value):
        if not value:
            raise DiagnosticError("gsp-recognition-gap")

    def check_current():
        try:
            value = current()
        except Exception:
            raise DiagnosticError("gsp-recognition-current") from None
        require(type(value) is windows.Scope and value == scope)

    check_current()

    require(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    require(projection["mode"] == MODE)
    frames = projection["frames"]
    require(type(frames) is tuple and len(frames) == 4)
    extra = frames[3]
    require(type(extra) is bytes and len(extra) == 64 + LIMIT * RECORD_BYTES)
    require(extra[:32] == extra[32:64])
    reserved, published, unmatched, padding = struct.unpack_from("<4Q", extra)
    require(reserved == published <= LIMIT and unmatched <= published and padding == 0)
    if receipt_bindings is not None:
        require(type(receipt_bindings) is dict and queue_bindings is not None)
        require(set(receipt_bindings) == {(scope.capture_epoch, i + 1) for i in range(reserved)})
        require(
            all(
                q is None
                or (
                    type(q) is tuple
                    and len(q) == 2
                    and q[0] == scope.capture_epoch
                    and type(q[1]) is int
                    and 0 < q[1] <= LIMIT
                )
                for q in receipt_bindings.values()
            )
        )
    # First three frames are EXACT existing joint projection; same clock is
    # only read by the extra hook. No synthesized old header or event IDs.
    native = joint.decode(
        dict(mode="rm-gsp-call-copies", frames=frames[:3], status=projection["status"]),
        scope,
        current=current,
    )
    pairs = lifetimes.replay(native, queue_bindings=queue_bindings).pairs
    receipts, matched, unresolved, used = [], [], [], set()
    for index in range(reserved):
        row = extra[64 + index * RECORD_BYTES : 64 + (index + 1) * RECORD_BYTES]
        seq, call, worker, before, after, function, rpc, parent, flags, phase = struct.unpack(
            "<5Q4IQ", row
        )
        require(seq == index + 1 and phase == 1 and parent in (0, 1) and flags <= 3)
        require(0 < worker >> 32 < 2**31 and 0 < worker & 0xFFFFFFFF < 2**31)
        require(flags == (0 if parent else PARENT_UNCLASSIFIED) | (0 if call else NATIVE_UNMATCHED))
        require(parent == 1 or function == rpc == 0)
        require(0 <= before <= after <= struct.unpack_from("<Q", frames[0], 32)[0])
        invocation = None
        if call:
            require(call <= len(native.calls))
            original = native.calls[call - 1]
            require(original.worker == worker and original.begin <= before <= after < original.end)
            invocation = original.token
        token = "recognition", (scope.capture_epoch, seq)
        queue = (
            receipt_bindings[(scope.capture_epoch, seq)] if receipt_bindings is not None else None
        )
        if receipt_bindings is not None:
            require(bool(parent) == (queue is not None))
        receipt = Receipt(
            token, invocation, worker, before, after, function, rpc, bool(parent), flags, queue
        )
        receipts.append(receipt)
        candidates = [
            p
            for p in pairs
            if p.invocation == invocation
            and p.function == function
            and p.rpc_sequence == rpc
            and p.worker == worker
            and p.end <= before
            and (receipt_bindings is None or p.queue == queue)
        ]
        if flags or len(candidates) != 1 or candidates[0].reply in used:
            unresolved.append(token)
        else:
            pair = candidates[0]
            used.add(pair.reply)
            matched.append((token, pair.reply))
    require(sum(bool(r.flags) for r in receipts) == unmatched)
    require(extra[64 + reserved * RECORD_BYTES :] == bytes((LIMIT - reserved) * RECORD_BYTES))
    # Missing recognition is explicit too, never "all prior history completed".
    unresolved.extend(("missing-recognition", p.reply) for p in pairs if p.reply not in used)
    check_current()
    return Recognition(native, tuple(receipts), tuple(matched), tuple(unresolved))
