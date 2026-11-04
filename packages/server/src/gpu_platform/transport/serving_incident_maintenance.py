"""Administrative maintenance history, never a release endpoint."""

from uuid import UUID

from fastapi import Header
from gpu_platform_contracts.serving_incidents import (
    ServingIncidentMaintenanceInput,
    ServingIncidentMaintenanceObserveInput,
    ServingIncidentMaintenanceReviewInput,
)

from gpu_platform.application.serving_incident_maintenance import ServingIncidentMaintenanceService
from gpu_platform.transport.serving_incident_driver import register_incident_driver
from gpu_platform.transport.serving_incident_reboot import register_incident_reboot
from gpu_platform.transport.user_workloads import revision_header


def register_incident_maintenance(app, uow, run, token, key):
    register_incident_reboot(app, uow, run, token, key)
    register_incident_driver(app, uow, run, token, key)
    path = "/api/v1/user-serving-deployments/{deployment_id}/incident/maintenance"
    manager = ServingIncidentMaintenanceService(uow)

    @app.get(path)
    def read(deployment_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: manager.read(token(authorization), deployment_id))

    @app.post(path)
    def prepare(
        deployment_id: UUID,
        body: ServingIncidentMaintenanceInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.prepare(
                token(authorization),
                deployment_id,
                body.model_dump(mode="json"),
                revision_header(if_match),
                key(idempotency_key),
            )
        )

    @app.post(path + ":observe")
    def observe(
        deployment_id: UUID,
        body: ServingIncidentMaintenanceObserveInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.observe(
                token(authorization),
                deployment_id,
                body.model_dump(mode="json"),
                revision_header(if_match),
                key(idempotency_key),
            )
        )

    @app.post(path + ":review")
    def review(
        deployment_id: UUID,
        body: ServingIncidentMaintenanceReviewInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.review(
                token(authorization),
                deployment_id,
                body.model_dump(mode="json"),
                revision_header(if_match),
                key(idempotency_key),
            )
        )
