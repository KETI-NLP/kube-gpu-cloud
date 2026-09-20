"""Dedicated opaque user checkpoint API; legacy fixed-template contracts stay separate."""

from typing import Literal
from uuid import UUID

from fastapi import Header
from gpu_platform_sdk.user_checkpoint import validate_manifest
from pydantic import BaseModel, Field, model_validator

from gpu_platform.application.user_checkpoints import UserCheckpointService
from gpu_platform.transport.schemas import Input
from gpu_platform.transport.user_workloads import UserSubmissionView, revision_header


class UserCheckpointCommit(Input):
    manifest: dict

    @model_validator(mode="after")
    def valid_manifest(self):
        try:
            validate_manifest(self.manifest)
        except (ValueError, TypeError, KeyError, AttributeError):
            raise ValueError("invalid bounded user checkpoint manifest") from None
        return self


class UserRestore(Input):
    reason: str = Field(min_length=1, max_length=500, pattern=r"\S")


class CheckpointLineage(BaseModel):
    parent_submission_id: UUID
    source_attempt_id: UUID
    remaining_ms: int


class UserCheckpointView(BaseModel):
    submission_id: UUID
    state: Literal["NotEnabled", "Requested", "Preparing", "Unverified", "Restorable"]
    manifests: list[dict]
    manifest_sha256: str | None
    restored_from: CheckpointLineage | None
    verification: Literal["authenticated-sdk-receipts"]
    artifact_bytes_read_by_server: Literal[False]


class UserCheckpointReceipt(BaseModel):
    attempt_id: UUID
    rank: Literal[0, 1]
    manifest_sha256: str
    state: Literal["Preparing", "Restorable"]


class UserRestoreView(CheckpointLineage):
    submission: UserSubmissionView
    execution_started: Literal[False]


def register_user_checkpoints(app, service, run, token, key):
    manager = UserCheckpointService(service.uow)

    @app.get("/api/v1/user-workloads/{identity}/checkpoints", response_model=UserCheckpointView)
    def read(identity: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: manager.read(token(authorization), identity))

    @app.post(
        "/api/v1/agents/{agent_id}/user-checkpoints/{attempt}:commit",
        response_model=UserCheckpointReceipt,
    )
    def commit(
        agent_id: UUID,
        attempt: UUID,
        body: UserCheckpointCommit,
        authorization: str | None = Header(default=None),
    ):
        return run(lambda: manager.commit(token(authorization), agent_id, attempt, body.manifest))

    @app.post("/api/v1/user-workloads/{identity}:restore", response_model=UserRestoreView)
    def restore(
        identity: UUID,
        body: UserRestore,
        authorization: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        credential, request_key, revision = (
            token(authorization),
            key(idempotency_key),
            revision_header(if_match),
        )
        return run(
            lambda: manager.restore(credential, identity, revision, request_key, body.reason)
        )
