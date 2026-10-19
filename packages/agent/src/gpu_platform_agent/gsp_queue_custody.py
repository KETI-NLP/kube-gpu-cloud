"""Capture-local MQI grouping, NOT queue lifetime/reuse/source/physical proof.

The loaded exact-module producer supplies opaque IDs from original copy slots.
Never derive IDs from handles, RPC sequences, worker, address hashes or time.
No private pointer is exported and no across-capture queue epoch is invented.
"""

import struct
from dataclasses import dataclass, field

from gpu_platform_agent import gsp_reply_recognition as reply
from gpu_platform_agent import rm_gsp_rpc_lifetimes as rpc
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError

MODE = "rm-gsp-queue-custody"
LIMIT = 128
FRAME_BYTES = 1040


@dataclass(frozen=True, repr=False)
class Queues:
    recognition: reply.Recognition = field(repr=False)
    bindings: tuple[tuple[tuple[str, int], tuple[str, int]], ...] = field(repr=False)
    lifetimes: rpc.Lifetimes = field(repr=False)
    queue_lifetime_proven: bool = field(default=False, init=False)
    queue_pointer_reuse_excluded: bool = field(default=False, init=False)
    original_source_authenticated: bool = field(default=False, init=False)
    physical_authority: bool = field(default=False, init=False)
    accounting_eligible: bool = field(default=False, init=False)


def decode(projection, scope, *, current):
    def require(value):
        if not value:
            raise DiagnosticError("gsp-queue-gap")

    def check_current():
        try:
            require(current() == scope)
        except Exception:
            raise DiagnosticError("gsp-queue-current") from None

    check_current()
    require(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    require(projection["mode"] == MODE)
    frames = projection["frames"]
    require(type(frames) is tuple and len(frames) == 5)
    raw = frames[4]
    require(type(raw) is bytes and len(raw) == FRAME_BYTES and raw[:8] == raw[8:16])
    (maximum,) = struct.unpack_from("<Q", raw)
    require(maximum <= LIMIT and type(frames[0]) is bytes and len(frames[0]) == 208)
    (copies,) = struct.unpack_from("<Q", frames[0], 56)
    require(copies <= LIMIT)
    ids = struct.unpack_from("<128Q", raw, 16)
    require(all(0 < n <= maximum for n in ids[:copies]))
    require(ids[copies:] == (0,) * (LIMIT - copies))
    bindings = {
        (scope.capture_epoch, i + 1): (scope.capture_epoch, n) for i, n in enumerate(ids[:copies])
    }
    result = reply.decode(
        dict(mode=reply.MODE, frames=frames[:4], status=projection["status"]),
        scope,
        current=current,
        queue_bindings=bindings,
    )
    graph = rpc.replay(result.native, queue_bindings=bindings)
    check_current()
    return Queues(result, tuple(bindings.items()), graph)
