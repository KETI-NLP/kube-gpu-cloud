from uuid import UUID

from fastapi import Header

from gpu_platform.application.checkpoints import CheckpointService
from gpu_platform.domain.models import Problem
from gpu_platform.transport.checkpoint_schemas import (
    CheckpointCommit,
    CheckpointPage,
    CheckpointView,
    LineageView,
    Resume,
)
from gpu_platform.transport.schemas import Accepted


def register_checkpoints(app, service, run, token, key):
    checkpoints = CheckpointService(service.uow)

    @app.get("/api/v1/workloads/{workload_id}/checkpoints", response_model=CheckpointPage)
    def read(workload_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: checkpoints.read(token(authorization), workload_id))

    @app.get("/api/v1/workloads/{workload_id}/lineage", response_model=LineageView)
    def lineage(workload_id: UUID, authorization: str | None = Header(default=None)):
        return run(lambda: checkpoints.lineage(token(authorization), workload_id))

    @app.post(
        "/api/v1/agents/{agent_id}/checkpoints/{attempt_id}:commit", response_model=CheckpointView
    )
    def commit(
        agent_id: UUID,
        attempt_id: UUID,
        body: CheckpointCommit,
        authorization: str | None = Header(default=None),
    ):
        return run(
            lambda: checkpoints.commit(
                token(authorization), agent_id, attempt_id, body.model_dump(mode="json")
            )
        )

    @app.post("/api/v1/workloads/{workload_id}:resume", response_model=Accepted, status_code=202)
    def resume(
        workload_id: UUID,
        body: Resume,
        authorization: str | None = Header(default=None),
        if_match: str | None = Header(default=None),
        idempotency_key: str | None = Header(default=None),
    ):
        try:
            revision = int((if_match or "").strip('"'))
            if revision < 1:
                raise ValueError()
        except ValueError:
            raise Problem("RevisionRequired", 400, "If-Match revision이 필요합니다.") from None
        return run(
            lambda: checkpoints.resume(
                token(authorization),
                workload_id,
                revision,
                key(idempotency_key),
                body.model_dump(mode="json"),
            )
        )
