"""OpenAI-compatible Inference Gateway (/v1/models, /v1/chat/completions, /v1/embeddings)
with exact token metering and Scale-to-Zero activity tracking."""

from __future__ import annotations

import json
import os
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

from fastapi import Header, Request
from fastapi.responses import JSONResponse, StreamingResponse


@dataclass
class ModelBackend:
    model_id: str
    upstream_url: str
    api_key: str = ""
    microcredits_per_1k_prompt: int = 10
    microcredits_per_1k_completion: int = 30
    replicas: int = 1
    owned_by: str = "gpu-platform"


class ScaleToZeroTracker:
    """Tracks per-model request activity, triggers wake on cold start, and detects idle models."""

    def __init__(
        self,
        backends: dict[str, ModelBackend] | None = None,
        *,
        idle_timeout_seconds: float | None = None,
        wake_hook: Callable[[ModelBackend], bool] | None = None,
        scale_down_hook: Callable[[ModelBackend], bool] | None = None,
    ) -> None:
        self._lock = threading.Lock()
        self._backends: dict[str, ModelBackend] = dict(backends or {})
        self.idle_timeout_seconds = (
            float(os.environ.get("GPU_PLATFORM_SCALE_TO_ZERO_IDLE_S", "900"))
            if idle_timeout_seconds is None
            else float(idle_timeout_seconds)
        )
        self._last_active: dict[str, float] = {}
        self._wake_hook = wake_hook
        self._scale_down_hook = scale_down_hook
        self.wake_count: int = 0
        self.scale_down_count: int = 0
        self.prompt_tokens_total: int = 0
        self.completion_tokens_total: int = 0
        self.requests_total: int = 0

    def register(self, backend: ModelBackend) -> None:
        with self._lock:
            self._backends[backend.model_id] = backend
            if backend.replicas > 0:
                self._last_active.setdefault(backend.model_id, time.monotonic())

    def list_backends(self) -> list[ModelBackend]:
        with self._lock:
            return list(self._backends.values())

    def get(self, model_id: str) -> ModelBackend | None:
        with self._lock:
            return self._backends.get(model_id)

    def touch_and_ensure_awake(
        self, model_id: str, *, now: float | None = None
    ) -> ModelBackend | None:
        ts = time.monotonic() if now is None else now
        with self._lock:
            backend = self._backends.get(model_id)
            if backend is None:
                return None
            needs_wake = backend.replicas <= 0
            self._last_active[model_id] = ts
        if needs_wake:
            ok = True if self._wake_hook is None else bool(self._wake_hook(backend))
            if not ok:
                return None
            with self._lock:
                backend.replicas = 1
                self.wake_count += 1
        return backend

    def record_usage(self, prompt_tokens: int, completion_tokens: int) -> None:
        with self._lock:
            self.requests_total += 1
            self.prompt_tokens_total += max(0, int(prompt_tokens))
            self.completion_tokens_total += max(0, int(completion_tokens))

    def reconcile_idle(self, *, now: float | None = None) -> list[str]:
        """Scale down active models that have been idle longer than `idle_timeout_seconds`."""
        ts = time.monotonic() if now is None else now
        to_scale: list[ModelBackend] = []
        with self._lock:
            for mid, backend in self._backends.items():
                if backend.replicas <= 0:
                    continue
                last = self._last_active.get(mid, ts)
                if (ts - last) >= self.idle_timeout_seconds:
                    to_scale.append(backend)
        scaled: list[str] = []
        for backend in to_scale:
            ok = True if self._scale_down_hook is None else bool(self._scale_down_hook(backend))
            if ok:
                with self._lock:
                    backend.replicas = 0
                    self.scale_down_count += 1
                scaled.append(backend.model_id)
        return scaled

    def stats(self) -> dict[str, int]:
        with self._lock:
            return {
                "requests_total": self.requests_total,
                "prompt_tokens_total": self.prompt_tokens_total,
                "completion_tokens_total": self.completion_tokens_total,
                "wake_count": self.wake_count,
                "scale_down_count": self.scale_down_count,
                "active_models": sum(1 for b in self._backends.values() if b.replicas > 0),
                "scaled_to_zero_models": sum(1 for b in self._backends.values() if b.replicas <= 0),
            }


def load_backends_from_env() -> dict[str, ModelBackend]:
    """Load OpenAI upstream model backends from `GPU_PLATFORM_OPENAI_BACKENDS_JSON`."""
    raw = os.environ.get("GPU_PLATFORM_OPENAI_BACKENDS_JSON", "").strip()
    if not raw:
        return {}
    try:
        items = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    out: dict[str, ModelBackend] = {}
    if isinstance(items, list):
        for item in items:
            if (
                not isinstance(item, dict)
                or not item.get("model_id")
                or not item.get("upstream_url")
            ):
                continue
            b = ModelBackend(
                model_id=str(item["model_id"]),
                upstream_url=str(item["upstream_url"]).rstrip("/"),
                api_key=str(item.get("api_key", "")),
                microcredits_per_1k_prompt=int(item.get("microcredits_per_1k_prompt", 10)),
                microcredits_per_1k_completion=int(item.get("microcredits_per_1k_completion", 30)),
                replicas=int(item.get("replicas", 1)),
                owned_by=str(item.get("owned_by", "gpu-platform")),
            )
            out[b.model_id] = b
    return out


def estimate_microcredits(backend: ModelBackend, prompt_tokens: int, completion_tokens: int) -> int:
    p_cost = (max(0, prompt_tokens) * backend.microcredits_per_1k_prompt + 999) // 1000
    c_cost = (max(0, completion_tokens) * backend.microcredits_per_1k_completion + 999) // 1000
    return max(0, p_cost + c_cost)


def _forward_json(
    backend: ModelBackend, path: str, body: dict[str, Any], timeout_s: float = 60.0
) -> dict[str, Any]:
    headers = {"Content-Type": "application/json"}
    if backend.api_key:
        headers["Authorization"] = f"Bearer {backend.api_key}"
    req = urllib.request.Request(
        f"{backend.upstream_url}{path}",
        data=json.dumps(body).encode("utf-8"),
        method="POST",
        headers=headers,
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        return json.loads(resp.read().decode("utf-8"))


def register_openai_gateway_routes(
    app,
    service,
    run,
    token_parser,
    *,
    tracker: ScaleToZeroTracker | None = None,
    metrics_registry=None,
) -> ScaleToZeroTracker:
    gw = tracker if tracker is not None else ScaleToZeroTracker(load_backends_from_env())
    app.state.openai_gateway = gw

    @app.get("/v1/models", include_in_schema=False)
    def list_openai_models(authorization: str | None = Header(default=None)):
        credential = token_parser(authorization)
        run(lambda: service.me(credential))
        now_ts = int(time.time())
        data = [
            {
                "id": b.model_id,
                "object": "model",
                "created": now_ts,
                "owned_by": b.owned_by,
                "gpu_platform": {
                    "replicas": b.replicas,
                    "microcredits_per_1k_prompt": b.microcredits_per_1k_prompt,
                    "microcredits_per_1k_completion": b.microcredits_per_1k_completion,
                },
            }
            for b in gw.list_backends()
        ]
        return JSONResponse({"object": "list", "data": data})

    @app.post("/v1/chat/completions", include_in_schema=False)
    async def chat_completions(request: Request, authorization: str | None = Header(default=None)):
        credential = token_parser(authorization)
        run(lambda: service.me(credential))
        try:
            body = await request.json()
        except Exception:
            return JSONResponse(
                {"error": {"message": "Invalid JSON body", "type": "invalid_request_error"}},
                status_code=400,
            )
        model_id = str(body.get("model", "")).strip()
        if not model_id or not isinstance(body.get("messages"), list):
            return JSONResponse(
                {
                    "error": {
                        "message": "Both 'model' and 'messages' list are required.",
                        "type": "invalid_request_error",
                    }
                },
                status_code=400,
            )

        backend = gw.touch_and_ensure_awake(model_id)
        if backend is None:
            return JSONResponse(
                {
                    "error": {
                        "message": f"Model '{model_id}' is not registered or failed to wake.",
                        "type": "invalid_request_error",
                        "code": "model_not_found",
                    }
                },
                status_code=404,
            )

        is_stream = bool(body.get("stream", False))
        if not is_stream:
            try:
                upstream = _forward_json(backend, "/v1/chat/completions", body)
            except (urllib.error.URLError, OSError, json.JSONDecodeError) as exc:
                return JSONResponse(
                    {
                        "error": {
                            "message": f"Upstream inference backend unavailable: {exc}",
                            "type": "api_error",
                        }
                    },
                    status_code=502,
                )
            usage = upstream.get("usage") or {}
            p_tok = int(usage.get("prompt_tokens", 0))
            c_tok = int(usage.get("completion_tokens", 0))
            gw.record_usage(p_tok, c_tok)
            if metrics_registry is not None:
                metrics_registry.observe_openai_tokens(p_tok, c_tok)
            est_uc = estimate_microcredits(backend, p_tok, c_tok)
            return JSONResponse(
                upstream,
                headers={
                    "X-GPU-Platform-Prompt-Tokens": str(p_tok),
                    "X-GPU-Platform-Completion-Tokens": str(c_tok),
                    "X-GPU-Platform-Estimated-Microcredits": str(est_uc),
                },
            )

        # Streaming SSE passthrough with token extraction from final chunk
        def _stream_chunks() -> Iterator[bytes]:
            headers = {"Content-Type": "application/json", "Accept": "text/event-stream"}
            if backend.api_key:
                headers["Authorization"] = f"Bearer {backend.api_key}"
            req = urllib.request.Request(
                f"{backend.upstream_url}/v1/chat/completions",
                data=json.dumps(body).encode("utf-8"),
                method="POST",
                headers=headers,
            )
            p_tok = 0
            c_tok = 0
            try:
                with urllib.request.urlopen(req, timeout=120.0) as resp:
                    for raw_line in resp:
                        line = raw_line.decode("utf-8", errors="ignore").strip()
                        if line.startswith("data: ") and line != "data: [DONE]":
                            try:
                                chunk = json.loads(line[6:])
                                usage = chunk.get("usage")
                                if isinstance(usage, dict):
                                    p_tok = int(usage.get("prompt_tokens", p_tok))
                                    c_tok = int(usage.get("completion_tokens", c_tok))
                                elif chunk.get("choices"):
                                    delta = (chunk["choices"][0].get("delta") or {}).get("content")
                                    if delta:
                                        c_tok += max(1, len(str(delta).split()))
                            except json.JSONDecodeError:
                                pass
                        yield raw_line
            finally:
                gw.record_usage(p_tok, c_tok)
                if metrics_registry is not None:
                    metrics_registry.observe_openai_tokens(p_tok, c_tok)

        return StreamingResponse(
            _stream_chunks(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.post("/v1/embeddings", include_in_schema=False)
    async def embeddings(request: Request, authorization: str | None = Header(default=None)):
        credential = token_parser(authorization)
        run(lambda: service.me(credential))
        try:
            body = await request.json()
        except Exception:
            return JSONResponse(
                {"error": {"message": "Invalid JSON body", "type": "invalid_request_error"}},
                status_code=400,
            )
        model_id = str(body.get("model", "")).strip()
        backend = gw.touch_and_ensure_awake(model_id)
        if backend is None:
            return JSONResponse(
                {"error": {"message": f"Model '{model_id}' not found", "code": "model_not_found"}},
                status_code=404,
            )
        try:
            upstream = _forward_json(backend, "/v1/embeddings", body)
        except (urllib.error.URLError, OSError, json.JSONDecodeError) as exc:
            return JSONResponse(
                {"error": {"message": f"Upstream backend unavailable: {exc}", "type": "api_error"}},
                status_code=502,
            )
        usage = upstream.get("usage") or {}
        p_tok = int(usage.get("prompt_tokens", usage.get("total_tokens", 0)))
        gw.record_usage(p_tok, 0)
        if metrics_registry is not None:
            metrics_registry.observe_openai_tokens(p_tok, 0)
        est_uc = estimate_microcredits(backend, p_tok, 0)
        return JSONResponse(
            upstream,
            headers={
                "X-GPU-Platform-Prompt-Tokens": str(p_tok),
                "X-GPU-Platform-Estimated-Microcredits": str(est_uc),
            },
        )

    return gw
