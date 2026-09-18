"""Explicit sampled NDJSON API; not Kubernetes resourceVersion watch or Pod logs."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import Header, Query, Request

from gpu_platform.application.snapshot_follow import SnapshotFollow
from gpu_platform.domain.models import Problem
from gpu_platform.transport.guarded_stream import (
    SNAPSHOT_TIMEOUT,
    BoundedCalls,
    GuardedSnapshotResponse,
    StreamSlots,
    frame,
)


def register_snapshot_follow(app, manager, run, token, gateway, reader):
    calls, slots = BoundedCalls(), StreamSlots()
    app.state.follow_calls, app.state.follow_slots = calls, slots

    @app.get(
        "/api/v1/cluster-reader/{lease_id}/attempts/{attempt_id}/{resource}/follow",
        response_class=GuardedSnapshotResponse,
        status_code=200,
        responses={200: {"content": {"application/x-ndjson": {"schema": {"type": "string"}}}}},
    )
    async def follow(
        lease_id: UUID,
        attempt_id: UUID,
        resource: Literal["jobs", "pods"],
        request: Request,
        seconds: Annotated[int, Query(ge=1, le=30)] = 30,
        authorization: str | None = Header(default=None),
    ):
        if (
            any(k != "seconds" for k in request.query_params)
            or len(request.query_params.getlist("seconds")) > 1
            or any(h.lower().startswith("impersonate-") for h in request.headers)
        ):
            raise Problem("UnsupportedAccessRequest", 400, "지원하지 않는 연속 조회 요청입니다.")
        if request.headers.get("accept", "*/*") not in {"*/*", "application/x-ndjson"}:
            raise Problem("NotAcceptable", 406, "NDJSON만 지원합니다.")
        if gateway is None or reader is None:
            raise Problem("StreamUnavailable", 503, "TLS gateway/reader 구성이 필요합니다.")
        credential = token(authorization)
        slots.acquire(lease_id)
        try:

            def prepare():
                bound = SnapshotFollow(
                    manager, reader, gateway, credential, lease_id, attempt_id, resource
                )
                value = bound.snapshot()
                frame(
                    {"version": 1, "type": "snapshot", "sequence": 0, "resource": resource, **value}
                )
                return bound, value

            bound, value = await calls.call(lambda: run(prepare), SNAPSHOT_TIMEOUT)
            return GuardedSnapshotResponse(
                bound, calls, value, seconds, lambda: slots.release(lease_id)
            )
        except BaseException as error:
            slots.release(lease_id)
            if isinstance(error, TimeoutError):
                raise Problem(
                    "StreamDependencyTimeout", 503, "연속 조회 준비 시간이 초과됐습니다."
                ) from None
            raise
