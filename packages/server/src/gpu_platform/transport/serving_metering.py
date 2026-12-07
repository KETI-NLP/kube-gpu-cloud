import re
from typing import Literal
from uuid import UUID

from fastapi import Header, Query
from fastapi.responses import JSONResponse
from pydantic import Field

from gpu_platform.application.serving_metering import ServingMeteringService
from gpu_platform.domain.models import Problem
from gpu_platform.transport.credit_schemas import Reason


class ServingSource(Reason):
    id: UUID
    owner_id: UUID
    kind: Literal["usage", "release"]
    public_key: str = Field(pattern=r"^[a-f0-9]{64}$")
    contract: Literal["serving-node-journal-v1"]


class ServingSignedEvidence(Reason):
    body: dict
    signature: str = Field(pattern=r"^[a-f0-9]{128}$")


class ServingSettlementDecision(Reason):
    decision: Literal["Approved", "Rejected"]


def register_serving_metering(
    app, service, run, token, key, usage_candidates=None, release_candidates=None
):
    manager = ServingMeteringService(service.uow, usage_candidates, release_candidates)
    path = "/api/v1/serving-deployments/{deployment_id}"

    def mutate(deployment, action, body, authorization, if_match, idempotency_key, target=None):
        if if_match is None:
            raise Problem("PreconditionRequired", 428, "If-Match가 필요합니다.")
        if (
            not re.fullmatch(r'"(0|[1-9][0-9]{0,18})"', if_match)
            or int(if_match[1:-1]) >= 2**63 - 1
        ):
            raise Problem("InvalidRevision", 400, "If-Match revision이 유효하지 않습니다.")
        k = key(idempotency_key)
        result = run(
            lambda: manager.mutate(
                token(authorization),
                deployment,
                action,
                body.model_dump(mode="json"),
                int(if_match[1:-1]),
                k,
                target,
            )
        )
        return JSONResponse(result, headers={"ETag": f'"{result["revision"]}"'})

    @app.get(path + "/metering")
    def metering(deployment_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: manager.read(token(authorization), deployment_id))

    @app.post(path + "/meter-sources")
    def register(
        deployment_id: UUID,
        body: ServingSource,
        authorization: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        return mutate(deployment_id, "register", body, authorization, if_match, idempotency_key)

    @app.post(path + "/meter-sources/{source_id}:revoke")
    def revoke(
        deployment_id: UUID,
        source_id: UUID,
        body: Reason,
        authorization: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        return mutate(
            deployment_id, "revoke", body, authorization, if_match, idempotency_key, source_id
        )

    @app.get(path + "/incident/signed-evidence")
    def incident_signed_evidence(
        deployment_id: UUID,
        incident_id: UUID,
        lws_uid: UUID,
        authorization: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.incident_evidence(
                token(authorization), deployment_id, incident_id, lws_uid
            )
        )

    @app.get(path + "/usage-reports:draft")
    def usage_draft(
        deployment_id: UUID,
        group_id: UUID,
        lws_uid: UUID,
        publisher_id: UUID | None = None,
        authorization: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.usage_draft(
                token(authorization), deployment_id, group_id, lws_uid, publisher_id
            )
        )

    @app.post(path + "/usage-reports")
    def report(
        deployment_id: UUID,
        body: ServingSignedEvidence,
        authorization: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        return mutate(deployment_id, "report", body, authorization, if_match, idempotency_key)

    @app.post(path + "/settlements")
    def challenge(
        deployment_id: UUID,
        body: Reason,
        authorization: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        return mutate(deployment_id, "challenge", body, authorization, if_match, idempotency_key)

    @app.get(path + "/settlements")
    def page(
        deployment_id: UUID,
        after_id: UUID | None = None,
        limit: int = Query(default=50, ge=1, le=200),
        authorization: str | None = Header(default=None),
    ):
        return run(
            lambda: manager.read(
                token(authorization), deployment_id, page=True, after=after_id, limit=limit
            )
        )

    @app.get(path + "/settlements/{request_id}")
    def get(
        deployment_id: UUID, request_id: UUID, authorization: str | None = Header(default=None)
    ):
        return run(lambda: manager.read(token(authorization), deployment_id, request_id=request_id))

    @app.post(path + "/settlements/{request_id}/evidence")
    def attest(
        deployment_id: UUID,
        request_id: UUID,
        body: ServingSignedEvidence,
        authorization: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        return mutate(
            deployment_id, "attest", body, authorization, if_match, idempotency_key, request_id
        )

    @app.post(path + "/settlements/{request_id}:decide")
    def decide(
        deployment_id: UUID,
        request_id: UUID,
        body: ServingSettlementDecision,
        authorization: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        return mutate(
            deployment_id, "decide", body, authorization, if_match, idempotency_key, request_id
        )
