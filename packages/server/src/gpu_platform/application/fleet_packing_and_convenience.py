"""v3.7.0 Serving Fleet VRAM Bin-Packing, Shareable Snapshots/Fork, Calendar Smart Slot Finder & Cost-Center Invoices/Top-Up:
1) Multi-Model VRAM Bin-Packing (FFD) & Dynamic LoRA Adapter Hot-Swap LRU Pool (`/api/v1/serving-fleet/*`),
2) 1-Click Shareable Experiment/Run Snapshots with TTL Expiration & Fork-and-Run (`/api/v1/shares/*`),
3) Calendar Smart Free-Slot Finder with Off-Peak Savings Ranking (`/api/v1/reservations/calendar/find-slots`),
4) Cost-Center Official Monthly Invoice (Printable HTML + SHA-256) & 4-Eyes Credit Top-Up Requests (`/api/v1/billing/invoices/*`, `/topup-requests`)."""

from __future__ import annotations

import hashlib
import html
import json
import threading
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_LORA_POOL = "v3_7_serving_lora_pool"
_NS_SHARE_SNAPSHOTS = "v3_7_share_snapshots"
_NS_INVOICES = "v3_7_billing_invoices"
_NS_TOPUP_REQUESTS = "v3_7_credit_topup_requests"

_GPU_VRAM_GIB: dict[str, float] = {
    "NVIDIA-B200-180GB": 180.0,
    "NVIDIA-H200-141GB": 141.0,
    "NVIDIA-GB10": 121.7,
    "NVIDIA-H100-80GB": 80.0,
    "NVIDIA-A100-80GB": 80.0,
    "NVIDIA-L40S-48GB": 48.0,
    "NVIDIA-RTX-5090-32GB": 32.0,
    "NVIDIA-RTX-4090-24GB": 24.0,
    "NVIDIA-TITAN-RTX": 24.0,
}

_GPU_RATE_UC_HR: dict[str, int] = {
    "NVIDIA-B200-180GB": 5200,
    "NVIDIA-H200-141GB": 4200,
    "NVIDIA-GB10": 1600,
    "NVIDIA-H100-80GB": 3100,
    "NVIDIA-A100-80GB": 1850,
    "NVIDIA-L40S-48GB": 1150,
    "NVIDIA-RTX-5090-32GB": 950,
    "NVIDIA-RTX-4090-24GB": 650,
    "NVIDIA-TITAN-RTX": 450,
}


def pack_serving_models_vram(
    *,
    models: list[dict[str, Any]],
    gpu_sku: str = "NVIDIA-H100-80GB",
    safety_headroom_pct: float = 10.0,
) -> dict[str, Any]:
    """First-Fit Decreasing (FFD) VRAM bin-packing of heterogeneous serving models onto minimal GPUs."""
    if not models:
        raise ValueError("models list must not be empty")
    total_vram = _GPU_VRAM_GIB.get(gpu_sku, 80.0)
    usable_vram = round(
        total_vram * (1.0 - max(0.0, min(40.0, float(safety_headroom_pct))) / 100.0), 2
    )

    norm_models: list[dict[str, Any]] = []
    for idx, m in enumerate(models):
        vram = round(float(m.get("vram_gib", 0.0)) + float(m.get("kv_cache_gib", 0.0)), 2)
        if vram <= 0 or vram > usable_vram:
            raise ValueError(
                f"Model '{m.get('name', idx)}' requires {vram} GiB > single-GPU usable VRAM {usable_vram} GiB"
            )
        norm_models.append(
            {
                "name": str(m.get("name", f"model-{idx + 1}")),
                "kind": str(m.get("kind", "llm")),
                "total_vram_gib": vram,
            }
        )

    # Sort descending by VRAM for optimal FFD packing
    norm_models.sort(key=lambda x: float(x["total_vram_gib"]), reverse=True)
    bins: list[dict[str, Any]] = []
    for m in norm_models:
        placed = False
        for b in bins:
            if float(b["used_vram_gib"]) + float(m["total_vram_gib"]) <= usable_vram:
                b["models"].append(m)
                b["used_vram_gib"] = round(
                    float(b["used_vram_gib"]) + float(m["total_vram_gib"]), 2
                )
                b["free_vram_gib"] = round(usable_vram - float(b["used_vram_gib"]), 2)
                b["utilization_pct"] = round((float(b["used_vram_gib"]) / usable_vram) * 100.0, 1)
                placed = True
                break
        if not placed:
            used = float(m["total_vram_gib"])
            bins.append(
                {
                    "gpu_slot": len(bins),
                    "gpu_sku": gpu_sku,
                    "usable_vram_gib": usable_vram,
                    "used_vram_gib": used,
                    "free_vram_gib": round(usable_vram - used, 2),
                    "utilization_pct": round((used / usable_vram) * 100.0, 1),
                    "models": [m],
                }
            )

    gpus_before = len(norm_models)
    gpus_after = len(bins)
    savings_pct = round(((gpus_before - gpus_after) / max(1, gpus_before)) * 100.0, 1)
    return {
        "gpu_sku": gpu_sku,
        "usable_vram_per_gpu_gib": usable_vram,
        "models_count": gpus_before,
        "gpus_before_packing": gpus_before,
        "gpus_after_packing": gpus_after,
        "gpu_savings_pct": savings_pct,
        "placements": bins,
    }


class ServingLoraPoolManager:
    """Dynamic LoRA adapter hot-swap LRU cache pool manager."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def sync_pool(
        self,
        *,
        tenant_id: str,
        max_vram_gib: float = 8.0,
        adapters: list[dict[str, Any]],
    ) -> dict[str, Any]:
        budget = max(0.5, float(max_vram_gib))
        # Prioritize highest traffic/hits adapters in hot GPU VRAM; evict cold ones to CPU/disk
        ranked = sorted(adapters, key=lambda a: int(a.get("requests_1h", 0)), reverse=True)
        hot: list[dict[str, Any]] = []
        evicted: list[dict[str, Any]] = []
        used = 0.0
        for a in ranked:
            sz = round(max(0.1, float(a.get("size_gib", 0.5))), 2)
            entry = {
                "adapter_id": str(a.get("adapter_id", "")),
                "base_model": str(a.get("base_model", "llama-3-8b")),
                "size_gib": sz,
                "requests_1h": int(a.get("requests_1h", 0)),
            }
            if used + sz <= budget:
                used = round(used + sz, 2)
                hot.append({**entry, "tier": "gpu_vram_hot"})
            else:
                evicted.append({**entry, "tier": "cpu_cold_evicted"})

        rec = {
            "tenant_id": tenant_id,
            "max_vram_gib": budget,
            "used_vram_gib": used,
            "hot_adapters": hot,
            "evicted_adapters": evicted,
            "updated_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_LORA_POOL, tenant_id, rec, tenant_id=tenant_id)
        return rec

    def get_pool(self, tenant_id: str) -> dict[str, Any]:
        saved = self._store.get(_NS_LORA_POOL, tenant_id)
        return saved or {
            "tenant_id": tenant_id,
            "max_vram_gib": 8.0,
            "used_vram_gib": 0.0,
            "hot_adapters": [],
            "evicted_adapters": [],
        }


class ShareSnapshotManager:
    """1-Click Shareable Experiment/Run Snapshots with TTL & Fork-and-Run."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def create_share(
        self,
        *,
        tenant_id: str,
        owner: str,
        title: str,
        kind: str = "experiment",
        payload: dict[str, Any] | None = None,
        ttl_hours: float = 72.0,
        allow_fork: bool = True,
    ) -> dict[str, Any]:
        if not title.strip():
            raise ValueError("title is required")
        now = datetime.now(UTC)
        exp = now + timedelta(hours=max(0.1, float(ttl_hours)))
        share_id = f"shr_{uuid4().hex[:12]}"
        rec = {
            "id": share_id,
            "tenant_id": tenant_id,
            "owner": owner,
            "title": title.strip(),
            "kind": kind.strip() or "experiment",
            "payload": dict(payload or {}),
            "allow_fork": bool(allow_fork),
            "fork_count": 0,
            "share_path": f"/api/v1/shares/{share_id}",
            "created_at": now.isoformat(),
            "expires_at": exp.isoformat(),
        }
        with self._lock:
            self._store.put(_NS_SHARE_SNAPSHOTS, share_id, rec, tenant_id=tenant_id)
        return rec

    def list_shares(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_SHARE_SNAPSHOTS, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows

    def get_share(self, tenant_id: str, share_id: str) -> dict[str, Any]:
        rec = self._store.get(_NS_SHARE_SNAPSHOTS, share_id)
        if rec is None or rec.get("tenant_id") != tenant_id:
            raise KeyError(f"Share '{share_id}' not found")
        exp = datetime.fromisoformat(str(rec["expires_at"]))
        if datetime.now(UTC) > exp:
            raise TimeoutError(f"Share '{share_id}' has expired")
        return rec

    def increment_fork(self, tenant_id: str, share_id: str) -> dict[str, Any]:
        with self._lock:
            rec = self.get_share(tenant_id, share_id)
            rec["fork_count"] = int(rec.get("fork_count", 0)) + 1
            self._store.put(_NS_SHARE_SNAPSHOTS, share_id, rec, tenant_id=tenant_id)
            return rec


def find_smart_calendar_slots(
    *,
    calendar_manager,
    tenant_id: str,
    gpu_sku: str = "NVIDIA-H100-80GB",
    gpu_count: int = 4,
    duration_hours: int = 4,
    lookahead_days: int = 3,
    top_k: int = 3,
) -> dict[str, Any]:
    """Scan upcoming window and recommend TOP K conflict-free GPU calendar slots ranked by cost & earliest availability."""
    dur = max(1, min(168, int(duration_hours)))
    needed = max(1, int(gpu_count))
    rate = _GPU_RATE_UC_HR.get(gpu_sku, 2000)

    now = datetime.now(UTC).replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    total_steps = max(dur, min(24 * 14, int(lookahead_days) * 24))
    candidates: list[dict[str, Any]] = []

    step_h = max(1, dur // 2) if dur >= 4 else 1
    for offset in range(0, total_steps, step_h):
        st = now + timedelta(hours=offset)
        en = st + timedelta(hours=dur)
        avail = calendar_manager.availability(
            tenant_id=tenant_id,
            gpu_sku=gpu_sku,
            start_at=st.isoformat(),
            end_at=en.isoformat(),
        )
        if int(avail["available_gpus"]) >= needed:
            # Off-peak UTC 00:00..06:00 or weekend receives 30% discount
            is_offpeak = st.hour < 6 or st.weekday() >= 5
            discount_pct = 30 if is_offpeak else 0
            est_cost = int(round(needed * dur * rate * (1.0 - discount_pct / 100.0)))
            candidates.append(
                {
                    "start_at": st.isoformat(),
                    "end_at": en.isoformat(),
                    "available_gpus": int(avail["available_gpus"]),
                    "off_peak_discount_pct": discount_pct,
                    "estimated_microcredits": est_cost,
                    "label": "off_peak_cheapest" if is_offpeak else "earliest_available",
                }
            )

    # Pick earliest + cheapest distinct slots up to top_k
    earliest = candidates[:1]
    by_cost = sorted(
        candidates, key=lambda c: (int(c["estimated_microcredits"]), str(c["start_at"]))
    )
    picked: list[dict[str, Any]] = []
    seen_starts: set[str] = set()
    for c in [*earliest, *by_cost]:
        if c["start_at"] not in seen_starts:
            seen_starts.add(c["start_at"])
            picked.append(c)
        if len(picked) >= max(1, int(top_k)):
            break

    return {
        "gpu_sku": gpu_sku,
        "gpu_count": needed,
        "duration_hours": dur,
        "slots_found": len(picked),
        "recommended_slots": picked,
    }


class InvoiceAndTopUpManager:
    """Cost-Center Official Monthly Invoice Generator & 4-Eyes Credit Top-Up Approval Workflow."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def generate_invoice(
        self,
        *,
        tenant_id: str,
        issuer: str,
        team_id: str,
        cost_center: str,
        grant_code: str = "",
        month: str = "",
        line_items: list[dict[str, Any]] | None = None,
        discount_pct: float = 0.0,
        vat_pct: float = 10.0,
        rollover_microcredits: int = 0,
        metrics_registry=None,
    ) -> dict[str, Any]:
        if not team_id.strip() or not cost_center.strip():
            raise ValueError("team_id and cost_center are required")
        inv_month = month.strip() or datetime.now(UTC).strftime("%Y-%m")
        items = list(line_items or [])
        norm_items: list[dict[str, Any]] = []
        subtotal = 0
        for item in items:
            qty = float(item.get("gpu_hours", 0.0))
            unit = int(item.get("unit_microcredits", 3100))
            amt = int(round(qty * unit))
            subtotal += amt
            norm_items.append(
                {
                    "description": str(item.get("description", "GPU Compute")),
                    "gpu_sku": str(item.get("gpu_sku", "NVIDIA-H100-80GB")),
                    "gpu_hours": round(qty, 2),
                    "unit_microcredits": unit,
                    "amount_microcredits": amt,
                }
            )
        disc_amt = int(round(subtotal * max(0.0, min(100.0, float(discount_pct))) / 100.0))
        net_before_tax = max(0, subtotal - disc_amt - max(0, int(rollover_microcredits)))
        vat_amt = int(round(net_before_tax * max(0.0, min(50.0, float(vat_pct))) / 100.0))
        total_due = net_before_tax + vat_amt

        inv_id = f"inv_{uuid4().hex[:12]}"
        canonical = json.dumps(
            {
                "id": inv_id,
                "tenant_id": tenant_id,
                "team_id": team_id,
                "cost_center": cost_center,
                "month": inv_month,
                "total_microcredits": total_due,
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        inv_sha = hashlib.sha256(canonical.encode()).hexdigest()

        rows_html = "".join(
            f"<tr><td>{html.escape(str(i['description']))}</td><td>{html.escape(str(i['gpu_sku']))}</td>"
            f"<td>{i['gpu_hours']}h</td><td>{i['amount_microcredits']:,} µC</td></tr>"
            for i in norm_items
        )
        printable_html = (
            "<!DOCTYPE html><html><head><meta charset='utf-8'><title>GPU Cloud Invoice</title></head>"
            f"<body><h1>Kube GPU Cloud Official Invoice ({html.escape(inv_id)})</h1>"
            f"<p><b>Month:</b> {html.escape(inv_month)} | <b>Team:</b> {html.escape(team_id)} | "
            f"<b>Cost Center:</b> {html.escape(cost_center)} | <b>Grant:</b> {html.escape(grant_code or 'N/A')}</p>"
            f"<table border='1' cellpadding='6'><thead><tr><th>Description</th><th>GPU SKU</th><th>Hours</th><th>Amount</th></tr></thead>"
            f"<tbody>{rows_html}</tbody></table>"
            f"<p>Subtotal: {subtotal:,} µC | Discount: -{disc_amt:,} µC | Rollover Credit: -{max(0, int(rollover_microcredits)):,} µC | "
            f"VAT ({vat_pct}%): {vat_amt:,} µC | <b>Total Due: {total_due:,} µC</b></p>"
            f"<p><small>SHA-256 Verification: {inv_sha} | Approved Sign-Off: __________________</small></p></body></html>"
        )

        rec = {
            "id": inv_id,
            "tenant_id": tenant_id,
            "issuer": issuer,
            "team_id": team_id.strip(),
            "cost_center": cost_center.strip(),
            "grant_code": grant_code.strip(),
            "month": inv_month,
            "line_items": norm_items,
            "subtotal_microcredits": subtotal,
            "discount_microcredits": disc_amt,
            "rollover_microcredits": max(0, int(rollover_microcredits)),
            "vat_microcredits": vat_amt,
            "total_microcredits": total_due,
            "invoice_sha256": inv_sha,
            "printable_html": printable_html,
            "created_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_INVOICES, inv_id, rec, tenant_id=tenant_id)
        if metrics_registry is not None and hasattr(metrics_registry, "inc_invoices_issued"):
            metrics_registry.inc_invoices_issued()
        return rec

    def list_invoices(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_INVOICES, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows

    def submit_topup(
        self,
        *,
        tenant_id: str,
        requester: str,
        team_id: str,
        amount_microcredits: int,
        reason: str = "",
        cost_center: str = "",
    ) -> dict[str, Any]:
        amt = int(amount_microcredits)
        if not team_id.strip() or amt <= 0:
            raise ValueError("team_id and positive amount_microcredits are required")
        req_id = f"topup_{uuid4().hex[:12]}"
        rec = {
            "id": req_id,
            "tenant_id": tenant_id,
            "requester": requester,
            "team_id": team_id.strip(),
            "amount_microcredits": amt,
            "reason": reason.strip(),
            "cost_center": cost_center.strip(),
            "status": "Pending",
            "decided_by": None,
            "created_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_TOPUP_REQUESTS, req_id, rec, tenant_id=tenant_id)
        return rec

    def list_topups(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_TOPUP_REQUESTS, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows

    def decide_topup(
        self,
        *,
        tenant_id: str,
        req_id: str,
        approver: str,
        decision: str,
        budget_cap_manager=None,
    ) -> dict[str, Any]:
        dec = decision.strip().lower()
        if dec not in {"approve", "reject"}:
            raise ValueError("decision must be 'approve' or 'reject'")
        with self._lock:
            rec = self._store.get(_NS_TOPUP_REQUESTS, req_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                raise KeyError(f"Top-up request '{req_id}' not found")
            if rec.get("requester") == approver:
                raise PermissionError("4-Eyes Policy: requester cannot self-approve credit top-up.")
            rec["status"] = "Approved" if dec == "approve" else "Rejected"
            rec["decided_by"] = approver
            rec["decided_at"] = datetime.now(UTC).isoformat()
            self._store.put(_NS_TOPUP_REQUESTS, req_id, rec, tenant_id=tenant_id)

        if dec == "approve" and budget_cap_manager is not None:
            caps = budget_cap_manager.list_caps(tenant_id)
            match = next((c for c in caps if c["team_id"] == rec["team_id"]), None)
            if match is not None:
                budget_cap_manager.set_cap(
                    tenant_id=tenant_id,
                    team_id=str(rec["team_id"]),
                    monthly_limit_microcredits=int(match["monthly_limit_microcredits"])
                    + int(rec["amount_microcredits"]),
                    warn_pct=float(match["warn_pct"]),
                    action_on_exceed=str(match["action_on_exceed"]),
                )
        return rec


def register_fleet_packing_and_convenience_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    state_store: PlatformStateStore | None = None,
    metrics_registry=None,
) -> tuple[ServingLoraPoolManager, ShareSnapshotManager, InvoiceAndTopUpManager]:
    lora_mgr = ServingLoraPoolManager(state_store=state_store)
    share_mgr = ShareSnapshotManager(state_store=state_store)
    inv_mgr = InvoiceAndTopUpManager(state_store=state_store)
    app.state.serving_lora_pool_manager = lora_mgr
    app.state.share_snapshot_manager = share_mgr
    app.state.invoice_topup_manager = inv_mgr

    # 1) Multi-Model VRAM Bin-Packing & LoRA Hot-Swap Pool
    @app.post("/api/v1/serving-fleet/pack", include_in_schema=False)
    async def pack_serving_fleet_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="fleet:read",
        )
        body = await request.json()
        try:
            return pack_serving_models_vram(
                models=list(body.get("models") or []),
                gpu_sku=str(body.get("gpu_sku", "NVIDIA-H100-80GB")),
                safety_headroom_pct=float(body.get("safety_headroom_pct", 10.0)),
            )
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.post("/api/v1/serving-fleet/lora-pool", include_in_schema=False)
    async def sync_lora_pool_route(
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
        body = await request.json()
        return lora_mgr.sync_pool(
            tenant_id=tid,
            max_vram_gib=float(body.get("max_vram_gib", 8.0)),
            adapters=list(body.get("adapters") or []),
        )

    @app.get("/api/v1/serving-fleet/lora-pool", include_in_schema=False)
    def get_lora_pool_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="fleet:read",
        )
        return lora_mgr.get_pool(tid)

    # 2) Shareable Experiment/Run Snapshots & 1-Click Fork
    @app.post("/api/v1/shares", include_in_schema=False)
    async def create_share_route(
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
        body = await request.json()
        try:
            rec = share_mgr.create_share(
                tenant_id=tid,
                owner=owner,
                title=str(body.get("title", "")),
                kind=str(body.get("kind", "experiment")),
                payload=body.get("payload"),
                ttl_hours=float(body.get("ttl_hours", 72.0)),
                allow_fork=bool(body.get("allow_fork", True)),
            )
            return JSONResponse(rec, status_code=201)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/shares", include_in_schema=False)
    def list_shares_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return {"items": share_mgr.list_shares(tid)}

    @app.get("/api/v1/shares/{share_id}", include_in_schema=False)
    def get_share_route(share_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        try:
            return share_mgr.get_share(tid, share_id)
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )
        except TimeoutError as exc:
            return JSONResponse(
                {"error": {"code": "ShareExpired", "message": str(exc)}}, status_code=410
            )

    @app.post("/api/v1/shares/{share_id}/fork", include_in_schema=False)
    async def fork_share_route(
        share_id: str, request: Request, authorization: str | None = Header(default=None)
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
            rec = share_mgr.get_share(tid, share_id)
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )
        except TimeoutError as exc:
            return JSONResponse(
                {"error": {"code": "ShareExpired", "message": str(exc)}}, status_code=410
            )
        if not rec.get("allow_fork", True):
            return JSONResponse(
                {"error": {"code": "Forbidden", "message": "Forking disabled on this share"}},
                status_code=403,
            )
        rec = share_mgr.increment_fork(tid, share_id)
        payload = dict(rec.get("payload") or {})
        cmd = list(payload.get("command") or ["python", "train.py"])
        gpus = max(1, int(payload.get("gpus", 1)))
        sku = str(payload.get("gpu_sku", "NVIDIA-H100-80GB"))
        out: dict[str, Any] = {"forked_from": share_id, "fork_count": rec["fork_count"]}
        qr = getattr(app.state, "quick_run_manager", None)
        if qr is not None:
            out["submitted_run"] = qr.submit_quick_run(
                tenant_id=tid,
                owner=owner,
                command=cmd,
                gpus=gpus,
                gpu_sku=sku,
                name=f"fork-{rec['title'][:24]}",
            )
        return JSONResponse(out, status_code=201)

    # 3) Calendar Smart Free-Slot Finder
    @app.post("/api/v1/reservations/calendar/find-slots", include_in_schema=False)
    async def find_calendar_slots_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        body = await request.json()
        want_book = bool(body.get("auto_book", False))
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="calendar:book" if want_book else "monitoring:read",
        )
        cal = app.state.calendar_manager
        res = find_smart_calendar_slots(
            calendar_manager=cal,
            tenant_id=tid,
            gpu_sku=str(body.get("gpu_sku", "NVIDIA-H100-80GB")),
            gpu_count=int(
                body.get("gpu_count") if body.get("gpu_count") is not None else body.get("gpus", 4)
            ),
            duration_hours=int(body.get("duration_hours", 4)),
            lookahead_days=int(body.get("lookahead_days", 3)),
            top_k=int(body.get("top_k", 3)),
        )
        if want_book and res["recommended_slots"]:
            slot = res["recommended_slots"][0]
            booked, _avail = cal.book(
                tenant_id=tid,
                project_id=str(body.get("project_id", "default")),
                owner_id=owner,
                title=str(body.get("title", "Smart-Slot Booking")),
                gpu_sku=res["gpu_sku"],
                gpu_count=res["gpu_count"],
                start_at=slot["start_at"],
                end_at=slot["end_at"],
            )
            res["booked_reservation_id"] = booked.id
        return res

    # 4) Cost-Center Official Invoices & 4-Eyes Top-Up Requests
    @app.post("/api/v1/billing/invoices/generate", include_in_schema=False)
    async def generate_invoice_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="billing:read",
        )
        body = await request.json()
        try:
            rec = inv_mgr.generate_invoice(
                tenant_id=tid,
                issuer=owner,
                team_id=str(body.get("team_id", "")),
                cost_center=str(body.get("cost_center", "")),
                grant_code=str(body.get("grant_code", "")),
                month=str(body.get("month", "")),
                line_items=body.get("line_items"),
                discount_pct=float(body.get("discount_pct", 0.0)),
                vat_pct=float(body.get("vat_pct", 10.0)),
                rollover_microcredits=int(body.get("rollover_microcredits", 0)),
                metrics_registry=metrics_registry,
            )
            return JSONResponse(rec, status_code=201)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/billing/invoices", include_in_schema=False)
    def list_invoices_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="billing:read",
        )
        return {"items": inv_mgr.list_invoices(tid)}

    @app.post("/api/v1/billing/topup-requests", include_in_schema=False)
    async def create_topup_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="billing:read",
        )
        body = await request.json()
        try:
            rec = inv_mgr.submit_topup(
                tenant_id=tid,
                requester=str(body.get("requester") or owner),
                team_id=str(body.get("team_id", "")),
                amount_microcredits=int(body.get("amount_microcredits", 0)),
                reason=str(body.get("reason", "")),
                cost_center=str(body.get("cost_center", "")),
            )
            return JSONResponse(rec, status_code=201)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/billing/topup-requests", include_in_schema=False)
    def list_topups_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="billing:read",
        )
        return {"items": inv_mgr.list_topups(tid)}

    @app.post("/api/v1/billing/topup-requests/{req_id}/decide", include_in_schema=False)
    async def decide_topup_route(
        req_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        body = await request.json()
        approver = str(body.get("approver") or owner)
        try:
            return inv_mgr.decide_topup(
                tenant_id=tid,
                req_id=req_id,
                approver=approver,
                decision=str(body.get("decision", "")),
                budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
            )
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )
        except PermissionError as exc:
            return JSONResponse(
                {"error": {"code": "SelfApprovalForbidden", "message": str(exc)}}, status_code=403
            )
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    return lora_mgr, share_mgr, inv_mgr
