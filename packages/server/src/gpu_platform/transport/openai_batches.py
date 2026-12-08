"""OpenAI Batch API (/v1/batches, 50% off-peak backfill discount) and Canary/Shadow A-B model routing."""

from __future__ import annotations

import hashlib
import threading
import time
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore
from gpu_platform.transport.enforcement import authenticate_actor_or_api_key
from gpu_platform.transport.openai_gateway import _forward_json_to_endpoint, estimate_microcredits

_NS_BATCHES = "v2_2_openai_batches"
_NS_CANARY = "v2_2_openai_canary"
BATCH_DISCOUNT_PCT = 50


class OpenAIBatchAndCanaryManager:
    """Durable manager for 50%-discounted asynchronous LLM batches and Canary/Shadow A-B traffic splits."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    # --- OpenAI Batch API (/v1/batches) ---
    def create_batch(
        self,
        *,
        tenant_id: str,
        model: str,
        requests_list: list[dict[str, Any]],
        completion_window: str = "24h",
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if not model.strip() or not requests_list:
            raise ValueError("model and non-empty requests list are required")
        batch_id = f"batch_{uuid4().hex[:20]}"
        now = datetime.now(UTC).isoformat()
        doc = {
            "id": batch_id,
            "object": "batch",
            "tenant_id": tenant_id,
            "model": model.strip(),
            "endpoint": "/v1/chat/completions",
            "completion_window": completion_window,
            "status": "validating",
            "discount_pct": BATCH_DISCOUNT_PCT,
            "request_counts": {"total": len(requests_list), "completed": 0, "failed": 0},
            "requests": requests_list,
            "results": [],
            "estimated_realtime_microcredits": 0,
            "discounted_batch_microcredits": 0,
            "metadata": metadata or {},
            "created_at": now,
            "completed_at": None,
        }
        with self._lock:
            self._store.put(_NS_BATCHES, batch_id, doc, tenant_id=tenant_id)
        return self._public_batch(doc)

    @staticmethod
    def _public_batch(doc: dict[str, Any], *, include_results: bool = False) -> dict[str, Any]:
        out = {k: v for k, v in doc.items() if k not in {"requests", "results"}}
        if include_results:
            out["results"] = doc.get("results") or []
        return out

    def get_batch(
        self, batch_id: str, *, tenant_id: str, include_results: bool = True
    ) -> dict[str, Any] | None:
        doc = self._store.get(_NS_BATCHES, batch_id)
        if doc is None or str(doc.get("tenant_id")) != tenant_id:
            return None
        return self._public_batch(doc, include_results=include_results)

    def list_batches(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_BATCHES, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return [self._public_batch(r) for r in rows]

    def cancel_batch(self, batch_id: str, *, tenant_id: str) -> dict[str, Any] | None:
        with self._lock:
            doc = self._store.get(_NS_BATCHES, batch_id)
            if doc is None or str(doc.get("tenant_id")) != tenant_id:
                return None
            doc["status"] = "cancelled"
            self._store.put(_NS_BATCHES, batch_id, doc, tenant_id=tenant_id)
            return self._public_batch(doc)

    def process_batch(self, batch_id: str, *, tenant_id: str, gateway_tracker) -> dict[str, Any]:
        doc = self._store.get(_NS_BATCHES, batch_id)
        if doc is None or str(doc.get("tenant_id")) != tenant_id:
            raise KeyError("BatchNotFound")
        resolved, _adapter, _cfg = gateway_tracker.resolve_model_and_adapter(doc["model"])
        backend = (
            gateway_tracker.touch_and_ensure_awake(resolved.model_id)
            if resolved is not None
            else None
        )
        if backend is None:
            raise ValueError(f"Model '{doc['model']}' is not registered or failed to wake")

        results: list[dict[str, Any]] = []
        completed = 0
        failed = 0
        realtime_uc = 0
        ep = backend.replica_endpoints()[0]

        for idx, item in enumerate(doc.get("requests") or []):
            custom_id = str(item.get("custom_id", f"req-{idx + 1}"))
            req_body = dict(item.get("body") or item)
            req_body.setdefault("model", doc["model"])
            try:
                resp = _forward_json_to_endpoint(
                    ep, backend.api_key, "/v1/chat/completions", req_body
                )
                usage = resp.get("usage") or {}
                p_tok = int(usage.get("prompt_tokens", 0))
                c_tok = int(usage.get("completion_tokens", 0))
                gateway_tracker.record_usage(p_tok, c_tok)
                realtime_uc += estimate_microcredits(backend, p_tok, c_tok)
                completed += 1
                results.append({"custom_id": custom_id, "status_code": 200, "response": resp})
            except Exception as exc:
                failed += 1
                results.append(
                    {"custom_id": custom_id, "status_code": 502, "error": str(exc)[:200]}
                )

        discounted_uc = (realtime_uc * (100 - BATCH_DISCOUNT_PCT) + 99) // 100
        doc["status"] = (
            "completed" if failed == 0 else ("failed" if completed == 0 else "completed")
        )
        doc["request_counts"] = {
            "total": len(doc.get("requests") or []),
            "completed": completed,
            "failed": failed,
        }
        doc["results"] = results
        doc["estimated_realtime_microcredits"] = realtime_uc
        doc["discounted_batch_microcredits"] = discounted_uc
        doc["completed_at"] = datetime.now(UTC).isoformat()
        with self._lock:
            self._store.put(_NS_BATCHES, batch_id, doc, tenant_id=tenant_id)
        return self._public_batch(doc, include_results=True)

    # --- Canary / Shadow A-B Routing ---
    def upsert_canary_rule(
        self,
        *,
        tenant_id: str,
        primary_model: str,
        canary_model: str,
        canary_weight_pct: int = 10,
        shadow_mode: bool = False,
        max_error_rate: float = 0.05,
    ) -> dict[str, Any]:
        if not primary_model.strip() or not canary_model.strip():
            raise ValueError("primary_model and canary_model are required")
        if not (0 <= canary_weight_pct <= 100):
            raise ValueError("canary_weight_pct must be between 0 and 100")
        rule_id = f"{tenant_id}::{primary_model.strip()}"
        doc = {
            "id": rule_id,
            "tenant_id": tenant_id,
            "primary_model": primary_model.strip(),
            "canary_model": canary_model.strip(),
            "canary_weight_pct": int(canary_weight_pct),
            "shadow_mode": bool(shadow_mode),
            "max_error_rate": float(max_error_rate),
            "state": "Active",
            "stats": {
                "primary": {"requests": 0, "errors": 0, "total_latency_ms": 0.0},
                "canary": {"requests": 0, "errors": 0, "total_latency_ms": 0.0},
            },
            "updated_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_CANARY, rule_id, doc, tenant_id=tenant_id)
        return doc

    def list_canary_rules(self, tenant_id: str) -> list[dict[str, Any]]:
        return self._store.list(_NS_CANARY, tenant_id=tenant_id)

    def route_and_record(
        self,
        *,
        tenant_id: str,
        primary_model: str,
        routing_key: str,
        canary_latency_ms: float | None = None,
        canary_error: bool = False,
    ) -> dict[str, Any]:
        rule_id = f"{tenant_id}::{primary_model.strip()}"
        doc = self._store.get(_NS_CANARY, rule_id)
        if doc is None or doc.get("state") != "Active":
            return {"selected_model": primary_model, "variant": "primary", "shadow_model": None}
        bucket = int(hashlib.sha256(routing_key.encode()).hexdigest()[:8], 16) % 100
        if doc["shadow_mode"]:
            variant = "primary"
            selected = doc["primary_model"]
            shadow = doc["canary_model"] if bucket < int(doc["canary_weight_pct"]) else None
        elif bucket < int(doc["canary_weight_pct"]):
            variant = "canary"
            selected = doc["canary_model"]
            shadow = None
        else:
            variant = "primary"
            selected = doc["primary_model"]
            shadow = None

        bucket_stats = doc["stats"][variant]
        bucket_stats["requests"] = int(bucket_stats["requests"]) + 1
        if canary_error:
            bucket_stats["errors"] = int(bucket_stats["errors"]) + 1
        if canary_latency_ms is not None:
            bucket_stats["total_latency_ms"] = round(
                float(bucket_stats["total_latency_ms"]) + float(canary_latency_ms), 2
            )
        with self._lock:
            self._store.put(_NS_CANARY, rule_id, doc, tenant_id=tenant_id)
        return {
            "selected_model": selected,
            "variant": variant,
            "shadow_model": shadow,
            "bucket": bucket,
        }

    def evaluate_canary(self, *, tenant_id: str, primary_model: str) -> dict[str, Any]:
        rule_id = f"{tenant_id}::{primary_model.strip()}"
        doc = self._store.get(_NS_CANARY, rule_id)
        if doc is None:
            raise KeyError("CanaryRuleNotFound")
        c_stats = doc["stats"]["canary"]
        reqs = int(c_stats["requests"])
        errs = int(c_stats["errors"])
        err_rate = (errs / reqs) if reqs > 0 else 0.0
        avg_lat = round(float(c_stats["total_latency_ms"]) / reqs, 2) if reqs > 0 else 0.0
        if reqs == 0:
            decision = "collect_more_samples"
        elif err_rate > float(doc["max_error_rate"]):
            decision = "rollback"
        else:
            decision = "promote"
        return {
            "primary_model": doc["primary_model"],
            "canary_model": doc["canary_model"],
            "canary_requests": reqs,
            "canary_error_rate": round(err_rate, 4),
            "canary_avg_latency_ms": avg_lat,
            "max_error_rate": doc["max_error_rate"],
            "decision": decision,
        }


def register_openai_batch_canary_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    manager: OpenAIBatchAndCanaryManager | None = None,
    state_store: PlatformStateStore | None = None,
) -> OpenAIBatchAndCanaryManager:
    mgr = manager if manager is not None else OpenAIBatchAndCanaryManager(state_store=state_store)
    app.state.openai_batch_manager = mgr

    @app.post("/v1/batches", include_in_schema=False)
    async def create_openai_batch(
        request: Request, authorization: str | None = Header(default=None)
    ):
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
            doc = mgr.create_batch(
                tenant_id=tid,
                model=str(body["model"]),
                requests_list=list(body.get("requests") or []),
                completion_window=str(body.get("completion_window", "24h")),
                metadata=dict(body.get("metadata") or {}),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(doc, status_code=201)

    @app.get("/v1/batches", include_in_schema=False)
    def list_openai_batches(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="inference:only",
        )
        return JSONResponse({"object": "list", "data": mgr.list_batches(tid)})

    @app.get("/v1/batches/{batch_id}", include_in_schema=False)
    def get_openai_batch(batch_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="inference:only",
        )
        doc = mgr.get_batch(batch_id, tenant_id=tid, include_results=True)
        if doc is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Batch not found"}}, status_code=404
            )
        return JSONResponse(doc)

    @app.post("/v1/batches/{batch_id}/process", include_in_schema=False)
    def process_openai_batch(batch_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="inference:only",
        )
        t0 = time.monotonic()
        try:
            doc = mgr.process_batch(
                batch_id, tenant_id=tid, gateway_tracker=app.state.openai_gateway
            )
        except KeyError:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Batch not found"}}, status_code=404
            )
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        doc["processing_ms"] = round((time.monotonic() - t0) * 1000.0, 2)
        return JSONResponse(doc)

    @app.post("/v1/batches/{batch_id}/cancel", include_in_schema=False)
    def cancel_openai_batch(batch_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="inference:only",
        )
        doc = mgr.cancel_batch(batch_id, tenant_id=tid)
        if doc is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Batch not found"}}, status_code=404
            )
        return JSONResponse(doc)

    @app.post("/api/v1/openai/canary", include_in_schema=False)
    async def upsert_canary(request: Request, authorization: str | None = Header(default=None)):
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
            doc = mgr.upsert_canary_rule(
                tenant_id=tid,
                primary_model=str(body["primary_model"]),
                canary_model=str(body["canary_model"]),
                canary_weight_pct=int(body.get("canary_weight_pct", 10)),
                shadow_mode=bool(body.get("shadow_mode", False)),
                max_error_rate=float(body.get("max_error_rate", 0.05)),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(doc, status_code=201)

    @app.get("/api/v1/openai/canary", include_in_schema=False)
    def list_canary(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="inference:only",
        )
        return JSONResponse({"items": mgr.list_canary_rules(tid)})

    @app.post("/api/v1/openai/canary/route", include_in_schema=False)
    async def route_canary(request: Request, authorization: str | None = Header(default=None)):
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
            res = mgr.route_and_record(
                tenant_id=tid,
                primary_model=str(body["primary_model"]),
                routing_key=str(body.get("routing_key", uuid4().hex)),
                canary_latency_ms=(
                    float(body["canary_latency_ms"])
                    if body.get("canary_latency_ms") is not None
                    else None
                ),
                canary_error=bool(body.get("canary_error", False)),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    @app.post("/api/v1/openai/canary/evaluate", include_in_schema=False)
    async def evaluate_canary_endpoint(
        request: Request, authorization: str | None = Header(default=None)
    ):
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
            res = mgr.evaluate_canary(tenant_id=tid, primary_model=str(body["primary_model"]))
        except KeyError:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Canary rule not found"}}, status_code=404
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    return mgr
