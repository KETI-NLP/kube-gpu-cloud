"""Bounded pre-native inputs/retention/review, never a final disposition route."""

from uuid import UUID

from fastapi import Header
from gpu_platform_contracts.incident_pre_native import PreNativeProbeInput
from gpu_platform_contracts.serving_incidents import (
    ServingIncidentDriverDelegateInput,
    ServingIncidentDriverReviewInput,
)

from gpu_platform.application.serving_incident_driver_source import (
    ServingIncidentDriverSourceService,
)
from gpu_platform.application.serving_incident_pre_native import ServingIncidentPreNativeService
from gpu_platform.transport.user_workloads import revision_header


def register_incident_pre_native(app, uow, run, token, key):
    manager = ServingIncidentPreNativeService(uow)
    reader = ServingIncidentDriverSourceService(uow, pre_native=True)
    path = "/api/v1/user-serving-deployments/{deployment_id}/incident/pre-native-probe"

    @app.get(path)
    def read(deployment_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: manager.read(token(authorization), deployment_id))

    @app.get("/internal/v1/incident-pre-native-inputs/{deployment_id}")
    def source_read(deployment_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: reader.read(token(authorization), deployment_id))

    @app.post(path + ":delegate-source-read")
    def delegate(
        deployment_id: UUID,
        body: ServingIncidentDriverDelegateInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: reader.delegate(
                token(authorization),
                deployment_id,
                body.model_dump(mode="json"),
                revision_header(if_match),
                key(idempotency_key),
            )
        )

    @app.post(path)
    def retain(
        deployment_id: UUID,
        body: PreNativeProbeInput,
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
