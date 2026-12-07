"""Zero-dependency W3C Trace Context (traceparent) propagation, structured JSON logs, and OTLP/HTTP export."""

from __future__ import annotations

import contextvars
import json
import logging
import os
import queue
import re
import secrets
import threading
import time
import urllib.request
from dataclasses import dataclass
from typing import Any

TRACEPARENT_RE = re.compile(r"^([0-9a-f]{2})-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$")
_CURRENT_TRACE: contextvars.ContextVar[TraceContext | None] = contextvars.ContextVar(
    "gpu_platform_trace_context", default=None
)
_LOGGER = logging.getLogger("gpu_platform.telemetry")


@dataclass(frozen=True)
class TraceContext:
    trace_id: str
    span_id: str
    parent_span_id: str | None = None
    flags: str = "01"

    @property
    def traceparent(self) -> str:
        return f"00-{self.trace_id}-{self.span_id}-{self.flags}"


def parse_or_create_trace(header_value: str | None) -> TraceContext:
    """Parse an incoming W3C `traceparent` header or start a fresh 128-bit trace."""
    new_span = secrets.token_hex(8)
    if header_value:
        m = TRACEPARENT_RE.match(header_value.strip().lower())
        if m:
            _ver, trace_id, parent_span, flags = m.groups()
            if trace_id != "0" * 32 and parent_span != "0" * 16:
                return TraceContext(
                    trace_id=trace_id,
                    span_id=new_span,
                    parent_span_id=parent_span,
                    flags=flags,
                )
    return TraceContext(trace_id=secrets.token_hex(16), span_id=new_span)


def current_trace() -> TraceContext | None:
    return _CURRENT_TRACE.get()


class OtlpSpanExporter:
    """Non-blocking background OTLP/HTTP JSON span exporter (zero third-party deps)."""

    def __init__(
        self,
        endpoint: str | None = None,
        *,
        service_name: str = "gpu-platform-api",
        timeout_seconds: float = 2.0,
        max_queue: int = 2048,
    ) -> None:
        self.endpoint = (
            endpoint if endpoint is not None else os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "")
        ).strip()
        self.service_name = service_name
        self.timeout_seconds = timeout_seconds
        self._queue: queue.Queue[dict[str, Any]] = queue.Queue(maxsize=max_queue)
        self._recent: list[dict[str, Any]] = []
        self._lock = threading.Lock()
        self._worker: threading.Thread | None = None
        if self.endpoint:
            self._worker = threading.Thread(target=self._loop, daemon=True)
            self._worker.start()

    def build_otlp_payload(self, spans: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "resourceSpans": [
                {
                    "resource": {
                        "attributes": [
                            {"key": "service.name", "value": {"stringValue": self.service_name}}
                        ]
                    },
                    "scopeSpans": [
                        {
                            "scope": {"name": "gpu_platform.transport.tracing", "version": "1.0.0"},
                            "spans": spans,
                        }
                    ],
                }
            ]
        }

    def record(
        self,
        ctx: TraceContext,
        *,
        name: str,
        start_ns: int,
        end_ns: int,
        status_code: int,
        attributes: dict[str, str | int],
    ) -> dict[str, Any]:
        span: dict[str, Any] = {
            "traceId": ctx.trace_id,
            "spanId": ctx.span_id,
            "name": name,
            "kind": 2,  # SPAN_KIND_SERVER
            "startTimeUnixNano": str(start_ns),
            "endTimeUnixNano": str(end_ns),
            "attributes": [
                {
                    "key": k,
                    "value": (
                        {"intValue": str(v)} if isinstance(v, int) else {"stringValue": str(v)}
                    ),
                }
                for k, v in attributes.items()
            ],
            "status": {"code": 2 if status_code >= 500 else 1},
        }
        if ctx.parent_span_id:
            span["parentSpanId"] = ctx.parent_span_id
        with self._lock:
            self._recent.append(span)
            if len(self._recent) > 200:
                self._recent = self._recent[-200:]
        if self.endpoint:
            try:
                self._queue.put_nowait(span)
            except queue.Full:
                pass
        return span

    def recent_spans(self) -> list[dict[str, Any]]:
        with self._lock:
            return list(self._recent)

    def _send_batch(self, spans: list[dict[str, Any]]) -> None:
        if not self.endpoint or not spans:
            return
        url = (
            self.endpoint
            if self.endpoint.endswith("/v1/traces")
            else self.endpoint.rstrip("/") + "/v1/traces"
        )
        raw = json.dumps(self.build_otlp_payload(spans)).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=raw,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds):
                pass
        except Exception:
            # Telemetry export must never affect API availability
            return

    def _loop(self) -> None:
        while True:
            first = self._queue.get()
            batch = [first]
            while len(batch) < 32:
                try:
                    batch.append(self._queue.get_nowait())
                except queue.Empty:
                    break
            self._send_batch(batch)


class TracingMiddleware:
    """ASGI middleware injecting W3C traceparent, X-Trace-Id, structured logs, and OTLP spans."""

    def __init__(
        self,
        app,
        *,
        exporter: OtlpSpanExporter | None = None,
        structured_logs: bool | None = None,
    ) -> None:
        self.app = app
        self.exporter = exporter or OtlpSpanExporter()
        self.structured_logs = (
            os.environ.get("GPU_PLATFORM_STRUCTURED_LOGS", "false").lower() == "true"
            if structured_logs is None
            else structured_logs
        )

    @staticmethod
    def _extract_traceparent(scope: dict[str, Any]) -> str | None:
        for name, value in scope.get("headers") or ():
            if name.lower() == b"traceparent":
                return value.decode("ascii", errors="ignore")
        return None

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        ctx = parse_or_create_trace(self._extract_traceparent(scope))
        token = _CURRENT_TRACE.set(ctx)
        start_ns = time.time_ns()
        method = scope.get("method", "GET")
        path = scope.get("path", "/")
        status_holder = [500]

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                status_holder[0] = int(message["status"])
                headers = list(message.get("headers") or [])
                headers.append((b"traceparent", ctx.traceparent.encode("ascii")))
                headers.append((b"x-trace-id", ctx.trace_id.encode("ascii")))
                message = {**message, "headers": headers}
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            end_ns = time.time_ns()
            _CURRENT_TRACE.reset(token)
            self.exporter.record(
                ctx,
                name=f"{method} {path}",
                start_ns=start_ns,
                end_ns=end_ns,
                status_code=status_holder[0],
                attributes={
                    "http.method": method,
                    "http.target": path,
                    "http.status_code": status_holder[0],
                },
            )
            if self.structured_logs:
                _LOGGER.info(
                    json.dumps(
                        {
                            "event": "http_request",
                            "trace_id": ctx.trace_id,
                            "span_id": ctx.span_id,
                            "parent_span_id": ctx.parent_span_id,
                            "method": method,
                            "path": path,
                            "status": status_holder[0],
                            "duration_ms": round((end_ns - start_ns) / 1_000_000.0, 2),
                        },
                        separators=(",", ":"),
                    )
                )
