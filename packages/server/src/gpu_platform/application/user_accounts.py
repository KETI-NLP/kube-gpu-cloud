"""v4.1.0 Local User Accounts, PBKDF2 Authentication, Role-Scoped Sessions & IAM Sync.

Provides enterprise-grade user authentication and RBAC management usable in both OIDC and
air-gapped on-premise deployments without touching core SQL migrations 001..068:
- Salted PBKDF2-HMAC-SHA256 password hashing (120,000 iterations, constant-time verify).
- Role-to-scope mapping aligned with the 7 preset IAM Managed Roles.
- Session tokens issued through `ScopedApiKeyStore` so all 240+ platform APIs enforce
  exact least-privilege scopes automatically, with instant revocation on logout/suspend.
- Automatic IAM binding synchronization with `IamPolicyManager`.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import threading
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_USERS = "v4_1_users"
_NS_USER_INDEX = "v4_1_users_by_username"
_NS_USER_SESSIONS = "v4_1_user_sessions"

_PBKDF2_ITERATIONS = 120_000

ROLE_SCOPE_MAP: dict[str, list[str]] = {
    "PlatformSuperAdmin": ["*"],
    "ClusterOpsAdmin": [
        "ops:admin",
        "monitoring:read",
        "telemetry:read",
        "telemetry:write",
        "fleet:read",
        "compliance:read",
        "blueprints:read",
    ],
    "TeamLead": [
        "approvals:manage",
        "workloads:submit",
        "workspaces:launch",
        "calendar:book",
        "monitoring:read",
        "billing:read",
        "blueprints:read",
        "artifacts:read",
        "artifacts:write",
        "sweeps:manage",
        "inference:only",
    ],
    "SeniorResearcher": [
        "workloads:submit",
        "workspaces:launch",
        "calendar:book",
        "monitoring:read",
        "blueprints:read",
        "artifacts:read",
        "artifacts:write",
        "sweeps:manage",
        "telemetry:read",
        "telemetry:write",
        "inference:only",
    ],
    "Researcher": [
        "workloads:submit",
        "workspaces:launch",
        "monitoring:read",
        "blueprints:read",
        "artifacts:read",
        "telemetry:read",
        "inference:only",
    ],
    "InferenceAppDev": [
        "inference:only",
        "monitoring:read",
        "blueprints:read",
        "artifacts:read",
    ],
    "FinOpsAuditor": [
        "billing:read",
        "monitoring:read",
        "compliance:read",
        "fleet:read",
        "telemetry:read",
    ],
    "Viewer": [
        "monitoring:read",
        "telemetry:read",
        "blueprints:read",
    ],
}

_PRESET_ROLE_IAM_ID: dict[str, str] = {
    "PlatformSuperAdmin": "platform_super_admin",
    "ClusterOpsAdmin": "cluster_ops_admin",
    "TeamLead": "team_lead",
    "SeniorResearcher": "senior_researcher",
    "Researcher": "researcher",
    "InferenceAppDev": "inference_app_dev",
    "FinOpsAuditor": "finops_auditor",
    "Viewer": "finops_auditor",
}


def _hash_password(password: str) -> tuple[str, str]:
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PBKDF2_ITERATIONS)
    return base64.b64encode(salt).decode("ascii"), base64.b64encode(dk).decode("ascii")


def _verify_password(password: str, salt_b64: str, hash_b64: str) -> bool:
    try:
        salt = base64.b64decode(salt_b64.encode("ascii"))
        expected = base64.b64decode(hash_b64.encode("ascii"))
    except Exception:
        return False
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, _PBKDF2_ITERATIONS)
    return hmac.compare_digest(actual, expected)


def _normalize_allowed_clusters(raw: Any) -> list[str]:
    if raw is None:
        return []
    if isinstance(raw, str):
        items = [x.strip() for x in raw.split(",") if x.strip()]
    elif isinstance(raw, list):
        items = [str(x).strip() for x in raw if str(x).strip()]
    else:
        raise ValueError("allowed_clusters must be a list of cluster IDs or comma-separated string")
    dedup: list[str] = []
    for x in items:
        if x not in dedup:
            dedup.append(x)
    return dedup


def _normalize_cluster_roles(raw: Any) -> dict[str, str]:
    if raw is None:
        return {}
    if not isinstance(raw, dict):
        raise ValueError("cluster_roles must be a map of {cluster_id: role_name}")
    out: dict[str, str] = {}
    for cid_raw, r_raw in raw.items():
        cid = str(cid_raw).strip()
        rname = str(r_raw).strip()
        if not cid or not rname:
            continue
        if rname not in ROLE_SCOPE_MAP and rname not in {"Deny", "None"}:
            raise ValueError(
                f"Unknown cluster role '{rname}' for cluster '{cid}'. "
                f"Allowed: {', '.join(sorted(ROLE_SCOPE_MAP))}, Deny"
            )
        out[cid] = rname
    return out


def _public_user(rec: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": rec["id"],
        "tenant_id": rec["tenant_id"],
        "username": rec["username"],
        "display_name": rec.get("display_name") or rec["username"],
        "email": rec.get("email") or "",
        "role": rec["role"],
        "scopes": list(ROLE_SCOPE_MAP.get(rec["role"], ["monitoring:read"])),
        "team_id": rec.get("team_id") or "default",
        "guardrail_id": rec.get("guardrail_id") or None,
        "monthly_budget_microcredits": int(rec.get("monthly_budget_microcredits", 0)),
        "allowed_clusters": list(rec.get("allowed_clusters") or []),
        "cluster_roles": dict(rec.get("cluster_roles") or {}),
        "status": rec.get("status") or "Active",
        "created_at": rec.get("created_at"),
        "updated_at": rec.get("updated_at"),
        "last_login_at": rec.get("last_login_at"),
    }


class UserAccountManager:
    """Durable multi-tenant local user directory, PBKDF2 authentication & role-scoped session issuer."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    def has_any_users(self) -> bool:
        return len(self._store.list(_NS_USERS)) > 0

    def _sync_iam_binding(self, iam_mgr, tenant_id: str, username: str, role: str) -> None:
        if iam_mgr is None:
            return
        iam_role = _PRESET_ROLE_IAM_ID.get(role, "researcher")
        try:
            iam_mgr.set_binding(
                tenant_id=tenant_id,
                principal=f"user:{username}",
                preset_roles=[iam_role],
                custom_policy_ids=[],
                boundary_policy_id=None,
            )
        except Exception:
            pass

    def create_user(
        self,
        *,
        tenant_id: str,
        username: str,
        password: str,
        display_name: str = "",
        email: str = "",
        role: str = "Researcher",
        team_id: str = "default",
        guardrail_id: str | None = None,
        monthly_budget_microcredits: int = 0,
        allowed_clusters: list[str] | None = None,
        cluster_roles: dict[str, str] | None = None,
        iam_manager=None,
    ) -> dict[str, Any]:
        uname = username.strip().lower()
        if len(uname) < 3 or not all(c.isalnum() or c in "._-@" for c in uname):
            raise ValueError("username must be >= 3 chars (alphanumeric, ., _, -, @)")
        if len(password) < 8:
            raise ValueError("password must be at least 8 characters")
        clean_role = role.strip() or "Researcher"
        if clean_role not in ROLE_SCOPE_MAP:
            raise ValueError(
                f"Unknown role '{clean_role}'. Allowed: {', '.join(sorted(ROLE_SCOPE_MAP))}"
            )

        clean_clusters = _normalize_allowed_clusters(allowed_clusters)
        clean_cluster_roles = _normalize_cluster_roles(cluster_roles)

        with self._lock:
            existing_idx = self._store.get(_NS_USER_INDEX, uname)
            if existing_idx is not None:
                raise ValueError(f"User '{uname}' already exists")

            salt_b64, hash_b64 = _hash_password(password)
            uid = f"usr_{uuid4().hex[:12]}"
            now_iso = datetime.now(UTC).isoformat()
            rec: dict[str, Any] = {
                "id": uid,
                "tenant_id": tenant_id,
                "username": uname,
                "display_name": display_name.strip() or uname,
                "email": email.strip(),
                "role": clean_role,
                "team_id": team_id.strip() or "default",
                "guardrail_id": (guardrail_id or "").strip() or None,
                "monthly_budget_microcredits": max(0, int(monthly_budget_microcredits or 0)),
                "allowed_clusters": clean_clusters,
                "cluster_roles": clean_cluster_roles,
                "status": "Active",
                "password_salt": salt_b64,
                "password_hash": hash_b64,
                "created_at": now_iso,
                "updated_at": now_iso,
                "last_login_at": None,
            }
            self._store.put(_NS_USERS, uid, rec, tenant_id=tenant_id)
            self._store.put(
                _NS_USER_INDEX,
                uname,
                {"user_id": uid, "tenant_id": tenant_id, "username": uname},
                tenant_id=tenant_id,
            )

        self._sync_iam_binding(iam_manager, tenant_id, uname, clean_role)
        return _public_user(rec)

    def bootstrap_first_admin(
        self,
        *,
        username: str,
        password: str,
        display_name: str = "Platform Administrator",
        email: str = "",
        tenant_id: str | None = None,
        api_key_store=None,
        iam_manager=None,
        metrics_registry=None,
    ) -> dict[str, Any]:
        with self._lock:
            if self.has_any_users():
                raise RuntimeError("Local admin already initialized")
        tid = (tenant_id or "").strip() or f"org-{uuid4().hex[:8]}"
        user = self.create_user(
            tenant_id=tid,
            username=username,
            password=password,
            display_name=display_name,
            email=email,
            role="PlatformSuperAdmin",
            team_id="platform-admin",
            iam_manager=iam_manager,
        )
        return self.login(
            username=user["username"],
            password=password,
            api_key_store=api_key_store,
            metrics_registry=metrics_registry,
        )

    def login(
        self,
        *,
        username: str,
        password: str,
        api_key_store=None,
        metrics_registry=None,
    ) -> dict[str, Any]:
        uname = username.strip().lower()
        idx = self._store.get(_NS_USER_INDEX, uname)
        if idx is None:
            raise PermissionError("Invalid username or password")
        rec = self._store.get(_NS_USERS, str(idx["user_id"]))
        if rec is None or not _verify_password(
            password, str(rec.get("password_salt", "")), str(rec.get("password_hash", ""))
        ):
            raise PermissionError("Invalid username or password")
        if rec.get("status") != "Active":
            raise PermissionError(f"User account '{uname}' is suspended")

        scopes = list(ROLE_SCOPE_MAP.get(str(rec["role"]), ["monitoring:read"]))
        if api_key_store is None:
            raise RuntimeError("ScopedApiKeyStore unavailable")

        key_rec, plaintext = api_key_store.create(
            tenant_id=str(rec["tenant_id"]),
            owner_id=f"user:{uname}",
            name=f"console-session:{uname}",
            scopes=scopes,
            ttl_days=1,
        )
        sess_id = f"sess_{uuid4().hex[:14]}"
        now_iso = datetime.now(UTC).isoformat()
        sess = {
            "id": sess_id,
            "tenant_id": str(rec["tenant_id"]),
            "user_id": str(rec["id"]),
            "username": uname,
            "role": str(rec["role"]),
            "api_key_id": key_rec.id,
            "api_key_hash": key_rec.key_hash,
            "created_at": now_iso,
            "revoked": False,
        }
        with self._lock:
            rec["last_login_at"] = now_iso
            rec["updated_at"] = now_iso
            self._store.put(_NS_USERS, str(rec["id"]), rec, tenant_id=str(rec["tenant_id"]))
            self._store.put(_NS_USER_SESSIONS, sess_id, sess, tenant_id=str(rec["tenant_id"]))
        if metrics_registry is not None and hasattr(metrics_registry, "inc_user_logins"):
            metrics_registry.inc_user_logins()
        return {
            "authenticated": True,
            "token_type": "Bearer",
            "access_token": plaintext,
            "session_id": sess_id,
            "expires_at": key_rec.expires_at,
            "user": _public_user(rec),
        }

    def revoke_user_sessions(self, *, tenant_id: str, user_id: str, api_key_store=None) -> int:
        revoked = 0
        for s in self._store.list(_NS_USER_SESSIONS, tenant_id=tenant_id):
            if s.get("user_id") == user_id and not s.get("revoked"):
                if api_key_store is not None and s.get("api_key_id"):
                    api_key_store.revoke(str(s["api_key_id"]), tenant_id=tenant_id)
                s["revoked"] = True
                self._store.put(_NS_USER_SESSIONS, str(s["id"]), s, tenant_id=tenant_id)
                revoked += 1
        return revoked

    def logout_by_token(self, *, raw_token: str, tenant_id: str, api_key_store=None) -> bool:
        digest = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        for s in self._store.list(_NS_USER_SESSIONS, tenant_id=tenant_id):
            if s.get("api_key_hash") == digest and not s.get("revoked"):
                if api_key_store is not None and s.get("api_key_id"):
                    api_key_store.revoke(str(s["api_key_id"]), tenant_id=tenant_id)
                s["revoked"] = True
                self._store.put(_NS_USER_SESSIONS, str(s["id"]), s, tenant_id=tenant_id)
                return True
        return False

    def lookup_session_user(self, *, raw_token: str, tenant_id: str) -> dict[str, Any] | None:
        digest = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        for s in self._store.list(_NS_USER_SESSIONS, tenant_id=tenant_id):
            if s.get("api_key_hash") == digest and not s.get("revoked"):
                rec = self._store.get(_NS_USERS, str(s["user_id"]))
                if rec is not None and rec.get("tenant_id") == tenant_id:
                    return _public_user(rec)
        return None

    def list_users(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_USERS, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("created_at", "")))
        return [_public_user(r) for r in rows]

    def get_user(self, tenant_id: str, user_id: str) -> dict[str, Any] | None:
        rec = self._store.get(_NS_USERS, user_id)
        if rec is None or str(rec.get("tenant_id", "")) != tenant_id:
            return None
        return _public_user(rec)

    def update_user(
        self,
        *,
        tenant_id: str,
        user_id: str,
        display_name: str | None = None,
        email: str | None = None,
        role: str | None = None,
        team_id: str | None = None,
        guardrail_id: str | None = None,
        monthly_budget_microcredits: int | None = None,
        allowed_clusters: list[str] | None = None,
        cluster_roles: dict[str, str] | None = None,
        status: str | None = None,
        api_key_store=None,
        iam_manager=None,
    ) -> dict[str, Any]:
        with self._lock:
            rec = self._store.get(_NS_USERS, user_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                raise KeyError(f"User '{user_id}' not found")
            if display_name is not None:
                rec["display_name"] = display_name.strip() or rec["username"]
            if email is not None:
                rec["email"] = email.strip()
            if role is not None:
                clean_role = role.strip()
                if clean_role not in ROLE_SCOPE_MAP:
                    raise ValueError(f"Unknown role '{clean_role}'")
                rec["role"] = clean_role
            if team_id is not None:
                rec["team_id"] = team_id.strip() or "default"
            if guardrail_id is not None:
                rec["guardrail_id"] = guardrail_id.strip() or None
            if monthly_budget_microcredits is not None:
                rec["monthly_budget_microcredits"] = max(0, int(monthly_budget_microcredits))
            if allowed_clusters is not None:
                rec["allowed_clusters"] = _normalize_allowed_clusters(allowed_clusters)
            if cluster_roles is not None:
                rec["cluster_roles"] = _normalize_cluster_roles(cluster_roles)
            if status is not None:
                st = status.strip()
                if st not in {"Active", "Suspended"}:
                    raise ValueError("status must be 'Active' or 'Suspended'")
                rec["status"] = st
            rec["updated_at"] = datetime.now(UTC).isoformat()
            self._store.put(_NS_USERS, user_id, rec, tenant_id=tenant_id)

        if rec.get("status") == "Suspended":
            self.revoke_user_sessions(
                tenant_id=tenant_id, user_id=user_id, api_key_store=api_key_store
            )
        if role is not None:
            self._sync_iam_binding(iam_manager, tenant_id, str(rec["username"]), str(rec["role"]))
        return _public_user(rec)

    def reset_password(
        self, *, tenant_id: str, user_id: str, new_password: str, api_key_store=None
    ) -> dict[str, Any]:
        if len(new_password) < 8:
            raise ValueError("new_password must be at least 8 characters")
        with self._lock:
            rec = self._store.get(_NS_USERS, user_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                raise KeyError(f"User '{user_id}' not found")
            salt_b64, hash_b64 = _hash_password(new_password)
            rec["password_salt"] = salt_b64
            rec["password_hash"] = hash_b64
            rec["updated_at"] = datetime.now(UTC).isoformat()
            self._store.put(_NS_USERS, user_id, rec, tenant_id=tenant_id)
        revoked = self.revoke_user_sessions(
            tenant_id=tenant_id, user_id=user_id, api_key_store=api_key_store
        )
        return {"user": _public_user(rec), "sessions_revoked": revoked}

    def change_own_password(
        self,
        *,
        tenant_id: str,
        user_id: str,
        current_password: str,
        new_password: str,
    ) -> dict[str, Any]:
        """Allow any authenticated local user to change their own password after verifying current_password."""
        if len(new_password) < 8:
            raise ValueError("new_password must be at least 8 characters")
        if current_password == new_password:
            raise ValueError("new_password must be different from current_password")
        with self._lock:
            rec = self._store.get(_NS_USERS, user_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                raise KeyError(f"User '{user_id}' not found")
            if not _verify_password(
                current_password, str(rec["password_salt"]), str(rec["password_hash"])
            ):
                raise PermissionError("Current password is incorrect")
            salt_b64, hash_b64 = _hash_password(new_password)
            rec["password_salt"] = salt_b64
            rec["password_hash"] = hash_b64
            rec["updated_at"] = datetime.now(UTC).isoformat()
            self._store.put(_NS_USERS, user_id, rec, tenant_id=tenant_id)
        return {"changed": True, "user": _public_user(rec)}

    def delete_user(
        self, *, tenant_id: str, user_id: str, actor_owner: str = "", api_key_store=None
    ) -> bool:
        with self._lock:
            rec = self._store.get(_NS_USERS, user_id)
            if rec is None or rec.get("tenant_id") != tenant_id:
                return False
            if actor_owner == f"user:{rec['username']}":
                raise ValueError("Cannot delete your own active user account")
            self._store.delete(_NS_USERS, user_id)
            self._store.delete(_NS_USER_INDEX, str(rec["username"]))
        self.revoke_user_sessions(tenant_id=tenant_id, user_id=user_id, api_key_store=api_key_store)
        return True


def register_user_account_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    state_store: PlatformStateStore | None = None,
    metrics_registry=None,
) -> UserAccountManager:
    mgr = UserAccountManager(state_store=state_store)
    app.state.user_account_manager = mgr

    @app.get("/api/v1/auth/status", include_in_schema=False)
    def auth_status_route():
        """Public authentication capability check for the /ui Login Screen."""
        has_users = mgr.has_any_users()
        return {
            "local_auth_enabled": True,
            "has_users": has_users,
            "bootstrap_allowed": not has_users,
            "available_roles": sorted(ROLE_SCOPE_MAP.keys()),
        }

    @app.post("/api/v1/auth/bootstrap-admin", include_in_schema=False)
    async def bootstrap_admin_route(request: Request):
        """One-time setup creating the first PlatformSuperAdmin when zero local users exist."""
        body = await request.json()
        try:
            res = mgr.bootstrap_first_admin(
                username=str(body.get("username", "admin")),
                password=str(body.get("password", "")),
                display_name=str(body.get("display_name", "Platform Administrator")),
                email=str(body.get("email", "")),
                tenant_id=body.get("tenant_id"),
                api_key_store=getattr(app.state, "api_key_store", None),
                iam_manager=getattr(app.state, "iam_policy_manager", None),
                metrics_registry=metrics_registry,
            )
            return JSONResponse(res, status_code=201)
        except RuntimeError as exc:
            return JSONResponse(
                {"error": {"code": "AlreadyInitialized", "message": str(exc)}}, status_code=409
            )
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.post("/api/v1/auth/login", include_in_schema=False)
    async def local_login_route(request: Request):
        """Authenticate with username & password and receive a role-scoped Bearer session token."""
        body = await request.json()
        try:
            return mgr.login(
                username=str(body.get("username", "")),
                password=str(body.get("password", "")),
                api_key_store=getattr(app.state, "api_key_store", None),
                metrics_registry=metrics_registry,
            )
        except PermissionError as exc:
            return JSONResponse(
                {"error": {"code": "Unauthenticated", "message": str(exc)}}, status_code=401
            )

    @app.post("/api/v1/auth/logout", include_in_schema=False)
    def local_logout_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        raw = (
            authorization[7:].strip()
            if authorization and authorization.startswith("Bearer ")
            else ""
        )
        revoked = mgr.logout_by_token(
            raw_token=raw,
            tenant_id=tid,
            api_key_store=getattr(app.state, "api_key_store", None),
        )
        return {"logged_out": True, "session_revoked": revoked}

    @app.post("/api/v1/auth/change-password", include_in_schema=False)
    async def change_own_password_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        """Self-service password change for any logged-in local user (Admin or Researcher)."""
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        raw = (
            authorization[7:].strip()
            if authorization and authorization.startswith("Bearer ")
            else ""
        )
        user_prof = (
            mgr.lookup_session_user(raw_token=raw, tenant_id=tid)
            if raw.startswith("gp_sk_")
            else None
        )
        if user_prof is None:
            return JSONResponse(
                {
                    "error": {
                        "code": "LocalSessionRequired",
                        "message": "Password change is only available for logged-in local user accounts.",
                    }
                },
                status_code=400,
            )
        try:
            body = await request.json()
            res = mgr.change_own_password(
                tenant_id=tid,
                user_id=str(user_prof["id"]),
                current_password=str(body.get("current_password", "")),
                new_password=str(body.get("new_password", "")),
            )
        except PermissionError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidCurrentPassword", "message": str(exc)}},
                status_code=401,
            )
        except (ValueError, KeyError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}},
                status_code=422,
            )
        return JSONResponse(res)

    @app.get("/api/v1/auth/me", include_in_schema=False)
    def auth_me_route(authorization: str | None = Header(default=None)):
        """Return unified identity, role, and effective scopes for any valid session, API key, or OIDC JWT."""
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        raw = (
            authorization[7:].strip()
            if authorization and authorization.startswith("Bearer ")
            else ""
        )
        if raw.startswith("gp_sk_"):
            user_prof = mgr.lookup_session_user(raw_token=raw, tenant_id=tid)
            if user_prof is not None:
                return {
                    "authenticated": True,
                    "auth_type": "local_user",
                    "tenant_id": tid,
                    "is_admin": "*" in user_prof["scopes"] or "ops:admin" in user_prof["scopes"],
                    **user_prof,
                }
            ks = getattr(app.state, "api_key_store", None)
            krec = ks.verify(raw) if ks is not None else None
            scopes = list(krec.scopes) if krec is not None else []
            return {
                "authenticated": True,
                "auth_type": "scoped_api_key",
                "tenant_id": tid,
                "id": krec.id if krec else owner,
                "username": krec.name if krec else owner,
                "display_name": krec.owner_id if krec else owner,
                "email": "",
                "role": "PlatformSuperAdmin"
                if "*" in scopes
                else ("ClusterOpsAdmin" if "ops:admin" in scopes else "ScopedKey"),
                "scopes": scopes,
                "team_id": "default",
                "is_admin": "*" in scopes or "ops:admin" in scopes,
            }
        return {
            "authenticated": True,
            "auth_type": "oidc",
            "tenant_id": tid,
            "id": owner,
            "username": owner,
            "display_name": owner,
            "email": "",
            "role": "OidcAuthenticated",
            "scopes": ["*"],
            "team_id": "default",
            "is_admin": True,
        }

    @app.get("/api/v1/users", include_in_schema=False)
    def list_users_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return {"items": mgr.list_users(tid), "available_roles": ROLE_SCOPE_MAP}

    def _check_role_escalation(
        authorization: str | None,
        target_role: str | None,
        *,
        existing_role: str | None = None,
    ) -> JSONResponse | None:
        """Prevent non-superadmin callers from creating/promoting/deleting users with higher scopes."""
        ks = getattr(app.state, "api_key_store", None)
        raw = (
            authorization[7:].strip()
            if authorization and authorization.startswith("Bearer ")
            else ""
        )
        if not raw.startswith("gp_sk_") or ks is None:
            return None
        krec = ks.verify(raw)
        if krec is None:
            return None
        caller_scopes = set(krec.scopes or [])
        if "*" in caller_scopes:
            return None
        for chk_role in (target_role, existing_role):
            if not chk_role:
                continue
            role_scopes = set(ROLE_SCOPE_MAP.get(chk_role, []))
            if "*" in role_scopes or not role_scopes.issubset(caller_scopes):
                return JSONResponse(
                    {
                        "error": {
                            "code": "PrivilegeEscalationDenied",
                            "message": (
                                f"Caller lacks required privileges to manage role '{chk_role}' "
                                "(PlatformSuperAdmin '*' scope required)."
                            ),
                        }
                    },
                    status_code=403,
                )
        return None

    @app.post("/api/v1/users", include_in_schema=False)
    async def create_user_route(request: Request, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        body = await request.json()
        target_role = str(body.get("role", "Researcher"))
        esc_err = _check_role_escalation(authorization, target_role)
        if esc_err is not None:
            return esc_err
        try:
            user = mgr.create_user(
                tenant_id=tid,
                username=str(body.get("username", "")),
                password=str(body.get("password", "")),
                display_name=str(body.get("display_name", "")),
                email=str(body.get("email", "")),
                role=target_role,
                team_id=str(body.get("team_id", "default")),
                guardrail_id=body.get("guardrail_id"),
                monthly_budget_microcredits=int(
                    body.get("monthly_budget_microcredits")
                    if body.get("monthly_budget_microcredits") is not None
                    else (body.get("personal_budget_microcredits") or 0)
                ),
                allowed_clusters=body.get("allowed_clusters"),
                cluster_roles=body.get("cluster_roles"),
                iam_manager=getattr(app.state, "iam_policy_manager", None),
            )
            return JSONResponse(user, status_code=201)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.patch("/api/v1/users/{user_id}", include_in_schema=False)
    async def update_user_route(
        user_id: str, request: Request, authorization: str | None = Header(default=None)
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
        existing_u = mgr.get_user(tid, user_id)
        esc_err = _check_role_escalation(
            authorization,
            body.get("role"),
            existing_role=str(existing_u.get("role", "")) if existing_u else None,
        )
        if esc_err is not None:
            return esc_err
        try:
            return mgr.update_user(
                tenant_id=tid,
                user_id=user_id,
                display_name=body.get("display_name"),
                email=body.get("email"),
                role=body.get("role"),
                team_id=body.get("team_id"),
                guardrail_id=body.get("guardrail_id"),
                monthly_budget_microcredits=(
                    int(body["monthly_budget_microcredits"])
                    if "monthly_budget_microcredits" in body
                    and body["monthly_budget_microcredits"] is not None
                    else (
                        int(body["personal_budget_microcredits"])
                        if "personal_budget_microcredits" in body
                        and body["personal_budget_microcredits"] is not None
                        else None
                    )
                ),
                allowed_clusters=body.get("allowed_clusters")
                if "allowed_clusters" in body
                else None,
                cluster_roles=body.get("cluster_roles") if "cluster_roles" in body else None,
                status=body.get("status"),
                api_key_store=getattr(app.state, "api_key_store", None),
                iam_manager=getattr(app.state, "iam_policy_manager", None),
            )
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.post("/api/v1/users/{user_id}/reset-password", include_in_schema=False)
    async def reset_user_password_route(
        user_id: str, request: Request, authorization: str | None = Header(default=None)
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
        try:
            return mgr.reset_password(
                tenant_id=tid,
                user_id=user_id,
                new_password=str(body.get("new_password", "")),
                api_key_store=getattr(app.state, "api_key_store", None),
            )
        except KeyError as exc:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": str(exc)}}, status_code=404
            )
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )

    @app.delete("/api/v1/users/{user_id}", include_in_schema=False)
    def delete_user_route(user_id: str, authorization: str | None = Header(default=None)):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        existing_u = mgr.get_user(tid, user_id)
        esc_err = _check_role_escalation(
            authorization,
            None,
            existing_role=str(existing_u.get("role", "")) if existing_u else None,
        )
        if esc_err is not None:
            return esc_err
        try:
            ok = mgr.delete_user(
                tenant_id=tid,
                user_id=user_id,
                actor_owner=owner,
                api_key_store=getattr(app.state, "api_key_store", None),
            )
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        if not ok:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": f"User '{user_id}' not found"}},
                status_code=404,
            )
        return {"deleted": True, "id": user_id}

    return mgr
