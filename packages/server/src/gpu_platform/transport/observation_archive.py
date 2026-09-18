from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import Header, Path
from pydantic import Field

from gpu_platform.application.observation_archive import ObservationArchiveService
from gpu_platform.transport.observations import ObservationEnvelope, ObservationReceipt, revision
from gpu_platform.transport.schemas import Input


class ObservationArchiveChange(Input):
    reason: str = Field(min_length=1, max_length=500)


class ObservationArchiveStatus(Input):
    protocol: Literal["observation-archive-v1"]
    session_id: UUID
    sequence: int
    state: Literal["Hot", "ArchiveIntent", "ArchiveVerified", "RawPurged"]
    archive_id: UUID | None
    object_hash: str | None
    store_id: UUID | None
    object_bytes: int | None
    verified_at: datetime | None
    purged_at: datetime | None
    receipt: ObservationReceipt
    hot_present: bool
    accounting_eligible: Literal[False]
    execution_enabled: Literal[False]


class ObservationArchivePurgePlan(Input):
    archive: ObservationArchiveStatus
    policy_revision: int
    blockers: list[str]
    purge_allowed: bool
    retained_bytes: int
    accounting_eligible: Literal[False]
    execution_enabled: Literal[False]


class ObservationArchiveBundle(Input):
    schema_version: Literal["observation-archive-v1"] = Field(alias="schema")
    registration: dict
    raw: dict
    envelope: ObservationEnvelope
    receipt: ObservationReceipt


class ObservationArchiveExport(Input):
    descriptor: ObservationArchiveStatus
    bundle: ObservationArchiveBundle | None


class ObservationArchiveProtocol(Input):
    protocol: Literal["observation-archive-v1"]
    enabled: bool
    receipt_contract: Literal["unchanged-v1"]
    local_gc: Literal[False]
    accounting_eligible: Literal[False]
    execution_enabled: Literal[False]


def register_observation_archive(app, service, run, token, key):
    s = ObservationArchiveService(service.uow)

    @app.post(
        "/api/v1/observation-sessions/{sid}/archive/{sequence}:intent",
        response_model=ObservationArchiveStatus,
    )
    def intent(
        sid: UUID,
        body: ObservationArchiveChange,
        sequence: int = Path(ge=1, le=10000),
        authorization: str | None = Header(None),
        idempotency_key: str | None = Header(None),
    ):
        return run(
            lambda: s.mutate(
                token(authorization), sid, sequence, "intent", body.reason, key(idempotency_key)
            )
        )

    @app.post(
        "/api/v1/observation-sessions/{sid}/archive/{sequence}:verify",
        response_model=ObservationArchiveStatus,
    )
    def verify_archive(
        sid: UUID,
        body: ObservationArchiveChange,
        sequence: int = Path(ge=1, le=10000),
        authorization: str | None = Header(None),
        idempotency_key: str | None = Header(None),
    ):
        return run(
            lambda: s.mutate(
                token(authorization), sid, sequence, "verify", body.reason, key(idempotency_key)
            )
        )

    @app.post(
        "/api/v1/observation-sessions/{sid}/archive/{sequence}:purge",
        response_model=ObservationArchiveStatus,
    )
    def purge(
        sid: UUID,
        body: ObservationArchiveChange,
        sequence: int = Path(ge=1, le=10000),
        authorization: str | None = Header(None),
        idempotency_key: str | None = Header(None),
        if_match: str | None = Header(None),
    ):
        return run(
            lambda: s.mutate(
                token(authorization),
                sid,
                sequence,
                "purge",
                body.reason,
                key(idempotency_key),
                revision(if_match),
            )
        )

    @app.get(
        "/api/v1/observation-sessions/{sid}/archive/{sequence}",
        response_model=ObservationArchiveStatus,
    )
    def status(
        sid: UUID, sequence: int = Path(ge=1, le=10000), authorization: str | None = Header(None)
    ):
        return run(lambda: s.read(token(authorization), sid, sequence))

    @app.get("/internal/v1/observation-archive-protocol", response_model=ObservationArchiveProtocol)
    def protocol(authorization: str | None = Header(None)):
        return run(lambda: s.read(token(authorization), source=True))

    @app.get(
        "/internal/v1/observation-sessions/{sid}/archive/{sequence}",
        response_model=ObservationArchiveExport,
    )
    def export(
        sid: UUID, sequence: int = Path(ge=1, le=10000), authorization: str | None = Header(None)
    ):
        return run(lambda: s.read(token(authorization), sid, sequence, source=True))

    @app.get(
        "/api/v1/observation-sessions/{sid}/archive/{sequence}/plan",
        response_model=ObservationArchivePurgePlan,
    )
    def plan(
        sid: UUID, sequence: int = Path(ge=1, le=10000), authorization: str | None = Header(None)
    ):
        return run(lambda: s.read(token(authorization), sid, sequence, plan=True))
