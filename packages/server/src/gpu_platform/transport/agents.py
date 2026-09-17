import re
from uuid import UUID

from fastapi import Header, Query
from fastapi.responses import JSONResponse

from gpu_platform.application.agents import AgentService
from gpu_platform.domain.models import Problem
from gpu_platform.transport.agent_schemas import (
    AgentRegistration,
    AgentUpdate,
    AgentView,
    CommandPage,
    Observation,
    ObservationAck,
)


def register_agents(app, service, run, token, key):
    agents = AgentService(service.uow)

    @app.post("/api/v1/agents", status_code=201, response_model=AgentView)
    def register(
        body: AgentRegistration,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        result = run(
            lambda: agents.change(
                token(authorization),
                body.model_dump(mode="json", exclude_none=True),
                key(idempotency_key),
            )
        )
        return JSONResponse(result, status_code=201, headers={"ETag": f'"{result["revision"]}"'})

    @app.get("/api/v1/agents/{agent_id}", response_model=AgentView)
    def get(agent_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: agents.get(token(authorization), agent_id))

    @app.patch("/api/v1/agents/{agent_id}", response_model=AgentView)
    def update(
        agent_id: UUID,
        body: AgentUpdate,
        authorization: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
    ):
        if if_match is None:
            raise Problem("PreconditionRequired", 428, "If-Match가 필요합니다.")
        if len(if_match) > 22 or not re.fullmatch(r'"[1-9][0-9]*"', if_match):
            raise Problem("InvalidRevision", 400, "If-Match 형식이 잘못되었습니다.")
        result = run(
            lambda: agents.change(
                token(authorization),
                body.model_dump(mode="json"),
                key(idempotency_key),
                agent_id,
                int(if_match[1:-1]),
            )
        )
        return JSONResponse(result, headers={"ETag": f'"{result["revision"]}"'})

    @app.get("/api/v1/agents/{agent_id}/commands", response_model=CommandPage)
    def commands(
        agent_id: UUID,
        limit: int = Query(default=20, ge=1, le=50),
        authorization: str | None = Header(default=None),
    ):
        return run(lambda: agents.poll(token(authorization), agent_id, limit))

    @app.post("/api/v1/agents/{agent_id}/observations", response_model=ObservationAck)
    def observation(
        agent_id: UUID, body: Observation, authorization: str | None = Header(default=None)
    ):
        return run(lambda: agents.ingest(token(authorization), agent_id, body))
