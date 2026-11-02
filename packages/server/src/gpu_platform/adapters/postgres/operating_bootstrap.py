"""Atomic database-owner provisioning, separate from local test fixtures."""

import hashlib
import secrets
from collections import Counter
from collections.abc import Callable
from typing import Annotated, Literal
from uuid import UUID

import psycopg
from gpu_platform_contracts.agent_routes import AgentRoute
from gpu_platform_contracts.planning import canonical
from gpu_platform_contracts.training_routes import TrainingAgentRoute
from gpu_platform_contracts.workloads import PolicySnapshot
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    model_serializer,
    model_validator,
)

from gpu_platform.adapters.oidc import https_url
from gpu_platform.adapters.postgres.credit_execution import CreditExecution
from gpu_platform.adapters.postgres.credit_management import CreditManagement
from gpu_platform.adapters.postgres.credits import Credits
from gpu_platform.adapters.postgres.user_workloads import UserWorkloads
from gpu_platform.domain.credits import Rate
from gpu_platform.domain.execution_window import DEFAULT_START_WINDOW_MS, MAX_START_WINDOW_MS
from gpu_platform.domain.models import Actor

Name = Annotated[
    str, StringConstraints(pattern=r"^[A-Za-z0-9][A-Za-z0-9._:/-]{0,99}$", strict=True)
]
Subject = Annotated[str, StringConstraints(min_length=1, max_length=512, strict=True)]
Sha256 = Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{64}$", strict=True)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class PrincipalSpec(StrictModel):
    id: UUID
    subject: Subject
    oidc_subject: Subject
    policy_admin: bool = Field(strict=True, default=False)


class TeamSpec(StrictModel):
    id: UUID


class MembershipSpec(StrictModel):
    principal_id: UUID
    role: Literal["researcher", "manager"]


class ProjectSpec(StrictModel):
    id: UUID
    name: Subject
    billing_team_id: UUID
    memberships: tuple[MembershipSpec, ...] = Field(min_length=1, max_length=10000)


class PoolSpec(StrictModel):
    id: UUID
    physical_id: UUID
    name: Subject


class QuotaSpec(StrictModel):
    id: UUID
    scope_type: Literal["tenant", "principal", "team", "project", "pool", "physical"]
    scope_id: UUID
    gpu_cap: int = Field(strict=True, ge=0, le=2**63 - 1)
    cpu_cap: int = Field(strict=True, ge=0, le=2**63 - 1)
    memory_cap: int = Field(strict=True, ge=0, le=2**60)
    max_elapsed_ms: int = Field(strict=True, ge=1, le=604800000)


class RateSpec(StrictModel):
    tier: Name
    resource_class: Name
    meter: Literal["gpu", "cpu", "memory"]
    basis_quantity: int = Field(strict=True, ge=1, le=10**38 - 1)
    basis_ms: int = Field(strict=True, ge=1, le=10**38 - 1)
    price_microcredits: int = Field(strict=True, ge=0, le=10**38 - 1)

    def domain(self):
        return Rate(**self.model_dump())


class RateVersionSpec(StrictModel):
    id: UUID
    effective_at: AwareDatetime
    rows: tuple[RateSpec, ...] = Field(min_length=3, max_length=1000)


class BindingSpec(StrictModel):
    project_id: UUID
    kind: Literal[
        "training",
        "cpu-smoke",
        "gpu-smoke",
        "ddp-smoke",
        "serving-lws",
        "ddp-volcano-smoke",
        "user-container",
        "user-torchrun",
        "user-lws",
    ]
    tier: Name
    classes: dict[Literal["gpu", "cpu", "memory"], Name]
    cleanup_margin_ms: int = Field(strict=True, ge=0, le=3600000)
    start_window_ms: int = Field(
        default=DEFAULT_START_WINDOW_MS,
        strict=True,
        ge=DEFAULT_START_WINDOW_MS,
        le=MAX_START_WINDOW_MS,
    )

    @model_serializer(mode="wrap")
    def canonical_allowance(self, handler):
        result = handler(self)
        # Old bootstrap hashes/replays remain byte-compatible with their default window.
        if self.start_window_ms == DEFAULT_START_WINDOW_MS:
            result.pop("start_window_ms", None)
        return result

    @model_validator(mode="after")
    def all_meters(self):
        if set(self.classes) != {"gpu", "cpu", "memory"}:
            raise ValueError("all three meter classes are required")
        return self


class BudgetSpec(StrictModel):
    scope_type: Literal["tenant", "principal", "team", "project"]
    scope_id: UUID
    limit_microcredits: int = Field(strict=True, ge=0, le=10**38 - 1)


class GrantSpec(StrictModel):
    project_id: UUID
    amount_microcredits: int = Field(strict=True, ge=1, le=10**38 - 1)


class WorkloadPolicySpec(StrictModel):
    enabled: bool = Field(strict=True)
    policy: PolicySnapshot


class AgentSpec(StrictModel):
    id: UUID
    project_id: UUID
    source_id: UUID
    cluster_uid: Subject
    namespace: Subject
    token_sha256: Sha256
    runtime: Literal["kubernetes-user-cpu-experimental", "kubernetes-user-training-experimental"]
    routing: dict

    @model_validator(mode="after")
    def route_contract(self):
        if self.runtime == "kubernetes-user-cpu-experimental":
            AgentRoute.model_validate(self.routing)
        else:
            TrainingAgentRoute.model_validate(self.routing)
        return self


class OperatingBootstrapSpec(StrictModel):
    contract: Literal["operating-bootstrap-v1"]
    bootstrap_id: UUID
    tenant_id: UUID
    issuer: Annotated[str, StringConstraints(min_length=1, max_length=2048, strict=True)]
    administrator_id: UUID
    reason: Annotated[str, StringConstraints(min_length=1, max_length=500, strict=True)]
    principals: tuple[PrincipalSpec, ...] = Field(min_length=1, max_length=10000)
    teams: tuple[TeamSpec, ...] = Field(min_length=1, max_length=10000)
    projects: tuple[ProjectSpec, ...] = Field(min_length=1, max_length=10000)
    pools: tuple[PoolSpec, ...] = Field(min_length=1, max_length=10000)
    quotas: tuple[QuotaSpec, ...] = Field(min_length=1, max_length=50000)
    rate_version: RateVersionSpec
    bindings: tuple[BindingSpec, ...] = Field(min_length=1, max_length=10000)
    budgets: tuple[BudgetSpec, ...] = Field(min_length=1, max_length=50000)
    grants: tuple[GrantSpec, ...] = Field(min_length=1, max_length=10000)
    workload_policies: tuple[WorkloadPolicySpec, ...] = Field(min_length=1, max_length=10000)
    agents: tuple[AgentSpec, ...] = Field(min_length=1, max_length=10000)
    enable_credit: Literal[True]

    @model_validator(mode="after")
    def graph(self):
        https_url(self.issuer)
        principals = {p.id: p for p in self.principals}
        teams = {t.id for t in self.teams}
        projects = {p.id for p in self.projects}
        pools = {p.id for p in self.pools}
        physical = {p.physical_id for p in self.pools}
        if len(principals) != len(self.principals) or len(teams) != len(self.teams):
            raise ValueError("duplicate principal or team")
        if len(projects) != len(self.projects) or len(pools) != len(self.pools):
            raise ValueError("duplicate project or pool")
        if (
            self.administrator_id not in principals
            or not principals[self.administrator_id].policy_admin
        ):
            raise ValueError("designated administrator must be a policy administrator")
        if len({p.subject for p in self.principals}) != len(self.principals) or len(
            {p.oidc_subject for p in self.principals}
        ) != len(self.principals):
            raise ValueError("principal subjects must be distinct")
        for project in self.projects:
            if project.billing_team_id not in teams:
                raise ValueError("project billing team is missing")
            members = [m.principal_id for m in project.memberships]
            if len(set(members)) != len(members) or not set(members) <= set(principals):
                raise ValueError("project membership is invalid")
            if not any(
                m.principal_id == self.administrator_id and m.role == "manager"
                for m in project.memberships
            ):
                raise ValueError("administrator must manage every initial project")
        if set(principals) - {m.principal_id for p in self.projects for m in p.memberships}:
            raise ValueError("every principal needs an initial project membership")

        expected_quota = {
            ("tenant", self.tenant_id),
            *(("principal", x) for x in principals),
            *(("team", x) for x in teams),
            *(("project", x) for x in projects),
            *(("pool", x) for x in pools),
            *(("physical", x) for x in physical),
        }
        actual_quota = {(q.scope_type, q.scope_id) for q in self.quotas}
        if len(actual_quota) != len(self.quotas) or actual_quota != expected_quota:
            raise ValueError("exact quota coverage is required")
        expected_budget = {
            ("tenant", self.tenant_id),
            *(("principal", x) for x in principals),
            *(("team", x) for x in teams),
            *(("project", x) for x in projects),
        }
        actual_budget = {(b.scope_type, b.scope_id) for b in self.budgets}
        if len(actual_budget) != len(self.budgets) or actual_budget != expected_budget:
            raise ValueError("exact Credit budget coverage is required")
        if Counter(g.project_id for g in self.grants) != Counter({p: 1 for p in projects}):
            raise ValueError("exactly one initial grant per project is required")
        if len({(b.project_id, b.kind) for b in self.bindings}) != len(self.bindings) or any(
            b.project_id not in projects for b in self.bindings
        ):
            raise ValueError("Credit binding project/kind must be unique and known")
        rates = tuple(r.domain() for r in self.rate_version.rows)
        available = {(r.tier, r.resource_class, r.meter) for r in rates}
        for binding in self.bindings:
            if any((binding.tier, binding.classes[m], m) not in available for m in binding.classes):
                raise ValueError("Credit binding references a missing rate")
        for item in self.workload_policies:
            policy = item.policy
            if (
                policy.project_id not in projects
                or policy.pool_id not in pools
                or policy.revision != 1
            ):
                raise ValueError("initial policy scope/revision is invalid")
            if item.enabled and not policy.allowed_adapters:
                raise ValueError("enabled initial policy needs at least one adapter")
            required = {
                {
                    "container-v1": "user-container",
                    "torchrun-v1": "user-torchrun",
                    "lws-v1": "user-lws",
                }.get(a)
                for a in policy.allowed_adapters
            }
            if None in required or not required <= {
                b.kind for b in self.bindings if b.project_id == policy.project_id
            }:
                raise ValueError("each allowed adapter needs its Credit binding")
        if len({(p.policy.project_id, p.policy.pool_id) for p in self.workload_policies}) != len(
            self.workload_policies
        ):
            raise ValueError("initial policy scope must be unique")
        if {p.policy.project_id for p in self.workload_policies} != projects:
            raise ValueError("every initial project needs a workload policy")
        if len({a.id for a in self.agents}) != len(self.agents) or any(
            a.project_id not in projects for a in self.agents
        ):
            raise ValueError("agent identity/project must be unique and known")
        for agent in self.agents:
            if UUID(agent.routing["pool_id"]) not in pools:
                raise ValueError("agent route references an unknown pool")
        if len({(a.cluster_uid, a.namespace) for a in self.agents}) != len(self.agents) or len(
            {a.token_sha256 for a in self.agents}
        ) != len(self.agents):
            raise ValueError("agent namespace and credential hash must be unique")
        if {a.project_id for a in self.agents} != projects:
            raise ValueError("every initial project needs a runtime agent")
        all_ids = [
            self.bootstrap_id,
            self.tenant_id,
            self.rate_version.id,
            *principals,
            *teams,
            *projects,
            *pools,
            *physical,
            *(q.id for q in self.quotas),
            *(a.id for a in self.agents),
            *(a.source_id for a in self.agents),
        ]
        if len(set(all_ids)) != len(all_ids):
            raise ValueError("entity UUIDs must not be reused")
        return self


def plan(spec: OperatingBootstrapSpec | dict):
    spec = OperatingBootstrapSpec.model_validate(spec)
    document = spec.model_dump(mode="json")
    digest = hashlib.sha256(canonical(document)).hexdigest()
    return (
        spec,
        digest,
        {
            "contract": spec.contract,
            "bootstrap_id": str(spec.bootstrap_id),
            "tenant_id": str(spec.tenant_id),
            "plan_sha256": digest,
            "counts": {
                "principals": len(spec.principals),
                "projects": len(spec.projects),
                "pools": len(spec.pools),
                "agents": len(spec.agents),
                "policies": len(spec.workload_policies),
            },
            "contains_raw_credentials": False,
            "database_writes": False,
        },
    )


def apply(
    dsn: str,
    values: OperatingBootstrapSpec | dict,
    *,
    fault: Callable[[str], None] | None = None,
):
    spec, digest, summary = plan(values)
    fault = fault or (lambda _stage: None)
    with psycopg.connect(dsn, row_factory=dict_row) as conn:
        migration = conn.execute(
            "SELECT 1 FROM public.schema_migrations WHERE name='057_operating_bootstrap.sql'"
        ).fetchone()
        if not migration:
            raise ValueError("schema057 migration is required before bootstrap")
        conn.execute("SET LOCAL lock_timeout='5s'")
        conn.execute("SET LOCAL statement_timeout='15s'")
        conn.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",
            ("operating-bootstrap:" + str(spec.bootstrap_id),),
        )
        conn.execute(
            "SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",
            ("operating-tenant:" + str(spec.tenant_id),),
        )
        existing = conn.execute(
            "SELECT * FROM control.operating_bootstraps WHERE bootstrap_id=%s OR tenant_id=%s",
            (spec.bootstrap_id, spec.tenant_id),
        ).fetchone()
        if existing:
            if (
                existing["bootstrap_id"] != spec.bootstrap_id
                or existing["tenant_id"] != spec.tenant_id
                or existing["plan_sha256"] != digest
            ):
                raise ValueError("bootstrap receipt conflicts with this tenant or input")
            return {**summary, "created": False, "completed_at": existing["completed_at"]}
        if conn.execute("SELECT 1 FROM control.tenants WHERE id=%s", (spec.tenant_id,)).fetchone():
            raise ValueError("existing tenant cannot be overwritten by bootstrap")

        conn.execute("INSERT INTO control.tenants(id) VALUES (%s)", (spec.tenant_id,))
        for principal in spec.principals:
            # This unreachable local-token verifier is random and never returned or logged.
            local_hash = hashlib.sha256(secrets.token_bytes(32)).hexdigest()
            conn.execute(
                "INSERT INTO control.principals(id,tenant_id,subject,token_hash,policy_admin) "
                "VALUES (%s,%s,%s,%s,%s)",
                (
                    principal.id,
                    spec.tenant_id,
                    principal.subject,
                    local_hash,
                    principal.policy_admin,
                ),
            )
            conn.execute(
                "INSERT INTO control.external_identities(issuer,subject,tenant_id,principal_id) "
                "VALUES (%s,%s,%s,%s)",
                (spec.issuer, principal.oidc_subject, spec.tenant_id, principal.id),
            )
        fault("identities")
        for team in spec.teams:
            conn.execute(
                "INSERT INTO control.teams(id,tenant_id) VALUES (%s,%s)",
                (team.id, spec.tenant_id),
            )
        for project in spec.projects:
            conn.execute(
                "INSERT INTO control.projects(id,tenant_id,name,billing_team_id) VALUES (%s,%s,%s,%s)",
                (project.id, spec.tenant_id, project.name, project.billing_team_id),
            )
            for member in project.memberships:
                conn.execute(
                    "INSERT INTO control.memberships(tenant_id,project_id,principal_id,role) "
                    "VALUES (%s,%s,%s,%s)",
                    (spec.tenant_id, project.id, member.principal_id, member.role),
                )
        for pool in spec.pools:
            conn.execute(
                "INSERT INTO control.pools(id,physical_id,name) VALUES (%s,%s,%s)",
                (pool.id, pool.physical_id, pool.name),
            )
        for quota in spec.quotas:
            conn.execute(
                "INSERT INTO control.quota_buckets"
                "(id,tenant_id,scope_type,scope_id,gpu_cap,cpu_cap,memory_cap,max_elapsed_ms) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    quota.id,
                    None if quota.scope_type == "physical" else spec.tenant_id,
                    quota.scope_type,
                    quota.scope_id,
                    quota.gpu_cap,
                    quota.cpu_cap,
                    quota.memory_cap,
                    quota.max_elapsed_ms,
                ),
            )
        fault("authorization")

        actor_spec = next(p for p in spec.principals if p.id == spec.administrator_id)
        actor = Actor(spec.tenant_id, actor_spec.id, actor_spec.subject, True)
        credits, management = Credits(conn), CreditManagement(conn)
        now = management.now()
        if spec.rate_version.effective_at > now:
            raise ValueError("initial Credit rate must already be effective")
        credits.publish(
            spec.tenant_id,
            spec.rate_version.id,
            spec.rate_version.effective_at,
            tuple(row.domain() for row in spec.rate_version.rows),
        )
        for binding in spec.bindings:
            management.set_binding(
                actor,
                binding.project_id,
                binding.kind,
                0,
                {
                    "version_id": spec.rate_version.id,
                    "tier": binding.tier,
                    "classes": binding.classes,
                    "cleanup_margin_ms": binding.cleanup_margin_ms,
                    "start_window_ms": binding.start_window_ms,
                },
            )
        for budget in spec.budgets:
            management.set_budget(
                actor, budget.scope_type, budget.scope_id, 0, budget.limit_microcredits
            )
        for grant in spec.grants:
            account = credits.account(spec.tenant_id, grant.project_id)
            management.grant(
                actor,
                account,
                0,
                {
                    "amount_microcredits": grant.amount_microcredits,
                    "source": "initial-bootstrap",
                    "reason": spec.reason,
                },
            )
        CreditExecution(conn).enable(actor, 0, spec.reason)
        fault("credit")

        workload_policies = UserWorkloads(conn)
        for item in spec.workload_policies:
            policy = item.policy.model_dump(mode="json")
            if item.enabled and item.policy.expires_at <= now:
                raise ValueError("enabled initial workload policy must not be expired")
            workload_policies.publish(
                actor,
                policy,
                item.enabled,
                hashlib.sha256(canonical(policy)).hexdigest(),
            )
        for agent in spec.agents:
            route = (
                AgentRoute.model_validate(agent.routing)
                if agent.runtime == "kubernetes-user-cpu-experimental"
                else TrainingAgentRoute.model_validate(agent.routing)
            )
            if route.valid_until <= now:
                raise ValueError("initial agent route must not be expired")
            conn.execute(
                "INSERT INTO control.agents"
                "(id,tenant_id,project_id,source_id,cluster_uid,namespace,token_hash,runtime,routing) "
                "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)",
                (
                    agent.id,
                    spec.tenant_id,
                    agent.project_id,
                    agent.source_id,
                    agent.cluster_uid,
                    agent.namespace,
                    agent.token_sha256,
                    agent.runtime,
                    Jsonb(agent.routing),
                ),
            )
        fault("runtime")

        durable_summary = {**summary, "database_writes": True}
        conn.execute(
            "INSERT INTO control.operating_bootstraps"
            "(bootstrap_id,tenant_id,plan_sha256,contract,actor_id,summary) "
            "VALUES (%s,%s,%s,%s,%s,%s)",
            (
                spec.bootstrap_id,
                spec.tenant_id,
                digest,
                spec.contract,
                spec.administrator_id,
                Jsonb(durable_summary),
            ),
        )
        conn.execute(
            "INSERT INTO control.audit(id,tenant_id,actor_id,action,target_id,detail) "
            "VALUES (gen_random_uuid(),%s,%s,'platform.bootstrap.offline',%s,%s)",
            (
                spec.tenant_id,
                spec.administrator_id,
                spec.bootstrap_id,
                Jsonb(
                    {
                        "authority": "database-owner-offline-v1",
                        "plan_sha256": digest,
                        "reason": spec.reason,
                        "counts": summary["counts"],
                    }
                ),
            ),
        )
        fault("receipt")
        receipt = conn.execute(
            "SELECT completed_at FROM control.operating_bootstraps WHERE bootstrap_id=%s",
            (spec.bootstrap_id,),
        ).fetchone()
        assert receipt is not None
        completed_at = receipt["completed_at"]
    return {**summary, "database_writes": True, "created": True, "completed_at": completed_at}
