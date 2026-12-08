"""Hyperparameter sweeps with median early-stopping, idle GPU backfill packing, and elastic training planner."""

from __future__ import annotations

import statistics
import threading
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore
from gpu_platform.transport.enforcement import authenticate_actor_or_api_key

_NS_SWEEPS = "v2_1_sweeps"


def plan_elastic_scaling(
    *,
    running_gpus: int,
    min_gpus: int,
    max_gpus: int,
    free_cluster_gpus: int,
    checkpoint_ready: bool,
    step_gpus: int = 1,
) -> dict[str, Any]:
    """Recommend checkpoint-safe elastic world-size scaling based on cluster headroom."""
    if min_gpus < 1 or max_gpus < min_gpus or running_gpus < 0 or step_gpus < 1:
        raise ValueError("Invalid GPU bounds for elastic scaling")
    if not checkpoint_ready:
        return {
            "action": "hold",
            "reason": "CheckpointNotReady",
            "current_gpus": running_gpus,
            "target_gpus": running_gpus,
            "delta_gpus": 0,
        }
    if running_gpus < max_gpus and free_cluster_gpus >= step_gpus:
        addable = min(max_gpus - running_gpus, (free_cluster_gpus // step_gpus) * step_gpus)
        if addable > 0:
            return {
                "action": "scale_up",
                "reason": "IdleClusterCapacityAvailable",
                "current_gpus": running_gpus,
                "target_gpus": running_gpus + addable,
                "delta_gpus": addable,
            }
    if running_gpus > max_gpus:
        return {
            "action": "scale_down",
            "reason": "ExceedsMaxBounds",
            "current_gpus": running_gpus,
            "target_gpus": max_gpus,
            "delta_gpus": max_gpus - running_gpus,
        }
    return {
        "action": "hold",
        "reason": "AtOptimalCapacity",
        "current_gpus": running_gpus,
        "target_gpus": running_gpus,
        "delta_gpus": 0,
    }


class SweepAndElasticManager:
    """Durable multi-trial hyperparameter sweep engine with early-stopping and backfill planning."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    @property
    def backend_name(self) -> str:
        return self._store.backend_name

    def create_sweep(
        self,
        *,
        tenant_id: str,
        project_id: str,
        name: str,
        metric_name: str = "val_loss",
        goal: str = "minimize",
        trials: list[dict[str, Any]],
        gpus_per_trial: int = 1,
        backfill_eligible: bool = True,
        min_trials_for_early_stop: int = 2,
    ) -> dict[str, Any]:
        clean_goal = goal.strip().lower()
        if not name.strip() or not trials:
            raise ValueError("Sweep name and non-empty trials list are required")
        if clean_goal not in {"minimize", "maximize"}:
            raise ValueError("goal must be 'minimize' or 'maximize'")
        if gpus_per_trial < 1:
            raise ValueError("gpus_per_trial must be >= 1")

        sweep_id = str(uuid4())
        trial_docs: list[dict[str, Any]] = []
        for idx, params in enumerate(trials, start=1):
            trial_docs.append(
                {
                    "trial_id": f"trial-{idx:03d}",
                    "params": dict(params) if isinstance(params, dict) else {"value": params},
                    "state": "Pending",
                    "gpus": int(gpus_per_trial),
                    "latest_step": 0,
                    "latest_metric": None,
                }
            )
        doc = {
            "id": sweep_id,
            "tenant_id": tenant_id,
            "project_id": project_id,
            "name": name.strip(),
            "metric_name": metric_name.strip() or "val_loss",
            "goal": clean_goal,
            "gpus_per_trial": int(gpus_per_trial),
            "backfill_eligible": bool(backfill_eligible),
            "min_trials_for_early_stop": max(2, int(min_trials_for_early_stop)),
            "trials": trial_docs,
            "created_at": datetime.now(UTC).isoformat(),
            "early_stopped_count": 0,
        }
        with self._lock:
            self._store.put(_NS_SWEEPS, sweep_id, doc, tenant_id=tenant_id)
        return doc

    def list_sweeps(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_SWEEPS, tenant_id=tenant_id)
        return sorted(rows, key=lambda x: str(x.get("created_at", "")), reverse=True)

    def report_trial(
        self,
        sweep_id: str,
        *,
        tenant_id: str,
        trial_id: str,
        step: int,
        metric_value: float,
    ) -> dict[str, Any]:
        with self._lock:
            doc = self._store.get(_NS_SWEEPS, sweep_id)
            if doc is None or str(doc.get("tenant_id")) != tenant_id:
                raise KeyError("SweepNotFound")
            target: dict[str, Any] | None = None
            for t in doc["trials"]:
                if t["trial_id"] == trial_id:
                    target = t
                    break
            if target is None:
                raise KeyError("TrialNotFound")

            target["latest_step"] = int(step)
            target["latest_metric"] = float(metric_value)
            if target["state"] == "Pending":
                target["state"] = "Running"

            # Median early-stopping comparison against peers at >= same step
            peer_metrics = [
                float(t["latest_metric"])
                for t in doc["trials"]
                if t["trial_id"] != trial_id
                and t["latest_metric"] is not None
                and int(t["latest_step"]) >= int(step)
            ]
            early_stopped = False
            median_ref: float | None = None
            if len(peer_metrics) >= int(doc["min_trials_for_early_stop"]):
                median_ref = float(statistics.median(peer_metrics))
                if doc["goal"] == "minimize" and float(metric_value) > median_ref * 1.15:
                    target["state"] = "EarlyStopped"
                    early_stopped = True
                elif doc["goal"] == "maximize" and float(metric_value) < median_ref * 0.85:
                    target["state"] = "EarlyStopped"
                    early_stopped = True

            doc["early_stopped_count"] = sum(
                1 for t in doc["trials"] if t["state"] == "EarlyStopped"
            )
            self._store.put(_NS_SWEEPS, sweep_id, doc, tenant_id=tenant_id)
            return {
                "sweep_id": sweep_id,
                "trial": target,
                "early_stopped": early_stopped,
                "peer_median": median_ref,
                "gpus_freed": int(target["gpus"]) if early_stopped else 0,
            }

    def plan_backfill(self, *, tenant_id: str, idle_cluster_gpus: int) -> dict[str, Any]:
        """Pack pending backfill-eligible sweep trials into currently idle cluster GPUs."""
        remaining = max(0, int(idle_cluster_gpus))
        sweeps = self.list_sweeps(tenant_id)
        scheduled: list[dict[str, Any]] = []
        for s in sweeps:
            if not s.get("backfill_eligible"):
                continue
            for t in s.get("trials") or []:
                if t.get("state") != "Pending":
                    continue
                need = int(t.get("gpus", 1))
                if need <= remaining:
                    scheduled.append(
                        {
                            "sweep_id": s["id"],
                            "sweep_name": s["name"],
                            "trial_id": t["trial_id"],
                            "gpus": need,
                            "params": t["params"],
                        }
                    )
                    remaining -= need
        return {
            "idle_cluster_gpus": max(0, int(idle_cluster_gpus)),
            "allocated_backfill_gpus": max(0, int(idle_cluster_gpus)) - remaining,
            "remaining_idle_gpus": remaining,
            "scheduled_trials": scheduled,
        }


def register_sweep_elastic_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    manager: SweepAndElasticManager | None = None,
    state_store: PlatformStateStore | None = None,
) -> SweepAndElasticManager:
    mgr = manager if manager is not None else SweepAndElasticManager(state_store=state_store)
    app.state.sweep_manager = mgr

    @app.post("/api/v1/sweeps", include_in_schema=False)
    async def create_sweep(request: Request, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="sweeps:manage",
        )
        try:
            body = await request.json()
            doc = mgr.create_sweep(
                tenant_id=tid,
                project_id=str(body.get("project_id", "default")),
                name=str(body["name"]),
                metric_name=str(body.get("metric_name", "val_loss")),
                goal=str(body.get("goal", "minimize")),
                trials=list(body.get("trials") or []),
                gpus_per_trial=int(body.get("gpus_per_trial", 1)),
                backfill_eligible=bool(body.get("backfill_eligible", True)),
                min_trials_for_early_stop=int(body.get("min_trials_for_early_stop", 2)),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(doc, status_code=201)

    @app.get("/api/v1/sweeps", include_in_schema=False)
    def list_sweeps(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="sweeps:manage",
        )
        return JSONResponse({"items": mgr.list_sweeps(tid), "backend": mgr.backend_name})

    @app.post("/api/v1/sweeps/{sweep_id}/report-trial", include_in_schema=False)
    async def report_sweep_trial(
        sweep_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="sweeps:manage",
        )
        try:
            body = await request.json()
            res = mgr.report_trial(
                sweep_id,
                tenant_id=tid,
                trial_id=str(body["trial_id"]),
                step=int(body["step"]),
                metric_value=float(body["metric_value"]),
            )
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    @app.post("/api/v1/sweeps/backfill-plan", include_in_schema=False)
    async def plan_backfill_endpoint(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="sweeps:manage",
        )
        try:
            body = await request.json()
            res = mgr.plan_backfill(
                tenant_id=tid, idle_cluster_gpus=int(body.get("idle_cluster_gpus", 0))
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    @app.post("/api/v1/elastic/plan", include_in_schema=False)
    async def plan_elastic_endpoint(
        request: Request, authorization: str | None = Header(default=None)
    ):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="sweeps:manage",
        )
        try:
            body = await request.json()
            res = plan_elastic_scaling(
                running_gpus=int(body["running_gpus"]),
                min_gpus=int(body.get("min_gpus", 1)),
                max_gpus=int(body["max_gpus"]),
                free_cluster_gpus=int(body.get("free_cluster_gpus", 0)),
                checkpoint_ready=bool(body.get("checkpoint_ready", True)),
                step_gpus=int(body.get("step_gpus", 1)),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    return mgr
