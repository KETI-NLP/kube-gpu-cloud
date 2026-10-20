"""Original copy/CPU-receipt MQI bindings; observed keys are NOT born queues.

Only private MQI keys, fixed public compiler frames and existing task/native
maps. Never export pointers, read parameters or alter the native/copy clock.
"""

from gpu_platform_agent import gsp_reply_recognition as recognition
from gpu_platform_agent import rm_control_copy_program as copy
from gpu_platform_agent.rm_gsp_call_copies import _queue_identity
from gpu_platform_agent.rm_task_generations_program import current_task, native_slot
from gpu_platform_agent.runtime_rm_cleanup_probe import check

UNBOUND_LIMIT, UNBOUND_BYTES = 512, 8
COMPACT_UNBOUND_LIMIT, COMPACT_UNBOUND_BYTES = 1024, 4
RECEIPT_LIMIT, RECEIPT_BYTES = 128, 24
UNBOUND_RECEIPT, OTHER_PARENT = 4, 8


def lookup(p, fd, at=-4):
    p.map(fd)
    p.address(2, at)
    p.emit(0x85, imm=1)


def existing_queue(p, identities):
    """r1 private MQI -> -440 ordinal, lookup ONLY, no late ID creation."""
    e, b = p.emit, p.branch
    p.constant(2, 2**32)
    b(0xAD, "error", dst=1, src=2)
    e(0x7B, dst=10, src=1, off=-240)
    e(0x57, dst=1, imm=7)
    b(0x55, "error", dst=1, imm=0)
    lookup(p, identities, -240)
    b(0x15, "error", dst=0, imm=0)
    e(0x79, dst=1, src=0)
    b(0x15, "error", dst=1, imm=0)
    b(0x25, "error", dst=1, imm=128)
    e(0x7B, dst=10, src=1, off=-440)


def select_queue(p, maps, *, create):
    e, b = p.emit, p.branch
    e(0x61, dst=1, src=10, off=-392)
    e(0x57, dst=1, imm=3)
    b(0x15, "binding-tx", dst=1, imm=copy.TX)
    e(0x79, dst=1, src=6, off=21 * 8)
    b(0x05, "binding-selected")
    p.label("binding-tx")
    e(0x79, dst=1, src=6, off=20 * 8)
    p.label("binding-selected")
    if create:
        _queue_identity(p, *maps[:2])
        e(0x79, dst=1, src=10, off=-248)
        e(0x7B, dst=10, src=1, off=-440)
    else:
        existing_queue(p, maps[1])


def stamp_copy(p, fd, *, entry):
    """One u32 holds two bounded u8 ordinals; CAS before/after, no overwrite."""
    e, b = p.emit, p.branch
    lookup(p, fd)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=3, src=0)
    e(0x79, dst=1, src=10, off=-440)
    if entry:
        e(0xB7, imm=0)
        e(0xC3, dst=3, src=1, imm=0xF1)
        b(0x55, "error", dst=0, imm=0)
    else:
        e(0x61, dst=2, src=3)
        b(0x5D, "error", dst=1, src=2)  # only the same unmodified first ordinal
        e(0x67, dst=1, imm=8)
        e(0x0F, dst=1, src=2)
        e(0xBF, dst=0, src=2)
        e(0xC3, dst=3, src=1, imm=0xF1)
        b(0x5D, "error", dst=0, src=2)


def unbound_value(p, *, compact=False):
    """r9 owned eight-byte slot; task identity already checked in original maps."""
    e = p.emit
    if compact:
        # Exact task[1..256], kind{1,2,4,8}, qid[0..128]. No truncation,
        # dictionary/eviction or omitted events: all fields fit in 21 bits.
        b = p.branch
        e(0x61, dst=1, src=10, off=-360)
        b(0x15, "error", dst=1, imm=0)
        b(0x25, "error", dst=1, imm=256)
        e(0x79, dst=2, src=10, off=-440)
        b(0x25, "error", dst=2, imm=128)
        e(0x67, dst=2, imm=13)
        e(0x0F, dst=1, src=2)
        e(0x61, dst=2, src=10, off=-392)
        e(0x67, dst=2, imm=9)
        e(0x0F, dst=1, src=2)
        e(0x63, dst=9, src=1)
        return
    e(0x61, dst=1, src=10, off=-360)
    e(0x63, dst=9, src=1)
    e(0x79, dst=1, src=10, off=-440)
    e(0x67, dst=1, imm=8)
    e(0x61, dst=2, src=10, off=-392)
    e(0x0F, dst=1, src=2)
    e(0x63, dst=9, src=1, off=4)


def receipt(
    scope, native, tasks, copy_state, unbound, identities, state, records, targets, *, compact=False
):
    check(type(compact) is bool)
    fds = (*native, *tasks, copy_state, unbound, identities, state, records)
    check(len(set(fds)) == len(fds) and all(type(f) is int and 0 <= f < 2**31 for f in fds))
    check(type(targets) is tuple and len(targets) == len(set(targets)) == 3)
    check(all(type(v) is int and 2**32 <= v < 2**64 - 2048 and v % 4 == 0 for v in targets))
    p = copy._Copy((scope, *native, tasks[2]))
    p.copy_errors = []
    e, b = p.emit, p.branch

    def read(at, offset=0):
        p.address(1, at)
        e(0xB7, dst=2, imm=8)
        e(0xBF, dst=3, src=8)
        if offset:
            e(0x07, dst=3, imm=offset)
        e(0x85, imm=113)
        b(0x55, "error", dst=0, imm=0)

    def pointer():
        p.constant(1, 2**32)
        b(0xAD, "error", dst=8, src=1)
        e(0xBF, dst=1, src=8)
        e(0x57, dst=1, imm=15)
        b(0x55, "error", dst=1, imm=0)

    def bind(*, initial):
        p.invocation(entry=True, memory_class=None)
        for at, saved in ((-56, -336), (-48, -344)):
            e(0x79, dst=1, src=10, off=at)
            if initial:
                e(0x7B, dst=10, src=1, off=saved)
            else:
                e(0x79, dst=2, src=10, off=saved)
                b(0x5D, "error", dst=1, src=2)
        e(0x79, dst=1, src=10, off=-336)
        e(0x07, dst=1, imm=-1)
        e(0x63, dst=10, src=1, off=-4)
        native_slot(p, tasks, False)

    def recheck():
        e(0x79, dst=1, src=10, off=-336)
        b(0x55, "recheck-bound", dst=1, imm=0)
        lookup(p, native[2], -352)
        b(0x55, "error", dst=0, imm=0)  # never late-adopt an interrupt's call
        b(0x05, "rechecked")
        p.label("recheck-bound")
        bind(initial=False)
        p.label("rechecked")
        p.guard("error")

    e(0xBF, dst=6, src=1)
    e(0x62, dst=10, off=-4, imm=0)
    p.callback_init()
    p.admit()
    e(0xB7, dst=1, imm=scope.level)
    e(0x85, imm=123)
    p.constant(1, scope.group_id)
    b(0x5D, "exit", dst=0, src=1)
    e(0x79, dst=1, src=6, off=240)
    p.constant(2, targets[2] + recognition.TIMESTAMP_RETURN)
    b(0x5D, "exit", dst=1, src=2)
    e(0x79, dst=8, src=6, off=232)
    pointer()
    read(-32, 8)
    e(0x79, dst=1, src=10, off=-32)
    p.constant(2, targets[0] + recognition.HELPER_RETURN)
    b(0x5D, "exit", dst=1, src=2)
    current_task(p, tasks, incarnations=True, missing="error")
    e(0x61, dst=1, src=10, off=-224)
    e(0x7B, dst=10, src=1, off=-360)
    e(0x85, imm=14)
    e(0x7B, dst=10, src=0, off=-352)
    e(0x7A, dst=10, off=-336, imm=0)
    lookup(p, native[2], -352)
    b(0x15, "native-ready", dst=0, imm=0)
    bind(initial=True)
    p.label("native-ready")
    e(0x79, dst=8, src=6, off=232)
    read(-32)
    e(0x79, dst=8, src=10, off=-32)
    pointer()
    e(0x7B, dst=10, src=8, off=-456)
    read(-32, 8)
    e(0x79, dst=1, src=10, off=-32)
    p.constant(2, targets[1] + recognition.POLL_RETURN)
    e(0x7A, dst=10, off=-440, imm=0)
    e(0x7A, dst=10, off=-392, imm=OTHER_PARENT)
    b(0x5D, "unbound", dst=1, src=2)
    read(-48, 40)  # helper-saved pRpc, not live x22 (which is 40)
    e(0x79, dst=8, src=10, off=-48)
    p.constant(1, 2**32)
    b(0xAD, "error", dst=8, src=1)
    e(0xBF, dst=1, src=8)
    e(0x57, dst=1, imm=7)
    b(0x55, "error", dst=1, imm=0)
    read(-48, 1296)  # ONE public MQI pointer field, never MQI contents
    e(0x79, dst=1, src=10, off=-48)
    existing_queue(p, identities)
    e(0x7A, dst=10, off=-392, imm=UNBOUND_RECEIPT)
    e(0x79, dst=1, src=10, off=-336)
    b(0x15, "unbound", dst=1, imm=0)
    e(0x62, dst=10, off=-4, imm=0)
    lookup(p, copy_state)
    b(0x15, "error", dst=0, imm=0)
    e(0x79, dst=1, src=0, off=24)
    b(0x25, "error", dst=1, imm=2 * copy.LIMIT)
    e(0x7B, dst=10, src=1, off=-448)
    e(0x79, dst=8, src=10, off=-456)
    read(-464, 24)  # exact saved uint32 expected function
    e(0x61, dst=1, src=6, off=192)  # preserved uint32 expected RPC sequence
    e(0x7B, dst=10, src=1, off=-472)
    e(0x62, dst=10, off=-4, imm=0)
    lookup(p, state)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=7, src=0)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, imm=1)
    b(0x35, "error", dst=1, imm=RECEIPT_LIMIT)
    e(0x63, dst=10, src=1, off=-4)
    lookup(p, records)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=9, src=0)
    for at in (0, 8, 16):
        e(0x79, dst=1, src=9, off=at)
        b(0x55, "error", dst=1, imm=0)
    recheck()
    for at, saved in ((4, -336), (8, -360), (12, -464), (16, -472)):
        e(0x61, dst=1, src=10, off=saved)
        e(0x63, dst=9, src=1, off=at)
    e(0x62, dst=10, off=-4, imm=0)
    lookup(p, copy_state)
    b(0x15, "error", dst=0, imm=0)
    e(0x79, dst=1, src=0, off=24)
    b(0x25, "error", dst=1, imm=2 * copy.LIMIT)
    e(0x67, dst=1, imm=16)
    e(0x79, dst=2, src=10, off=-448)
    e(0x0F, dst=1, src=2)
    e(0x63, dst=9, src=1)
    e(0x79, dst=1, src=10, off=-440)
    e(0x07, dst=1, imm=1 << 16)
    e(0xB7, imm=0)
    e(0xC3, dst=9, src=1, off=20, imm=0xF1)
    b(0x55, "error", dst=0, imm=0)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=7, src=1, off=8)
    b(0x05, "exit")
    p.label("unbound")
    # No private expected function/sequence is read from an unknown parent.
    # A native-unmatched poll is retained as an obligation, not a completion.
    e(0x79, dst=1, src=10, off=-336)
    b(0x15, "unbound-no-native", dst=1, imm=0)
    bind(initial=False)
    b(0x05, "unbound-current")
    p.label("unbound-no-native")
    lookup(p, native[2], -352)
    b(0x55, "error", dst=0, imm=0)
    p.label("unbound-current")
    p.guard("error")
    e(0x62, dst=10, off=-4, imm=0)
    lookup(p, copy_state)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=8, src=0)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=8, src=1, off=56, imm=1)
    b(0x35, "error", dst=1, imm=COMPACT_UNBOUND_LIMIT if compact else UNBOUND_LIMIT)
    e(0x63, dst=10, src=1, off=-4)
    lookup(p, unbound)
    b(0x15, "error", dst=0, imm=0)
    e(0xBF, dst=9, src=0)
    e(0x61 if compact else 0x79, dst=1, src=9)
    b(0x55, "error", dst=1, imm=0)
    unbound_value(p, compact=compact)
    e(0x62, dst=10, off=-4, imm=0)
    lookup(p, state)
    b(0x15, "error", dst=0, imm=0)
    e(0xB7, dst=1, imm=1)
    e(0xDB, dst=0, src=1, off=16)
    return copy.finish(p, copy_state, "receipt")
