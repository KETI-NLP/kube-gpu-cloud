import re
from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import Header, Query, Response
from pydantic import BaseModel, Field

from gpu_platform.application.access_leases import AccessLeaseService
from gpu_platform.domain.models import Problem
from gpu_platform.transport.schemas import Input


class AccessReason(Input):
    reason: str = Field(min_length=1, max_length=256, pattern=r"\S")


class AccessRenew(AccessReason):
    ttl_seconds: int = Field(strict=True, ge=60, le=3600)


class AccessRequest(AccessRenew):
    project_id: UUID
    agent_id: UUID
    source_id: UUID
    cluster_uid: str = Field(min_length=1, max_length=128)
    namespace_uid: UUID
    profile: Literal[
        "workload-observer", "project-observer", "workload-log-reader", "project-log-reader"
    ] = "workload-observer"


class ServingAccessRequest(AccessRenew):
    project_id: UUID
    serving_group_id: UUID
    lws_uid: UUID
    cluster_uid: UUID
    namespace_uid: UUID
    profile: Literal["workload-observer", "project-observer"] = "workload-observer"


class AccessLeaseView(BaseModel):
    id: UUID
    position: int
    tenant_id: UUID
    project_id: UUID
    principal_id: UUID
    agent_id: UUID | None
    source_id: UUID | None
    serving_group_id: UUID | None = None
    serving_lws_uid: UUID | None = None
    cluster_uid: str
    namespace: str
    namespace_uid: UUID
    principal_revision: int
    membership_revision: int
    agent_revision: int | None
    profile: Literal[
        "workload-observer", "project-observer", "workload-log-reader", "project-log-reader"
    ]
    profile_version: Literal[1]
    policy_version: Literal[1]
    state: Literal["Requested", "Approved", "Denied", "Revoked"]
    effective_state: Literal["Requested", "Approved", "Denied", "Revoked", "Expired", "Invalidated"]
    eligibility_reason: (
        Literal["AuthorityChanged", "TargetChanged", "ApproverChanged", "DeadlineReached"] | None
    )
    revision: int
    revocation_generation: int
    requested_ttl_seconds: int
    created_at: datetime
    expires_at: datetime
    max_expires_at: datetime
    approved_by: UUID | None
    approver_revision: int | None
    reason: str
    evaluated_at: datetime
    credentials_available: bool
    provisioning_state: Literal[
        "Unavailable", "Provisioning", "Active", "Failed", "Invalidated", "Expired"
    ]


class AccessLeasePage(BaseModel):
    items: list[AccessLeaseView]
    next_after_position: int | None


class AccessLeaseEvent(BaseModel):
    revision: int
    actor_id: UUID
    kind: str
    body: dict
    created_at: datetime


class AccessLeaseEvents(BaseModel):
    items: list[AccessLeaseEvent]
    next_after_revision: int | None


def register_access_leases(app, service, run, token, key, sessions=None):
    leases = AccessLeaseService(service.uow)
    path = "/api/v1/cluster-access-leases"

    def project(row, login):
        if sessions:
            current = sessions.status(login, row["id"])
            row["provisioning_state"] = current["effective_state"]
            row["credentials_available"] = current["credentials_available"]
            if current["lease_revision"] != row["revision"]:
                row["provisioning_state"] = "Invalidated"
                row["credentials_available"] = False
        return row

    def response_headers(response, row=None):
        response.headers["Cache-Control"] = "no-store"
        if row:
            response.headers["ETag"] = f'"{row["revision"]}"'

    @app.post(path, response_model=AccessLeaseView, status_code=201)
    def request(
        body: AccessRequest | ServingAccessRequest,
        response: Response,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        row = run(
            lambda: leases.request(
                token(authorization), body.model_dump(mode="json"), key(idempotency_key)
            )
        )
        response_headers(response, row)
        return run(lambda: project(row, token(authorization)))

    @app.get(path, response_model=AccessLeasePage)
    def page(
        response: Response,
        project_id: UUID,
        after_position: int = Query(default=0, ge=0, le=2**63 - 1),
        limit: int = Query(default=50, ge=1, le=200),
        authorization: str | None = Header(default=None),
    ):
        response_headers(response)
        result = run(
            lambda: leases.read(
                token(authorization), project_id=project_id, after=after_position, limit=limit
            )
        )
        result["items"] = run(
            lambda: [project(row, token(authorization)) for row in result["items"]]
        )
        return result

    @app.get(path + "/{lease_id}", response_model=AccessLeaseView)
    def detail(
        lease_id: UUID, response: Response, authorization: str | None = Header(default=None)
    ):
        row = run(lambda: leases.read(token(authorization), lease_id=lease_id))
        response_headers(response, row)
        return run(lambda: project(row, token(authorization)))

    @app.get(path + "/{lease_id}/events", response_model=AccessLeaseEvents)
    def events(
        lease_id: UUID,
        response: Response,
        after_revision: int = Query(default=0, ge=0, le=2**63 - 1),
        limit: int = Query(default=50, ge=1, le=200),
        authorization: str | None = Header(default=None),
    ):
        response_headers(response)
        return run(
            lambda: leases.read(
                token(authorization),
                lease_id=lease_id,
                events=True,
                after=after_revision,
                limit=limit,
            )
        )

    def mutation(action, schema):
        # Explicit body annotation allows FastAPI to generate each concrete input contract.
        def change(
            lease_id: UUID,
            body,
            response: Response,
            authorization: str | None = Header(default=None),
            idempotency_key: str | None = Header(default=None),
            if_match: str | None = Header(default=None),
        ):
            if if_match is None:
                raise Problem("PreconditionRequired", 428, "If-Match가 필요합니다.")
            if not re.fullmatch(r'"[1-9][0-9]{0,18}"', if_match) or int(if_match[1:-1]) > 2**63 - 1:
                raise Problem("InvalidRevision", 400, "If-Match 형식이 잘못되었습니다.")
            row = run(
                lambda: leases.change(
                    token(authorization),
                    lease_id,
                    action,
                    body.model_dump(mode="json"),
                    int(if_match[1:-1]),
                    key(idempotency_key),
                )
            )
            response_headers(response, row)
            return run(lambda: project(row, token(authorization)))

        change.__annotations__["body"] = schema
        app.post(
            path + "/{lease_id}:" + action,
            response_model=AccessLeaseView,
            name="access_lease_" + action,
        )(change)

    for action in ("approve", "deny", "revoke", "renew"):
        mutation(action, AccessRenew if action == "renew" else AccessReason)
