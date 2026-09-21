"""Authorized inference planning and durable non-executable deployment API."""

import re
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from fastapi import Header, Query, Response
from gpu_platform_contracts.user_serving import UserServingDraft
from pydantic import BaseModel, ConfigDict, Field

from gpu_platform.application.serving import ServingDeployments, ServingPlans
from gpu_platform.application.serving_groups import ServingGroupService
from gpu_platform.domain.models import Problem


class ServingPlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    project_id: UUID
    profile: Literal["qwen25-05b-lws-v1"] = "qwen25-05b-lws-v1"
    max_allocated_seconds: Annotated[int, Field(strict=True, ge=60, le=1800)] = 300


class ServingDraftRequest(ServingPlanRequest):
    name: str = Field(strict=True, min_length=1, max_length=100, pattern=r"\S")
    pool_id: UUID


class ServingDraftView(BaseModel):
    id: UUID
    position: int
    tenant_id: UUID
    project_id: UUID
    owner_id: UUID
    name: str
    pool_id: UUID
    profile: Literal["qwen25-05b-lws-v1", "user-lws-v1"]
    max_allocated_seconds: int
    plan: dict
    state: Literal[
        "Draft",
        "Reserved",
        "ReservationUnknown",
        "ExecutionPending",
        "Submitted",
        "Stopping",
        "ExecutionUnknown",
        "Stopped",
    ]
    revision: int
    created_at: datetime
    stopped_at: datetime | None
    execution_enabled: Literal[False]
    reservation_created: bool
    reservation_active: bool
    endpoint: None


class ServingDraftPage(BaseModel):
    items: list[ServingDraftView]
    next_after_position: int | None


class ServingStopRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    reason: str = Field(min_length=1, max_length=500, pattern=r"\S")


class ServingPreflightView(BaseModel):
    deployment_id: UUID
    revision: int
    owner_id: UUID
    as_of: datetime
    expires_at: datetime
    quota: dict
    credit: dict
    known_policy_checks_pass: bool
    admission_ready: Literal[False]
    reservation_created: Literal[False]
    execution_enabled: Literal[False]
    remaining_checks: list[str]


def register_serving_plans(app, service, run, token):
    manager = ServingPlans(service.uow)

    @app.post("/api/v1/serving-plans:validate")
    def validate(body: ServingPlanRequest, authorization: str | None = Header(default=None)):
        return run(
            lambda: manager.validate(
                token(authorization), body.project_id, body.max_allocated_seconds
            )
        )


def register_serving_deployments(app, service, run, token, key):
    from gpu_platform.application.serving_reservations import ServingReservations
    from gpu_platform.application.user_serving import UserServingService
    from gpu_platform.transport.user_workloads import revision_header

    manager = ServingDeployments(service.uow)
    users = UserServingService(service.uow)
    groups = ServingGroupService(service.uow)
    path = "/api/v1/serving-deployments"

    @app.post("/api/v1/user-serving-deployments", response_model=ServingDraftView, status_code=201)
    def user_create(
        body: UserServingDraft,
        response: Response,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        row = run(
            lambda: users.create(
                token(authorization), body.model_dump(mode="json"), key(idempotency_key)
            )
        )
        response.headers["ETag"] = f'"{row["revision"]}"'
        return row

    @app.get(path + "/{deployment_id}/user-spec")
    def user_spec(deployment_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: users.intent(token(authorization), deployment_id))

    @app.post(
        "/api/v1/user-serving-deployments/{deployment_id}:reserve", response_model=ServingDraftView
    )
    def user_reserve(
        deployment_id: UUID,
        response: Response,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        credential, request_key = token(authorization), key(idempotency_key)
        revision = revision_header(if_match)
        # Resolve private intent with current owner/manager authority before reserving.
        run(lambda: users.intent(credential, deployment_id))
        row = run(
            lambda: ServingReservations(service.uow).reserve(
                credential, deployment_id, revision, request_key
            )
        )
        response.headers["ETag"] = f'"{row["revision"]}"'
        return row

    @app.post(path, response_model=ServingDraftView, status_code=201)
    def create(
        body: ServingDraftRequest,
        response: Response,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        row = run(
            lambda: manager.create(
                token(authorization), body.model_dump(mode="json"), key(idempotency_key)
            )
        )
        response.headers["ETag"] = f'"{row["revision"]}"'
        return row

    @app.get(path, response_model=ServingDraftPage)
    def page(
        project_id: UUID,
        after_position: int = Query(default=0, ge=0, le=2**63 - 1),
        limit: int = Query(default=50, ge=1, le=200),
        authorization: str | None = Header(default=None),
    ):
        return run(lambda: manager.page(token(authorization), project_id, after_position, limit))

    @app.get(path + "/{deployment_id}", response_model=ServingDraftView)
    def get(
        deployment_id: UUID, response: Response, authorization: str | None = Header(default=None)
    ):
        row = run(lambda: manager.get(token(authorization), deployment_id))
        response.headers["ETag"] = f'"{row["revision"]}"'
        return row

    @app.post(path + "/{deployment_id}:preflight", response_model=ServingPreflightView)
    def preflight(deployment_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: manager.preflight(token(authorization), deployment_id))

    @app.get(path + "/{deployment_id}/group")
    def group(deployment_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: groups.get(token(authorization), deployment_id))

    @app.get(path + "/{deployment_id}/group/events")
    def group_events(
        deployment_id: UUID,
        after_position: int = Query(default=0, ge=0, le=2**63 - 1),
        limit: int = Query(default=50, ge=1, le=200),
        authorization: str | None = Header(default=None),
    ):
        return run(
            lambda: groups.get(
                token(authorization), deployment_id, after=after_position, limit=limit
            )
        )

    @app.post(path + "/{deployment_id}:stop", response_model=ServingDraftView)
    def stop(
        deployment_id: UUID,
        body: ServingStopRequest,
        response: Response,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        credential, request_key = token(authorization), key(idempotency_key)
        if if_match is None:
            raise Problem("PreconditionRequired", 428, "If-Match revision이 필요합니다.")
        if not re.fullmatch(r'"[1-9][0-9]{0,18}"', if_match):
            raise Problem("InvalidPrecondition", 400, "따옴표로 감싼 revision이 필요합니다.")
        row = run(
            lambda: manager.stop(
                credential, deployment_id, int(if_match[1:-1]), body.reason, request_key
            )
        )
        response.headers["ETag"] = f'"{row["revision"]}"'
        return row
