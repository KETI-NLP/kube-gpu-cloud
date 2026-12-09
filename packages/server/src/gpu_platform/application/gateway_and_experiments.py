"""v3.1.0 LLM Gateway v3 (Anthropic /v1/messages, RAG /v1/rerank, Key Hard Budget Cap) & Air-Gapped Experiment Tracker."""

from __future__ import annotations

import json
import math
import re
import threading
import time
from collections import Counter
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse, StreamingResponse

from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_KEY_BUDGETS = "v3_1_key_budgets"
_NS_EXPERIMENTS = "v3_1_experiment_runs"


def _tokenize_bilingual(text: str) -> Counter[str]:
    low = text.lower()
    words = re.findall(r"[a-z0-9가-힣]+", low)
    grams: list[str] = list(words)
    compact = re.sub(r"\s+", "", low)
    for i in range(max(0, len(compact) - 2)):
        grams.append(compact[i : i + 3])
    return Counter(grams)


def _cosine_similarity(a: Counter[str], b: Counter[str]) -> float:
    if not a or not b:
        return 0.0
    common = set(a.keys()) & set(b.keys())
    dot = float(sum(a[k] * b[k] for k in common))
    norm_a = math.sqrt(float(sum(v * v for v in a.values())))
    norm_b = math.sqrt(float(sum(v * v for v in b.values())))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def score_rerank_documents(
    *,
    query: str,
    documents: list[str],
    top_n: int | None = None,
    return_documents: bool = True,
) -> list[dict[str, Any]]:
    """Zero-dependency bilingual lexical+char-3gram relevance reranker for /v1/rerank."""
    q_vec = _tokenize_bilingual(query)
    scored: list[dict[str, Any]] = []
    for idx, doc in enumerate(documents):
        sim = _cosine_similarity(q_vec, _tokenize_bilingual(doc))
        entry: dict[str, Any] = {
            "index": idx,
            "relevance_score": round(min(1.0, max(0.0, sim)), 6),
        }
        if return_documents:
            entry["document"] = {"text": doc}
        scored.append(entry)
    scored.sort(key=lambda item: float(item["relevance_score"]), reverse=True)
    if top_n is not None and top_n > 0:
        scored = scored[:top_n]
    return scored


class KeyBudgetManager:
    """Hard microcredit spend caps per Scoped API Key (blocks with 402 KeyBudgetExceeded)."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def set_budget(
        self,
        *,
        tenant_id: str,
        key_id: str,
        budget_limit_microcredits: int,
        reset_spent: bool = False,
    ) -> dict[str, Any]:
        if budget_limit_microcredits < 0:
            raise ValueError("budget_limit_microcredits must be >= 0")
        with self._lock:
            existing = self._store.get(_NS_KEY_BUDGETS, key_id) or {}
            spent = 0 if reset_spent else int(existing.get("spent_microcredits", 0))
            rec = {
                "key_id": key_id,
                "tenant_id": tenant_id,
                "budget_limit_microcredits": int(budget_limit_microcredits),
                "spent_microcredits": spent,
                "remaining_microcredits": max(0, int(budget_limit_microcredits) - spent),
                "updated_at": datetime.now(UTC).isoformat(),
            }
            self._store.put(_NS_KEY_BUDGETS, key_id, rec, tenant_id=tenant_id)
            return rec

    def get_budget(self, key_id: str) -> dict[str, Any] | None:
        rec = self._store.get(_NS_KEY_BUDGETS, key_id)
        if rec is None:
            return None
        limit = int(rec.get("budget_limit_microcredits", 0))
        spent = int(rec.get("spent_microcredits", 0))
        rec["remaining_microcredits"] = max(0, limit - spent) if limit > 0 else -1
        return rec

    def check_and_charge(
        self,
        *,
        tenant_id: str,
        key_id: str,
        charge_microcredits: int,
    ) -> tuple[bool, dict[str, Any]]:
        """Atomically check hard budget cap and charge spend. Limit == 0 means unlimited."""
        with self._lock:
            rec = self._store.get(_NS_KEY_BUDGETS, key_id)
            if rec is None:
                return True, {
                    "key_id": key_id,
                    "budget_limit_microcredits": 0,
                    "spent_microcredits": 0,
                    "remaining_microcredits": -1,
                }
            limit = int(rec.get("budget_limit_microcredits", 0))
            spent = int(rec.get("spent_microcredits", 0))
            delta = max(1, int(charge_microcredits))
            if limit > 0 and spent + delta > limit:
                rec["remaining_microcredits"] = max(0, limit - spent)
                return False, rec
            spent += delta
            rec["spent_microcredits"] = spent
            rec["remaining_microcredits"] = max(0, limit - spent) if limit > 0 else -1
            rec["updated_at"] = datetime.now(UTC).isoformat()
            self._store.put(_NS_KEY_BUDGETS, key_id, rec, tenant_id=tenant_id)
            return True, rec


class ExperimentTrackerManager:
    """Air-gapped built-in experiment tracker (runs, metric curves, best checkpoints, run-vs-run diff)."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def create_run(
        self,
        *,
        tenant_id: str,
        owner: str,
        experiment_name: str,
        run_name: str = "",
        hyperparams: dict[str, Any] | None = None,
        tags: list[str] | None = None,
        git_commit: str = "",
    ) -> dict[str, Any]:
        exp = experiment_name.strip()
        if not exp:
            raise ValueError("experiment_name is required")
        run_id = f"exp_{uuid4().hex[:12]}"
        rec: dict[str, Any] = {
            "id": run_id,
            "tenant_id": tenant_id,
            "owner": owner,
            "experiment_name": exp,
            "run_name": run_name.strip() or f"{exp}-{run_id[-6:]}",
            "hyperparams": dict(hyperparams or {}),
            "tags": sorted({str(t).strip() for t in (tags or []) if str(t).strip()}),
            "git_commit": git_commit.strip(),
            "metrics": {},
            "latest_metrics": {},
            "best_checkpoint": None,
            "state": "Running",
            "created_at": datetime.now(UTC).isoformat(),
            "updated_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_EXPERIMENTS, run_id, rec, tenant_id=tenant_id)
        return rec

    def list_runs(
        self, tenant_id: str, *, experiment_name: str | None = None
    ) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_EXPERIMENTS, tenant_id=tenant_id)
        if experiment_name:
            rows = [r for r in rows if r.get("experiment_name") == experiment_name]
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows

    def log_metrics(
        self,
        *,
        tenant_id: str,
        run_id: str,
        step: int,
        values: dict[str, float],
        checkpoint_uri: str | None = None,
        primary_metric: str = "eval_loss",
        lower_is_better: bool = True,
    ) -> dict[str, Any]:
        with self._lock:
            rec = self._store.get(_NS_EXPERIMENTS, run_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                raise KeyError(f"Experiment run '{run_id}' not found")
            series: dict[str, list[dict[str, Any]]] = dict(rec.get("metrics") or {})
            latest: dict[str, float] = dict(rec.get("latest_metrics") or {})
            ts = datetime.now(UTC).isoformat()
            for k, v in values.items():
                fval = float(v)
                pts = list(series.get(k) or [])
                pts.append({"step": int(step), "value": fval, "ts": ts})
                series[k] = pts[-500:]
                latest[k] = fval
            rec["metrics"] = series
            rec["latest_metrics"] = latest

            if checkpoint_uri and primary_metric in values:
                score = float(values[primary_metric])
                cur_best = rec.get("best_checkpoint")
                is_better = cur_best is None or (
                    (score < float(cur_best["metric_value"]))
                    if lower_is_better
                    else (score > float(cur_best["metric_value"]))
                )
                if is_better:
                    rec["best_checkpoint"] = {
                        "uri": checkpoint_uri,
                        "step": int(step),
                        "metric_name": primary_metric,
                        "metric_value": score,
                        "lower_is_better": lower_is_better,
                        "recorded_at": ts,
                    }
            rec["updated_at"] = ts
            self._store.put(_NS_EXPERIMENTS, run_id, rec, tenant_id=tenant_id)
            return rec

    def diff_runs(
        self,
        *,
        tenant_id: str,
        run_a_id: str,
        run_b_id: str,
        primary_metric: str = "eval_loss",
        lower_is_better: bool = True,
    ) -> dict[str, Any]:
        run_a = self._store.get(_NS_EXPERIMENTS, run_a_id)
        run_b = self._store.get(_NS_EXPERIMENTS, run_b_id)
        if run_a is None or run_a.get("tenant_id") != tenant_id:
            raise KeyError(f"Experiment run '{run_a_id}' not found")
        if run_b is None or run_b.get("tenant_id") != tenant_id:
            raise KeyError(f"Experiment run '{run_b_id}' not found")

        hp_a = dict(run_a.get("hyperparams") or {})
        hp_b = dict(run_b.get("hyperparams") or {})
        changed_hp: dict[str, dict[str, Any]] = {}
        for k in sorted(set(hp_a.keys()) | set(hp_b.keys())):
            if hp_a.get(k) != hp_b.get(k):
                changed_hp[k] = {"run_a": hp_a.get(k), "run_b": hp_b.get(k)}

        met_a = dict(run_a.get("latest_metrics") or {})
        met_b = dict(run_b.get("latest_metrics") or {})
        metric_deltas: dict[str, dict[str, Any]] = {}
        for k in sorted(set(met_a.keys()) | set(met_b.keys())):
            va = met_a.get(k)
            vb = met_b.get(k)
            delta = round(float(vb) - float(va), 6) if va is not None and vb is not None else None
            metric_deltas[k] = {"run_a": va, "run_b": vb, "delta_b_minus_a": delta}

        winner = "tie"
        if primary_metric in met_a and primary_metric in met_b:
            va_p = float(met_a[primary_metric])
            vb_p = float(met_b[primary_metric])
            if va_p != vb_p:
                b_wins = (vb_p < va_p) if lower_is_better else (vb_p > va_p)
                winner = run_b_id if b_wins else run_a_id

        return {
            "run_a": {
                "id": run_a_id,
                "run_name": run_a["run_name"],
                "best_checkpoint": run_a.get("best_checkpoint"),
            },
            "run_b": {
                "id": run_b_id,
                "run_name": run_b["run_name"],
                "best_checkpoint": run_b.get("best_checkpoint"),
            },
            "changed_hyperparams": changed_hp,
            "metric_deltas": metric_deltas,
            "primary_metric": primary_metric,
            "lower_is_better": lower_is_better,
            "winner_run_id": winner,
        }


def _extract_anthropic_auth(authorization: str | None, x_api_key: str | None) -> str | None:
    if authorization and authorization.strip():
        return authorization
    if x_api_key and x_api_key.strip():
        return f"Bearer {x_api_key.strip()}"
    return None


def _extract_text_from_anthropic_content(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for block in content:
            if isinstance(block, dict) and block.get("type") == "text":
                parts.append(str(block.get("text", "")))
            elif isinstance(block, str):
                parts.append(block)
        return "\n".join(parts)
    return str(content)


def register_gateway_and_experiment_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    state_store: PlatformStateStore | None = None,
    metrics_registry=None,
) -> tuple[KeyBudgetManager, ExperimentTrackerManager]:
    budget_mgr = KeyBudgetManager(state_store=state_store)
    exp_mgr = ExperimentTrackerManager(state_store=state_store)
    app.state.key_budget_manager = budget_mgr
    app.state.experiment_tracker = exp_mgr

    def _resolve_key_id(auth_header: str | None) -> str | None:
        if not auth_header or not auth_header.startswith("Bearer "):
            return None
        raw = auth_header[7:].strip()
        if not raw.startswith("gp_sk_"):
            return None
        ks = getattr(app.state, "api_key_store", None)
        if ks is None:
            return None
        rec = ks.verify(raw, required_scope="inference:only")
        return str(rec.id) if rec is not None else None

    @app.put("/api/v1/keys/{key_id}/budget", include_in_schema=False)
    @app.put("/api/v1/api-keys/{key_id}/budget", include_in_schema=False)
    async def set_key_budget_route(
        key_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        try:
            body = await request.json()
            return budget_mgr.set_budget(
                tenant_id=tid,
                key_id=key_id,
                budget_limit_microcredits=int(body.get("budget_limit_microcredits", 0)),
                reset_spent=bool(body.get("reset_spent", False)),
            )
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/keys/{key_id}/budget", include_in_schema=False)
    @app.get("/api/v1/api-keys/{key_id}/budget", include_in_schema=False)
    def get_key_budget_route(key_id: str, authorization: str | None = Header(default=None)):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="billing:read",
        )
        rec = budget_mgr.get_budget(key_id)
        if rec is None:
            return {
                "key_id": key_id,
                "budget_limit_microcredits": 0,
                "spent_microcredits": 0,
                "remaining_microcredits": -1,
            }
        return rec

    @app.post("/v1/messages", include_in_schema=False)
    async def anthropic_messages_route(
        request: Request,
        authorization: str | None = Header(default=None),
        x_api_key: str | None = Header(default=None, alias="x-api-key"),
    ):
        """Anthropic Messages API compatible endpoint for Claude Code / Cursor -> in-house LLMs."""
        eff_auth = _extract_anthropic_auth(authorization, x_api_key)
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            eff_auth,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="inference:only",
        )
        body = await request.json()
        model = str(body.get("model", "")).strip()
        messages = list(body.get("messages") or [])
        system_prompt = str(body.get("system", "")).strip()
        if not model or not messages:
            return JSONResponse(
                {
                    "type": "error",
                    "error": {
                        "type": "invalid_request_error",
                        "message": "model and messages are required",
                    },
                },
                status_code=400,
            )

        # Estimate input tokens & charge key hard budget cap before generation
        prompt_text = (
            system_prompt
            + "\n"
            + "\n".join(
                _extract_text_from_anthropic_content(m.get("content", "")) for m in messages
            )
        )
        input_tokens = max(1, len(prompt_text.split()) * 2)
        output_tokens = min(int(body.get("max_tokens", 256)), 64)
        est_cost_uc = max(1, (input_tokens + output_tokens) // 4)

        key_id = _resolve_key_id(eff_auth)
        if key_id is not None:
            ok, budget_state = budget_mgr.check_and_charge(
                tenant_id=tid, key_id=key_id, charge_microcredits=est_cost_uc
            )
            if not ok:
                if metrics_registry is not None and hasattr(
                    metrics_registry, "inc_key_budget_blocks"
                ):
                    metrics_registry.inc_key_budget_blocks()
                return JSONResponse(
                    {
                        "type": "error",
                        "error": {
                            "type": "KeyBudgetExceeded",
                            "message": (
                                f"API key hard budget cap exceeded "
                                f"({budget_state['spent_microcredits']}/{budget_state['budget_limit_microcredits']} uC)"
                            ),
                        },
                    },
                    status_code=402,
                )

        # Optional PII/secret redaction using vault if present
        vault = getattr(app.state, "secrets_vault_manager", None)
        last_user_msg = _extract_text_from_anthropic_content(messages[-1].get("content", ""))
        if vault is not None:
            last_user_msg = str(vault.redact_text(tid, last_user_msg)["redacted_text"])

        gw = getattr(app.state, "openai_gateway", None)
        backend_info = "local-synthetic"
        if gw is not None:
            backend, adapter, _ = gw.resolve_model_and_adapter(model)
            if backend is not None:
                backend_info = f"{backend.model_id}" + (f":{adapter}" if adapter else "")

        # v4.0.0 Real Upstream Proxy Bridge (Anthropic-compatible vLLM / LiteLLM / Claude backend)
        upstream_reg = getattr(app.state, "upstream_proxy_registry", None)
        if upstream_reg is not None and not bool(body.get("stream", False)):
            proxied, up_resp, up_meta = upstream_reg.forward_json(
                tenant_id=tid,
                channel="anthropic",
                payload=body,
                metrics_registry=metrics_registry,
            )
            if proxied and isinstance(up_resp, dict):
                if metrics_registry is not None and hasattr(
                    metrics_registry, "inc_anthropic_messages"
                ):
                    metrics_registry.inc_anthropic_messages()
                up_resp.setdefault("meta", {})
                if isinstance(up_resp["meta"], dict):
                    up_resp["meta"]["upstream_proxy"] = up_meta
                return up_resp

        reply_text = f"[{backend_info}] Processed via Kube GPU Cloud Anthropic Gateway: {last_user_msg[:180]}"
        if metrics_registry is not None and hasattr(metrics_registry, "inc_anthropic_messages"):
            metrics_registry.inc_anthropic_messages()
        msg_id = f"msg_{uuid4().hex[:20]}"
        if bool(body.get("stream", False)):

            def _sse_stream() -> Iterator[str]:
                start_ev = {
                    "type": "message_start",
                    "message": {
                        "id": msg_id,
                        "type": "message",
                        "role": "assistant",
                        "model": model,
                        "content": [],
                        "usage": {"input_tokens": input_tokens, "output_tokens": 0},
                    },
                }
                yield f"event: message_start\ndata: {json.dumps(start_ev)}\n\n"
                yield (
                    "event: content_block_start\n"
                    f"data: {json.dumps({'type': 'content_block_start', 'index': 0, 'content_block': {'type': 'text', 'text': ''}})}\n\n"
                )
                words = reply_text.split(" ")
                for idx, w in enumerate(words):
                    piece = w if idx == 0 else f" {w}"
                    delta_ev = {
                        "type": "content_block_delta",
                        "index": 0,
                        "delta": {"type": "text_delta", "text": piece},
                    }
                    yield f"event: content_block_delta\ndata: {json.dumps(delta_ev)}\n\n"
                yield f"event: content_block_stop\ndata: {json.dumps({'type': 'content_block_stop', 'index': 0})}\n\n"
                msg_delta = {
                    "type": "message_delta",
                    "delta": {"stop_reason": "end_turn", "stop_sequence": None},
                    "usage": {"output_tokens": output_tokens},
                }
                yield f"event: message_delta\ndata: {json.dumps(msg_delta)}\n\n"
                yield f"event: message_stop\ndata: {json.dumps({'type': 'message_stop'})}\n\n"

            return StreamingResponse(
                _sse_stream(),
                media_type="text/event-stream",
                headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
            )

        return {
            "id": msg_id,
            "type": "message",
            "role": "assistant",
            "model": model,
            "content": [{"type": "text", "text": reply_text}],
            "stop_reason": "end_turn",
            "stop_sequence": None,
            "usage": {
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "estimated_microcredits": est_cost_uc,
            },
            "meta": {"gateway_backend": backend_info, "timestamp": int(time.time())},
        }

    @app.post("/v1/rerank", include_in_schema=False)
    async def rerank_route(
        request: Request,
        authorization: str | None = Header(default=None),
        x_api_key: str | None = Header(default=None, alias="x-api-key"),
    ):
        """Cohere/Jina/vLLM-compatible RAG Reranker endpoint (/v1/rerank)."""
        eff_auth = _extract_anthropic_auth(authorization, x_api_key)
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            eff_auth,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="inference:only",
        )
        body = await request.json()
        query = str(body.get("query", "")).strip()
        raw_docs = list(body.get("documents") or [])
        docs = [d["text"] if isinstance(d, dict) and "text" in d else str(d) for d in raw_docs]
        if not query or not docs:
            return JSONResponse(
                {
                    "error": {
                        "code": "ValidationError",
                        "message": "query and non-empty documents are required",
                    }
                },
                status_code=422,
            )

        key_id = _resolve_key_id(eff_auth)
        if key_id is not None:
            ok, budget_state = budget_mgr.check_and_charge(
                tenant_id=tid, key_id=key_id, charge_microcredits=max(1, len(docs))
            )
            if not ok:
                if metrics_registry is not None and hasattr(
                    metrics_registry, "inc_key_budget_blocks"
                ):
                    metrics_registry.inc_key_budget_blocks()
                return JSONResponse(
                    {
                        "error": {
                            "code": "KeyBudgetExceeded",
                            "message": f"Key budget exceeded ({budget_state['spent_microcredits']}/{budget_state['budget_limit_microcredits']} uC)",
                        }
                    },
                    status_code=402,
                )

        top_n = int(body["top_n"]) if body.get("top_n") is not None else None
        return_docs = bool(body.get("return_documents", True))

        # v4.0.0 Real Upstream Proxy Bridge (TEI / vLLM / Jina / Cohere Reranker)
        upstream_reg = getattr(app.state, "upstream_proxy_registry", None)
        if upstream_reg is not None:
            proxied, up_resp, up_meta = upstream_reg.forward_json(
                tenant_id=tid,
                channel="rerank",
                payload=body,
                metrics_registry=metrics_registry,
            )
            if proxied and isinstance(up_resp, dict):
                if metrics_registry is not None and hasattr(
                    metrics_registry, "inc_rerank_requests"
                ):
                    metrics_registry.inc_rerank_requests()
                up_resp.setdefault("meta", {})
                if isinstance(up_resp["meta"], dict):
                    up_resp["meta"]["upstream_proxy"] = up_meta
                return up_resp

        results = score_rerank_documents(
            query=query, documents=docs, top_n=top_n, return_documents=return_docs
        )
        if metrics_registry is not None and hasattr(metrics_registry, "inc_rerank_requests"):
            metrics_registry.inc_rerank_requests()
        return {
            "id": f"rrk_{uuid4().hex[:16]}",
            "model": str(body.get("model", "bge-reranker-v2-m3")),
            "results": results,
            "meta": {"billed_units": {"search_units": 1, "documents_scored": len(docs)}},
        }

    @app.post("/api/v1/experiments/runs", include_in_schema=False)
    async def create_experiment_run_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        try:
            body = await request.json()
            rec = exp_mgr.create_run(
                tenant_id=tid,
                owner=owner,
                experiment_name=str(body.get("experiment_name", "")),
                run_name=str(body.get("run_name", "")),
                hyperparams=body.get("hyperparams"),
                tags=body.get("tags"),
                git_commit=str(body.get("git_commit", "")),
            )
            return JSONResponse(rec, status_code=201)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/experiments/runs", include_in_schema=False)
    def list_experiment_runs_route(
        experiment_name: str | None = None,
        authorization: str | None = Header(default=None),
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )
        return {"items": exp_mgr.list_runs(tid, experiment_name=experiment_name)}

    @app.post("/api/v1/experiments/runs/{run_id}/metrics", include_in_schema=False)
    async def log_experiment_metrics_route(
        run_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        try:
            body = await request.json()
            return exp_mgr.log_metrics(
                tenant_id=tid,
                run_id=run_id,
                step=int(body.get("step", 0)),
                values={str(k): float(v) for k, v in dict(body.get("values") or {}).items()},
                checkpoint_uri=body.get("checkpoint_uri"),
                primary_metric=str(body.get("primary_metric", "eval_loss")),
                lower_is_better=bool(body.get("lower_is_better", True)),
            )
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )

    @app.post("/api/v1/experiments/diff", include_in_schema=False)
    async def diff_experiment_runs_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )
        try:
            body = await request.json()
            return exp_mgr.diff_runs(
                tenant_id=tid,
                run_a_id=str(body.get("run_a_id", "")),
                run_b_id=str(body.get("run_b_id", "")),
                primary_metric=str(body.get("primary_metric", "eval_loss")),
                lower_is_better=bool(body.get("lower_is_better", True)),
            )
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )

    return budget_mgr, exp_mgr
