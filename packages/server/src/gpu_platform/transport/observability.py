"""Native Prometheus /metrics exposition and per-client token-bucket rate limiting."""

from __future__ import annotations

import hashlib
import os
import re
import threading
import time
from typing import Any

from fastapi.responses import JSONResponse, PlainTextResponse

UUID_SEGMENT_RE = re.compile(
    r"/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}(?=/|$)",
    re.IGNORECASE,
)
LATENCY_BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0)
PROMETHEUS_CONTENT_TYPE = "text/plain; version=0.0.4; charset=utf-8"
BYPASS_RATE_LIMIT_PATHS = frozenset({"/health/ready", "/metrics", "/ui"})


def normalize_path(path: str) -> str:
    """Collapse UUID path segments so metric label cardinality stays bounded."""
    if not path:
        return "/"
    return UUID_SEGMENT_RE.sub("/{id}", path)


class MetricsRegistry:
    """Thread-safe zero-dependency Prometheus metrics collector."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._requests: dict[tuple[str, str, str], int] = {}
        self._duration_buckets: dict[float, int] = {b: 0 for b in LATENCY_BUCKETS}
        self._duration_inf: int = 0
        self._duration_sum: float = 0.0
        self._rate_limited: int = 0
        self._started_at: float = time.time()

    def observe_request(self, method: str, path: str, status: int, duration_s: float) -> None:
        norm = normalize_path(path)
        key = (method.upper(), norm, str(status))
        with self._lock:
            self._requests[key] = self._requests.get(key, 0) + 1
            self._duration_sum += max(0.0, duration_s)
            self._duration_inf += 1
            for bound in LATENCY_BUCKETS:
                if duration_s <= bound:
                    self._duration_buckets[bound] += 1

    def inc_rate_limited(self) -> None:
        with self._lock:
            self._rate_limited += 1

    def render(self, db_snapshot: dict[str, Any] | None = None) -> str:
        lines: list[str] = [
            "# HELP gpu_platform_uptime_seconds Process uptime in seconds.",
            "# TYPE gpu_platform_uptime_seconds gauge",
            f"gpu_platform_uptime_seconds {max(0.0, time.time() - self._started_at):.3f}",
            "# HELP gpu_platform_http_requests_total Total HTTP requests handled by API.",
            "# TYPE gpu_platform_http_requests_total counter",
        ]
        with self._lock:
            for (method, path, status), count in sorted(self._requests.items()):
                esc_path = path.replace("\\", "\\\\").replace('"', '\\"')
                lines.append(
                    f'gpu_platform_http_requests_total{{method="{method}",path="{esc_path}",status="{status}"}} {count}'
                )
            lines.extend(
                [
                    "# HELP gpu_platform_http_request_duration_seconds HTTP request latency histogram.",
                    "# TYPE gpu_platform_http_request_duration_seconds histogram",
                ]
            )
            for bound in LATENCY_BUCKETS:
                lines.append(
                    f'gpu_platform_http_request_duration_seconds_bucket{{le="{bound}"}} {self._duration_buckets[bound]}'
                )
            lines.append(
                f'gpu_platform_http_request_duration_seconds_bucket{{le="+Inf"}} {self._duration_inf}'
            )
            lines.append(f"gpu_platform_http_request_duration_seconds_sum {self._duration_sum:.6f}")
            lines.append(f"gpu_platform_http_request_duration_seconds_count {self._duration_inf}")
            lines.extend(
                [
                    "# HELP gpu_platform_rate_limited_total Total HTTP 429 responses from global rate limiter.",
                    "# TYPE gpu_platform_rate_limited_total counter",
                    f"gpu_platform_rate_limited_total {self._rate_limited}",
                ]
            )

        if db_snapshot is not None:
            lines.extend(
                [
                    "# HELP gpu_platform_db_scrape_ok Whether live DB metrics scrape succeeded (1=ok, 0=error).",
                    "# TYPE gpu_platform_db_scrape_ok gauge",
                    f"gpu_platform_db_scrape_ok {1 if db_snapshot.get('ok') else 0}",
                ]
            )
            if db_snapshot.get("ok"):
                gauges = [
                    (
                        "gpu_platform_reservations_active",
                        "Current active Held/Bound GPU reservations.",
                        "gauge",
                        int(db_snapshot.get("active_reservations", 0)),
                    ),
                    (
                        "gpu_platform_credit_holds_unknown",
                        "Current Unknown credit holds awaiting formal disposition.",
                        "gauge",
                        int(db_snapshot.get("unknown_holds", 0)),
                    ),
                    (
                        "gpu_platform_credit_holds_unknown_microcredits",
                        "Total unconsumed microcredits in Unknown credit holds.",
                        "gauge",
                        int(db_snapshot.get("unknown_hold_microcredits", 0)),
                    ),
                    (
                        "gpu_platform_serving_groups_settled_total",
                        "Total settled serving groups.",
                        "counter",
                        int(db_snapshot.get("settled_groups", 0)),
                    ),
                    (
                        "gpu_platform_ledger_settled_gpu_ms_total",
                        "Total settled GPU milliseconds recorded in append-only ledger.",
                        "counter",
                        int(db_snapshot.get("settled_gpu_ms", 0)),
                    ),
                    (
                        "gpu_platform_credit_charged_microcredits_total",
                        "Total microcredits charged in append-only credit postings.",
                        "counter",
                        int(db_snapshot.get("charged_microcredits", 0)),
                    ),
                ]
                for name, help_text, kind, value in gauges:
                    lines.append(f"# HELP {name} {help_text}")
                    lines.append(f"# TYPE {name} {kind}")
                    lines.append(f"{name} {value}")
        return "\n".join(lines) + "\n"


def scrape_db_metrics(uow_factory) -> dict[str, Any]:
    """Run a bounded read-only aggregate query for Prometheus business KPIs."""
    try:
        with uow_factory() as u:
            row = u.conn.execute(
                """
                SELECT
                  (SELECT count(*) FROM control.reservations WHERE state IN ('Held', 'Bound') AND gpu > 0) AS active_reservations,
                  (SELECT count(*) FROM control.credit_holds WHERE state = 'Unknown') AS unknown_holds,
                  (SELECT coalesce(sum(unconsumed_microcredits), 0) FROM control.credit_holds WHERE state = 'Unknown') AS unknown_hold_microcredits,
                  (SELECT count(*) FROM control.serving_groups WHERE state = 'Settled') AS settled_groups,
                  (SELECT coalesce(sum(gpu_ms), 0) FROM control.ledger) AS settled_gpu_ms,
                  (SELECT coalesce(sum(abs(amount_microcredits)), 0) FROM control.credit_postings WHERE kind = 'Charge') AS charged_microcredits
                """
            ).fetchone()
        if row is None:
            return {"ok": False}
        return {"ok": True, **dict(row)}
    except Exception:
        return {"ok": False}


class TokenBucketRateLimiter:
    """In-memory per-client token bucket limiter keyed by credential hash or peer IP."""

    def __init__(self, *, requests_per_minute: float, burst: int) -> None:
        self.rate_per_sec = max(0.0, float(requests_per_minute)) / 60.0
        self.capacity = max(1.0, float(burst))
        self._lock = threading.Lock()
        self._buckets: dict[str, tuple[float, float]] = {}

    def allow(self, key: str, *, now: float | None = None) -> tuple[bool, float]:
        if self.rate_per_sec <= 0:
            return True, 0.0
        ts = time.monotonic() if now is None else now
        with self._lock:
            # Bound table size safely to avoid unbounded memory growth under IP spray
            if len(self._buckets) > 4096:
                cutoff = ts - 300.0
                self._buckets = {k: v for k, v in self._buckets.items() if v[1] >= cutoff}
            tokens, last = self._buckets.get(key, (self.capacity, ts))
            tokens = min(self.capacity, tokens + max(0.0, ts - last) * self.rate_per_sec)
            if tokens >= 1.0:
                self._buckets[key] = (tokens - 1.0, ts)
                return True, 0.0
            retry_after = (1.0 - tokens) / self.rate_per_sec
            self._buckets[key] = (tokens, ts)
            return False, retry_after


class ObservabilityMiddleware:
    """ASGI middleware combining Prometheus latency/status metrics and optional rate limiting."""

    def __init__(
        self,
        app,
        *,
        registry: MetricsRegistry,
        limiter: TokenBucketRateLimiter | None = None,
    ) -> None:
        self.app = app
        self.registry = registry
        self.limiter = limiter

    @staticmethod
    def _client_key(scope: dict[str, Any]) -> str:
        for name, value in scope.get("headers") or ():
            if name.lower() == b"authorization" and value.startswith(b"Bearer "):
                digest = hashlib.sha256(value[7:]).hexdigest()[:16]
                return f"tok:{digest}"
        client = scope.get("client")
        host = client[0] if client else "unknown"
        return f"ip:{host}"

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        path = scope.get("path", "/")
        method = scope.get("method", "GET")
        t0 = time.monotonic()
        if self.limiter is not None and path not in BYPASS_RATE_LIMIT_PATHS:
            allowed, retry_after = self.limiter.allow(self._client_key(scope))
            if not allowed:
                self.registry.inc_rate_limited()
                wait_sec = max(1, int(retry_after + 0.999))
                response = JSONResponse(
                    {
                        "error": {
                            "code": "RateLimited",
                            "message": "요청 한도를 초과했습니다. 잠시 후 다시 시도하세요.",
                            "retryable": True,
                        }
                    },
                    status_code=429,
                    headers={"Retry-After": str(wait_sec)},
                )
                self.registry.observe_request(method, path, 429, time.monotonic() - t0)
                return await response(scope, receive, send)

        status_holder = [500]

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                status_holder[0] = int(message["status"])
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            self.registry.observe_request(method, path, status_holder[0], time.monotonic() - t0)


def default_rate_limiter() -> TokenBucketRateLimiter | None:
    """Build rate limiter from env (default 600 req/min, burst 120; set 0 to disable)."""
    rpm = float(os.environ.get("GPU_PLATFORM_RATE_LIMIT_RPM", "600"))
    burst = int(os.environ.get("GPU_PLATFORM_RATE_LIMIT_BURST", "120"))
    if rpm <= 0:
        return None
    return TokenBucketRateLimiter(requests_per_minute=rpm, burst=burst)


def register_observability_routes(app, registry: MetricsRegistry, uow_factory, run) -> None:
    @app.get("/metrics", include_in_schema=False)
    def prometheus_metrics():
        snapshot = run(lambda: scrape_db_metrics(uow_factory))
        return PlainTextResponse(registry.render(snapshot), media_type=PROMETHEUS_CONTENT_TYPE)
