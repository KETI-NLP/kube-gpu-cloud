"""Hierarchical Multi-Tenancy (Org -> Team -> Project) and OIDC Group-to-Role auto-mapping."""

from __future__ import annotations

import hashlib
import threading
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore
from gpu_platform.transport.enforcement import authenticate_actor_or_api_key

_NS_ORGS = "v2_orgs"
_NS_TEAMS = "v2_teams"
_NS_OIDC_MAPS = "v2_oidc_group_mappings"

ROLE_RANK = {
    "viewer": 1,
    "researcher": 2,
    "team_lead": 3,
    "org_admin": 4,
}


@dataclass
class OrganizationRecord:
    id: str
    tenant_id: str
    name: str
    gpu_quota: int
    monthly_budget_microcredits: int
    created_at: str


@dataclass
class TeamRecord:
    id: str
    org_id: str
    tenant_id: str
    name: str
    gpu_quota: int
    project_ids: list[str]
    oidc_groups: list[str]
    created_at: str


@dataclass
class OidcGroupMapping:
    id: str
    tenant_id: str
    oidc_group: str
    role: str  # viewer | researcher | team_lead | org_admin
    org_id: str | None
    team_id: str | None
    project_ids: list[str]
    created_at: str


class OrganizationManager:
    """Durable Org -> Team -> Project hierarchy and OIDC group-claim RBAC resolver."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )

    @property
    def backend_name(self) -> str:
        return self._store.backend_name

    def create_org(
        self,
        *,
        tenant_id: str,
        name: str,
        gpu_quota: int = 8,
        monthly_budget_microcredits: int = 10_000_000,
    ) -> OrganizationRecord:
        if not name.strip():
            raise ValueError("Organization name is required")
        if gpu_quota < 0 or monthly_budget_microcredits < 0:
            raise ValueError("gpu_quota and monthly_budget_microcredits must be non-negative")
        rec = OrganizationRecord(
            id=str(uuid4()),
            tenant_id=tenant_id,
            name=name.strip(),
            gpu_quota=int(gpu_quota),
            monthly_budget_microcredits=int(monthly_budget_microcredits),
            created_at=datetime.now(UTC).isoformat(),
        )
        with self._lock:
            self._store.put(_NS_ORGS, rec.id, asdict(rec), tenant_id=tenant_id)
        return rec

    def list_orgs(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_ORGS, tenant_id=tenant_id)
        return sorted(rows, key=lambda x: str(x.get("created_at", "")), reverse=True)

    def create_team(
        self,
        *,
        tenant_id: str,
        org_id: str,
        name: str,
        gpu_quota: int = 4,
        project_ids: list[str] | None = None,
        oidc_groups: list[str] | None = None,
    ) -> TeamRecord:
        org = self._store.get(_NS_ORGS, org_id)
        if org is None or str(org.get("tenant_id")) != tenant_id:
            raise KeyError("OrganizationNotFound")
        if not name.strip():
            raise ValueError("Team name is required")
        if gpu_quota < 0:
            raise ValueError("gpu_quota must be non-negative")
        rec = TeamRecord(
            id=str(uuid4()),
            org_id=org_id,
            tenant_id=tenant_id,
            name=name.strip(),
            gpu_quota=int(gpu_quota),
            project_ids=sorted({str(p).strip() for p in (project_ids or []) if str(p).strip()}),
            oidc_groups=sorted({str(g).strip() for g in (oidc_groups or []) if str(g).strip()}),
            created_at=datetime.now(UTC).isoformat(),
        )
        with self._lock:
            self._store.put(_NS_TEAMS, rec.id, asdict(rec), tenant_id=tenant_id)
        return rec

    def list_teams(self, tenant_id: str, *, org_id: str | None = None) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_TEAMS, tenant_id=tenant_id)
        if org_id is not None:
            rows = [r for r in rows if str(r.get("org_id")) == org_id]
        return sorted(rows, key=lambda x: str(x.get("created_at", "")), reverse=True)

    def upsert_oidc_mapping(
        self,
        *,
        tenant_id: str,
        oidc_group: str,
        role: str,
        org_id: str | None = None,
        team_id: str | None = None,
        project_ids: list[str] | None = None,
    ) -> OidcGroupMapping:
        group = oidc_group.strip()
        clean_role = role.strip().lower()
        if not group:
            raise ValueError("oidc_group is required")
        if clean_role not in ROLE_RANK:
            raise ValueError(f"Unsupported role '{clean_role}'; allowed: {sorted(ROLE_RANK)}")
        mapping = OidcGroupMapping(
            id=str(uuid4()),
            tenant_id=tenant_id,
            oidc_group=group,
            role=clean_role,
            org_id=org_id.strip() if org_id else None,
            team_id=team_id.strip() if team_id else None,
            project_ids=sorted({str(p).strip() for p in (project_ids or []) if str(p).strip()}),
            created_at=datetime.now(UTC).isoformat(),
        )
        # Keyed deterministically by tenant+group so re-mapping the same group updates idempotently
        key = f"{tenant_id}::{group}"
        with self._lock:
            self._store.put(_NS_OIDC_MAPS, key, asdict(mapping), tenant_id=tenant_id)
        return mapping

    def list_oidc_mappings(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_OIDC_MAPS, tenant_id=tenant_id)
        return sorted(rows, key=lambda x: str(x.get("oidc_group", "")))

    def resolve_oidc_groups(self, *, tenant_id: str, groups: list[str]) -> dict[str, Any]:
        """Resolve an OIDC token's `groups` claim list to effective platform role, teams, and projects."""
        group_set = {g.strip() for g in groups if g and g.strip()}
        mappings = self._store.list(_NS_OIDC_MAPS, tenant_id=tenant_id)
        teams = self._store.list(_NS_TEAMS, tenant_id=tenant_id)

        effective_role = "viewer"
        matched_groups: list[str] = []
        team_ids: set[str] = set()
        org_ids: set[str] = set()
        project_ids: set[str] = set()

        for m in mappings:
            g = str(m.get("oidc_group", ""))
            if g not in group_set:
                continue
            matched_groups.append(g)
            role = str(m.get("role", "viewer"))
            if ROLE_RANK.get(role, 0) > ROLE_RANK.get(effective_role, 0):
                effective_role = role
            if m.get("org_id"):
                org_ids.add(str(m["org_id"]))
            if m.get("team_id"):
                team_ids.add(str(m["team_id"]))
            for p in m.get("project_ids") or []:
                project_ids.add(str(p))

        # Also inherit team membership & project access from any Team whose `oidc_groups` intersects
        for t in teams:
            t_groups = set(t.get("oidc_groups") or [])
            if t_groups & group_set:
                team_ids.add(str(t["id"]))
                if t.get("org_id"):
                    org_ids.add(str(t["org_id"]))
                for p in t.get("project_ids") or []:
                    project_ids.add(str(p))
                if ROLE_RANK["researcher"] > ROLE_RANK.get(effective_role, 0):
                    effective_role = "researcher"

        # Expand projects for directly mapped team_ids
        for t in teams:
            if str(t["id"]) in team_ids:
                for p in t.get("project_ids") or []:
                    project_ids.add(str(p))

        return {
            "tenant_id": tenant_id,
            "input_groups": sorted(group_set),
            "matched_groups": sorted(set(matched_groups)),
            "effective_role": effective_role,
            "org_ids": sorted(org_ids),
            "team_ids": sorted(team_ids),
            "project_ids": sorted(project_ids),
            "is_admin": effective_role == "org_admin",
        }


def register_org_team_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    manager: OrganizationManager | None = None,
    state_store: PlatformStateStore | None = None,
) -> OrganizationManager:
    mgr = manager if manager is not None else OrganizationManager(state_store=state_store)
    app.state.org_manager = mgr

    def _require_admin(authorization: str | None) -> str:
        credential = token_parser(authorization)

        def _check() -> str:
            with uow_factory() as u:
                actor = u.identity.authenticate(hashlib.sha256(credential.encode()).hexdigest())
                u.identity.require_admin(actor)
                return str(actor.tenant_id)

        return run(_check)

    def _auth_read(authorization: str | None) -> str:
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        return tid

    @app.post("/api/v1/orgs", include_in_schema=False)
    async def create_org(request: Request, authorization: str | None = Header(default=None)):
        tid = _require_admin(authorization)
        try:
            body = await request.json()
            rec = mgr.create_org(
                tenant_id=tid,
                name=str(body["name"]),
                gpu_quota=int(body.get("gpu_quota", 8)),
                monthly_budget_microcredits=int(
                    body.get("monthly_budget_microcredits", 10_000_000)
                ),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(asdict(rec), status_code=201)

    @app.get("/api/v1/orgs", include_in_schema=False)
    def list_orgs(authorization: str | None = Header(default=None)):
        tid = _auth_read(authorization)
        return JSONResponse({"items": mgr.list_orgs(tid), "backend": mgr.backend_name})

    @app.post("/api/v1/orgs/{org_id}/teams", include_in_schema=False)
    async def create_team(
        org_id: str, request: Request, authorization: str | None = Header(default=None)
    ):
        tid = _require_admin(authorization)
        try:
            body = await request.json()
            rec = mgr.create_team(
                tenant_id=tid,
                org_id=org_id,
                name=str(body["name"]),
                gpu_quota=int(body.get("gpu_quota", 4)),
                project_ids=[str(p) for p in (body.get("project_ids") or [])],
                oidc_groups=[str(g) for g in (body.get("oidc_groups") or [])],
            )
        except KeyError:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Organization not found"}},
                status_code=404,
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(asdict(rec), status_code=201)

    @app.get("/api/v1/orgs/{org_id}/teams", include_in_schema=False)
    def list_teams(org_id: str, authorization: str | None = Header(default=None)):
        tid = _auth_read(authorization)
        return JSONResponse(
            {"items": mgr.list_teams(tid, org_id=org_id), "backend": mgr.backend_name}
        )

    @app.post("/api/v1/orgs/oidc-mappings", include_in_schema=False)
    async def upsert_oidc_mapping(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid = _require_admin(authorization)
        try:
            body = await request.json()
            rec = mgr.upsert_oidc_mapping(
                tenant_id=tid,
                oidc_group=str(body["oidc_group"]),
                role=str(body["role"]),
                org_id=body.get("org_id"),
                team_id=body.get("team_id"),
                project_ids=[str(p) for p in (body.get("project_ids") or [])],
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(asdict(rec), status_code=201)

    @app.get("/api/v1/orgs/oidc-mappings", include_in_schema=False)
    def list_oidc_mappings(authorization: str | None = Header(default=None)):
        tid = _auth_read(authorization)
        return JSONResponse({"items": mgr.list_oidc_mappings(tid)})

    @app.post("/api/v1/orgs/oidc-resolve", include_in_schema=False)
    async def resolve_oidc_groups(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid = _auth_read(authorization)
        try:
            body = await request.json()
            groups = body.get("groups")
            if not isinstance(groups, list):
                raise ValueError("'groups' list is required")
            resolved = mgr.resolve_oidc_groups(tenant_id=tid, groups=[str(g) for g in groups])
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(resolved)

    return mgr
