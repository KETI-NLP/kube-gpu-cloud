"""Tamper-evident hash-chained audit export and SIEM webhook/NDJSON forwarder."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import urllib.request
from typing import Any

from fastapi import Header, Query
from fastapi.responses import JSONResponse, PlainTextResponse

GENESIS_HASH = "0" * 64


def canonical_audit_chain(rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], str]:
    """Attach a deterministic SHA-256 tamper-evident hash chain across audit rows."""
    prev = GENESIS_HASH
    chained: list[dict[str, Any]] = []
    for row in rows:
        body = {
            "id": str(row.get("id", "")),
            "tenant_id": str(row.get("tenant_id", "")),
            "project_id": str(row.get("project_id", "")) if row.get("project_id") else None,
            "actor_id": str(row.get("actor_id", "")) if row.get("actor_id") else None,
            "action": str(row.get("action", "")),
            "target_id": str(row.get("target_id", "")) if row.get("target_id") else None,
            "detail": row.get("detail"),
            "created_at": (
                row["created_at"].isoformat()
                if hasattr(row.get("created_at"), "isoformat")
                else str(row.get("created_at", ""))
            ),
        }
        material = json.dumps(
            {"prev_hash": prev, "event": body}, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        digest = hashlib.sha256(material).hexdigest()
        chained.append({"prev_hash": prev, "event_hash": digest, "event": body})
        prev = digest
    return chained, prev


def verify_audit_chain(records: list[dict[str, Any]]) -> tuple[bool, str]:
    """Verify every link in an exported hash-chained audit bundle."""
    prev = GENESIS_HASH
    for idx, rec in enumerate(records):
        if rec.get("prev_hash") != prev:
            return False, f"prev_hash mismatch at index {idx}"
        material = json.dumps(
            {"prev_hash": prev, "event": rec.get("event")}, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        expected = hashlib.sha256(material).hexdigest()
        if not hmac.compare_digest(str(rec.get("event_hash", "")), expected):
            return False, f"event_hash mismatch at index {idx}"
        prev = expected
    return True, prev


def deliver_siem_batch(
    records: list[dict[str, Any]],
    *,
    sink_url: str | None = None,
    sink_token: str | None = None,
    hmac_secret: str | None = None,
    sink_file: str | None = None,
    timeout_seconds: float = 5.0,
) -> dict[str, Any]:
    """Deliver hash-chained audit records to a SIEM webhook and/or append-only NDJSON file."""
    url = (
        sink_url if sink_url is not None else os.environ.get("GPU_PLATFORM_AUDIT_SINK_URL", "")
    ).strip()
    token = (
        sink_token
        if sink_token is not None
        else os.environ.get("GPU_PLATFORM_AUDIT_SINK_TOKEN", "")
    ).strip()
    secret = (
        hmac_secret
        if hmac_secret is not None
        else os.environ.get("GPU_PLATFORM_AUDIT_SINK_HMAC_SECRET", "")
    ).strip()
    file_path = (
        sink_file if sink_file is not None else os.environ.get("GPU_PLATFORM_AUDIT_SINK_FILE", "")
    ).strip()

    ndjson = "".join(json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n" for r in records)
    raw = ndjson.encode("utf-8")
    sig = hmac.new(secret.encode("utf-8"), raw, hashlib.sha256).hexdigest() if secret else ""

    result: dict[str, Any] = {
        "count": len(records),
        "chain_head_sha256": records[-1]["event_hash"] if records else GENESIS_HASH,
        "delivered_webhook": False,
        "delivered_file": False,
    }
    if file_path:
        with open(file_path, "ab") as fh:
            fh.write(raw)
            fh.flush()
            os.fsync(fh.fileno())
        result["delivered_file"] = True
    if url:
        headers = {"Content-Type": "application/x-ndjson"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        if sig:
            headers["X-GPU-Platform-Signature-256"] = f"sha256={sig}"
        req = urllib.request.Request(url, data=raw, method="POST", headers=headers)
        with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
            result["webhook_status"] = resp.status
            result["delivered_webhook"] = 200 <= resp.status < 300
    return result


def fetch_audit_rows(uow_factory, *, tenant_id: str, limit: int = 500) -> list[dict[str, Any]]:
    with uow_factory() as u:
        rows = u.conn.execute(
            """
            SELECT id, tenant_id, project_id, actor_id, action, target_id, detail, created_at
            FROM control.audit
            WHERE tenant_id = %s
            ORDER BY created_at ASC, id ASC
            LIMIT %s
            """,
            (tenant_id, limit),
        ).fetchall()
    return [dict(r) for r in rows]


def register_audit_export_route(app, service, uow_factory, run, token_parser) -> None:
    @app.get("/api/v1/audit/export", include_in_schema=False)
    def export_audit_chain(
        limit: int = Query(default=200, ge=1, le=5000),
        fmt: str = Query(default="json", pattern="^(json|ndjson)$"),
        authorization: str | None = Header(default=None),
    ):
        """Operator/admin-only tamper-evident hash-chained audit export for compliance / SIEM."""
        credential = token_parser(authorization)

        def _load() -> list[dict[str, Any]]:
            with uow_factory() as u:
                actor = u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())
                u.identity.require_admin(actor)
                rows = u.conn.execute(
                    """
                    SELECT id, tenant_id, project_id, actor_id, action, target_id, detail, created_at
                    FROM control.audit
                    WHERE tenant_id = %s
                    ORDER BY created_at ASC, id ASC
                    LIMIT %s
                    """,
                    (str(actor.tenant_id), limit),
                ).fetchall()
                return [dict(r) for r in rows]

        rows = run(_load)
        chained, head = canonical_audit_chain(rows)
        if fmt == "ndjson":
            body = "".join(
                json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n" for r in chained
            )
            return PlainTextResponse(
                body,
                media_type="application/x-ndjson",
                headers={"X-Audit-Chain-Head": head},
            )
        return JSONResponse(
            {"count": len(chained), "chain_head_sha256": head, "records": chained},
            headers={"X-Audit-Chain-Head": head},
        )
