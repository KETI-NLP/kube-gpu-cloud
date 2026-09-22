"""Bounded NRI multiplex + unary ttrpc codec, using unmodified pinned descriptors."""

import struct
from dataclasses import dataclass
from importlib.resources import files

from google.protobuf import descriptor_pb2, descriptor_pool, message_factory
from google.protobuf.message import DecodeError

MAX_MESSAGE = 4 * 1024 * 1024
MAX_MUX = MAX_MESSAGE + 10
MAX_BUFFER = 3 * MAX_MUX
PLUGIN = 1
RUNTIME = 2
_pool = descriptor_pool.DescriptorPool()
_descriptors = descriptor_pb2.FileDescriptorSet.FromString(
    files("gpu_platform_evidence.proto").joinpath("nri/nri.pb").read_bytes()
)
for _file in _descriptors.file:
    _pool.Add(_file)


def require(condition: bool, reason: str) -> None:
    if not condition:
        raise ValueError(reason)


def message(name: str):
    if "." not in name:
        name = "nri.pkg.api.v1alpha1." + name
    return message_factory.GetMessageClass(_pool.FindMessageTypeByName(name))


def decode(name: str, raw: bytes):
    require(type(raw) is bytes and len(raw) <= MAX_MESSAGE, "MessageLimit")
    try:
        value = message(name).FromString(raw)
    except DecodeError:
        raise ValueError("InvalidProtobuf") from None
    # Unknown wire fields are deliberately discarded, never persisted as observations.
    value.DiscardUnknownFields()
    return value


@dataclass(frozen=True)
class Frame:
    channel: int
    stream: int
    kind: int
    payload: bytes


def pack(frame: Frame) -> bytes:
    require(frame.channel in (PLUGIN, RUNTIME), "InvalidChannel")
    require(
        type(frame.stream) is int and 0 < frame.stream < 2**32 and frame.stream % 2 == 1,
        "InvalidStream",
    )
    require(frame.kind in (1, 2), "UnaryOnly")
    require(type(frame.payload) is bytes and len(frame.payload) <= MAX_MESSAGE, "MessageLimit")
    rpc = struct.pack(">IIBB", len(frame.payload), frame.stream, frame.kind, 0) + frame.payload
    return struct.pack(">II", frame.channel, len(rpc)) + rpc


class Decoder:
    """One ttrpc stream per logical channel; mux chunks need not align with RPC frames."""

    def __init__(self):
        self.trunk = bytearray()
        self.channels = {PLUGIN: bytearray(), RUNTIME: bytearray()}
        self.failed = False

    @property
    def partial(self) -> bool:
        """Whether an incomplete mux or RPC frame is awaiting more bytes."""
        return bool(self.trunk) or any(self.channels.values())

    def feed(self, data: bytes) -> list[Frame]:
        require(not self.failed, "DecoderClosed")
        try:
            require(type(data) is bytes and len(data) <= MAX_MUX + 8, "InputLimit")
            self.trunk.extend(data)
            require(
                len(self.trunk) + sum(map(len, self.channels.values())) <= MAX_BUFFER, "BufferLimit"
            )
            frames = []
            while len(self.trunk) >= 8:
                channel, length = struct.unpack_from(">II", self.trunk)
                require(channel in self.channels and length <= MAX_MUX, "InvalidMuxHeader")
                if len(self.trunk) < 8 + length:
                    break
                buffer = self.channels[channel]
                buffer.extend(self.trunk[8 : 8 + length])
                del self.trunk[: 8 + length]
                while len(buffer) >= 10:
                    size, stream, kind, flags = struct.unpack_from(">IIBB", buffer)
                    require(size <= MAX_MESSAGE, "MessageLimit")
                    require(
                        stream > 0 and stream % 2 == 1 and kind in (1, 2) and flags == 0,
                        "InvalidUnaryHeader",
                    )
                    if len(buffer) < 10 + size:
                        break
                    frames.append(Frame(channel, stream, kind, bytes(buffer[10 : 10 + size])))
                    del buffer[: 10 + size]
                    require(len(frames) <= 64, "FrameBatchLimit")
                require(len(buffer) <= MAX_MUX, "ChannelBufferLimit")
            return frames
        except ValueError:
            self.failed = True
            self.trunk.clear()
            for buffer in self.channels.values():
                buffer.clear()
            raise

    def eof(self) -> None:
        partial = self.partial
        self.failed = True
        self.trunk.clear()
        for buffer in self.channels.values():
            buffer.clear()
        if partial:
            raise ValueError("TruncatedFrame")
