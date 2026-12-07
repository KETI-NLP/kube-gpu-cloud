from uuid import UUID

from fastapi import Header
from gpu_platform_contracts.incident_custody import IncidentCustodyInput
from gpu_platform_contracts.serving_drain import ServingDrainInput
from gpu_platform_contracts.serving_gateway import ServingRoute
from gpu_platform_contracts.serving_incidents import (
    ServingCpuReuseInput,
    ServingGpuQuotaReleaseInput,
    ServingIncidentInput,
    ServingIncidentReadmitInput,
    ServingIncidentReplanInput,
    ServingIncidentResolveInput,
)
from gpu_platform_contracts.serving_placements import ServingPrepareInput
from gpu_platform_contracts.serving_recovery import (
    ServingObjectRecoveryInput,
    ServingObjectRecoveryView,
)
from gpu_platform_contracts.user_invocations import UserInvocationInput

from gpu_platform.application.serving_drains import ServingDrainService
from gpu_platform.application.serving_incident_custody import ServingIncidentCustodyService
from gpu_platform.application.serving_incident_device_epoch import DeviceEpochService
from gpu_platform.application.serving_incident_resolution import ServingIncidentResolutionService
from gpu_platform.application.serving_incidents import ServingIncidentService
from gpu_platform.application.user_invocations import UserBackendService, UserInvocationService
from gpu_platform.application.user_serving_prepare import UserServingPrepareService
from gpu_platform.application.user_serving_recovery import UserServingRecoveryService
from gpu_platform.application.user_serving_routes import UserServingRouteService
from gpu_platform.transport.serving_backends import BackendRegistrationInput
from gpu_platform.transport.serving_incident_maintenance import register_incident_maintenance
from gpu_platform.transport.user_workloads import revision_header


def register_user_serving(app, service, run, token, key, catalog):
    register_incident_maintenance(app, service.uow, run, token, key)
    manager = UserServingRouteService(service.uow, catalog)
    path = "/api/v1/user-serving-deployments/{deployment_id}"

    @app.get(path + "/incident/custody")
    def incident_custody(deployment_id: UUID, authorization: str | None = Header(default=None)):
        return run(
            lambda: ServingIncidentCustodyService(service.uow).read(
                token(authorization), deployment_id
            )
        )

    @app.post(path + "/incident/custody")
    def retain_incident_custody(
        deployment_id: UUID,
        body: IncidentCustodyInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: ServingIncidentCustodyService(service.uow).retain(
                token(authorization),
                deployment_id,
                body.model_dump(mode="json"),
                revision_header(if_match),
                key(idempotency_key),
            )
        )

    @app.get(path + "/incident/device-epochs")
    def device_epochs(deployment_id: UUID, authorization: str | None = Header(default=None)):
        return run(
            lambda: DeviceEpochService(service.uow, catalog).read(
                token(authorization), deployment_id
            )
        )

    @app.post(path + "/incident/device-epochs")
    def retain_device_epoch(
        deployment_id: UUID, body: dict, authorization: str | None = Header(default=None)
    ):
        return run(
            lambda: DeviceEpochService(service.uow, catalog).retain(
                token(authorization), deployment_id, body
            )
        )

    @app.get(path + "/incident/readmission")
    def readmission(deployment_id: UUID, authorization: str | None = Header(default=None)):
        return run(
            lambda: ServingIncidentResolutionService(service.uow, catalog).read_readmission(
                token(authorization), deployment_id
            )
        )

    @app.post(path + "/incident:readmit")
    def readmit_incident(
        deployment_id: UUID,
        body: ServingIncidentReadmitInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: ServingIncidentResolutionService(service.uow, catalog).readmit(
                token(authorization),
                deployment_id,
                body.model_dump(mode="json"),
                revision_header(if_match),
                key(idempotency_key),
            )
        )

    @app.post(path + "/incident:release-gpu-quota")
    def release_incident_gpu_quota(
        deployment_id: UUID,
        body: ServingGpuQuotaReleaseInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: ServingIncidentResolutionService(service.uow, catalog).release_gpu_quota(
                token(authorization),
                deployment_id,
                body.model_dump(mode="json"),
                revision_header(if_match),
                key(idempotency_key),
            )
        )

    @app.post(path + "/incident:approve-cpu-reuse")
    def approve_incident_cpu_reuse(
        deployment_id: UUID,
        body: ServingCpuReuseInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: ServingIncidentResolutionService(service.uow, catalog).approve_cpu_reuse(
                token(authorization),
                deployment_id,
                body.model_dump(mode="json"),
                revision_header(if_match),
                key(idempotency_key),
            )
        )

    @app.get(path + "/incident/resolution")
    def resolution(deployment_id: UUID, authorization: str | None = Header(default=None)):
        return run(
            lambda: ServingIncidentResolutionService(service.uow, catalog).read(
                token(authorization), deployment_id
            )
        )

    @app.post(path + "/incident:resolve")
    def resolve_incident(
        deployment_id: UUID,
        body: ServingIncidentResolveInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: ServingIncidentResolutionService(service.uow, catalog).resolve(
                token(authorization),
                deployment_id,
                body.model_dump(mode="json"),
                revision_header(if_match),
                key(idempotency_key),
            )
        )

    @app.get(path + "/incident")
    def incident(deployment_id: UUID, authorization: str | None = Header(default=None)):
        return run(
            lambda: ServingIncidentService(service.uow).read(token(authorization), deployment_id)
        )

    @app.post(path + "/incident")
    def request_incident(
        deployment_id: UUID,
        body: ServingIncidentInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: ServingIncidentService(service.uow).request(
                token(authorization),
                deployment_id,
                body.model_dump(mode="json"),
                revision_header(if_match),
                key(idempotency_key),
            )
        )

    @app.post(path + "/incident:replan")
    def replan_incident(
        deployment_id: UUID,
        body: ServingIncidentReplanInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: ServingIncidentService(service.uow).replan(
                token(authorization),
                deployment_id,
                body.model_dump(mode="json"),
                revision_header(if_match),
                key(idempotency_key),
            )
        )

    @app.post(path + ":recover-object", response_model=ServingObjectRecoveryView)
    def recover_object(
        deployment_id: UUID,
        body: ServingObjectRecoveryInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: UserServingRecoveryService(service.uow, catalog).recover(
                token(authorization),
                deployment_id,
                body.model_dump(mode="json"),
                revision_header(if_match),
                key(idempotency_key),
            )
        )

    @app.get(path + "/drain")
    def drain_status(deployment_id: UUID, authorization: str | None = Header(default=None)):
        return run(
            lambda: ServingDrainService(service.uow).get(token(authorization), deployment_id)
        )

    @app.post(path + ":drain")
    def drain(
        deployment_id: UUID,
        body: ServingDrainInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: ServingDrainService(service.uow).request(
                token(authorization),
                deployment_id,
                body.model_dump(),
                revision_header(if_match),
                key(idempotency_key),
            )
        )

    @app.post(path + ":prepare")
    def prepare(
        deployment_id: UUID,
        body: ServingPrepareInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: UserServingPrepareService(service.uow, catalog).prepare(
                token(authorization),
                deployment_id,
                revision_header(if_match),
                body.profile_id,
                key(idempotency_key),
            )
        )

    @app.get(path + "/route")
    def get(deployment_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: manager.get(token(authorization), deployment_id))

    @app.post(path + "/route")
    def register(
        deployment_id: UUID,
        body: ServingRoute,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.register(
                token(authorization),
                deployment_id,
                body.model_dump(mode="json"),
                revision_header(if_match, zero=True),
                key(idempotency_key),
            )
        )

    @app.post(path + "/route:revoke")
    def revoke(
        deployment_id: UUID,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.revoke(
                token(authorization), deployment_id, revision_header(if_match), key(idempotency_key)
            )
        )

    @app.post(path + ":start")
    def start(
        deployment_id: UUID,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.start(
                token(authorization), deployment_id, revision_header(if_match), key(idempotency_key)
            )
        )


def register_user_invocations(app, service, run, token, key, catalog):
    manager = UserInvocationService(service.uow, catalog)
    backends = UserBackendService(service.uow, catalog)
    path = "/api/v1/user-serving-deployments/{deployment_id}"

    @app.post(path + "/backend")
    def register(
        deployment_id: UUID,
        body: BackendRegistrationInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        return run(
            lambda: backends.register(
                token(authorization),
                deployment_id,
                body.profile_id,
                body.revision,
                key(idempotency_key),
                reason=body.reason,
            )
        )

    @app.post(path + "/backend:revoke")
    def revoke_backend(
        deployment_id: UUID,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        return run(
            lambda: backends.revoke(
                token(authorization), deployment_id, revision_header(if_match), key(idempotency_key)
            )
        )

    @app.get(path + "/backend")
    def backend(deployment_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: backends.get(token(authorization), deployment_id))

    @app.post(path + "/invoke")
    def invoke(
        deployment_id: UUID,
        body: UserInvocationInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.complete(
                token(authorization),
                deployment_id,
                body.model_dump(mode="json"),
                key(idempotency_key),
            )
        )

    @app.get(path + "/invocations/{invocation_id}")
    def get(
        deployment_id: UUID, invocation_id: UUID, authorization: str | None = Header(default=None)
    ):
        return run(lambda: manager.get(token(authorization), deployment_id, invocation_id))
