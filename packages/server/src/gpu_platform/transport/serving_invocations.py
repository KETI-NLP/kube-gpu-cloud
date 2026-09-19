from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import Header
from pydantic import BaseModel

from gpu_platform.application.serving_invocations import ServingInvocationService
from gpu_platform.domain.serving_invocations import CompletionInput, CompletionOutput


class ServingInvocationView(BaseModel):
    id: UUID
    deployment_id: UUID
    group_id: UUID
    state: Literal["Issued", "Succeeded", "Unknown", "Withheld"]
    deadline: datetime
    created_at: datetime
    completed_at: datetime | None
    response: CompletionOutput | None
    reason: str | None
    automatic_resend_allowed: Literal[False]


def register_serving_invocations(app, service, run, token, key, backend=None):
    manager = ServingInvocationService(service.uow, backend)
    path = "/api/v1/serving-deployments/{deployment_id}"

    @app.post(path + "/completions", response_model=ServingInvocationView)
    def complete(
        deployment_id: UUID,
        body: CompletionInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.complete(
                token(authorization), deployment_id, body.model_dump(), key(idempotency_key)
            )
        )

    @app.get(path + "/invocations/{invocation_id}", response_model=ServingInvocationView)
    def get(
        deployment_id: UUID, invocation_id: UUID, authorization: str | None = Header(default=None)
    ):
        return run(lambda: manager.get(token(authorization), deployment_id, invocation_id))
