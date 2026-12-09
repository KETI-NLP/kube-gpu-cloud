"""v3.2.0 AI Governance (Dataset Audit & Model-Data Lineage), GPU CronJobs, Capacity Buy-vs-Burst ROI, Signed Tenant DR & Public /status."""

from __future__ import annotations

import hashlib
import hmac
import html
import json
import os
import re
import threading
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import HTMLResponse, JSONResponse

from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_LINEAGE_NODES = "v3_2_lineage_nodes"
_NS_LINEAGE_EDGES = "v3_2_lineage_edges"
_NS_CRONJOBS = "v3_2_gpu_cronjobs"

_PII_PATTERNS: dict[str, re.Pattern[str]] = {
    "email": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    "kr_rrn": re.compile(r"\b\d{6}-[1-4]\d{6}\b"),
    "phone": re.compile(r"\b01[016789]-?\d{3,4}-?\d{4}\b"),
    "api_token": re.compile(
        r"\b(?:sk-[A-Za-z0-9]{16,}|gp_sk_[A-Za-z0-9]{16,}|hf_[A-Za-z0-9]{16,})\b"
    ),
}

_HARDWARE_CATALOG: dict[str, dict[str, float]] = {
    "NVIDIA-H200-141GB": {"capex_usd": 42000.0, "power_w": 700.0, "cloud_hourly_usd": 4.20},
    "NVIDIA-H100-80GB": {"capex_usd": 31000.0, "power_w": 700.0, "cloud_hourly_usd": 3.10},
    "NVIDIA-A100-80GB": {"capex_usd": 16000.0, "power_w": 400.0, "cloud_hourly_usd": 1.85},
    "NVIDIA-L40S-48GB": {"capex_usd": 9500.0, "power_w": 350.0, "cloud_hourly_usd": 1.15},
}


def _trigrams(text: str) -> set[str]:
    norm = re.sub(r"\s+", " ", text.lower()).strip()
    if len(norm) < 3:
        return {norm} if norm else set()
    return {norm[i : i + 3] for i in range(len(norm) - 2)}


def audit_dataset_records(
    *,
    dataset_name: str,
    records: list[str],
    near_dup_threshold: float = 0.85,
    max_pii_allowed: int = 0,
    max_dup_ratio: float = 0.15,
) -> dict[str, Any]:
    """Pre-training dataset quality, exact/near-duplicate & PII compliance auditor."""
    total = len(records)
    if total == 0:
        raise ValueError("records must be a non-empty list of strings")

    seen_exact: set[str] = set()
    exact_dups = 0
    near_dups = 0
    short_or_empty = 0
    pii_counts: dict[str, int] = {k: 0 for k in _PII_PATTERNS}
    shingles_list: list[set[str]] = []

    for rec in records:
        txt = str(rec)
        if len(txt.strip()) < 12:
            short_or_empty += 1
        h = hashlib.sha256(txt.strip().encode("utf-8")).hexdigest()
        if h in seen_exact:
            exact_dups += 1
        else:
            seen_exact.add(h)
            tri = _trigrams(txt)
            is_near = False
            for prev in shingles_list[-100:]:
                union = len(tri | prev)
                if union > 0 and (len(tri & prev) / union) >= near_dup_threshold:
                    is_near = True
                    break
            if is_near:
                near_dups += 1
            shingles_list.append(tri)

        for pii_name, pat in _PII_PATTERNS.items():
            pii_counts[pii_name] += len(pat.findall(txt))

    total_pii = sum(pii_counts.values())
    dup_ratio = round((exact_dups + near_dups) / total, 4)
    penalty = min(100.0, dup_ratio * 120.0 + total_pii * 15.0 + (short_or_empty / total) * 40.0)
    quality_score = round(max(0.0, 100.0 - penalty), 1)
    gate_passed = total_pii <= max_pii_allowed and dup_ratio <= max_dup_ratio

    return {
        "audit_id": f"aud_{uuid4().hex[:12]}",
        "dataset_name": dataset_name.strip() or "unnamed-dataset",
        "total_records": total,
        "exact_duplicates": exact_dups,
        "near_duplicates": near_dups,
        "duplicate_ratio": dup_ratio,
        "short_or_empty_records": short_or_empty,
        "pii_findings": pii_counts,
        "total_pii_hits": total_pii,
        "quality_score": quality_score,
        "gate_passed": gate_passed,
        "audited_at": datetime.now(UTC).isoformat(),
    }


def plan_capacity_roi(
    *,
    gpu_sku: str = "NVIDIA-H100-80GB",
    gpu_count: int = 8,
    expected_utilization_pct: float = 75.0,
    electricity_usd_per_kwh: float = 0.12,
    pue: float = 1.35,
    depreciation_months: int = 36,
    spot_discount_pct: float = 35.0,
) -> dict[str, Any]:
    """Compare On-Premises Hardware Purchase vs Cloud On-Demand / Spot Bursting with Break-Even ROI."""
    if gpu_count < 1 or gpu_count > 10000:
        raise ValueError("gpu_count must be between 1 and 10000")
    if not (1.0 <= expected_utilization_pct <= 100.0):
        raise ValueError("expected_utilization_pct must be between 1 and 100")

    spec = _HARDWARE_CATALOG.get(gpu_sku, _HARDWARE_CATALOG["NVIDIA-H100-80GB"])
    total_capex = spec["capex_usd"] * gpu_count
    monthly_hours = 730.0
    active_hours_per_month = monthly_hours * (expected_utilization_pct / 100.0)

    monthly_power_kwh = (
        (spec["power_w"] * gpu_count / 1000.0)
        * monthly_hours
        * pue
        * (0.35 + 0.65 * (expected_utilization_pct / 100.0))
    )
    monthly_power_usd = monthly_power_kwh * electricity_usd_per_kwh
    monthly_ops_usd = total_capex * 0.008  # maintenance + networking overhead
    monthly_onprem_opex = monthly_power_usd + monthly_ops_usd
    monthly_onprem_tco = (total_capex / max(1, depreciation_months)) + monthly_onprem_opex

    monthly_cloud_ondemand = active_hours_per_month * gpu_count * spec["cloud_hourly_usd"]
    monthly_cloud_spot = monthly_cloud_ondemand * (
        1.0 - max(0.0, min(80.0, spot_discount_pct)) / 100.0
    )

    monthly_savings_vs_ondemand = monthly_cloud_ondemand - monthly_onprem_opex
    break_even_months = (
        round(total_capex / monthly_savings_vs_ondemand, 1)
        if monthly_savings_vs_ondemand > 0
        else None
    )

    if break_even_months is not None and break_even_months <= 24.0:
        recommendation = "BuyOnPrem"
    elif break_even_months is not None and break_even_months <= float(depreciation_months):
        recommendation = "HybridBuyPlusBurst"
    else:
        recommendation = "CloudBurstOnly"

    savings_3yr_usd = round((monthly_cloud_ondemand - monthly_onprem_tco) * depreciation_months, 2)
    return {
        "gpu_sku": gpu_sku,
        "gpu_count": gpu_count,
        "expected_utilization_pct": expected_utilization_pct,
        "total_capex_usd": round(total_capex, 2),
        "monthly_onprem_opex_usd": round(monthly_onprem_opex, 2),
        "monthly_onprem_tco_usd": round(monthly_onprem_tco, 2),
        "monthly_cloud_ondemand_usd": round(monthly_cloud_ondemand, 2),
        "monthly_cloud_spot_usd": round(monthly_cloud_spot, 2),
        "break_even_months_vs_ondemand": break_even_months,
        "projected_3yr_savings_usd": savings_3yr_usd,
        "recommendation": recommendation,
    }


class LineageGraphManager:
    """End-to-End AI Governance Lineage DAG (Dataset -> Audit -> Run -> Checkpoint -> Canary)."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def add_node(
        self,
        *,
        tenant_id: str,
        node_id: str,
        kind: str,
        name: str,
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        nid = node_id.strip()
        if not nid:
            raise ValueError("node_id is required")
        rec = {
            "id": nid,
            "tenant_id": tenant_id,
            "kind": kind.strip() or "artifact",
            "name": name.strip() or nid,
            "metadata": dict(metadata or {}),
            "recorded_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_LINEAGE_NODES, f"{tenant_id}:{nid}", rec, tenant_id=tenant_id)
        return rec

    def add_edge(
        self,
        *,
        tenant_id: str,
        source_id: str,
        target_id: str,
        relation: str = "derived_from",
    ) -> dict[str, Any]:
        src, dst = source_id.strip(), target_id.strip()
        if not src or not dst or src == dst:
            raise ValueError("distinct source_id and target_id are required")
        edge_id = f"{tenant_id}:{src}->{dst}:{relation}"
        rec = {
            "id": edge_id,
            "tenant_id": tenant_id,
            "source_id": src,
            "target_id": dst,
            "relation": relation.strip() or "derived_from",
            "recorded_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_LINEAGE_EDGES, edge_id, rec, tenant_id=tenant_id)
        return rec

    def trace_lineage(self, *, tenant_id: str, node_id: str) -> dict[str, Any]:
        nodes_map = {
            str(n["id"]): n for n in self._store.list(_NS_LINEAGE_NODES, tenant_id=tenant_id)
        }
        edges = self._store.list(_NS_LINEAGE_EDGES, tenant_id=tenant_id)

        # Upstream BFS (ancestors that produced node_id)
        upstream: list[str] = []
        visited_up: set[str] = {node_id}
        queue_up = [node_id]
        while queue_up:
            cur = queue_up.pop(0)
            for e in edges:
                if e.get("target_id") == cur:
                    src = str(e["source_id"])
                    if src not in visited_up:
                        visited_up.add(src)
                        upstream.append(src)
                        queue_up.append(src)

        # Downstream BFS (descendants impacted by node_id)
        downstream: list[str] = []
        visited_dn: set[str] = {node_id}
        queue_dn = [node_id]
        while queue_dn:
            cur = queue_dn.pop(0)
            for e in edges:
                if e.get("source_id") == cur:
                    dst = str(e["target_id"])
                    if dst not in visited_dn:
                        visited_dn.add(dst)
                        downstream.append(dst)
                        queue_dn.append(dst)

        return {
            "node_id": node_id,
            "node": nodes_map.get(node_id),
            "upstream_provenance": [nodes_map.get(nid, {"id": nid}) for nid in upstream],
            "downstream_impact": [nodes_map.get(nid, {"id": nid}) for nid in downstream],
            "edge_count": len(edges),
        }


class GpuCronJobManager:
    """Scheduled recurring GPU jobs with off-peak green-window awareness."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def create_cronjob(
        self,
        *,
        tenant_id: str,
        owner: str,
        name: str,
        schedule: str,
        command: list[str],
        gpus: int = 1,
        gpu_sku: str = "NVIDIA-H100-80GB",
        prefer_off_peak_green_window: bool = True,
    ) -> dict[str, Any]:
        parts = schedule.strip().split()
        if len(parts) != 5:
            raise ValueError("schedule must be a 5-field cron expression (e.g. '0 2 * * *')")
        if not name.strip() or not command:
            raise ValueError("name and non-empty command are required")
        cj_id = f"cron_{uuid4().hex[:12]}"
        rec: dict[str, Any] = {
            "id": cj_id,
            "tenant_id": tenant_id,
            "owner": owner,
            "name": name.strip(),
            "schedule": schedule.strip(),
            "command": [str(c) for c in command],
            "gpus": int(gpus),
            "gpu_sku": gpu_sku,
            "prefer_off_peak_green_window": bool(prefer_off_peak_green_window),
            "enabled": True,
            "trigger_count": 0,
            "last_triggered_at": None,
            "created_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_CRONJOBS, cj_id, rec, tenant_id=tenant_id)
        return rec

    def list_cronjobs(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_CRONJOBS, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows

    def trigger_cronjob(self, *, tenant_id: str, cronjob_id: str) -> dict[str, Any]:
        with self._lock:
            rec = self._store.get(_NS_CRONJOBS, cronjob_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                raise KeyError(f"CronJob '{cronjob_id}' not found")
            now = datetime.now(UTC).isoformat()
            rec["trigger_count"] = int(rec.get("trigger_count", 0)) + 1
            rec["last_triggered_at"] = now
            self._store.put(_NS_CRONJOBS, cronjob_id, rec, tenant_id=tenant_id)
            return {
                "cronjob_id": cronjob_id,
                "execution_id": f"cexec_{uuid4().hex[:10]}",
                "trigger_count": rec["trigger_count"],
                "triggered_at": now,
                "status": "Dispatched",
            }

    def delete_cronjob(self, *, tenant_id: str, cronjob_id: str) -> bool:
        with self._lock:
            rec = self._store.get(_NS_CRONJOBS, cronjob_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                return False
            self._store.delete(_NS_CRONJOBS, cronjob_id)
            return True


class TenantDrManager:
    """Signed SHA-256 + HMAC-SHA256 Tenant DR Snapshot Export & Cluster Migration Restore."""

    _EXPORT_NAMESPACES = (
        "v3_1_shared_volumes",
        "v3_2_prompt_registry",
        "v3_2_tool_guardrail_policy",
        "v3_2_lineage_nodes",
        "v3_2_lineage_edges",
        "v3_2_gpu_cronjobs",
        "v2_3_sched_policy",
        "v2_4_iam_policies",
        "v2_4_iam_bindings",
    )

    def __init__(
        self,
        *,
        state_store: PlatformStateStore | None = None,
        signing_secret: str | None = None,
    ) -> None:
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )
        raw_sec = (
            signing_secret
            or os.environ.get("GPU_PLATFORM_DR_SIGNING_SECRET")
            or "kube-gpu-cloud-dr-signing-secret"
        )
        self._key = hashlib.sha256(raw_sec.encode("utf-8")).digest()

    def _sign(self, payload: dict[str, Any]) -> tuple[str, str]:
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        digest = hashlib.sha256(canonical).hexdigest()
        sig = hmac.new(self._key, canonical, hashlib.sha256).hexdigest()
        return digest, sig

    def export_bundle(self, *, tenant_id: str) -> dict[str, Any]:
        records: list[dict[str, Any]] = []
        for ns in self._EXPORT_NAMESPACES:
            for item in self._store.list(ns, tenant_id=tenant_id):
                rec_key = str(item.get("id") or item.get("name") or tenant_id)
                if ns in {"v3_2_prompt_registry", "v3_2_lineage_nodes"} and not rec_key.startswith(
                    f"{tenant_id}:"
                ):
                    rec_key = f"{tenant_id}:{rec_key}"
                records.append({"namespace": ns, "key": rec_key, "payload": item})

        body = {
            "contract": "kube-gpu-cloud-tenant-dr/v1",
            "tenant_id": tenant_id,
            "exported_at": datetime.now(UTC).isoformat(),
            "record_count": len(records),
            "records": records,
        }
        digest, sig = self._sign(body)
        return {"bundle": body, "bundle_sha256": digest, "signature_hmac_sha256": sig}

    def import_bundle(
        self,
        *,
        tenant_id: str,
        bundle: dict[str, Any],
        bundle_sha256: str,
        signature_hmac_sha256: str,
    ) -> dict[str, Any]:
        expected_sha, expected_sig = self._sign(bundle)
        if not (
            hmac.compare_digest(expected_sha, str(bundle_sha256))
            and hmac.compare_digest(expected_sig, str(signature_hmac_sha256))
        ):
            raise ValueError("TamperedDrBundle: SHA-256 or HMAC-SHA256 verification failed")

        restored = 0
        for entry in list(bundle.get("records") or []):
            ns = str(entry.get("namespace", ""))
            if ns not in self._EXPORT_NAMESPACES:
                continue
            key = str(entry.get("key", ""))
            payload = dict(entry.get("payload") or {})
            payload["tenant_id"] = tenant_id
            self._store.put(ns, key, payload, tenant_id=tenant_id)
            restored += 1
        return {
            "restored": True,
            "tenant_id": tenant_id,
            "records_restored": restored,
            "verified_sha256": expected_sha,
            "restored_at": datetime.now(UTC).isoformat(),
        }


def register_governance_and_capacity_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    state_store: PlatformStateStore | None = None,
    signing_secret: str | None = None,
    metrics_registry=None,
    platform_version: str = "3.2.0",
) -> tuple[LineageGraphManager, GpuCronJobManager, TenantDrManager]:
    lineage_mgr = LineageGraphManager(state_store=state_store)
    cron_mgr = GpuCronJobManager(state_store=state_store)
    dr_mgr = TenantDrManager(state_store=state_store, signing_secret=signing_secret)
    app.state.lineage_manager = lineage_mgr
    app.state.gpu_cronjob_manager = cron_mgr
    app.state.tenant_dr_manager = dr_mgr

    @app.post("/api/v1/datasets/audit", include_in_schema=False)
    async def audit_dataset_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        try:
            body = await request.json()
            return audit_dataset_records(
                dataset_name=str(body.get("dataset_name", "")),
                records=list(body.get("records") or []),
                near_dup_threshold=float(body.get("near_dup_threshold", 0.85)),
                max_pii_allowed=int(body.get("max_pii_allowed", 0)),
                max_dup_ratio=float(body.get("max_dup_ratio", 0.15)),
            )
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.post("/api/v1/lineage/nodes", include_in_schema=False)
    async def add_lineage_node_route(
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
            rec = lineage_mgr.add_node(
                tenant_id=tid,
                node_id=str(body.get("id", "")),
                kind=str(body.get("kind", "artifact")),
                name=str(body.get("name", "")),
                metadata=body.get("metadata"),
            )
            return JSONResponse(rec, status_code=201)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.post("/api/v1/lineage/edges", include_in_schema=False)
    async def add_lineage_edge_route(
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
            rec = lineage_mgr.add_edge(
                tenant_id=tid,
                source_id=str(body.get("source_id", "")),
                target_id=str(body.get("target_id", "")),
                relation=str(body.get("relation", "derived_from")),
            )
            return JSONResponse(rec, status_code=201)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/lineage/trace/{node_id}", include_in_schema=False)
    def trace_lineage_route(node_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )
        return lineage_mgr.trace_lineage(tenant_id=tid, node_id=node_id)

    @app.post("/api/v1/cronjobs", include_in_schema=False)
    async def create_cronjob_route(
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
            rec = cron_mgr.create_cronjob(
                tenant_id=tid,
                owner=owner,
                name=str(body.get("name", "")),
                schedule=str(body.get("schedule", "")),
                command=list(body.get("command") or []),
                gpus=int(body.get("gpus", 1)),
                gpu_sku=str(body.get("gpu_sku", "NVIDIA-H100-80GB")),
                prefer_off_peak_green_window=bool(body.get("prefer_off_peak_green_window", True)),
            )
            return JSONResponse(rec, status_code=201)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/cronjobs", include_in_schema=False)
    def list_cronjobs_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )
        return {"items": cron_mgr.list_cronjobs(tid)}

    @app.post("/api/v1/cronjobs/{cronjob_id}/trigger", include_in_schema=False)
    def trigger_cronjob_route(cronjob_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        try:
            res = cron_mgr.trigger_cronjob(tenant_id=tid, cronjob_id=cronjob_id)
            if metrics_registry is not None and hasattr(metrics_registry, "inc_cronjob_triggers"):
                metrics_registry.inc_cronjob_triggers()
            return res
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )

    @app.delete("/api/v1/cronjobs/{cronjob_id}", include_in_schema=False)
    def delete_cronjob_route(cronjob_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="workloads:submit",
        )
        if not cron_mgr.delete_cronjob(tenant_id=tid, cronjob_id=cronjob_id):
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "CronJob not found"}}, status_code=404
            )
        return {"deleted": True, "id": cronjob_id}

    @app.post("/api/v1/capacity/roi-plan", include_in_schema=False)
    async def capacity_roi_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="billing:read",
        )
        try:
            body = await request.json()
            return plan_capacity_roi(
                gpu_sku=str(body.get("gpu_sku", "NVIDIA-H100-80GB")),
                gpu_count=int(body.get("gpu_count", 8)),
                expected_utilization_pct=float(body.get("expected_utilization_pct", 75.0)),
                electricity_usd_per_kwh=float(body.get("electricity_usd_per_kwh", 0.12)),
                pue=float(body.get("pue", 1.35)),
                depreciation_months=int(body.get("depreciation_months", 36)),
                spot_discount_pct=float(body.get("spot_discount_pct", 35.0)),
            )
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.post("/api/v1/dr/export", include_in_schema=False)
    def dr_export_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        return dr_mgr.export_bundle(tenant_id=tid)

    @app.post("/api/v1/dr/import", include_in_schema=False)
    async def dr_import_route(request: Request, authorization: str | None = Header(default=None)):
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
            return dr_mgr.import_bundle(
                tenant_id=tid,
                bundle=dict(body.get("bundle") or {}),
                bundle_sha256=str(body.get("bundle_sha256", "")),
                signature_hmac_sha256=str(body.get("signature_hmac_sha256", "")),
            )
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "TamperedDrBundle", "message": str(exc)}}, status_code=400
            )

    @app.get("/status", include_in_schema=False)
    def public_status_page(request: Request):
        """Zero-auth public cluster status page (HTML or JSON via Accept header)."""
        slo = (
            metrics_registry.slo_snapshot()
            if metrics_registry is not None and hasattr(metrics_registry, "slo_snapshot")
            else {"total_requests": 0, "errors_5xx": 0, "p95_bucket_le": 0.0}
        )
        total_req = max(1, int(slo.get("total_requests", 0)))
        err_5xx = int(slo.get("errors_5xx", 0))
        availability = round((1.0 - (err_5xx / total_req)) * 100.0, 3)
        healthy = availability >= 99.5
        payload = {
            "service": "Kube GPU Cloud",
            "version": platform_version,
            "status": "Operational" if healthy else "Degraded",
            "availability_pct": availability,
            "p95_latency_le_s": slo.get("p95_bucket_le", 0.0),
            "checked_at": datetime.now(UTC).isoformat(),
        }
        if "application/json" in str(request.headers.get("accept", "")):
            return JSONResponse(payload, headers={"Cache-Control": "no-store"})
        badge = "#10b981" if healthy else "#ef4444"
        page = (
            "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
            f"<title>Kube GPU Cloud Status ({html.escape(platform_version)})</title>"
            "<style>body{font-family:system-ui,sans-serif;background:#0b1020;color:#e6edf7;max-width:720px;margin:40px auto;padding:0 16px}"
            f".pill{{display:inline-block;padding:6px 14px;border-radius:999px;background:{badge};color:#052e16;font-weight:700}}"
            ".card{background:#111a30;border:1px solid #22304c;border-radius:12px;padding:18px;margin-top:16px}</style></head><body>"
            f"<h1>Kube GPU Cloud Status</h1><span class='pill'>{payload['status']}</span>"
            f"<div class='card'><p><b>Version:</b> {html.escape(platform_version)}</p>"
            f"<p><b>API Availability:</b> {availability}%</p>"
            f"<p><b>P95 Latency Bucket:</b> &le; {payload['p95_latency_le_s']}s</p>"
            f"<p><b>Checked At:</b> {payload['checked_at']}</p></div></body></html>"
        )
        return HTMLResponse(
            page,
            headers={
                "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'",
                "Cache-Control": "no-store",
            },
        )

    return lineage_mgr, cron_mgr, dr_mgr
