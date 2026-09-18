import re
from uuid import UUID

from fastapi import Header, Query

from gpu_platform.application.inventory_links import InventoryLinksService
from gpu_platform.domain.models import Problem
from gpu_platform.transport.inventory_schemas import (
    InventoryLinkInput,
    InventoryLinkPage,
    InventoryLinkView,
)


def register_inventory_links(app, service, run, token, key):
    links = InventoryLinksService(service.uow)

    @app.post("/api/v1/inventory-scopes/{agent_id}/attempt-links", response_model=InventoryLinkView)
    def create(
        agent_id: UUID,
        body: InventoryLinkInput,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        if if_match is None:
            raise Problem("PreconditionRequired", 428, "If-Match가 필요합니다.")
        if not re.fullmatch(r'"[1-9][0-9]{0,18}"', if_match) or int(if_match[1:-1]) > 2**63 - 1:
            raise Problem("InvalidRevision", 400, "If-Match 형식이 잘못되었습니다.")
        return run(
            lambda: links.create(
                token(authorization),
                agent_id,
                body.model_dump(mode="json"),
                int(if_match[1:-1]),
                key(idempotency_key),
            )
        )

    @app.get("/api/v1/inventory-scopes/{agent_id}/attempt-links", response_model=InventoryLinkPage)
    def page(
        agent_id: UUID,
        after_position: int = Query(default=0, ge=0, le=2**63 - 1),
        limit: int = Query(default=50, ge=1, le=200),
        authorization: str | None = Header(default=None),
    ):
        return run(
            lambda: links.read(
                token(authorization), agent_id=agent_id, after=after_position, limit=limit
            )
        )

    @app.get(
        "/api/v1/inventory-scopes/{agent_id}/attempt-links/{link_id}",
        response_model=InventoryLinkView,
    )
    def detail(agent_id: UUID, link_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: links.read(token(authorization), agent_id=agent_id, link_id=link_id))

    @app.get("/api/v1/workloads/{workload_id}/inventory-links", response_model=InventoryLinkPage)
    def workload_links(
        workload_id: UUID,
        after_position: int = Query(default=0, ge=0, le=2**63 - 1),
        limit: int = Query(default=50, ge=1, le=200),
        authorization: str | None = Header(default=None),
    ):
        return run(
            lambda: links.read(
                token(authorization), workload_id=workload_id, after=after_position, limit=limit
            )
        )
