"""Existing bounded scheduler for installation-owned private mTLS control.

No bind/listen/discovery, credentials, peer grants, source/Node restoration or
native effects. Installation retains the original socket and must keep the
original service/Node alive until run(stop) has drained ALL accepted handlers.
"""

import fcntl
import os
import socket

from gpu_platform_agent.runtime_control_transport import RuntimeControlServer, check, context_valid
from gpu_platform_agent.runtime_cri_owner import _ListenerOwner


class RuntimeControlOwner(_ListenerOwner):
    def __init__(self, listener, server, *, workers=4):
        check(type(self) is RuntimeControlOwner and type(server) is RuntimeControlServer)
        check(
            type(listener) is socket.socket and listener.family in {socket.AF_INET, socket.AF_INET6}
        )
        check(listener.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) == socket.SOCK_STREAM)
        check(listener.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN) == 1)
        check(fcntl.fcntl(listener.fileno(), fcntl.F_GETFL) & os.O_NONBLOCK)
        context_valid(server.context, server=True)
        self.family, self.address = listener.family, listener.getsockname()
        self.server_pin, self.node_pin = server, server.node
        self.context_pin, self.authorize_pin = server.context, server.authorize
        self.target_pin = server.target_sha256, server.custody_sha256
        self._retain_listener(listener, server=server, workers=workers)

    def _current(self):
        # Transport identity ONLY. Never take creator/execution/journal locks
        # in idle accept polling; every request still rechecks current scope.
        check(os.getpid() == self.owner_pid and not self.closed)
        check(type(self) is RuntimeControlOwner and self.server is self.server_pin)
        check(self.server.node is self.node_pin and self.server.context is self.context_pin)
        check(self.server.authorize is self.authorize_pin)
        check((self.server.target_sha256, self.server.custody_sha256) == self.target_pin)
        context_valid(self.server.context, server=True)
        check(self._identity(self.channel) == self.listener_identity)
        check(self.channel.family == self.family and self.channel.getsockname() == self.address)
        check(self.channel.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) == socket.SOCK_STREAM)
        check(self.channel.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN) == 1)
        check(fcntl.fcntl(self.channel.fileno(), fcntl.F_GETFL) & os.O_NONBLOCK)
