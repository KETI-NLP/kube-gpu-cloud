"""Keep one original kubelet connection open while the CRI server starts."""

import os
import select
import socket
import struct
import time

from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_gpu_host_plan import check

# The HTTP/2 server connection preface is a SETTINGS frame. An empty frame
# preserves default settings and leaves the client's bytes for the gRPC server.
_SETTINGS = b"\0\0\0\x04\0\0\0\0\0"


def connection_pin(channel, kubelet):
    """Confirm the exact existing kubelet kernel peer without reading any RPC."""
    check(type(kubelet) is KernelProcessHandle)
    check(type(channel) is socket.socket and channel.family == socket.AF_UNIX)
    check(channel.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) == socket.SOCK_STREAM)
    check(channel.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN) == 0)
    original = kubelet.original
    peer = struct.unpack("3i", channel.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
    check(peer == (original.pid, original.uid, original.gid))
    fd = channel.getsockopt(socket.SOL_SOCKET, 77)  # SO_PEERPIDFD
    try:
        check(fd >= 0 and not os.get_inheritable(fd))
        with KernelProcessHandle(original, kernel_fd=fd) as held:
            check(held.inspect() == kubelet.inspect())
    finally:
        os.close(fd)
    check(not os.get_blocking(channel.fileno()))
    info = os.fstat(channel.fileno())
    return dict(device=info.st_dev, inode=info.st_ino, mode=info.st_mode)


def accept_startup_connection(listener, kubelet):
    """Send a transport preface to the held replacement once. No CRI traffic."""
    check(not os.get_blocking(listener.fileno()))
    deadline = time.monotonic() + 1
    for _ in range(8):
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not select.select([listener], [], [], remaining)[0]:
            return None
        try:
            connection, _ = listener.accept()
        except BlockingIOError:
            continue
        try:
            connection.setblocking(False)
            connection_pin(connection, kubelet)
        except (ValueError, OSError):
            connection.close()
            continue  # Reject a foreign or expired connection.
        try:
            check(connection.send(_SETTINGS) == len(_SETTINGS))
            return connection
        except BaseException:
            connection.close()
            raise  # An uncertain write cannot be retried.
    return None
