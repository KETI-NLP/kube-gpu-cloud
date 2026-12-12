"""Advance GPU Calendar Reservations with exact sweep-line overlap capacity enforcement."""

from __future__ import annotations

import json
import os
import threading
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Query, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore
from gpu_platform.transport.enforcement import authenticate_actor_or_api_key

_NS_CALENDAR = "v2_calendar_reservations"

DEFAULT_CLUSTER_GPU_CAPACITY: dict[str, int] = {
    "NVIDIA-H100-80GB": 16,
    "NVIDIA-A100-80GB": 16,
    "NVIDIA-L40S-48GB": 16,
    "NVIDIA-GB10": 4,
    "NVIDIA-TITAN-RTX": 4,
}


def load_cluster_gpu_capacity() -> dict[str, int]:
    raw = os.environ.get("GPU_PLATFORM_CLUSTER_CAPACITY_JSON", "").strip()
    base = dict(DEFAULT_CLUSTER_GPU_CAPACITY)
    if raw:
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                for k, v in parsed.items():
                    base[str(k)] = max(0, int(v))
        except Exception:
            pass
    return base


def _parse_dt(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)


@dataclass
class CalendarReservation:
    id: str
    tenant_id: str
    project_id: str
    owner_id: str
    title: str
    gpu_sku: str
    gpu_count: int
    start_at: str
    end_at: str
    state: str  # Confirmed | Cancelled
    created_at: str
    cancelled_at: str | None = None
    cluster_id: str = "in-cluster-local"


class ReservationConflictError(Exception):
    def __init__(self, message: str, *, details: dict[str, Any]) -> None:
        super().__init__(message)
        self.details = details


class CalendarReservationManager:
    """Durable advance GPU reservation planner with exact interval overlap capacity checks."""

    def __init__(
        self,
        *,
        state_store: PlatformStateStore | None = None,
        capacity_by_sku: dict[str, int] | None = None,
    ) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )
        self._capacity = (
            dict(capacity_by_sku) if capacity_by_sku is not None else load_cluster_gpu_capacity()
        )

    @property
    def backend_name(self) -> str:
        return self._store.backend_name

    def sku_capacity(self, gpu_sku: str) -> int:
        return int(self._capacity.get(gpu_sku, 8))

    def availability(
        self,
        *,
        tenant_id: str,
        gpu_sku: str,
        start_at: str,
        end_at: str,
        capacity_override: int | None = None,
    ) -> dict[str, Any]:
        start_dt = _parse_dt(start_at)
        end_dt = _parse_dt(end_at)
        if end_dt <= start_dt:
            raise ValueError("end_at must be strictly after start_at")

        cap = (
            max(0, int(capacity_override))
            if capacity_override is not None
            else self.sku_capacity(gpu_sku)
        )
        rows = self._store.list(_NS_CALENDAR, tenant_id=tenant_id)
        overlapping: list[dict[str, Any]] = []
        events: list[tuple[datetime, int]] = []
        for r in rows:
            if r.get("state") != "Confirmed" or str(r.get("gpu_sku")) != gpu_sku:
                continue
            r_start = _parse_dt(str(r["start_at"]))
            r_end = _parse_dt(str(r["end_at"]))
            if r_start < end_dt and r_end > start_dt:
                overlapping.append(r)
                clipped_start = max(r_start, start_dt)
                clipped_end = min(r_end, end_dt)
                cnt = int(r["gpu_count"])
                events.append((clipped_start, +cnt))
                events.append((clipped_end, -cnt))

        # Sweep line: process releases (-cnt) before acquisitions (+cnt) at identical timestamps
        events.sort(key=lambda item: (item[0], item[1]))
        running = 0
        peak_reserved = 0
        for _ts, delta in events:
            running += delta
            if running > peak_reserved:
                peak_reserved = running

        available = max(0, cap - peak_reserved)
        return {
            "gpu_sku": gpu_sku,
            "start_at": start_dt.isoformat(),
            "end_at": end_dt.isoformat(),
            "cluster_capacity_gpus": cap,
            "peak_reserved_gpus": peak_reserved,
            "available_gpus": available,
            "overlapping_reservation_ids": [str(r["id"]) for r in overlapping],
        }

    def book(
        self,
        *,
        tenant_id: str,
        project_id: str,
        owner_id: str,
        title: str,
        gpu_sku: str,
        gpu_count: int,
        start_at: str,
        end_at: str,
        capacity_override: int | None = None,
    ) -> tuple[CalendarReservation, dict[str, Any]]:
        if not title.strip():
            raise ValueError("Reservation title is required")
        if gpu_count < 1:
            raise ValueError("gpu_count must be >= 1")
        with self._lock:
            avail = self.availability(
                tenant_id=tenant_id,
                gpu_sku=gpu_sku,
                start_at=start_at,
                end_at=end_at,
                capacity_override=capacity_override,
            )
            if gpu_count > avail["available_gpus"]:
                raise ReservationConflictError(
                    f"Requested {gpu_count} x {gpu_sku} exceeds available {avail['available_gpus']} GPUs in window.",
                    details={**avail, "requested_gpus": gpu_count},
                )
            rec = CalendarReservation(
                id=str(uuid4()),
                tenant_id=tenant_id,
                project_id=project_id,
                owner_id=owner_id,
                title=title.strip(),
                gpu_sku=gpu_sku.strip(),
                gpu_count=int(gpu_count),
                start_at=avail["start_at"],
                end_at=avail["end_at"],
                state="Confirmed",
                created_at=datetime.now(UTC).isoformat(),
            )
            self._store.put(_NS_CALENDAR, rec.id, asdict(rec), tenant_id=tenant_id)
            updated_avail = {
                **avail,
                "peak_reserved_gpus": avail["peak_reserved_gpus"] + gpu_count,
                "available_gpus": max(0, avail["available_gpus"] - gpu_count),
            }
            return rec, updated_avail

    def list_for_tenant(
        self, tenant_id: str, *, include_cancelled: bool = False
    ) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_CALENDAR, tenant_id=tenant_id)
        if not include_cancelled:
            rows = [r for r in rows if r.get("state") == "Confirmed"]
        return sorted(rows, key=lambda r: str(r.get("start_at", "")))

    def cancel(self, reservation_id: str, *, tenant_id: str) -> dict[str, Any] | None:
        with self._lock:
            raw = self._store.get(_NS_CALENDAR, reservation_id)
            if raw is None or str(raw.get("tenant_id")) != tenant_id:
                return None
            raw["state"] = "Cancelled"
            raw["cancelled_at"] = datetime.now(UTC).isoformat()
            self._store.put(_NS_CALENDAR, reservation_id, raw, tenant_id=tenant_id)
            return raw

    def active_count(self) -> int:
        return sum(1 for r in self._store.list(_NS_CALENDAR) if r.get("state") == "Confirmed")


def register_calendar_reservation_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    manager: CalendarReservationManager | None = None,
    state_store: PlatformStateStore | None = None,
    metrics_registry=None,
) -> CalendarReservationManager:
    mgr = manager if manager is not None else CalendarReservationManager(state_store=state_store)
    app.state.calendar_manager = mgr

    def _sync_metric() -> None:
        if metrics_registry is not None and hasattr(metrics_registry, "set_calendar_reservations"):
            metrics_registry.set_calendar_reservations(mgr.active_count())

    _sync_metric()

    @app.post("/api/v1/reservations/calendar", include_in_schema=False)
    async def book_calendar_reservation(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="calendar:book",
        )
        try:
            body = await request.json()
            req_cid = str(body.get("cluster_id") or "").strip() or "in-cluster-local"
            gr_mgr = getattr(app.state, "guardrail_profile_manager", None)
            if gr_mgr is not None and hasattr(gr_mgr, "check_cluster_access"):
                ok_c, viol_c = gr_mgr.check_cluster_access(
                    tenant_id=tid,
                    owner_id=owner,
                    cluster_id=req_cid,
                    action="submit",
                    user_account_manager=getattr(app.state, "user_account_manager", None),
                    team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
                )
                if not ok_c and viol_c is not None:
                    return JSONResponse({"error": viol_c}, status_code=403)
            rec, forecast = mgr.book(
                tenant_id=tid,
                project_id=str(body.get("project_id", "default")),
                owner_id=owner,
                title=str(body["title"]),
                gpu_sku=str(body.get("gpu_sku", "NVIDIA-H100-80GB")),
                gpu_count=int(body["gpu_count"]),
                start_at=str(body["start_at"]),
                end_at=str(body["end_at"]),
                capacity_override=(
                    int(body["cluster_gpu_capacity"])
                    if body.get("cluster_gpu_capacity") is not None
                    else None
                ),
            )
            rec.cluster_id = req_cid
            mgr._store.put(_NS_CALENDAR, rec.id, asdict(rec), tenant_id=tid)
        except ReservationConflictError as exc:
            return JSONResponse(
                {
                    "error": {
                        "code": "ReservationConflict",
                        "message": str(exc),
                        "details": exc.details,
                    }
                },
                status_code=409,
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        _sync_metric()
        return JSONResponse({"reservation": asdict(rec), "forecast": forecast}, status_code=201)

    @app.get("/api/v1/reservations/calendar", include_in_schema=False)
    def list_calendar_reservations(
        include_cancelled: bool = Query(default=False),
        cluster_id: str | None = Query(default=None),
        authorization: str | None = Header(default=None),
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="calendar:book",
        )
        items = mgr.list_for_tenant(tid, include_cancelled=include_cancelled)
        if cluster_id and cluster_id.strip() not in {"", "all", "*"}:
            norm = (
                "in-cluster-local"
                if cluster_id.strip() in {"in-cluster", "in-cluster-local", "kube-gpu-cloud"}
                else cluster_id.strip()
            )
            items = [
                r for r in items if str(r.get("cluster_id") or "in-cluster-local") == norm
            ]
        return JSONResponse(
            {
                "items": items,
                "cluster_id": cluster_id or "all",
                "backend": mgr.backend_name,
            }
        )

    @app.get("/api/v1/reservations/calendar/availability", include_in_schema=False)
    def calendar_availability(
        gpu_sku: str = Query(default="NVIDIA-H100-80GB"),
        start_at: str = Query(...),
        end_at: str = Query(...),
        cluster_gpu_capacity: int | None = Query(default=None),
        authorization: str | None = Header(default=None),
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="calendar:book",
        )
        try:
            avail = mgr.availability(
                tenant_id=tid,
                gpu_sku=gpu_sku,
                start_at=start_at,
                end_at=end_at,
                capacity_override=cluster_gpu_capacity,
            )
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(avail)

    @app.post("/api/v1/reservations/calendar/{reservation_id}/cancel", include_in_schema=False)
    def cancel_calendar_reservation(
        reservation_id: str, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="calendar:book",
        )
        cancelled = mgr.cancel(reservation_id, tenant_id=tid)
        if cancelled is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Calendar reservation not found"}},
                status_code=404,
            )
        _sync_metric()
        return JSONResponse(cancelled)

    return mgr
