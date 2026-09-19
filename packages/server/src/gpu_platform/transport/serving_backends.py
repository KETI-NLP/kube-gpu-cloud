from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import Header
from pydantic import BaseModel, ConfigDict, Field

from gpu_platform.application.serving_backends import ServingBackendService
from gpu_platform.domain.serving_backends import BackendDescriptor


class BackendChangeInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: int = Field(strict=True, ge=0)
    reason: str = Field(min_length=1, max_length=512)


class BackendRegistrationInput(BackendChangeInput):
    profile_id: UUID


class ServingBackendView(BaseModel):
    id: UUID
    deployment_id: UUID
    group_id: UUID
    descriptor: BackendDescriptor
    revision: int
    state: Literal["Active", "Revoked"]
    created_at: datetime
    revoked_at: datetime | None
    launch_authority: Literal[False]


class InvocationCredentialView(BaseModel):
    id: UUID
    backend_id: UUID
    audience: Literal["gpu-platform:serving-invocation:v1"]
    issued_at: datetime
    expires_at: datetime
    revoked_at: datetime | None


class IssuedInvocationCredential(InvocationCredentialView):
    token: str


def register_serving_backends(app, service, run, token, key, catalog):
    manager = ServingBackendService(service.uow, catalog)
    path = "/api/v1/serving-deployments/{deployment_id}"

    @app.get(path + "/backend", response_model=ServingBackendView)
    def get(deployment_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: manager.get(token(authorization), deployment_id))

    @app.post(path + "/backend", response_model=ServingBackendView)
    def register(
        deployment_id: UUID,
        body: BackendRegistrationInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.register(
                token(authorization),
                deployment_id,
                body.model_dump(mode="json"),
                key(idempotency_key),
            )
        )

    @app.post(path + "/backend/revoke", response_model=ServingBackendView)
    def revoke(
        deployment_id: UUID,
        body: BackendChangeInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.revoke(
                token(authorization),
                deployment_id,
                body.model_dump(mode="json"),
                key(idempotency_key),
            )
        )

    @app.post(path + "/invocation-credentials", response_model=IssuedInvocationCredential)
    def issue(deployment_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: manager.issue_credential(token(authorization), deployment_id))

    @app.delete(
        path + "/invocation-credentials/{credential_id}", response_model=InvocationCredentialView
    )
    def revoke_credential(
        deployment_id: UUID, credential_id: UUID, authorization: str | None = Header(default=None)
    ):
        return run(
            lambda: manager.revoke_credential(token(authorization), deployment_id, credential_id)
        )
