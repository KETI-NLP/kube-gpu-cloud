import re
from typing import Literal
from uuid import UUID

from fastapi import Header, Query
from fastapi.responses import JSONResponse
from pydantic import AwareDatetime, BaseModel, Field, field_validator

from gpu_platform.application.recovery import RecoveryService
from gpu_platform.domain.models import Problem
from gpu_platform.transport.agent_schemas import Allocation
from gpu_platform.transport.credit_schemas import Reason
from gpu_platform.transport.group_schemas import GroupReference, GroupScope


class Issuer(Reason):
    id: UUID
    project_id: UUID
    owner_id: UUID
    public_key: str = Field(pattern=r"^[a-f0-9]{64}$")
    cluster_uid: str = Field(min_length=1, max_length=128, pattern=r"^[a-zA-Z0-9._:-]+$")
    namespace: str = Field(min_length=1, max_length=63, pattern=r"^[a-z0-9]([-a-z0-9]*[a-z0-9])?$")
    namespace_uid: UUID
    node_uid: UUID
    backend: Literal["fixture-v1", "kubernetes-job-v1", "kubernetes-ddp-v1"]
    group_scope: GroupScope | None = None


class Challenge(Reason):
    issuer_id: UUID


class ClosedAllocation(Allocation):
    ended_at: AwareDatetime


class CommonEvidenceBody(Reason):
    challenge_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    cluster_uid: str = Field(min_length=1, max_length=128)
    namespace_uid: UUID
    node_uid: UUID
    job_uid: UUID
    observed_at: AwareDatetime
    terminal_job: Literal[True]
    snapshot_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    allocations: list[ClosedAllocation] = Field(min_length=1, max_length=128)


class EvidenceBody(CommonEvidenceBody):
    schema_version: Literal[1]


class GroupEvidenceBody(CommonEvidenceBody):
    schema_version: Literal[2]
    group: GroupReference


class Evidence(Reason):
    body: dict
    signature: str = Field(pattern=r"^[a-f0-9]{128}$")

    @field_validator("body")
    @classmethod
    def validate_body(cls, value):
        (GroupEvidenceBody if value.get("schema_version") == 2 else EvidenceBody).model_validate(
            value
        )
        # Preserve the exact signed JSON; do not normalize timestamp spelling before verification.
        return value


class Decision(Reason):
    decision: Literal["Approved", "Rejected"]


class IssuerView(BaseModel):
    id: UUID
    tenant_id: UUID
    project_id: UUID
    owner_id: UUID
    public_key: str
    cluster_uid: str
    namespace: str
    namespace_uid: UUID
    node_uid: UUID
    backend: Literal["fixture-v1", "kubernetes-job-v1", "kubernetes-ddp-v1"]
    group_scope: GroupScope | None = None
    disabled: bool
    revision: int
    created_at: AwareDatetime


class RecoveryView(BaseModel):
    id: UUID
    tenant_id: UUID
    project_id: UUID
    workload_id: UUID
    attempt_id: UUID
    issuer_id: UUID
    requester_id: UUID
    body: dict = Field(
        description="Immutable canonical challenge; preserve exact JSON for its SHA-256 digest and observer input."
    )
    body_hash: str
    source_hash: str
    reason: str
    created_at: AwareDatetime
    expires_at: AwareDatetime
    state: Literal["Pending", "EvidenceReady", "Approved", "Rejected"]
    revision: int
    decider_id: UUID | None
    decision_reason: str | None


class IssuerPage(BaseModel):
    items: list[IssuerView]
    next_after_id: UUID | None


class RecoveryPage(BaseModel):
    items: list[RecoveryView]
    next_after_id: UUID | None


class Mismatch(BaseModel):
    id: UUID


class QuotaMismatch(Mismatch):
    scope_type: str


class ReconciliationView(BaseModel):
    project_id: UUID
    as_of: AwareDatetime
    consistent: bool
    quota_mismatches: list[QuotaMismatch]
    rounding_mismatches: list[Mismatch]
    hold_mismatches: list[Mismatch]
    truncated: bool
    unknown_reservations: int
    repair_performed: Literal[False]


def register_recovery(app, service, run, token, key):
    recovery = RecoveryService(service.uow)

    def mutate(credential, action, target, body, if_match, idempotency_key):
        if if_match is None:
            raise Problem("PreconditionRequired", 428, "If-Match가 필요합니다.")
        if (
            len(if_match) > 21
            or not re.fullmatch(r'"(0|[1-9][0-9]*)"', if_match)
            or int(if_match[1:-1]) >= 2**63 - 1
        ):
            raise Problem("InvalidRevision", 400, "If-Match 형식이 잘못되었습니다.")
        k = key(idempotency_key)
        result = run(
            lambda: recovery.mutate(
                credential,
                action,
                target,
                body.model_dump(mode="json", exclude_none=True),
                int(if_match[1:-1]),
                k,
            )
        )
        (IssuerView if action in {"register", "revoke"} else RecoveryView).model_validate(result)
        return JSONResponse(result, headers={"ETag": f'"{result["revision"]}"'})

    @app.post("/api/v1/recovery/issuers", response_model=IssuerView)
    def register(
        body: Issuer,
        authorization: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        return mutate(token(authorization), "register", None, body, if_match, idempotency_key)

    @app.post("/api/v1/recovery/issuers/{issuer_id}:revoke", response_model=IssuerView)
    def revoke(
        issuer_id: UUID,
        body: Reason,
        authorization: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        return mutate(token(authorization), "revoke", issuer_id, body, if_match, idempotency_key)

    @app.get("/api/v1/recovery/issuers", response_model=IssuerPage)
    def issuers(
        project_id: UUID,
        limit: int = Query(default=50, ge=1, le=200),
        after_id: UUID | None = None,
        authorization: str | None = Header(default=None),
    ):
        return run(
            lambda: recovery.read(token(authorization), "issuers", project_id, limit, after_id)
        )

    @app.post("/api/v1/workloads/{workload_id}/recovery", response_model=RecoveryView)
    def challenge(
        workload_id: UUID,
        body: Challenge,
        authorization: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        return mutate(
            token(authorization), "challenge", workload_id, body, if_match, idempotency_key
        )

    @app.get("/api/v1/workloads/{workload_id}/recovery", response_model=RecoveryPage)
    def requests(
        workload_id: UUID,
        limit: int = Query(default=50, ge=1, le=200),
        after_id: UUID | None = None,
        authorization: str | None = Header(default=None),
    ):
        return run(
            lambda: recovery.read(token(authorization), "requests", workload_id, limit, after_id)
        )

    @app.get("/api/v1/recovery/{challenge_id}", response_model=RecoveryView)
    def show(challenge_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: recovery.read(token(authorization), "challenge", challenge_id))

    @app.post("/api/v1/recovery/{challenge_id}/evidence", response_model=RecoveryView)
    def evidence(
        challenge_id: UUID,
        body: Evidence,
        authorization: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        return mutate(
            token(authorization), "evidence", challenge_id, body, if_match, idempotency_key
        )

    @app.post("/api/v1/recovery/{challenge_id}:decide", response_model=RecoveryView)
    def decide(
        challenge_id: UUID,
        body: Decision,
        authorization: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        return mutate(token(authorization), "decide", challenge_id, body, if_match, idempotency_key)

    @app.get("/api/v1/accounting/reconciliation", response_model=ReconciliationView)
    def reconciliation(project_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: recovery.read(token(authorization), "reconcile", project_id))
