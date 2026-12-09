"""Topology-aware (NVLink / InfiniBand / Rack) Gang placement planner and shared model cache manager."""

from __future__ import annotations

import hashlib
import itertools
import threading
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from typing import Any

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_MODEL_CACHE = "model_cache"


@dataclass(frozen=True)
class TopologyNode:
    name: str
    arch: str
    gpu_sku: str
    free_gpus: int
    nvlink_domain: str = ""
    ib_fabric: str = ""
    rack: str = ""
    cached_models: tuple[str, ...] = field(default_factory=tuple)


def plan_gang_placement(
    nodes: list[TopologyNode],
    *,
    needed_gpus: int,
    gpus_per_node: int,
    required_arch: str | None = None,
    required_sku: str | None = None,
    preferred_model_cache: str | None = None,
    excluded_nodes: set[str] | None = None,
) -> dict[str, Any]:
    """Select the highest-locality Gang node group (NVLink > InfiniBand > Rack + Cache Affinity).

    Returns the winning node list, score breakdown, and a ready-to-apply Kubernetes
    `nodeAffinity` spec pinning the Volcano Job or LeaderWorkerSet to those nodes.
    """
    if needed_gpus < 1 or gpus_per_node < 1 or needed_gpus % gpus_per_node != 0:
        raise ValueError("needed_gpus must be a positive multiple of gpus_per_node")
    nodes_needed = needed_gpus // gpus_per_node
    excluded = excluded_nodes or set()

    eligible = [
        n
        for n in nodes
        if n.name not in excluded
        and n.free_gpus >= gpus_per_node
        and (required_arch is None or n.arch == required_arch)
        and (required_sku is None or n.gpu_sku == required_sku)
    ]
    if len(eligible) < nodes_needed:
        return {
            "schedulable": False,
            "reason": "InsufficientEligibleTopologyNodes",
            "nodes_needed": nodes_needed,
            "eligible_count": len(eligible),
            "excluded_maintenance_nodes": sorted(n.name for n in nodes if n.name in excluded),
            "selected_nodes": [],
        }

    # Bound combinatorial search safely by sorting top candidates per domain
    pool = sorted(
        eligible,
        key=lambda n: (
            preferred_model_cache in n.cached_models if preferred_model_cache else False,
            bool(n.nvlink_domain),
            bool(n.ib_fabric),
            n.free_gpus,
            n.name,
        ),
        reverse=True,
    )[:24]

    best_combo: tuple[TopologyNode, ...] | None = None
    best_score = -1
    best_breakdown: dict[str, int] = {}

    for combo in itertools.combinations(pool, nodes_needed):
        nv_domains = {n.nvlink_domain for n in combo if n.nvlink_domain}
        ib_fabrics = {n.ib_fabric for n in combo if n.ib_fabric}
        racks = {n.rack for n in combo if n.rack}

        same_nvlink = len(nv_domains) == 1 and all(n.nvlink_domain for n in combo)
        same_ib = len(ib_fabrics) == 1 and all(n.ib_fabric for n in combo)
        same_rack = len(racks) == 1 and all(n.rack for n in combo)
        cache_hits = (
            sum(1 for n in combo if preferred_model_cache in n.cached_models)
            if preferred_model_cache
            else 0
        )

        nv_pts = 100 if same_nvlink else 0
        ib_pts = 60 if same_ib else 0
        rack_pts = 30 if same_rack else 0
        cache_pts = cache_hits * 40
        total = nv_pts + ib_pts + rack_pts + cache_pts
        if total > best_score:
            best_score = total
            best_combo = combo
            best_breakdown = {
                "nvlink_locality": nv_pts,
                "infiniband_locality": ib_pts,
                "rack_locality": rack_pts,
                "model_cache_affinity": cache_pts,
                "cache_warm_nodes": cache_hits,
                "total_score": total,
            }

    assert best_combo is not None
    selected_names = [n.name for n in best_combo]
    k8s_affinity = {
        "nodeAffinity": {
            "requiredDuringSchedulingIgnoredDuringExecution": {
                "nodeSelectorTerms": [
                    {
                        "matchExpressions": [
                            {
                                "key": "kubernetes.io/hostname",
                                "operator": "In",
                                "values": selected_names,
                            }
                        ]
                    }
                ]
            }
        }
    }
    return {
        "schedulable": True,
        "needed_gpus": needed_gpus,
        "gpus_per_node": gpus_per_node,
        "nodes_needed": nodes_needed,
        "selected_nodes": selected_names,
        "excluded_maintenance_nodes": sorted(n.name for n in nodes if n.name in excluded),
        "score_breakdown": best_breakdown,
        "kubernetes_affinity": k8s_affinity,
    }


@dataclass
class CachedModelEntry:
    model_uri: str
    node_name: str
    state: str  # Warming | Warm
    artifact_sha256: str
    size_gib: float
    updated_at: str


class ModelCacheManager:
    """Durable shared read-only model/dataset pre-warming cache state across GPU nodes."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    @property
    def backend_name(self) -> str:
        return self._store.backend_name

    def warm(
        self,
        *,
        model_uri: str,
        nodes: list[str],
        artifact_sha256: str = "",
        size_gib: float = 0.0,
        mark_ready: bool = True,
    ) -> list[dict[str, Any]]:
        if not model_uri.strip() or not nodes:
            raise ValueError("model_uri and non-empty nodes list are required")
        state = "Warm" if mark_ready else "Warming"
        ts = datetime.now(UTC).isoformat()
        digest = artifact_sha256 or hashlib.sha256(model_uri.encode()).hexdigest()
        results: list[dict[str, Any]] = []
        with self._lock:
            for node in nodes:
                entry = CachedModelEntry(
                    model_uri=model_uri.strip(),
                    node_name=node.strip(),
                    state=state,
                    artifact_sha256=digest,
                    size_gib=max(0.0, float(size_gib)),
                    updated_at=ts,
                )
                self._store.put(
                    _NS_MODEL_CACHE,
                    f"{entry.model_uri}::{entry.node_name}",
                    asdict(entry),
                )
                results.append(asdict(entry))
        return results

    def warm_nodes_for(self, model_uri: str) -> set[str]:
        rows = self._store.list(_NS_MODEL_CACHE)
        return {
            str(e["node_name"])
            for e in rows
            if e.get("model_uri") == model_uri and e.get("state") == "Warm"
        }

    def status(self) -> dict[str, Any]:
        items = self._store.list(_NS_MODEL_CACHE)
        warm_models = {str(e["model_uri"]) for e in items if e.get("state") == "Warm"}
        return {
            "warm_model_count": len(warm_models),
            "total_node_entries": len(items),
            "backend": self.backend_name,
            "items": sorted(items, key=lambda x: (str(x["model_uri"]), str(x["node_name"]))),
        }


def register_topology_cache_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    cache_manager: ModelCacheManager | None = None,
    state_store: PlatformStateStore | None = None,
    metrics_registry=None,
) -> ModelCacheManager:
    mgr = cache_manager if cache_manager is not None else ModelCacheManager(state_store=state_store)
    app.state.model_cache = mgr

    def _auth(authorization: str | None) -> str:
        credential = token_parser(authorization)
        if (
            credential.startswith("gp_sk_")
            and getattr(app.state, "api_key_store", None) is not None
        ):
            from gpu_platform.domain.models import Problem

            rec = app.state.api_key_store.verify(credential, required_scope="fleet:read")
            if rec is None:
                raise Problem("Forbidden", 403, "fleet:read API key scope required")
            return str(rec.tenant_id)

        def _check() -> str:
            with uow_factory() as u:
                actor = u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())
                return str(actor.tenant_id)

        return run(_check)

    @app.post("/api/v1/cache/warm", include_in_schema=False)
    async def warm_model_cache(request: Request, authorization: str | None = Header(default=None)):
        _auth(authorization)
        try:
            body = await request.json()
            entries = mgr.warm(
                model_uri=str(body["model_uri"]),
                nodes=[str(n) for n in (body.get("nodes") or [])],
                artifact_sha256=str(body.get("artifact_sha256", "")),
                size_gib=float(body.get("size_gib", 0.0)),
                mark_ready=bool(body.get("mark_ready", True)),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        if metrics_registry is not None:
            metrics_registry.set_cache_warm_models(mgr.status()["warm_model_count"])
        return JSONResponse({"entries": entries, "status": mgr.status()}, status_code=201)

    @app.get("/api/v1/cache/status", include_in_schema=False)
    def get_cache_status(authorization: str | None = Header(default=None)):
        _auth(authorization)
        return JSONResponse(mgr.status())

    @app.post("/api/v1/placement/plan", include_in_schema=False)
    async def plan_placement_endpoint(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tenant_id = _auth(authorization)
        try:
            body = await request.json()
            pref_model = body.get("preferred_model_cache")
            warm_set = mgr.warm_nodes_for(str(pref_model)) if pref_model else set()
            maint_mgr = getattr(app.state, "maintenance_manager", None)
            excluded = (
                maint_mgr.active_maintenance_nodes(tenant_id=tenant_id)
                if maint_mgr is not None
                else set()
            )
            nodes = []
            for raw in body.get("nodes") or []:
                cached = set(raw.get("cached_models") or [])
                if pref_model and raw["name"] in warm_set:
                    cached.add(str(pref_model))
                nodes.append(
                    TopologyNode(
                        name=str(raw["name"]),
                        arch=str(raw.get("arch", "amd64")),
                        gpu_sku=str(raw.get("gpu_sku", "NVIDIA-H100-80GB")),
                        free_gpus=int(raw.get("free_gpus", 0)),
                        nvlink_domain=str(raw.get("nvlink_domain", "")),
                        ib_fabric=str(raw.get("ib_fabric", "")),
                        rack=str(raw.get("rack", "")),
                        cached_models=tuple(sorted(cached)),
                    )
                )
            plan = plan_gang_placement(
                nodes,
                needed_gpus=int(body["needed_gpus"]),
                gpus_per_node=int(body.get("gpus_per_node", 1)),
                required_arch=body.get("required_arch"),
                required_sku=body.get("required_sku"),
                preferred_model_cache=str(pref_model) if pref_model else None,
                excluded_nodes=excluded,
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(plan)

    return mgr
