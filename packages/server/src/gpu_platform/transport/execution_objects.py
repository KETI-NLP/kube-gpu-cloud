from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import Header, Request
from pydantic import BaseModel

from gpu_platform.application.execution_objects import ExecutionObjectService
from gpu_platform.domain.models import Problem


class ExecutionObjectView(BaseModel):
    resource: Literal["jobs", "pods"]
    object_uid: UUID
    job_uid: UUID
    rank: int
    observation_seq: int
    received_at: datetime
    command_id: UUID
    command_hash: str


class ServingExecutionObjectView(BaseModel):
    resource: Literal["leaderworkersets", "pods"]
    object_uid: UUID
    lws_uid: UUID
    group_id: UUID
    observation_position: int
    event_kind: Literal["CommandReceipt", "ObjectUidRecovered", "UidGraphObserved"]
    received_at: datetime


class ExecutionObjectEvidence(BaseModel):
    lease_id: UUID
    lease_revision: int
    attempt_id: UUID
    workload_id: UUID
    project_id: UUID
    principal_id: UUID
    source_id: UUID | None
    serving_group_id: UUID | None = None
    serving_lws_uid: UUID | None = None
    target_kind: Literal["agent", "serving-group"] = "agent"
    accounting_authority: Literal[False] = False
    cluster_uid: str
    namespace: str
    namespace_uid: UUID
    evidence_state: Literal["Recorded", "Unavailable"]
    live_observation: Literal[False]
    items: list[ExecutionObjectView | ServingExecutionObjectView]


def register_execution_objects(app, service, run, token):
    objects = ExecutionObjectService(service.uow)

    @app.get(
        "/api/v1/cluster-access-leases/{lease_id}/attempts/{attempt_id}/objects",
        response_model=ExecutionObjectEvidence,
    )
    def read(
        lease_id: UUID,
        attempt_id: UUID,
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        if request.query_params or any(
            h.lower().startswith("impersonate-") for h in request.headers
        ):
            raise Problem(
                "UnsupportedAccessRequest", 400, "query/impersonation은 허용되지 않습니다."
            )
        return run(lambda: objects.read(token(authorization), lease_id, attempt_id))
