import re
from dataclasses import asdict
from datetime import datetime
from uuid import UUID

from fastapi import Header, Request, Response
from pydantic import BaseModel, Field

from gpu_platform.application.access_credentials import AccessCredentialService
from gpu_platform.domain.models import Problem
from gpu_platform.transport.access_leases import AccessReason
from gpu_platform.transport.schemas import Input


class CredentialRequest(Input):
    audience: str = Field(min_length=1, max_length=128)


class CredentialResponse(BaseModel):
    token: str
    expires_at: datetime
    audience: str
    lease_id: UUID


class IssuerBinding(BaseModel):
    issuer_id: UUID
    epoch: UUID
    key_id: str
    audience: str


class IssuerStatus(BaseModel):
    configured: IssuerBinding
    revision: int
    active: bool


class AccessProbe(BaseModel):
    tenant_id: UUID
    project_id: UUID
    principal_id: UUID
    lease_id: UUID
    lease_revision: int
    revocation_generation: int
    source_id: UUID
    cluster_uid: str
    namespace: str
    namespace_uid: UUID
    profile: str
    expires_at: datetime
    audience: str


def register_access_credentials(app, service, run, token, key, signer):
    credentials = AccessCredentialService(service.uow, signer)

    @app.middleware("http")
    async def sensitive_headers(request, call_next):
        response = await call_next(request)
        if request.url.path.startswith(
            ("/api/v1/access-issuer", "/api/v1/access-probe", "/api/v1/cluster-access-leases/")
        ) or request.url.path.endswith(":credential"):
            response.headers["Cache-Control"] = "no-store"
            response.headers["Pragma"] = "no-cache"
        return response

    @app.get("/api/v1/access-issuer", response_model=IssuerStatus)
    def issuer(authorization: str | None = Header(default=None)):
        return run(lambda: credentials.status(token(authorization)))

    @app.post("/api/v1/access-issuer:activate", response_model=IssuerStatus)
    def activate(
        body: AccessReason,
        response: Response,
        authorization: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        if if_match is None:
            raise Problem("PreconditionRequired", 428, "If-Match가 필요합니다.")
        if not re.fullmatch(r'"(0|[1-9][0-9]{0,18})"', if_match) or int(if_match[1:-1]) > 2**63 - 1:
            raise Problem("InvalidRevision", 400, "If-Match 형식이 잘못되었습니다.")
        row = run(
            lambda: credentials.activate(
                token(authorization), int(if_match[1:-1]), body.reason, key(idempotency_key)
            )
        )
        response.headers["ETag"] = f'"{row["revision"]}"'
        return row

    @app.post(
        "/api/v1/cluster-access-leases/{lease_id}:credential", response_model=CredentialResponse
    )
    def issue(
        lease_id: UUID,
        body: CredentialRequest,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        if idempotency_key is not None:
            raise Problem(
                "CredentialReplayUnsupported",
                400,
                "발급 응답은 재생하지 않습니다. Idempotency-Key를 보내지 마세요.",
            )
        return run(lambda: credentials.issue(token(authorization), lease_id, body.audience))

    @app.get("/api/v1/access-probe", response_model=AccessProbe)
    def probe(request: Request, authorization: str | None = Header(default=None)):
        if request.query_params or any(
            h.lower().startswith("impersonate-") for h in request.headers
        ):
            raise Problem(
                "UnsupportedAccessRequest", 400, "probe는 query/impersonation을 지원하지 않습니다."
            )
        return run(lambda: credentials.authorize(token(authorization), asdict))
