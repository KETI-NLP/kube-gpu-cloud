"""Scoped API Keys (gp_sk_...) with SHA-256 storage, rotation, revocation, and operator CIDR guard."""

from __future__ import annotations

import hashlib
import ipaddress
import os
import secrets
import threading
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

VALID_SCOPES = frozenset(
    {
        "inference:only",
        "workloads:submit",
        "workspaces:launch",
        "billing:read",
        "fleet:read",
        "*",
    }
)


@dataclass
class ScopedApiKeyRecord:
    id: str
    tenant_id: str
    owner_id: str
    name: str
    prefix: str
    key_hash: str
    scopes: tuple[str, ...]
    project_id: str | None
    created_at: str
    expires_at: str
    revoked: bool = False
    revoked_at: str | None = None

    def public_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "tenant_id": self.tenant_id,
            "owner_id": self.owner_id,
            "name": self.name,
            "prefix": self.prefix,
            "scopes": list(self.scopes),
            "project_id": self.project_id,
            "created_at": self.created_at,
            "expires_at": self.expires_at,
            "revoked": self.revoked,
            "revoked_at": self.revoked_at,
        }


class ScopedApiKeyStore:
    """In-memory SHA-256-hashed scoped API key manager (plaintext returned once at creation)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._by_id: dict[str, ScopedApiKeyRecord] = {}
        self._by_hash: dict[str, str] = {}

    def create(
        self,
        *,
        tenant_id: str,
        owner_id: str,
        name: str,
        scopes: list[str],
        project_id: str | None = None,
        ttl_days: int = 30,
    ) -> tuple[ScopedApiKeyRecord, str]:
        if not name.strip():
            raise ValueError("API key name is required")
        norm_scopes = tuple(sorted({s.strip() for s in scopes if s.strip()}))
        if not norm_scopes or any(s not in VALID_SCOPES for s in norm_scopes):
            raise ValueError(f"Invalid scopes {norm_scopes}; allowed: {sorted(VALID_SCOPES)}")
        if not (1 <= ttl_days <= 365):
            raise ValueError("ttl_days must be between 1 and 365")

        raw_secret = f"gp_sk_{secrets.token_hex(24)}"
        key_hash = hashlib.sha256(raw_secret.encode("utf-8")).hexdigest()
        now = datetime.now(UTC)
        rec = ScopedApiKeyRecord(
            id=str(uuid4()),
            tenant_id=tenant_id,
            owner_id=owner_id,
            name=name.strip(),
            prefix=raw_secret[:14],
            key_hash=key_hash,
            scopes=norm_scopes,
            project_id=project_id,
            created_at=now.isoformat(),
            expires_at=(now + timedelta(days=ttl_days)).isoformat(),
        )
        with self._lock:
            self._by_id[rec.id] = rec
            self._by_hash[key_hash] = rec.id
        return rec, raw_secret

    def verify(
        self,
        raw_token: str,
        *,
        required_scope: str,
        project_id: str | None = None,
        now: datetime | None = None,
    ) -> ScopedApiKeyRecord | None:
        if not raw_token.startswith("gp_sk_"):
            return None
        digest = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        with self._lock:
            kid = self._by_hash.get(digest)
            rec = self._by_id.get(kid) if kid else None
        if rec is None or rec.revoked:
            return None
        ts = datetime.now(UTC) if now is None else now
        if datetime.fromisoformat(rec.expires_at) <= ts:
            return None
        if "*" not in rec.scopes and required_scope not in rec.scopes:
            return None
        if rec.project_id is not None and project_id is not None and rec.project_id != project_id:
            return None
        return rec

    def list_for_tenant(self, tenant_id: str) -> list[dict[str, Any]]:
        with self._lock:
            items = [r.public_dict() for r in self._by_id.values() if r.tenant_id == tenant_id]
        return sorted(items, key=lambda x: x["created_at"], reverse=True)

    def revoke(self, key_id: str, *, tenant_id: str) -> ScopedApiKeyRecord | None:
        with self._lock:
            rec = self._by_id.get(key_id)
            if rec is None or rec.tenant_id != tenant_id:
                return None
            rec.revoked = True
            rec.revoked_at = datetime.now(UTC).isoformat()
            return rec

    def rotate(
        self, key_id: str, *, tenant_id: str, ttl_days: int = 30
    ) -> tuple[ScopedApiKeyRecord, str] | None:
        old = self.revoke(key_id, tenant_id=tenant_id)
        if old is None:
            return None
        return self.create(
            tenant_id=old.tenant_id,
            owner_id=old.owner_id,
            name=old.name,
            scopes=list(old.scopes),
            project_id=old.project_id,
            ttl_days=ttl_days,
        )


def is_ip_in_allowlist(client_ip: str | None, *, cidrs_csv: str | None = None) -> bool:
    """Validate peer IP against optional comma-separated CIDR allowlist."""
    raw = (
        cidrs_csv
        if cidrs_csv is not None
        else os.environ.get("GPU_PLATFORM_ADMIN_ALLOWED_CIDRS", "")
    ).strip()
    if not raw:
        return True
    if not client_ip:
        return False
    try:
        addr = ipaddress.ip_address(client_ip)
    except ValueError:
        return False
    for part in raw.split(","):
        spec = part.strip()
        if not spec:
            continue
        try:
            if addr in ipaddress.ip_network(spec, strict=False):
                return True
        except ValueError:
            continue
    return False


def register_api_key_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    store: ScopedApiKeyStore | None = None,
) -> ScopedApiKeyStore:
    mgr = store if store is not None else ScopedApiKeyStore()
    app.state.api_key_store = mgr

    def _auth_actor(authorization: str | None) -> tuple[str, str]:
        credential = token_parser(authorization)

        def _check() -> tuple[str, str]:
            with uow_factory() as u:
                actor = u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())
                return str(actor.tenant_id), str(actor.id)

        return run(_check)

    @app.post("/api/v1/api-keys", include_in_schema=False)
    async def create_api_key(request: Request, authorization: str | None = Header(default=None)):
        tid, owner = _auth_actor(authorization)
        try:
            body = await request.json()
            rec, plaintext = mgr.create(
                tenant_id=tid,
                owner_id=owner,
                name=str(body.get("name", "")),
                scopes=[str(s) for s in (body.get("scopes") or ["inference:only"])],
                project_id=str(body["project_id"]) if body.get("project_id") else None,
                ttl_days=int(body.get("ttl_days", 30)),
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse({**rec.public_dict(), "api_key": plaintext}, status_code=201)

    @app.get("/api/v1/api-keys", include_in_schema=False)
    def list_api_keys(authorization: str | None = Header(default=None)):
        tid, _owner = _auth_actor(authorization)
        return JSONResponse({"items": mgr.list_for_tenant(tid)})

    @app.post("/api/v1/api-keys/{key_id}/rotate", include_in_schema=False)
    def rotate_api_key(key_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = _auth_actor(authorization)
        rotated = mgr.rotate(key_id, tenant_id=tid)
        if rotated is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "API key not found"}}, status_code=404
            )
        rec, plaintext = rotated
        return JSONResponse({**rec.public_dict(), "api_key": plaintext})

    @app.post("/api/v1/api-keys/{key_id}/revoke", include_in_schema=False)
    def revoke_api_key(key_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = _auth_actor(authorization)
        rec = mgr.revoke(key_id, tenant_id=tid)
        if rec is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "API key not found"}}, status_code=404
            )
        return JSONResponse(rec.public_dict())

    return mgr
