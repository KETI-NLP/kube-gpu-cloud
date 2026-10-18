"""Fixed map -> bounded raw wire/capture context, BEFORE RPC interpretation.

No I/O, checksum/RPC decode, key/source or authority. Pending pointers, function
bases, private map stamps and map hashes NEVER leave this projection.
"""

import struct

from gpu_platform_agent import gsp_allocation_origin as origin
from gpu_platform_agent import gsp_free_copy_program as free
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError


def project(seed, raw):
    if type(seed) is origin.Scope:
        mode, size, workers = "allocation-request", origin.STATE_BYTES, origin.WORKER
        stamp = origin._stamp(seed)
        spans = ((origin.ENTRY, origin.COPIED), (origin.COPIED, origin.WORKER))
        comparison = spans
        count = 1
    elif type(seed) is free.Seed:
        mode, size, workers = "free-copies", free.STATE_BYTES, free.WORKERS
        stamp = free._stamp(seed)
        spans = ((free.TX, free.RX), (free.RX, free.FRAME_END))
        comparison = ((free.ENTRY, free.TX), (free.RX, free.FRAME_END))
        count = 2
    else:
        raise DiagnosticError("raw-projection-seed")
    if type(raw) is not bytes or len(raw) != size:
        raise DiagnosticError("raw-projection-shape")
    last = raw[slice(*comparison[0])] == raw[slice(*comparison[1])]
    epoch, armed, phase, depth, workspace, destination, errors, active = struct.unpack_from(
        "<8Q", raw
    )
    ids = list(struct.unpack_from("<" + "Q" * count, raw, workers))
    # Only closed nonpointer scalar ranges; malformed map words cannot become
    # exported worker IDs/phase/error numbers. RPC content remains uninterpreted.
    if not (
        phase <= 4
        and depth <= 8
        and errors <= 1
        and all(
            (w >> 32) < 2**31
            and (w & 0xFFFFFFFF) < 2**31
            and (w == 0 or w >> 32 > 0 and w & 0xFFFFFFFF > 0)
            for w in ids
        )
    ):
        raise DiagnosticError("raw-projection-context")
    return dict(
        mode=mode,
        frames=tuple(raw[a:b] for a, b in spans),
        status=dict(
            scope_matches=epoch == seed.epoch and raw[64:96] == stamp,
            armed=armed == 1,
            phase=phase,
            depth=depth,
            errors=errors,
            pending_fields_clear=workspace == destination == active == 0,
            last_copy_matches=last,
            worker_ids=ids,
        ),
    )
