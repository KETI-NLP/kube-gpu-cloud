"""Single-use maintenance ticket transport. No plaintext ticket in GET/replay."""

from uuid import UUID

from fastapi import Header, Response
from gpu_platform_contracts.serving_incidents import (
    ServingIncidentRebootCheckInput,
    ServingIncidentRebootInput,
    ServingIncidentRebootRevokeInput,
)

from gpu_platform.application.serving_incident_reboot import ServingIncidentRebootService
from gpu_platform.transport.user_workloads import revision_header


def register_incident_reboot(app, uow, run, token, key):
    manager = ServingIncidentRebootService(uow)
    path = "/api/v1/user-serving-deployments/{deployment_id}/incident/maintenance/reboot"

    @app.get(path + "/{node_uid}")
    def read(deployment_id: UUID, node_uid: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: manager.read(token(authorization), deployment_id, node_uid))

    @app.post(path)
    def consume(
        deployment_id: UUID,
        body: ServingIncidentRebootInput,
        response: Response,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"
        return run(
            lambda: manager.consume(
                token(authorization),
                deployment_id,
                body.model_dump(mode="json"),
                revision_header(if_match),
                key(idempotency_key),
            )
        )

    @app.post(path + ":check")
    def check(
        deployment_id: UUID,
        body: ServingIncidentRebootCheckInput,
        response: Response,
        authorization: str | None = Header(default=None),
    ):
        response.headers["Cache-Control"] = "no-store"
        return run(
            lambda: manager.check(token(authorization), deployment_id, body.model_dump(mode="json"))
        )

    @app.post(path + ":revoke")
    def revoke(
        deployment_id: UUID,
        body: ServingIncidentRebootRevokeInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.revoke(
                token(authorization),
                deployment_id,
                body.model_dump(mode="json"),
                revision_header(if_match),
                key(idempotency_key),
            )
        )
