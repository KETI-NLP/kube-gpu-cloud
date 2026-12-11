"""GPU SKU / off-peak / spot dynamic rate card and monthly Chargeback/Showback CSV/JSON reports."""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import re
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from fastapi import Header, Query
from fastapi.responses import JSONResponse, PlainTextResponse

from gpu_platform.transport.enforcement import authenticate_actor_or_api_key

MONTH_RE = re.compile(r"^([0-9]{4})-(0[1-9]|1[0-2])$")

# Default microcredits per GPU-hour by hardware SKU (overridable via GPU_PLATFORM_RATE_CARD_JSON)
DEFAULT_GPU_RATE_CARD: dict[str, int] = {
    "NVIDIA-TITAN-RTX": 3_600,
    "NVIDIA-GB10": 4_200,
    "NVIDIA-L40S": 6_000,
    "NVIDIA-A100-80GB": 10_800,
    "NVIDIA-H100-80GB": 18_000,
    "NVIDIA-B200": 28_800,
}

DEFAULT_OFF_PEAK_DISCOUNT_PCT = 30  # 22:00-07:00 UTC or Saturday/Sunday
DEFAULT_SPOT_DISCOUNT_PCT = 40


def load_rate_card() -> dict[str, int]:
    """Load GPU SKU microcredits/hour rate card from env override or built-in defaults."""
    card = dict(DEFAULT_GPU_RATE_CARD)
    raw = os.environ.get("GPU_PLATFORM_RATE_CARD_JSON", "").strip()
    if raw:
        try:
            overrides = json.loads(raw)
            if isinstance(overrides, dict):
                for sku, rate in overrides.items():
                    if isinstance(sku, str) and int(rate) > 0:
                        card[sku] = int(rate)
        except (ValueError, TypeError):
            pass
    return card


def is_off_peak_utc(ts: datetime) -> bool:
    """Return True during weekend (Sat/Sun) or overnight off-peak hours (22:00-07:00 UTC)."""
    utc = ts.astimezone(UTC) if ts.tzinfo is not None else ts.replace(tzinfo=UTC)
    if utc.weekday() >= 5:
        return True
    return utc.hour >= 22 or utc.hour < 7


def quote_gpu_cost(
    *,
    gpu_sku: str,
    gpu_count: int,
    duration_seconds: float,
    at_time: datetime | None = None,
    spot: bool = False,
    off_peak_discount_pct: int = DEFAULT_OFF_PEAK_DISCOUNT_PCT,
    spot_discount_pct: int = DEFAULT_SPOT_DISCOUNT_PCT,
    rate_card: dict[str, int] | None = None,
) -> dict[str, Any]:
    """Compute deterministic microcredit quote with SKU rate + off-peak & spot discounts."""
    card = rate_card if rate_card is not None else load_rate_card()
    if gpu_sku not in card:
        raise ValueError(f"Unknown GPU SKU '{gpu_sku}'; supported: {sorted(card)}")
    if gpu_count < 1 or duration_seconds < 0:
        raise ValueError("gpu_count must be >= 1 and duration_seconds >= 0")

    base_hourly = card[gpu_sku]
    when = datetime.now(UTC) if at_time is None else at_time
    off_peak = is_off_peak_utc(when)

    multiplier_pct = 100
    applied: list[dict[str, Any]] = []
    if off_peak and off_peak_discount_pct > 0:
        multiplier_pct = (multiplier_pct * (100 - off_peak_discount_pct)) // 100
        applied.append({"kind": "off_peak_or_weekend", "discount_pct": off_peak_discount_pct})
    if spot and spot_discount_pct > 0:
        multiplier_pct = (multiplier_pct * (100 - spot_discount_pct)) // 100
        applied.append({"kind": "spot_preemptible", "discount_pct": spot_discount_pct})

    effective_hourly = max(1, (base_hourly * multiplier_pct) // 100)
    total_microcredits = int((effective_hourly * gpu_count * duration_seconds + 3599) // 3600)
    return {
        "gpu_sku": gpu_sku,
        "gpu_count": gpu_count,
        "duration_seconds": duration_seconds,
        "base_microcredits_per_gpu_hour": base_hourly,
        "effective_microcredits_per_gpu_hour": effective_hourly,
        "off_peak_applied": off_peak,
        "spot_applied": spot,
        "discounts": applied,
        "estimated_microcredits": total_microcredits,
    }


def _month_bounds(month: str) -> tuple[datetime, datetime]:
    m = MONTH_RE.match(month.strip())
    if not m:
        raise ValueError("month must be formatted as YYYY-MM")
    year, mon = int(m.group(1)), int(m.group(2))
    start = datetime(year, mon, 1, tzinfo=UTC)
    end = (
        datetime(year + 1, 1, 1, tzinfo=UTC)
        if mon == 12
        else datetime(year, mon + 1, 1, tzinfo=UTC)
    )
    return start, end


def generate_monthly_chargeback(
    uow_factory,
    *,
    tenant_id: UUID,
    month: str,
    allowed_project_ids: set[str] | None = None,
) -> dict[str, Any]:
    """Aggregate monthly GPU usage, charges, grants, and unknown holds per project."""
    start, end = _month_bounds(month)
    with uow_factory() as u:
        proj_rows = u.conn.execute(
            "SELECT id, name FROM control.projects WHERE tenant_id = %s ORDER BY name, id",
            (str(tenant_id),),
        ).fetchall()
        ledger_rows = u.conn.execute(
            """
            SELECT project_id, coalesce(sum(gpu_ms), 0) AS gpu_ms, count(DISTINCT attempt_id) AS attempts
            FROM control.ledger
            WHERE tenant_id = %s AND created_at >= %s AND created_at < %s
            GROUP BY project_id
            """,
            (str(tenant_id), start, end),
        ).fetchall()
        charge_rows = u.conn.execute(
            """
            SELECT project_id, coalesce(sum(abs(amount_microcredits)), 0) AS charged
            FROM control.credit_postings
            WHERE tenant_id = %s AND kind = 'Charge' AND created_at >= %s AND created_at < %s
            GROUP BY project_id
            """,
            (str(tenant_id), start, end),
        ).fetchall()
        grant_rows = u.conn.execute(
            """
            SELECT project_id, coalesce(sum(amount_microcredits), 0) AS granted
            FROM control.credit_grants
            WHERE tenant_id = %s AND created_at >= %s AND created_at < %s
            GROUP BY project_id
            """,
            (str(tenant_id), start, end),
        ).fetchall()
        hold_rows = u.conn.execute(
            """
            SELECT project_id, coalesce(sum(unconsumed_microcredits), 0) AS unknown_held
            FROM control.credit_holds
            WHERE tenant_id = %s AND state = 'Unknown'
            GROUP BY project_id
            """,
            (str(tenant_id),),
        ).fetchall()

    ledger_map = {str(r["project_id"]): (int(r["gpu_ms"]), int(r["attempts"])) for r in ledger_rows}
    charge_map = {str(r["project_id"]): int(r["charged"]) for r in charge_rows}
    grant_map = {str(r["project_id"]): int(r["granted"]) for r in grant_rows}
    hold_map = {str(r["project_id"]): int(r["unknown_held"]) for r in hold_rows}

    rows: list[dict[str, Any]] = []
    tot_ms = 0
    tot_charged = 0
    tot_granted = 0
    tot_unknown = 0
    tot_attempts = 0
    for p in proj_rows:
        pid = str(p["id"])
        if allowed_project_ids is not None and pid not in allowed_project_ids:
            continue
        gpu_ms, attempts = ledger_map.get(pid, (0, 0))
        charged = charge_map.get(pid, 0)
        granted = grant_map.get(pid, 0)
        unknown_held = hold_map.get(pid, 0)
        tot_ms += gpu_ms
        tot_charged += charged
        tot_granted += granted
        tot_unknown += unknown_held
        tot_attempts += attempts
        rows.append(
            {
                "project_id": pid,
                "project_name": str(p["name"]),
                "settled_attempts": attempts,
                "settled_gpu_ms": gpu_ms,
                "settled_gpu_hours": round(gpu_ms / 3_600_000.0, 4),
                "charged_microcredits": charged,
                "granted_microcredits": granted,
                "unknown_hold_microcredits": unknown_held,
            }
        )

    return {
        "month": month,
        "period_start": start.isoformat(),
        "period_end": end.isoformat(),
        "tenant_id": str(tenant_id),
        "totals": {
            "projects": len(rows),
            "settled_attempts": tot_attempts,
            "settled_gpu_ms": tot_ms,
            "settled_gpu_hours": round(tot_ms / 3_600_000.0, 4),
            "charged_microcredits": tot_charged,
            "granted_microcredits": tot_granted,
            "unknown_hold_microcredits": tot_unknown,
        },
        "items": rows,
    }


def format_chargeback_csv(report: dict[str, Any]) -> str:
    buf = io.StringIO()
    cols = [
        "month",
        "project_id",
        "project_name",
        "settled_attempts",
        "settled_gpu_ms",
        "settled_gpu_hours",
        "charged_microcredits",
        "granted_microcredits",
        "unknown_hold_microcredits",
    ]
    writer = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
    writer.writeheader()
    for item in report.get("items") or []:
        writer.writerow({"month": report["month"], **item})
    return buf.getvalue()


def register_billing_report_routes(app, uow_factory, run, token_parser) -> None:
    @app.get("/api/v1/billing/rate-card", include_in_schema=False)
    def get_rate_card(authorization: str | None = Header(default=None)):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="billing:read",
        )
        return JSONResponse(
            {
                "skus_microcredits_per_gpu_hour": load_rate_card(),
                "off_peak_discount_pct": DEFAULT_OFF_PEAK_DISCOUNT_PCT,
                "off_peak_window_utc": "22:00-07:00 or Sat/Sun",
                "spot_discount_pct": DEFAULT_SPOT_DISCOUNT_PCT,
            }
        )

    @app.get("/api/v1/billing/report", include_in_schema=False)
    def get_monthly_chargeback(
        month: str | None = Query(default=None),
        fmt: str = Query(default="json", pattern="^(json|csv)$"),
        authorization: str | None = Header(default=None),
    ):
        credential = token_parser(authorization)
        target_month = month or datetime.now(UTC).strftime("%Y-%m")
        try:
            _month_bounds(target_month)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

        key_store = getattr(app.state, "api_key_store", None)
        if credential.startswith("gp_sk_") and key_store is not None:
            tid_str, _owner = authenticate_actor_or_api_key(
                uow_factory,
                run,
                token_parser,
                authorization,
                api_key_store=key_store,
                required_scope="billing:read",
            )
            rec = key_store.verify(credential, required_scope="billing:read")
            allowed_from_key = {rec.project_id} if rec and rec.project_id else None

            def _load_key() -> dict[str, Any]:
                try:
                    tid_uuid = UUID(tid_str)
                except ValueError:
                    with uow_factory() as u:
                        row = u.conn.execute(
                            "SELECT id FROM control.tenants ORDER BY id ASC LIMIT 1"
                        ).fetchone()
                    if row is None:
                        start, end = _month_bounds(target_month)
                        return {
                            "month": target_month,
                            "period_start": start.isoformat(),
                            "period_end": end.isoformat(),
                            "tenant_id": tid_str,
                            "totals": {
                                "projects": 0,
                                "settled_attempts": 0,
                                "settled_gpu_ms": 0,
                                "settled_gpu_hours": 0.0,
                                "charged_microcredits": 0,
                                "granted_microcredits": 0,
                                "unknown_hold_microcredits": 0,
                            },
                            "items": [],
                        }
                    tid_uuid = UUID(str(row["id"]))
                return generate_monthly_chargeback(
                    uow_factory,
                    tenant_id=tid_uuid,
                    month=target_month,
                    allowed_project_ids=allowed_from_key,
                )

            report = run(_load_key)
        else:

            def _load() -> dict[str, Any]:
                with uow_factory() as u:
                    actor = u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())
                    allowed: set[str] | None = None
                    try:
                        u.identity.require_admin(actor)
                    except Exception:
                        allowed = {str(p["id"]) for p in u.identity.projects(actor)}
                    tid = actor.tenant_id
                return generate_monthly_chargeback(
                    uow_factory, tenant_id=tid, month=target_month, allowed_project_ids=allowed
                )

            report = run(_load)
        if fmt == "csv":
            csv_body = format_chargeback_csv(report)
            return PlainTextResponse(
                csv_body,
                media_type="text/csv; charset=utf-8",
                headers={
                    "Content-Disposition": f'attachment; filename="gpu-platform-chargeback-{target_month}.csv"'
                },
            )
        return JSONResponse(report)
