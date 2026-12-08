"""Planned maintenance windows with graceful checkpoint drain and durable outbound webhook hub with retry/DLQ."""

from __future__ import annotations

import hashlib
import hmac
import json
import threading
import time
import urllib.request
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from fastapi import Header, Query, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.api_keys import is_ip_in_allowlist
from gpu_platform.application.preemption import preempt_for_capacity
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_MAINT = "maintenance_windows"
_NS_WEBHOOK_SUBS = "webhook_subscriptions"
_NS_WEBHOOK_DLQ = "webhook_dlq"


@dataclass
class MaintenanceWindow:
    id: str
    tenant_id: str
    node: str
    start_at: str
    end_at: str
    reason: str
    state: str  # Scheduled | Draining | Completed | Cancelled
    created_at: str
    evacuated_gpus: int = 0

    @classmethod
    def from_storage(cls, data: dict[str, Any]) -> MaintenanceWindow:
        return cls(
            id=str(data["id"]),
            tenant_id=str(data["tenant_id"]),
            node=str(data["node"]),
            start_at=str(data["start_at"]),
            end_at=str(data["end_at"]),
            reason=str(data["reason"]),
            state=str(data["state"]),
            created_at=str(data["created_at"]),
            evacuated_gpus=int(data.get("evacuated_gpus", 0)),
        )


def _parse_iso(value: str) -> datetime | None:
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt if dt.tzinfo is not None else dt.replace(tzinfo=UTC)
    except ValueError:
        return None


class MaintenanceWindowManager:
    """Durable GPU node maintenance scheduler and checkpoint-safe graceful drain orchestrator."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    @property
    def backend_name(self) -> str:
        return self._store.backend_name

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
            self._store.put(_NS_MAINT, win.id, asdict(win), tenant_id=win.tenant_id)
        return win

    def list_for_tenant(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_MAINT, tenant_id=tenant_id)
        return sorted(rows, key=lambda x: str(x.get("created_at", "")), reverse=True)

    def active_maintenance_nodes(
        self, *, tenant_id: str | None = None, now: datetime | None = None
    ) -> set[str]:
        """Return node hostnames currently draining or inside an active Scheduled maintenance window."""
        ts = datetime.now(UTC) if now is None else now
        rows = self._store.list(_NS_MAINT, tenant_id=tenant_id)
        excluded: set[str] = set()
        for raw in rows:
            state = str(raw.get("state", ""))
            node = str(raw.get("node", "")).strip()
            if not node:
                continue
            if state == "Draining":
                excluded.add(node)
                continue
            if state == "Scheduled":
                start_dt = _parse_iso(str(raw.get("start_at", "")))
                end_dt = _parse_iso(str(raw.get("end_at", "")))
                if start_dt is not None and end_dt is not None and start_dt <= ts <= end_dt:
                    excluded.add(node)
        return excluded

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
            raw = self._store.get(_NS_MAINT, window_id)
            if raw is None or str(raw.get("tenant_id")) != str(tenant_id):
                raise KeyError("MaintenanceWindowNotFound")
            win = MaintenanceWindow.from_storage(raw)
            win.state = "Draining"
            self._store.put(_NS_MAINT, win.id, asdict(win), tenant_id=win.tenant_id)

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
            self._store.put(_NS_MAINT, win.id, asdict(win), tenant_id=win.tenant_id)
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

    def to_storage(self) -> dict[str, Any]:
        data = asdict(self)
        data["topics"] = list(self.topics)
        return data

    @classmethod
    def from_storage(cls, data: dict[str, Any]) -> WebhookSubscription:
        return cls(
            id=str(data["id"]),
            tenant_id=str(data["tenant_id"]),
            url=str(data["url"]),
            topics=tuple(str(t) for t in data.get("topics", [])),
            hmac_secret=str(data.get("hmac_secret", "")),
            created_at=str(data["created_at"]),
            active=bool(data.get("active", True)),
        )


@dataclass
class WebhookDlqEntry:
    id: str
    subscription_id: str
    tenant_id: str
    url: str
    topic: str
    hmac_secret: str
    envelope: dict[str, Any]
    attempts: int
    last_error: str
    status: str  # pending | replayed
    created_at: str
    replayed_at: str | None = None

    def public_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "subscription_id": self.subscription_id,
            "tenant_id": self.tenant_id,
            "url": self.url,
            "topic": self.topic,
            "envelope": self.envelope,
            "attempts": self.attempts,
            "last_error": self.last_error,
            "status": self.status,
            "created_at": self.created_at,
            "replayed_at": self.replayed_at,
        }

    @classmethod
    def from_storage(cls, data: dict[str, Any]) -> WebhookDlqEntry:
        return cls(
            id=str(data["id"]),
            subscription_id=str(data["subscription_id"]),
            tenant_id=str(data["tenant_id"]),
            url=str(data["url"]),
            topic=str(data["topic"]),
            hmac_secret=str(data.get("hmac_secret", "")),
            envelope=dict(data.get("envelope") or {}),
            attempts=int(data.get("attempts", 0)),
            last_error=str(data.get("last_error", "")),
            status=str(data.get("status", "pending")),
            created_at=str(data["created_at"]),
            replayed_at=str(data["replayed_at"]) if data.get("replayed_at") else None,
        )


class EventWebhookHub:
    """Durable topic-filtered outbound event webhook bus with HMAC-SHA256 signing, retries, and DLQ."""

    def __init__(
        self,
        *,
        state_store: PlatformStateStore | None = None,
        max_retries: int = 3,
        backoff_base_s: float = 0.05,
    ) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )
        self.max_retries = max(1, int(max_retries))
        self.backoff_base_s = max(0.0, float(backoff_base_s))
        self.deliveries_total: int = 0

    @property
    def backend_name(self) -> str:
        return self._store.backend_name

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
            self._store.put(_NS_WEBHOOK_SUBS, sub.id, sub.to_storage(), tenant_id=sub.tenant_id)
        return sub

    def unsubscribe(self, sub_id: str, *, tenant_id: str) -> bool:
        with self._lock:
            raw = self._store.get(_NS_WEBHOOK_SUBS, sub_id)
            if raw is None or str(raw.get("tenant_id")) != tenant_id:
                return False
            return self._store.delete(_NS_WEBHOOK_SUBS, sub_id)

    def list_for_tenant(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_WEBHOOK_SUBS, tenant_id=tenant_id)
        return [WebhookSubscription.from_storage(r).public_dict() for r in rows]

    def list_dlq(self, tenant_id: str, *, include_replayed: bool = False) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_WEBHOOK_DLQ, tenant_id=tenant_id)
        entries = [WebhookDlqEntry.from_storage(r) for r in rows]
        if not include_replayed:
            entries = [e for e in entries if e.status == "pending"]
        entries.sort(key=lambda e: e.created_at, reverse=True)
        return [e.public_dict() for e in entries]

    def pending_dlq_count(self) -> int:
        rows = self._store.list(_NS_WEBHOOK_DLQ)
        return sum(1 for r in rows if r.get("status") == "pending")

    def _deliver_once(
        self, *, url: str, topic: str, hmac_secret: str, raw: bytes, timeout_s: float
    ) -> tuple[bool, str]:
        headers = {"Content-Type": "application/json", "X-GPU-Platform-Event": topic}
        if hmac_secret:
            sig = hmac.new(hmac_secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()
            headers["X-GPU-Platform-Signature-256"] = f"sha256={sig}"
        req = urllib.request.Request(url, data=raw, method="POST", headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                if 200 <= resp.status < 300:
                    return True, ""
                return False, f"HTTP {resp.status}"
        except Exception as exc:
            return False, str(exc)[:240]

    def publish(
        self,
        *,
        tenant_id: str,
        topic: str,
        payload: dict[str, Any],
        timeout_s: float = 5.0,
        max_retries: int | None = None,
    ) -> dict[str, Any]:
        subs = [
            WebhookSubscription.from_storage(r)
            for r in self._store.list(_NS_WEBHOOK_SUBS, tenant_id=tenant_id)
        ]
        matching = [s for s in subs if s.active and ("*" in s.topics or topic in s.topics)]
        envelope = {
            "id": str(uuid4()),
            "topic": topic,
            "tenant_id": tenant_id,
            "timestamp": datetime.now(UTC).isoformat(),
            "data": payload,
        }
        raw = json.dumps(envelope, sort_keys=True, separators=(",", ":")).encode("utf-8")
        retries = self.max_retries if max_retries is None else max(1, int(max_retries))
        delivered = 0
        failed: list[str] = []
        dlq_ids: list[str] = []
        for sub in matching:
            ok = False
            last_err = ""
            attempts = 0
            for attempt in range(retries):
                attempts += 1
                ok, last_err = self._deliver_once(
                    url=sub.url,
                    topic=topic,
                    hmac_secret=sub.hmac_secret,
                    raw=raw,
                    timeout_s=timeout_s,
                )
                if ok:
                    break
                if attempt + 1 < retries and self.backoff_base_s > 0:
                    time.sleep(min(2.0, self.backoff_base_s * (2**attempt)))
            if ok:
                delivered += 1
            else:
                failed.append(sub.id)
                dlq = WebhookDlqEntry(
                    id=str(uuid4()),
                    subscription_id=sub.id,
                    tenant_id=tenant_id,
                    url=sub.url,
                    topic=topic,
                    hmac_secret=sub.hmac_secret,
                    envelope=envelope,
                    attempts=attempts,
                    last_error=last_err or "DeliveryFailed",
                    status="pending",
                    created_at=datetime.now(UTC).isoformat(),
                )
                self._store.put(_NS_WEBHOOK_DLQ, dlq.id, asdict(dlq), tenant_id=tenant_id)
                dlq_ids.append(dlq.id)
        with self._lock:
            self.deliveries_total += delivered
        return {
            "topic": topic,
            "matched_subscriptions": len(matching),
            "delivered": delivered,
            "failed_subscription_ids": failed,
            "dlq_ids": dlq_ids,
        }

    def replay_dlq(
        self, delivery_id: str, *, tenant_id: str, timeout_s: float = 5.0
    ) -> dict[str, Any]:
        raw_entry = self._store.get(_NS_WEBHOOK_DLQ, delivery_id)
        if raw_entry is None or str(raw_entry.get("tenant_id")) != tenant_id:
            raise KeyError("DlqEntryNotFound")
        entry = WebhookDlqEntry.from_storage(raw_entry)
        raw_body = json.dumps(entry.envelope, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ok, err = self._deliver_once(
            url=entry.url,
            topic=entry.topic,
            hmac_secret=entry.hmac_secret,
            raw=raw_body,
            timeout_s=timeout_s,
        )
        entry.attempts += 1
        if ok:
            entry.status = "replayed"
            entry.last_error = ""
            entry.replayed_at = datetime.now(UTC).isoformat()
            with self._lock:
                self.deliveries_total += 1
        else:
            entry.last_error = err or "ReplayFailed"
        self._store.put(_NS_WEBHOOK_DLQ, entry.id, asdict(entry), tenant_id=tenant_id)
        return {"replayed": ok, "entry": entry.public_dict()}


def register_ops_hub_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    maintenance_mgr: MaintenanceWindowManager | None = None,
    webhook_hub: EventWebhookHub | None = None,
    state_store: PlatformStateStore | None = None,
    metrics_registry=None,
) -> tuple[MaintenanceWindowManager, EventWebhookHub]:
    mm = (
        maintenance_mgr
        if maintenance_mgr is not None
        else MaintenanceWindowManager(state_store=state_store)
    )
    wh = webhook_hub if webhook_hub is not None else EventWebhookHub(state_store=state_store)
    app.state.maintenance_manager = mm
    app.state.webhook_hub = wh

    def _sync_dlq_metric() -> None:
        if metrics_registry is not None and hasattr(metrics_registry, "set_webhook_dlq_pending"):
            metrics_registry.set_webhook_dlq_pending(wh.pending_dlq_count())

    _sync_dlq_metric()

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

    def _ip_denied() -> JSONResponse:
        return JSONResponse(
            {
                "error": {
                    "code": "IpNotAllowed",
                    "message": "Client IP outside admin CIDR allowlist.",
                }
            },
            status_code=403,
        )

    @app.post("/api/v1/ops/maintenance-windows", include_in_schema=False)
    async def schedule_maintenance(
        request: Request, authorization: str | None = Header(default=None)
    ):
        try:
            tid = _require_admin_and_cidr(request, authorization)
        except PermissionError:
            return _ip_denied()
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
            return _ip_denied()
        return JSONResponse(
            {
                "items": mm.list_for_tenant(tid),
                "active_excluded_nodes": sorted(mm.active_maintenance_nodes(tenant_id=tid)),
                "backend": mm.backend_name,
            }
        )

    @app.post("/api/v1/ops/webhooks", include_in_schema=False)
    async def create_webhook(request: Request, authorization: str | None = Header(default=None)):
        try:
            tid = _require_admin_and_cidr(request, authorization)
        except PermissionError:
            return _ip_denied()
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
            return _ip_denied()
        return JSONResponse({"items": wh.list_for_tenant(tid), "backend": wh.backend_name})

    @app.delete("/api/v1/ops/webhooks/{sub_id}", include_in_schema=False)
    def delete_webhook(
        sub_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        try:
            tid = _require_admin_and_cidr(request, authorization)
        except PermissionError:
            return _ip_denied()
        if not wh.unsubscribe(sub_id, tenant_id=tid):
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Webhook subscription not found"}},
                status_code=404,
            )
        return JSONResponse({"deleted": True, "id": sub_id})

    @app.post("/api/v1/ops/webhooks/publish", include_in_schema=False)
    async def publish_webhook_event(
        request: Request, authorization: str | None = Header(default=None)
    ):
        try:
            tid = _require_admin_and_cidr(request, authorization)
        except PermissionError:
            return _ip_denied()
        try:
            body = await request.json()
            res = wh.publish(
                tenant_id=tid,
                topic=str(body["topic"]),
                payload=dict(body.get("payload") or {}),
                max_retries=(
                    int(body["max_retries"]) if body.get("max_retries") is not None else None
                ),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        _sync_dlq_metric()
        return JSONResponse(res)

    @app.get("/api/v1/ops/webhooks/dlq", include_in_schema=False)
    def list_webhook_dlq(
        request: Request,
        include_replayed: bool = Query(default=False),
        authorization: str | None = Header(default=None),
    ):
        try:
            tid = _require_admin_and_cidr(request, authorization)
        except PermissionError:
            return _ip_denied()
        items = wh.list_dlq(tid, include_replayed=include_replayed)
        return JSONResponse({"items": items, "pending": wh.pending_dlq_count()})

    @app.post("/api/v1/ops/webhooks/dlq/{delivery_id}/replay", include_in_schema=False)
    def replay_webhook_dlq(
        delivery_id: str,
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        try:
            tid = _require_admin_and_cidr(request, authorization)
        except PermissionError:
            return _ip_denied()
        try:
            result = wh.replay_dlq(delivery_id, tenant_id=tid)
        except KeyError:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "DLQ entry not found"}},
                status_code=404,
            )
        _sync_dlq_metric()
        return JSONResponse(result)

    return mm, wh
