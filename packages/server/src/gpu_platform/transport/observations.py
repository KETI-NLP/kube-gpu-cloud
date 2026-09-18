import re
from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import Header, Path
from pydantic import Field

from gpu_platform.application.observations import ObservationService
from gpu_platform.domain.models import Problem
from gpu_platform.transport.schemas import Input


class ObservationRegisterSource(Input):
    project_id: UUID
    registration: dict
    token_hash: str = Field(pattern="^[a-f0-9]{64}$")
    reason: str = Field(min_length=1, max_length=500)


class ObservationRevokeSource(Input):
    reason: str = Field(min_length=1, max_length=500)


class ObservationEnvelope(Input):
    body: dict
    signature: str = Field(pattern="^[a-f0-9]{128}$")


class ObservationReceipt(Input):
    id: UUID
    source_id: UUID
    epoch: UUID
    session_id: UUID
    sequence: int
    batch_hash: str
    envelope_hash: str
    registration_revision: int
    registration_digest: str
    decision: Literal["Accepted", "Gap", "Conflict"]
    head_sequence: int
    head_hash: str
    accounting_eligible: Literal[False]
    execution_enabled: Literal[False]


class ObservationSession(Input):
    session_id: UUID
    source_id: UUID
    epoch: UUID
    current_registration: bool
    head_sequence: int
    head_hash: str
    maximum_sequence: int
    state: str
    received_at: datetime
    accounting_eligible: Literal[False]
    execution_enabled: Literal[False]


def revision(value):
    if value is None:
        raise Problem("PreconditionRequired", 428, "If-Match가 필요합니다.")
    if not re.fullmatch(r'"(0|[1-9][0-9]{0,17})"', value):
        raise Problem("InvalidRevision", 400, "If-Match 형식이 잘못되었습니다.")
    return int(value[1:-1])


def register_observations(app, service, run, token, key):
    obs = ObservationService(service.uow)

    @app.post("/api/v1/observation-sources")
    def register(
        body: ObservationRegisterSource,
        authorization: str | None = Header(None),
        if_match: str | None = Header(None),
        idempotency_key: str | None = Header(None),
    ):
        return run(
            lambda: obs.register(
                token(authorization),
                body.model_dump(mode="json"),
                revision(if_match),
                key(idempotency_key),
            )
        )

    @app.post("/api/v1/observation-sources/{source_id}:revoke")
    def revoke(
        source_id: UUID,
        body: ObservationRevokeSource,
        authorization: str | None = Header(None),
        if_match: str | None = Header(None),
        idempotency_key: str | None = Header(None),
    ):
        return run(
            lambda: obs.revoke(
                token(authorization),
                source_id,
                revision(if_match),
                body.reason,
                key(idempotency_key),
            )
        )

    @app.post("/internal/v1/observation-batches", response_model=ObservationReceipt)
    def append(body: ObservationEnvelope, authorization: str | None = Header(None)):
        return run(lambda: obs.ingest(token(authorization), body.model_dump(mode="json")))

    @app.get("/internal/v1/observation-sessions")
    def catalog(authorization: str | None = Header(None)):
        return run(lambda: obs.catalog(token(authorization)))

    @app.get("/internal/v1/observation-sessions/{sid}", response_model=ObservationSession)
    def source_session(sid: UUID, authorization: str | None = Header(None)):
        return run(lambda: obs.read(token(authorization), sid, source=True))

    @app.get(
        "/internal/v1/observation-sessions/{sid}/receipts/{sequence}",
        response_model=ObservationReceipt,
    )
    def source_receipt(
        sid: UUID, sequence: int = Path(ge=1, le=10000), authorization: str | None = Header(None)
    ):
        return run(lambda: obs.read(token(authorization), sid, sequence, source=True))

    @app.get("/api/v1/observation-sessions/{sid}", response_model=ObservationSession)
    def session(sid: UUID, authorization: str | None = Header(None)):
        return run(lambda: obs.read(token(authorization), sid))

    @app.get(
        "/api/v1/observation-sessions/{sid}/receipts/{sequence}", response_model=ObservationReceipt
    )
    def receipt(
        sid: UUID, sequence: int = Path(ge=1, le=10000), authorization: str | None = Header(None)
    ):
        return run(lambda: obs.read(token(authorization), sid, sequence))
