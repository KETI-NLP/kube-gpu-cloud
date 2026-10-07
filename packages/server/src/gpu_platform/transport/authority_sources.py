import re
from typing import Literal
from uuid import UUID

from fastapi import Header, Path
from pydantic import Field

from gpu_platform.application.authority_sources import AuthoritySourceService
from gpu_platform.domain.models import Problem
from gpu_platform.transport.schemas import Input


class AuthorityRegisterSource(Input):
    project_id: UUID
    registration: dict
    token_hash: str = Field(pattern="^[a-f0-9]{64}$")
    reason: str = Field(min_length=1, max_length=500)


class AuthorityRevokeSource(Input):
    project_id: UUID
    reason: str = Field(min_length=1, max_length=500)


class AuthorityEnvelope(Input):
    body: dict
    signature: str = Field(pattern="^[a-f0-9]{128}$")


class AuthorityReceipt(Input):
    id: UUID
    source_id: UUID
    epoch: UUID
    session_id: UUID
    sequence: int
    envelope_hash: str
    registration_revision: int
    registration_digest: str
    decision: Literal["Accepted", "Gap", "Conflict"]
    head_sequence: int
    head_hash: str
    accounting_eligible: Literal[False]
    release_verified: Literal[False]
    execution_enabled: Literal[False]
    snapshot_hash: str | None = None
    fact_hash: str | None = None
    settlement_authorized: Literal[False] | None = None


def _revision(value):
    if value is None:
        raise Problem("PreconditionRequired", 428, "If-Match가 필요합니다.")
    if not re.fullmatch(r'"(0|[1-9][0-9]{0,17})"', value):
        raise Problem("InvalidRevision", 400, "If-Match 형식이 잘못되었습니다.")
    return int(value[1:-1])


def register_authority_sources(app, service, run, token, key):
    def register_kind(kind, plural, item):
        manager = AuthoritySourceService(service.uow, kind)

        def register(
            body: AuthorityRegisterSource,
            authorization: str | None = Header(None),
            if_match: str | None = Header(None),
            idempotency_key: str | None = Header(None),
        ):
            return run(
                lambda: manager.register(
                    token(authorization),
                    body.model_dump(mode="json"),
                    _revision(if_match),
                    key(idempotency_key),
                )
            )

        def revoke(
            source_id: UUID,
            body: AuthorityRevokeSource,
            authorization: str | None = Header(None),
            if_match: str | None = Header(None),
            idempotency_key: str | None = Header(None),
        ):
            return run(
                lambda: manager.revoke(
                    token(authorization),
                    source_id,
                    body.project_id,
                    _revision(if_match),
                    body.reason,
                    key(idempotency_key),
                )
            )

        def append(
            body: AuthorityEnvelope,
            authorization: str | None = Header(None),
        ):
            return run(
                lambda: manager.ingest(
                    token(authorization), body.model_dump(mode="json", exclude_none=True)
                )
            )

        def catalog(authorization: str | None = Header(None)):
            return run(lambda: manager.catalog(token(authorization)))

        def current_registration(authorization: str | None = Header(None)):
            return run(lambda: manager.current_registration(token(authorization)))

        def session(
            session_id: UUID,
            authorization: str | None = Header(None),
        ):
            return run(lambda: manager.read(token(authorization), session_id))

        def receipt(
            session_id: UUID,
            sequence: int = Path(ge=1, le=10000),
            authorization: str | None = Header(None),
        ):
            return run(lambda: manager.read(token(authorization), session_id, sequence))

        app.post(f"/api/v1/{plural}", name=f"register_{kind}_authority_source")(register)
        app.post(
            f"/api/v1/{plural}/{{source_id}}:revoke",
            name=f"revoke_{kind}_authority_source",
        )(revoke)
        app.post(
            f"/internal/v1/{item}",
            response_model=AuthorityReceipt,
            response_model_exclude_none=True,
            name=f"append_{kind}_authority_evidence",
        )(append)
        app.get(
            f"/internal/v1/{kind}-authority-registration",
            name=f"get_current_{kind}_authority_registration",
        )(current_registration)
        app.get(
            f"/internal/v1/{kind}-authority-sessions",
            name=f"list_{kind}_authority_sessions",
        )(catalog)
        app.get(
            f"/internal/v1/{kind}-authority-sessions/{{session_id}}",
            name=f"get_{kind}_authority_session",
        )(session)
        app.get(
            f"/internal/v1/{kind}-authority-sessions/{{session_id}}/receipts/{{sequence}}",
            response_model=AuthorityReceipt,
            response_model_exclude_none=True,
            name=f"get_{kind}_authority_receipt",
        )(receipt)

    register_kind("allocation", "allocation-authority-sources", "allocation-authority-snapshots")
    register_kind("release", "release-authority-sources", "release-authority-facts")
