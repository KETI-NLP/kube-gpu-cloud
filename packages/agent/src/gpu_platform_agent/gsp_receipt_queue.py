"""Direct expected-response MQI binding; NOT queue lifetime/physical authority."""

import struct

from gpu_platform_agent import gsp_queue_custody as queues
from gpu_platform_agent import gsp_reply_recognition as reply
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError

MODE = "rm-gsp-receipt-queue"
FRAME_BYTES = 1024


def decode(projection, scope, *, current):
    def require(value):
        if not value:
            raise DiagnosticError("gsp-receipt-queue-gap")

    require(type(projection) is dict and set(projection) == {"mode", "frames", "status"})
    require(projection["mode"] == MODE)
    frames = projection["frames"]
    require(type(frames) is tuple and len(frames) == 6)
    require(type(frames[5]) is bytes and len(frames[5]) == FRAME_BYTES)
    # Reuse all original copy/queue/current checks; old signed frames unchanged.
    prior = queues.decode(
        dict(mode=queues.MODE, frames=frames[:5], status=projection["status"]),
        scope,
        current=current,
    )
    ids = struct.unpack("<128Q", frames[5])
    count = len(prior.recognition.receipts)
    maximum = struct.unpack_from("<Q", frames[4])[0]
    require(all(n <= maximum for n in ids[:count]))
    require(ids[count:] == (0,) * (queues.LIMIT - count))
    bindings = {
        (scope.capture_epoch, i + 1): (scope.capture_epoch, n) if n else None
        for i, n in enumerate(ids[:count])
    }
    result = reply.decode(
        dict(mode=reply.MODE, frames=frames[:4], status=projection["status"]),
        scope,
        current=current,
        queue_bindings=dict(prior.bindings),
        receipt_bindings=bindings,
    )
    return queues.Queues(result, prior.bindings, prior.lifetimes)
