"""One upstream reader, no event queue; each publication rechecks current authority."""

import asyncio
from contextlib import aclosing

from starlette.responses import JSONResponse, Response

from gpu_platform.domain.models import Problem
from gpu_platform.transport.guarded_stream import (
    CHECK_INTERVAL,
    CHECK_TIMEOUT,
    MAX_TOTAL,
    SEND_TIMEOUT,
    frame,
)


class NativeWatchResponse(Response):
    media_type = "application/json"

    def __init__(self, bound, version, seconds, bookmarks, cursors, calls, release):
        super().__init__(headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})
        self.raw_headers = [(k, v) for k, v in self.raw_headers if k != b"content-length"]
        self.bound, self.version, self.seconds = bound, version, seconds
        self.bookmarks, self.cursors, self.calls, self.release = bookmarks, cursors, calls, release

    async def __call__(self, scope, receive, send):
        tasks = []
        total = 0
        started = False

        async def emit(value):
            nonlocal total
            raw = frame(value)
            if total + len(raw) > MAX_TOTAL:
                raise Problem("StreamBudgetExceeded", 413, "watch byte 한도를 초과했습니다.")
            await self.calls.call(self.bound.check_scope, CHECK_TIMEOUT)
            await asyncio.wait_for(
                send({"type": "http.response.body", "body": raw, "more_body": True}), SEND_TIMEOUT
            )
            total += len(raw)

        async def produce():
            try:
                async with aclosing(self.bound.events(self.version, self.seconds)) as stream:
                    async for upstream in stream:
                        event = self.bound.project_event(upstream)
                        if event is None or (event["type"] == "BOOKMARK" and not self.bookmarks):
                            continue
                        meta = event["object"]["metadata"]
                        meta["resourceVersion"] = self.cursors.issue(
                            self.bound.binding, meta["resourceVersion"]
                        )
                        await emit(event)
            except Problem as error:
                # Never copy upstream error text. A revoked/changed scope cannot publish this either.
                await emit(
                    {
                        "type": "ERROR",
                        "object": {
                            "apiVersion": "v1",
                            "kind": "Status",
                            "status": "Failure",
                            "reason": "Expired" if error.status == 410 else "ServiceUnavailable",
                            "code": 410 if error.status == 410 else 503,
                            "message": "Fresh list required."
                            if error.status == 410
                            else "Watch interrupted.",
                            "metadata": {},
                        },
                    }
                )

        async def monitor():
            while True:
                await asyncio.sleep(CHECK_INTERVAL)
                await self.calls.call(self.bound.check_scope, CHECK_TIMEOUT)

        async def disconnected():
            while (await receive())["type"] != "http.disconnect":
                pass

        try:
            await self.calls.call(self.bound.check_scope, CHECK_TIMEOUT)
            started = True
            await asyncio.wait_for(
                send({"type": "http.response.start", "status": 200, "headers": self.raw_headers}),
                SEND_TIMEOUT,
            )
            tasks = [
                asyncio.create_task(produce()),
                asyncio.create_task(monitor()),
                asyncio.create_task(disconnected()),
                asyncio.create_task(asyncio.sleep(self.seconds)),
            ]
            await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            await asyncio.wait_for(
                send({"type": "http.response.body", "body": b"", "more_body": False}), SEND_TIMEOUT
            )
        except Exception:
            if not started:
                await asyncio.wait_for(
                    JSONResponse(
                        {
                            "apiVersion": "v1",
                            "kind": "Status",
                            "status": "Failure",
                            "reason": "ServiceUnavailable",
                            "code": 503,
                            "message": "Watch unavailable.",
                            "metadata": {},
                        },
                        status_code=503,
                    )(scope, receive, send),
                    SEND_TIMEOUT,
                )
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            self.release()
