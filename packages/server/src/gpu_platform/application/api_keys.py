"""Scoped API Keys (gp_sk_...) with durable SHA-256 storage, rotation, revocation, and operator CIDR guard."""

from __future__ import annotations

import hashlib
import ipaddress
import os
import secrets
import threading
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

VALID_SCOPES = frozenset(
    {
        "inference:only",
        "workloads:submit",
        "workspaces:launch",
        "billing:read",
        "fleet:read",
        "blueprints:read",
        "monitoring:read",
        "calendar:book",
        "artifacts:read",
        "artifacts:write",
        "telemetry:read",
        "telemetry:write",
        "sweeps:manage",
        "approvals:manage",
        "compliance:read",
        "ops:admin",
        "*",
    }
)

_NS_KEYS = "api_keys"
_NS_HASH_INDEX = "api_keys_by_hash"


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
    rpm_limit: int = 0
    tpm_limit: int = 0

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
            "rpm_limit": self.rpm_limit,
            "tpm_limit": self.tpm_limit,
        }

    def to_storage(self) -> dict[str, Any]:
        data = asdict(self)
        data["scopes"] = list(self.scopes)
        return data

    @classmethod
    def from_storage(cls, data: dict[str, Any]) -> ScopedApiKeyRecord:
        return cls(
            id=str(data["id"]),
            tenant_id=str(data["tenant_id"]),
            owner_id=str(data["owner_id"]),
            name=str(data["name"]),
            prefix=str(data["prefix"]),
            key_hash=str(data["key_hash"]),
            scopes=tuple(str(s) for s in data.get("scopes", [])),
            project_id=str(data["project_id"]) if data.get("project_id") else None,
            created_at=str(data["created_at"]),
            expires_at=str(data["expires_at"]),
            revoked=bool(data.get("revoked", False)),
            revoked_at=str(data["revoked_at"]) if data.get("revoked_at") else None,
            rpm_limit=int(data.get("rpm_limit", 0)),
            tpm_limit=int(data.get("tpm_limit", 0)),
        )


class ScopedApiKeyStore:
    """Durable SHA-256-hashed scoped API key manager (plaintext returned once at creation)."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    @property
    def backend_name(self) -> str:
        return self._store.backend_name

    def create(
        self,
        *,
        tenant_id: str,
        owner_id: str,
        name: str,
        scopes: list[str],
        project_id: str | None = None,
        ttl_days: int = 30,
        rpm_limit: int = 0,
        tpm_limit: int = 0,
    ) -> tuple[ScopedApiKeyRecord, str]:
        if not name.strip():
            raise ValueError("API key name is required")
        norm_scopes = tuple(sorted({s.strip() for s in scopes if s.strip()}))
        if not norm_scopes or any(s not in VALID_SCOPES for s in norm_scopes):
            raise ValueError(f"Invalid scopes {norm_scopes}; allowed: {sorted(VALID_SCOPES)}")
        if not (1 <= ttl_days <= 365):
            raise ValueError("ttl_days must be between 1 and 365")
        if rpm_limit < 0 or tpm_limit < 0:
            raise ValueError("rpm_limit and tpm_limit must be non-negative")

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
            rpm_limit=int(rpm_limit),
            tpm_limit=int(tpm_limit),
        )
        with self._lock:
            self._store.put(_NS_KEYS, rec.id, rec.to_storage(), tenant_id=rec.tenant_id)
            self._store.put(_NS_HASH_INDEX, key_hash, {"id": rec.id}, tenant_id=rec.tenant_id)
        return rec, raw_secret

    def verify(
        self,
        raw_token: str,
        *,
        required_scope: str | None = None,
        project_id: str | None = None,
        now: datetime | None = None,
    ) -> ScopedApiKeyRecord | None:
        if not raw_token.startswith("gp_sk_"):
            return None
        digest = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        idx = self._store.get(_NS_HASH_INDEX, digest)
        if idx is None or not idx.get("id"):
            return None
        raw_rec = self._store.get(_NS_KEYS, str(idx["id"]))
        if raw_rec is None:
            return None
        rec = ScopedApiKeyRecord.from_storage(raw_rec)
        if rec.revoked:
            return None
        ts = datetime.now(UTC) if now is None else now
        if datetime.fromisoformat(rec.expires_at) <= ts:
            return None
        if required_scope and "*" not in rec.scopes and required_scope not in rec.scopes:
            return None
        if rec.project_id is not None and project_id is not None and rec.project_id != project_id:
            return None
        return rec

    def list_for_tenant(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_KEYS, tenant_id=tenant_id)
        items = [ScopedApiKeyRecord.from_storage(r).public_dict() for r in rows]
        return sorted(items, key=lambda x: x["created_at"], reverse=True)

    def revoke(self, key_id: str, *, tenant_id: str) -> ScopedApiKeyRecord | None:
        with self._lock:
            raw_rec = self._store.get(_NS_KEYS, key_id)
            if raw_rec is None:
                return None
            rec = ScopedApiKeyRecord.from_storage(raw_rec)
            if rec.tenant_id != tenant_id:
                return None
            rec.revoked = True
            rec.revoked_at = datetime.now(UTC).isoformat()
            self._store.put(_NS_KEYS, rec.id, rec.to_storage(), tenant_id=rec.tenant_id)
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
            rpm_limit=old.rpm_limit,
            tpm_limit=old.tpm_limit,
        )


def is_ip_in_allowlist(client_ip: str | None, *, cidrs_csv: str | None = None) -> bool:
    """Validate peer IP against optional comma-separated CIDR allowlist."""
    if cidrs_csv is not None:
        raw = cidrs_csv.strip()
    else:
        raw = (
            os.environ.get("GPU_PLATFORM_ADMIN_ALLOWED_CIDRS", "").strip()
            or os.environ.get("GPU_PLATFORM_OPERATOR_IP_ALLOWLIST", "").strip()
        )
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
    state_store: PlatformStateStore | None = None,
) -> ScopedApiKeyStore:
    mgr = store if store is not None else ScopedApiKeyStore(state_store=state_store)
    app.state.api_key_store = mgr

    def _auth_caller(authorization: str | None) -> tuple[str, str, set[str], bool]:
        """Return (tenant_id, owner_id, effective_scopes, is_admin).

        - Admins (OIDC/core actors or keys with '*' / 'ops:admin') manage all tenant keys.
        - Logged-in local users (Researcher, TeamLead, InferenceAppDev, etc.) may self-issue,
          list, rotate, and revoke THEIR OWN API keys strictly within their role's scopes
          (zero privilege escalation).
        - Non-admin machine API keys cannot mint new keys (403).
        """
        credential = token_parser(authorization)
        if credential.startswith("gp_sk_"):
            rec = mgr.verify(credential, required_scope=None)
            if rec is None:
                from gpu_platform.domain.models import Problem

                raise Problem("Forbidden", 403, "API key is invalid, revoked, or expired")
            scopes = set(rec.scopes)
            is_admin = "*" in scopes or "ops:admin" in scopes
            if is_admin:
                return rec.tenant_id, rec.owner_id, scopes, True
            user_mgr = getattr(app.state, "user_account_manager", None)
            user_prof = (
                user_mgr.lookup_session_user(raw_token=credential, tenant_id=rec.tenant_id)
                if user_mgr is not None and hasattr(user_mgr, "lookup_session_user")
                else None
            )
            if user_prof is not None:
                return rec.tenant_id, rec.owner_id, set(user_prof.get("scopes") or scopes), False
            from gpu_platform.domain.models import Problem

            raise Problem(
                "Forbidden", 403, "API key lacks required 'ops:admin' scope or user session"
            )

        def _check() -> tuple[str, str, set[str], bool]:
            with uow_factory() as u:
                actor = u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())
                return str(actor.tenant_id), str(actor.id), {"*"}, True

        return run(_check)

    @app.post("/api/v1/api-keys", include_in_schema=False)
    async def create_api_key(request: Request, authorization: str | None = Header(default=None)):
        tid, owner, caller_scopes, is_admin = _auth_caller(authorization)
        try:
            body = await request.json()
            raw_scopes = body.get("scopes")
            if raw_scopes is None:
                req_scopes = (
                    ["inference:only"]
                    if is_admin
                    else sorted(s for s in caller_scopes if s not in {"*", "ops:admin"})
                    or ["monitoring:read"]
                )
            else:
                req_scopes = [str(s).strip() for s in raw_scopes if str(s).strip()]
            if not is_admin:
                forbidden = [
                    s for s in req_scopes if s in {"*", "ops:admin"} or s not in caller_scopes
                ]
                if forbidden:
                    return JSONResponse(
                        {
                            "error": {
                                "code": "PrivilegeEscalationDenied",
                                "message": f"Requested scopes exceed your role permissions: {', '.join(forbidden)}",
                                "allowed_scopes": sorted(caller_scopes),
                            }
                        },
                        status_code=403,
                    )
            rec, plaintext = mgr.create(
                tenant_id=tid,
                owner_id=owner,
                name=str(body.get("name", "")),
                scopes=req_scopes,
                project_id=str(body["project_id"]) if body.get("project_id") else None,
                ttl_days=int(body.get("ttl_days", 30)),
                rpm_limit=int(body.get("rpm_limit", 0)),
                tpm_limit=int(body.get("tpm_limit", 0)),
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse({**rec.public_dict(), "api_key": plaintext}, status_code=201)

    @app.get("/api/v1/api-keys", include_in_schema=False)
    def list_api_keys(authorization: str | None = Header(default=None)):
        tid, owner, _caller_scopes, is_admin = _auth_caller(authorization)
        items = mgr.list_for_tenant(tid)
        if not is_admin:
            items = [
                it
                for it in items
                if it.get("owner_id") == owner
                and not str(it.get("name", "")).startswith("session:")
            ]
        return JSONResponse({"items": items, "backend": mgr.backend_name})

    @app.post("/api/v1/api-keys/{key_id}/rotate", include_in_schema=False)
    def rotate_api_key(key_id: str, authorization: str | None = Header(default=None)):
        tid, owner, _caller_scopes, is_admin = _auth_caller(authorization)
        if not is_admin:
            existing = next((it for it in mgr.list_for_tenant(tid) if it.get("id") == key_id), None)
            if existing is not None and existing.get("owner_id") != owner:
                return JSONResponse(
                    {
                        "error": {
                            "code": "Forbidden",
                            "message": "Cannot rotate another user's API key",
                        }
                    },
                    status_code=403,
                )
        rotated = mgr.rotate(key_id, tenant_id=tid)
        if rotated is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "API key not found"}}, status_code=404
            )
        rec, plaintext = rotated
        return JSONResponse({**rec.public_dict(), "api_key": plaintext})

    @app.post("/api/v1/api-keys/{key_id}/revoke", include_in_schema=False)
    @app.delete("/api/v1/api-keys/{key_id}", include_in_schema=False)
    def revoke_api_key(key_id: str, authorization: str | None = Header(default=None)):
        tid, owner, _caller_scopes, is_admin = _auth_caller(authorization)
        if not is_admin:
            existing = next((it for it in mgr.list_for_tenant(tid) if it.get("id") == key_id), None)
            if existing is not None and existing.get("owner_id") != owner:
                return JSONResponse(
                    {
                        "error": {
                            "code": "Forbidden",
                            "message": "Cannot revoke another user's API key",
                        }
                    },
                    status_code=403,
                )
        rec = mgr.revoke(key_id, tenant_id=tid)
        if rec is None:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "API key not found"}}, status_code=404
            )
        return JSONResponse(rec.public_dict())

    return mgr
