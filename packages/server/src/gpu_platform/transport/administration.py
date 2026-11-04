import re
from datetime import UTC, datetime
from uuid import UUID

from fastapi import Header, Query
from fastapi.responses import JSONResponse
from gpu_platform_contracts.principals import PrincipalCreate

from gpu_platform.application.administration import Administration
from gpu_platform.domain.models import Problem
from gpu_platform.transport.admin_schemas import (
    AuditPage,
    DiagnosticsView,
    MembershipPage,
    MembershipUpdate,
    MembershipView,
    PrincipalPage,
    PrincipalUpdate,
    PrincipalView,
)


def register_administration(app, service, run, token, key, encode_cursor, decode_cursor):
    admin = Administration(service.uow)

    def revision(value, allow_zero=False):
        if value is None:
            raise Problem("PreconditionRequired", 428, "If-Match가 필요합니다.")
        pattern = r'"(0|[1-9][0-9]*)"' if allow_zero else r'"[1-9][0-9]*"'
        if len(value) > 22 or not re.fullmatch(pattern, value):
            raise Problem("InvalidRevision", 400, "If-Match 형식이 잘못되었습니다.")
        return int(value[1:-1])

    @app.get("/api/v1/principals", response_model=PrincipalPage)
    def principals(
        limit: int = Query(default=50, ge=1, le=200),
        after_id: UUID | None = None,
        authorization: str | None = Header(default=None),
    ):
        return run(lambda: admin.principals(token(authorization), limit, after_id))

    @app.post("/api/v1/principals", response_model=PrincipalView, status_code=201)
    def create_principal(
        body: PrincipalCreate,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_none_match: str | None = Header(default=None),
    ):
        credential, request_key = token(authorization), key(idempotency_key)
        if if_none_match is None:
            raise Problem("PreconditionRequired", 428, "If-None-Match가 필요합니다.")
        if if_none_match != "*":
            raise Problem("InvalidPrecondition", 400, "신원 등록은 If-None-Match *가 필요합니다.")
        result = run(
            lambda: admin.create_principal(credential, body.model_dump(mode="json"), request_key)
        )
        return JSONResponse(result, status_code=201, headers={"ETag": f'"{result["revision"]}"'})

    @app.get("/api/v1/principals/{principal_id}", response_model=PrincipalView)
    def principal(principal_id: UUID, authorization: str | None = Header(default=None)):
        result = run(lambda: admin.principal(token(authorization), principal_id))
        return JSONResponse(
            PrincipalView.model_validate(result).model_dump(mode="json"),
            headers={"ETag": f'"{result["revision"]}"'},
        )

    @app.patch("/api/v1/principals/{principal_id}", response_model=PrincipalView)
    def change_principal(
        principal_id: UUID,
        body: PrincipalUpdate,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        credential, request_key, rev = (
            token(authorization),
            key(idempotency_key),
            revision(if_match),
        )
        result = run(
            lambda: admin.change(
                credential, principal_id, None, rev, body.model_dump(mode="json"), request_key
            )
        )
        return JSONResponse(result, headers={"ETag": f'"{result["revision"]}"'})

    @app.get("/api/v1/projects/{project_id}/memberships", response_model=MembershipPage)
    def memberships(
        project_id: UUID,
        limit: int = Query(default=50, ge=1, le=200),
        after_id: UUID | None = None,
        authorization: str | None = Header(default=None),
    ):
        return run(lambda: admin.memberships(token(authorization), project_id, limit, after_id))

    @app.put(
        "/api/v1/projects/{project_id}/memberships/{principal_id}", response_model=MembershipView
    )
    def change_membership(
        project_id: UUID,
        principal_id: UUID,
        body: MembershipUpdate,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        credential, request_key, rev = (
            token(authorization),
            key(idempotency_key),
            revision(if_match, allow_zero=True),
        )
        result = run(
            lambda: admin.change(
                credential, principal_id, project_id, rev, body.model_dump(mode="json"), request_key
            )
        )
        return JSONResponse(result, headers={"ETag": f'"{result["revision"]}"'})

    def audit_page(credential, scope, limit, cursor, read):
        actor = run(lambda: service.me(credential))
        after = decode_cursor(cursor, actor, scope) if cursor else None
        rows = run(lambda: read(after))
        return {
            "items": rows[:limit],
            "next_cursor": encode_cursor(actor, scope, rows[limit - 1])
            if len(rows) > limit
            else None,
            "observed_at": datetime.now(UTC),
        }

    @app.get("/api/v1/audit", response_model=AuditPage)
    def audit(
        project_id: UUID | None = None,
        target_id: UUID | None = None,
        limit: int = Query(default=50, ge=1, le=200),
        cursor: str | None = Query(default=None, max_length=2048),
        authorization: str | None = Header(default=None),
    ):
        credential = token(authorization)
        scope = f"audit:{project_id}:{target_id}"
        return audit_page(
            credential,
            scope,
            limit,
            cursor,
            lambda after: admin.audit(credential, project_id, target_id, limit + 1, after),
        )

    @app.get("/api/v1/workloads/{workload_id}/events", response_model=AuditPage)
    def events(
        workload_id: UUID,
        limit: int = Query(default=50, ge=1, le=200),
        cursor: str | None = Query(default=None, max_length=2048),
        authorization: str | None = Header(default=None),
    ):
        credential = token(authorization)
        return audit_page(
            credential,
            f"events:{workload_id}",
            limit,
            cursor,
            lambda after: admin.events(credential, workload_id, limit + 1, after),
        )

    @app.get("/api/v1/workloads/{workload_id}/diagnostics", response_model=DiagnosticsView)
    def diagnostics(workload_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: admin.diagnostics(token(authorization), workload_id))
