import re
from uuid import UUID

from fastapi import Header, Query
from fastapi.responses import JSONResponse

from gpu_platform.application.credits import CreditService, public
from gpu_platform.domain.models import Problem
from gpu_platform.transport.credit_corrections import register_credit_corrections
from gpu_platform.transport.credit_schemas import (
    BalanceView,
    Binding,
    BindingView,
    Budget,
    BudgetView,
    EnforcementView,
    EntryPage,
    Grant,
    GrantView,
    Kind,
    Publish,
    PublishedView,
    QuoteView,
    RatesView,
    Reason,
    Scope,
)
from gpu_platform.transport.schemas import Submit


def register_credits(app, service, run, token, key, encode_cursor, decode_cursor, validate_spec):
    credits = CreditService(service.uow)

    def revision(value):
        if value is None:
            raise Problem("PreconditionRequired", 428, "If-Match가 필요합니다.")
        if (
            len(value) > 21
            or not re.fullmatch(r'"(0|[1-9][0-9]*)"', value)
            or int(value[1:-1]) >= 2**63 - 1
        ):
            raise Problem("InvalidRevision", 400, "If-Match 형식이 잘못되었습니다.")
        return int(value[1:-1])

    register_credit_corrections(
        app, service, run, token, key, revision, encode_cursor, decode_cursor
    )

    def reply(model, result):
        value = model.model_validate(result).model_dump(mode="json")
        return JSONResponse(value, headers={"ETag": f'"{value["revision"]}"'})

    @app.get("/api/v1/credit/enforcement", response_model=EnforcementView)
    def enforcement(authorization: str | None = Header(default=None)):
        return reply(EnforcementView, run(lambda: credits.mode(token(authorization))))

    @app.post("/api/v1/credit/enforcement:enable", response_model=EnforcementView)
    def enable(
        body: Reason,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        credential, k, rev = token(authorization), key(idempotency_key), revision(if_match)
        return reply(
            EnforcementView,
            run(
                lambda: credits.change(
                    credential, "enable", None, body.model_dump(mode="json"), rev, k
                )
            ),
        )

    @app.post("/api/v1/credit/rates/{version_id}:publish", response_model=PublishedView)
    def publish(
        version_id: UUID,
        body: Publish,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        credential, k, rev = token(authorization), key(idempotency_key), revision(if_match)
        return reply(
            PublishedView,
            run(
                lambda: credits.change(
                    credential, "publish", version_id, body.model_dump(mode="json"), rev, k
                )
            ),
        )

    @app.put("/api/v1/credit/rate-bindings/{project_id}/{kind}", response_model=BindingView)
    def binding(
        project_id: UUID,
        kind: Kind,
        body: Binding,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        credential, k, rev = token(authorization), key(idempotency_key), revision(if_match)
        return reply(
            BindingView,
            run(
                lambda: credits.change(
                    credential, "bind", project_id, body.model_dump(mode="json"), rev, k, kind
                )
            ),
        )

    @app.get("/api/v1/credit/rates", response_model=RatesView)
    def rates(
        project_id: UUID, kind: Kind = "training", authorization: str | None = Header(default=None)
    ):
        return reply(RatesView, run(lambda: credits.rates(token(authorization), project_id, kind)))

    @app.post("/api/v1/credit/grants", response_model=GrantView)
    def grant(
        body: Grant,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        credential, k, rev = token(authorization), key(idempotency_key), revision(if_match)
        return reply(
            GrantView,
            run(
                lambda: credits.change(
                    credential, "grant", body.project_id, body.model_dump(mode="json"), rev, k
                )
            ),
        )

    @app.put("/api/v1/credit/budgets/{scope}/{target_id}", response_model=BudgetView)
    def budget_set(
        scope: Scope,
        target_id: UUID,
        body: Budget,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        credential, k, rev = token(authorization), key(idempotency_key), revision(if_match)
        return reply(
            BudgetView,
            run(
                lambda: credits.change(
                    credential, "budget", target_id, body.model_dump(mode="json"), rev, k, scope
                )
            ),
        )

    @app.get("/api/v1/credit/budgets/{scope}/{target_id}", response_model=BudgetView)
    def budget_show(
        scope: Scope, target_id: UUID, authorization: str | None = Header(default=None)
    ):
        return reply(
            BudgetView, run(lambda: credits.budget(token(authorization), scope, target_id))
        )

    @app.get("/api/v1/credit/balances", response_model=BalanceView)
    def balances(project_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: credits.balances(token(authorization), project_id))

    @app.post("/api/v1/credit/quotes", response_model=QuoteView)
    def quote(body: Submit, authorization: str | None = Header(default=None)):
        credential = token(authorization)
        validate_spec(body)
        return run(lambda: credits.quote(credential, body.model_dump(mode="json")))

    @app.get("/api/v1/credit/entries", response_model=EntryPage)
    def entries(
        project_id: UUID,
        limit: int = Query(default=50, ge=1, le=200),
        cursor: str | None = Query(default=None, max_length=2048),
        authorization: str | None = Header(default=None),
    ):
        credential = token(authorization)
        actor = run(lambda: service.me(credential))
        scope = f"credit.entries:{project_id}"
        after = decode_cursor(cursor, actor, scope) if cursor else None
        rows = run(lambda: credits.entries(credential, project_id, limit + 1, after))
        return {
            "items": public(rows[:limit]),
            "next_cursor": encode_cursor(actor, scope, rows[limit - 1])
            if len(rows) > limit
            else None,
        }
