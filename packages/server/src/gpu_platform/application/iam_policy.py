"""Hybrid IAM Engine: 7 Preset Managed Roles + AWS-Style Fine-Grained Policies (Explicit Deny > Allow > Default Deny, ABAC, 4-Eyes, Permission Boundary)."""

from __future__ import annotations

import fnmatch
import threading
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore
from gpu_platform.transport.enforcement import authenticate_actor_or_api_key

_NS_IAM_POLICIES = "v2_4_iam_policies"
_NS_IAM_BINDINGS = "v2_4_iam_bindings"

# 7 Built-In Preset Managed Roles (10-second usability backed by standard IAM policy statements)
PRESET_ROLES: dict[str, dict[str, Any]] = {
    "platform_admin": {
        "name": "platform_admin",
        "description": "Full cluster/infrastructure administrator across all orgs, queues, nodes, and policies.",
        "managed": True,
        "statements": [
            {
                "id": "preset-platform-admin-allow-all",
                "effect": "Allow",
                "actions": ["*"],
                "resources": ["*"],
                "conditions": {"preemption_scope": "any_with_approval"},
            },
            {
                "id": "preset-platform-admin-immutable-ledger",
                "effect": "Deny",
                "actions": ["governance:audit:delete", "governance:ledger:mutate"],
                "resources": ["*"],
                "conditions": {},
            },
        ],
    },
    "org_admin": {
        "name": "org_admin",
        "description": "Org/Lab Lead managing team quotas, quota loans, 4-Eyes large/urgent approvals, and FinOps.",
        "managed": True,
        "statements": [
            {
                "id": "preset-org-admin-core",
                "effect": "Allow",
                "actions": [
                    "scheduler:policy:read",
                    "scheduler:simulate",
                    "scheduler:queue:*",
                    "scheduler:partition:use",
                    "jobs:submit",
                    "jobs:read:*",
                    "jobs:cancel:team",
                    "jobs:expedite",
                    "jobs:preempt:own_team",
                    "jobs:preempt:cross_team",
                    "jobs:replay",
                    "workflows:*",
                    "quotas:*",
                    "workspaces:launch",
                    "workspaces:proxy",
                    "workspaces:stop:team",
                    "artifacts:*",
                    "governance:finops:read",
                    "governance:compliance:bundle",
                    "governance:audit:export",
                ],
                "resources": ["*"],
                "conditions": {"preemption_scope": "any_with_approval"},
            },
            {
                "id": "preset-org-admin-4eyes-approve",
                "effect": "Allow",
                "actions": ["jobs:approve"],
                "resources": ["*"],
                "conditions": {"require_not_owner": True},
            },
        ],
    },
    "team_lead": {
        "name": "team_lead",
        "description": "Team/Project owner with high-priority submission, monthly expedite passes, intra-team preemption & scoped key management.",
        "managed": True,
        "statements": [
            {
                "id": "preset-team-lead-core",
                "effect": "Allow",
                "actions": [
                    "scheduler:policy:read",
                    "scheduler:queue:*",
                    "scheduler:partition:use",
                    "jobs:submit",
                    "jobs:read:team",
                    "jobs:cancel:team",
                    "jobs:expedite",
                    "jobs:preempt:spot_only",
                    "jobs:preempt:own_team",
                    "jobs:replay",
                    "workflows:*",
                    "quotas:read",
                    "quotas:lend:request",
                    "workspaces:launch",
                    "workspaces:proxy",
                    "workspaces:stop:team",
                    "inference:chat",
                    "inference:embeddings",
                    "inference:batch",
                    "inference:keys:manage",
                    "artifacts:*",
                    "governance:finops:read",
                ],
                "resources": ["*"],
                "conditions": {
                    "allowed_tiers": ["spot", "normal", "high", "emergency"],
                    "preemption_scope": "borrowed_and_own_team",
                },
            }
        ],
    },
    "researcher": {
        "name": "researcher",
        "description": "ML Researcher/Engineer submitting normal/spot/fast-lane jobs, DAGs, arrays, workspaces & artifacts.",
        "managed": True,
        "statements": [
            {
                "id": "preset-researcher-core",
                "effect": "Allow",
                "actions": [
                    "scheduler:policy:read",
                    "scheduler:queue:read",
                    "scheduler:queue:explain",
                    "scheduler:partition:use",
                    "jobs:submit",
                    "jobs:read:own",
                    "jobs:cancel:own",
                    "jobs:replay",
                    "workflows:*",
                    "quotas:read",
                    "workspaces:launch",
                    "workspaces:proxy",
                    "workspaces:stop:own",
                    "inference:chat",
                    "inference:embeddings",
                    "inference:batch",
                    "artifacts:read",
                    "artifacts:register",
                ],
                "resources": ["*"],
                "conditions": {
                    "allowed_tiers": ["spot", "normal"],
                    "preemption_scope": "spot_only",
                },
            }
        ],
    },
    "inference_app": {
        "name": "inference_app",
        "description": "Production application service account restricted strictly to OpenAI inference endpoints.",
        "managed": True,
        "statements": [
            {
                "id": "preset-inference-app",
                "effect": "Allow",
                "actions": ["inference:chat", "inference:embeddings", "inference:batch"],
                "resources": ["*"],
                "conditions": {},
            }
        ],
    },
    "ai_agent_mcp": {
        "name": "ai_agent_mcp",
        "description": "AI Agent (Claude/Gemini/Cursor MCP) default safe role: read, explain, simulate, diagnose & plan only.",
        "managed": True,
        "statements": [
            {
                "id": "preset-ai-agent-readonly",
                "effect": "Allow",
                "actions": [
                    "scheduler:policy:read",
                    "scheduler:queue:read",
                    "scheduler:queue:explain",
                    "scheduler:simulate",
                    "nodes:defrag:plan",
                    "quotas:read",
                    "artifacts:read",
                    "governance:finops:read",
                ],
                "resources": ["*"],
                "conditions": {},
            },
            {
                "id": "preset-ai-agent-deny-destructive",
                "effect": "Deny",
                "actions": [
                    "jobs:preempt:*",
                    "jobs:approve",
                    "nodes:cordon",
                    "scheduler:policy:write",
                    "governance:iam:manage",
                ],
                "resources": ["*"],
                "conditions": {},
            },
        ],
    },
    "auditor_finops": {
        "name": "auditor_finops",
        "description": "Read-only Security Auditor & FinOps analyst with SIEM audit chain, SOC2 bundle, and chargeback access.",
        "managed": True,
        "statements": [
            {
                "id": "preset-auditor-readonly",
                "effect": "Allow",
                "actions": [
                    "scheduler:policy:read",
                    "scheduler:queue:read",
                    "jobs:read:*",
                    "quotas:read",
                    "governance:audit:export",
                    "governance:compliance:bundle",
                    "governance:finops:read",
                ],
                "resources": ["*"],
                "conditions": {},
            }
        ],
    },
}


def _pattern_matches(patterns: list[str], value: str) -> bool:
    return any(fnmatch.fnmatchcase(value, p) for p in patterns)


def _conditions_satisfied(
    conditions: dict[str, Any], context: dict[str, Any]
) -> tuple[bool, list[str]]:
    if not conditions:
        return True, []
    reasons: list[str] = []
    if "max_gpus" in conditions and context.get("gpus") is not None:
        if int(context["gpus"]) > int(conditions["max_gpus"]):
            reasons.append(
                f"gpus={context['gpus']} exceeds condition max_gpus={conditions['max_gpus']}"
            )
    if "max_duration_minutes" in conditions and context.get("estimated_minutes") is not None:
        if float(context["estimated_minutes"]) > float(conditions["max_duration_minutes"]):
            reasons.append(
                f"estimated_minutes={context['estimated_minutes']} exceeds max_duration_minutes={conditions['max_duration_minutes']}"
            )
    if "allowed_tiers" in conditions and context.get("priority_tier") is not None:
        allowed = {str(t).lower() for t in conditions["allowed_tiers"]}
        if str(context["priority_tier"]).lower() not in allowed:
            reasons.append(
                f"priority_tier='{context['priority_tier']}' not in allowed_tiers={sorted(allowed)}"
            )
    if "allowed_queues" in conditions and context.get("queue") is not None:
        allowed_q = {str(q) for q in conditions["allowed_queues"]}
        if str(context["queue"]) not in allowed_q:
            reasons.append(f"queue='{context['queue']}' not in allowed_queues={sorted(allowed_q)}")
    if conditions.get("require_not_owner"):
        actor = str(context.get("actor_id", ""))
        owner = str(context.get("resource_owner_id", ""))
        if actor and owner and actor == owner:
            reasons.append("SelfApprovalForbidden: 4-Eyes policy requires approver != owner")
    return len(reasons) == 0, reasons


class HybridIamEngine:
    """Durable Hybrid IAM engine evaluating Preset Managed Roles + Custom Policies + Permission Boundaries."""

    def __init__(
        self,
        *,
        state_store: PlatformStateStore | None = None,
        metrics_registry=None,
    ) -> None:
        self._lock = threading.Lock()
        self._store: PlatformStateStore = (
            state_store if state_store is not None else MemoryStateStore()
        )
        self._metrics = metrics_registry

    def list_preset_roles(self) -> list[dict[str, Any]]:
        return [dict(v) for v in PRESET_ROLES.values()]

    # --- Custom Policy CRUD ---
    def upsert_policy(
        self,
        *,
        tenant_id: str,
        name: str,
        statements: list[dict[str, Any]],
        description: str = "",
        policy_id: str | None = None,
    ) -> dict[str, Any]:
        if not name.strip() or not statements:
            raise ValueError("name and non-empty statements are required")
        cleaned: list[dict[str, Any]] = []
        for idx, st in enumerate(statements):
            eff = str(st.get("effect", "")).strip().capitalize()
            if eff not in {"Allow", "Deny"}:
                raise ValueError(f"Statement {idx}: effect must be 'Allow' or 'Deny'")
            actions = [str(a).strip() for a in (st.get("actions") or []) if str(a).strip()]
            resources = [str(r).strip() for r in (st.get("resources") or ["*"]) if str(r).strip()]
            if not actions:
                raise ValueError(f"Statement {idx}: actions cannot be empty")
            cleaned.append(
                {
                    "id": str(st.get("id") or f"stmt-{idx + 1}"),
                    "effect": eff,
                    "actions": actions,
                    "resources": resources,
                    "conditions": dict(st.get("conditions") or {}),
                }
            )
        pid = policy_id or f"pol_{uuid4().hex[:14]}"
        doc: dict[str, Any] = {
            "id": pid,
            "tenant_id": tenant_id,
            "name": name.strip(),
            "description": description.strip(),
            "managed": False,
            "statements": cleaned,
            "updated_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(_NS_IAM_POLICIES, pid, doc, tenant_id=tenant_id)
        return doc

    def list_policies(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_IAM_POLICIES, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("name", "")))
        return rows

    def delete_policy(self, policy_id: str, *, tenant_id: str) -> bool:
        doc = self._store.get(_NS_IAM_POLICIES, policy_id)
        if doc is None or str(doc.get("tenant_id")) != tenant_id:
            return False
        with self._lock:
            self._store.delete(_NS_IAM_POLICIES, policy_id)
        return True

    # --- Principal / OIDC Group Bindings (Roles + Custom Policies + Permission Boundary) ---
    def _binding_key(self, tenant_id: str, principal: str) -> str:
        return f"{tenant_id}::{principal.strip()}"

    def bind_principal(
        self,
        *,
        tenant_id: str,
        principal: str,
        preset_roles: list[str] | None = None,
        custom_policy_ids: list[str] | None = None,
        permission_boundary_policy_id: str | None = None,
    ) -> dict[str, Any]:
        if not principal.strip():
            raise ValueError("principal (user ID, OIDC group, or service account) is required")
        roles = [r.strip() for r in (preset_roles or []) if r.strip()]
        for r in roles:
            if r not in PRESET_ROLES:
                raise ValueError(f"Unknown preset role '{r}'; choose from {sorted(PRESET_ROLES)}")
        pids = [p.strip() for p in (custom_policy_ids or []) if p.strip()]
        for pid in pids:
            pdoc = self._store.get(_NS_IAM_POLICIES, pid)
            if pdoc is None or str(pdoc.get("tenant_id")) != tenant_id:
                raise ValueError(f"Custom policy '{pid}' not found")
        if permission_boundary_policy_id:
            bdoc = self._store.get(_NS_IAM_POLICIES, permission_boundary_policy_id)
            if bdoc is None or str(bdoc.get("tenant_id")) != tenant_id:
                raise ValueError(
                    f"Permission boundary policy '{permission_boundary_policy_id}' not found"
                )

        doc: dict[str, Any] = {
            "principal": principal.strip(),
            "tenant_id": tenant_id,
            "preset_roles": roles,
            "custom_policy_ids": pids,
            "permission_boundary_policy_id": permission_boundary_policy_id,
            "updated_at": datetime.now(UTC).isoformat(),
        }
        with self._lock:
            self._store.put(
                _NS_IAM_BINDINGS, self._binding_key(tenant_id, principal), doc, tenant_id=tenant_id
            )
        return doc

    def list_bindings(self, tenant_id: str) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_IAM_BINDINGS, tenant_id=tenant_id)
        rows.sort(key=lambda r: str(r.get("principal", "")))
        return rows

    def _collect_statements(
        self,
        tenant_id: str,
        principals: list[str],
        *,
        extra_roles: list[str] | None = None,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Return (identity_statements, boundary_statements)."""
        id_stmts: list[dict[str, Any]] = []
        boundary_stmts: list[dict[str, Any]] = []
        seen_roles: set[str] = set()
        seen_pids: set[str] = set()

        for r in extra_roles or []:
            if r in PRESET_ROLES and r not in seen_roles:
                seen_roles.add(r)
                id_stmts.extend(PRESET_ROLES[r]["statements"])

        for p in principals:
            b = self._store.get(_NS_IAM_BINDINGS, self._binding_key(tenant_id, p))
            if not b:
                continue
            for r in b.get("preset_roles") or []:
                if r in PRESET_ROLES and r not in seen_roles:
                    seen_roles.add(r)
                    id_stmts.extend(PRESET_ROLES[r]["statements"])
            for pid in b.get("custom_policy_ids") or []:
                if pid not in seen_pids:
                    seen_pids.add(pid)
                    pdoc = self._store.get(_NS_IAM_POLICIES, pid)
                    if pdoc:
                        id_stmts.extend(pdoc.get("statements") or [])
            b_pid = b.get("permission_boundary_policy_id")
            if b_pid:
                bdoc = self._store.get(_NS_IAM_POLICIES, b_pid)
                if bdoc:
                    boundary_stmts.extend(bdoc.get("statements") or [])

        return id_stmts, boundary_stmts

    @staticmethod
    def _eval_statement_set(
        stmts: list[dict[str, Any]],
        *,
        action: str,
        resource: str,
        context: dict[str, Any],
    ) -> tuple[bool, bool, list[str], list[str]]:
        """Evaluate statements -> (explicit_deny, explicit_allow, matched_ids, failed_condition_reasons)."""
        explicit_deny = False
        explicit_allow = False
        matched: list[str] = []
        cond_failures: list[str] = []

        for st in stmts:
            if not _pattern_matches(st["actions"], action):
                continue
            if not _pattern_matches(st["resources"], resource):
                continue
            ok, reasons = _conditions_satisfied(st.get("conditions") or {}, context)
            if ok:
                matched.append(f"{st['effect']}:{st['id']}")
                if st["effect"] == "Deny":
                    explicit_deny = True
                else:
                    explicit_allow = True
            else:
                if st["effect"] == "Allow":
                    cond_failures.extend(reasons)
        return explicit_deny, explicit_allow, matched, cond_failures

    def check_explicit_deny(
        self,
        *,
        tenant_id: str,
        owner_id: str,
        action: str,
        resource: str = "*",
    ) -> str | None:
        """Fast runtime check for AWS-style Explicit Deny statements bound to a principal."""
        username = owner_id[5:] if owner_id.startswith("user:") else owner_id
        principals = list(dict.fromkeys([owner_id, f"user:{username}", username]))
        id_stmts, _ = self._collect_statements(tenant_id, principals)
        for st in id_stmts:
            if st.get("effect") != "Deny":
                continue
            if not _pattern_matches(st["actions"], action):
                continue
            if not _pattern_matches(st["resources"], resource):
                continue
            ok, _ = _conditions_satisfied(st.get("conditions") or {}, {"actor_id": owner_id})
            if ok:
                return f"Deny:{st.get('id', 'policy')}"
        return None

    def evaluate(
        self,
        *,
        tenant_id: str,
        principals: list[str],
        action: str,
        resource: str = "*",
        context: dict[str, Any] | None = None,
        extra_roles: list[str] | None = None,
    ) -> dict[str, Any]:
        """Evaluate AWS-style Explicit Deny > Explicit Allow > Default Deny + Permission Boundary."""
        ctx = dict(context or {})
        id_stmts, boundary_stmts = self._collect_statements(
            tenant_id, principals, extra_roles=extra_roles
        )
        id_deny, id_allow, id_matched, id_cond_fail = self._eval_statement_set(
            id_stmts, action=action, resource=resource, context=ctx
        )

        decision = "Deny"
        reason = "DefaultDeny: no matching Allow statement"
        matched = list(id_matched)

        if id_deny:
            decision = "Deny"
            reason = "ExplicitDeny in identity policy"
        elif not id_allow:
            decision = "Deny"
            if id_cond_fail:
                reason = "; ".join(id_cond_fail)
        elif boundary_stmts:
            b_deny, b_allow, b_matched, b_cond_fail = self._eval_statement_set(
                boundary_stmts, action=action, resource=resource, context=ctx
            )
            matched.extend(f"Boundary:{m}" for m in b_matched)
            if b_deny or not b_allow:
                decision = "Deny"
                reason = "PermissionBoundaryDenied: " + (
                    "; ".join(b_cond_fail) if b_cond_fail else "action/resource outside boundary"
                )
            else:
                decision = "Allow"
                reason = "Allowed by identity policy within permission boundary"
        else:
            decision = "Allow"
            reason = "Allowed by identity policy"

        if (
            decision == "Deny"
            and self._metrics is not None
            and hasattr(self._metrics, "inc_iam_denials")
        ):
            self._metrics.inc_iam_denials()

        return {
            "allowed": decision == "Allow",
            "decision": decision,
            "action": action,
            "resource": resource,
            "principals": principals,
            "reason": reason,
            "matched_statements": matched,
        }

    def check_delegation_safe(
        self,
        *,
        tenant_id: str,
        granter_principals: list[str],
        requested_actions: list[str],
        resource: str = "*",
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Ensure a Team Lead/User cannot mint an API key or custom role exceeding their own effective permissions."""
        denied: list[dict[str, Any]] = []
        for act in requested_actions:
            res = self.evaluate(
                tenant_id=tenant_id,
                principals=granter_principals,
                action=act,
                resource=resource,
                context=context,
            )
            if not res["allowed"]:
                denied.append({"action": act, "reason": res["reason"]})
        return {
            "delegation_allowed": len(denied) == 0,
            "requested_actions": requested_actions,
            "denied_actions": denied,
        }


def register_iam_policy_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    engine: HybridIamEngine | None = None,
    state_store: PlatformStateStore | None = None,
    metrics_registry=None,
) -> HybridIamEngine:
    eng = (
        engine
        if engine is not None
        else HybridIamEngine(state_store=state_store, metrics_registry=metrics_registry)
    )
    app.state.iam_engine = eng
    app.state.iam_policy_manager = eng
    ks = getattr(app.state, "api_key_store", None)
    if ks is not None:
        ks._iam_deny_checker = eng.check_explicit_deny

    @app.get("/api/v1/iam/roles", include_in_schema=False)
    def list_preset_roles_route(authorization: str | None = Header(default=None)):
        authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return JSONResponse({"items": eng.list_preset_roles()})

    @app.post("/api/v1/iam/policies", include_in_schema=False)
    async def upsert_policy_route(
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
        try:
            body = await request.json()
            doc = eng.upsert_policy(
                tenant_id=tid,
                name=str(body["name"]),
                statements=list(body.get("statements") or []),
                description=str(body.get("description", "")),
                policy_id=body.get("id"),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(doc, status_code=201)

    @app.get("/api/v1/iam/policies", include_in_schema=False)
    def list_policies_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return JSONResponse({"items": eng.list_policies(tid)})

    @app.delete("/api/v1/iam/policies/{policy_id}", include_in_schema=False)
    def delete_policy_route(policy_id: str, authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        if not eng.delete_policy(policy_id, tenant_id=tid):
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Policy not found"}}, status_code=404
            )
        return JSONResponse({"deleted": True, "id": policy_id})

    @app.post("/api/v1/iam/bindings", include_in_schema=False)
    async def bind_principal_route(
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
        try:
            body = await request.json()
            principal_val = body.get("principal") or body.get("principal_id")
            if not principal_val:
                raise KeyError("principal")
            doc = eng.bind_principal(
                tenant_id=tid,
                principal=str(principal_val),
                preset_roles=body.get("preset_roles"),
                custom_policy_ids=body.get("custom_policy_ids"),
                permission_boundary_policy_id=body.get("permission_boundary_policy_id"),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(doc, status_code=201)

    @app.get("/api/v1/iam/bindings", include_in_schema=False)
    def list_bindings_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        return JSONResponse({"items": eng.list_bindings(tid)})

    @app.post("/api/v1/iam/evaluate", include_in_schema=False)
    async def evaluate_iam_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        try:
            body = await request.json()
            res = eng.evaluate(
                tenant_id=tid,
                principals=[str(p) for p in (body.get("principals") or [])],
                action=str(body["action"]),
                resource=str(body.get("resource", "*")),
                context=dict(body.get("context") or {}),
                extra_roles=body.get("extra_roles"),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    @app.post("/api/v1/iam/check-delegation", include_in_schema=False)
    async def check_delegation_route(
        request: Request, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        try:
            body = await request.json()
            res = eng.check_delegation_safe(
                tenant_id=tid,
                granter_principals=[str(p) for p in (body.get("granter_principals") or [])],
                requested_actions=[str(a) for a in (body.get("requested_actions") or [])],
                resource=str(body.get("resource", "*")),
                context=dict(body.get("context") or {}),
            )
        except (KeyError, ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(res)

    return eng
