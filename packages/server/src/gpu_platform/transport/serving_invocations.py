from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import Header
from pydantic import BaseModel

from gpu_platform.application.serving_invocation_disposition import ServingInvocationDisposition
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


class ServingInvocationDispositionView(BaseModel):
    invocation_id: UUID
    deployment_id: UUID
    stored_state: Literal["Issued", "Succeeded", "Unknown", "Withheld"]
    withdrawn_at: datetime | None
    response_erased_at: datetime | None
    response_sha256: str | None
    output_retained: bool
    output_deliverable: bool
    group_blocked_by_invocation: bool
    automatic_resend_allowed: Literal[False]
    engine_cancellation_verified: Literal[False]
    allocation_release_verified: Literal[False]
    retention_policy: Literal["caller-managed-v1"]


def register_serving_invocations(app, service, run, token, key, backend=None, catalog=None):
    manager = ServingInvocationService(service.uow, backend, catalog)
    disposition = ServingInvocationDisposition(service.uow)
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

    @app.get(
        path + "/invocations/{invocation_id}/disposition",
        response_model=ServingInvocationDispositionView,
    )
    def get_disposition(
        deployment_id: UUID, invocation_id: UUID, authorization: str | None = Header(default=None)
    ):
        return run(lambda: disposition.get(token(authorization), deployment_id, invocation_id))

    @app.post(
        path + "/invocations/{invocation_id}/withdraw",
        response_model=ServingInvocationDispositionView,
    )
    def withdraw(
        deployment_id: UUID, invocation_id: UUID, authorization: str | None = Header(default=None)
    ):
        return run(lambda: disposition.change(token(authorization), deployment_id, invocation_id))

    @app.delete(
        path + "/invocations/{invocation_id}/output",
        response_model=ServingInvocationDispositionView,
    )
    def erase_output(
        deployment_id: UUID, invocation_id: UUID, authorization: str | None = Header(default=None)
    ):
        return run(
            lambda: disposition.change(
                token(authorization), deployment_id, invocation_id, erase=True
            )
        )
