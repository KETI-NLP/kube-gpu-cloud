"""NRI unary observation session on an injected socket. No live socket dial or mutations.

P-01 fake-peer implementation: sink.append must durably commit the projected batch
before returning. Such an ACK is not allocation, physical release, or accounting.
"""

import re
import socket
import time
from typing import Protocol
from uuid import uuid4

from gpu_platform_evidence import digest
from gpu_platform_evidence.node_observation import uuid
from gpu_platform_evidence.nri_wire import (
    PLUGIN,
    RUNTIME,
    Decoder,
    Frame,
    decode,
    message,
    pack,
    require,
)

SERVICE = "nri.pkg.api.v1alpha1."
EVENTS = {4: "Create", 5: "PostCreate", 6: "Start", 7: "PostStart", 10: "Stop", 11: "Remove"}
EVENT_MASK = sum(1 << (number - 1) for number in EVENTS)
MAX_OBJECTS = 1024
MAX_CALLBACKS = 10000


class ProjectionSink(Protocol):
    def append(self, record: dict) -> None: ...


def text(value: str, pattern: str, maximum: int = 253) -> str:
    require(
        isinstance(value, str) and len(value) <= maximum and bool(re.fullmatch(pattern, value)),
        "InvalidProjectionField",
    )
    return value


def pod_projection(pod) -> dict:
    uuid(pod.uid)
    return {
        "id": text(pod.id, r"[a-f0-9]{64}", 64),
        "uid": pod.uid,
        "namespace": text(pod.namespace, r"[a-z0-9][a-z0-9.-]*"),
        "name": text(pod.name, r"[a-z0-9][a-z0-9.-]*"),
        "runtime_handler": text(pod.runtime_handler, r"[a-z0-9.-]*", 128),
    }


def container_projection(container) -> dict:
    require(container.state in range(5), "UnsupportedContainerState")
    times = {}
    for name in ("created_at", "started_at", "finished_at"):
        value = getattr(container, name)
        require(value >= 0, "InvalidSourceTimestamp")
        times[name] = value or None
    return {
        "id": text(container.id, r"[a-f0-9]{64}", 64),
        "pod_sandbox_id": text(container.pod_sandbox_id, r"[a-f0-9]{64}", 64),
        "name": text(container.name, r"[a-z0-9][a-z0-9-]*", 63),
        "state": container.state,
        **times,
    }


class NriObserverSession:
    def __init__(
        self,
        connection: socket.socket,
        sink: ProjectionSink,
        pod_uids: frozenset[str],
        *,
        runtime_name: str,
        runtime_version: str,
    ):
        require(type(pod_uids) is frozenset and 0 < len(pod_uids) <= 64, "InvalidPodAllowlist")
        for value in pod_uids:
            uuid(value)
        require(bool(runtime_name) and bool(runtime_version), "RuntimePinRequired")
        self.connection, self.sink, self.pod_uids = connection, sink, pod_uids
        self.runtime_name, self.runtime_version = runtime_name, runtime_version
        self.session_id = str(uuid4())
        self.decoder = Decoder()
        self.state = "New"
        self.registered = False
        self.sequence = 0
        self.head = "0" * 64
        self.streams: set[int] = set()
        self.pods: dict[str, dict] = {}
        self.containers: dict[str, dict] = {}
        self.sync_count = 0
        self.gap_reason: str | None = None
        self.pending_record: dict | None = None
        self.sink_uncertain = False
        self.callback_stream: int | None = None

    @property
    def ready(self) -> bool:
        return self.registered and self.state == "Observing"

    def _emit(self, kind: str, projections: list[dict]) -> None:
        body = {
            "schema": "nri-projection-v1",
            "session_id": self.session_id,
            "sequence": self.sequence + 1,
            "rpc_stream": self.callback_stream,
            "previous_hash": self.head,
            "kind": kind,
            "projection": projections,
            "origin": "reconcile" if kind == "Synchronize" else "callback",
            "wire_preserved": False,
            "accounting_eligible": False,
            "release_verified": False,
            "execution_enabled": False,
        }
        head = digest(body)
        require(not self.sink_uncertain, "SinkOutcomeUnknown")
        self.pending_record = {"body": body, "head": head}
        try:
            self.sink.append(self.pending_record)
        except Exception:
            self.sink_uncertain = True
            raise
        self.pending_record = None
        self.sequence += 1
        self.head = head

    def _send(self, frame: Frame) -> None:
        self.connection.sendall(pack(frame))

    def start(self, *, timeout: float = 2.0) -> None:
        require(self.state == "New" and 0 < timeout <= 30, "InvalidSessionStart")
        self.connection.settimeout(timeout)
        self.state = "Registering"
        payload = message("RegisterPluginRequest")(
            plugin_name="gpu-platform-observer", plugin_idx="90"
        )
        request = message("ttrpc.Request")(
            service=SERVICE + "Runtime",
            method="RegisterPlugin",
            payload=payload.SerializeToString(),
            timeout_nano=int(timeout * 1e9),
        )
        try:
            self._send(Frame(RUNTIME, 1, 1, request.SerializeToString()))
        except OSError:
            self._gap("TransportWriteFailed")
            raise

    def _gap(self, reason: str) -> None:
        if self.state in ("Gap", "Closed"):
            return
        self.state, self.gap_reason = "Gap", reason
        self.pods.clear()
        self.containers.clear()
        try:
            if not self.sink_uncertain:
                self._emit("Gap", [{"reason": reason}])
        except Exception:
            # A failing sink cannot be turned into a successful/durable ACK.
            pass
        self.connection.close()

    def close(self) -> None:
        self._gap("LocalClose")
        self.connection.close()

    def poll(self, *, timeout: float = 2.0, allow_idle: bool = False) -> int:
        require(
            self.state not in ("New", "Gap", "Closed")
            and 0 < timeout <= 30
            and type(allow_idle) is bool,
            "SessionNotActive",
        )
        deadline = time.monotonic() + timeout
        try:
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    if allow_idle and self.ready and not self.decoder.partial:
                        return 0
                    raise TimeoutError
                self.connection.settimeout(remaining)
                try:
                    raw = self.connection.recv(16384)
                except TimeoutError:
                    if allow_idle and self.ready and not self.decoder.partial:
                        return 0
                    raise
                if not raw:
                    self.decoder.eof()
                    raise EOFError
                frames = self.decoder.feed(raw)
                if frames:
                    for frame in frames:
                        self._handle(frame)
                    return len(frames)
        except TimeoutError:
            self._gap("TransportTimeout")
            raise
        except EOFError:
            self._gap("TransportEOF")
            raise
        except (ValueError, OSError):
            self._gap("ProtocolOrSinkFailure")
            raise
        except Exception:
            self._gap("SinkFailure")
            raise

    def _handle(self, frame: Frame) -> None:
        require(self.state not in ("Gap", "Closed"), "SessionClosed")
        if frame.channel == RUNTIME:
            require(
                frame.kind == 2 and frame.stream == 1 and not self.registered,
                "UnexpectedRuntimeResponse",
            )
            response = decode("ttrpc.Response", frame.payload)
            require(response.status.code == 0, "RegistrationRejected")
            decode("Empty", response.payload)
            self.registered = True
            return
        require(frame.channel == PLUGIN and frame.kind == 1, "UnexpectedPluginFrame")
        require(
            frame.stream not in self.streams and len(self.streams) < MAX_CALLBACKS,
            "StreamReuseOrLimit",
        )
        self.streams.add(frame.stream)
        self.callback_stream = frame.stream
        request = decode("ttrpc.Request", frame.payload)
        require(
            request.service == SERVICE + "Plugin" and request.timeout_nano >= 0, "UnexpectedService"
        )
        # Metadata/config/args/env/annotations are never copied into the sink or error text.
        result = self._dispatch(request.method, request.payload)
        response = message("ttrpc.Response")(payload=result.SerializeToString())
        self._send(Frame(PLUGIN, frame.stream, 2, response.SerializeToString()))
        self.callback_stream = None
        if request.method == "Shutdown":
            self.state = "Closed"
            self.connection.close()

    def _dispatch(self, method: str, payload: bytes):
        if method == "Configure":
            require(self.state == "Registering", "ConfigureOutOfOrder")
            request = decode("ConfigureRequest", payload)
            # kubelet reports ``containerd://2.x`` while containerd's NRI
            # ConfigureRequest uses its build version ``v2.x``.  Bind both to
            # the same already-pinned node version and project only the
            # registration spelling; do not accept arbitrary normalization.
            runtime_version_matches = request.runtime_version == self.runtime_version or (
                not self.runtime_version.startswith("v")
                and request.runtime_version == "v" + self.runtime_version
            )
            require(
                request.runtime_name == self.runtime_name and runtime_version_matches,
                "RuntimePinMismatch",
            )
            self._emit(
                "Configure",
                [
                    {
                        "runtime_name": self.runtime_name,
                        "runtime_version": self.runtime_version,
                    }
                ],
            )
            self.state = "Synchronizing"
            return message("ConfigureResponse")(events=EVENT_MASK)
        if method == "Synchronize":
            require(self.state == "Synchronizing", "SynchronizeOutOfOrder")
            request = decode("SynchronizeRequest", payload)
            self.sync_count += len(request.pods) + len(request.containers)
            require(self.sync_count <= MAX_OBJECTS, "SyncObjectLimit")
            for pod in request.pods:
                if pod.uid in self.pod_uids:
                    projected = pod_projection(pod)
                    require(
                        projected["id"] not in self.pods
                        and all(p["uid"] != pod.uid for p in self.pods.values()),
                        "DuplicateSyncPod",
                    )
                    self.pods[projected["id"]] = projected
            for container in request.containers:
                projected = container_projection(container)
                require(projected["id"] not in self.containers, "DuplicateSyncContainer")
                self.containers[projected["id"]] = projected
            if not request.more:
                projections = [
                    {
                        "pod": self.pods[c["pod_sandbox_id"]],
                        "container": c,
                        "assessment": "RecoveredUnproven",
                    }
                    for c in self.containers.values()
                    if c["pod_sandbox_id"] in self.pods
                ]
                self._emit("Synchronize", projections)
                self.pods.clear()
                self.containers.clear()
                self.state = "Observing"
            return message("SynchronizeResponse")(more=request.more)
        if method == "Shutdown":
            decode("Empty", payload)
            self._emit("Gap", [{"reason": "RuntimeShutdown"}])
            return message("Empty")()
        require(self.state == "Observing", "CallbackBeforeSynchronize")
        if method in ("CreateContainer", "StopContainer"):
            request = decode(method + "Request", payload)
            kind = "Create" if method == "CreateContainer" else "Stop"
            response = message(method + "Response")()
        elif method == "StateChange":
            request = decode("StateChangeEvent", payload)
            require(request.event in {5, 6, 7, 11}, "UnsupportedStateEvent")
            kind, response = EVENTS[request.event], message("Empty")()
        else:
            raise ValueError("UnsupportedMethod")
        selected = []
        if request.pod.uid in self.pod_uids:
            pod, container = pod_projection(request.pod), container_projection(request.container)
            require(container["pod_sandbox_id"] == pod["id"], "SandboxMismatch")
            selected = [{"pod": pod, "container": container}]
        self._emit(kind, selected)
        return response
