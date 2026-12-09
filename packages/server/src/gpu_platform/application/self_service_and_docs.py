"""v3.1.0 Self-Service Operations: Personal Notifications, Temporary Quota Requests, Executive FinOps Summary & Extensions OpenAPI Docs."""

from __future__ import annotations

import html
import threading
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.routing import APIRoute

from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_NOTIFICATIONS = "v3_1_user_notifications"
_NS_QUOTA_REQUESTS = "v3_1_quota_requests"

_VALID_CHANNELS = frozenset({"slack_dm", "email", "teams", "webhook"})
_VALID_EVENTS = frozenset(
    {
        "job.completed",
        "job.failed",
        "job.oom",
        "reservation.starting_soon",
        "quota_request.resolved",
    }
)


class NotificationPreferenceManager:
    """Personal researcher notification subscriptions (Slack DM / Email / Teams / Webhook)."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def subscribe(
        self,
        *,
        tenant_id: str,
        user_id: str,
        channel: str,
        target: str,
        events: list[str],
    ) -> dict[str, Any]:
        ch = channel.lower().strip()
        if ch not in _VALID_CHANNELS:
            raise ValueError(f"channel must be one of {sorted(_VALID_CHANNELS)}")
        tgt = target.strip()
        if not tgt:
            raise ValueError("target (email, Slack user/channel, or URL) is required")
        evs = sorted({str(e).strip() for e in events if str(e).strip()})
        if not evs or any(e not in _VALID_EVENTS for e in evs):
            raise ValueError(f"events must be a non-empty subset of {sorted(_VALID_EVENTS)}")
        sub_id = f"nsub_{uuid4().hex[:12]}"
        rec = {
            "id": sub_id,
            "tenant_id": tenant_id,
            "user_id": user_id,
            "channel": ch,
            "target": tgt,
            "events": evs,
            "enabled": True,
            "delivered_count": 0,
            "created_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_NOTIFICATIONS, sub_id, rec, tenant_id=tenant_id)
        return rec

    def list_subscriptions(
        self, tenant_id: str, *, user_id: str | None = None
    ) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_NOTIFICATIONS, tenant_id=tenant_id)
        if user_id:
            rows = [r for r in rows if r.get("user_id") == user_id]
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows

    def delete_subscription(self, tenant_id: str, sub_id: str) -> bool:
        with self._lock:
            rec = self._store.get(_NS_NOTIFICATIONS, sub_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                return False
            self._store.delete(_NS_NOTIFICATIONS, sub_id)
            return True

    def dispatch_event(
        self,
        *,
        tenant_id: str,
        event_type: str,
        message: str,
        target_user_id: str | None = None,
    ) -> dict[str, Any]:
        rows = self._store.list(_NS_NOTIFICATIONS, tenant_id=tenant_id)
        deliveries: list[dict[str, Any]] = []
        now = datetime.now(UTC).isoformat()
        with self._lock:
            for rec in rows:
                if not rec.get("enabled", True):
                    continue
                if target_user_id and rec.get("user_id") != target_user_id:
                    continue
                if event_type not in (rec.get("events") or []):
                    continue
                rec["delivered_count"] = int(rec.get("delivered_count", 0)) + 1
                rec["last_delivered_at"] = now
                self._store.put(_NS_NOTIFICATIONS, str(rec["id"]), rec, tenant_id=tenant_id)
                deliveries.append(
                    {
                        "subscription_id": rec["id"],
                        "user_id": rec["user_id"],
                        "channel": rec["channel"],
                        "target": rec["target"],
                        "event_type": event_type,
                        "message": message,
                        "dispatched_at": now,
                    }
                )
        return {"event_type": event_type, "delivered": len(deliveries), "deliveries": deliveries}


class QuotaRequestManager:
    """Self-service temporary GPU / budget quota increase requests with 4-Eyes approval & auto-expiry."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def submit_request(
        self,
        *,
        tenant_id: str,
        requester: str,
        team_id: str,
        extra_gpus: int = 0,
        extra_microcredits: int = 0,
        duration_hours: int = 72,
        justification: str = "",
    ) -> dict[str, Any]:
        if (
            extra_gpus < 0
            or extra_microcredits < 0
            or (extra_gpus == 0 and extra_microcredits == 0)
        ):
            raise ValueError("Specify positive extra_gpus and/or extra_microcredits")
        if not (1 <= duration_hours <= 720):
            raise ValueError("duration_hours must be between 1 and 720 (30 days)")
        if not justification.strip():
            raise ValueError("justification is required")
        req_id = f"qreq_{uuid4().hex[:12]}"
        rec = {
            "id": req_id,
            "tenant_id": tenant_id,
            "requester": requester,
            "team_id": team_id.strip() or "default-team",
            "extra_gpus": int(extra_gpus),
            "extra_microcredits": int(extra_microcredits),
            "duration_hours": int(duration_hours),
            "justification": justification.strip(),
            "status": "Pending",
            "approver": None,
            "decision_note": "",
            "created_at": datetime.now(UTC).isoformat(),
            "decided_at": None,
            "expires_at": None,
        }
        with self._lock:
            self._store.put(_NS_QUOTA_REQUESTS, req_id, rec, tenant_id=tenant_id)
        return rec

    def list_requests(self, tenant_id: str, *, status: str | None = None) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_QUOTA_REQUESTS, tenant_id=tenant_id)
        if status:
            rows = [r for r in rows if r.get("status") == status]
        rows.sort(key=lambda r: str(r.get("created_at", "")), reverse=True)
        return rows

    def decide_request(
        self,
        *,
        tenant_id: str,
        request_id: str,
        approver: str,
        decision: str,
        note: str = "",
        enforce_four_eyes: bool = True,
    ) -> dict[str, Any]:
        dec = decision.lower().strip()
        if dec not in {"approve", "reject"}:
            raise ValueError("decision must be 'approve' or 'reject'")
        with self._lock:
            rec = self._store.get(_NS_QUOTA_REQUESTS, request_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                raise KeyError(f"Quota request '{request_id}' not found")
            if rec.get("status") != "Pending":
                raise ValueError(f"Quota request is already {rec.get('status')}")
            if enforce_four_eyes and dec == "approve" and str(rec.get("requester")) == approver:
                raise PermissionError("4-Eyes policy forbids approving your own quota request")

            now = datetime.now(UTC)
            rec["approver"] = approver
            rec["decision_note"] = note.strip()
            rec["decided_at"] = now.isoformat()
            if dec == "approve":
                rec["status"] = "Approved"
                rec["expires_at"] = (now + timedelta(hours=int(rec["duration_hours"]))).isoformat()
            else:
                rec["status"] = "Rejected"
            self._store.put(_NS_QUOTA_REQUESTS, request_id, rec, tenant_id=tenant_id)
            return rec

    def expire_elapsed(self, tenant_id: str, *, now: datetime | None = None) -> dict[str, Any]:
        ref = now if now is not None else datetime.now(UTC)
        rows = self._store.list(_NS_QUOTA_REQUESTS, tenant_id=tenant_id)
        expired_ids: list[str] = []
        with self._lock:
            for rec in rows:
                if rec.get("status") != "Approved" or not rec.get("expires_at"):
                    continue
                exp_dt = datetime.fromisoformat(str(rec["expires_at"]))
                if exp_dt <= ref:
                    rec["status"] = "Expired"
                    self._store.put(_NS_QUOTA_REQUESTS, str(rec["id"]), rec, tenant_id=tenant_id)
                    expired_ids.append(str(rec["id"]))
        return {"expired_count": len(expired_ids), "expired_ids": expired_ids}


def generate_executive_summary(
    *,
    period: str,
    teams: list[dict[str, Any]],
    total_carbon_saved_kg: float = 0.0,
) -> dict[str, Any]:
    """Generate a board-ready Markdown + HTML executive FinOps & GPU utilization report."""
    total_gpu_hours = round(sum(float(t.get("gpu_hours", 0.0)) for t in teams), 2)
    total_spend_uc = int(sum(int(t.get("spend_microcredits", 0)) for t in teams))
    avg_util = round(
        sum(float(t.get("avg_utilization_pct", 0.0)) for t in teams) / max(1, len(teams)), 1
    )
    idle_waste_pct = round(max(0.0, 100.0 - avg_util), 1)

    md_lines = [
        f"# Kube GPU Cloud Executive Summary ({period})",
        "",
        f"- **Total GPU Hours**: `{total_gpu_hours}` hrs",
        f"- **Total Charged Spend**: `{total_spend_uc:,}` µC",
        f"- **Fleet Average GPU Utilization**: `{avg_util}%` (Idle headroom `{idle_waste_pct}%`)",
        f"- **Estimated Carbon Saved**: `{round(total_carbon_saved_kg, 2)}` kgCO2e",
        "",
        "| Team | GPU Hours | Spend (µC) | Avg Util (%) |",
        "|---|---:|---:|---:|",
    ]
    html_rows: list[str] = []
    for t in teams:
        tname = str(t.get("team", "unknown"))
        gh = round(float(t.get("gpu_hours", 0.0)), 2)
        sp = int(t.get("spend_microcredits", 0))
        ut = round(float(t.get("avg_utilization_pct", 0.0)), 1)
        md_lines.append(f"| {tname} | {gh} | {sp:,} | {ut}% |")
        html_rows.append(
            f"<tr><td>{html.escape(tname)}</td><td>{gh}</td><td>{sp:,}</td><td>{ut}%</td></tr>"
        )

    markdown = "\n".join(md_lines)
    html_doc = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<title>Executive Summary {html.escape(period)}</title>"
        "<style>body{font-family:sans-serif;max-width:860px;margin:24px auto;color:#111}"
        "table{border-collapse:collapse;width:100%}th,td{border:1px solid #ddd;padding:8px;text-align:left}"
        "th{background:#f4f6f9}</style></head><body>"
        f"<h1>Kube GPU Cloud Executive Summary ({html.escape(period)})</h1>"
        f"<p>Total GPU Hours: <b>{total_gpu_hours}</b> | Total Spend: <b>{total_spend_uc:,} µC</b> | "
        f"Avg Util: <b>{avg_util}%</b> | Carbon Saved: <b>{round(total_carbon_saved_kg, 2)} kgCO2e</b></p>"
        "<table><thead><tr><th>Team</th><th>GPU Hours</th><th>Spend (µC)</th><th>Avg Util (%)</th></tr></thead>"
        f"<tbody>{''.join(html_rows)}</tbody></table></body></html>"
    )
    return {
        "period": period,
        "total_gpu_hours": total_gpu_hours,
        "total_spend_microcredits": total_spend_uc,
        "avg_utilization_pct": avg_util,
        "idle_headroom_pct": idle_waste_pct,
        "total_carbon_saved_kg": round(total_carbon_saved_kg, 2),
        "markdown": markdown,
        "html": html_doc,
    }


def build_extensions_openapi(app, *, version: str) -> dict[str, Any]:
    """Introspect all v1.1-v3.1 extension routes without touching core /openapi.json snapshot."""
    paths: dict[str, dict[str, Any]] = {}
    for route in app.routes:
        if not isinstance(route, APIRoute):
            continue
        if route.include_in_schema:
            continue
        path = route.path
        if not (path.startswith("/api/v1/") or path.startswith("/v1/")):
            continue
        item = paths.setdefault(path, {})
        for method in sorted(
            m.lower() for m in (route.methods or set()) if m not in {"HEAD", "OPTIONS"}
        ):
            tag = (
                path.split("/")[3]
                if path.startswith("/api/v1/") and len(path.split("/")) > 3
                else "llm-gateway"
            )
            item[method] = {
                "tags": [tag],
                "summary": (route.name or path).replace("_", " ").strip(),
                "description": (route.endpoint.__doc__ or "").strip(),
                "responses": {"200": {"description": "Success"}},
            }
    return {
        "openapi": "3.1.0",
        "info": {
            "title": "Kube GPU Cloud Extensions API",
            "version": version,
            "description": "Interactive catalog of all v1.1-v3.1 enterprise, scheduler, IAM, AI gateway, DX, and federation extension endpoints.",
        },
        "paths": dict(sorted(paths.items())),
    }


def render_extensions_docs_html(spec: dict[str, Any]) -> str:
    """Zero-dependency, strict-CSP interactive Extensions API Explorer (no external CDN scripts)."""
    rows: list[str] = []
    for path, methods in spec.get("paths", {}).items():
        for method, meta in methods.items():
            tag = html.escape(str((meta.get("tags") or ["ext"])[0]))
            summary = html.escape(str(meta.get("summary", "")))
            rows.append(
                f"<tr><td><span class='badge {method}'>{method.upper()}</span></td>"
                f"<td><code>{html.escape(path)}</code></td>"
                f"<td>{tag}</td><td>{summary}</td></tr>"
            )
    ver = html.escape(str(spec.get("info", {}).get("version", "3.1.0")))
    return (
        "<!doctype html><html lang='en'><head><meta charset='utf-8'>"
        f"<title>Kube GPU Cloud Extensions API ({ver})</title>"
        "<style>body{font-family:system-ui,sans-serif;background:#0b1020;color:#e6edf7;margin:0;padding:24px}"
        "h1{margin:0 0 8px}p{color:#9fb0cc}table{width:100%;border-collapse:collapse;margin-top:16px}"
        "th,td{border-bottom:1px solid #22304c;padding:8px 10px;text-align:left;font-size:13px}"
        "th{color:#9fb0cc;background:#111a30}.badge{padding:2px 7px;border-radius:4px;font-weight:700;font-size:11px}"
        ".get{background:#123c2b;color:#6ee7b7}.post{background:#1d3557;color:#93c5fd}"
        ".put{background:#422006;color:#fcd34d}.delete{background:#450a0a;color:#fca5a5}"
        "a{color:#60a5fa}</style></head><body>"
        f"<h1>Kube GPU Cloud Extensions API Explorer ({ver})</h1>"
        f"<p>Total documented extension endpoints: <b>{len(rows)}</b> · "
        "<a href='/api/v1/extensions/openapi.json'>Download OpenAPI 3.1 JSON</a></p>"
        "<table><thead><tr><th>Method</th><th>Path</th><th>Domain</th><th>Operation</th></tr></thead>"
        f"<tbody>{''.join(rows)}</tbody></table></body></html>"
    )


def register_self_service_and_docs_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    state_store: PlatformStateStore | None = None,
    platform_version: str = "3.1.0",
) -> tuple[NotificationPreferenceManager, QuotaRequestManager]:
    notif_mgr = NotificationPreferenceManager(state_store=state_store)
    quota_mgr = QuotaRequestManager(state_store=state_store)
    app.state.notification_preference_manager = notif_mgr
    app.state.quota_request_manager = quota_mgr

    @app.post("/api/v1/notifications/subscriptions", include_in_schema=False)
    async def create_notification_sub_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )
        try:
            body = await request.json()
            rec = notif_mgr.subscribe(
                tenant_id=tid,
                user_id=str(body.get("user_id") or owner),
                channel=str(body.get("channel", "")),
                target=str(body.get("target", "")),
                events=list(body.get("events") or []),
            )
            return JSONResponse(rec, status_code=201)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/notifications/subscriptions", include_in_schema=False)
    def list_notification_subs_route(
        user_id: str | None = None, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )
        return {"items": notif_mgr.list_subscriptions(tid, user_id=user_id)}

    @app.delete("/api/v1/notifications/subscriptions/{sub_id}", include_in_schema=False)
    def delete_notification_sub_route(
        sub_id: str, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )
        if not notif_mgr.delete_subscription(tid, sub_id):
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Subscription not found"}},
                status_code=404,
            )
        return {"deleted": True, "id": sub_id}

    @app.post("/api/v1/notifications/dispatch", include_in_schema=False)
    async def dispatch_notification_route(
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
        return notif_mgr.dispatch_event(
            tenant_id=tid,
            event_type=str(body.get("event_type", "")),
            message=str(body.get("message", "")),
            target_user_id=body.get("target_user_id"),
        )

    @app.post("/api/v1/quota-requests", include_in_schema=False)
    async def create_quota_request_route(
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
            rec = quota_mgr.submit_request(
                tenant_id=tid,
                requester=str(body.get("requester") or owner),
                team_id=str(body.get("team_id", "default-team")),
                extra_gpus=int(body.get("extra_gpus", 0)),
                extra_microcredits=int(body.get("extra_microcredits", 0)),
                duration_hours=int(body.get("duration_hours", 72)),
                justification=str(body.get("justification", "")),
            )
            return JSONResponse(rec, status_code=201)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.get("/api/v1/quota-requests", include_in_schema=False)
    def list_quota_requests_route(
        status: str | None = None, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="blueprints:read",
        )
        return {"items": quota_mgr.list_requests(tid, status=status)}

    @app.post("/api/v1/quota-requests/{request_id}/decide", include_in_schema=False)
    async def decide_quota_request_route(
        request_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        try:
            body = await request.json()
            rec = quota_mgr.decide_request(
                tenant_id=tid,
                request_id=request_id,
                approver=str(body.get("approver") or owner),
                decision=str(body.get("decision", "")),
                note=str(body.get("note", "")),
                enforce_four_eyes=bool(body.get("enforce_four_eyes", True)),
            )
            notif_mgr.dispatch_event(
                tenant_id=tid,
                event_type="quota_request.resolved",
                message=f"Quota request {request_id} was {rec['status']} by {rec['approver']}",
                target_user_id=str(rec["requester"]),
            )
            return rec
        except PermissionError as exc:
            return JSONResponse(
                {"error": {"code": "SelfApprovalForbidden", "message": str(exc)}}, status_code=403
            )
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "ValidationError", "message": str(exc)}}, status_code=422
            )

    @app.post("/api/v1/quota-requests/expire", include_in_schema=False)
    async def expire_quota_requests_route(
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
        body = await request.json() if (await request.body()) else {}
        ref_now = datetime.fromisoformat(str(body["now_iso"])) if body.get("now_iso") else None
        return quota_mgr.expire_elapsed(tid, now=ref_now)

    @app.post("/api/v1/billing/executive-summary", include_in_schema=False)
    async def executive_summary_route(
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
        body = await request.json()
        return generate_executive_summary(
            period=str(body.get("period", datetime.now(UTC).strftime("%Y-%m"))),
            teams=list(body.get("teams") or []),
            total_carbon_saved_kg=float(body.get("total_carbon_saved_kg", 0.0)),
        )

    @app.get("/api/v1/extensions/openapi.json", include_in_schema=False)
    def extensions_openapi_route():
        return JSONResponse(
            build_extensions_openapi(app, version=platform_version),
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/api/v1/extensions/docs", include_in_schema=False)
    def extensions_docs_route():
        spec = build_extensions_openapi(app, version=platform_version)
        return HTMLResponse(
            render_extensions_docs_html(spec),
            headers={
                "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'",
                "Cache-Control": "no-store",
            },
        )

    return notif_mgr, quota_mgr
