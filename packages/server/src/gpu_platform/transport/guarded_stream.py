"""Bounded snapshot following; cancellation never waits for synchronous dependencies."""

import asyncio
import json
import threading
from concurrent.futures import ThreadPoolExecutor

from starlette.responses import Response

from gpu_platform.domain.models import Problem

MAX_FRAME = 65536
MAX_TOTAL = 524288
CHECK_INTERVAL = 0.5
CHECK_TIMEOUT = 0.75
SNAPSHOT_TIMEOUT = 2.5
SEND_TIMEOUT = 0.25
POLL_INTERVAL = 1.0


class BoundedCalls:
    """No queued work. Timed-out reads retain their slot until they actually finish."""

    def __init__(self, capacity=4):
        self.slots = threading.BoundedSemaphore(capacity)
        self.executor = ThreadPoolExecutor(max_workers=capacity, thread_name_prefix="follow-read")

    async def call(self, callback, timeout):
        if not self.slots.acquire(blocking=False):
            raise Problem("StreamDependenciesBusy", 503, "조회 실행 용량이 부족합니다.")
        try:
            future = self.executor.submit(callback)
        except BaseException:
            self.slots.release()
            raise
        future.add_done_callback(lambda _: self.slots.release())
        wrapped = asyncio.wrap_future(future)
        # A late dependency result/exception is discarded, not sent after timeout.
        wrapped.add_done_callback(lambda f: f.exception() if not f.cancelled() else None)
        return await asyncio.wait_for(asyncio.shield(wrapped), timeout)

    def close(self):
        self.executor.shutdown(wait=False, cancel_futures=True)


class StreamSlots:
    def __init__(self):
        self.active = {}
        self.lock = threading.Lock()

    def acquire(self, lease_id):
        with self.lock:
            if sum(self.active.values()) >= 8 or self.active.get(lease_id, 0) >= 2:
                raise Problem("StreamLimitExceeded", 429, "연속 조회 연결 한도를 초과했습니다.")
            self.active[lease_id] = self.active.get(lease_id, 0) + 1

    def release(self, lease_id):
        with self.lock:
            count = self.active[lease_id] - 1
            if count:
                self.active[lease_id] = count
            else:
                del self.active[lease_id]


def frame(value):
    raw = (json.dumps(value, separators=(",", ":"), ensure_ascii=False) + "\n").encode()
    if len(raw) > MAX_FRAME:
        raise Problem("StreamFrameTooLarge", 413, "연속 조회 프레임 한도를 초과했습니다.")
    return raw


class GuardedSnapshotResponse(Response):
    media_type = "application/x-ndjson"

    def __init__(self, follow, calls, first, seconds, release):
        super().__init__(headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})
        self.raw_headers = [(k, v) for k, v in self.raw_headers if k != b"content-length"]
        self.follow, self.calls, self.first = follow, calls, first
        self.seconds, self.release = seconds, release
        self.sequence, self.total = 0, 0

    async def __call__(self, scope, receive, send):
        tasks = []

        async def emit(value):
            raw = frame(value)
            if self.total + len(raw) > MAX_TOTAL:
                raise Problem("StreamBudgetExceeded", 413, "연속 조회 byte 한도를 초과했습니다.")
            await self.calls.call(self.follow.check, CHECK_TIMEOUT)
            await asyncio.wait_for(
                send({"type": "http.response.body", "body": raw, "more_body": True}),
                SEND_TIMEOUT,
            )
            self.total += len(raw)
            self.sequence += 1

        async def produce():
            snapshot = self.first
            self.first = None
            while True:
                await emit(
                    {
                        "version": 1,
                        "type": "snapshot",
                        "sequence": self.sequence,
                        "resource": self.follow.resource,
                        **snapshot,
                    }
                )
                snapshot = None
                await asyncio.sleep(POLL_INTERVAL)
                snapshot = await self.calls.call(self.follow.snapshot, SNAPSHOT_TIMEOUT)

        async def monitor():
            while True:
                await asyncio.sleep(CHECK_INTERVAL)
                await self.calls.call(self.follow.check, CHECK_TIMEOUT)

        async def disconnected():
            while (await receive())["type"] != "http.disconnect":
                pass

        try:
            await asyncio.wait_for(
                send({"type": "http.response.start", "status": 200, "headers": self.raw_headers}),
                SEND_TIMEOUT,
            )
            producer = asyncio.create_task(produce())
            guard = asyncio.create_task(monitor())
            disconnect = asyncio.create_task(disconnected())
            deadline = asyncio.create_task(asyncio.sleep(self.seconds))
            tasks = [producer, guard, disconnect, deadline]
            done, _ = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            normal = done == {deadline}
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            if normal:
                await emit(
                    {
                        "version": 1,
                        "type": "end",
                        "sequence": self.sequence,
                        "resource": self.follow.resource,
                        "reason": "DurationReached",
                    }
                )
            await asyncio.wait_for(
                send({"type": "http.response.body", "body": b"", "more_body": False}),
                SEND_TIMEOUT,
            )
        except Exception:
            # Post-header failure closes without a success marker or private error payload.
            pass
        finally:
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
            self.first = None
            self.release()
