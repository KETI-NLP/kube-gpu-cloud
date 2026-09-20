"""General submission endpoints are deliberately distinct from legacy trial workloads."""

import json
import math
import re
from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import Header, Query, Response
from gpu_platform_contracts.workloads import PolicySnapshot, Reporting, Resources, WorkloadSpec
from pydantic import BaseModel, Field

from gpu_platform.application.user_execution import UserExecutionService
from gpu_platform.application.user_reservations import UserReservations
from gpu_platform.application.user_workloads import UserWorkloadService
from gpu_platform.domain.models import Problem
from gpu_platform.transport.schemas import Input


def validate_user_json(raw):
    """Reject ambiguous JSON before FastAPI parses new user-workload request bodies."""

    def pairs(items):
        result = {}
        for name, value in items:
            if name in result:
                raise ValueError("duplicate key")
            result[name] = value
        return result

    def constant(value):
        raise ValueError("nonfinite number")

    def number(value):
        result = float(value)
        if not math.isfinite(result):
            raise ValueError("nonfinite number")
        return result

    if not isinstance(
        json.loads(raw, object_pairs_hook=pairs, parse_constant=constant, parse_float=number), dict
    ):
        raise ValueError("object required")


class UserPolicyUpdate(Input):
    policy: PolicySnapshot
    enabled: bool = Field(strict=True)
    reason: str = Field(min_length=1, max_length=500, pattern=r"\S")


class UserPolicyView(BaseModel):
    project_id: UUID
    pool_id: UUID
    revision: int
    enabled: bool
    policy: PolicySnapshot
    policy_sha256: str
    created_at: datetime


# Transport names preserve existing public OpenAPI components. Validation is inherited.
class UserWorkloadResources(Resources):
    pass


class UserWorkloadReporting(Reporting):
    pass


class UserWorkloadSpec(WorkloadSpec):
    resources: UserWorkloadResources
    reporting: UserWorkloadReporting = Field(default_factory=UserWorkloadReporting)


class UserReservationView(BaseModel):
    workload_id: UUID
    attempt_id: UUID
    policy_revision: int
    expires_at: datetime


class UserSubmissionView(BaseModel):
    id: UUID
    position: int
    project_id: UUID
    owner_id: UUID
    pool_id: UUID
    policy_revision: int
    revision_sha256: str
    state: Literal[
        "AwaitingAdmission", "Reserved", "ReservationUnknown", "ExecutionRequested", "Cancelled"
    ]
    revision: int
    created_at: datetime
    cancelled_at: datetime | None
    plan: dict
    execution_enabled: bool
    execution: dict | None = None
    reservation_created: bool
    # v0.71 historical idempotency receipts predate these additive fields.
    reservation_active: bool = False
    reservation: UserReservationView | None = None
    admission_required: bool


class UserSubmissionPage(BaseModel):
    items: list[UserSubmissionView]
    next_after_position: int | None


class UserRevisionView(BaseModel):
    id: UUID
    revision_sha256: str
    spec: UserWorkloadSpec


class UserCancel(Input):
    reason: str = Field(min_length=1, max_length=500, pattern=r"\S")


def revision_header(value, zero=False):
    if value is None:
        raise Problem("PreconditionRequired", 428, "If-Match revision이 필요합니다.")
    if not re.fullmatch(r'"(0|[1-9][0-9]{0,18})"', value):
        raise Problem("InvalidRevision", 400, "유효한 revision이 필요합니다.")
    n = int(value[1:-1])
    if n >= 2**63 - 1 or (n == 0 and not zero):
        raise Problem("InvalidRevision", 400, "유효한 revision이 필요합니다.")
    return n


def register_user_workloads(app, service, run, token, key):
    manager = UserWorkloadService(service.uow)
    path = "/api/v1/user-workloads"
    policy_path = "/api/v1/user-workload-policies"

    def etag(response, row):
        response.headers["ETag"] = f'"{row["revision"]}"'
        return row

    @app.put(policy_path, response_model=UserPolicyView)
    def publish_policy(
        body: UserPolicyUpdate,
        response: Response,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        credential, request_key = token(authorization), key(idempotency_key)
        revision = revision_header(if_match, zero=True)
        return etag(
            response,
            run(
                lambda: manager.publish_policy(
                    credential, body.model_dump(mode="json"), revision, request_key
                )
            ),
        )

    @app.get(policy_path, response_model=UserPolicyView)
    def get_policy(
        project_id: UUID,
        pool_id: UUID,
        response: Response,
        authorization: str | None = Header(default=None),
    ):
        return etag(
            response, run(lambda: manager.policy(token(authorization), project_id, pool_id))
        )

    @app.post(path, response_model=UserSubmissionView, status_code=201)
    def submit(
        body: UserWorkloadSpec,
        response: Response,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        credential, request_key = token(authorization), key(idempotency_key)
        return etag(
            response,
            run(lambda: manager.submit(credential, body.model_dump(mode="json"), request_key)),
        )

    @app.get(path, response_model=UserSubmissionPage)
    def page(
        project_id: UUID,
        after_position: int = Query(default=0, ge=0, le=2**63 - 1),
        limit: int = Query(default=50, ge=1, le=200),
        authorization: str | None = Header(default=None),
    ):
        return run(lambda: manager.page(token(authorization), project_id, after_position, limit))

    @app.get(path + "/{identity}", response_model=UserSubmissionView)
    def get(identity: UUID, response: Response, authorization: str | None = Header(default=None)):
        return etag(response, run(lambda: manager.get(token(authorization), identity)))

    @app.get(path + "/{identity}/spec", response_model=UserRevisionView)
    def get_spec(identity: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: manager.get(token(authorization), identity, raw=True))

    @app.post(path + "/{identity}:preflight")
    def preflight(identity: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: manager.preflight(token(authorization), identity))

    @app.post(path + "/{identity}:start", response_model=UserSubmissionView)
    def start(
        identity: UUID,
        response: Response,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        credential, request_key = token(authorization), key(idempotency_key)
        revision = revision_header(if_match)
        return etag(
            response,
            run(
                lambda: UserExecutionService(service.uow).start(
                    credential, identity, revision, request_key
                )
            ),
        )

    @app.post(path + "/{identity}:reserve", response_model=UserSubmissionView)
    def reserve(
        identity: UUID,
        response: Response,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        credential, request_key = token(authorization), key(idempotency_key)
        revision = revision_header(if_match)
        return etag(
            response,
            run(
                lambda: UserReservations(service.uow).reserve(
                    credential, identity, revision, request_key
                )
            ),
        )

    @app.post(path + "/{identity}:cancel", response_model=UserSubmissionView)
    def cancel(
        identity: UUID,
        body: UserCancel,
        response: Response,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        credential, request_key = token(authorization), key(idempotency_key)
        revision = revision_header(if_match)
        return etag(
            response,
            run(lambda: manager.cancel(credential, identity, revision, body.reason, request_key)),
        )
