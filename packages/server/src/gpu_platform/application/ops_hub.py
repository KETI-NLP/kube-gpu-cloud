"""Planned maintenance windows with graceful checkpoint drain and outbound event webhook hub."""

from __future__ import annotations

import hashlib
import hmac
import json
import threading
import urllib.request
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.api_keys import is_ip_in_allowlist
from gpu_platform.application.preemption import preempt_for_capacity


@dataclass
class MaintenanceWindow:
    id: str
    tenant_id: str
    node: str
    start_at: str
    end_at: str
    reason: str
    state: str  # Scheduled | Draining | Completed
    created_at: str
    evacuated_gpus: int = 0


class MaintenanceWindowManager:
    """Schedules GPU node maintenance windows and runs checkpoint-safe graceful drains."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._windows: dict[str, MaintenanceWindow] = {}

    def schedule(
        self, *, tenant_id: str, node: str, start_at: str, end_at: str, reason: str
    ) -> MaintenanceWindow:
        if not node.strip() or not start_at.strip() or not end_at.strip():
            raise ValueError("node, start_at, and end_at are required")
        win = MaintenanceWindow(
            id=str(uuid4()),
            tenant_id=tenant_id,
            node=node.strip(),
            start_at=start_at.strip(),
            end_at=end_at.strip(),
            reason=reason.strip() or "scheduled-maintenance",
            state="Scheduled",
            created_at=datetime.now(UTC).isoformat(),
        )
        with self._lock:
            self._windows[win.id] = win
        return win

    def list_for_tenant(self, tenant_id: str) -> list[dict[str, Any]]:
        with self._lock:
            items = [asdict(w) for w in self._windows.values() if w.tenant_id == tenant_id]
        return sorted(items, key=lambda x: x["created_at"], reverse=True)

    def execute_graceful_drain(
        self,
        window_id: str,
        *,
        uow_factory,
        runtime,
        tenant_id: UUID,
        cordon_fn=None,
        needed_gpus: int = 1,
        require_checkpoint: bool = True,
    ) -> dict[str, Any]:
        with self._lock:
            win = self._windows.get(window_id)
            if win is None or win.tenant_id != str(tenant_id):
                raise KeyError("MaintenanceWindowNotFound")
            win.state = "Draining"

        cordoned = False
        if cordon_fn is not None:
            cordoned = bool(cordon_fn(win.node, f"maintenance:{win.id[:8]}"))

        evac = preempt_for_capacity(
            uow_factory,
            runtime,
            tenant_id=tenant_id,
            needed_gpus=max(1, needed_gpus),
            require_checkpoint=require_checkpoint,
            stop_reason="Cancelled",
            preemption_note=f"MaintenanceDrain:{win.node}",
        )
        with self._lock:
            win.evacuated_gpus = int(evac["freed_gpus"])
            win.state = "Completed"
        return {
            "window": asdict(win),
            "cordoned": cordoned,
            "evacuated_gpus": evac["freed_gpus"],
            "preempted": evac["preempted"],
        }


@dataclass
class WebhookSubscription:
    id: str
    tenant_id: str
    url: str
    topics: tuple[str, ...]
    hmac_secret: str
    created_at: str
    active: bool = True

    def public_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "tenant_id": self.tenant_id,
            "url": self.url,
            "topics": list(self.topics),
            "created_at": self.created_at,
            "active": self.active,
            "has_hmac_secret": bool(self.hmac_secret),
        }


class EventWebhookHub:
    """Topic-filtered outbound platform event webhook bus with HMAC-SHA256 signing."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subs: dict[str, WebhookSubscription] = {}
        self.deliveries_total: int = 0

    def subscribe(
        self, *, tenant_id: str, url: str, topics: list[str], hmac_secret: str = ""
    ) -> WebhookSubscription:
        if not url.startswith(("http://", "https://")):
            raise ValueError("Webhook URL must start with http:// or https://")
        norm_topics = tuple(sorted({t.strip() for t in topics if t.strip()}))
        if not norm_topics:
            raise ValueError("At least one event topic is required")
        sub = WebhookSubscription(
            id=str(uuid4()),
            tenant_id=tenant_id,
            url=url.strip(),
            topics=norm_topics,
            hmac_secret=hmac_secret,
            created_at=datetime.now(UTC).isoformat(),
        )
        with self._lock:
            self._subs[sub.id] = sub
        return sub

    def list_for_tenant(self, tenant_id: str) -> list[dict[str, Any]]:
        with self._lock:
            return [s.public_dict() for s in self._subs.values() if s.tenant_id == tenant_id]

    def publish(
        self, *, tenant_id: str, topic: str, payload: dict[str, Any], timeout_s: float = 5.0
    ) -> dict[str, Any]:
        with self._lock:
            matching = [
                s
                for s in self._subs.values()
                if s.tenant_id == tenant_id and s.active and ("*" in s.topics or topic in s.topics)
            ]
        envelope = {
            "id": str(uuid4()),
            "topic": topic,
            "tenant_id": tenant_id,
            "timestamp": datetime.now(UTC).isoformat(),
            "data": payload,
        }
        raw = json.dumps(envelope, sort_keys=True, separators=(",", ":")).encode("utf-8")
        delivered = 0
        failed: list[str] = []
        for sub in matching:
            headers = {"Content-Type": "application/json", "X-GPU-Platform-Event": topic}
            if sub.hmac_secret:
                sig = hmac.new(sub.hmac_secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()
                headers["X-GPU-Platform-Signature-256"] = f"sha256={sig}"
            req = urllib.request.Request(sub.url, data=raw, method="POST", headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                    if 200 <= resp.status < 300:
                        delivered += 1
                    else:
                        failed.append(sub.id)
            except Exception:
                failed.append(sub.id)
        with self._lock:
            self.deliveries_total += delivered
        return {
            "topic": topic,
            "matched_subscriptions": len(matching),
            "delivered": delivered,
            "failed_subscription_ids": failed,
        }


def register_ops_hub_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    maintenance_mgr: MaintenanceWindowManager | None = None,
    webhook_hub: EventWebhookHub | None = None,
) -> tuple[MaintenanceWindowManager, EventWebhookHub]:
    mm = maintenance_mgr if maintenance_mgr is not None else MaintenanceWindowManager()
    wh = webhook_hub if webhook_hub is not None else EventWebhookHub()
    app.state.maintenance_manager = mm
    app.state.webhook_hub = wh

    def _require_admin_and_cidr(request: Request, authorization: str | None) -> str:
        peer = request.client.host if request.client else None
        if not is_ip_in_allowlist(peer):
            raise PermissionError("AdminIpNotAllowed")
        credential = token_parser(authorization)

        def _check() -> str:
            with uow_factory() as u:
                actor = u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())
                u.identity.require_admin(actor)
                return str(actor.tenant_id)

        return run(_check)

    @app.post("/api/v1/ops/maintenance-windows", include_in_schema=False)
    async def schedule_maintenance(
        request: Request, authorization: str | None = Header(default=None)
    ):
        try:
            tid = _require_admin_and_cidr(request, authorization)
        except PermissionError:
            return JSONResponse(
                {
                    "error": {
                        "code": "IpNotAllowed",
                        "message": "Client IP outside admin CIDR allowlist.",
                    }
                },
                status_code=403,
            )
        try:
            body = await request.json()
            win = mm.schedule(
                tenant_id=tid,
                node=str(body["node"]),
                start_at=str(body["start_at"]),
                end_at=str(body["end_at"]),
                reason=str(body.get("reason", "scheduled-maintenance")),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(asdict(win), status_code=201)

    @app.get("/api/v1/ops/maintenance-windows", include_in_schema=False)
    def list_maintenance(request: Request, authorization: str | None = Header(default=None)):
        try:
            tid = _require_admin_and_cidr(request, authorization)
        except PermissionError:
            return JSONResponse(
                {
                    "error": {
                        "code": "IpNotAllowed",
                        "message": "Client IP outside admin CIDR allowlist.",
                    }
                },
                status_code=403,
            )
        return JSONResponse({"items": mm.list_for_tenant(tid)})

    @app.post("/api/v1/ops/webhooks", include_in_schema=False)
    async def create_webhook(request: Request, authorization: str | None = Header(default=None)):
        try:
            tid = _require_admin_and_cidr(request, authorization)
        except PermissionError:
            return JSONResponse(
                {
                    "error": {
                        "code": "IpNotAllowed",
                        "message": "Client IP outside admin CIDR allowlist.",
                    }
                },
                status_code=403,
            )
        try:
            body = await request.json()
            sub = wh.subscribe(
                tenant_id=tid,
                url=str(body["url"]),
                topics=[str(t) for t in (body.get("topics") or [])],
                hmac_secret=str(body.get("hmac_secret", "")),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(sub.public_dict(), status_code=201)

    @app.get("/api/v1/ops/webhooks", include_in_schema=False)
    def list_webhooks(request: Request, authorization: str | None = Header(default=None)):
        try:
            tid = _require_admin_and_cidr(request, authorization)
        except PermissionError:
            return JSONResponse(
                {
                    "error": {
                        "code": "IpNotAllowed",
                        "message": "Client IP outside admin CIDR allowlist.",
                    }
                },
                status_code=403,
            )
        return JSONResponse({"items": wh.list_for_tenant(tid)})

    @app.post("/api/v1/ops/webhooks/publish", include_in_schema=False)
    async def publish_webhook_event(
        request: Request, authorization: str | None = Header(default=None)
    ):
        try:
            tid = _require_admin_and_cidr(request, authorization)
        except PermissionError:
            return JSONResponse(
                {
                    "error": {
                        "code": "IpNotAllowed",
                        "message": "Client IP outside admin CIDR allowlist.",
                    }
                },
                status_code=403,
            )
        try:
            body = await request.json()
            res = wh.publish(
                tenant_id=tid,
                topic=str(body["topic"]),
                payload=dict(body.get("payload") or {}),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    return mm, wh
