import re
from uuid import UUID

from fastapi import Header, Query
from fastapi.responses import JSONResponse

from gpu_platform.application.investigations import Investigations
from gpu_platform.domain.models import Problem
from gpu_platform.transport.investigation_schemas import (
    InvestigationEvents,
    InvestigationOpen,
    InvestigationPage,
    InvestigationReview,
    InvestigationView,
)


def register_investigations(app, service, run, token, key):
    cases = Investigations(service.uow)

    def response(result):
        return JSONResponse(
            InvestigationView.model_validate(result).model_dump(mode="json"),
            headers={"ETag": f'"{result["revision"]}"'},
        )

    @app.get("/api/v1/investigations", response_model=InvestigationPage)
    def page(
        project_id: UUID,
        limit: int = Query(default=50, ge=1, le=200),
        after_id: UUID | None = None,
        authorization: str | None = Header(default=None),
    ):
        return run(lambda: cases.page(token(authorization), project_id, limit, after_id))

    @app.get("/api/v1/workloads/{workload_id}/investigation", response_model=InvestigationView)
    def show(workload_id: UUID, authorization: str | None = Header(default=None)):
        return response(run(lambda: cases.read(token(authorization), workload_id)))

    @app.post("/api/v1/workloads/{workload_id}/investigation", response_model=InvestigationView)
    def opening(
        workload_id: UUID,
        body: InvestigationOpen,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        credential, request_key = token(authorization), key(idempotency_key)
        return response(
            run(
                lambda: cases.change(
                    credential, workload_id, body.model_dump(mode="json"), request_key
                )
            )
        )

    @app.get(
        "/api/v1/workloads/{workload_id}/investigation/events", response_model=InvestigationEvents
    )
    def events(
        workload_id: UUID,
        limit: int = Query(default=50, ge=1, le=200),
        after_revision: int = Query(default=0, ge=0, le=2**63 - 1),
        authorization: str | None = Header(default=None),
    ):
        return run(
            lambda: cases.read(token(authorization), workload_id, limit=limit, after=after_revision)
        )

    @app.post(
        "/api/v1/workloads/{workload_id}/investigation/reviews", response_model=InvestigationView
    )
    def review(
        workload_id: UUID,
        body: InvestigationReview,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        credential, request_key = token(authorization), key(idempotency_key)
        if if_match is None:
            raise Problem("PreconditionRequired", 428, "If-Match가 필요합니다.")
        if len(if_match) > 21 or not re.fullmatch(r'"[1-9][0-9]*"', if_match):
            raise Problem("InvalidRevision", 400, "If-Match 형식이 잘못되었습니다.")
        revision = int(if_match[1:-1])
        return response(
            run(
                lambda: cases.change(
                    credential, workload_id, body.model_dump(mode="json"), request_key, revision
                )
            )
        )
