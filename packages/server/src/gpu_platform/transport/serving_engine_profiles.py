"""Project-scoped reusable engine registry endpoints."""

from uuid import UUID

from fastapi import Header, Query
from gpu_platform_contracts.serving_engine_profiles import (
    ServingEngineProfilePublication,
    ServingEngineProfileRevocation,
)

from gpu_platform.application.serving_engine_profiles import ServingEngineProfileService
from gpu_platform.transport.user_workloads import revision_header


def register_serving_engine_profiles(app, service, run, token, key, catalog):
    manager = ServingEngineProfileService(service.uow, catalog)
    base = "/api/v1/projects/{project_id}/serving-engine-profiles"
    path = base + "/{profile_id}"

    @app.get(base)
    def listing(
        project_id: UUID,
        after_id: UUID | None = None,
        limit: int = Query(default=50, ge=1, le=100),
        authorization: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.listing(token(authorization), project_id, after=after_id, limit=limit)
        )

    @app.get(path)
    def get(project_id: UUID, profile_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: manager.get(token(authorization), project_id, profile_id))

    @app.get(path + "/history")
    def history(
        project_id: UUID,
        profile_id: UUID,
        after_generation: int = Query(default=0, ge=0, le=2**63 - 1),
        limit: int = Query(default=50, ge=1, le=100),
        authorization: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.history(
                token(authorization), project_id, profile_id, after=after_generation, limit=limit
            )
        )

    @app.put(path)
    def publish(
        project_id: UUID,
        profile_id: UUID,
        body: ServingEngineProfilePublication,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.publish(
                token(authorization),
                project_id,
                profile_id,
                body.model_dump(mode="json"),
                revision_header(if_match, zero=True),
                key(idempotency_key),
            )
        )

    @app.post(path + ":revoke")
    def revoke(
        project_id: UUID,
        profile_id: UUID,
        body: ServingEngineProfileRevocation,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.revoke(
                token(authorization),
                project_id,
                profile_id,
                revision_header(if_match),
                key(idempotency_key),
                body.reason,
            )
        )
