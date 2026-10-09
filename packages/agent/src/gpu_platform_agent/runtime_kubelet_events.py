"""One original scoped read feed, bounded backpressure, no long owner lock.

The reader only retains raw bytes. Fresh original current/Owned/socket/member
checks bracket each publication on the SAME ingress. Cancel closes this read
transport only: it never stops a Pod, releases a member, or clears Unknown.
"""

import os
import queue
import threading

import grpc
from gpu_platform_evidence import runtime_cri_events as wire
from gpu_platform_evidence.runtime_cri_wire import MAX_WIRE

from gpu_platform_agent.runtime_gpu_host_execution import _pin
from gpu_platform_agent.runtime_kubelet_domains import snapshot
from gpu_platform_agent.runtime_kubelet_ingress import OriginalKubeletIngress
from gpu_platform_agent.runtime_kubelet_outcome import KubeletIngressError, KubeletRequestError
from gpu_platform_agent.runtime_kubelet_owned import review_read
from gpu_platform_agent.scoped_runc import opened


class OriginalKubeletEvents:
    def __init__(self, ingress, raw):
        if type(ingress) is not OriginalKubeletIngress:
            raise KubeletIngressError()
        self.ingress, self.pid = ingress, os.getpid()
        self.closed = threading.Event()
        self.rows: queue.Queue[bytes | Exception | None] = queue.Queue(maxsize=1)
        self.channel = self.call = self.thread = None
        try:
            try:
                wire.request(raw)
            except Exception:
                raise KubeletRequestError() from None
            self._review()
            rpc = ingress.execution.value["rpc"]
            self.channel = grpc.insecure_channel(
                "unix:" + rpc["path"],
                options=[
                    ("grpc.enable_retries", 0),
                    ("grpc.enable_http_proxy", 0),
                    ("grpc.max_send_message_length", MAX_WIRE),
                    ("grpc.max_receive_message_length", MAX_WIRE),
                ],
            )
            # No unary timeout or owner/execution lock for the stream lifetime.
            # IO is read-only, one explicit attempt, never re-opened automatically.
            self.call = self.channel.unary_stream(wire.METHOD)(b"", wait_for_ready=False)
            self._review()
            self.thread = threading.Thread(
                target=self._read, daemon=True, name="original-cri-events"
            )
            self.thread.start()
        except Exception as error:
            self.close()
            if isinstance(error, KubeletIngressError):
                raise
            raise KubeletIngressError() from None

    def __repr__(self):
        return "OriginalKubeletEvents()"

    def _review(self):
        if self.pid != os.getpid() or self.closed.is_set():
            raise KubeletIngressError()
        ingress, frame = self.ingress, self.ingress.execution
        with ingress.lock:
            ingress._transport_current()
            try:
                ingress.current()
            except KubeletIngressError:
                review_read(frame, wire.METHOD)  # Existing original Owned state, not admission.
            with frame.lock:
                retained = snapshot(frame)
                rpc = frame.value["rpc"]
                if frame.rpc_socket is None:
                    raise KubeletIngressError()
                with opened(rpc["path"].rsplit("/", 1)[0], directory=True) as fd:
                    _pin(rpc["parent_pin"]).matches(fd)
                    frame.rpc_socket.matches(fd, rpc["path"].rsplit("/", 1)[1])
            ingress._transport_current()
            return retained

    def _put(self, row):
        while not self.closed.is_set():
            try:
                self.rows.put(row, timeout=0.05)
                return
            except queue.Full:
                continue  # Backpressure, never silently drop/replay original raw.

    def _read(self):
        try:
            call = self.call
            if call is None:
                raise KubeletIngressError()
            for raw in call:
                if self.closed.is_set():
                    return
                if type(raw) is not bytes or len(raw) > MAX_WIRE:
                    raise KubeletIngressError()
                self._put(raw)
            self._put(None)  # One feed EOF is not success of the two-feed view.
        except Exception as error:
            self._put(error)

    def poll(self, primary=None):
        """One short owner turn. No native next()/wait/join under either lock."""
        try:
            return self._poll(primary)
        except Exception as error:
            self.close()
            if isinstance(error, KubeletIngressError):
                raise
            raise KubeletIngressError() from None

    def _poll(self, primary):
        before = self._review()
        if primary is not None:
            result = wire.select(before[0].original, primary, scoped=False)
        else:
            result = None
            for _ in range(8):  # Bounded foreign-store filtering per turn.
                try:
                    row = self.rows.get_nowait()
                except queue.Empty:
                    break
                if row is None or isinstance(row, Exception):
                    self.close()
                    raise KubeletIngressError()
                result = wire.select(before[0].original, row, scoped=True)
                if result is not None:
                    break
        if before != self._review():
            raise KubeletIngressError()
        return result

    def close(self):
        if self.pid != os.getpid():
            raise KubeletIngressError()
        self.closed.set()
        if self.call is not None:
            self.call.cancel()
        if self.channel is not None:
            self.channel.close()
        # No join while owner is held. Reader observes closed with <=50ms queue
        # backpressure checks; grpc cancellation interrupts native receive.
