"""Bounded JSON strings, never raw terminal log bytes or automatic reconnection."""

import asyncio
import codecs
import json
from contextlib import aclosing
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import Header, Query, Request
from starlette.responses import Response

from gpu_platform.domain.models import Problem
from gpu_platform.transport.guarded_stream import (
    CHECK_INTERVAL,
    CHECK_TIMEOUT,
    SEND_TIMEOUT,
    SNAPSHOT_TIMEOUT,
)

MAX_FRAME, MAX_TOTAL = 65536, 262144


class PodLogResponse(Response):
    media_type = "application/x-ndjson"

    def __init__(self, bound, calls, seconds, follow, tail, release):
        super().__init__(headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})
        self.raw_headers = [(k, v) for k, v in self.raw_headers if k != b"content-length"]
        self.bound, self.calls, self.seconds = bound, calls, seconds
        self.follow, self.tail, self.release = follow, tail, release

    async def __call__(self, scope, receive, send):
        tasks = []
        sequence, total = 0, 0
        decoder = codecs.getincrementaldecoder("utf-8")("strict")

        async def emit(kind, **payload):
            nonlocal sequence, total
            value = {
                "version": 1,
                "type": kind,
                "sequence": sequence,
                "pod_uid": self.bound.pod_uid,
                "container": self.bound.baseline["container"],
                **payload,
            }
            # ensure_ascii escapes terminal controls AND Unicode bidi/separator characters.
            raw = (json.dumps(value, ensure_ascii=True, separators=(",", ":")) + "\n").encode()
            if len(raw) > MAX_FRAME or total + len(raw) > MAX_TOTAL - (
                1024 if kind != "end" else 0
            ):
                raise Problem("LogByteLimit", 413, "로그 전송 한도를 초과했습니다.")
            await self.calls.call(self.bound.check, CHECK_TIMEOUT)
            await asyncio.wait_for(
                send({"type": "http.response.body", "body": raw, "more_body": True}), SEND_TIMEOUT
            )
            total += len(raw)
            sequence += 1

        async def produce():
            async with aclosing(self.bound.chunks(self.follow, self.tail)) as chunks:
                async for chunk in chunks:
                    # No bytes leave quarantine until current Pod UID/container + authority match.
                    await self.calls.call(self.bound.check, CHECK_TIMEOUT)
                    text = decoder.decode(chunk)
                    if text:
                        await emit("chunk", text=text)
            text = decoder.decode(b"", final=True)
            if text:
                await emit("chunk", text=text)

        async def monitor():
            while True:
                await asyncio.sleep(CHECK_INTERVAL)
                await self.calls.call(self.bound.check, CHECK_TIMEOUT)

        async def disconnected():
            while (await receive())["type"] != "http.disconnect":
                pass

        try:
            await asyncio.wait_for(
                send({"type": "http.response.start", "status": 200, "headers": self.raw_headers}),
                SEND_TIMEOUT,
            )
            producer, guard = asyncio.create_task(produce()), asyncio.create_task(monitor())
            disconnect, deadline = (
                asyncio.create_task(disconnected()),
                asyncio.create_task(asyncio.sleep(self.seconds)),
            )
            tasks = [producer, guard, disconnect, deadline]
            done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            completed = (
                producer in done and not producer.cancelled() and producer.exception() is None
            )
            normal = done == {producer} and completed
            timed = done == {deadline}
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            if normal or timed:
                await emit("end", reason="SourceClosed" if normal else "DurationReached")
            await asyncio.wait_for(
                send({"type": "http.response.body", "body": b"", "more_body": False}), SEND_TIMEOUT
            )
        except Exception:
            pass
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            self.release()


def register_pod_logs(app, manager, provider, gateway, factory, run, token):
    @app.get(
        "/api/v1/cluster-reader/{lease_id}/attempts/{attempt_id}/pods/{pod_uid}/logs",
        response_class=PodLogResponse,
        status_code=200,
        responses={200: {"content": {"application/x-ndjson": {"schema": {"type": "string"}}}}},
    )
    async def logs(
        lease_id: UUID,
        attempt_id: UUID,
        pod_uid: UUID,
        request: Request,
        seconds: Annotated[int, Query(ge=1, le=30)] = 30,
        tail: Annotated[int, Query(ge=1, le=1000)] = 100,
        follow: bool = False,
        authorization: str | None = Header(default=None),
    ):
        pairs = list(request.query_params.multi_items())
        if (
            any(k not in {"seconds", "tail", "follow"} for k, v in pairs)
            or len({k for k, v in pairs}) != len(pairs)
            or any(h.lower().startswith("impersonate-") for h in request.headers)
            or request.query_params.get("follow", "false") not in {"true", "false"}
        ):
            raise Problem("UnsupportedLogRequest", 400, "지원하지 않는 로그 query입니다.")
        if request.headers.get("accept", "*/*") not in {"*/*", "application/x-ndjson"}:
            raise Problem("NotAcceptable", 406, "NDJSON만 지원합니다.")
        if gateway is None or factory is None:
            raise Problem("LogUnavailable", 503, "로그 gateway 구성이 필요합니다.")
        credential = token(authorization)
        slots, calls = app.state.follow_slots, app.state.follow_calls
        slots.acquire(lease_id)
        try:

            def prepare():
                bound = factory(
                    manager, provider, gateway, credential, lease_id, attempt_id, pod_uid
                )
                bound.audit(
                    {"request_id": str(uuid4()), "follow": follow, "tail": tail, "seconds": seconds}
                )
                return bound

            bound = await calls.call(lambda: run(prepare), SNAPSHOT_TIMEOUT)
            return PodLogResponse(
                bound, calls, seconds, follow, tail, lambda: slots.release(lease_id)
            )
        except BaseException as error:
            slots.release(lease_id)
            if isinstance(error, TimeoutError):
                raise Problem(
                    "LogPreparationTimeout", 503, "로그 준비 시간이 초과됐습니다."
                ) from None
            raise
