import re
from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import Header, Request, Response
from pydantic import BaseModel, Field

from gpu_platform.application.access_credentials import AccessCredentialService
from gpu_platform.application.cluster_sessions import ClusterSessionService
from gpu_platform.domain.models import Problem
from gpu_platform.transport.access_credentials import (
    CredentialRequest,
    CredentialResponse,
    IssuerStatus,
)
from gpu_platform.transport.access_leases import AccessReason


class ProvisionRequest(AccessReason):
    lease_revision: int = Field(strict=True, ge=1, le=2**63 - 1)


class ClusterSessionView(BaseModel):
    lease_id: UUID
    revision: int
    lease_revision: int
    state: Literal["Unavailable", "Provisioning", "Active", "Failed"]
    effective_state: Literal[
        "Unavailable", "Provisioning", "Active", "Failed", "Invalidated", "Expired"
    ]
    active: bool
    credentials_available: bool
    expires_at: datetime | None
    error_code: str | None


class ClusterSnapshot(BaseModel):
    items: list[dict]
    live_observation: bool


def register_cluster_access(app, service, run, token, key, signer, provider, reader):
    manager = ClusterSessionService(service.uow, signer, provider)
    issuer = AccessCredentialService(service.uow, signer)

    def revision(value):
        if value is None:
            raise Problem("PreconditionRequired", 428, "If-Match가 필요합니다.")
        if not re.fullmatch(r'"(0|[1-9][0-9]{0,18})"', value) or int(value[1:-1]) > 2**63 - 1:
            raise Problem("InvalidRevision", 400, "If-Match 형식이 잘못되었습니다.")
        return int(value[1:-1])

    @app.middleware("http")
    async def private_headers(request, call_next):
        response = await call_next(request)
        if request.url.path.startswith(("/api/v1/cluster-issuer", "/api/v1/cluster-reader")):
            response.headers["Cache-Control"] = "no-store"
            response.headers["Pragma"] = "no-cache"
        return response

    @app.get("/api/v1/cluster-issuer", response_model=IssuerStatus)
    def issuer_status(authorization: str | None = Header(default=None)):
        return run(lambda: issuer.status(token(authorization)))

    @app.post("/api/v1/cluster-issuer:activate", response_model=IssuerStatus)
    def activate(
        body: AccessReason,
        response: Response,
        authorization: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        rev = revision(if_match)
        row = run(
            lambda: issuer.activate(token(authorization), rev, body.reason, key(idempotency_key))
        )
        response.headers["ETag"] = f'"{row["revision"]}"'
        return row

    path = "/api/v1/cluster-access-leases/{lease_id}"

    @app.get(path + "/session", response_model=ClusterSessionView)
    def status(
        lease_id: UUID, response: Response, authorization: str | None = Header(default=None)
    ):
        row = run(lambda: manager.status(token(authorization), lease_id))
        response.headers["ETag"] = f'"{row["revision"]}"'
        return row

    @app.post(path + "/session:provision", response_model=ClusterSessionView)
    def provision(
        lease_id: UUID,
        body: ProvisionRequest,
        response: Response,
        authorization: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        rev = revision(if_match)
        row = run(
            lambda: manager.provision(
                token(authorization),
                lease_id,
                rev,
                body.lease_revision,
                body.reason,
                key(idempotency_key),
            )
        )
        response.headers["ETag"] = f'"{row["revision"]}"'
        return row

    @app.post(path + ":cluster-credential", response_model=CredentialResponse)
    def issue(
        lease_id: UUID,
        body: CredentialRequest,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        if idempotency_key is not None:
            raise Problem("CredentialReplayUnsupported", 400, "발급 응답은 재생하지 않습니다.")
        return run(lambda: manager.issue(token(authorization), lease_id, body.audience))

    @app.get(
        "/api/v1/cluster-reader/{lease_id}/attempts/{attempt_id}/{resource}",
        response_model=ClusterSnapshot,
    )
    def snapshot(
        lease_id: UUID,
        attempt_id: UUID,
        resource: Literal["jobs", "pods"],
        request: Request,
        authorization: str | None = Header(default=None),
    ):
        if request.query_params or any(
            h.lower().startswith("impersonate-") for h in request.headers
        ):
            raise Problem(
                "UnsupportedAccessRequest", 400, "query/impersonation은 지원하지 않습니다."
            )
        if reader is None:
            raise Problem("ClusterReaderUnavailable", 503, "reader가 구성되지 않았습니다.")
        return run(lambda: reader(manager, token(authorization), lease_id, attempt_id, resource))

    return manager
