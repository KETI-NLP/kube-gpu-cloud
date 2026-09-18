import asyncio
import json
from types import SimpleNamespace

import pytest
from gpu_platform.application.watch_cursors import WatchCursors
from gpu_platform.domain.models import Problem
from gpu_platform.transport import native_watch as nw
from gpu_platform.transport.guarded_stream import BoundedCalls


@pytest.mark.parametrize(
    "fault",
    [
        "normal",
        "idle-revoke",
        "disconnect",
        "slow-send",
        "slow-start",
        "preflight",
        "byte-limit",
        "frame-limit",
        "late-event",
    ],
)
def test_native_stream_cancellation_bounds_and_slot_release(monkeypatch, fault):
    monkeypatch.setattr(nw, "CHECK_INTERVAL", 0.01)
    monkeypatch.setattr(nw, "CHECK_TIMEOUT", 0.1)
    monkeypatch.setattr(nw, "SEND_TIMEOUT", 0.03)
    if fault == "byte-limit":
        monkeypatch.setattr(nw, "MAX_TOTAL", 100)

    async def scenario():
        state = SimpleNamespace(
            revoked=fault == "preflight", released=0, closed=False, bodies=[], starts=[]
        )
        calls, disconnect = BoundedCalls(), asyncio.Queue()

        def check():
            if state.revoked:
                raise Problem("Forbidden", 403, "private never publish")

        async def events(version, seconds):
            try:
                if fault in {"idle-revoke", "late-event"}:
                    state.revoked = True
                    if fault == "idle-revoke":
                        await asyncio.sleep(1)
                for _ in range(10):
                    yield {
                        "type": "MODIFIED",
                        "object": {
                            "metadata": {"resourceVersion": "100"},
                            "status": {"data": "x" * (65536 if fault == "frame-limit" else 1)},
                        },
                    }
                    await asyncio.sleep(0.01)
            finally:
                state.closed = True

        async def send(message):
            if message["type"] == "http.response.start":
                state.starts.append(message["status"])
                if fault == "slow-start":
                    await asyncio.sleep(1)
            elif message.get("body"):
                if fault == "slow-send":
                    await asyncio.sleep(1)
                state.bodies.append(json.loads(message["body"]))
                if fault == "disconnect":
                    disconnect.put_nowait({"type": "http.disconnect"})

        def release():
            state.released += 1

        bound = SimpleNamespace(
            check_scope=check, events=events, project_event=lambda x: x, binding="A"
        )
        try:
            response = nw.NativeWatchResponse(
                bound, "100", 0.2, True, WatchCursors(), calls, release
            )
            await asyncio.wait_for(response({"type": "http"}, disconnect.get, send), 1)
            assert state.released == 1
            assert "private" not in json.dumps(state.bodies)
            if fault == "normal":
                assert len(state.bodies) == 10
            elif fault == "preflight":
                assert state.starts == [503] and not state.closed
            elif fault == "slow-start":
                assert state.starts == [200] and not state.bodies and not state.closed
            elif fault == "disconnect":
                assert len(state.bodies) == 1 and state.closed
            elif fault == "frame-limit":
                assert all(b["type"] == "ERROR" for b in state.bodies)
            else:
                assert not state.bodies and state.closed
        finally:
            calls.close()

    asyncio.run(scenario())
