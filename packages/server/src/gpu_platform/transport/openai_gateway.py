"""OpenAI-compatible Inference Gateway (/v1/models, /v1/chat/completions, /v1/embeddings)
with Prefix-Cache Aware multi-replica routing, circuit breaking, LoRA multi-tenancy,
token metering, and Scale-to-Zero activity tracking."""

from __future__ import annotations

import hashlib
import json
import os
import socket
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from typing import Any

from fastapi import Header, Request
from fastapi.responses import JSONResponse, StreamingResponse

from gpu_platform.application.security_guardrails import apply_openai_guardrail
from gpu_platform.application.state_store import PlatformStateStore

_NS_OPENAI_USAGE = "openai_usage"


@dataclass
class ModelBackend:
    model_id: str
    upstream_url: str
    api_key: str = ""
    microcredits_per_1k_prompt: int = 10
    microcredits_per_1k_completion: int = 30
    replicas: int = 1
    owned_by: str = "gpu-platform"
    upstream_urls: list[str] = field(default_factory=list)
    lora_adapters: dict[str, dict[str, Any]] = field(default_factory=dict)
    fallback_models: list[str] = field(default_factory=list)

    def replica_endpoints(self) -> list[str]:
        urls = [u.rstrip("/") for u in self.upstream_urls if u.strip()]
        if urls:
            return urls
        return [self.upstream_url.rstrip("/")]


def extract_prompt_prefix(body: dict[str, Any], *, max_chars: int = 512) -> str:
    """Extract stable prompt prefix (system + first user message) for KV-Cache affinity hashing."""
    messages = body.get("messages")
    if isinstance(messages, list):
        parts: list[str] = []
        for msg in messages[:2]:
            if isinstance(msg, dict):
                role = str(msg.get("role", ""))
                content = msg.get("content", "")
                if isinstance(content, str):
                    parts.append(f"{role}:{content}")
        return "|".join(parts)[:max_chars]
    inp = body.get("input", "")
    return str(inp)[:max_chars]


def _resp2_cmd(redis_url: str, *args: str, timeout_s: float = 0.5) -> str | None:
    """Minimal zero-dependency RESP2 command helper for cross-replica Redis cache & quota sync."""
    parsed = urllib.parse.urlparse(redis_url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 6379
    encoded = [f"*{len(args)}\r\n".encode()]
    for a in args:
        b = a.encode("utf-8")
        encoded.append(f"${len(b)}\r\n".encode() + b + b"\r\n")
    with socket.create_connection((host, port), timeout=timeout_s) as sock:
        sock.settimeout(timeout_s)
        if parsed.password:
            pw = parsed.password.encode("utf-8")
            auth = f"*2\r\n$4\r\nAUTH\r\n${len(pw)}\r\n".encode() + pw + b"\r\n"
            sock.sendall(auth)
            sock.recv(1024)
        sock.sendall(b"".join(encoded))
        head = b""
        while b"\r\n" not in head:
            chunk = sock.recv(4096)
            if not chunk:
                return None
            head += chunk
        prefix, rest = head.split(b"\r\n", 1)
        if prefix.startswith((b"+", b":")):
            return prefix[1:].decode("utf-8", "replace")
        if prefix.startswith(b"$"):
            n = int(prefix[1:])
            if n < 0:
                return None
            while len(rest) < n + 2:
                chunk = sock.recv(4096)
                if not chunk:
                    break
                rest += chunk
            return rest[:n].decode("utf-8", "replace")
        return None


class PromptResponseCache:
    """Bounded TTL cache for exact/normalized OpenAI chat responses with optional Redis cross-replica sharing."""

    def __init__(
        self,
        *,
        max_entries: int = 512,
        ttl_seconds: float = 300.0,
        redis_url: str | None = None,
    ) -> None:
        self._lock = threading.Lock()
        self._entries: dict[str, tuple[float, dict[str, Any]]] = {}
        self.max_entries = max(16, int(max_entries))
        self.ttl_seconds = max(0.0, float(ttl_seconds))
        self._redis_url = (
            redis_url
            if redis_url is not None
            else (
                os.environ.get("GPU_PLATFORM_OPENAI_REDIS_URL", "").strip()
                or os.environ.get("GPU_PLATFORM_RATE_LIMIT_REDIS_URL", "").strip()
            )
        )
        self.hits_total: int = 0

    @staticmethod
    def make_key(model_id: str, body: dict[str, Any]) -> str:
        norm = {
            "model": model_id,
            "messages": body.get("messages"),
            "temperature": body.get("temperature", 1.0),
            "max_tokens": body.get("max_tokens"),
        }
        raw = json.dumps(norm, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def get(self, key: str, *, now: float | None = None) -> dict[str, Any] | None:
        if self.ttl_seconds <= 0:
            return None
        if self._redis_url:
            try:
                raw = _resp2_cmd(self._redis_url, "GET", f"gp:oai:cache:{key}")
                if raw is not None:
                    with self._lock:
                        self.hits_total += 1
                    return json.loads(raw)
            except Exception:
                pass
        ts = time.monotonic() if now is None else now
        with self._lock:
            entry = self._entries.get(key)
            if entry is None:
                return None
            exp, payload = entry
            if exp <= ts:
                self._entries.pop(key, None)
                return None
            self.hits_total += 1
            return json.loads(json.dumps(payload))

    def put(self, key: str, payload: dict[str, Any], *, now: float | None = None) -> None:
        if self.ttl_seconds <= 0:
            return
        if self._redis_url:
            try:
                _resp2_cmd(
                    self._redis_url,
                    "SETEX",
                    f"gp:oai:cache:{key}",
                    str(max(1, int(self.ttl_seconds))),
                    json.dumps(payload, separators=(",", ":")),
                )
            except Exception:
                pass
        ts = time.monotonic() if now is None else now
        encoded = json.loads(json.dumps(payload))
        with self._lock:
            if len(self._entries) >= self.max_entries:
                oldest = min(self._entries.items(), key=lambda item: item[1][0])[0]
                self._entries.pop(oldest, None)
            self._entries[key] = (ts + self.ttl_seconds, encoded)


class PerKeyQuotaLimiter:
    """Sliding 60-second per-API-key RPM and TPM quota enforcer with optional Redis cross-replica sync."""

    def __init__(self, *, redis_url: str | None = None) -> None:
        self._lock = threading.Lock()
        self._events: dict[str, list[tuple[float, int]]] = {}
        self._redis_url = (
            redis_url
            if redis_url is not None
            else (
                os.environ.get("GPU_PLATFORM_OPENAI_REDIS_URL", "").strip()
                or os.environ.get("GPU_PLATFORM_RATE_LIMIT_REDIS_URL", "").strip()
            )
        )

    def check_and_record(
        self,
        key_id: str,
        *,
        rpm_limit: int,
        tpm_limit: int,
        estimated_tokens: int = 1,
        now: float | None = None,
    ) -> tuple[bool, str]:
        if rpm_limit <= 0 and tpm_limit <= 0:
            return True, ""
        if self._redis_url:
            try:
                minute_bucket = int(time.time() // 60)
                if rpm_limit > 0:
                    rk = f"gp:oai:rpm:{key_id}:{minute_bucket}"
                    val = int(_resp2_cmd(self._redis_url, "INCR", rk) or "0")
                    if val == 1:
                        _resp2_cmd(self._redis_url, "EXPIRE", rk, "65")
                    if val > rpm_limit:
                        return False, f"API key RPM limit exceeded ({rpm_limit}/min)"
                if tpm_limit > 0:
                    tk = f"gp:oai:tpm:{key_id}:{minute_bucket}"
                    tval = int(
                        _resp2_cmd(self._redis_url, "INCRBY", tk, str(max(1, estimated_tokens)))
                        or "0"
                    )
                    if tval == max(1, estimated_tokens):
                        _resp2_cmd(self._redis_url, "EXPIRE", tk, "65")
                    if tval > tpm_limit:
                        return False, f"API key TPM limit exceeded ({tpm_limit}/min)"
                return True, ""
            except Exception:
                pass
        ts = time.monotonic() if now is None else now
        cutoff = ts - 60.0
        with self._lock:
            history = [e for e in self._events.get(key_id, []) if e[0] >= cutoff]
            req_count = len(history)
            tok_sum = sum(e[1] for e in history)
            if rpm_limit > 0 and req_count + 1 > rpm_limit:
                self._events[key_id] = history
                return False, f"API key RPM limit exceeded ({rpm_limit}/min)"
            if tpm_limit > 0 and tok_sum + max(0, estimated_tokens) > tpm_limit:
                self._events[key_id] = history
                return False, f"API key TPM limit exceeded ({tpm_limit}/min)"
            history.append((ts, max(0, estimated_tokens)))
            self._events[key_id] = history
            return True, ""


class PrefixAwareRouter:
    """Rendezvous consistent-hash router maximizing KV-Cache hits with per-replica circuit breaking."""

    def __init__(self, *, failure_threshold: int = 2, cooldown_seconds: float = 30.0) -> None:
        self._lock = threading.Lock()
        self._failures: dict[str, int] = {}
        self._open_until: dict[str, float] = {}
        self.failure_threshold = max(1, failure_threshold)
        self.cooldown_seconds = max(1.0, cooldown_seconds)

    def rank_replicas(
        self, endpoints: list[str], prefix_key: str, *, now: float | None = None
    ) -> tuple[list[str], str]:
        ts = time.monotonic() if now is None else now
        prefix_hash = hashlib.sha256(prefix_key.encode("utf-8")).hexdigest()[:16]
        with self._lock:
            healthy = [ep for ep in endpoints if self._open_until.get(ep, 0.0) <= ts]
        candidates = healthy if healthy else list(endpoints)
        # Rendezvous hashing: score(ep, prefix_hash) = sha256(prefix_hash + "|" + ep)
        ranked = sorted(
            candidates,
            key=lambda ep: hashlib.sha256(f"{prefix_hash}|{ep}".encode()).hexdigest(),
            reverse=True,
        )
        return ranked, prefix_hash

    def record_success(self, endpoint: str) -> None:
        with self._lock:
            self._failures[endpoint] = 0
            self._open_until.pop(endpoint, None)

    def record_failure(self, endpoint: str, *, now: float | None = None) -> None:
        ts = time.monotonic() if now is None else now
        with self._lock:
            count = self._failures.get(endpoint, 0) + 1
            self._failures[endpoint] = count
            if count >= self.failure_threshold:
                self._open_until[endpoint] = ts + self.cooldown_seconds


class ScaleToZeroTracker:
    """Tracks per-model request activity, triggers wake on cold start, and detects idle models."""

    def __init__(
        self,
        backends: dict[str, ModelBackend] | None = None,
        *,
        idle_timeout_seconds: float | None = None,
        wake_hook: Callable[[ModelBackend], bool] | None = None,
        scale_down_hook: Callable[[ModelBackend], bool] | None = None,
        router: PrefixAwareRouter | None = None,
        state_store: PlatformStateStore | None = None,
        response_cache: PromptResponseCache | None = None,
    ) -> None:
        self._lock = threading.Lock()
        self._backends: dict[str, ModelBackend] = dict(backends or {})
        self._store = state_store
        self.idle_timeout_seconds = (
            float(os.environ.get("GPU_PLATFORM_SCALE_TO_ZERO_IDLE_S", "900"))
            if idle_timeout_seconds is None
            else float(idle_timeout_seconds)
        )
        self._last_active: dict[str, float] = {}
        self._wake_hook = wake_hook
        self._scale_down_hook = scale_down_hook
        self.router = router if router is not None else PrefixAwareRouter()
        self.response_cache = (
            response_cache
            if response_cache is not None
            else PromptResponseCache(
                ttl_seconds=float(os.environ.get("GPU_PLATFORM_OPENAI_CACHE_TTL_S", "300"))
            )
        )
        self.key_quota_limiter = PerKeyQuotaLimiter()
        self.wake_count: int = 0
        self.scale_down_count: int = 0
        self.prompt_tokens_total: int = 0
        self.completion_tokens_total: int = 0
        self.requests_total: int = 0
        self._adapter_tokens: dict[str, dict[str, int]] = {}
        if self._store is not None:
            saved = self._store.get(_NS_OPENAI_USAGE, "totals")
            if saved is not None:
                self.requests_total = int(saved.get("requests_total", 0))
                self.prompt_tokens_total = int(saved.get("prompt_tokens_total", 0))
                self.completion_tokens_total = int(saved.get("completion_tokens_total", 0))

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

    def resolve_model_and_adapter(
        self, requested_model: str
    ) -> tuple[ModelBackend | None, str | None, dict[str, Any] | None]:
        """Resolve `base-model` or `base-model:lora-adapter` to (backend, adapter_name, adapter_cfg)."""
        with self._lock:
            if requested_model in self._backends:
                return self._backends[requested_model], None, None
            if ":" in requested_model:
                base_id, adapter_name = requested_model.split(":", 1)
                backend = self._backends.get(base_id)
                if backend is not None and adapter_name in backend.lora_adapters:
                    return backend, adapter_name, backend.lora_adapters[adapter_name]
        return None, None, None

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

    def record_usage(
        self, prompt_tokens: int, completion_tokens: int, *, adapter_key: str | None = None
    ) -> None:
        p = max(0, int(prompt_tokens))
        c = max(0, int(completion_tokens))
        with self._lock:
            self.requests_total += 1
            self.prompt_tokens_total += p
            self.completion_tokens_total += c
            if adapter_key:
                entry = self._adapter_tokens.setdefault(
                    adapter_key, {"requests": 0, "prompt_tokens": 0, "completion_tokens": 0}
                )
                entry["requests"] += 1
                entry["prompt_tokens"] += p
                entry["completion_tokens"] += c

        if self._store is not None:
            self._store.increment(
                _NS_OPENAI_USAGE,
                "totals",
                {"requests_total": 1, "prompt_tokens_total": p, "completion_tokens_total": c},
            )
            if adapter_key:
                self._store.increment(
                    _NS_OPENAI_USAGE,
                    f"adapter:{adapter_key}",
                    {"requests": 1, "prompt_tokens": p, "completion_tokens": c},
                )

    def adapter_usage(self) -> dict[str, dict[str, int]]:
        with self._lock:
            return {k: dict(v) for k, v in self._adapter_tokens.items()}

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
            if not isinstance(item, dict) or not item.get("model_id"):
                continue
            urls = [str(u).rstrip("/") for u in (item.get("upstream_urls") or []) if u]
            primary = str(item.get("upstream_url") or (urls[0] if urls else "")).rstrip("/")
            if not primary:
                continue
            b = ModelBackend(
                model_id=str(item["model_id"]),
                upstream_url=primary,
                upstream_urls=urls,
                api_key=str(item.get("api_key", "")),
                microcredits_per_1k_prompt=int(item.get("microcredits_per_1k_prompt", 10)),
                microcredits_per_1k_completion=int(item.get("microcredits_per_1k_completion", 30)),
                replicas=int(item.get("replicas", 1)),
                owned_by=str(item.get("owned_by", "gpu-platform")),
                lora_adapters=dict(item.get("lora_adapters") or {}),
                fallback_models=[str(m) for m in (item.get("fallback_models") or []) if m],
            )
            out[b.model_id] = b
    return out


def estimate_microcredits(
    backend: ModelBackend,
    prompt_tokens: int,
    completion_tokens: int,
    *,
    surcharge_pct: int = 0,
) -> int:
    p_cost = (max(0, prompt_tokens) * backend.microcredits_per_1k_prompt + 999) // 1000
    c_cost = (max(0, completion_tokens) * backend.microcredits_per_1k_completion + 999) // 1000
    base = max(0, p_cost + c_cost)
    if surcharge_pct > 0 and base > 0:
        return (base * (100 + surcharge_pct) + 99) // 100
    return base


def _forward_json_to_endpoint(
    endpoint: str, api_key: str, path: str, body: dict[str, Any], timeout_s: float = 60.0
) -> dict[str, Any]:
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    req = urllib.request.Request(
        f"{endpoint}{path}",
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
    api_key_store=None,
    guardrail_mode: str | None = None,
    state_store: PlatformStateStore | None = None,
) -> ScaleToZeroTracker:
    gw = (
        tracker
        if tracker is not None
        else ScaleToZeroTracker(load_backends_from_env(), state_store=state_store)
    )
    app.state.openai_gateway = gw

    def _authenticate_inference(authorization: str | None) -> Any | None:
        credential = token_parser(authorization)
        if credential.startswith("gp_sk_") and api_key_store is not None:
            rec = api_key_store.verify(credential, required_scope="inference:only")
            if rec is not None:
                return rec
            from gpu_platform.domain.models import Problem

            if api_key_store.verify(credential) is not None:
                raise Problem(
                    "Forbidden",
                    403,
                    "Scoped API key lacks required scope 'inference:only'.",
                )
            raise Problem("Unauthenticated", 401, "유효하지 않거나 권한이 없는 API Key입니다.")
        run(lambda: service.me(credential))
        return None

    @app.get("/v1/models", include_in_schema=False)
    def list_openai_models(authorization: str | None = Header(default=None)):
        _authenticate_inference(authorization)
        now_ts = int(time.time())
        data: list[dict[str, Any]] = []
        for b in gw.list_backends():
            data.append(
                {
                    "id": b.model_id,
                    "object": "model",
                    "created": now_ts,
                    "owned_by": b.owned_by,
                    "gpu_platform": {
                        "replicas": b.replicas,
                        "replica_endpoints": len(b.replica_endpoints()),
                        "lora_adapters": sorted(b.lora_adapters.keys()),
                        "microcredits_per_1k_prompt": b.microcredits_per_1k_prompt,
                        "microcredits_per_1k_completion": b.microcredits_per_1k_completion,
                    },
                }
            )
            for adapter_name in sorted(b.lora_adapters.keys()):
                data.append(
                    {
                        "id": f"{b.model_id}:{adapter_name}",
                        "object": "model",
                        "created": now_ts,
                        "owned_by": b.owned_by,
                        "parent": b.model_id,
                    }
                )
        return JSONResponse({"object": "list", "data": data})

    @app.post("/v1/chat/completions", include_in_schema=False)
    async def chat_completions(request: Request, authorization: str | None = Header(default=None)):
        key_rec = _authenticate_inference(authorization)
        try:
            body = await request.json()
        except Exception:
            return JSONResponse(
                {"error": {"message": "Invalid JSON body", "type": "invalid_request_error"}},
                status_code=400,
            )
        if key_rec is not None and (key_rec.rpm_limit > 0 or key_rec.tpm_limit > 0):
            est_prompt_toks = max(
                1,
                sum(
                    len(str(m.get("content", "")).split())
                    for m in (body.get("messages") or [])
                    if isinstance(m, dict)
                ),
            )
            allowed, reason = gw.key_quota_limiter.check_and_record(
                key_rec.id,
                rpm_limit=key_rec.rpm_limit,
                tpm_limit=key_rec.tpm_limit,
                estimated_tokens=est_prompt_toks,
            )
            if not allowed:
                return JSONResponse(
                    {
                        "error": {
                            "message": reason,
                            "type": "rate_limit_error",
                            "code": "KeyQuotaExceeded",
                        }
                    },
                    status_code=429,
                    headers={"Retry-After": "15"},
                )
        active_guardrail = (
            os.environ.get("GPU_PLATFORM_PII_GUARDRAIL_MODE", "redact").strip().lower()
            if guardrail_mode is None
            else guardrail_mode.strip().lower()
        )
        body, guardrail_findings, guardrail_blocked = apply_openai_guardrail(
            body, mode=active_guardrail
        )
        if guardrail_findings and metrics_registry is not None:
            metrics_registry.inc_guardrail_redactions()
        if guardrail_blocked:
            return JSONResponse(
                {
                    "error": {
                        "message": f"Prompt blocked by PII/secret guardrail: {guardrail_findings}",
                        "type": "invalid_request_error",
                        "code": "pii_secret_blocked",
                    }
                },
                status_code=400,
                headers={"X-GPU-Platform-Guardrail-Findings": ",".join(guardrail_findings)},
            )
        requested_model = str(body.get("model", "")).strip()
        if not requested_model or not isinstance(body.get("messages"), list):
            return JSONResponse(
                {
                    "error": {
                        "message": "Both 'model' and 'messages' list are required.",
                        "type": "invalid_request_error",
                    }
                },
                status_code=400,
            )

        resolved, adapter_name, adapter_cfg = gw.resolve_model_and_adapter(requested_model)
        if resolved is None:
            return JSONResponse(
                {
                    "error": {
                        "message": f"Model '{requested_model}' is not registered.",
                        "type": "invalid_request_error",
                        "code": "model_not_found",
                    }
                },
                status_code=404,
            )
        backend = gw.touch_and_ensure_awake(resolved.model_id)
        if backend is None:
            return JSONResponse(
                {
                    "error": {
                        "message": f"Model '{requested_model}' failed to wake from Scale-to-Zero.",
                        "type": "api_error",
                    }
                },
                status_code=503,
            )

        prefix = extract_prompt_prefix(body)
        ranked, prefix_hash = gw.router.rank_replicas(backend.replica_endpoints(), prefix)
        adapter_key = f"{backend.model_id}:{adapter_name}" if adapter_name else None
        surcharge_pct = int((adapter_cfg or {}).get("surcharge_pct", 0))

        is_stream = bool(body.get("stream", False))
        if not is_stream:
            temp_val = body.get("temperature")
            use_cache = bool(body.get("use_cache", True)) and (
                (temp_val is not None and float(temp_val) <= 0.2) or body.get("use_cache") is True
            )
            cache_key = gw.response_cache.make_key(requested_model, body) if use_cache else ""
            if cache_key:
                cached_resp = gw.response_cache.get(cache_key)
                if cached_resp is not None:
                    if metrics_registry is not None and hasattr(
                        metrics_registry, "inc_openai_cache_hits"
                    ):
                        metrics_registry.inc_openai_cache_hits()
                    cache_headers = {
                        "X-GPU-Platform-Cache": "HIT",
                        "X-GPU-Platform-Estimated-Microcredits": "0",
                        "X-GPU-Platform-Replica-Url": ranked[0],
                        "X-GPU-Platform-Prefix-Hash": prefix_hash,
                    }
                    if adapter_name:
                        cache_headers["X-GPU-Platform-LoRA-Adapter"] = adapter_name
                    if guardrail_findings:
                        cache_headers["X-GPU-Platform-Guardrail-Findings"] = ",".join(
                            guardrail_findings
                        )
                    return JSONResponse(cached_resp, headers=cache_headers)

            last_exc: Exception | None = None
            chosen_ep = ranked[0]
            chosen_backend = backend
            fallback_used: str | None = None
            upstream: dict[str, Any] | None = None
            for ep in ranked:
                try:
                    upstream = _forward_json_to_endpoint(
                        ep, backend.api_key, "/v1/chat/completions", body
                    )
                    gw.router.record_success(ep)
                    chosen_ep = ep
                    break
                except (urllib.error.URLError, OSError, json.JSONDecodeError) as exc:
                    gw.router.record_failure(ep)
                    last_exc = exc

            # Model Fallback Chain if primary model's replicas all failed!
            if upstream is None and backend.fallback_models:
                for fb_id in backend.fallback_models:
                    fb_backend = gw.touch_and_ensure_awake(fb_id)
                    if fb_backend is None:
                        continue
                    fb_body = {**body, "model": fb_backend.model_id}
                    fb_ranked, _ = gw.router.rank_replicas(fb_backend.replica_endpoints(), prefix)
                    for ep in fb_ranked:
                        try:
                            upstream = _forward_json_to_endpoint(
                                ep, fb_backend.api_key, "/v1/chat/completions", fb_body
                            )
                            gw.router.record_success(ep)
                            chosen_ep = ep
                            chosen_backend = fb_backend
                            fallback_used = fb_backend.model_id
                            break
                        except (urllib.error.URLError, OSError, json.JSONDecodeError) as exc:
                            gw.router.record_failure(ep)
                            last_exc = exc
                    if upstream is not None:
                        break

            if upstream is None:
                return JSONResponse(
                    {
                        "error": {
                            "message": f"All upstream inference replicas unavailable: {last_exc}",
                            "type": "api_error",
                        }
                    },
                    status_code=502,
                )
            if cache_key:
                gw.response_cache.put(cache_key, upstream)
            usage = upstream.get("usage") or {}
            p_tok = int(usage.get("prompt_tokens", 0))
            c_tok = int(usage.get("completion_tokens", 0))
            gw.record_usage(p_tok, c_tok, adapter_key=adapter_key)
            if metrics_registry is not None:
                metrics_registry.observe_openai_tokens(p_tok, c_tok)
            est_uc = estimate_microcredits(
                chosen_backend, p_tok, c_tok, surcharge_pct=surcharge_pct
            )
            resp_headers = {
                "X-GPU-Platform-Cache": "MISS",
                "X-GPU-Platform-Prompt-Tokens": str(p_tok),
                "X-GPU-Platform-Completion-Tokens": str(c_tok),
                "X-GPU-Platform-Estimated-Microcredits": str(est_uc),
                "X-GPU-Platform-Replica-Url": chosen_ep,
                "X-GPU-Platform-Prefix-Hash": prefix_hash,
                "X-GPU-Platform-Disagg-Role": "prefill-heavy" if p_tok > 1024 else "balanced",
            }
            if fallback_used:
                resp_headers["X-GPU-Platform-Fallback-Model"] = fallback_used
            if adapter_name:
                resp_headers["X-GPU-Platform-LoRA-Adapter"] = adapter_name
            if guardrail_findings:
                resp_headers["X-GPU-Platform-Guardrail-Findings"] = ",".join(guardrail_findings)
            return JSONResponse(upstream, headers=resp_headers)

        # Streaming SSE passthrough on highest-affinity healthy replica
        target_ep = ranked[0]

        def _stream_chunks() -> Iterator[bytes]:
            headers = {"Content-Type": "application/json", "Accept": "text/event-stream"}
            if backend.api_key:
                headers["Authorization"] = f"Bearer {backend.api_key}"
            req = urllib.request.Request(
                f"{target_ep}/v1/chat/completions",
                data=json.dumps(body).encode("utf-8"),
                method="POST",
                headers=headers,
            )
            p_tok = 0
            c_tok = 0
            try:
                with urllib.request.urlopen(req, timeout=120.0) as resp:
                    gw.router.record_success(target_ep)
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
            except OSError:
                gw.router.record_failure(target_ep)
            finally:
                gw.record_usage(p_tok, c_tok, adapter_key=adapter_key)
                if metrics_registry is not None:
                    metrics_registry.observe_openai_tokens(p_tok, c_tok)

        stream_headers = {
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "X-GPU-Platform-Replica-Url": target_ep,
            "X-GPU-Platform-Prefix-Hash": prefix_hash,
        }
        if adapter_name:
            stream_headers["X-GPU-Platform-LoRA-Adapter"] = adapter_name
        return StreamingResponse(
            _stream_chunks(), media_type="text/event-stream", headers=stream_headers
        )

    @app.post("/v1/embeddings", include_in_schema=False)
    async def embeddings(request: Request, authorization: str | None = Header(default=None)):
        _authenticate_inference(authorization)
        try:
            body = await request.json()
        except Exception:
            return JSONResponse(
                {"error": {"message": "Invalid JSON body", "type": "invalid_request_error"}},
                status_code=400,
            )
        requested_model = str(body.get("model", "")).strip()
        resolved, _adapter_name, _cfg = gw.resolve_model_and_adapter(requested_model)
        backend = gw.touch_and_ensure_awake(resolved.model_id) if resolved is not None else None
        if backend is None:
            return JSONResponse(
                {
                    "error": {
                        "message": f"Model '{requested_model}' not found",
                        "code": "model_not_found",
                    }
                },
                status_code=404,
            )
        ranked, prefix_hash = gw.router.rank_replicas(
            backend.replica_endpoints(), extract_prompt_prefix(body)
        )
        try:
            upstream = _forward_json_to_endpoint(ranked[0], backend.api_key, "/v1/embeddings", body)
            gw.router.record_success(ranked[0])
        except (urllib.error.URLError, OSError, json.JSONDecodeError) as exc:
            gw.router.record_failure(ranked[0])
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
                "X-GPU-Platform-Replica-Url": ranked[0],
                "X-GPU-Platform-Prefix-Hash": prefix_hash,
            },
        )

    return gw
