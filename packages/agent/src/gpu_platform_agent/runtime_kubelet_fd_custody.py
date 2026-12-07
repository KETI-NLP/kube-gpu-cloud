"""Original manager FD publication, metadata only; never native authority.

Known installer peers and original independently held kubelet/primary PID
objects are mandatory. One publication before S1/native startup, no retry.
Keep received copies after ACK loss; never unlink/bind/recreate native state.
"""

import fcntl
import json
import os
import socket
import stat
import threading
from contextlib import ExitStack, contextmanager
from dataclasses import asdict
from uuid import uuid4

from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence.node_observation import sha, shape, uuid

from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, socket_peer_handle
from gpu_platform_agent.runtime_cri_transport import receive, send
from gpu_platform_agent.runtime_failure_diagnostic import (
    failure_diagnostic,
    validate_failure_diagnostic,
)
from gpu_platform_agent.runtime_gpu_host_plan import identity
from gpu_platform_agent.runtime_host_owned_command import _Custody
from gpu_platform_agent.runtime_kubelet_frontend import primary_pin, primary_socket_pins
from gpu_platform_agent.runtime_sandbox_rpc import DaemonGRPCSocketPin
from gpu_platform_agent.scoped_runc import DirectoryPin, opened, path_parts

PROFILE = "gpu-platform-original-frontend-resource-custody/v1"
METADATA_PROFILE = "gpu-platform-original-frontend-metadata/v1"
REJECTION_PROFILE = "gpu-platform-original-frontend-startup-rejected/v1"
LIMIT = 16384
STARTUP_WIRE_TIMEOUT = 20


def check(value):
    if not value:
        raise ValueError("RuntimeOriginalFrontendCustodyRejected")


class OriginalFrontendStartupRejected(ValueError):
    def __init__(self, diagnostic):
        super().__init__("RuntimeOriginalKubeletStartupRejected")
        self.diagnostic = validate_failure_diagnostic(diagnostic)


def metadata_summary_valid(value):
    """Only detached transport metadata; no FD/PID/path adoption or authority."""
    shape(
        value,
        "profile resources_sha256 metadata_only native_ready physical_release_verified settlement_authorized",
    )
    check(value["profile"] == METADATA_PROFILE and value["metadata_only"] is True)
    sha(value["resources_sha256"])
    check(
        value["native_ready"]
        is value["physical_release_verified"]
        is value["settlement_authorized"]
        is False
    )


def metadata_summary(resources):
    """Project a SAME retained bundle for JSON, never serialize its live handles.

    Keep the resources in their original manager. Both current checks finish
    before the caller may write a response, including on a post-read mutation.
    """
    check(type(resources) is RetainedFrontendResources)
    resources.current()
    value = dict(
        profile=METADATA_PROFILE,
        resources_sha256=digest(resources.record),
        metadata_only=True,
        native_ready=False,
        physical_release_verified=False,
        settlement_authorized=False,
    )
    resources.current()
    metadata_summary_valid(value)
    return value


def publication_channel(fd):
    """Own one copy, including constructor failure; never close the borrowed FD."""
    check(type(fd) is int and fd > 2)
    copy = os.dup(fd)
    try:
        channel = socket.socket(fileno=copy)
    except BaseException:
        os.close(copy)
        raise
    try:
        check(channel.family == socket.AF_UNIX)
        check(channel.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) == socket.SOCK_SEQPACKET)
        return channel
    except BaseException:
        channel.close()
        raise


def authenticated(channel, held):
    check(type(held) is KernelProcessHandle)
    original = held.inspect()
    with socket_peer_handle(channel) as fd:
        with KernelProcessHandle(original, kernel_fd=fd) as actual:
            check(actual.inspect() == original and held.inspect() == original)
    return original


@contextmanager
def bounded_wire(channel, *, timeout=5):
    # Exclusively used publication wire, never listener/primary. Reconstruct
    # a dup wrapper's Python timeout metadata without changing its actual OFD.
    flags = fcntl.fcntl(channel.fileno(), fcntl.F_GETFL)
    previous = channel.gettimeout()
    if previous is None and flags & os.O_NONBLOCK:
        channel.setblocking(False)
        previous = 0.0
    try:
        channel.settimeout(timeout)
        yield
    finally:
        channel.settimeout(previous)
        check(fcntl.fcntl(channel.fileno(), fcntl.F_GETFL) == flags)


def resource_record(resources):
    from gpu_platform_agent.runtime_kubelet_command import OriginalKubeletResources

    check(type(resources) is OriginalKubeletResources and resources.primary is not None)
    resources.current()
    value = resources.inherited()
    primary = resources.primary
    peer = primary_pin(primary)[-1]
    path = primary[0].getpeername()
    parent, leaf = primary_socket_pins(path)
    # Descriptor numbers are process-local: NEVER serialized as receiver FDs.
    record = dict(
        kubelet=dict(identity=value["kubelet"]["identity"]),
        listener={k: v for k, v in value["listener"].items() if k != "fd"},
        primary_origin=dict(
            identity=asdict(peer), path=path, parent_pin=asdict(parent), socket_pin=asdict(leaf)
        ),
    )
    resources.current()
    return json.loads(canonical(record))


def publish_startup_rejection(channel, manager, error):
    """Report failure before the original child has attempted any FD publication."""
    diagnostic = failure_diagnostic(error)
    with bounded_wire(channel):
        authenticated(channel, manager)
        send(channel, dict(profile=REJECTION_PROFILE, failure=diagnostic), LIMIT)
        with receive(channel, LIMIT) as (answer, fds):
            check(not fds and answer == {"rejection_received": digest(diagnostic)})
        authenticated(channel, manager)


def publish_resources(resources, custody, channel, manager, *, before_send=None):
    """One send/ACK, no creation or permission authority in either direction."""
    check(type(custody) is _Custody and resources.custody is custody)
    custody.current()
    authenticated(channel, manager)
    record = resource_record(resources)
    nonce = str(uuid4())
    query = dict(profile=PROFILE, nonce=nonce, resources=record)
    with bounded_wire(channel, timeout=STARTUP_WIRE_TIMEOUT):
        custody.current()
        authenticated(channel, manager)
        if before_send is not None:
            before_send()
        send(
            channel,
            query,
            LIMIT,
            (resources.listener.fileno(), resources.kubelet.fd, resources.primary[1].fd),
        )
        with receive(channel, LIMIT) as (answer, fds):
            check(not fds)
            check(
                canonical(answer)
                == canonical(
                    dict(
                        profile=PROFILE,
                        nonce=nonce,
                        resources_sha256=digest(record),
                        metadata_only=True,
                    )
                )
            )
        custody.current()
        resources.current()
        check(resource_record(resources) == record)
        authenticated(channel, manager)
        return digest(record)


class RetainedFrontendResources:
    """Receiver-owned copies only, usable after ORIGINAL producer process loss.

    No live-producer dependency after publication. This is metadata custody,
    NOT a cached permission or original signed native creator replacement.
    Recovery still needs the existing signed S1/Owned/current gates.
    """

    def __init__(self, custody, record, fds, *, kubelet, primary, path, parent_pin):
        self.stack, self.closed, self.pid = ExitStack(), False, os.getpid()
        self.custody = custody
        self.record = json.loads(canonical(record))
        self.record_pin = canonical(self.record)
        self.expected = kubelet, primary, path, parent_pin
        try:
            shape(record, "kubelet listener primary_origin")
            shape(record["kubelet"], "identity")
            shape(record["listener"], "descriptor_pin path parent_pin socket_pin")
            shape(record["primary_origin"], "identity path parent_pin socket_pin")
            check(type(custody) is _Custody and len(fds) == 3)
            check(type(kubelet) is KernelProcessHandle)
            peer = primary_pin(primary)[-1]
            check(type(parent_pin) is DirectoryPin)
            check(identity(record["kubelet"]["identity"]) == kubelet.inspect())
            check(identity(record["primary_origin"]["identity"]) == peer)
            origin = record["primary_origin"]
            check(origin["path"] == primary[0].getpeername())
            origin_parent, origin_leaf = primary_socket_pins(origin["path"])
            check(origin["parent_pin"] == asdict(origin_parent))
            check(origin["socket_pin"] == asdict(origin_leaf))
            check(record["listener"]["path"] == path)
            check(record["listener"]["parent_pin"] == asdict(parent_pin))
            info = os.fstat(fds[0])
            check(stat.S_ISSOCK(info.st_mode))
            check(
                dict(device=info.st_dev, inode=info.st_ino, mode=info.st_mode)
                == record["listener"]["descriptor_pin"]
            )
            check(os.get_blocking(fds[0]) is False)
            self.listener = self.stack.enter_context(socket.socket(fileno=os.dup(fds[0])))
            # Wrapper metadata only: OFD already nonblocking, never repair it.
            self.listener.setblocking(False)
            self.kubelet = self.stack.enter_context(
                KernelProcessHandle(kubelet.inspect(), kernel_fd=fds[1])
            )
            self.primary = self.stack.enter_context(KernelProcessHandle(peer, kernel_fd=fds[2]))
            self.pin = (
                self.custody,
                self.listener,
                self.kubelet,
                self.primary,
                self.expected,
                self.record_pin,
                self.pid,
                self.stack,
            )
            self.current()
        except BaseException:
            self.close()
            raise

    def current(self):
        check(not self.closed and self.pid == os.getpid())
        check(
            self.pin
            == (
                self.custody,
                self.listener,
                self.kubelet,
                self.primary,
                self.expected,
                self.record_pin,
                self.pid,
                self.stack,
            )
        )
        check(canonical(self.record) == self.record_pin)
        self.custody.current()
        kubelet, primary, path, parent = self.expected
        check(self.kubelet.inspect() == kubelet.inspect())
        check(self.primary.inspect() == primary_pin(primary)[-1])
        r = self.record["listener"]
        info = os.fstat(self.listener.fileno())
        check(dict(device=info.st_dev, inode=info.st_ino, mode=info.st_mode) == r["descriptor_pin"])
        check(self.listener.family == socket.AF_UNIX and self.listener.getsockname() == path)
        check(self.listener.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) == socket.SOCK_STREAM)
        check(self.listener.getsockopt(socket.SOL_SOCKET, socket.SO_ACCEPTCONN) == 1)
        check(not os.get_blocking(self.listener.fileno()))
        with opened(path.rsplit("/", 1)[0], directory=True) as fd:
            parent.matches(fd)
            DaemonGRPCSocketPin(**r["socket_pin"]).matches(fd, path.rsplit("/", 1)[1])
        origin = self.record["primary_origin"]
        check(
            primary_socket_pins(origin["path"])
            == (DirectoryPin(**origin["parent_pin"]), DaemonGRPCSocketPin(**origin["socket_pin"]))
        )
        self.custody.current()

    def inherited(self):
        self.current()
        value = json.loads(self.record_pin)
        value["listener"]["fd"] = self.listener.fileno()
        value["kubelet"]["fd"] = self.kubelet.fd
        value["primary_origin"]["peer_fd"] = self.primary.fd
        return value  # Metadata only; no rpc/frontend/native/signed permissions.

    def close(self):
        check(self.pid == os.getpid())
        self.closed = True
        self.stack.close()  # Own copies only, never unlink the original socket leaf.


class OriginalFrontendCustodian:
    """Already-approved manager, ONE exact original producer; no first-peer adoption."""

    def __init__(self, custody, publisher, *, kubelet, primary, path, parent_pin):
        check(type(custody) is _Custody and type(publisher) is KernelProcessHandle)
        custody.current()
        publisher.inspect()
        path_parts(path)
        check(type(kubelet) is KernelProcessHandle)
        primary_pin(primary)
        check(type(parent_pin) is DirectoryPin)
        self.custody, self.publisher = custody, publisher
        self.expected = dict(kubelet=kubelet, primary=primary, path=path, parent_pin=parent_pin)
        self.pid, self.attempted, self.resources = os.getpid(), False, None
        self.lock = threading.Lock()
        self.policy = custody, publisher, tuple(self.expected.items()), self.lock, self.pid

    def accept(self, channel):
        check(self.pid == os.getpid())
        with self.lock:
            check(
                self.policy
                == (self.custody, self.publisher, tuple(self.expected.items()), self.lock, self.pid)
            )
            check(not self.attempted and self.resources is None)
            self.attempted = True  # Before receiving: uncertain publication never retries.
            self.custody.current()
            authenticated(channel, self.publisher)
            # The connected child still checks host entry, TLS identity and
            # original descriptors before sending the one initial packet.
            with bounded_wire(channel, timeout=STARTUP_WIRE_TIMEOUT):
                with receive(channel, LIMIT) as (value, fds):
                    if value.get("profile") == REJECTION_PROFILE:
                        shape(value, "profile failure")
                        check(not fds)
                        rejected = OriginalFrontendStartupRejected(value["failure"])
                        authenticated(channel, self.publisher)
                        send(channel, {"rejection_received": digest(rejected.diagnostic)}, LIMIT)
                        raise rejected
                    shape(value, "profile nonce resources")
                    check(value["profile"] == PROFILE)
                    uuid(value["nonce"])
                    authenticated(channel, self.publisher)
                    held = RetainedFrontendResources(
                        self.custody, value["resources"], fds, **self.expected
                    )
                    # Preserve BEFORE ACK; lost ACK never discards received originals.
                    self.resources = held
                    held.current()
                    authenticated(channel, self.publisher)
                    send(
                        channel,
                        dict(
                            profile=PROFILE,
                            nonce=value["nonce"],
                            resources_sha256=digest(value["resources"]),
                            metadata_only=True,
                        ),
                        LIMIT,
                    )
                return held
