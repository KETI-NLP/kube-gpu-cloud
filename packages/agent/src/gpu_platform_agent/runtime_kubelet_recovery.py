"""Whole CRI metadata frontend over SAME signed joint Owned recovery.

Original manager retains listener/kubelet/primary FD objects. No fresh native
creator, bind/PID search/source/journal/accountant or creation response replay.
Sealed Go/kernel gates and existing framing/domain/view verifiers are reused.
"""

import fcntl
import json
import os
import socket
import stat
import threading
from contextlib import ExitStack, contextmanager

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha, shape
from gpu_platform_evidence.runtime_cri_domains import select
from gpu_platform_evidence.runtime_cri_queries import ALL_METHODS

from gpu_platform_agent import runtime_host_owned_cri as broker
from gpu_platform_agent.runtime_cri_peer import (
    KernelProcessHandle,
    ShimIdentity,
    _socket_pidfd,
)
from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_agent.runtime_kubelet_frontend import (
    OriginalKubeletFrontend,
    primary_pin,
)
from gpu_platform_agent.runtime_kubelet_frontend import (
    check as frontend_check,
)
from gpu_platform_agent.runtime_kubelet_ingress import (
    OriginalKubeletIngress,
    _socket_pin,
    check,
)
from gpu_platform_agent.runtime_kubelet_outcome import (
    KubeletIngressError,
    KubeletPreconditionError,
)
from gpu_platform_agent.runtime_kubelet_owned import METHODS
from gpu_platform_agent.runtime_sandbox_rpc import DaemonGRPCSocketPin
from gpu_platform_agent.scoped_runc import DirectoryPin, opened, path_parts
from gpu_platform_agent.systemd_private_manager import thread_namespaces


@contextmanager
def fresh_primary_connection(peer, *, path, parent_pin, socket_pin):
    """Fresh wire to SAME retained original primary kernel peer, not replay.

    HTTP/2 state belongs to one Go child; a consumed inherited stream cannot be
    reconstructed after its death. Pin the original server/socket before/after
    connect and the actual connected kernel peer object, no numeric PID lookup.
    Own only this NEW metadata transport, never original listener/peer pidfd.
    """
    check(type(peer) is KernelProcessHandle)
    check(type(parent_pin) is DirectoryPin and type(socket_pin) is DaemonGRPCSocketPin)
    path_parts(path)
    original = peer.inspect()
    directory, name = path.rsplit("/", 1)

    def current():
        check(peer.inspect() == original)
        with opened(directory, directory=True) as fd:
            parent_pin.matches(fd)
            socket_pin.matches(fd, name)

    with ExitStack() as stack:
        current()
        channel = stack.enter_context(socket.socket(socket.AF_UNIX, socket.SOCK_STREAM))
        channel.settimeout(1)
        channel.connect(path)
        # The native runc caller helper intentionally accepts SEQPACKET only.
        # This independent metadata wire is STREAM; use the same kernel primitive
        # without widening that caller contract or falling back to pidfd_open.
        fd = _socket_pidfd(channel)
        try:
            check(type(fd) is int and fd >= 0 and not os.get_inheritable(fd))
            connected = KernelProcessHandle(original, kernel_fd=fd)
        finally:
            os.close(fd)
        stack.callback(connected.close)
        check(connected.inspect() == original)
        current()
        channel.setblocking(False)  # Own NEW wire only, never change a borrowed OFD.
        primary_pin((channel, connected))
        yield channel, connected
        current()
        check(connected.inspect() == original)


def recovery_inputs(value):
    """Independent retained FD/pins only, never historical native authority."""
    shape(value, "rpc kubelet listener primary_origin frontend")
    broker.rpc_inputs(value["rpc"])
    k, listener, p, f = (value[n] for n in ("kubelet", "listener", "primary_origin", "frontend"))
    shape(k, "fd identity")
    shape(listener, "fd descriptor_pin path parent_pin socket_pin")
    shape(p, "peer_fd identity path parent_pin socket_pin")
    shape(f, "binary binary_sha256 timeout")
    identity(k["identity"])
    identity(p["identity"])
    fds = (k["fd"], listener["fd"], p["peer_fd"])
    check(all(type(fd) is int and fd > 2 for fd in fds) and len(set(fds)) == 3)
    for obj in (listener,):
        shape(obj["descriptor_pin"], "device inode mode")
        pin = obj["descriptor_pin"]
        check(all(type(v) is int and v >= 0 for v in pin.values()))
        check(pin["inode"] > 0 and stat.S_ISSOCK(pin["mode"]))
    shape(listener["parent_pin"], "device inode owner mode")
    shape(listener["socket_pin"], "device inode owner group mode")
    DirectoryPin(**listener["parent_pin"])
    DaemonGRPCSocketPin(**listener["socket_pin"]).validate()
    path_parts(listener["path"])
    check(len(listener["path"].encode()) <= 107)
    shape(p["parent_pin"], "device inode owner mode")
    shape(p["socket_pin"], "device inode owner group mode")
    DirectoryPin(**p["parent_pin"])
    DaemonGRPCSocketPin(**p["socket_pin"]).validate()
    path_parts(p["path"])
    check(len(p["path"].encode()) <= 107 and p["path"] != listener["path"])
    path_parts(f["binary"])
    sha(f["binary_sha256"])
    check(type(f["timeout"]) in {int, float} and 0 < f["timeout"] <= 30)
    return value


def inherited_values(stack, value):
    """Duplicate the SAME inherited kernel objects, preserve shared OFD flags."""
    recovery_inputs(value)

    def channel(obj):
        fd = obj["fd"]
        info = os.fstat(fd)
        check(
            dict(device=info.st_dev, inode=info.st_ino, mode=info.st_mode) == obj["descriptor_pin"]
        )
        flags = fcntl.fcntl(fd, fcntl.F_GETFL)
        check(flags & os.O_NONBLOCK)
        copy = os.dup(fd)
        try:
            result = socket.socket(fileno=copy)
        except BaseException:
            os.close(copy)
            raise
        stack.callback(result.close)
        check(fcntl.fcntl(copy, fcntl.F_GETFL) == flags)
        result.setblocking(False)  # Python metadata for ALREADY nonblocking FD.
        check(fcntl.fcntl(copy, fcntl.F_GETFL) == flags)
        return result

    def handle(obj, field):
        result = KernelProcessHandle(identity(obj["identity"]), kernel_fd=obj[field])
        stack.callback(result.close)
        return result

    listener = channel(value["listener"])
    origin = value["primary_origin"]
    peer = handle(origin, "peer_fd")
    primary = stack.enter_context(
        fresh_primary_connection(
            peer,
            path=origin["path"],
            parent_pin=DirectoryPin(**origin["parent_pin"]),
            socket_pin=DaemonGRPCSocketPin(**origin["socket_pin"]),
        )
    )
    primary_pin(primary)
    return dict(
        listener=listener,
        kubelet=handle(value["kubelet"], "fd"),
        primary=primary,
        path=value["listener"]["path"],
        parent_pin=DirectoryPin(**value["listener"]["parent_pin"]),
        socket_pin=DaemonGRPCSocketPin(**value["listener"]["socket_pin"]),
        **value["frontend"],
    )


class OriginalOwnedCRIPort:
    """Original immutable domain only; each query/effect reopens its Owned gates."""

    def __init__(
        self, journal, plan, *, execution_sha256, rpc, expected_snapshot_sha256, **recovery
    ):
        self.pid, self.closed = os.getpid(), False
        self.journal, self.plan = journal, plan
        self.execution_sha256, self.snapshot_sha256 = execution_sha256, expected_snapshot_sha256
        self.rpc = json.loads(canonical(rpc))
        self.recovery = dict(recovery)
        self.recovery["permission_remotes"] = dict(recovery["permission_remotes"])
        self.actor = recovery["actor"]
        self.clock = recovery["clock"]
        self.snapshot = journal.host_read()
        check(digest(self.snapshot) == expected_snapshot_sha256)
        sha(execution_sha256)
        self.lock = threading.RLock()
        self.kubelet_ingress = None
        self.ingress_pin = None
        self.domain = broker.domain_scope(journal, plan, **self._arguments())
        self.policy = self._policy()
        self.current()

    def _arguments(self):
        return dict(
            **self.recovery,
            execution_sha256=self.execution_sha256,
            rpc=self.rpc,
            expected_snapshot_sha256=self.snapshot_sha256,
        )

    def _policy(self):
        return (
            self.journal,
            self.plan,
            self.execution_sha256,
            self.snapshot_sha256,
            canonical(self.rpc),
            tuple(self.recovery.items()),
            self.actor,
            self.clock,
            digest(self.snapshot),
            self.domain,
            self.lock,
            self.pid,
            tuple(self.recovery["permission_remotes"].items()),
        )

    def _local(self):
        check(not self.closed and self.pid == os.getpid() and self._policy() == self.policy)
        check(self.kubelet_ingress is self.ingress_pin)
        self.clock()  # Existing approved actor/private input/token/CA custody.
        check(self.journal.host_read() == self.snapshot)

    def current(self):
        self._local()
        with self.lock:
            check(broker.domain_scope(self.journal, self.plan, **self._arguments()) == self.domain)
            self._local()

    def bind(self, ingress):
        self._local()
        with self.lock:
            check(type(ingress) is OriginalOwnedKubeletIngress and self.kubelet_ingress is None)
            check(ingress.execution is self)
            self.kubelet_ingress = self.ingress_pin = ingress

    def invoke(self, method, raw):
        self._local()
        check(method in METHODS + ALL_METHODS)
        with self.lock:
            result = broker.invoke_whole(
                self.journal, self.plan, **self._arguments(), method=method, raw=raw
            )
            self._local()
            return result

    def close(self):
        check(self.pid == os.getpid())
        self.closed = True  # Own metadata only; no native/journal/borrowed FD closure.


class OriginalOwnedKubeletIngress(OriginalKubeletIngress):
    """No original creation frame to recreate; only signed Owned dispatch.

    Whole unary framing/primary/composition are the original implementation.
    Creation/Start and protected unsupported methods NEVER fall back to primary.
    Evented PLEG stream is not silently proxied without original scoped events.
    """

    def __init__(self, execution, *, kubelet, frontend, frontend_sha256, channel):
        self.pid, self.closed = os.getpid(), False
        check(type(execution) is OriginalOwnedCRIPort)
        check(type(kubelet) is type(frontend) is KernelProcessHandle)
        self.execution, self.kubelet, self.frontend = execution, kubelet, frontend
        self.frontend_sha256, self.channel = frontend_sha256, channel
        sha(frontend_sha256)
        self.creator = execution.actor
        check(self.creator == ShimIdentity.inspect_kernel(self.pid))
        self.kubelet_identity, self.frontend_identity = kubelet.inspect(), frontend.inspect()
        self.channel_pin = _socket_pin(channel)
        self.lock = threading.RLock()
        self.responses = {}
        self.responses_pin = ()
        self.whole_lost = self.whole_lost_pin = False
        self.event_feed = self.event_nonce = None
        self.policy = (
            execution,
            kubelet,
            frontend,
            frontend_sha256,
            channel,
            self.creator,
            self.kubelet_identity,
            self.frontend_identity,
            self.channel_pin,
            self.pid,
        )
        execution.bind(self)
        self.current()

    def _transport_current(self):
        # SAME original kernel gates/peer and immutable channel policy, without
        # requiring an OriginalGPUHostExecution or inventing a new creator.
        try:
            check(not self.closed and self.pid == os.getpid())
            check(
                self.policy
                == (
                    self.execution,
                    self.kubelet,
                    self.frontend,
                    self.frontend_sha256,
                    self.channel,
                    self.creator,
                    self.kubelet_identity,
                    self.frontend_identity,
                    self.channel_pin,
                    self.pid,
                )
            )
            self.execution._local()
            check(self.execution.kubelet_ingress is self)
            check(self.creator == ShimIdentity.inspect_kernel(self.pid))
            check(self.kubelet.inspect() == self.kubelet_identity)
            child = self.frontend.inspect()
            check(child == self.frontend_identity and child.parent_pid == self.pid)
            check(child.executable_sha256 == self.frontend_sha256)
            check(
                child.cgroup == self.creator.cgroup and child.namespaces == self.creator.namespaces
            )
            check(
                child.boot_id
                == self.kubelet_identity.boot_id
                == self.creator.boot_id
                == self.execution.plan.scope.boot_id
            )
            check(self.kubelet_identity.pid not in {self.pid, child.pid})
            check(
                (child.uid, child.gid)
                == (self.creator.uid, self.creator.gid)
                == (self.kubelet_identity.uid, self.kubelet_identity.gid)
            )
            check(_socket_pin(self.channel) == self.channel_pin)
            from gpu_platform_agent.runtime_cri_transport import peer

            check(peer(self.channel) == (self.pid, self.creator.uid, self.creator.gid))
            self.execution._local()
        except Exception:
            raise KubeletIngressError() from None

    def current(self):
        self._transport_current()
        try:
            self.execution.current()
            self._transport_current()
        except Exception:
            raise KubeletIngressError() from None

    def classify(self, method, raw):
        check(self.pid == os.getpid())
        with self.lock:
            try:
                self._transport_current()
                route = select(self.execution.domain, method, raw)
                self._transport_current()
                if route.method.endswith("/GetContainerEvents"):
                    raise KubeletPreconditionError()  # Never primary-only event adoption.
                return route
            except KubeletIngressError:
                raise
            except Exception:
                raise KubeletIngressError() from None

    def dispatch(self, method, raw):
        check(self.pid == os.getpid())
        with self.lock:
            self._transport_current()
            if method not in METHODS + ALL_METHODS:
                raise KubeletPreconditionError()
            try:
                result = self.execution.invoke(method, raw)
                self._transport_current()
                return result
            except KubeletIngressError:
                raise
            except Exception:
                raise KubeletIngressError() from None

    def _domain_snapshot(self, *, image_service=False):
        self._transport_current()
        return self.execution.domain, self.execution.snapshot_sha256


class OriginalOwnedKubeletFrontend(OriginalKubeletFrontend):
    """One recovery metadata child from retained manager FDs, not native start.

    Reuses the sealed ELF/gated bootstrap, own pidfd stop/wait and capability
    envelope. The old native creator/daemon/S1 records remain unchanged.
    A replacement attempt needs a fresh port plus same independently retained
    listener/kubelet/primary handles; never reopen/find/bind substitutes.
    """

    def __init__(
        self,
        execution,
        *,
        creator,
        kubelet,
        binary,
        binary_sha256,
        listener,
        path,
        parent_pin,
        socket_pin,
        timeout=10,
        primary,
    ):
        self.pid, self.closed, self.attempted = os.getpid(), False, False
        self.lock = threading.RLock()
        self.child = self.raw_pidfd = self.frontend = self.ingress = None
        self.channel = self.child_channel = None
        frontend_check(type(execution) is OriginalOwnedCRIPort)
        frontend_check(type(creator) is type(kubelet) is KernelProcessHandle)
        frontend_check(execution.kubelet_ingress is None)
        frontend_check(type(parent_pin) is DirectoryPin and type(socket_pin) is DaemonGRPCSocketPin)
        frontend_check(type(listener) is socket.socket and listener.family == socket.AF_UNIX)
        frontend_check(listener.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) == socket.SOCK_STREAM)
        frontend_check(listener.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN) == 1)
        frontend_check(listener.getsockname() == path and len(path.encode()) <= 107)
        path_parts(path)
        path_parts(binary)
        sha(binary_sha256)
        frontend_check(type(timeout) in {int, float} and 0 < timeout <= 30)
        self.execution, self.creator, self.kubelet = execution, creator, kubelet
        self.binary, self.binary_sha256, self.timeout = binary, binary_sha256, timeout
        self.listener, self.path, self.parent_pin, self.socket_pin = (
            listener,
            path,
            parent_pin,
            socket_pin,
        )
        self.original, self.kubelet_identity = creator.inspect(), kubelet.inspect()
        frontend_check(self.original == execution.actor and self.original.pid == self.pid)
        frontend_check(self.kubelet_identity.pid != self.pid)
        frontend_check(
            self.original.boot_id == self.kubelet_identity.boot_id == execution.plan.scope.boot_id
        )
        frontend_check(
            (self.kubelet_identity.uid, self.kubelet_identity.gid)
            == (self.original.uid, self.original.gid)
        )
        self.primary, self.primary_pin = primary, primary_pin(primary)
        peer_identity = self.primary_pin[-1]
        frontend_check(peer_identity.boot_id == self.original.boot_id)
        frontend_check(
            (peer_identity.uid, peer_identity.gid) == (self.original.uid, self.original.gid)
        )
        frontend_check(peer_identity.pid != self.kubelet_identity.pid)
        frontend_check(
            len({primary[0].fileno(), primary[1].fd, kubelet.fd, listener.fileno()}) == 4
        )
        info = os.fstat(listener.fileno())
        self.listener_pin = listener.fileno(), info.st_dev, info.st_ino, info.st_mode
        self.policy = self._policy()
        self._inputs()

    def _inputs(self):
        frontend_check(
            not self.closed and self.pid == os.getpid() and self.policy == self._policy()
        )
        frontend_check(
            self.creator.inspect() == self.original
            and self.kubelet.inspect() == self.kubelet_identity
        )
        frontend_check(self.primary_pin == primary_pin(self.primary))
        frontend_check(thread_namespaces() == self.original.namespaces)
        from gpu_platform_agent.oci_deadline import bounded_read

        frontend_check(
            bounded_read("/proc/thread-self/cgroup")
            == b"0::" + self.original.cgroup.encode() + b"\n"
        )
        self.execution._local()
        info = os.fstat(self.listener.fileno())
        frontend_check(
            (self.listener.fileno(), info.st_dev, info.st_ino, info.st_mode) == self.listener_pin
        )
        frontend_check(self.listener.getsockname() == self.path)
        with opened(self.path.rsplit("/", 1)[0], directory=True) as fd:
            self.parent_pin.matches(fd)
            self.socket_pin.matches(fd, self.path.rsplit("/", 1)[1])

    def _make_ingress(self):
        return OriginalOwnedKubeletIngress(
            self.execution,
            kubelet=self.kubelet,
            frontend=self.frontend,
            frontend_sha256=self.binary_sha256,
            channel=self.channel,
        )
