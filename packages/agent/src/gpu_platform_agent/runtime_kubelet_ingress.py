"""Inherited authenticated CRI ingress to ONE original prepared execution.

Go owns HTTP/2 and the exact preinstalled kubelet pidfd gate. This Python
owner alone issues the existing original creator RPCs. Confirmed replies are
metadata, never GPU/Ready/release/settlement proof. No enrollment, factory,
journal, automatic restart/retry, cleanup, grants or new accounting.
"""

import array
import os
import socket
import threading
import time

from gpu_platform_evidence.runtime_cri_queries import ADDITIONAL_METHODS
from gpu_platform_evidence.runtime_cri_queries import ALL_METHODS as ALL_QUERY_METHODS
from gpu_platform_evidence.runtime_cri_queries import METHODS as QUERY_METHODS
from gpu_platform_evidence.runtime_cri_wire import MAX_WIRE, message

from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_cri_transport import peer
from gpu_platform_agent.runtime_gpu_host_execution import OriginalGPUHostExecution
from gpu_platform_agent.runtime_kubelet_outcome import (
    REFUSALS,
    KubeletIngressError,
    KubeletPreconditionError,
    KubeletRequestError,
    creation_request,
)
from gpu_platform_agent.runtime_kubelet_owned import METHODS as OWNED_METHODS
from gpu_platform_agent.runtime_kubelet_owned import READS as OWNED_READS
from gpu_platform_agent.runtime_kubelet_owned import WHOLE_READS

MAGIC = b"GPCRI1\0\0"
HEADER = 25
METHODS = (
    (
        "/runtime.v1.RuntimeService/RunPodSandbox",
        "/runtime.v1.RuntimeService/CreateContainer",
        "/runtime.v1.RuntimeService/StartContainer",
    )
    + QUERY_METHODS
    + OWNED_METHODS
)


def check(value):
    if not value:
        raise KubeletIngressError()


def _socket_pin(channel):
    check(type(channel) is socket.socket and channel.family == socket.AF_UNIX)
    check(channel.getsockopt(socket.SOL_SOCKET, socket.SO_TYPE) == socket.SOCK_SEQPACKET)
    info = os.fstat(channel.fileno())
    return channel.fileno(), info.st_dev, info.st_ino, info.st_mode


class OriginalKubeletIngress:
    """A retained port, not a first-request allocator or a kubelet discovery tool.

    Deployment supplies the original kubelet handle, the exact Go child handle,
    and one end of the creator's inherited socketpair. The same object/channel/
    process handles survive metadata worker restart. Whole-owner loss remains
    original signed Owned recovery; never rebuild response authority from IDs.
    """

    def __init__(self, execution, *, kubelet, frontend, frontend_sha256, channel):
        self.execution, self.kubelet, self.frontend = execution, kubelet, frontend
        self.frontend_sha256, self.channel = frontend_sha256, channel
        self.pid, self.closed = os.getpid(), False
        self.lock = threading.RLock()
        self.responses = {}
        self.responses_pin: tuple = ()
        self.whole_lost = self.whole_lost_pin = False
        self.event_feed = self.event_nonce = None
        try:
            check(type(execution) is OriginalGPUHostExecution)
            check(execution.stage == "prepared" and execution.kubelet_ingress is None)
            # Retain before more IO, including partial constructor failure.
            execution.bind_kubelet_ingress(self)
            check(type(kubelet) is type(frontend) is KernelProcessHandle)
            self.creator = execution.runtime.owner.creator_identity
            check(type(self.creator) is ShimIdentity and self.creator.pid == self.pid)
            self.kubelet_identity = kubelet.inspect()
            self.frontend_identity = frontend.inspect()
            self.channel_pin = _socket_pin(channel)
            channel.settimeout(70)  # Observation bound, never native cancel/release.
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
            self.current()
        except Exception:
            raise KubeletIngressError() from None

    def __repr__(self):
        return "OriginalKubeletIngress()"

    def _transport_current(self):
        try:
            check(self.pid == os.getpid() and not self.closed)
            check(
                (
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
                == self.policy
            )
            check(self.execution.kubelet_ingress is self)
            check(tuple(self.responses.items()) == self.responses_pin)
            check(self.whole_lost is self.whole_lost_pin)
            check(self.kubelet.inspect() == self.kubelet_identity)
            child = self.frontend.inspect()
            check(child == self.frontend_identity and child.parent_pid == self.pid)
            check(child.executable_sha256 == self.frontend_sha256)
            check(
                child.cgroup == self.creator.cgroup and child.namespaces == self.creator.namespaces
            )
            check(child.boot_id == self.kubelet_identity.boot_id == self.creator.boot_id)
            check(self.execution.target.boot_id == self.creator.boot_id)
            check(self.kubelet_identity.pid not in {self.pid, child.pid})
            check(
                (child.uid, child.gid)
                == (self.creator.uid, self.creator.gid)
                == (self.kubelet_identity.uid, self.kubelet_identity.gid)
            )
            check(_socket_pin(self.channel) == self.channel_pin)
            check(peer(self.channel) == (self.pid, self.creator.uid, self.creator.gid))
            self.execution._local()
        except Exception:
            raise KubeletIngressError() from None

    def current(self):
        self._transport_current()
        try:
            self.execution.current()  # Fresh original source/permission/native; no cached grant.
            self._transport_current()
        except Exception:
            raise KubeletIngressError() from None

    def classify(self, method, raw):
        """SAME authenticated retained ingress, no backend IO or fallback.

        Whole-domain transport/main wiring and global-view composition remain
        separate. Any scoped effect MUST still use dispatch's original gates.
        """
        check(self.pid == os.getpid())
        with self.lock:
            try:
                from gpu_platform_agent.runtime_kubelet_domains import classify

                self._transport_current()
                route = classify(self.execution, method, raw)
                self._transport_current()
                return route
            except Exception:
                raise KubeletIngressError() from None

    def dispatch_selected(self, method, raw):
        """Selected scoped calls reuse original dispatch; no default executor.

        primary/merge require the separate whole transport/view composition.
        Reject them here, never convert an unsupported/denied scoped call into
        a primary call. Classification is not fresh effect permission.
        """
        check(self.pid == os.getpid())
        with self.lock:
            route = self.classify(method, raw)
            if route.kind != "scoped":
                raise KubeletPreconditionError()
            response = self.dispatch(method, route.raw)
            self._transport_current()
            return response

    def _response(self, method):
        frame = self.execution
        rpc = (frame.sandbox_rpc, frame.create_rpc, frame.start_rpc)[METHODS.index(method)]
        check(rpc is not None)
        rpc.current()
        if method == METHODS[0]:
            check(frame.sandbox_target is not None)
            result = message("RunPodSandboxResponse")(
                pod_sandbox_id=frame.sandbox_target.container_id
            )
        elif method == METHODS[1]:
            result = message("CreateContainerResponse")(container_id=frame.created_id)
        else:
            check(frame.application_target is not None)
            result = message("StartContainerResponse")()
        return result.SerializeToString(deterministic=True)

    def dispatch(self, method, raw):
        """Only predeclared methods/bytes. Replay a confirmed reply, never an RPC.

        A native RPC that did not return/validate remains the original failed
        execution. A lost client send AFTER a confirmed reply is different:
        the same retained owner may return that metadata after fresh checks.
        """
        check(self.pid == os.getpid())
        with self.lock:
            try:
                check(type(method) is str and method in METHODS + ADDITIONAL_METHODS)
                self._transport_current()
                if type(raw) is not bytes or len(raw) > MAX_WIRE:
                    raise KubeletRequestError()
                if method in METHODS[:3]:
                    with self.execution.lock:
                        canonical = creation_request(
                            self.execution, method, raw, self.responses.get(method)
                        )
                owned = method in OWNED_METHODS or (
                    method in OWNED_READS + WHOLE_READS
                    and (self.execution.failed or self.execution.retiring)
                )
                if not owned:
                    try:
                        self.current()
                    except KubeletIngressError:
                        check(method in OWNED_READS + WHOLE_READS)
                        owned = True  # Fresh ORIGINAL Owned review, never default grant.
                if owned:
                    from gpu_platform_agent.runtime_kubelet_owned import invoke

                    self._transport_current()
                    response = invoke(self.execution, method, raw)
                    self._transport_current()
                    return response
                if method in ALL_QUERY_METHODS:
                    from gpu_platform_agent.runtime_kubelet_queries import query

                    response = query(self.execution, method, raw)
                    self.current()
                    return response  # Native status/absence is NEVER cached.
                if method in self.responses:
                    _, response = self.responses[method]
                    check(self._response(method) == response)
                    self.current()
                    return response
                frame = self.execution
                received = {"received_request": raw} if frame.cri_capture is not None else {}
                if method == METHODS[0]:
                    frame.run_sandbox(canonical, **received)
                elif method == METHODS[1]:
                    frame.create_container(canonical, **received)
                else:
                    frame.start_container(canonical, **received)
                response = self._response(method)
                self.responses[method] = (raw, response)
                self.responses_pin = tuple(self.responses.items())
                # Retain confirmed metadata before a late revoke/client loss.
                self.current()
                return response
            except KubeletIngressError as rejected:
                if type(rejected) in REFUSALS:
                    raise
                raise KubeletIngressError() from None
            except Exception:
                raise KubeletIngressError() from None

    def handle_once(self):
        """One inherited binary seqpacket exchange; no listener/credential creation."""
        check(self.pid == os.getpid())
        with self.lock:
            try:
                self._transport_current()
                raw, ancillary, flags, _ = self.channel.recvmsg(
                    HEADER + MAX_WIRE + 1,
                    socket.CMSG_SPACE(16 * array.array("i").itemsize),
                    socket.MSG_CMSG_CLOEXEC,
                )
                # Dispose of ALL supplied rights, even on a rejected/truncated packet.
                for level, kind, data in ancillary:
                    if (level, kind) == (socket.SOL_SOCKET, socket.SCM_RIGHTS):
                        fds = array.array("i")
                        fds.frombytes(data[: len(data) // fds.itemsize * fds.itemsize])
                        for fd in fds:
                            os.close(fd)
                check(not ancillary and not flags & (socket.MSG_TRUNC | socket.MSG_CTRUNC))
                check(HEADER <= len(raw) <= HEADER + MAX_WIRE and raw[:8] == MAGIC)
                check(1 <= raw[24] <= len(METHODS))
                self._transport_current()  # Recheck the original peer after blocking IO.
                status, result = 0, b""
                try:
                    result = self.dispatch(METHODS[raw[24] - 1], raw[HEADER:])
                except KubeletIngressError as rejected:
                    check(type(rejected) is KubeletIngressError or type(rejected) in REFUSALS)
                    status = rejected.outcome
                reply = MAGIC + raw[8:24] + bytes([status]) + result
                check(self.channel.sendmsg([reply]) == len(reply))
                return status == 0
            except Exception:
                # A transport error never closes/clears the original native owner.
                raise KubeletIngressError() from None

    def handle_whole_once(self):
        """Same original owner, full request then classification/existing effect.

        No partial dispatch, metadata registry or new journal. The loss latch
        only stops this uncertain transport; original native journals survive.
        Merge is not silently primary. Native primary FD remains Go's guard.
        """
        from gpu_platform_evidence import runtime_cri_packets as wire
        from gpu_platform_evidence import runtime_cri_views as views

        from gpu_platform_agent.runtime_kubelet_packet import receive, send

        check(self.pid == os.getpid())
        with self.lock:
            previous = self.channel.gettimeout()
            try:
                check(not self.whole_lost)
                self._transport_current()
                nonce, operation, raw = receive(self.channel, time.monotonic() + 70)
                self._transport_current()
                if operation == wire.EVENT_OPERATION:
                    return self._event_once(nonce, raw)
                check(1 <= operation <= len(wire.METHODS))
                deadline = time.monotonic() + 70
                outcome, result = 0, b""
                try:
                    route = self.classify(wire.METHODS[operation - 1], raw)
                    if route.kind == "primary":
                        outcome = wire.PRIMARY
                    elif route.kind == "merge":
                        if route.method == "/runtime.v1.RuntimeService/GetContainerEvents":
                            from gpu_platform_agent.runtime_kubelet_events import (
                                OriginalKubeletEvents,
                            )

                            if self.event_feed is not None:
                                raise KubeletPreconditionError()
                            self.event_feed = OriginalKubeletEvents(self, route.raw)
                            self.event_nonce = nonce
                            outcome, result = wire.EVENT_OPEN, nonce
                        elif route.method not in views.COMMON_METHODS:
                            raise KubeletPreconditionError()
                        else:
                            outcome, result = self._common_view(route, nonce, deadline)
                    else:
                        result = self.dispatch_selected(route.method, route.raw)
                except KubeletIngressError as rejected:
                    check(type(rejected) is KubeletIngressError or type(rejected) in REFUSALS)
                    outcome = rejected.outcome
                    result = b""  # Late current denial cannot carry a partial successful view.
                limit = wire.MAX_PRIMARY_WIRE if outcome == wire.COMPOSED else MAX_WIRE
                check(type(result) is bytes and len(result) <= limit)
                self._transport_current()
                send(self.channel, nonce, outcome, result, deadline)
                return outcome  # Route/refusal metadata, never release/physical proof.
            except Exception:
                self.whole_lost = self.whole_lost_pin = True
                self._close_events()
                raise KubeletIngressError() from None
            finally:
                try:
                    self.channel.settimeout(previous)
                except OSError:
                    pass  # Original channel loss already latched; no replacement.

    def _common_view(self, route, nonce, deadline):
        from gpu_platform_evidence import runtime_cri_packets as wire
        from gpu_platform_evidence import runtime_cri_views as views

        from gpu_platform_agent.runtime_kubelet_packet import receive, send

        # Same v480/v481 unary body; no dispatch while holding execution.lock.
        def retained():
            with self.execution.lock:
                return self._domain_snapshot(
                    image_service=route.method.startswith("/runtime.v1.ImageService/")
                )

        original = retained()
        self._transport_current()
        try:
            send(self.channel, nonce, wire.MERGE, b"", deadline)
            reply_nonce, phase, primary = receive(self.channel, deadline)
        except Exception:
            raise ValueError("RuntimeKubeletViewTransportLost") from None
        if (
            reply_nonce != nonce
            or phase not in (wire.PRIMARY_REPLY, wire.PRIMARY_ABORT)
            or (phase == wire.PRIMARY_ABORT and primary)
        ):
            raise ValueError("RuntimeKubeletViewPhaseRejected")
        self._transport_current()
        check(original == retained())
        if phase == wire.PRIMARY_ABORT:
            raise KubeletIngressError()
        scoped = self.dispatch(route.method, route.scoped_raw)
        check(original == retained())
        try:
            result = views.compose(original[0], route.method, route.raw, primary, scoped)
        except Exception:
            raise KubeletIngressError() from None
        try:
            self.current()
        except KubeletIngressError:
            check(route.method in OWNED_READS + WHOLE_READS)
            from gpu_platform_agent.runtime_kubelet_owned import review_read

            try:
                review_read(self.execution, route.method)
            except KubeletIngressError:
                raise
            except Exception:
                raise KubeletIngressError() from None
        check(original == retained())
        return wire.COMPOSED, result

    def _domain_snapshot(self, *, image_service=False):
        from gpu_platform_agent.runtime_kubelet_domains import snapshot

        return snapshot(self.execution, image_service=image_service)

    def _close_events(self):
        if self.event_feed is not None:
            self.event_feed.close()
            self.event_feed = None  # Retain last nonce for idempotent own read-close only.

    def _event_once(self, nonce, raw):
        from gpu_platform_evidence import runtime_cri_packets as wire

        from gpu_platform_agent.runtime_kubelet_packet import receive, send

        check(len(raw) == 17 and raw[:16] == self.event_nonce)
        action, primary = raw[16], b""
        check(action in (wire.EVENT_POLL, wire.EVENT_PRIMARY, wire.EVENT_CLOSE))
        check(action == wire.EVENT_CLOSE or self.event_feed is not None)
        if action == wire.EVENT_PRIMARY:
            deadline = time.monotonic() + 70
            send(self.channel, nonce, wire.EVENT_INPUT, b"", deadline)
            response_nonce, phase, primary = receive(self.channel, deadline)
            check(response_nonce == nonce and phase == wire.EVENT_INPUT)
            self._transport_current()
        outcome, result = wire.EVENT_PENDING, b""
        try:
            if action == wire.EVENT_CLOSE:
                self._close_events()  # Read transport only, no native Owned cleanup.
            else:
                feed = self.event_feed
                assert feed is not None  # Exact session/action check above, not a new grant.
                selected = feed.poll(primary if action == wire.EVENT_PRIMARY else None)
                if selected is not None:
                    outcome, result = wire.EVENT_REPLY, selected
        except Exception as error:
            self._close_events()
            outcome = (
                error.outcome
                if isinstance(error, KubeletIngressError) and type(error) in REFUSALS
                else 1
            )
        self._transport_current()
        send(self.channel, nonce, outcome, result, time.monotonic() + 70)
        return outcome

    def close(self):
        """Explicit metadata drain only. Borrowed process handles/native stay open."""
        check(self.pid == os.getpid())
        with self.lock:
            if not self.closed:
                self._close_events()
                self.channel.close()
                self.closed = True
