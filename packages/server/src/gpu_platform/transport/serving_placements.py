"""Operator placement registry endpoints. Generations are independent of deployment revisions."""

from uuid import UUID

from fastapi import Header, Query
from gpu_platform_contracts.serving_placements import (
    ServingPlacementPublication,
    ServingPlacementRevocation,
)

from gpu_platform.application.serving_placements import ServingPlacementService
from gpu_platform.transport.user_workloads import revision_header


def register_serving_placements(app, service, run, token, key, catalog):
    manager = ServingPlacementService(service.uow, catalog)
    base = "/api/v1/user-serving-deployments/{deployment_id}/placements"
    path = base + "/{profile_id}"

    @app.get(base)
    def listing(
        deployment_id: UUID,
        after_id: UUID | None = None,
        limit: int = Query(default=50, ge=1, le=100),
        authorization: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.listing(
                token(authorization), deployment_id, after=after_id, limit=limit
            )
        )

    @app.get(path)
    def get(
        deployment_id: UUID, profile_id: UUID, authorization: str | None = Header(default=None)
    ):
        return run(lambda: manager.get(token(authorization), deployment_id, profile_id))

    @app.get(path + "/history")
    def history(
        deployment_id: UUID,
        profile_id: UUID,
        after_generation: int = Query(default=0, ge=0, le=2**63 - 1),
        limit: int = Query(default=50, ge=1, le=100),
        authorization: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.history(
                token(authorization), deployment_id, profile_id, after=after_generation, limit=limit
            )
        )

    @app.get(path + "/check")
    def check(
        deployment_id: UUID,
        profile_id: UUID,
        generation: int = Query(ge=1, le=2**63 - 1),
        authorization: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.check(
                token(authorization),
                deployment_id,
                profile_id,
                revision_header(if_match),
                generation,
            )
        )

    @app.put(path)
    def publish(
        deployment_id: UUID,
        profile_id: UUID,
        body: ServingPlacementPublication,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.publish(
                token(authorization),
                deployment_id,
                profile_id,
                body.model_dump(mode="json"),
                revision_header(if_match, zero=True),
                key(idempotency_key),
            )
        )

    @app.post(path + ":revoke")
    def revoke(
        deployment_id: UUID,
        profile_id: UUID,
        body: ServingPlacementRevocation,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.revoke(
                token(authorization),
                deployment_id,
                profile_id,
                revision_header(if_match),
                key(idempotency_key),
                body.reason,
            )
        )
