"""GPU Fragmentation & Defrag Planner, Time-Bounded Team Quota Lending, and Node Burn-In / Straggler Validator."""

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

_NS_LOANS = "v2_3_quota_loans"
_NS_BURNIN = "v2_3_node_burnin"

SKU_BURNIN_BASELINES: dict[str, dict[str, float]] = {
    "NVIDIA-H100-80GB": {
        "min_fp16_tflops": 750.0,
        "min_nccl_busbw_gbps": 280.0,
        "min_hbm_bw_gbps": 2400.0,
        "max_temp_c": 83.0,
    },
    "NVIDIA-H200-141GB": {
        "min_fp16_tflops": 800.0,
        "min_nccl_busbw_gbps": 300.0,
        "min_hbm_bw_gbps": 3600.0,
        "max_temp_c": 83.0,
    },
    "NVIDIA-A100-80GB": {
        "min_fp16_tflops": 240.0,
        "min_nccl_busbw_gbps": 180.0,
        "min_hbm_bw_gbps": 1500.0,
        "max_temp_c": 84.0,
    },
    "NVIDIA-L4-24GB": {
        "min_fp16_tflops": 90.0,
        "min_nccl_busbw_gbps": 20.0,
        "min_hbm_bw_gbps": 240.0,
        "max_temp_c": 82.0,
    },
}


def compute_defrag_plan(
    nodes: list[dict[str, Any]],
    *,
    target_gang_gpus: int = 4,
) -> dict[str, Any]:
    """Quantify GPU fragmentation and compute minimal checkpoint-safe migrations to carve a contiguous Gang block."""
    if target_gang_gpus < 1 or not nodes:
        raise ValueError("target_gang_gpus >= 1 and non-empty nodes list are required")

    sim: list[dict[str, Any]] = []
    for n in nodes:
        tot = int(n["total_gpus"])
        jobs: list[dict[str, Any]] = [
            {
                "job_id": str(j["job_id"]),
                "gpus": int(j["gpus"]),
                "checkpoint_ready": bool(j.get("checkpoint_ready", True)),
            }
            for j in (n.get("running_jobs") or [])
        ]
        used = sum(j["gpus"] for j in jobs)
        free = max(0, tot - used)
        sim.append({"node": str(n["node"]), "total_gpus": tot, "free_gpus": free, "jobs": jobs})

    total_free = sum(n["free_gpus"] for n in sim)
    blocks_before = sum(n["free_gpus"] // target_gang_gpus for n in sim)
    max_possible_blocks = total_free // target_gang_gpus
    frag_score = (
        0.0 if max_possible_blocks == 0 else round(1.0 - (blocks_before / max_possible_blocks), 3)
    )

    migrations: list[dict[str, Any]] = []
    if blocks_before == 0 and max_possible_blocks > 0:
        # Pick the candidate node needing the fewest GPUs evicted to expose `target_gang_gpus`
        candidates = [
            n
            for n in sim
            if n["total_gpus"] >= target_gang_gpus
            and n["free_gpus"] + sum(j["gpus"] for j in n["jobs"] if j["checkpoint_ready"])
            >= target_gang_gpus
        ]
        candidates.sort(key=lambda n: (target_gang_gpus - n["free_gpus"], n["node"]))
        if candidates:
            target_node = candidates[0]
            needed_evict = target_gang_gpus - target_node["free_gpus"]
            movable = sorted(
                [j for j in target_node["jobs"] if j["checkpoint_ready"]],
                key=lambda j: j["gpus"],
            )
            others = [n for n in sim if n["node"] != target_node["node"]]
            for job in movable:
                if needed_evict <= 0:
                    break
                dests = [o for o in others if o["free_gpus"] >= job["gpus"]]
                if not dests:
                    continue
                # Bin-pack destination (fewest free GPUs that still fit)
                dest = min(dests, key=lambda o: (o["free_gpus"], o["node"]))
                target_node["jobs"].remove(job)
                target_node["free_gpus"] += job["gpus"]
                dest["jobs"].append(job)
                dest["free_gpus"] -= job["gpus"]
                needed_evict -= job["gpus"]
                migrations.append(
                    {
                        "job_id": job["job_id"],
                        "gpus": job["gpus"],
                        "from_node": target_node["node"],
                        "to_node": dest["node"],
                        "method": "checkpoint_and_relaunch",
                    }
                )

    blocks_after = sum(n["free_gpus"] // target_gang_gpus for n in sim)
    return {
        "target_gang_gpus": target_gang_gpus,
        "total_free_gpus": total_free,
        "contiguous_blocks_before": blocks_before,
        "contiguous_blocks_after": blocks_after,
        "fragmentation_score": frag_score,
        "defrag_recommended": blocks_after > blocks_before,
        "migrations": migrations,
        "nodes_after": [
            {"node": n["node"], "total_gpus": n["total_gpus"], "free_gpus": n["free_gpus"]}
            for n in sim
        ],
    }


def _parse_iso(ts: str) -> datetime:
    dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


class ClusterOptimizerManager:
    """Durable manager for Team Quota Lending Contracts and Node Burn-In / Straggler Validation."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    # --- Time-Bounded Team Quota Lending ---
    def create_loan(
        self,
        *,
        tenant_id: str,
        from_team: str,
        to_team: str,
        gpu_count: int,
        start_at: str,
        end_at: str,
        lender_base_quota: int | None = None,
        reason: str = "",
    ) -> dict[str, Any]:
        if not from_team.strip() or not to_team.strip() or from_team.strip() == to_team.strip():
            raise ValueError("Distinct from_team and to_team are required")
        if gpu_count < 1:
            raise ValueError("gpu_count must be >= 1")
        s_dt = _parse_iso(start_at)
        e_dt = _parse_iso(end_at)
        if e_dt <= s_dt:
            raise ValueError("end_at must be after start_at")

        # Validate lender does not over-commit base quota during overlapping window
        if lender_base_quota is not None:
            existing = self.list_loans(tenant_id, active_only=False)
            overlapping = 0
            for loan in existing:
                if loan["state"] != "Active" or loan["from_team"] != from_team.strip():
                    continue
                ls = _parse_iso(loan["start_at"])
                le = _parse_iso(loan["end_at"])
                if ls < e_dt and s_dt < le:
                    overlapping += int(loan["gpu_count"])
            if overlapping + gpu_count > int(lender_base_quota):
                raise ValueError(
                    f"Over-lending rejected: team '{from_team}' already lent {overlapping} GPU(s) "
                    f"out of base quota {lender_base_quota}"
                )

        loan_id = f"loan_{uuid4().hex[:16]}"
        doc: dict[str, Any] = {
            "id": loan_id,
            "tenant_id": tenant_id,
            "from_team": from_team.strip(),
            "to_team": to_team.strip(),
            "gpu_count": int(gpu_count),
            "start_at": s_dt.isoformat(),
            "end_at": e_dt.isoformat(),
            "reason": reason.strip(),
            "state": "Active",
            "created_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_LOANS, loan_id, doc, tenant_id=tenant_id)
        return doc

    def list_loans(
        self, tenant_id: str, *, active_only: bool = False, at_iso: str | None = None
    ) -> list[dict[str, Any]]:
        now = _parse_iso(at_iso) if at_iso else datetime.now(UTC)
        rows = self._store.list(_NS_LOANS, tenant_id=tenant_id)
        out: list[dict[str, Any]] = []
        for r in rows:
            if active_only:
                if r.get("state") != "Active":
                    continue
                if not (_parse_iso(r["start_at"]) <= now < _parse_iso(r["end_at"])):
                    continue
            out.append(r)
        out.sort(key=lambda r: str(r.get("start_at", "")))
        return out

    def revoke_loan(self, loan_id: str, *, tenant_id: str) -> dict[str, Any] | None:
        with self._lock:
            doc = self._store.get(_NS_LOANS, loan_id)
            if doc is None or str(doc.get("tenant_id")) != tenant_id:
                return None
            doc["state"] = "Revoked"
            self._store.put(_NS_LOANS, loan_id, doc, tenant_id=tenant_id)
            return doc

    def effective_quotas(
        self,
        tenant_id: str,
        *,
        base_quotas: dict[str, int],
        at_iso: str | None = None,
    ) -> dict[str, Any]:
        active_loans = self.list_loans(tenant_id, active_only=True, at_iso=at_iso)
        eff: dict[str, int] = {k: int(v) for k, v in base_quotas.items()}
        for loan in active_loans:
            ft, tt, g = str(loan["from_team"]), str(loan["to_team"]), int(loan["gpu_count"])
            eff[ft] = max(0, eff.get(ft, 0) - g)
            eff[tt] = eff.get(tt, 0) + g
        return {
            "evaluated_at": at_iso or datetime.now(UTC).isoformat(),
            "active_loans_count": len(active_loans),
            "effective_quotas": eff,
        }

    # --- Node Burn-In & Straggler Detection Validator ---
    def evaluate_burn_in(
        self,
        *,
        tenant_id: str,
        node: str,
        gpu_sku: str,
        fp16_tflops: float,
        nccl_busbw_gbps: float,
        hbm_bw_gbps: float,
        max_temp_c: float,
        uncorrected_ecc_errors: int = 0,
        peer_fp16_tflops: list[float] | None = None,
        peer_nccl_gbps: list[float] | None = None,
    ) -> dict[str, Any]:
        if not node.strip():
            raise ValueError("node hostname is required")
        base = SKU_BURNIN_BASELINES.get(gpu_sku, SKU_BURNIN_BASELINES["NVIDIA-H100-80GB"])
        failures: list[str] = []
        if uncorrected_ecc_errors > 0:
            failures.append(f"uncorrected_ecc_errors={uncorrected_ecc_errors} (> 0)")
        if fp16_tflops < base["min_fp16_tflops"]:
            failures.append(
                f"fp16_tflops={fp16_tflops:.1f} < baseline {base['min_fp16_tflops']:.1f}"
            )
        if nccl_busbw_gbps < base["min_nccl_busbw_gbps"]:
            failures.append(
                f"nccl_busbw_gbps={nccl_busbw_gbps:.1f} < baseline {base['min_nccl_busbw_gbps']:.1f}"
            )
        if hbm_bw_gbps < base["min_hbm_bw_gbps"]:
            failures.append(
                f"hbm_bw_gbps={hbm_bw_gbps:.1f} < baseline {base['min_hbm_bw_gbps']:.1f}"
            )
        if max_temp_c > base["max_temp_c"]:
            failures.append(f"max_temp_c={max_temp_c:.1f} > ceiling {base['max_temp_c']:.1f}")

        # Peer-median straggler detection (> 15% slower than peer median)
        straggler = False
        if peer_fp16_tflops:
            med_tflops = statistics.median(peer_fp16_tflops)
            if med_tflops > 0 and fp16_tflops < med_tflops * 0.85:
                straggler = True
                failures.append(
                    f"StragglerDetected: fp16_tflops={fp16_tflops:.1f} is >15% below peer median {med_tflops:.1f}"
                )
        if peer_nccl_gbps:
            med_nccl = statistics.median(peer_nccl_gbps)
            if med_nccl > 0 and nccl_busbw_gbps < med_nccl * 0.85:
                straggler = True
                failures.append(
                    f"StragglerDetected: nccl_busbw_gbps={nccl_busbw_gbps:.1f} is >15% below peer median {med_nccl:.1f}"
                )

        admitted = len(failures) == 0
        rec: dict[str, Any] = {
            "id": f"{tenant_id}::{node.strip()}",
            "tenant_id": tenant_id,
            "node": node.strip(),
            "gpu_sku": gpu_sku,
            "admitted_to_pool": admitted,
            "straggler_detected": straggler,
            "failures": failures,
            "recommended_action": (
                "Admit node to active GPU scheduling pool"
                if admitted
                else "Keep node cordoned/tainted (NoSchedule) and run NVIDIA DCGM level-3 diagnostics"
            ),
            "measurements": {
                "fp16_tflops": fp16_tflops,
                "nccl_busbw_gbps": nccl_busbw_gbps,
                "hbm_bw_gbps": hbm_bw_gbps,
                "max_temp_c": max_temp_c,
                "uncorrected_ecc_errors": uncorrected_ecc_errors,
            },
            "evaluated_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_BURNIN, rec["id"], rec, tenant_id=tenant_id)
        return rec

    def list_burn_in(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_BURNIN, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("node", "")))
        return rows


def register_cluster_optimizer_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    manager: ClusterOptimizerManager | None = None,
    state_store: PlatformStateStore | None = None,
) -> ClusterOptimizerManager:
    mgr = manager if manager is not None else ClusterOptimizerManager(state_store=state_store)
    app.state.cluster_optimizer = mgr

    @app.post("/api/v1/optimizer/defrag-plan", include_in_schema=False)
    async def defrag_plan_route(request: Request, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        try:
            body = await request.json()
            nodes = list(body.get("nodes") or [])
            if not nodes:
                cm = getattr(app.state, "cluster_monitor_manager", None)
                reg = getattr(app.state, "cluster_registry", None)
                cids = (
                    [str(body["cluster_id"])]
                    if body.get("cluster_id")
                    else (
                        [str(c["id"]) for c in reg.list_clusters(tid)]
                        if (reg is not None and hasattr(reg, "list_clusters"))
                        else []
                    )
                )
                if not cids and cm is not None and hasattr(cm, "list_ingested_cluster_ids"):
                    cids = list(cm.list_ingested_cluster_ids(tid))
                if not cids:
                    cids = ["in-cluster-local"]
                if cm is not None:
                    for cid_item in cids:
                        for n in list(
                            cm.get_raw_state(tid, cluster_id=cid_item).get("nodes") or []
                        ):
                            glist = list(n.get("gpus") or [])
                            if not glist:
                                continue
                            used = sum(1 for g in glist if bool(g.get("allocated", False)))
                            jobs_on_node = [
                                {
                                    "job_id": str(
                                        g.get("pod_name") or f"gpu-{g.get('gpu_index', 0)}"
                                    ),
                                    "gpus": 1,
                                    "preemptible": True,
                                }
                                for g in glist
                                if bool(g.get("allocated", False))
                            ]
                            nodes.append(
                                {
                                    "node": str(n.get("node", "node")),
                                    "total_gpus": len(glist),
                                    "free_gpus": max(0, len(glist) - used),
                                    "jobs": jobs_on_node,
                                }
                            )
            plan = compute_defrag_plan(
                nodes,
                target_gang_gpus=int(body.get("target_gang_gpus", 4)),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(plan)

    @app.post("/api/v1/quotas/lend", include_in_schema=False)
    async def lend_quota_route(request: Request, authorization: str | None = Header(default=None)):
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
            doc = mgr.create_loan(
                tenant_id=tid,
                from_team=str(body["from_team"]),
                to_team=str(body["to_team"]),
                gpu_count=int(body["gpu_count"]),
                start_at=str(body["start_at"]),
                end_at=str(body["end_at"]),
                lender_base_quota=(
                    int(body["lender_base_quota"])
                    if body.get("lender_base_quota") is not None
                    else None
                ),
                reason=str(body.get("reason", "")),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(doc, status_code=201)

    @app.get("/api/v1/quotas/lend", include_in_schema=False)
    def list_loans_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return JSONResponse({"items": mgr.list_loans(tid)})

    @app.post("/api/v1/quotas/lend/{loan_id}/revoke", include_in_schema=False)
    def revoke_loan_route(loan_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        doc = mgr.revoke_loan(loan_id, tenant_id=tid)
        if doc is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Quota loan not found"}}, status_code=404
            )
        return JSONResponse(doc)

    @app.post("/api/v1/quotas/effective", include_in_schema=False)
    async def effective_quotas_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        try:
            body = await request.json()
            res = mgr.effective_quotas(
                tid,
                base_quotas={
                    str(k): int(v) for k, v in dict(body.get("base_quotas") or {}).items()
                },
                at_iso=body.get("at"),
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    @app.post("/api/v1/nodes/burn-in/evaluate", include_in_schema=False)
    async def evaluate_burn_in_route(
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
            res = mgr.evaluate_burn_in(
                tenant_id=tid,
                node=str(body["node"]),
                gpu_sku=str(body.get("gpu_sku", "NVIDIA-H100-80GB")),
                fp16_tflops=float(body["fp16_tflops"]),
                nccl_busbw_gbps=float(body["nccl_busbw_gbps"]),
                hbm_bw_gbps=float(body["hbm_bw_gbps"]),
                max_temp_c=float(body.get("max_temp_c", 65.0)),
                uncorrected_ecc_errors=int(body.get("uncorrected_ecc_errors", 0)),
                peer_fp16_tflops=[float(x) for x in body["peer_fp16_tflops"]]
                if body.get("peer_fp16_tflops")
                else None,
                peer_nccl_gbps=[float(x) for x in body["peer_nccl_gbps"]]
                if body.get("peer_nccl_gbps")
                else None,
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    @app.get("/api/v1/nodes/burn-in", include_in_schema=False)
    def list_burn_in_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return JSONResponse({"items": mgr.list_burn_in(tid)})

    return mgr
