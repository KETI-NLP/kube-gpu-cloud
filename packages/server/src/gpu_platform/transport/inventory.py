import re
from uuid import UUID

from fastapi import Header, Query
from fastapi.responses import JSONResponse

from gpu_platform.application.inventory import InventoryService
from gpu_platform.domain.models import Problem
from gpu_platform.transport.inventory_links import register_inventory_links
from gpu_platform.transport.inventory_schemas import (
    InventoryAck,
    InventoryControl,
    InventoryDecision,
    InventoryDecisionView,
    InventoryEvents,
    InventoryScan,
    InventoryScopes,
    ScopeBind,
    ScopeReview,
    ScopeView,
)


def register_inventory(app, service, run, token, key):
    register_inventory_links(app, service, run, token, key)
    inventory = InventoryService(service.uow)

    def response(row):
        return JSONResponse(
            ScopeView.model_validate(row).model_dump(mode="json"),
            headers={"ETag": f'"{row["revision"]}"'},
        )

    @app.get("/api/v1/inventory-scopes", response_model=InventoryScopes)
    def page(
        project_id: UUID,
        after_id: UUID | None = None,
        limit: int = Query(default=50, ge=1, le=200),
        authorization: str | None = Header(default=None),
    ):
        return run(lambda: inventory.page(token(authorization), project_id, after_id, limit))

    @app.post("/api/v1/inventory-scopes/{agent_id}", response_model=ScopeView)
    def bind(
        agent_id: UUID,
        body: ScopeBind,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        return response(
            run(
                lambda: inventory.change(
                    token(authorization),
                    agent_id,
                    body.model_dump(mode="json"),
                    key(idempotency_key),
                )
            )
        )

    @app.get("/api/v1/inventory-scopes/{agent_id}", response_model=ScopeView)
    def show(agent_id: UUID, authorization: str | None = Header(default=None)):
        return response(run(lambda: inventory.read(token(authorization), agent_id)))

    @app.get("/api/v1/inventory-scopes/{agent_id}/events", response_model=InventoryEvents)
    def events(
        agent_id: UUID,
        after_revision: int = Query(default=0, ge=0, le=2**63 - 1),
        limit: int = Query(default=50, ge=1, le=200),
        authorization: str | None = Header(default=None),
    ):
        return run(
            lambda: inventory.read(
                token(authorization), agent_id, after=after_revision, limit=limit
            )
        )

    @app.post("/api/v1/inventory-scopes/{agent_id}/reviews", response_model=ScopeView)
    def review(
        agent_id: UUID,
        body: ScopeReview,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        if if_match is None:
            raise Problem("PreconditionRequired", 428, "If-Match가 필요합니다.")
        if not re.fullmatch(r'"[1-9][0-9]{0,18}"', if_match):
            raise Problem("InvalidRevision", 400, "If-Match 형식이 잘못되었습니다.")
        return response(
            run(
                lambda: inventory.change(
                    token(authorization),
                    agent_id,
                    body.model_dump(mode="json"),
                    key(idempotency_key),
                    int(if_match[1:-1]),
                )
            )
        )

    @app.post("/api/v1/agents/{agent_id}/inventory/scans", response_model=InventoryAck)
    def scan(agent_id: UUID, body: InventoryScan, authorization: str | None = Header(default=None)):
        return run(
            lambda: inventory.agent(
                token(authorization),
                agent_id,
                scan=body.model_dump(mode="json", exclude_unset=True),
            )
        )

    @app.get("/api/v1/agents/{agent_id}/inventory/control", response_model=InventoryControl)
    def control(agent_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: inventory.agent(token(authorization), agent_id))

    @app.post(
        "/api/v1/agents/{agent_id}/inventory/clear-requests/{request_id}:ack",
        response_model=InventoryDecisionView,
    )
    def decision(
        agent_id: UUID,
        request_id: UUID,
        body: InventoryDecision,
        authorization: str | None = Header(default=None),
    ):
        return run(
            lambda: inventory.agent(
                token(authorization),
                agent_id,
                request_id=request_id,
                decision=body.model_dump(mode="json"),
            )
        )
