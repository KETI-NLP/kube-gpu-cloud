"""Bidirectional ChatOps (Slack/Mattermost/Discord) Bot & Multi-Cluster Global Job Federation Router."""

from __future__ import annotations

import hashlib
import hmac
import os
import threading
from datetime import UTC, datetime
from typing import Any

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore
from gpu_platform.transport.enforcement import authenticate_actor_or_api_key

_NS_FED_CLUSTERS = "v3_0_federation_clusters"


class MultiClusterFederationManager:
    """Durable Multi-Cluster Registry & Global Job Router scoring Dataset Locality, Free GPUs, Tariff & Carbon."""

    def __init__(
        self,
        *,
        state_store: PlatformStateStore | None = None,
        metrics_registry=None,
    ) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )
        self._metrics = metrics_registry

    def register_cluster(
        self,
        *,
        tenant_id: str,
        cluster_id: str,
        region: str,
        gpu_sku: str,
        total_gpus: int,
        free_gpus: int,
        cached_datasets: list[str] | None = None,
        tariff_per_kwh: float = 0.14,
        carbon_g_per_kwh: float = 380.0,
        is_on_prem: bool = True,
        healthy: bool = True,
    ) -> dict[str, Any]:
        cid = cluster_id.strip()
        if not cid or total_gpus < 1:
            raise ValueError("cluster_id and total_gpus >= 1 are required")
        doc: dict[str, Any] = {
            "id": f"{tenant_id}::{cid}",
            "cluster_id": cid,
            "tenant_id": tenant_id,
            "region": region.strip(),
            "gpu_sku": gpu_sku.strip(),
            "total_gpus": int(total_gpus),
            "free_gpus": max(0, int(free_gpus)),
            "cached_datasets": [str(d) for d in (cached_datasets or [])],
            "tariff_per_kwh": float(tariff_per_kwh),
            "carbon_g_per_kwh": float(carbon_g_per_kwh),
            "is_on_prem": bool(is_on_prem),
            "healthy": bool(healthy),
            "updated_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_FED_CLUSTERS, doc["id"], doc, tenant_id=tenant_id)
        return doc

    def list_clusters(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_FED_CLUSTERS, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("cluster_id", "")))
        return rows

    def route_global_job(
        self,
        *,
        tenant_id: str,
        gpus: int,
        gpu_sku: str | None = None,
        dataset_name: str | None = None,
        prefer_on_prem: bool = True,
        carbon_weight: float = 0.35,
    ) -> dict[str, Any]:
        clusters = self.list_clusters(tenant_id)
        eligible = [
            c
            for c in clusters
            if c.get("healthy", True)
            and int(c.get("free_gpus", 0)) >= int(gpus)
            and (not gpu_sku or str(c.get("gpu_sku")) == gpu_sku)
        ]
        if not eligible:
            return {
                "routed": False,
                "reason": "No healthy federated cluster matches GPU/SKU requirement",
                "candidates": [],
            }

        max_t = max(float(c["tariff_per_kwh"]) for c in eligible) or 1.0
        max_c = max(float(c["carbon_g_per_kwh"]) for c in eligible) or 1.0
        cw = max(0.0, min(1.0, float(carbon_weight)))
        ranked: list[dict[str, Any]] = []
        for c in eligible:
            locality = (
                1.0 if (dataset_name and dataset_name in (c.get("cached_datasets") or [])) else 0.0
            )
            on_prem_bonus = 0.35 if (prefer_on_prem and c.get("is_on_prem")) else 0.0
            cost_score = 1.0 - (float(c["tariff_per_kwh"]) / max_t) * 0.5
            carbon_score = 1.0 - (float(c["carbon_g_per_kwh"]) / max_c) * 0.5
            headroom = min(1.0, int(c["free_gpus"]) / max(1, int(c["total_gpus"])))
            total_score = round(
                locality * 1.5
                + on_prem_bonus
                + (1.0 - cw) * cost_score
                + cw * carbon_score
                + headroom * 0.3,
                4,
            )
            ranked.append(
                {
                    "cluster_id": c["cluster_id"],
                    "region": c["region"],
                    "gpu_sku": c["gpu_sku"],
                    "free_gpus": c["free_gpus"],
                    "dataset_local_hit": bool(locality),
                    "is_on_prem": bool(c["is_on_prem"]),
                    "routing_score": total_score,
                }
            )
        ranked.sort(key=lambda item: (-item["routing_score"], item["cluster_id"]))
        if self._metrics is not None and hasattr(self._metrics, "inc_federation_routes"):
            self._metrics.inc_federation_routes()
        return {"routed": True, "selected_cluster": ranked[0], "candidates": ranked}


def register_chatops_federation_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    federation_mgr: MultiClusterFederationManager | None = None,
    state_store: PlatformStateStore | None = None,
    metrics_registry=None,
) -> MultiClusterFederationManager:
    fed = (
        federation_mgr
        if federation_mgr is not None
        else MultiClusterFederationManager(
            state_store=state_store, metrics_registry=metrics_registry
        )
    )
    app.state.federation_manager = fed

    @app.post("/api/v1/federation/clusters", include_in_schema=False)
    async def register_fed_cluster_route(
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
            doc = fed.register_cluster(
                tenant_id=tid,
                cluster_id=str(body["cluster_id"]),
                region=str(body.get("region", "kr-seoul")),
                gpu_sku=str(body.get("gpu_sku", "NVIDIA-H100-80GB")),
                total_gpus=int(body["total_gpus"]),
                free_gpus=int(body.get("free_gpus", body["total_gpus"])),
                cached_datasets=body.get("cached_datasets"),
                tariff_per_kwh=float(body.get("tariff_per_kwh", 0.14)),
                carbon_g_per_kwh=float(body.get("carbon_g_per_kwh", 380.0)),
                is_on_prem=bool(body.get("is_on_prem", True)),
                healthy=bool(body.get("healthy", True)),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(doc, status_code=201)

    @app.get("/api/v1/federation/clusters", include_in_schema=False)
    def list_fed_clusters_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return JSONResponse({"items": fed.list_clusters(tid)})

    @app.post("/api/v1/federation/route", include_in_schema=False)
    async def route_fed_job_route(
        request: Request, authorization: str | None = Header(default=None)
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
            res = fed.route_global_job(
                tenant_id=tid,
                gpus=int(body["gpus"]),
                gpu_sku=body.get("gpu_sku"),
                dataset_name=body.get("dataset_name"),
                prefer_on_prem=bool(body.get("prefer_on_prem", True)),
                carbon_weight=float(body.get("carbon_weight", 0.35)),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    @app.post("/api/v1/chatops/interact", include_in_schema=False)
    async def chatops_interact_route(
        request: Request,
        authorization: str | None = Header(default=None),
        x_chatops_signature: str | None = Header(default=None, alias="X-ChatOps-Signature"),
    ):
        tid, actor_id = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        raw = await request.body()
        secret = os.environ.get("GPU_PLATFORM_CHATOPS_SECRET", "").strip()
        if secret:
            expected = hmac.new(secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()
            provided = (x_chatops_signature or "").removeprefix("sha256=")
            if not hmac.compare_digest(expected, provided):
                return JSONResponse(
                    {
                        "error": {
                            "code": "InvalidChatOpsSignature",
                            "message": "HMAC verification failed",
                        }
                    },
                    status_code=401,
                )
        try:
            body = await request.json()
            command = str(body.get("command", "")).strip()
            action_id = str(body.get("action_id", "")).strip()
            chat_actor = str(body.get("actor_id", actor_id))
            sched = app.state.scheduler_engine

            # Interactive button callbacks: approve_job:<id> / reject_job:<id>
            if action_id.startswith(("approve_job:", "reject_job:")):
                approved = action_id.startswith("approve_job:")
                job_id = action_id.split(":", 1)[1].strip()
                doc = sched.decide_approval(
                    job_id,
                    tenant_id=tid,
                    approver_id=chat_actor,
                    approved=approved,
                    note=f"ChatOps {'approved' if approved else 'rejected'} by {chat_actor}",
                    force_admin=bool(body.get("force_admin", False)),
                )
                return JSONResponse(
                    {
                        "response_type": "in_channel",
                        "text": f"Job `{job_id}` -> **{doc['state']}** (by `{chat_actor}`)",
                        "job": doc,
                    }
                )

            # Slash commands: "/gpu status", "/gpu explain <job_id>", "/gpu queue"
            parts = command.split()
            sub = (
                parts[1].lower()
                if len(parts) >= 2 and parts[0] == "/gpu"
                else (parts[0].lower() if parts else "status")
            )
            if sub == "explain" and len(parts) >= 3:
                expl = sched.explain_job(parts[2], tenant_id=tid)
                return JSONResponse(
                    {
                        "response_type": "ephemeral",
                        "text": f"Job `{parts[2]}`: state={expl['state']}, pos={expl.get('queue_position')}, eta={expl.get('estimated_wait_minutes')}m",
                        "detail": expl,
                    }
                )
            if sub == "queue":
                q = sched.rank_queue(tid)
                return JSONResponse(
                    {
                        "response_type": "ephemeral",
                        "text": f"Queued jobs: {len(q)}",
                        "queue": q[:10],
                    }
                )
            pol = sched.get_policy(tid)
            return JSONResponse(
                {
                    "response_type": "ephemeral",
                    "text": f"Kube GPU Cloud v3.0.0 — algorithm=`{pol['algorithm']}`, placement=`{pol['placement_strategy']}`",
                    "policy": pol,
                }
            )
        except PermissionError as exc:
            return JSONResponse(
                {"error": {"code": "SelfApprovalForbidden", "message": str(exc)}}, status_code=403
            )
        except KeyError:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Target job not found"}}, status_code=404
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    return fed
