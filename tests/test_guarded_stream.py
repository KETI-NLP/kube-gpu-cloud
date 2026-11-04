import asyncio
import json
import threading
from types import SimpleNamespace

import pytest
from gpu_platform.domain.models import Problem
from gpu_platform.transport import guarded_stream as gs
from gpu_platform.transport.private_headers import PrivateHeaders


@pytest.fixture
def fast(monkeypatch):
    for name, value in {
        "POLL_INTERVAL": 0.01,
        "CHECK_INTERVAL": 0.01,
        "CHECK_TIMEOUT": 0.25,
        "SNAPSHOT_TIMEOUT": 0.5,
        "SEND_TIMEOUT": 0.1,
    }.items():
        monkeypatch.setattr(gs, name, value)


def exercise(fault=None):
    async def scenario():
        calls = gs.BoundedCalls()
        state = SimpleNamespace(revoked=False, released=0, snapshots=0, sent=[], closed=False)
        gate = threading.Event()
        disconnect = asyncio.Queue()

        def check():
            if state.revoked:
                raise Problem("Forbidden", 403, "private-credential-must-never-escape")

        def snapshot():
            state.snapshots += 1
            if fault == "blocked-read":
                state.revoked = True
                gate.wait(1)
            return {"items": [], "live_observation": True}

        follow = SimpleNamespace(check=check, snapshot=snapshot, resource="pods")

        def release():
            state.released += 1

        async def send(message):
            if message["type"] == "http.response.body" and message.get("body"):
                if fault == "slow-send":
                    await asyncio.sleep(1)
                value = json.loads(message["body"])
                state.sent.append(value)
                if fault in {"revoke", "disconnect"}:
                    if fault == "revoke":
                        state.revoked = True
                    else:
                        disconnect.put_nowait({"type": "http.disconnect"})
            if message.get("more_body") is False:
                state.closed = True

        response = gs.GuardedSnapshotResponse(
            follow,
            calls,
            {"items": [], "live_observation": True},
            0.3,
            release,
        )
        try:
            await asyncio.wait_for(response({}, disconnect.get, send), 2)
            assert state.released == 1
            assert "private-credential" not in json.dumps(state.sent)
            if fault:
                assert not any(v["type"] == "end" for v in state.sent)
                assert len(state.sent) <= 1
            else:
                assert state.sent[-1]["type"] == "end"
                assert [v["sequence"] for v in state.sent] == list(range(len(state.sent)))
            return state
        finally:
            gate.set()
            calls.close()

    return asyncio.run(scenario())


@pytest.mark.parametrize("fault", [None, "revoke", "disconnect", "slow-send", "blocked-read"])
def test_bounded_follow_purges_pending_data_and_releases_slot(fast, fault):
    exercise(fault)


def test_timed_out_work_retains_capacity_until_actual_completion():
    async def scenario():
        calls = gs.BoundedCalls(1)
        gate = threading.Event()
        try:
            with pytest.raises(TimeoutError):
                await calls.call(lambda: gate.wait(1), 0.01)
            with pytest.raises(Problem, match="StreamDependenciesBusy"):
                await calls.call(lambda: "must not queue", 0.01)
            gate.set()
            for _ in range(100):
                await asyncio.sleep(0.005)
                try:
                    assert await calls.call(lambda: "recovered", 1) == "recovered"
                    break
                except Problem:
                    pass
            else:
                pytest.fail("slot did not recover")
        finally:
            gate.set()
            calls.close()

    asyncio.run(scenario())


def test_limits_are_per_lease_and_process_and_recover():
    slots = gs.StreamSlots()
    for owner in range(4):
        slots.acquire(owner)
        slots.acquire(owner)
    with pytest.raises(Problem, match="StreamLimitExceeded"):
        slots.acquire(4)
    slots.release(3)
    with pytest.raises(Problem, match="StreamLimitExceeded"):
        slots.acquire(0)
    slots.acquire(4)
    for owner in [0, 0, 1, 1, 2, 2, 3, 4]:
        slots.release(owner)
    assert slots.active == {}


def test_frame_and_total_budget(fast, monkeypatch):
    with pytest.raises(Problem, match="StreamFrameTooLarge"):
        gs.frame({"data": "a" * 65536})
    monkeypatch.setattr(gs, "MAX_TOTAL", 100)
    state = exercise("byte-budget")
    assert len(state.sent) <= 1


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/cluster-reader/a",
        "/internal/v1/runtime-program:read",
        "/api/v1/user-serving-deployments/a/incident",
        "/api/v1/user-serving-deployments/a/incident/maintenance",
        "/api/v1/user-serving-deployments/a/incident/driver-probe",
        "/api/v1/user-serving-deployments/a/invoke",
    ],
)
def test_private_header_middleware_does_not_prefetch_or_buffer(path):
    async def scenario():
        entered = asyncio.Event()
        released = asyncio.Event()
        bodies = []

        async def app(scope, receive, send):
            await send(
                {
                    "type": "http.response.start",
                    "status": 403,
                    "headers": [(b"cache-control", b"public")],
                }
            )
            await send({"type": "http.response.body", "body": b"one"})
            bodies.append("returned")

        async def send(message):
            if message["type"] == "http.response.start":
                assert dict(message["headers"])[b"cache-control"] == b"no-store"
                assert dict(message["headers"])[b"pragma"] == b"no-cache"
            else:
                entered.set()
                await released.wait()

        task = asyncio.create_task(PrivateHeaders(app)({"type": "http", "path": path}, None, send))
        await entered.wait()
        assert bodies == []
        released.set()
        await task
        assert bodies == ["returned"]

    asyncio.run(scenario())
