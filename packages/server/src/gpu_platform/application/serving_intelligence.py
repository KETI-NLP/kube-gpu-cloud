"""LLM Serving Intelligence Algorithms: KV-Cache/Prefix P-D Disaggregated Routing, Semantic Prompt Cache & SLO Predictive Autoscaler."""

from __future__ import annotations

import math
import re
import threading
import time
from collections import Counter
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore
from gpu_platform.transport.enforcement import authenticate_actor_or_api_key

_NS_SEM_CACHE = "v2_5_semantic_cache"
_TOKEN_RE = re.compile(r"[0-9a-zA-Z가-힣]+")


def _text_to_vector(text: str) -> dict[str, float]:
    """Build an L2-normalized hybrid word + char-3gram vector (zero dependencies, multilingual EN/KO)."""
    norm = " ".join(text.lower().split())
    if not norm:
        return {}
    counts: Counter[str] = Counter()
    words = _TOKEN_RE.findall(norm)
    for w in words:
        counts[f"w:{w}"] += 2
    compact = norm.replace(" ", "_")
    if len(compact) >= 3:
        for i in range(len(compact) - 2):
            counts[f"g:{compact[i : i + 3]}"] += 1
    else:
        counts[f"g:{compact}"] += 1
    magnitude = math.sqrt(sum(v * v for v in counts.values()))
    if magnitude <= 0.0:
        return {}
    return {k: v / magnitude for k, v in counts.items()}


def cosine_similarity(vec_a: dict[str, float], vec_b: dict[str, float]) -> float:
    if not vec_a or not vec_b:
        return 0.0
    if len(vec_a) > len(vec_b):
        vec_a, vec_b = vec_b, vec_a
    dot = sum(val * vec_b.get(k, 0.0) for k, val in vec_a.items())
    return max(0.0, min(1.0, round(dot, 6)))


def route_pd_disaggregated(
    *,
    prompt_tokens: int,
    expected_output_tokens: int,
    prefix_hash: str,
    replicas: list[dict[str, Any]],
    alpha_kv: float = 1.5,
    beta_queue: float = 1.0,
    gamma_prefix: float = 0.8,
) -> dict[str, Any]:
    """DistServe/Splitwise-style KV-Cache Pressure + Prefix-Affinity + P/D Disaggregated Router."""
    if not replicas:
        raise ValueError("Non-empty replicas list is required")

    def _score_pool(pool: list[dict[str, Any]]) -> list[dict[str, Any]]:
        max_q = max(1, max(int(r.get("in_flight_tokens", 0)) for r in pool))
        scored: list[dict[str, Any]] = []
        for r in pool:
            kv = max(0.0, min(1.0, float(r.get("kv_cache_usage", 0.0))))
            q_norm = float(int(r.get("in_flight_tokens", 0))) / max_q
            warm_prefixes = set(r.get("warm_prefixes") or [])
            prefix_hit = 1.0 if (prefix_hash and prefix_hash in warm_prefixes) else 0.0
            overload_penalty = 5.0 if kv >= 0.90 else 0.0
            cost = round(
                alpha_kv * kv + beta_queue * q_norm - gamma_prefix * prefix_hit + overload_penalty,
                4,
            )
            scored.append(
                {
                    "replica_id": str(r["replica_id"]),
                    "endpoint": str(r.get("endpoint", "")),
                    "role": str(r.get("role", "unified")),
                    "kv_cache_usage": kv,
                    "in_flight_tokens": int(r.get("in_flight_tokens", 0)),
                    "prefix_cache_hit": bool(prefix_hit),
                    "routing_cost": cost,
                }
            )
        scored.sort(key=lambda item: (item["routing_cost"], item["replica_id"]))
        return scored

    prefill_pool = [r for r in replicas if str(r.get("role", "unified")) in {"prefill", "unified"}]
    decode_pool = [r for r in replicas if str(r.get("role", "unified")) in {"decode", "unified"}]
    if not prefill_pool:
        prefill_pool = replicas
    if not decode_pool:
        decode_pool = replicas

    disagg_mode = (
        any(str(r.get("role")) == "prefill" for r in replicas)
        and any(str(r.get("role")) == "decode" for r in replicas)
        and prompt_tokens >= 512
    )
    ranked_p = _score_pool(prefill_pool)
    ranked_d = _score_pool(decode_pool)
    return {
        "disaggregated_pd_active": disagg_mode,
        "workload_regime": "prefill_heavy"
        if prompt_tokens > expected_output_tokens * 2
        else "decode_heavy",
        "selected_prefill_replica": ranked_p[0],
        "selected_decode_replica": ranked_d[0] if disagg_mode else ranked_p[0],
        "prefill_candidates": ranked_p,
        "decode_candidates": ranked_d,
    }


def predict_slo_autoscale(
    *,
    current_replicas: int,
    min_replicas: int,
    max_replicas: int,
    recent_rps: list[float],
    capacity_rps_per_replica: float,
    observed_p95_ttft_ms: float,
    target_ttft_ms: float = 500.0,
    observed_p95_tpot_ms: float = 20.0,
    target_tpot_ms: float = 35.0,
    alpha: float = 0.5,
    beta: float = 0.3,
) -> dict[str, Any]:
    """Holt's Linear Trend Double Exponential Smoothing + TTFT/TPOT SLO-driven predictive autoscaler."""
    if not recent_rps or capacity_rps_per_replica <= 0:
        raise ValueError("recent_rps (non-empty) and capacity_rps_per_replica > 0 are required")
    series = [max(0.0, float(x)) for x in recent_rps]
    level = series[0]
    trend = (series[1] - series[0]) if len(series) >= 2 else 0.0
    for obs in series[1:]:
        prev_level = level
        level = alpha * obs + (1.0 - alpha) * (level + trend)
        trend = beta * (level - prev_level) + (1.0 - beta) * trend
    predicted_next_rps = max(0.0, round(level + trend, 2))

    # Required replicas for predicted load (with 20% headroom) and SLO pressure multiplier
    ttft_ratio = observed_p95_ttft_ms / max(1.0, target_ttft_ms)
    tpot_ratio = observed_p95_tpot_ms / max(1.0, target_tpot_ms)
    slo_pressure = max(ttft_ratio, tpot_ratio)
    slo_breached = slo_pressure > 1.0

    rps_needed = math.ceil((predicted_next_rps * 1.2) / capacity_rps_per_replica)
    slo_needed = math.ceil(current_replicas * slo_pressure) if slo_breached else current_replicas
    raw_desired = max(rps_needed, slo_needed)
    desired = max(int(min_replicas), min(int(max_replicas), raw_desired))

    if desired > current_replicas:
        action = "scale_up_slo_breach" if slo_breached else "scale_up_prewarm"
    elif desired < current_replicas and not slo_breached and slo_pressure < 0.65:
        action = "scale_down"
    else:
        desired = current_replicas
        action = "hold"

    return {
        "current_replicas": current_replicas,
        "desired_replicas": desired,
        "action": action,
        "prewarm_triggered": action == "scale_up_prewarm",
        "slo_breached": slo_breached,
        "predicted_next_rps": predicted_next_rps,
        "trend_rps_per_window": round(trend, 3),
        "slo_pressure_ratio": round(slo_pressure, 3),
    }


class SemanticPromptCacheManager:
    """Durable multilingual Semantic Similarity Prompt Cache returning 0-cost hits on paraphrase queries."""

    def __init__(
        self,
        *,
        state_store: PlatformStateStore | None = None,
        metrics_registry=None,
        max_entries_per_tenant: int = 256,
    ) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )
        self._metrics = metrics_registry
        self._max_entries = max(16, int(max_entries_per_tenant))

    def put(
        self,
        *,
        tenant_id: str,
        model: str,
        prompt: str,
        response_text: str,
        estimated_microcredits: int = 50,
    ) -> dict[str, Any]:
        if not model.strip() or not prompt.strip():
            raise ValueError("model and prompt are required")
        entry_id = f"sc_{uuid4().hex[:16]}"
        doc: dict[str, Any] = {
            "id": entry_id,
            "tenant_id": tenant_id,
            "model": model.strip(),
            "prompt": prompt.strip(),
            "response_text": response_text,
            "estimated_microcredits": max(0, int(estimated_microcredits)),
            "created_at_ts": time.time(),
        }
        with self._lock:
            self._store.put(_NS_SEM_CACHE, entry_id, doc, tenant_id=tenant_id)
        return doc

    def lookup(
        self,
        *,
        tenant_id: str,
        model: str,
        prompt: str,
        threshold: float = 0.72,
    ) -> dict[str, Any]:
        q_vec = _text_to_vector(prompt)
        rows = self._store.list(_NS_SEM_CACHE, tenant_id=tenant_id)
        best_sim = 0.0
        best_doc: dict[str, Any] | None = None
        for r in rows:
            if str(r.get("model")) != model.strip():
                continue
            sim = cosine_similarity(q_vec, _text_to_vector(str(r.get("prompt", ""))))
            if sim > best_sim:
                best_sim = sim
                best_doc = r

        hit = best_doc is not None and best_sim >= float(threshold)
        if hit and self._metrics is not None and hasattr(self._metrics, "inc_semantic_cache_hits"):
            self._metrics.inc_semantic_cache_hits()
        return {
            "hit": hit,
            "similarity": best_sim,
            "threshold": float(threshold),
            "matched_prompt": best_doc["prompt"] if hit and best_doc else None,
            "response_text": best_doc["response_text"] if hit and best_doc else None,
            "saved_microcredits": int(best_doc["estimated_microcredits"])
            if hit and best_doc
            else 0,
        }


def register_serving_intelligence_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    cache_manager: SemanticPromptCacheManager | None = None,
    state_store: PlatformStateStore | None = None,
    metrics_registry=None,
) -> SemanticPromptCacheManager:
    mgr = (
        cache_manager
        if cache_manager is not None
        else SemanticPromptCacheManager(state_store=state_store, metrics_registry=metrics_registry)
    )
    app.state.semantic_cache = mgr

    @app.post("/api/v1/serving/route-pd", include_in_schema=False)
    async def route_pd_endpoint(request: Request, authorization: str | None = Header(default=None)):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="inference:only",
        )
        try:
            body = await request.json()
            res = route_pd_disaggregated(
                prompt_tokens=int(body.get("prompt_tokens", 256)),
                expected_output_tokens=int(body.get("expected_output_tokens", 128)),
                prefix_hash=str(body.get("prefix_hash", "")),
                replicas=list(body.get("replicas") or []),
                alpha_kv=float(body.get("alpha_kv", 1.5)),
                beta_queue=float(body.get("beta_queue", 1.0)),
                gamma_prefix=float(body.get("gamma_prefix", 0.8)),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    @app.post("/api/v1/serving/autoscale-slo", include_in_schema=False)
    async def autoscale_slo_endpoint(
        request: Request, authorization: str | None = Header(default=None)
    ):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        try:
            body = await request.json()
            res = predict_slo_autoscale(
                current_replicas=int(body["current_replicas"]),
                min_replicas=int(body.get("min_replicas", 1)),
                max_replicas=int(body.get("max_replicas", 16)),
                recent_rps=list(body.get("recent_rps") or []),
                capacity_rps_per_replica=float(body.get("capacity_rps_per_replica", 20.0)),
                observed_p95_ttft_ms=float(body.get("observed_p95_ttft_ms", 200.0)),
                target_ttft_ms=float(body.get("target_ttft_ms", 500.0)),
                observed_p95_tpot_ms=float(body.get("observed_p95_tpot_ms", 20.0)),
                target_tpot_ms=float(body.get("target_tpot_ms", 35.0)),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    @app.post("/api/v1/serving/semantic-cache/put", include_in_schema=False)
    async def sem_cache_put(request: Request, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="inference:only",
        )
        try:
            body = await request.json()
            doc = mgr.put(
                tenant_id=tid,
                model=str(body["model"]),
                prompt=str(body["prompt"]),
                response_text=str(body["response_text"]),
                estimated_microcredits=int(body.get("estimated_microcredits", 50)),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(doc, status_code=201)

    @app.post("/api/v1/serving/semantic-cache/lookup", include_in_schema=False)
    async def sem_cache_lookup(request: Request, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="inference:only",
        )
        try:
            body = await request.json()
            res = mgr.lookup(
                tenant_id=tid,
                model=str(body["model"]),
                prompt=str(body["prompt"]),
                threshold=float(body.get("threshold", 0.72)),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    return mgr
