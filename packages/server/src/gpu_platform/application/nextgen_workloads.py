"""Next-Gen AI Workloads: GRPO/RLHF Multi-Role Colocation Planner, Model Factory Promotion Gate & Warm Isolated Agent Sandbox Pool."""

from __future__ import annotations

import threading
import time
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore
from gpu_platform.application.training_algorithms import GPU_VRAM_GIB
from gpu_platform.transport.enforcement import authenticate_actor_or_api_key

_NS_MODEL_FACTORY = "v3_0_model_factory"
_NS_SANDBOXES = "v3_0_agent_sandboxes"


def plan_grpo_rlhf_colocation(
    *,
    actor_params_b: float,
    algorithm: str = "grpo",
    group_size: int = 8,
    max_response_tokens: int = 2048,
    total_gpus: int = 8,
    gpu_sku: str = "NVIDIA-H100-80GB",
    colocated_sleep_wake: bool = True,
) -> dict[str, Any]:
    """Plan GRPO / PPO-RLHF multi-role GPU allocation comparing Colocated Sleep-Wake vs Disaggregated pools."""
    if actor_params_b <= 0 or total_gpus < 1 or group_size < 1:
        raise ValueError("actor_params_b > 0, total_gpus >= 1, and group_size >= 1 are required")
    alg = algorithm.strip().lower()
    if alg not in {"grpo", "ppo_rlhf"}:
        raise ValueError("algorithm must be 'grpo' or 'ppo_rlhf'")

    vram_gib = GPU_VRAM_GIB.get(gpu_sku, 80.0)
    usable = vram_gib * 0.88
    # GRPO drops the separate Critic model (saves ~14 bytes/param vs PPO)
    actor_train_total_gib = actor_params_b * 16.0 * (1e9 / (1024**3))
    ref_weights_gib = actor_params_b * 2.0 * (1e9 / (1024**3))
    critic_train_gib = actor_train_total_gib * 0.85 if alg == "ppo_rlhf" else 0.0
    rollout_weights_gib = actor_params_b * 1.1 * (1e9 / (1024**3))  # FP8/AWQ vLLM rollout weights
    rollout_kv_gib = (actor_params_b * 0.015) * (max_response_tokens / 1024.0) * group_size

    if colocated_sleep_wake:
        # Phase 1 (Rollout): Actor optimizer offloaded/asleep; vLLM uses all `total_gpus`
        rollout_per_gpu = round((rollout_weights_gib + rollout_kv_gib) / total_gpus + 2.5, 2)
        # Phase 2 (Train): vLLM KV cache freed; Actor (+ Reference + optional Critic) uses all `total_gpus`
        train_per_gpu = round(
            (actor_train_total_gib + ref_weights_gib + critic_train_gib) / total_gpus + 4.0, 2
        )
        peak_per_gpu = max(rollout_per_gpu, train_per_gpu)
        feasible = peak_per_gpu <= usable
        rollout_gpus = total_gpus
        train_gpus = total_gpus
        weight_sync_ms = round(actor_params_b * 12.0, 1)  # local NVLink sleep/wake reload
    else:
        rollout_gpus = max(1, (total_gpus * 2) // 3)
        train_gpus = max(1, total_gpus - rollout_gpus)
        rollout_per_gpu = round((rollout_weights_gib + rollout_kv_gib) / rollout_gpus + 2.5, 2)
        train_per_gpu = round(
            (actor_train_total_gib + ref_weights_gib + critic_train_gib) / train_gpus + 4.0, 2
        )
        peak_per_gpu = max(rollout_per_gpu, train_per_gpu)
        feasible = peak_per_gpu <= usable
        weight_sync_ms = round(actor_params_b * 45.0, 1)  # cross-pool NCCL broadcast

    rollout_time_share = round(
        min(0.85, 0.45 + 0.04 * group_size + (max_response_tokens / 8192.0) * 0.25), 2
    )
    bottleneck = "RolloutGenerationBound" if rollout_time_share >= 0.6 else "ActorTrainBound"

    return {
        "algorithm": alg,
        "actor_params_b": actor_params_b,
        "group_size": group_size,
        "colocated_sleep_wake": colocated_sleep_wake,
        "feasible": feasible,
        "gpu_sku": gpu_sku,
        "total_gpus": total_gpus,
        "rollout_gpus": rollout_gpus,
        "train_gpus": train_gpus,
        "rollout_phase_vram_per_gpu_gib": rollout_per_gpu,
        "train_phase_vram_per_gpu_gib": train_per_gpu,
        "peak_vram_per_gpu_gib": peak_per_gpu,
        "gpu_vram_limit_gib": vram_gib,
        "estimated_weight_sync_ms": weight_sync_ms,
        "estimated_rollout_time_share": rollout_time_share,
        "primary_bottleneck": bottleneck,
        "recommendations": [
            "Enable vLLM sleep_mode(level=1) + FP8 rollout weights to keep KV cache headroom > 25%."
            if colocated_sleep_wake
            else "Overlap async rollout generation with actor backward pass across dedicated pools.",
            "GRPO eliminates Critic VRAM (~45% memory savings vs PPO-RLHF)."
            if alg == "grpo"
            else "Switch from PPO-RLHF to GRPO to reclaim Critic GPU memory for larger rollout groups.",
        ],
    }


class NextGenWorkloadManager:
    """Durable manager for Model Factory (Train->Quantize->Eval->Canary) and Warm Isolated Agent Sandboxes."""

    def __init__(
        self,
        *,
        state_store: PlatformStateStore | None = None,
        batch_canary_mgr=None,
        metrics_registry=None,
    ) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )
        self._canary = batch_canary_mgr
        self._metrics = metrics_registry

    # --- Model Factory Promotion Pipeline ---
    def create_model_factory_run(
        self,
        *,
        tenant_id: str,
        owner_id: str,
        base_model: str,
        candidate_model: str,
        checkpoint_sha256: str,
        quantization: str = "fp8",
        benchmark_gates: dict[str, float] | None = None,
        canary_weight_pct: int = 10,
    ) -> dict[str, Any]:
        if not base_model.strip() or not candidate_model.strip():
            raise ValueError("base_model and candidate_model are required")
        q = quantization.strip().lower()
        if q not in {"bf16", "fp8", "awq-int4", "gptq-int4"}:
            raise ValueError("quantization must be bf16, fp8, awq-int4, or gptq-int4")
        run_id = f"mf_{uuid4().hex[:14]}"
        gates = {
            str(k): float(v) for k, v in (benchmark_gates or {"kmmlu": 65.0, "mmlu": 70.0}).items()
        }
        doc: dict[str, Any] = {
            "id": run_id,
            "tenant_id": tenant_id,
            "owner_id": owner_id,
            "base_model": base_model.strip(),
            "candidate_model": candidate_model.strip(),
            "checkpoint_sha256": checkpoint_sha256.strip(),
            "quantization": q,
            "benchmark_gates": gates,
            "canary_weight_pct": int(canary_weight_pct),
            "stage": "AwaitingEvaluation",
            "eval_scores": {},
            "gate_passed": None,
            "failed_metrics": [],
            "canary_rule": None,
            "created_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_MODEL_FACTORY, run_id, doc, tenant_id=tenant_id)
        return doc

    def evaluate_model_factory_gate(
        self,
        run_id: str,
        *,
        tenant_id: str,
        scores: dict[str, float],
    ) -> dict[str, Any]:
        with self._lock:
            doc = self._store.get(_NS_MODEL_FACTORY, run_id)
            if doc is None or str(doc.get("tenant_id")) != tenant_id:
                raise KeyError("ModelFactoryRunNotFound")
            failed: list[dict[str, Any]] = []
            for metric, threshold in (doc.get("benchmark_gates") or {}).items():
                observed = float(scores.get(metric, -1.0))
                # Latency metrics (ending in _ms) require observed <= threshold; quality metrics require >= threshold
                ok = (
                    (observed <= float(threshold))
                    if metric.endswith("_ms")
                    else (observed >= float(threshold))
                )
                if not ok:
                    failed.append(
                        {"metric": metric, "observed": observed, "required": float(threshold)}
                    )
            passed = len(failed) == 0
            doc["eval_scores"] = {str(k): float(v) for k, v in scores.items()}
            doc["gate_passed"] = passed
            doc["failed_metrics"] = failed
            if passed:
                doc["stage"] = "PromotedToCanary"
                if self._canary is not None:
                    doc["canary_rule"] = self._canary.upsert_canary_rule(
                        tenant_id=tenant_id,
                        primary_model=str(doc["base_model"]),
                        canary_model=str(doc["candidate_model"]),
                        canary_weight_pct=int(doc["canary_weight_pct"]),
                    )
                if self._metrics is not None and hasattr(self._metrics, "inc_model_promotions"):
                    self._metrics.inc_model_promotions()
            else:
                doc["stage"] = "GateRejected"
            doc["evaluated_at"] = datetime.now(UTC).isoformat()
            self._store.put(_NS_MODEL_FACTORY, run_id, doc, tenant_id=tenant_id)
            return doc

    def list_model_factory_runs(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_MODEL_FACTORY, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows

    # --- Warm Isolated Agent Sandbox Pool ---
    def ensure_warm_pool(
        self,
        *,
        tenant_id: str,
        pool_size: int = 4,
        image: str = "ghcr.io/keti-nlp/agent-sandbox:python3.12",
        mig_profile: str | None = None,
        ttl_seconds: int = 300,
    ) -> dict[str, Any]:
        if pool_size < 1 or pool_size > 128:
            raise ValueError("pool_size must be between 1 and 128")
        with self._lock:
            existing = self._store.list(_NS_SANDBOXES, tenant_id=tenant_id)
            warm = [s for s in existing if s.get("state") == "Warm"]
            created: list[dict[str, Any]] = []
            while len(warm) + len(created) < pool_size:
                sid = f"sbx_{uuid4().hex[:14]}"
                sbx = {
                    "id": sid,
                    "tenant_id": tenant_id,
                    "state": "Warm",
                    "image": image,
                    "mig_profile": mig_profile,
                    "egress_blocked": True,
                    "read_only_rootfs": True,
                    "ttl_seconds": int(ttl_seconds),
                    "leased_to": None,
                    "leased_at_ts": None,
                    "created_at": datetime.now(UTC).isoformat(),
                }
                self._store.put(_NS_SANDBOXES, sid, sbx, tenant_id=tenant_id)
                created.append(sbx)
            return {
                "warm_ready": len(warm) + len(created),
                "newly_warmed": len(created),
                "egress_blocked": True,
            }

    def acquire_sandbox(
        self, *, tenant_id: str, agent_id: str, task_id: str = ""
    ) -> dict[str, Any]:
        t0 = time.monotonic()
        with self._lock:
            rows = self._store.list(_NS_SANDBOXES, tenant_id=tenant_id)
            warm = next((r for r in rows if r.get("state") == "Warm"), None)
            if warm is None:
                # Cold-create fallback if warm pool temporarily empty
                sid = f"sbx_{uuid4().hex[:14]}"
                warm = {
                    "id": sid,
                    "tenant_id": tenant_id,
                    "state": "Warm",
                    "image": "ghcr.io/keti-nlp/agent-sandbox:python3.12",
                    "mig_profile": None,
                    "egress_blocked": True,
                    "read_only_rootfs": True,
                    "ttl_seconds": 300,
                    "created_at": datetime.now(UTC).isoformat(),
                }
                cold = True
            else:
                cold = False
            warm["state"] = "Leased"
            warm["leased_to"] = agent_id
            warm["task_id"] = task_id
            warm["leased_at_ts"] = time.time()
            self._store.put(_NS_SANDBOXES, warm["id"], warm, tenant_id=tenant_id)
        if self._metrics is not None and hasattr(self._metrics, "inc_sandbox_leases"):
            self._metrics.inc_sandbox_leases()
        return {
            "sandbox": warm,
            "warm_pool_hit": not cold,
            "acquire_latency_ms": round((time.monotonic() - t0) * 1000.0, 2),
        }

    def release_sandbox(self, sandbox_id: str, *, tenant_id: str) -> dict[str, Any] | None:
        with self._lock:
            doc = self._store.get(_NS_SANDBOXES, sandbox_id)
            if doc is None or str(doc.get("tenant_id")) != tenant_id:
                return None
            doc["state"] = "Recycled"
            doc["released_at"] = datetime.now(UTC).isoformat()
            self._store.put(_NS_SANDBOXES, sandbox_id, doc, tenant_id=tenant_id)
            return doc

    def list_sandboxes(self, tenant_id: str) -> list[dict[str, Any]]:
        return self._store.list(_NS_SANDBOXES, tenant_id=tenant_id)


def register_nextgen_workload_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    manager: NextGenWorkloadManager | None = None,
    state_store: PlatformStateStore | None = None,
    metrics_registry=None,
) -> NextGenWorkloadManager:
    mgr = (
        manager
        if manager is not None
        else NextGenWorkloadManager(
            state_store=state_store,
            batch_canary_mgr=getattr(app.state, "openai_batch_manager", None),
            metrics_registry=metrics_registry,
        )
    )
    app.state.nextgen_workload_manager = mgr

    @app.post("/api/v1/ai-workloads/grpo-plan", include_in_schema=False)
    async def grpo_plan_route(request: Request, authorization: str | None = Header(default=None)):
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
            res = plan_grpo_rlhf_colocation(
                actor_params_b=float(body["actor_params_b"]),
                algorithm=str(body.get("algorithm", "grpo")),
                group_size=int(body.get("group_size", 8)),
                max_response_tokens=int(body.get("max_response_tokens", 2048)),
                total_gpus=int(body.get("total_gpus", 8)),
                gpu_sku=str(body.get("gpu_sku", "NVIDIA-H100-80GB")),
                colocated_sleep_wake=bool(body.get("colocated_sleep_wake", True)),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    @app.post("/api/v1/ai-workloads/model-factory", include_in_schema=False)
    async def create_mf_route(request: Request, authorization: str | None = Header(default=None)):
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
            doc = mgr.create_model_factory_run(
                tenant_id=tid,
                owner_id=owner,
                base_model=str(body["base_model"]),
                candidate_model=str(body["candidate_model"]),
                checkpoint_sha256=str(body.get("checkpoint_sha256", "0" * 64)),
                quantization=str(body.get("quantization", "fp8")),
                benchmark_gates=body.get("benchmark_gates"),
                canary_weight_pct=int(body.get("canary_weight_pct", 10)),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(doc, status_code=201)

    @app.get("/api/v1/ai-workloads/model-factory", include_in_schema=False)
    def list_mf_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return JSONResponse({"items": mgr.list_model_factory_runs(tid)})

    @app.post("/api/v1/ai-workloads/model-factory/{run_id}/evaluate-gate", include_in_schema=False)
    async def eval_mf_gate_route(
        run_id: str, request: Request, authorization: str | None = Header(default=None)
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
            doc = mgr.evaluate_model_factory_gate(
                run_id,
                tenant_id=tid,
                scores={str(k): float(v) for k, v in dict(body.get("scores") or {}).items()},
            )
        except KeyError:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Model factory run not found"}},
                status_code=404,
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(doc)

    @app.post("/api/v1/ai-workloads/sandboxes/pool", include_in_schema=False)
    async def ensure_sandbox_pool_route(
        request: Request, authorization: str | None = Header(default=None)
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
            res = mgr.ensure_warm_pool(
                tenant_id=tid,
                pool_size=int(body.get("pool_size", 4)),
                image=str(body.get("image", "ghcr.io/keti-nlp/agent-sandbox:python3.12")),
                mig_profile=body.get("mig_profile"),
                ttl_seconds=int(body.get("ttl_seconds", 300)),
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res, status_code=201)

    @app.post("/api/v1/ai-workloads/sandboxes/acquire", include_in_schema=False)
    async def acquire_sandbox_route(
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
            raw = await request.body()
            body = await request.json() if raw else {}
            res = mgr.acquire_sandbox(
                tenant_id=tid,
                agent_id=str(body.get("agent_id", owner)),
                task_id=str(body.get("task_id", "")),
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    @app.post("/api/v1/ai-workloads/sandboxes/{sandbox_id}/release", include_in_schema=False)
    def release_sandbox_route(sandbox_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        doc = mgr.release_sandbox(sandbox_id, tenant_id=tid)
        if doc is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Sandbox not found"}}, status_code=404
            )
        return JSONResponse(doc)

    @app.get("/api/v1/ai-workloads/sandboxes", include_in_schema=False)
    def list_sandboxes_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return JSONResponse({"items": mgr.list_sandboxes(tid)})

    return mgr
