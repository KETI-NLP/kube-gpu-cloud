"""Current driver probe inputs/history, bounded retention and independent review."""

from uuid import UUID

from fastapi import Header
from gpu_platform_contracts.serving_incidents import (
    ServingIncidentDriverDelegateInput,
    ServingIncidentDriverInput,
    ServingIncidentDriverReviewInput,
)

from gpu_platform.application.serving_incident_driver import ServingIncidentDriverService
from gpu_platform.application.serving_incident_driver_source import (
    ServingIncidentDriverSourceService,
)
from gpu_platform.transport.serving_incident_pre_native import register_incident_pre_native
from gpu_platform.transport.user_workloads import revision_header


def register_incident_driver(app, uow, run, token, key):
    register_incident_pre_native(app, uow, run, token, key)
    manager = ServingIncidentDriverService(uow)
    source_reader = ServingIncidentDriverSourceService(uow)
    path = "/api/v1/user-serving-deployments/{deployment_id}/incident/driver-probe"

    @app.get(path)
    def read(deployment_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: manager.read(token(authorization), deployment_id))

    @app.post(path + ":delegate-source-read")
    def delegate_source_read(
        deployment_id: UUID,
        body: ServingIncidentDriverDelegateInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: source_reader.delegate(
                token(authorization),
                deployment_id,
                body.model_dump(mode="json"),
                revision_header(if_match),
                key(idempotency_key),
            )
        )

    @app.get("/internal/v1/incident-driver-inputs/{deployment_id}")
    def source_read(deployment_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: source_reader.read(token(authorization), deployment_id))

    @app.post(path)
    def retain(
        deployment_id: UUID,
        body: ServingIncidentDriverInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.retain(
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
        body: ServingIncidentDriverReviewInput,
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
