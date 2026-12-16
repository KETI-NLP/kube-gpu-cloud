"""v4.10.0 OpenRouter-Style Guardrail Profiles & Unified Team Budget Governance.

Simplifies GPU cloud governance into 3 clean layers:
  1) Team (organizational unit + monthly budget cap + default guardrail),
  2) Guardrail Profile (reusable safety preset: max GPUs/job, max concurrent GPUs,
     allowed GPU SKUs, max duration, monthly per-user budget, blocked MCP tools, expedite permission),
  3) User + Role (assigned to 1 Team + 1 Guardrail, automatically inherited by personal MCP API keys).

Enforced in real time across SmartGpuAllocator, Scheduler job submission, and Remote HTTP MCP (`/mcp`).
"""

from __future__ import annotations

import re
import threading
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from fastapi import Header, Request
from fastapi.responses import JSONResponse

from gpu_platform.application.org_teams import authenticate_actor_or_api_key
from gpu_platform.application.state_store import MemoryStateStore, PlatformStateStore

_NS_GUARDRAILS = "v4_10_guardrail_profiles"
_NS_TEAMS_GOV = "v4_10_team_governance"
_NS_USER_SPEND = "v4_11_user_budget_spend"
_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9\-_]{1,48}$")


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


DEFAULT_GUARDRAIL_PRESETS: list[dict[str, Any]] = [
    {
        "id": "gr-standard-researcher",
        "name": "Standard Researcher",
        "badge": "🟢 Standard",
        "description": "Balanced everyday defaults for ML researchers (up to 2 GPUs/job, dangerous cluster ops blocked).",
        "max_gpus_per_job": 2,
        "max_concurrent_gpus": 4,
        "max_duration_hours": 24,
        "monthly_budget_microcredits": 200000,
        "allowed_skus": [],
        "blocked_mcp_tools": [
            "gpu_k8s_apply_manifest",
            "gpu_reap_idle_gpus",
            "gpu_bootstrap_team",
            "gpu_storage_gc",
        ],
        "allow_urgent_expedite": False,
        "is_preset": True,
    },
    {
        "id": "gr-intern-sandbox",
        "name": "Intern / Sandbox (Strict)",
        "badge": "🟡 Strict",
        "description": "Tight safety rail for interns, guests, and evaluation sandboxes (1 GPU max, 4h max, strict budget).",
        "max_gpus_per_job": 1,
        "max_concurrent_gpus": 1,
        "max_duration_hours": 4,
        "monthly_budget_microcredits": 30000,
        "allowed_skus": [],
        "blocked_mcp_tools": [
            "gpu_k8s_apply_manifest",
            "gpu_reap_idle_gpus",
            "gpu_bootstrap_team",
            "gpu_storage_gc",
            "gpu_generate_invoice",
        ],
        "allow_urgent_expedite": False,
        "is_preset": True,
    },
    {
        "id": "gr-heavy-training",
        "name": "Heavy Training / Team Lead",
        "badge": "🔵 High Capacity",
        "description": "Multi-GPU training rail for senior researchers and team leads (up to 8 GPUs/job, urgent expedite allowed).",
        "max_gpus_per_job": 8,
        "max_concurrent_gpus": 16,
        "max_duration_hours": 168,
        "monthly_budget_microcredits": 1000000,
        "allowed_skus": [],
        "blocked_mcp_tools": ["gpu_k8s_apply_manifest"],
        "allow_urgent_expedite": True,
        "is_preset": True,
    },
]


class GuardrailProfileManager:
    """Manages OpenRouter-style Guardrail Profiles & unified Team Budgets per tenant."""

    def __init__(self, *, state_store: PlatformStateStore | None = None) -> None:
        self._store: PlatformStateStore = state_store or MemoryStateStore()
        self._lock = threading.Lock()

    def _gkey(self, tenant_id: str, profile_id: str) -> str:
        return f"{tenant_id}::{profile_id}"

    def _tkey(self, tenant_id: str, team_id: str) -> str:
        return f"{tenant_id}::{team_id}"

    def ensure_presets(self, tenant_id: str) -> None:
        with self._lock:
            existing = self._store.list(_NS_GUARDRAILS, tenant_id=tenant_id)
            existing_ids = {str(r.get("id")) for r in existing}
            now = _now_iso()
            for preset in DEFAULT_GUARDRAIL_PRESETS:
                if preset["id"] not in existing_ids:
                    rec = {
                        **preset,
                        "tenant_id": tenant_id,
                        "created_at": now,
                        "updated_at": now,
                    }
                    self._store.put(
                        _NS_GUARDRAILS,
                        self._gkey(tenant_id, preset["id"]),
                        rec,
                        tenant_id=tenant_id,
                    )

    def list_profiles(self, tenant_id: str) -> list[dict[str, Any]]:
        self.ensure_presets(tenant_id)
        rows = self._store.list(_NS_GUARDRAILS, tenant_id=tenant_id)
        return sorted(
            rows, key=lambda r: (not bool(r.get("is_preset")), str(r.get("name", "")).lower())
        )

    def get_profile(self, tenant_id: str, profile_id: str) -> dict[str, Any] | None:
        self.ensure_presets(tenant_id)
        rec = self._store.get(_NS_GUARDRAILS, self._gkey(tenant_id, profile_id))
        if rec is None or rec.get("tenant_id") != tenant_id:
            return None
        return dict(rec)

    def upsert_profile(
        self,
        *,
        tenant_id: str,
        name: str,
        profile_id: str | None = None,
        description: str = "",
        badge: str = "🛡️ Custom",
        max_gpus_per_job: int = 2,
        max_concurrent_gpus: int = 4,
        max_duration_hours: int = 24,
        monthly_budget_microcredits: int = 100000,
        allowed_skus: list[str] | None = None,
        allowed_clusters: list[str] | None = None,
        blocked_mcp_tools: list[str] | None = None,
        allow_urgent_expedite: bool = False,
        max_persistent_storage_gib: int = 0,
        max_team_persistent_storage_gib: int = 0,
        max_ephemeral_storage_gib: int = 0,
    ) -> dict[str, Any]:
        clean_name = str(name or "").strip()
        if not clean_name:
            raise ValueError("Guardrail name is required")
        pid = (profile_id or "").strip()
        if not pid:
            slug = re.sub(r"[^a-z0-9\-_]+", "-", clean_name.lower()).strip("-_")[:36]
            pid = f"gr-{slug or 'custom'}-{uuid4().hex[:5]}"
        if not _SLUG_RE.match(pid):
            raise ValueError(f"Invalid guardrail id '{pid}'")
        skus = [str(s).strip() for s in (allowed_skus or []) if str(s).strip()]
        clusters = [str(c).strip() for c in (allowed_clusters or []) if str(c).strip()]
        blocked = [str(t).strip() for t in (blocked_mcp_tools or []) if str(t).strip()]
        now = _now_iso()
        with self._lock:
            prev = self._store.get(_NS_GUARDRAILS, self._gkey(tenant_id, pid))
            rec: dict[str, Any] = {
                "id": pid,
                "tenant_id": tenant_id,
                "name": clean_name,
                "badge": str(badge or "🛡️ Custom").strip(),
                "description": str(description or "").strip(),
                "max_gpus_per_job": max(1, int(max_gpus_per_job)),
                "max_concurrent_gpus": max(1, int(max_concurrent_gpus)),
                "max_duration_hours": max(1, int(max_duration_hours)),
                "monthly_budget_microcredits": max(0, int(monthly_budget_microcredits)),
                "allowed_skus": skus,
                "allowed_clusters": clusters,
                "blocked_mcp_tools": blocked,
                "allow_urgent_expedite": bool(allow_urgent_expedite),
                "max_persistent_storage_gib": max(0, int(max_persistent_storage_gib)),
                "max_team_persistent_storage_gib": max(0, int(max_team_persistent_storage_gib)),
                "max_ephemeral_storage_gib": max(0, int(max_ephemeral_storage_gib)),
                "is_preset": bool(prev.get("is_preset", False)) if prev else False,
                "created_at": str(prev.get("created_at", now)) if prev else now,
                "updated_at": now,
            }
            self._store.put(_NS_GUARDRAILS, self._gkey(tenant_id, pid), rec, tenant_id=tenant_id)
        return rec

    def delete_profile(self, tenant_id: str, profile_id: str) -> bool:
        with self._lock:
            key = self._gkey(tenant_id, profile_id)
            rec = self._store.get(_NS_GUARDRAILS, key)
            if rec is None or rec.get("tenant_id") != tenant_id:
                return False
            if rec.get("is_preset"):
                raise ValueError("Built-in guardrail presets can be edited but not deleted")
            self._store.delete(_NS_GUARDRAILS, key)
            return True

    # --- Unified Teams & Budgets ---

    def list_teams(
        self,
        tenant_id: str,
        *,
        user_account_manager=None,
        team_budget_cap_manager=None,
        smart_allocator_manager=None,
        scheduling_policy_engine=None,
    ) -> list[dict[str, Any]]:
        rows = self._store.list(_NS_TEAMS_GOV, tenant_id=tenant_id)
        by_id: dict[str, dict[str, Any]] = {str(r["team_id"]): dict(r) for r in rows}

        # Sync spend from TeamBudgetCapManager if present
        if team_budget_cap_manager is not None and hasattr(team_budget_cap_manager, "list_caps"):
            for cap in team_budget_cap_manager.list_caps(tenant_id):
                tid_name = str(cap.get("team_id") or "")
                if not tid_name:
                    continue
                if tid_name not in by_id:
                    by_id[tid_name] = {
                        "team_id": tid_name,
                        "tenant_id": tenant_id,
                        "display_name": tid_name,
                        "description": "",
                        "default_guardrail_id": "gr-standard-researcher",
                        "monthly_budget_microcredits": int(
                            cap.get("monthly_limit_microcredits", 0)
                        ),
                        "spent_microcredits": int(cap.get("spent_microcredits", 0)),
                        "exceed_action": str(cap.get("exceed_action", "block")),
                        "created_at": cap.get("updated_at") or _now_iso(),
                        "updated_at": cap.get("updated_at") or _now_iso(),
                    }
                else:
                    by_id[tid_name]["spent_microcredits"] = int(cap.get("spent_microcredits", 0))

        # Count team members from UserAccountManager
        member_counts: dict[str, int] = {}
        if user_account_manager is not None and hasattr(user_account_manager, "list_users"):
            for u in user_account_manager.list_users(tenant_id):
                ut = str(u.get("team_id") or "default")
                member_counts[ut] = member_counts.get(ut, 0) + 1
                if ut not in by_id:
                    by_id[ut] = {
                        "team_id": ut,
                        "tenant_id": tenant_id,
                        "display_name": ut,
                        "description": "Auto-discovered from active user accounts",
                        "default_guardrail_id": "gr-standard-researcher",
                        "monthly_budget_microcredits": 0,
                        "spent_microcredits": 0,
                        "exceed_action": "block",
                        "created_at": _now_iso(),
                        "updated_at": _now_iso(),
                    }

        out: list[dict[str, Any]] = []
        for tid_name, rec in sorted(by_id.items()):
            lim = int(rec.get("monthly_budget_microcredits", 0))
            spent = int(rec.get("spent_microcredits", 0))
            pct = round((spent / lim) * 100.0, 1) if lim > 0 else 0.0
            max_conc = int(rec.get("max_concurrent_gpus", 0))
            active_team_gpus = self.compute_team_active_gpus(
                tenant_id=tenant_id,
                team_id=tid_name,
                user_account_manager=user_account_manager,
                smart_allocator_manager=smart_allocator_manager,
                scheduling_policy_engine=scheduling_policy_engine,
            )
            out.append(
                {
                    **rec,
                    "max_concurrent_gpus": max_conc,
                    "active_gpus": active_team_gpus,
                    "member_count": member_counts.get(tid_name, 0),
                    "utilization_pct": pct,
                }
            )
        return out

    def get_team(self, tenant_id: str, team_id: str) -> dict[str, Any] | None:
        rec = self._store.get(_NS_TEAMS_GOV, self._tkey(tenant_id, team_id))
        if rec is None or rec.get("tenant_id") != tenant_id:
            return None
        return dict(rec)

    def upsert_team(
        self,
        *,
        tenant_id: str,
        team_id: str,
        display_name: str = "",
        description: str = "",
        default_guardrail_id: str = "gr-standard-researcher",
        monthly_budget_microcredits: int = 250000,
        max_concurrent_gpus: int = 0,
        exceed_action: str = "block",
        team_budget_cap_manager=None,
    ) -> dict[str, Any]:
        clean_tid = str(team_id or "").strip().lower()
        if not _SLUG_RE.match(clean_tid):
            raise ValueError(
                "team_id must be 2-49 lowercase alphanumeric, hyphen, or underscore characters"
            )
        action = str(exceed_action or "block").strip().lower()
        if action not in {"block", "downgrade_to_spot", "warn_only"}:
            raise ValueError("exceed_action must be 'block', 'downgrade_to_spot', or 'warn_only'")
        lim = max(0, int(monthly_budget_microcredits))
        max_conc = max(0, int(max_concurrent_gpus))
        now = _now_iso()
        with self._lock:
            prev = self._store.get(_NS_TEAMS_GOV, self._tkey(tenant_id, clean_tid))
            rec: dict[str, Any] = {
                "team_id": clean_tid,
                "tenant_id": tenant_id,
                "display_name": (display_name or "").strip() or clean_tid,
                "description": (description or "").strip(),
                "default_guardrail_id": (default_guardrail_id or "").strip()
                or "gr-standard-researcher",
                "monthly_budget_microcredits": lim,
                "max_concurrent_gpus": max_conc,
                "spent_microcredits": int(prev.get("spent_microcredits", 0)) if prev else 0,
                "exceed_action": action,
                "created_at": str(prev.get("created_at", now)) if prev else now,
                "updated_at": now,
            }
            self._store.put(
                _NS_TEAMS_GOV, self._tkey(tenant_id, clean_tid), rec, tenant_id=tenant_id
            )
        if (
            team_budget_cap_manager is not None
            and lim > 0
            and hasattr(team_budget_cap_manager, "set_cap")
        ):
            try:
                team_budget_cap_manager.set_cap(
                    tenant_id=tenant_id,
                    team_id=clean_tid,
                    monthly_limit_microcredits=lim,
                    exceed_action=action if action != "warn_only" else "block",
                )
            except Exception:
                pass
        return rec

    def delete_team(self, tenant_id: str, team_id: str) -> bool:
        with self._lock:
            key = self._tkey(tenant_id, team_id)
            rec = self._store.get(_NS_TEAMS_GOV, key)
            if rec is None or rec.get("tenant_id") != tenant_id:
                return False
            self._store.delete(_NS_TEAMS_GOV, key)
            return True

    # --- Real-Time Guardrail Resolution & Enforcement ---

    def resolve_effective(
        self,
        *,
        tenant_id: str,
        owner_id: str,
        user_account_manager=None,
        team_budget_cap_manager=None,
    ) -> dict[str, Any]:
        """Resolve the effective Guardrail + Team/Personal Budget for an authenticated actor."""
        username = owner_id[5:] if owner_id.startswith("user:") else owner_id
        user_rec: dict[str, Any] | None = None
        if user_account_manager is not None and hasattr(user_account_manager, "list_users"):
            for u in user_account_manager.list_users(tenant_id):
                if u.get("username") == username or u.get("id") == owner_id:
                    user_rec = u
                    break

        role = str(user_rec.get("role", "")) if user_rec else ""
        is_admin = role in {"PlatformSuperAdmin", "ClusterOpsAdmin"} or user_rec is None
        team_id = str(user_rec.get("team_id") or "default") if user_rec else "default"
        team_rec = self.get_team(tenant_id, team_id)
        guardrail_id = (
            str(user_rec.get("guardrail_id") or "").strip()
            if user_rec and user_rec.get("guardrail_id")
            else (str(team_rec.get("default_guardrail_id") or "").strip() if team_rec else "")
        )
        profile = self.get_profile(tenant_id, guardrail_id) if guardrail_id else None
        personal_budget = int(user_rec.get("monthly_budget_microcredits", 0)) if user_rec else 0
        personal_spent = self.get_user_monthly_spend(tenant_id, username)

        team_budget_limit = int(team_rec.get("monthly_budget_microcredits", 0)) if team_rec else 0
        team_budget_spent = int(team_rec.get("spent_microcredits", 0)) if team_rec else 0
        if team_budget_cap_manager is not None and hasattr(team_budget_cap_manager, "list_caps"):
            for cap in team_budget_cap_manager.list_caps(tenant_id):
                if cap.get("team_id") == team_id:
                    team_budget_limit = max(
                        team_budget_limit, int(cap.get("monthly_limit_microcredits", 0))
                    )
                    team_budget_spent = max(
                        team_budget_spent, int(cap.get("spent_microcredits", 0))
                    )

        user_clusters = list(user_rec.get("allowed_clusters") or []) if user_rec else []
        user_cluster_roles = dict(user_rec.get("cluster_roles") or {}) if user_rec else {}
        gr_clusters = list(profile.get("allowed_clusters") or []) if profile else []
        eff_clusters = user_clusters if user_clusters else (gr_clusters if gr_clusters else ["*"])

        return {
            "owner_id": owner_id,
            "username": username,
            "role": role or ("Admin" if is_admin else "User"),
            "is_admin": is_admin,
            "team_id": team_id,
            "guardrail_id": profile["id"] if profile else None,
            "guardrail": profile,
            "allowed_clusters": eff_clusters,
            "cluster_roles": user_cluster_roles,
            "personal_budget_microcredits": personal_budget,
            "personal_spent_microcredits": personal_spent,
            "team_budget_microcredits": team_budget_limit,
            "team_spent_microcredits": team_budget_spent,
            "team_max_concurrent_gpus": int(team_rec.get("max_concurrent_gpus", 0))
            if team_rec
            else 0,
            "team_exceed_action": str(team_rec.get("exceed_action", "block"))
            if team_rec
            else "block",
        }

    def check_cluster_access(
        self,
        *,
        tenant_id: str,
        owner_id: str,
        cluster_id: str | None,
        action: str = "read",
        user_account_manager=None,
        team_budget_cap_manager=None,
    ) -> tuple[bool, dict[str, Any] | None]:
        """Verify caller's multi-cluster access & per-cluster role override (`403 ClusterAccessDenied`)."""
        raw_cid = (cluster_id or "").strip()
        local_aliases = {"", "in-cluster", "in-cluster-local", "kube-gpu-cloud"}
        cid = "in-cluster-local" if raw_cid in local_aliases else raw_cid
        cid_aliases = {"in-cluster", "in-cluster-local"} if cid == "in-cluster-local" else {cid}
        eff = self.resolve_effective(
            tenant_id=tenant_id,
            owner_id=owner_id,
            user_account_manager=user_account_manager,
            team_budget_cap_manager=team_budget_cap_manager,
        )
        if eff["is_admin"]:
            return True, None
        cluster_roles: dict[str, str] = dict(eff.get("cluster_roles") or {})
        allowed_clusters: list[str] = list(eff.get("allowed_clusters") or ["*"])

        override_role = None
        for alias in cid_aliases:
            if alias in cluster_roles:
                override_role = cluster_roles[alias]
                break
        if override_role in {"Deny", "None"}:
            return False, {
                "code": "ClusterAccessDenied",
                "status_code": 403,
                "cluster_id": cid,
                "rule": "cluster_role_denied",
                "message": f"Access to cluster '{cid}' is explicitly denied for user '{eff['username']}'.",
            }
        has_allow = (
            "*" in allowed_clusters
            or any(a in allowed_clusters for a in cid_aliases)
            or override_role is not None
        )
        if not has_allow:
            return False, {
                "code": "ClusterAccessDenied",
                "status_code": 403,
                "cluster_id": cid,
                "allowed_clusters": allowed_clusters,
                "rule": "allowed_clusters",
                "message": (
                    f"Cluster '{cid}' is outside allowed clusters for '{eff['username']}' "
                    f"(allowed: {', '.join(allowed_clusters)})."
                ),
            }
        effective_role = override_role or str(eff.get("role") or "Viewer")
        from gpu_platform.application.user_accounts import ROLE_SCOPE_MAP

        scopes = set(ROLE_SCOPE_MAP.get(effective_role, ["monitoring:read"]))
        if "*" in scopes:
            return True, None
        req_scope = {
            "read": "monitoring:read",
            "submit": "workloads:submit",
            "admin": "ops:admin",
        }.get(action, "monitoring:read")
        if req_scope not in scopes:
            return False, {
                "code": "ClusterAccessDenied",
                "status_code": 403,
                "cluster_id": cid,
                "effective_role": effective_role,
                "required_scope": req_scope,
                "rule": "cluster_role_scope",
                "message": (
                    f"Role '{effective_role}' on cluster '{cid}' does not allow '{action}' "
                    f"(requires '{req_scope}')."
                ),
            }
        return True, None

    def filter_allowed_clusters(
        self,
        *,
        tenant_id: str,
        owner_id: str,
        clusters: list[dict[str, Any]],
        user_account_manager=None,
        team_budget_cap_manager=None,
    ) -> list[dict[str, Any]]:
        """Filter cluster list to only those readable by the caller and annotate effective_role."""
        eff = self.resolve_effective(
            tenant_id=tenant_id,
            owner_id=owner_id,
            user_account_manager=user_account_manager,
            team_budget_cap_manager=team_budget_cap_manager,
        )
        if eff["is_admin"]:
            return [{**c, "effective_role": eff["role"]} for c in clusters]
        out: list[dict[str, Any]] = []
        cluster_roles: dict[str, str] = dict(eff.get("cluster_roles") or {})
        for c in clusters:
            cid = str(c.get("id") or "in-cluster")
            ok, _ = self.check_cluster_access(
                tenant_id=tenant_id,
                owner_id=owner_id,
                cluster_id=cid,
                action="read",
                user_account_manager=user_account_manager,
                team_budget_cap_manager=team_budget_cap_manager,
            )
            if ok:
                out.append({**c, "effective_role": cluster_roles.get(cid) or eff["role"]})
        return out

    def _month_key(self) -> str:
        return datetime.now(UTC).strftime("%Y-%m")

    def get_user_monthly_spend(self, tenant_id: str, username: str) -> int:
        key = f"{tenant_id}::{username}::{self._month_key()}"
        rec = self._store.get(_NS_USER_SPEND, key)
        return int(rec.get("spent_microcredits", 0)) if rec else 0

    def record_spend(
        self,
        *,
        tenant_id: str,
        owner_id: str,
        amount_microcredits: int,
        user_account_manager=None,
        team_budget_cap_manager=None,
    ) -> dict[str, Any]:
        amt = max(0, int(amount_microcredits))
        if amt == 0:
            return {"recorded": 0}
        eff = self.resolve_effective(
            tenant_id=tenant_id,
            owner_id=owner_id,
            user_account_manager=user_account_manager,
            team_budget_cap_manager=team_budget_cap_manager,
        )
        username = str(eff["username"])
        team_id = str(eff["team_id"])
        mk = self._month_key()
        with self._lock:
            ukey = f"{tenant_id}::{username}::{mk}"
            urec = self._store.get(_NS_USER_SPEND, ukey) or {
                "tenant_id": tenant_id,
                "username": username,
                "month": mk,
                "spent_microcredits": 0,
            }
            urec["spent_microcredits"] = int(urec.get("spent_microcredits", 0)) + amt
            urec["updated_at"] = _now_iso()
            self._store.put(_NS_USER_SPEND, ukey, urec, tenant_id=tenant_id)

            tkey = self._tkey(tenant_id, team_id)
            trec = self._store.get(_NS_TEAMS_GOV, tkey)
            if trec is not None:
                trec["spent_microcredits"] = int(trec.get("spent_microcredits", 0)) + amt
                trec["updated_at"] = _now_iso()
                self._store.put(_NS_TEAMS_GOV, tkey, trec, tenant_id=tenant_id)

        if team_budget_cap_manager is not None and hasattr(team_budget_cap_manager, "record_spend"):
            try:
                team_budget_cap_manager.record_spend(
                    tenant_id=tenant_id, team_id=team_id, amount_microcredits=amt
                )
            except Exception:
                pass
        return {
            "recorded": amt,
            "username": username,
            "team_id": team_id,
            "personal_spent_microcredits": int(urec["spent_microcredits"]),
        }

    def compute_active_gpus(
        self,
        *,
        tenant_id: str,
        owner_id: str,
        smart_allocator_manager=None,
        scheduling_policy_engine=None,
    ) -> int:
        """Count caller's currently claimed/queued/running GPUs across Allocator and Scheduler."""
        username = owner_id[5:] if owner_id.startswith("user:") else owner_id
        owner_aliases = {owner_id, username, f"user:{username}"}
        total = 0
        if smart_allocator_manager is not None and hasattr(
            smart_allocator_manager, "list_allocations"
        ):
            try:
                for alloc in smart_allocator_manager.list_allocations(tenant_id):
                    if (
                        str(alloc.get("status") or "") in {"Active", "Allocated"}
                        and str(alloc.get("owner") or "") in owner_aliases
                    ):
                        total += max(1, int(alloc.get("gpu_count", 1)))
            except Exception:
                pass
        if scheduling_policy_engine is not None and hasattr(scheduling_policy_engine, "list_jobs"):
            try:
                for job in scheduling_policy_engine.list_jobs(tenant_id):
                    if str(job.get("owner_id") or "") in owner_aliases and str(
                        job.get("state") or ""
                    ) in {"Queued", "Running", "PendingApproval", "PausedByPreemption"}:
                        total += max(1, int(job.get("gpus", 1)))
            except Exception:
                pass
        return total

    def compute_team_active_gpus(
        self,
        *,
        tenant_id: str,
        team_id: str,
        user_account_manager=None,
        smart_allocator_manager=None,
        scheduling_policy_engine=None,
    ) -> int:
        """Count currently claimed/queued/running GPUs across all members of a team."""
        clean_team = str(team_id or "default").strip()
        member_aliases: set[str] = set()
        if user_account_manager is not None and hasattr(user_account_manager, "list_users"):
            try:
                for u in user_account_manager.list_users(tenant_id):
                    if str(u.get("team_id") or "default").strip() == clean_team:
                        uname = str(u.get("username") or "").strip()
                        uid = str(u.get("id") or "").strip()
                        if uname:
                            member_aliases.add(uname)
                            member_aliases.add(f"user:{uname}")
                        if uid:
                            member_aliases.add(uid)
            except Exception:
                pass
        total = 0
        if smart_allocator_manager is not None and hasattr(
            smart_allocator_manager, "list_allocations"
        ):
            try:
                for alloc in smart_allocator_manager.list_allocations(tenant_id):
                    if str(alloc.get("status") or "") not in {"Active", "Allocated"}:
                        continue
                    a_team = str(alloc.get("team") or alloc.get("team_id") or "").strip()
                    a_owner = str(alloc.get("owner") or "").strip()
                    if (a_team and a_team == clean_team) or (a_owner and a_owner in member_aliases):
                        total += max(1, int(alloc.get("gpu_count", 1)))
            except Exception:
                pass
        if scheduling_policy_engine is not None and hasattr(scheduling_policy_engine, "list_jobs"):
            try:
                for job in scheduling_policy_engine.list_jobs(tenant_id):
                    if str(job.get("state") or "") not in {
                        "Queued",
                        "Running",
                        "PendingApproval",
                        "PausedByPreemption",
                    }:
                        continue
                    j_gpus = int(job.get("gpus", 0) or 0)
                    if j_gpus <= 0:
                        continue
                    j_team = str(job.get("team_id") or "").strip()
                    j_owner = str(job.get("owner_id") or "").strip()
                    if (j_team and j_team == clean_team) or (j_owner and j_owner in member_aliases):
                        total += j_gpus
            except Exception:
                pass
        return total

    def check_action(
        self,
        *,
        tenant_id: str,
        owner_id: str,
        user_account_manager=None,
        team_budget_cap_manager=None,
        smart_allocator_manager=None,
        scheduling_policy_engine=None,
        gpus: int | None = None,
        gpu_sku: str | None = None,
        duration_hours: float | None = None,
        priority_tier: str | None = None,
        mcp_tool: str | None = None,
        cluster_id: str | None = None,
        cluster_action: str = "submit",
        estimated_microcredits: int = 0,
        storage_gib: float | None = None,
    ) -> tuple[bool, dict[str, Any] | None]:
        """Enforce effective Guardrail (including multi-cluster RBAC, max_concurrent_gpus & personal/team budget)."""
        if cluster_id is not None:
            ok_cls, cls_viol = self.check_cluster_access(
                tenant_id=tenant_id,
                owner_id=owner_id,
                cluster_id=cluster_id,
                action=cluster_action,
                user_account_manager=user_account_manager,
                team_budget_cap_manager=team_budget_cap_manager,
            )
            if not ok_cls and cls_viol is not None:
                return False, cls_viol
        eff = self.resolve_effective(
            tenant_id=tenant_id,
            owner_id=owner_id,
            user_account_manager=user_account_manager,
            team_budget_cap_manager=team_budget_cap_manager,
        )
        if eff["is_admin"]:
            return True, None
        gr = eff.get("guardrail")
        if gr is not None:
            if mcp_tool and mcp_tool in (gr.get("blocked_mcp_tools") or []):
                return False, {
                    "code": "GuardrailViolation",
                    "status_code": 403,
                    "guardrail_id": gr["id"],
                    "guardrail_name": gr["name"],
                    "rule": "blocked_mcp_tools",
                    "message": f"Guardrail '{gr['name']}' blocks MCP tool '{mcp_tool}' for your account/team.",
                }
            if gpus is not None and int(gpus) > int(gr.get("max_gpus_per_job", 999)):
                return False, {
                    "code": "GuardrailViolation",
                    "status_code": 403,
                    "guardrail_id": gr["id"],
                    "guardrail_name": gr["name"],
                    "rule": "max_gpus_per_job",
                    "message": (
                        f"Requested {gpus} GPU(s) exceeds Guardrail '{gr['name']}' limit "
                        f"of {gr['max_gpus_per_job']} GPU(s) per job."
                    ),
                }
            if gpus is not None and int(gpus) > 0 and int(gr.get("max_concurrent_gpus", 0)) > 0:
                active = self.compute_active_gpus(
                    tenant_id=tenant_id,
                    owner_id=owner_id,
                    smart_allocator_manager=smart_allocator_manager,
                    scheduling_policy_engine=scheduling_policy_engine,
                )
                max_conc = int(gr["max_concurrent_gpus"])
                if active + int(gpus) > max_conc:
                    return False, {
                        "code": "GuardrailViolation",
                        "status_code": 403,
                        "guardrail_id": gr["id"],
                        "guardrail_name": gr["name"],
                        "rule": "max_concurrent_gpus",
                        "active_gpus": active,
                        "requested_gpus": int(gpus),
                        "max_concurrent_gpus": max_conc,
                        "message": (
                            f"Active ({active}) + requested ({gpus}) GPUs exceeds Guardrail '{gr['name']}' "
                            f"concurrent limit of {max_conc} GPU(s)."
                        ),
                    }
            allowed_skus = list(gr.get("allowed_skus") or [])
            if gpu_sku and allowed_skus and gpu_sku not in allowed_skus:
                return False, {
                    "code": "GuardrailViolation",
                    "status_code": 403,
                    "guardrail_id": gr["id"],
                    "guardrail_name": gr["name"],
                    "rule": "allowed_skus",
                    "message": (
                        f"GPU SKU '{gpu_sku}' is not permitted by Guardrail '{gr['name']}' "
                        f"(allowed: {', '.join(allowed_skus)})."
                    ),
                }
            if duration_hours is not None and float(duration_hours) > float(
                gr.get("max_duration_hours", 9999)
            ):
                return False, {
                    "code": "GuardrailViolation",
                    "status_code": 403,
                    "guardrail_id": gr["id"],
                    "guardrail_name": gr["name"],
                    "rule": "max_duration_hours",
                    "message": (
                        f"Requested duration {duration_hours}h exceeds Guardrail '{gr['name']}' limit "
                        f"of {gr['max_duration_hours']}h."
                    ),
                }
            if priority_tier in {"urgent", "emergency"} and not bool(
                gr.get("allow_urgent_expedite", False)
            ):
                return False, {
                    "code": "GuardrailViolation",
                    "status_code": 403,
                    "guardrail_id": gr["id"],
                    "guardrail_name": gr["name"],
                    "rule": "allow_urgent_expedite",
                    "message": f"Urgent priority is not enabled under Guardrail '{gr['name']}'.",
                }
            max_ephem_gib = float(gr.get("max_ephemeral_storage_gib") or 0)
            if (
                storage_gib is not None
                and max_ephem_gib > 0.0
                and float(storage_gib) > max_ephem_gib
            ):
                return False, {
                    "code": "StorageQuotaExceeded",
                    "status_code": 403,
                    "guardrail_id": gr["id"],
                    "guardrail_name": gr["name"],
                    "rule": "max_ephemeral_storage_gib",
                    "requested_gib": float(storage_gib),
                    "limit_gib": max_ephem_gib,
                    "message": (
                        f"Requested ephemeral scratch storage {storage_gib} GiB exceeds Guardrail "
                        f"'{gr['name']}' limit of {max_ephem_gib} GiB."
                    ),
                }
        # Personal monthly budget cap enforcement (explicit user override, or guardrail monthly budget)
        personal_lim = int(eff.get("personal_budget_microcredits") or 0)
        if personal_lim <= 0 and gr is not None:
            personal_lim = int(gr.get("monthly_budget_microcredits") or 0)
        personal_spent = int(eff.get("personal_spent_microcredits") or 0)
        if personal_lim > 0 and (
            (
                estimated_microcredits > 0
                and (personal_spent + int(estimated_microcredits)) > personal_lim
            )
            or (gpus is not None and personal_spent >= personal_lim)
        ):
            return False, {
                "code": "BudgetCapExceeded",
                "status_code": 402,
                "username": eff["username"],
                "rule": "personal_monthly_budget",
                "spent_microcredits": personal_spent,
                "estimated_microcredits": int(estimated_microcredits),
                "limit_microcredits": personal_lim,
                "message": (
                    f"Personal monthly budget cap exceeded for '{eff['username']}' "
                    f"({personal_spent} + {estimated_microcredits} > {personal_lim} µC)."
                ),
            }
        # Team concurrent GPU quota enforcement
        team_max_gpus = int(eff.get("team_max_concurrent_gpus") or 0)
        if team_max_gpus > 0 and gpus is not None and int(gpus) > 0:
            team_active = self.compute_team_active_gpus(
                tenant_id=tenant_id,
                team_id=str(eff.get("team_id") or "default"),
                user_account_manager=user_account_manager,
                smart_allocator_manager=smart_allocator_manager,
                scheduling_policy_engine=scheduling_policy_engine,
            )
            if (team_active + int(gpus)) > team_max_gpus:
                return False, {
                    "code": "TeamQuotaExceeded",
                    "status_code": 403,
                    "team_id": eff["team_id"],
                    "rule": "team_max_concurrent_gpus",
                    "active_gpus": team_active,
                    "requested_gpus": int(gpus),
                    "limit_gpus": team_max_gpus,
                    "message": (
                        f"Team '{eff['team_id']}' concurrent GPU quota exceeded "
                        f"({team_active} active + {gpus} requested > {team_max_gpus} GPUs)."
                    ),
                }
        # Team hard budget cap enforcement
        team_lim = int(eff.get("team_budget_microcredits") or 0)
        team_spent = int(eff.get("team_spent_microcredits") or 0)
        if (
            team_lim > 0
            and eff.get("team_exceed_action") == "block"
            and (team_spent + max(0, int(estimated_microcredits))) > team_lim
        ):
            return False, {
                "code": "BudgetCapExceeded",
                "status_code": 402,
                "team_id": eff["team_id"],
                "rule": "team_monthly_budget",
                "message": (
                    f"Team '{eff['team_id']}' monthly budget cap exceeded "
                    f"({team_spent}/{team_lim} µC)."
                ),
            }
        return True, None


def register_guardrail_profile_routes(
    app,
    uow_factory,
    run,
    token_parser,
    *,
    state_store: PlatformStateStore | None = None,
) -> GuardrailProfileManager:
    mgr = GuardrailProfileManager(state_store=state_store)
    app.state.guardrail_profile_manager = mgr

    @app.get("/api/v1/guardrails/profiles", include_in_schema=False)
    def list_guardrail_profiles_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        items = mgr.list_profiles(tid)
        return JSONResponse({"items": items, "count": len(items)})

    @app.get("/api/v1/guardrails/effective", include_in_schema=False)
    def get_effective_guardrail_route(authorization: str | None = Header(default=None)):
        tid, owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        eff = mgr.resolve_effective(
            tenant_id=tid,
            owner_id=owner,
            user_account_manager=getattr(app.state, "user_account_manager", None),
            team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
        )
        eff["active_gpus"] = mgr.compute_active_gpus(
            tenant_id=tid,
            owner_id=owner,
            smart_allocator_manager=getattr(app.state, "smart_gpu_allocator_manager", None),
            scheduling_policy_engine=getattr(app.state, "scheduler_engine", None),
        )
        return JSONResponse(eff)

    @app.post("/api/v1/guardrails/profiles", include_in_schema=False)
    async def create_guardrail_profile_route(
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
            rec = mgr.upsert_profile(
                tenant_id=tid,
                profile_id=body.get("id"),
                name=str(body.get("name", "")),
                description=str(body.get("description", "")),
                badge=str(body.get("badge", "🛡️ Custom")),
                max_gpus_per_job=int(body.get("max_gpus_per_job", 2)),
                max_concurrent_gpus=int(body.get("max_concurrent_gpus", 4)),
                max_duration_hours=int(body.get("max_duration_hours", 24)),
                monthly_budget_microcredits=int(body.get("monthly_budget_microcredits", 100000)),
                allowed_skus=body.get("allowed_skus")
                if body.get("allowed_skus") is not None
                else (body.get("allowed_gpu_skus") or []),
                allowed_clusters=body.get("allowed_clusters") or [],
                blocked_mcp_tools=body.get("blocked_mcp_tools") or [],
                allow_urgent_expedite=bool(
                    body.get("allow_urgent_expedite")
                    if "allow_urgent_expedite" in body
                    else body.get("allow_expedite", False)
                ),
                max_persistent_storage_gib=int(body.get("max_persistent_storage_gib") or 0),
                max_team_persistent_storage_gib=int(
                    body.get("max_team_persistent_storage_gib") or 0
                ),
                max_ephemeral_storage_gib=int(body.get("max_ephemeral_storage_gib") or 0),
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(rec, status_code=201)

    @app.put("/api/v1/guardrails/profiles/{profile_id}", include_in_schema=False)
    async def update_guardrail_profile_route(
        profile_id: str, request: Request, authorization: str | None = Header(default=None)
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
            rec = mgr.upsert_profile(
                tenant_id=tid,
                profile_id=profile_id,
                name=str(body.get("name", profile_id)),
                description=str(body.get("description", "")),
                badge=str(body.get("badge", "🛡️ Custom")),
                max_gpus_per_job=int(body.get("max_gpus_per_job", 2)),
                max_concurrent_gpus=int(body.get("max_concurrent_gpus", 4)),
                max_duration_hours=int(body.get("max_duration_hours", 24)),
                monthly_budget_microcredits=int(body.get("monthly_budget_microcredits", 100000)),
                allowed_skus=body.get("allowed_skus")
                if body.get("allowed_skus") is not None
                else (body.get("allowed_gpu_skus") or []),
                allowed_clusters=body.get("allowed_clusters") or [],
                blocked_mcp_tools=body.get("blocked_mcp_tools") or [],
                allow_urgent_expedite=bool(
                    body.get("allow_urgent_expedite")
                    if "allow_urgent_expedite" in body
                    else body.get("allow_expedite", False)
                ),
                max_persistent_storage_gib=int(body.get("max_persistent_storage_gib") or 0),
                max_team_persistent_storage_gib=int(
                    body.get("max_team_persistent_storage_gib") or 0
                ),
                max_ephemeral_storage_gib=int(body.get("max_ephemeral_storage_gib") or 0),
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(rec)

    @app.delete("/api/v1/guardrails/profiles/{profile_id}", include_in_schema=False)
    def delete_guardrail_profile_route(
        profile_id: str, authorization: str | None = Header(default=None)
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
            ok = mgr.delete_profile(tid, profile_id)
        except ValueError as exc:
            return JSONResponse(
                {"error": {"code": "PresetProtected", "message": str(exc)}}, status_code=400
            )
        if not ok:
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Guardrail profile not found"}},
                status_code=404,
            )
        return JSONResponse({"deleted": True, "id": profile_id})

    @app.get("/api/v1/teams/governance", include_in_schema=False)
    def list_teams_governance_route(authorization: str | None = Header(default=None)):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="monitoring:read",
        )
        items = mgr.list_teams(
            tid,
            user_account_manager=getattr(app.state, "user_account_manager", None),
            team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
            smart_allocator_manager=getattr(app.state, "smart_gpu_allocator_manager", None),
            scheduling_policy_engine=getattr(app.state, "scheduler_engine", None),
        )
        return JSONResponse({"items": items, "count": len(items)})

    @app.post("/api/v1/teams/governance", include_in_schema=False)
    async def upsert_team_governance_route(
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
            raw_action = (
                str(
                    body.get("exceed_action")
                    if body.get("exceed_action") is not None
                    else body.get("overage_policy", "block")
                )
                .strip()
                .lower()
            )
            if raw_action == "downgrade_spot":
                raw_action = "downgrade_to_spot"
            rec = mgr.upsert_team(
                tenant_id=tid,
                team_id=str(body.get("team_id", "")),
                display_name=str(body.get("display_name", "")),
                description=str(body.get("description", "")),
                default_guardrail_id=str(
                    body.get("default_guardrail_id", "gr-standard-researcher")
                ),
                monthly_budget_microcredits=int(body.get("monthly_budget_microcredits", 250000)),
                max_concurrent_gpus=int(body.get("max_concurrent_gpus", 0)),
                exceed_action=raw_action,
                team_budget_cap_manager=getattr(app.state, "team_budget_cap_manager", None),
            )
        except (ValueError, TypeError) as exc:
            return JSONResponse(
                {"error": {"code": "InvalidInput", "message": str(exc)}}, status_code=422
            )
        return JSONResponse(rec, status_code=201)

    @app.delete("/api/v1/teams/governance/{team_id}", include_in_schema=False)
    def delete_team_governance_route(
        team_id: str, authorization: str | None = Header(default=None)
    ):
        tid, _owner = authenticate_actor_or_api_key(
            uow_factory,
            run,
            token_parser,
            authorization,
            api_key_store=getattr(app.state, "api_key_store", None),
            required_scope="ops:admin",
        )
        if not mgr.delete_team(tid, team_id):
            return JSONResponse(
                {"error": {"code": "NotFound", "message": "Team not found"}}, status_code=404
            )
        return JSONResponse({"deleted": True, "team_id": team_id})

    return mgr
