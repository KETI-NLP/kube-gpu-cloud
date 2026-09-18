import re
from datetime import datetime
from typing import Literal

from fastapi import Header, Response
from pydantic import BaseModel

from gpu_platform.application.reader_providers import ReaderProviderService
from gpu_platform.domain.models import Problem
from gpu_platform.transport.access_leases import AccessReason


class ReaderProviderStatus(BaseModel):
    configured: dict
    revision: int
    state: Literal["Unavailable", "Checking", "Verified", "Active", "Failed", "Revoked"]
    eligible: bool
    active: bool
    expires_at: datetime | None
    proof: dict | None
    error_code: str | None


def register_reader_providers(app, service, run, token, key, provider):
    manager = ReaderProviderService(service.uow, provider)

    @app.middleware("http")
    async def private_headers(request, call_next):
        response = await call_next(request)
        if request.url.path.startswith("/api/v1/reader-provider"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/api/v1/reader-provider", response_model=ReaderProviderStatus)
    def get(authorization: str | None = Header(default=None)):
        return run(lambda: manager.status(token(authorization)))

    def operation(action):
        @app.post(
            "/api/v1/reader-provider:" + action,
            response_model=ReaderProviderStatus,
            name="reader_" + action,
        )
        def change(
            body: AccessReason,
            response: Response,
            authorization: str | None = Header(default=None),
            if_match: str | None = Header(default=None),
            idempotency_key: str | None = Header(default=None),
        ):
            if if_match is None:
                raise Problem("PreconditionRequired", 428, "If-Match가 필요합니다.")
            if (
                not re.fullmatch(r'"(0|[1-9][0-9]{0,18})"', if_match)
                or int(if_match[1:-1]) > 2**63 - 1
            ):
                raise Problem("InvalidRevision", 400, "If-Match 형식이 잘못되었습니다.")

            def apply():
                args = (
                    token(authorization),
                    int(if_match[1:-1]),
                    body.reason,
                    key(idempotency_key),
                )
                return (
                    manager.verify(*args)
                    if action == "verify"
                    else manager.change(
                        args[0], "Active" if action == "activate" else "Revoked", *args[1:]
                    )
                )

            row = run(apply)
            response.headers["ETag"] = f'"{row["revision"]}"'
            return row

    for action in ("verify", "activate", "revoke"):
        operation(action)
