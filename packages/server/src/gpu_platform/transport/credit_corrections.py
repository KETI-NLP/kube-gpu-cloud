from uuid import UUID

from fastapi import Header, Query
from fastapi.responses import JSONResponse
from pydantic import AwareDatetime

from gpu_platform.application.credit_corrections import CreditCorrectionService
from gpu_platform.application.credits import public
from gpu_platform.transport.credit_schemas import (
    CorrectionDecision,
    CorrectionPage,
    CorrectionRequest,
    CorrectionView,
    GrantAllocationPage,
    PeriodView,
)


def register_credit_corrections(
    app, service, run, token, key, revision, encode_cursor, decode_cursor
):
    credits = CreditCorrectionService(service.uow)

    def response(row):
        return JSONResponse(
            CorrectionView.model_validate(row).model_dump(mode="json"),
            headers={"ETag": f'"{row["revision"]}"'},
        )

    @app.post("/api/v1/credit/corrections", response_model=CorrectionView)
    def request(
        body: CorrectionRequest,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        credential, k, rev = token(authorization), key(idempotency_key), revision(if_match)
        return response(
            run(
                lambda: credits.change_correction(
                    credential, None, body.model_dump(mode="json"), rev, k
                )
            )
        )

    @app.post("/api/v1/credit/corrections/{correction_id}:decide", response_model=CorrectionView)
    def decide(
        correction_id: UUID,
        body: CorrectionDecision,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        credential, k, rev = token(authorization), key(idempotency_key), revision(if_match)
        return response(
            run(
                lambda: credits.change_correction(
                    credential, correction_id, body.model_dump(mode="json"), rev, k
                )
            )
        )

    @app.get("/api/v1/credit/corrections/{correction_id}", response_model=CorrectionView)
    def show(correction_id: UUID, authorization: str | None = Header(default=None)):
        return response(run(lambda: credits.correction(token(authorization), correction_id)))

    def page(credential, scope, limit, cursor, fetch):
        actor = run(lambda: service.me(credential))
        after = decode_cursor(cursor, actor, scope) if cursor else None
        rows = run(lambda: fetch(limit + 1, after))
        return {
            "items": public(rows[:limit]),
            "next_cursor": encode_cursor(actor, scope, rows[limit - 1])
            if len(rows) > limit
            else None,
        }

    @app.get("/api/v1/credit/corrections", response_model=CorrectionPage)
    def listing(
        project_id: UUID,
        limit: int = Query(default=50, ge=1, le=200),
        cursor: str | None = Query(default=None, max_length=2048),
        authorization: str | None = Header(default=None),
    ):
        credential = token(authorization)
        return page(
            credential,
            f"credit.corrections:{project_id}",
            limit,
            cursor,
            lambda n, after: credits.correction_page(credential, project_id, n, after),
        )

    @app.get("/api/v1/credit/periods", response_model=PeriodView)
    def period(
        project_id: UUID,
        period_start: AwareDatetime,
        authorization: str | None = Header(default=None),
    ):
        return run(lambda: credits.period(token(authorization), project_id, period_start))

    @app.get("/api/v1/credit/grant-allocations", response_model=GrantAllocationPage)
    def allocations(
        project_id: UUID,
        period_start: AwareDatetime,
        limit: int = Query(default=50, ge=1, le=200),
        cursor: str | None = Query(default=None, max_length=2048),
        authorization: str | None = Header(default=None),
    ):
        credential = token(authorization)
        return page(
            credential,
            f"credit.allocations:{project_id}:{period_start.isoformat()}",
            limit,
            cursor,
            lambda n, after: credits.period(
                credential, project_id, period_start, limit=n, after=after
            ),
        )
