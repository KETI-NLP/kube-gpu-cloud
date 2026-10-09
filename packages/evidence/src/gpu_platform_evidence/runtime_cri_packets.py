"""Bounded whole-CRI metadata framing, not effect/permission/replay authority.

Separate version from legacy GPCRI1 and single-phase GPCRID02. Exact offsets/chunks/nonce; zero-sized
protobuf still has one frame. No IDs, journal, recovery or accounting here.
"""

import struct

from gpu_platform_evidence.node_observation import require
from gpu_platform_evidence.runtime_cri_domains import MAX_PRIMARY_WIRE
from gpu_platform_evidence.runtime_cri_wire import _pool

MAGIC = b"GPCRID05"
HEADER = 33
CHUNK = 16384
METHODS = tuple(
    sorted(
        "/" + service + "/" + method.name
        for service in ("runtime.v1.RuntimeService", "runtime.v1.ImageService")
        for method in _pool.FindServiceByName(service).methods
    )
)
PRIMARY = 5
MERGE = 6
PRIMARY_REPLY = 7
PRIMARY_ABORT = 8
COMPOSED = 9
EVENT_OPEN = 10
EVENT_PENDING = 11
EVENT_REPLY = 12
EVENT_INPUT = 13
EVENT_OPERATION = 255  # Direction-specific control, never a frozen CRI method index.
EVENT_POLL = 0
EVENT_PRIMARY = 1
EVENT_CLOSE = 2


def encode(nonce, code, total, offset, data):
    require(type(nonce) is bytes and len(nonce) == 16)
    require(type(code) is int and 0 <= code <= 255)
    require(type(total) is type(offset) is int and 0 <= offset <= total <= MAX_PRIMARY_WIRE)
    require(type(data) is bytes and len(data) == min(CHUNK, total - offset))
    require(total == 0 or offset < total)
    return MAGIC + nonce + bytes([code]) + struct.pack("!II", total, offset) + data


def decode(raw):
    require(type(raw) is bytes and HEADER <= len(raw) <= HEADER + CHUNK)
    require(raw[:8] == MAGIC)
    nonce, code = raw[8:24], raw[24]
    total, offset = struct.unpack("!II", raw[25:HEADER])
    data = raw[HEADER:]
    require(encode(nonce, code, total, offset, data) == raw)
    return nonce, code, total, offset, data
