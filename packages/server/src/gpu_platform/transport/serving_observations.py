from typing import Literal
from uuid import UUID

from fastapi import Header, Query
from pydantic import Field

from gpu_platform.application.serving_observations import ServingObservationService
from gpu_platform.transport.observation_review_schemas import ObservationCurrentDecision
from gpu_platform.transport.observations import ObservationEnvelope, ObservationReceipt, revision
from gpu_platform.transport.schemas import Input


class ServingObservationLinkCreate(Input):
    source_id: UUID
    session_id: UUID
    sequence: int = Field(strict=True, ge=1, le=10000)
    rank: int = Field(strict=True, ge=0, le=1)
    pod_uid: UUID
    container_id: str = Field(pattern=r"^[a-f0-9]{64}$")
    reason: str = Field(min_length=1, max_length=500)


class ServingObservationLinkRevoke(Input):
    reason: str = Field(min_length=1, max_length=500)


class ServingObservationLinkView(Input):
    id: UUID
    revision: int
    body: dict
    current_state: str
    session_decision: ObservationCurrentDecision
    accounting_eligible: Literal[False]
    execution_enabled: Literal[False]
    release_verified: Literal[False]


class ServingObservationLinkPage(Input):
    items: list[ServingObservationLinkView]
    next_after: UUID | None


class ServingObservationEvidence(Input):
    link: ServingObservationLinkView
    registration: dict
    envelope: ObservationEnvelope
    projection: dict
    receipt: ObservationReceipt
    wire_preserved: Literal[False]
    accounting_eligible: Literal[False]
    release_verified: Literal[False]


class ServingObservationProvenance(Input):
    link_id: UUID
    rank: int
    source_id: UUID
    source_epoch: UUID
    source_revision: int
    session_id: UUID
    sequence: int
    head_sequence_at_link: int
    batch_hash: str
    pod_uid: UUID
    container_id: str
    current_state: str


class ServingObservationAssessment(Input):
    contract: Literal["user-serving-observation-bridge-v1"]
    group_id: UUID
    attempt_id: UUID
    state: Literal["Ineligible"]
    reason_codes: list[str]
    required_evidence: list[str]
    observed_capabilities: list[str]
    provenance: list[ServingObservationProvenance]
    usage_projection: None
    release_projection: None
    accounting_eligible: Literal[False]
    release_verified: Literal[False]


ZERO_UUID = UUID(int=0)


def register_serving_observations(app, service, run, token, key):
    manager = ServingObservationService(service.uow)
    path = "/api/v1/serving-deployments/{deployment_id}/observation-links"

    @app.post(path, response_model=ServingObservationLinkView)
    def create(
        deployment_id: UUID,
        body: ServingObservationLinkCreate,
        authorization: str | None = Header(None),
        if_match: str | None = Header(None),
        idempotency_key: str | None = Header(None),
    ):
        return run(
            lambda: manager.create(
                token(authorization),
                deployment_id,
                body.model_dump(mode="json"),
                revision(if_match),
                key(idempotency_key),
            )
        )

    @app.get(path + ":candidate")
    def live_candidate(
        deployment_id: UUID,
        group_id: UUID,
        lws_uid: UUID,
        pod_uid: UUID,
        boot_id: UUID,
        rank: int = Query(ge=0, le=1),
        container_id: str = Query(pattern=r"^[a-f0-9]{64}$"),
        authorization: str | None = Header(None),
    ):
        return run(
            lambda: manager.live_candidate(
                token(authorization),
                deployment_id,
                group_id,
                lws_uid,
                rank,
                pod_uid,
                container_id,
                boot_id,
            )
        )

    @app.get(path, response_model=ServingObservationLinkPage)
    def page(
        deployment_id: UUID,
        after: UUID = ZERO_UUID,
        limit: int = Query(50, ge=1, le=50),
        authorization: str | None = Header(None),
    ):
        return run(
            lambda: manager.read(token(authorization), deployment_id, after=after, limit=limit)
        )

    @app.get(
        "/api/v1/serving-deployments/{deployment_id}/observation-assessment",
        response_model=ServingObservationAssessment,
    )
    def assessment(
        deployment_id: UUID,
        authorization: str | None = Header(None),
    ):
        return run(lambda: manager.assess(token(authorization), deployment_id))

    @app.get(path + "/{link_id}", response_model=ServingObservationEvidence)
    def evidence(
        deployment_id: UUID,
        link_id: UUID,
        authorization: str | None = Header(None),
    ):
        return run(lambda: manager.read(token(authorization), deployment_id, link_id=link_id))

    @app.post(path + "/{link_id}:revoke", response_model=ServingObservationLinkView)
    def revoke(
        deployment_id: UUID,
        link_id: UUID,
        body: ServingObservationLinkRevoke,
        authorization: str | None = Header(None),
        if_match: str | None = Header(None),
        idempotency_key: str | None = Header(None),
    ):
        return run(
            lambda: manager.revoke(
                token(authorization),
                deployment_id,
                link_id,
                body.reason,
                revision(if_match),
                key(idempotency_key),
            )
        )
