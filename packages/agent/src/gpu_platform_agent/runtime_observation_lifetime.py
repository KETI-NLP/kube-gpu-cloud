"""Opt-in original execution control lifetime; no listener or authority creation.

The private installation delegates ONE certificate to its existing central
operator reader. Certificate membership alone never grants observation scope.
The inherited listener remains installer-owned; only duplicates are closed.
"""

import fcntl
import hashlib
import json
import os
import socket
import ssl
import threading
from contextlib import ExitStack

from gpu_platform_evidence import canonical
from gpu_platform_evidence.node_observation import sha, shape

from gpu_platform_agent.runtime_control_transport import OBSERVATION_REFERENCE, check, context_valid
from gpu_platform_agent.runtime_daemon_process import _sealed_config
from gpu_platform_agent.scoped_runc import file_bytes, opened, path_parts

PROFILE = "gpu-platform-original-observation-control/v1"


def inputs(value, *, operating=False):
    """Pure closed installation declaration, not caller/RPC policy discovery."""
    value = json.loads(canonical(value))
    shape(value, "profile listener ca certificate key peer_sha256 workers")
    from gpu_platform_agent.runtime_operating_control import PROFILE as OPERATING

    check(type(operating) is bool)
    check(value["profile"] == (OPERATING if operating else PROFILE))
    sha(value["peer_sha256"])
    check(type(value["workers"]) is int and 1 <= value["workers"] <= 32)
    listener = value["listener"]
    shape(listener, "fd device inode address")
    check(type(listener["fd"]) is int and listener["fd"] > 2)
    for name in ("device", "inode"):
        check(type(listener[name]) is int and listener[name] >= 0)
    address = listener["address"]
    check(type(address) is list and len(address) in {2, 4})
    check(type(address[0]) is str and address[0] and "\0" not in address[0])
    check(type(address[1]) is int and 0 < address[1] < 65536)
    check(all(type(v) is int and v >= 0 for v in address[2:]))
    if operating:
        check(len(address) == 2 and address[0] == "127.0.0.1")
    for name in ("ca", "certificate", "key"):
        shape(value[name], "path sha256")
        path_parts(value[name]["path"])
        sha(value[name]["sha256"])
    return value


def _context(value, *, server=True):
    # Load the exact hash-checked private bytes through sealed FDs, never a
    # second mutable pathname lookup or a temporary plaintext key on disk.
    with ExitStack() as stack:
        descriptors = {}
        for name in ("ca", "certificate", "key"):
            declared = value[name]
            with opened(declared["path"], directory=False) as fd:
                raw = file_bytes(fd, 65536)
            check(hashlib.sha256(raw).hexdigest() == declared["sha256"])
            descriptors[name] = stack.enter_context(_sealed_config(raw))
        check(type(server) is bool)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER if server else ssl.PROTOCOL_TLS_CLIENT)
        context.minimum_version = ssl.TLSVersion.TLSv1_3
        context.verify_mode = ssl.CERT_REQUIRED
        if server:
            context.num_tickets = 0
        paths = {name: "/proc/self/fd/" + str(fd) for name, fd in descriptors.items()}
        context.load_verify_locations(paths["ca"])
        # An encrypted key is rejected without an interactive password prompt.
        context.load_cert_chain(paths["certificate"], paths["key"], password=lambda: b"")
        context_valid(context, server=server)
        return context


def retain_installation(stack, execution, custody):
    """Existing first-start custody + duplicate, never a new listener/source.

    Caller has already checked original installer/primary/kubelet identities.
    The caller's ExitStack retains partial setup BEFORE opening any new FD.
    TLS paths stay in its existing custody, including across the child gate.
    """
    if not ({"observation_control", "operating_control"} & execution.keys()):
        return None
    from gpu_platform_agent.runtime_host_owned_command import _Custody

    check(type(stack) is ExitStack and type(custody) is _Custody)
    check(not ({"observation_control", "operating_control"} <= execution.keys()))
    operating = "operating_control" in execution
    if operating:
        from gpu_platform_agent.runtime_operating_control import opt_in

        check(opt_in(execution))
    value = inputs(
        execution["operating_control" if operating else "observation_control"], operating=operating
    )
    custody.current()
    for name in ("ca", "certificate", "key"):
        declared = value[name]
        known = [row for row in custody.files if row[0] == declared["path"]]
        if known:
            # current() freshly checks these SAME files. Repeated preflight
            # must not accumulate three more held descriptors on every check.
            check(all(row[5] == declared["sha256"] for row in known))
        else:
            raw = custody.retain(declared["path"], 65536)
            check(hashlib.sha256(raw).hexdigest() == declared["sha256"])
    retained = OriginalObservationLifetime(value, operating=operating)
    stack.callback(retained.close)
    retained.open()
    custody.current()
    retained.current()
    return retained


class OriginalObservationLifetime:
    """Retain before partial startup; drain BEFORE execution/service cleanup.

    No rebind, automatic worker restart, command replay, credential replacement,
    release fact or accounting. A blocked accepted request keeps the SAME
    process and original custody alive rather than timing out into cleanup.
    """

    def __init__(self, value, *, operating=False):
        self.value = inputs(value, operating=operating)
        self.operating = self.operating_pin = operating
        self.raw = canonical(self.value)
        self.pid = os.getpid()
        self.listener = self.context = self.owner = self.thread = None
        self.listener_pin = self.context_pin = None
        self.owner_pin = self.thread_pin = None
        self.stop = threading.Event()
        self.failed = self.attempted = self.closed = False

    def open(self):
        check(os.getpid() == self.pid and not self.attempted and not self.closed)
        self.attempted = True  # Partial setup is retained, never reopened.
        try:
            fd = os.dup(self.value["listener"]["fd"])
            try:
                # fileno alone reports blocking=True even for O_NONBLOCK.
                # A later socket.dup() then clears the shared OFD flag. Set
                # Python's metadata without changing the inherited FD flags.
                self.listener = socket.socket(
                    type=socket.SOCK_STREAM | socket.SOCK_NONBLOCK, fileno=fd
                )
            except Exception:
                os.close(fd)
                raise
            self.listener_pin = self.listener
            self._listener_current()
            self.context = self.context_pin = _context(self.value)
        except Exception:
            self.failed = True
            raise

    def relocate(self, execution, fd):
        """Write the child descriptor number into the retained control declaration."""
        self.current()
        name = "operating_control" if self.operating else "observation_control"
        check(type(fd) is int and fd > 2)
        control = execution.get(name)
        check(type(control) is dict and canonical(control) == self.raw)
        control["listener"]["fd"] = fd

    def _listener_current(self):
        check(os.getpid() == self.pid and not self.closed and canonical(self.value) == self.raw)
        check(self.operating is self.operating_pin)
        check(self.listener is not None)
        assert self.listener is not None
        check(self.listener is self.listener_pin)
        info = os.fstat(self.listener.fileno())
        expected = self.value["listener"]
        check((info.st_dev, info.st_ino) == (expected["device"], expected["inode"]))
        check(self.listener.family in {socket.AF_INET, socket.AF_INET6})
        check(self.listener.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) == socket.SOCK_STREAM)
        check(self.listener.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN) == 1)
        check(fcntl.fcntl(self.listener.fileno(), fcntl.F_GETFL) & os.O_NONBLOCK)
        check(list(self.listener.getsockname()) == expected["address"])

    def start(self, service, remote):
        from gpu_platform_agent.runtime_gpu_host_service import OriginalGPUHostService
        from gpu_platform_agent.runtime_permission_reader import CentralRuntimePermissions

        self._listener_current()
        check(self.context is self.context_pin)
        context_valid(self.context, server=True)
        check(not self.failed and self.owner is None and type(service) is OriginalGPUHostService)
        with service.lease.owner.metadata:
            node, _ = service._observation_node()
            permissions = node.handler.authority.current_reader
            check(type(permissions) is CentralRuntimePermissions and permissions.remote is remote)
            original_peer = permissions.peer_sha256  # CRI actor digest, NOT certificate DER.

            def authorize(peer, target, custody, operation):
                self._listener_current()
                check(peer == self.value["peer_sha256"])
                from gpu_platform_agent.runtime_operating_control import (
                    OPERATIONS,
                    permission_operation,
                )

                check(
                    operation
                    in (
                        OPERATIONS
                        if self.operating
                        else {
                            OBSERVATION_REFERENCE,
                            "rm-history-finish-exited",
                            "observation-flush",
                        }
                    )
                )
                check(node.handler.authority.current_reader is permissions)
                check(permissions.remote is remote and permissions.peer_sha256 == original_peer)
                # Explicit installer delegation to the SAME current operator.
                # Native cleanup keeps its exact operation; metadata reuses
                # state/Owned. No Create/Start or physical backend delegation.
                # Fresh nonce/current operator checks, never a cached grant.
                permissions.authorize(
                    original_peer,
                    target,
                    custody,
                    permission_operation(operation) if self.operating else "state",
                )

            options = dict(authorize=authorize, workers=self.value["workers"])
            if self.operating:
                options["operating"] = True
            self.owner = self.owner_pin = service.observation_owner(
                self.listener, self.context, **options
            )
        self.thread = self.thread_pin = threading.Thread(target=self._serve, daemon=False)
        self.thread.start()
        while not self.owner.accept_ready.wait(0.01):
            check(self.thread.is_alive() and not self.failed)
        self.current()

    def _serve(self):
        try:
            assert self.owner_pin is not None
            self.owner_pin.run(self.stop)
        except Exception:
            self.failed = True  # Never retain/print private exception text.

    def current(self, *, allow_draining=False):
        check(type(allow_draining) is bool)
        self._listener_current()
        check(self.context is self.context_pin)
        context_valid(self.context, server=True)
        check(not self.failed)
        check(self.owner is self.owner_pin and self.thread is self.thread_pin)
        if self.owner is not None:
            self.owner._current()
            check(self.thread is not None and self.thread.is_alive())
            check(allow_draining or not self.stop.is_set())

    def close(self):
        check(os.getpid() == self.pid)  # Before an inherited thread/lock/FD.
        if self.closed:
            return
        self.stop.set()
        if self.thread_pin is not None:
            check(self.thread_pin is not threading.current_thread())
            while self.thread_pin.is_alive():
                try:
                    self.thread_pin.join(0.2)  # No cleanup deadline or cancellation.
                except (InterruptedError, KeyboardInterrupt):
                    continue
        if self.owner_pin is not None:
            self.owner_pin.close()
        if self.listener_pin is not None:
            self.listener_pin.close()
        self.closed = True
