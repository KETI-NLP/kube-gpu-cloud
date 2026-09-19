from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from fastapi import Header
from pydantic import BaseModel, ConfigDict, Field

from gpu_platform.application.invocation_recovery import InvocationRecoveryService


class TerminationEvidenceInput(BaseModel):
    # Preserve the exact signed JSON strings; normalization would change signed bytes.
    model_config = ConfigDict(extra="forbid")
    body: dict[str, Any]
    signature: str = Field(pattern=r"^[a-f0-9]{128}$")


class TerminationReceiptView(BaseModel):
    source_id: UUID
    epoch: UUID
    sequence: int
    body_sha256: str
    created_at: datetime
    outcome: Literal["Completed", "Cancelled", "Rejected"]
    terminal_at: datetime
    fence_id: UUID


class InvocationRecoveryView(BaseModel):
    invocation_id: UUID
    deployment_id: UUID
    group_id: UUID
    stored_state: Literal["Issued", "Succeeded", "Unknown", "Withheld"]
    backend_id: UUID | None
    context_sha256: str | None
    termination_verified: bool
    group_blocked_by_invocation: bool
    receipt: TerminationReceiptView | None
    automatic_resend_allowed: Literal[False]
    allocation_release_verified: Literal[False]


def register_invocation_recovery(app, service, run, token, key, verifier=None):
    manager = InvocationRecoveryService(service.uow, verifier)
    path = "/api/v1/serving-deployments/{deployment_id}/invocations/{invocation_id}/recovery"

    @app.get(path, response_model=InvocationRecoveryView)
    def get(
        deployment_id: UUID, invocation_id: UUID, authorization: str | None = Header(default=None)
    ):
        return run(lambda: manager.get(token(authorization), deployment_id, invocation_id))

    @app.post(path, response_model=InvocationRecoveryView)
    def accept(
        deployment_id: UUID,
        invocation_id: UUID,
        body: TerminationEvidenceInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.accept(
                token(authorization),
                deployment_id,
                invocation_id,
                body.model_dump(),
                key(idempotency_key),
            )
        )
