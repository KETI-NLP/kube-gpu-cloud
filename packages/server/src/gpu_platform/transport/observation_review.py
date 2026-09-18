from uuid import UUID

from fastapi import Header, Path, Query
from pydantic import Field

from gpu_platform.application.observation_review import ObservationReviewService
from gpu_platform.transport import observation_review_schemas as views
from gpu_platform.transport.observations import ObservationEnvelope, revision
from gpu_platform.transport.schemas import Input


class ObservationPolicyChange(Input):
    freshness_seconds: int = Field(strict=True, ge=1, le=3600)
    retention_days: int = Field(strict=True, ge=1, le=365)
    hold: bool = Field(strict=True)
    reason: str = Field(min_length=1, max_length=500)


class ObservationBindingCreate(Input):
    session_id: UUID
    sequence: int = Field(strict=True, ge=1, le=10000)
    attempt_id: UUID
    rank: int = Field(strict=True, ge=0, le=1)
    container_id: str = Field(pattern="^[a-f0-9]{64}$")
    reason: str = Field(min_length=1, max_length=500)


class ObservationBindingRevoke(Input):
    binding_id: UUID
    reason: str = Field(min_length=1, max_length=500)


class ObservationRetain(Input):
    envelope: ObservationEnvelope
    reason: str = Field(min_length=1, max_length=500)


ZERO_UUID = UUID(int=0)


def register_observation_review(app, service, run, token, key):
    s = ObservationReviewService(service.uow)

    @app.put(
        "/api/v1/observation-sources/{source_id}/policy", response_model=views.ObservationPolicyView
    )
    def policy(
        source_id: UUID,
        body: ObservationPolicyChange,
        authorization: str | None = Header(None),
        if_match: str | None = Header(None),
        idempotency_key: str | None = Header(None),
    ):
        return run(
            lambda: s.mutate(
                token(authorization),
                source_id,
                "policy",
                body.model_dump(mode="json"),
                key(idempotency_key),
                revision(if_match),
            )
        )

    @app.post(
        "/api/v1/observation-sources/{source_id}/bindings",
        response_model=views.ObservationBindingCreated,
    )
    def bind(
        source_id: UUID,
        body: ObservationBindingCreate,
        authorization: str | None = Header(None),
        idempotency_key: str | None = Header(None),
    ):
        return run(
            lambda: s.mutate(
                token(authorization),
                source_id,
                "bind",
                body.model_dump(mode="json"),
                key(idempotency_key),
            )
        )

    @app.post(
        "/api/v1/observation-sources/{source_id}/bindings:revoke",
        response_model=views.ObservationBindingRevoked,
    )
    def unbind(
        source_id: UUID,
        body: ObservationBindingRevoke,
        authorization: str | None = Header(None),
        idempotency_key: str | None = Header(None),
    ):
        return run(
            lambda: s.mutate(
                token(authorization),
                source_id,
                "unbind",
                body.model_dump(mode="json"),
                key(idempotency_key),
            )
        )

    @app.post(
        "/api/v1/observation-sources/{source_id}/retained",
        response_model=views.ObservationInvestigationReceipt,
    )
    def retain(
        source_id: UUID,
        body: ObservationRetain,
        authorization: str | None = Header(None),
        idempotency_key: str | None = Header(None),
    ):
        return run(
            lambda: s.mutate(
                token(authorization),
                source_id,
                "retain",
                body.model_dump(mode="json"),
                key(idempotency_key),
            )
        )

    @app.get(
        "/api/v1/observation-sources/{source_id}/retained/{ident}",
        response_model=views.ObservationRetainedExport,
    )
    def retained(source_id: UUID, ident: UUID, authorization: str | None = Header(None)):
        return run(
            lambda: s.read(token(authorization), "retained", source_id=source_id, ident=ident)
        )

    @app.get(
        "/api/v1/observation-sources/{source_id}/retention-plan",
        response_model=views.ObservationRetentionPlan,
    )
    def plan(source_id: UUID, authorization: str | None = Header(None)):
        return run(lambda: s.read(token(authorization), "plan", source_id=source_id))

    @app.get(
        "/api/v1/observation-sessions/{sid}/decision",
        response_model=views.ObservationCurrentDecision,
    )
    def current(sid: UUID, authorization: str | None = Header(None)):
        return run(lambda: s.read(token(authorization), "decision", sid=sid))

    @app.get(
        "/api/v1/observation-sessions/{sid}/batches/{sequence}",
        response_model=views.ObservationRawExport,
    )
    def raw(
        sid: UUID, sequence: int = Path(ge=1, le=10000), authorization: str | None = Header(None)
    ):
        return run(lambda: s.read(token(authorization), "raw", sid=sid, sequence=sequence))

    @app.get(
        "/api/v1/observation-sessions/{sid}/bindings", response_model=views.ObservationBindingPage
    )
    def bindings(
        sid: UUID,
        after: UUID = ZERO_UUID,
        limit: int = Query(50, ge=1, le=50),
        authorization: str | None = Header(None),
    ):
        return run(
            lambda: s.read(token(authorization), "bindings", sid=sid, after=after, limit=limit)
        )

    @app.get(
        "/api/v1/observation-sources/{source_id}/bindings/{ident}/events",
        response_model=views.ObservationContextEvents,
    )
    def events(
        source_id: UUID,
        ident: UUID,
        after: int = Query(0, ge=0, le=10000),
        limit: int = Query(50, ge=1, le=100),
        authorization: str | None = Header(None),
    ):
        return run(
            lambda: s.read(
                token(authorization),
                "events",
                source_id=source_id,
                ident=ident,
                after=after,
                limit=limit,
            )
        )
