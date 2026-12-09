"""Autonomous Autopilot control loop unifying Scale-to-Zero, idle workspace reclaim,
budget threshold webhook alerts, and DCGM XID self-healing."""

from __future__ import annotations

import hashlib
import os
import threading
import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi import Header
from fastapi.responses import JSONResponse

from gpu_platform.application.fair_share import deliver_budget_alerts, evaluate_budget_alerts
from gpu_platform.application.gpu_health import heal_unhealthy_nodes
from gpu_platform.application.workspaces import WorkspaceManager
from gpu_platform.transport.openai_gateway import ScaleToZeroTracker


def _scrape_dcgm_url(url: str, timeout_s: float = 5.0) -> str:
    with urllib.request.urlopen(url, timeout=timeout_s) as resp:
        return resp.read().decode("utf-8", errors="ignore")


class AutopilotController:
    """Exception-isolated autonomous control loop for unattended GPU cluster operations."""

    def __init__(
        self,
        uow_factory,
        *,
        runtime=None,
        openai_tracker: ScaleToZeroTracker | None = None,
        workspace_manager: WorkspaceManager | None = None,
        dcgm_scraper: Callable[[], str] | None = None,
        cordon_fn: Callable[[str, str], bool] | None = None,
        budget_webhook_url: str | None = None,
        interval_seconds: float | None = None,
        metrics_registry=None,
    ) -> None:
        self.uow_factory = uow_factory
        self.runtime = runtime
        self.openai_tracker = openai_tracker
        self.workspace_manager = workspace_manager
        self.dcgm_scraper = dcgm_scraper
        self.cordon_fn = cordon_fn
        self.budget_webhook_url = budget_webhook_url
        self.metrics_registry = metrics_registry
        self.interval_seconds = (
            float(os.environ.get("GPU_PLATFORM_AUTOPILOT_INTERVAL_S", "60"))
            if interval_seconds is None
            else float(interval_seconds)
        )
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self.ticks_total: int = 0
        self.errors_total: int = 0
        self.last_tick_at: str | None = None
        self.last_summary: dict[str, Any] = {}

    def _list_tenants(self) -> list[UUID]:
        with self.uow_factory() as u:
            rows = u.conn.execute("SELECT id FROM control.tenants ORDER BY id").fetchall()
        return [UUID(str(r["id"])) for r in rows]

    def tick(self, *, now: float | None = None) -> dict[str, Any]:
        """Execute one deterministic Autopilot cycle across all 4 autonomous subsystems."""
        summary: dict[str, Any] = {
            "timestamp": datetime.now(UTC).isoformat(),
            "scaled_to_zero_models": [],
            "reclaimed_workspaces": [],
            "budget_alerts_dispatched": 0,
            "gpu_health_actions": [],
            "errors": [],
        }

        # 1. OpenAI Scale-to-Zero idle reclaim
        if self.openai_tracker is not None:
            try:
                summary["scaled_to_zero_models"] = self.openai_tracker.reconcile_idle(now=now)
            except Exception as exc:
                summary["errors"].append(f"scale_to_zero:{type(exc).__name__}")

        # 2. Interactive Workspace idle GPU reclaim
        if self.workspace_manager is not None:
            try:
                reclaimed = self.workspace_manager.reconcile_idle(now=now)
                summary["reclaimed_workspaces"] = reclaimed
                if self.metrics_registry is not None and reclaimed:
                    self.metrics_registry.inc_workspaces_reclaimed(len(reclaimed))
            except Exception as exc:
                summary["errors"].append(f"workspace_reclaim:{type(exc).__name__}")

        # 3. Per-tenant budget 80%/95% alerts & webhook dispatch
        tenants: list[UUID] = []
        try:
            tenants = self._list_tenants()
        except Exception as exc:
            summary["errors"].append(f"list_tenants:{type(exc).__name__}")

        for tid in tenants:
            try:
                alerts = evaluate_budget_alerts(self.uow_factory, tenant_id=tid)
                if alerts:
                    res = deliver_budget_alerts(alerts, webhook_url=self.budget_webhook_url)
                    summary["budget_alerts_dispatched"] += int(res.get("dispatched", 0))
            except Exception as exc:
                summary["errors"].append(f"budget_alerts:{type(exc).__name__}")

        # 4. DCGM GPU Health / XID self-healing
        dcgm_url = os.environ.get("GPU_PLATFORM_DCGM_URL", "").strip()
        scraper = self.dcgm_scraper or ((lambda: _scrape_dcgm_url(dcgm_url)) if dcgm_url else None)
        if scraper is not None and self.runtime is not None and tenants:
            try:
                metrics_text = scraper()
                for tid in tenants:
                    heal = heal_unhealthy_nodes(
                        self.uow_factory,
                        self.runtime,
                        tenant_id=tid,
                        metrics_text=metrics_text,
                        cordon_fn=self.cordon_fn,
                    )
                    if heal.get("actions_taken"):
                        summary["gpu_health_actions"].append(heal)
            except Exception as exc:
                summary["errors"].append(f"dcgm_self_heal:{type(exc).__name__}")

        with self._lock:
            self.ticks_total += 1
            self.errors_total += len(summary["errors"])
            self.last_tick_at = summary["timestamp"]
            self.last_summary = summary
        if self.metrics_registry is not None:
            self.metrics_registry.inc_autopilot_ticks()
        return summary

    def start(self) -> None:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._stop_event.clear()
            self._thread = threading.Thread(target=self._run_loop, daemon=True)
            self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        with self._lock:
            t = self._thread
        if t is not None and t.is_alive():
            t.join(timeout=2.0)

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            self.tick()
            self._stop_event.wait(timeout=max(1.0, self.interval_seconds))

    def status(self) -> dict[str, Any]:
        with self._lock:
            running = self._thread is not None and self._thread.is_alive()
            return {
                "running": running,
                "interval_seconds": self.interval_seconds,
                "ticks_total": self.ticks_total,
                "errors_total": self.errors_total,
                "last_tick_at": self.last_tick_at,
                "last_summary": self.last_summary,
            }


def register_autopilot_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    controller: AutopilotController,
) -> None:
    app.state.autopilot = controller

    def _require_admin(authorization: str | None) -> None:
        credential = token_parser(authorization)
        if (
            credential.startswith("gp_sk_")
            and getattr(app.state, "api_key_store", None) is not None
        ):
            from gpu_platform.domain.models import Problem

            if app.state.api_key_store.verify(credential, required_scope="ops:admin") is None:
                raise Problem("Forbidden", 403, "ops:admin API key scope required")
            return

        def _check() -> None:
            with uow_factory() as u:
                actor = u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())
                u.identity.require_admin(actor)

        run(_check)

    @app.get("/api/v1/autopilot/status", include_in_schema=False)
    def autopilot_status(authorization: str | None = Header(default=None)):
        _require_admin(authorization)
        return JSONResponse(controller.status())

    @app.post("/api/v1/autopilot/tick", include_in_schema=False)
    def autopilot_tick(authorization: str | None = Header(default=None)):
        _require_admin(authorization)
        summary = run(controller.tick)
        return JSONResponse(summary)
