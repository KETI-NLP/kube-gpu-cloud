"""One bounded exchange on the SAME inherited authenticated seqpacket.

Caller owns the existing ingress lock/current guard. Lost fragments are NOT
resumed/replayed. Close all unsolicited rights, never borrow/adopt them.
"""

import array
import os
import socket
import time

from gpu_platform_evidence import runtime_cri_packets as wire

from gpu_platform_agent.runtime_kubelet_outcome import KubeletIngressError


def check(value):
    if not value:
        raise KubeletIngressError()


def receive(channel, deadline):
    nonce = code = total = None
    data = bytearray()
    while True:
        remaining = deadline - time.monotonic()
        check(remaining > 0)
        channel.settimeout(remaining)
        raw, ancillary, flags, _ = channel.recvmsg(
            wire.HEADER + wire.CHUNK + 1,
            socket.CMSG_SPACE(16 * array.array("i").itemsize),
            socket.MSG_CMSG_CLOEXEC,
        )
        for level, kind, value in ancillary:
            if (level, kind) == (socket.SOL_SOCKET, socket.SCM_RIGHTS):
                rights = array.array("i")
                rights.frombytes(value[: len(value) // rights.itemsize * rights.itemsize])
                for fd in rights:
                    # All descriptors originate in this received message only.
                    os.close(fd)
        check(not ancillary and not flags & (socket.MSG_TRUNC | socket.MSG_CTRUNC))
        latest, status, size, offset, part = wire.decode(raw)
        if nonce is None:
            nonce, code, total = latest, status, size
        check((nonce, code, total, len(data)) == (latest, status, size, offset))
        data.extend(part)
        if len(data) == total:
            return nonce, code, bytes(data)


def send(channel, nonce, code, data, deadline):
    check(type(data) is bytes and len(data) <= wire.MAX_PRIMARY_WIRE)
    for offset in range(0, max(1, len(data)), wire.CHUNK):
        remaining = deadline - time.monotonic()
        check(remaining > 0)
        channel.settimeout(remaining)
        frame = wire.encode(nonce, code, len(data), offset, data[offset : offset + wire.CHUNK])
        check(channel.sendmsg([frame]) == len(frame))
