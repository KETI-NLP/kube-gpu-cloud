"""Original shim's pre-Create control to the SAME retained Python CRIOwner.

No listener/endpoint discovery, bootstrap replacement, key/provider/history or
allocation grant. Original installer inputs are mandatory. Protocol ACKs only
describe this lifetime; native permission/effects remain on the existing path.
"""

import os
import threading
import time

from gpu_platform_evidence import digest

from gpu_platform_agent.runtime_cri_origin import ManagedShimEndpoint, ShimOrigin
from gpu_platform_agent.runtime_cri_owner import CRIOwner
from gpu_platform_agent.runtime_cri_peer import ProcessHandle, socket_peer_handle
from gpu_platform_agent.runtime_cri_precreate import precreate_scope
from gpu_platform_agent.runtime_cri_transport import peer, receive, send
from gpu_platform_agent.runtime_sandbox_member import SandboxSourceTarget
from gpu_platform_agent.scoped_runtime_guard import RuntimeTarget

PROFILE = "gpu-platform-runtime-cri-precreate-control/v1"
LIMIT = 4096
SECONDS = 5


class CRIControlError(ValueError):
    def __init__(self):
        super().__init__("RuntimeCRIControlRejected")


def check(value):
    if not value:
        raise CRIControlError()


class PreCreateControl:
    """One original target/accepted shim; retains the same owner after genesis.

    The manager supplies the ORIGINAL endpoint/OCI/factory and installation-held
    BinaryName listener/pins, and accepts control on its separately held socket.
    A first-client CID, socket inode or peer UID cannot enroll a target. Every
    original shim request holds its accepted kernel pidfd and rechecks origin.
    Close drains only; partial nodes/journal/Unknown remain manager-owned.
    """

    def __init__(
        self,
        endpoint,
        caller_executable_sha256,
        argv_prefix,
        *,
        target,
        handoff,
        factory,
        listener,
        path,
        parent_pin,
        socket_pin,
        workers=4,
        group_origin=None,
        input_plan=None,
    ):
        check(
            type(endpoint) is ManagedShimEndpoint
            and type(target) in {RuntimeTarget, SandboxSourceTarget}
        )
        check(type(handoff) is dict and type(factory) is dict)
        check(group_origin is None or type(group_origin) is ShimOrigin)
        self.endpoint, self.target = endpoint, target
        self.caller_sha, self.argv_prefix = caller_executable_sha256, argv_prefix
        self.handoff, self.factory = dict(handoff), dict(factory)
        self.listener, self.path = listener, path
        self.parent_pin, self.socket_pin, self.workers = parent_pin, socket_pin, workers
        self.owner_pid = os.getpid()
        self.running, self.mutex = threading.Lock(), threading.RLock()
        self.used = self.closed = False
        self.first = self.owner = self.thread = self.stop = None
        self.errors = []
        self.group_origin = group_origin
        self.input_plan = input_plan
        self.policy = (
            endpoint,
            target,
            self.caller_sha,
            argv_prefix,
            listener,
            path,
            parent_pin,
            socket_pin,
            workers,
            self.owner_pid,
            group_origin,
            input_plan,
        )
        self.inputs = dict(handoff), dict(factory)

    def _current(self):
        check(not self.closed and self.owner_pid == os.getpid())
        check(
            self.policy
            == (
                self.endpoint,
                self.target,
                self.caller_sha,
                self.argv_prefix,
                self.listener,
                self.path,
                self.parent_pin,
                self.socket_pin,
                self.workers,
                self.owner_pid,
                self.group_origin,
                self.input_plan,
            )
        )
        check((self.handoff, self.factory) == self.inputs)

    def origin_scope(self):
        self._current()
        return (
            self.endpoint.scope()
            if self.group_origin is None
            else self.endpoint.member_scope(self.group_origin)
        )

    def _request(self, channel, sequence):
        with receive(channel, LIMIT) as (query, fds):
            check(not fds and type(query) is dict)
            check(set(query) == {"profile", "sequence", "operation", "container_id", "bundle"})
            check(query["profile"] == PROFILE)
            check(type(query["sequence"]) is int and query["sequence"] == sequence)
            check(query["container_id"] == self.target.container_id)
            check(query["bundle"] == self.handoff["directory"])
            check(type(query["operation"]) is str)
            return query

    @staticmethod
    def _reply(channel, query, state):
        send(
            channel,
            {
                "profile": PROFILE,
                "sequence": query["sequence"],
                "operation": query["operation"],
                "request_sha256": digest(query),
                "state": state,
            },
            LIMIT,
        )

    def _serve(self):
        try:
            assert self.owner is not None and self.stop is not None
            self.owner.run(self.stop)
        except Exception:
            self.errors.append(True)  # No private exception/credential text.

    def _start(self, first):
        self.owner = CRIOwner(
            self.listener,
            self.path,
            self.parent_pin,
            self.socket_pin,
            resolve_handler=first.resolve_handler,
            authorize=first,
            workers=self.workers,
        )
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._serve)
        self.thread.start()
        until = time.monotonic() + SECONDS
        while not self.owner.running.locked():
            check(self.thread.is_alive() and not self.errors and time.monotonic() < until)
            self.stop.wait(0.001)

    def _drain(self):
        if self.thread is not None:
            assert self.stop is not None
            self.stop.set()
            self.thread.join()  # NEVER timeout/cancel an in-flight native effect.
        if self.owner is not None:
            self.owner.close()  # Only owned duplicate; no original socket unlink.

    def handle(self, channel):
        acquired = False
        success = False
        owns_session = False
        try:
            acquired = self.running.acquire(blocking=False)
            check(acquired)
            self._current()
            check(not self.used)
            channel.settimeout(SECONDS)
            identity = peer(channel)
            check(identity[1:] == (os.getuid(), os.getgid()))
            first_query = self._request(channel, 0)
            check(first_query["operation"] == "prepare")
            with socket_peer_handle(channel) as peer_fd:
                with precreate_scope(
                    self.endpoint,
                    self.caller_sha,
                    self.argv_prefix,
                    target=self.target,
                    handoff=self.handoff,
                    factory=self.factory,
                    group_origin=self.group_origin,
                    input_plan=self.input_plan,
                ) as first:
                    check(identity == (first.original.pid, first.original.uid, first.original.gid))
                    with ProcessHandle(first.original, kernel_fd=peer_fd) as original_peer:
                        with self.mutex:
                            self._current()
                            check(not self.used)
                            self.used = True  # Transport uncertainty, NOT GPU authority.
                            owns_session = True
                            self.first = first

                        def current():
                            with first.creation_lease(self.target):
                                self._current()
                                original_peer.inspect()
                                first._current()
                                first.origin.current()
                                if self.owner is not None:
                                    self.owner._current()
                                    assert self.thread is not None
                                    check(self.thread.is_alive() and not self.errors)

                        current()
                        self._start(first)
                        current()
                        self._reply(channel, first_query, "prepared")
                        # Bound the initial handshake, NOT native Create's
                        # lifetime. Slow approved mounts/worker I/O are not peer
                        # death or physical return. Original connection EOF,
                        # held kernel peer/current and manager drain still govern.
                        channel.settimeout(None)
                        finished = None
                        for sequence in range(1, 4):
                            query = self._request(channel, sequence)
                            current()
                            if query["operation"] == "finish":
                                check(sequence >= 2)
                                finished = query
                                break
                            check(query["operation"] == "check" and sequence <= 2)
                            self._reply(channel, query, "checked")
                        check(finished is not None)
                        assert self.owner is not None and self.stop is not None
                        while self.owner.active:
                            current()
                            self.stop.wait(0.001)  # Drain, never effect cancellation.
                # Finish ACK only after same first factory/origin scope has
                # closed successfully. Same bound owner continues lifecycle.
                self._reply(channel, finished, "finished")
                success = True
        except Exception:
            raise CRIControlError() from None
        finally:
            if acquired:
                try:
                    if owns_session and not success:
                        self._drain()
                        if self.first is not None:
                            self.first.close()
                finally:
                    self.running.release()

    def close(self):
        acquired = self.running.acquire(blocking=False)
        try:
            check(acquired and self.owner_pid == os.getpid())
            if not self.closed:
                self._drain()
                if self.first is not None:
                    self.first.close()
                self.closed = True
        finally:
            if acquired:
                self.running.release()
