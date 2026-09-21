"""Test-only PostgreSQL SSLRequest terminator to an owner-only local Unix socket.

Used because pgserver's bundled PostgreSQL lacks OpenSSL. Never forwards a plaintext
startup, changes authentication, or exposes a TCP plaintext database endpoint.
"""

import select
import socket
import socketserver
import ssl
import struct
import threading
import time


class DatabaseTLS:
    def __init__(self, address, unix_socket, cert, key, allowed, *, lifetime=900):
        self.events: list[dict] = []
        self.context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.context.minimum_version = ssl.TLSVersion.TLSv1_2
        self.context.load_cert_chain(cert, key)
        self.deadline = time.monotonic() + lifetime
        self.closed = threading.Event()
        self.connections: set[socket.socket] = set()
        self.lock = threading.Lock()
        self.slots = threading.BoundedSemaphore(32)
        outer = self

        class Handler(socketserver.BaseRequestHandler):
            def handle(self):
                if self.client_address[0] not in allowed or not outer.slots.acquire(blocking=False):
                    return
                peer = self.request
                upstream = None
                try:
                    peer.settimeout(5)
                    packet = b""
                    while len(packet) < 8:
                        data = peer.recv(8 - len(packet))
                        if not data:
                            return
                        packet += data
                    if packet != struct.pack("!II", 8, 80877103):
                        return
                    peer.sendall(b"S")
                    peer = outer.context.wrap_socket(peer, server_side=True)
                    upstream = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
                    upstream.settimeout(5)
                    upstream.connect(str(unix_socket))
                    cipher = peer.cipher()
                    assert cipher is not None
                    with outer.lock:
                        outer.connections.update((peer, upstream))
                        outer.events.append(
                            {
                                "peer": self.client_address[0],
                                "tls": peer.version(),
                                "cipher": cipher[0],
                            }
                        )
                    while not outer.closed.is_set() and time.monotonic() < outer.deadline:
                        readable = (
                            [peer]
                            if peer.pending()
                            else select.select([peer, upstream], [], [], 0.5)[0]
                        )
                        for source in readable:
                            data = source.recv(65536)
                            if not data:
                                return
                            (upstream if source is peer else peer).sendall(data)
                except (OSError, ssl.SSLError):
                    pass
                finally:
                    with outer.lock:
                        outer.connections.discard(peer)
                        outer.connections.discard(upstream)
                    peer.close()
                    if upstream:
                        upstream.close()
                    outer.slots.release()

        class Server(socketserver.ThreadingTCPServer):
            daemon_threads = True
            allow_reuse_address = False

        self.server = Server((address, 0), Handler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(
            target=self.server.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True
        )
        self.thread.start()

    def close(self):
        self.closed.set()
        self.server.shutdown()
        self.server.server_close()
        with self.lock:
            for peer in self.connections:
                try:
                    peer.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
        self.thread.join(5)
