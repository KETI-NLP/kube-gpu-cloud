import asyncio
import json
from types import SimpleNamespace

import pytest
from gpu_platform.domain.models import Problem
from gpu_platform.transport import pod_logs as module
from gpu_platform.transport.guarded_stream import BoundedCalls


@pytest.mark.parametrize(
    "fault",
    [
        "none",
        "split-utf8",
        "invalid-utf8",
        "revoke",
        "disconnect",
        "slow-send",
        "byte-limit",
        "idle",
        "pending-utf8",
    ],
)
def test_log_stream_quarantine_bounds_and_completion(monkeypatch, fault):
    monkeypatch.setattr(module, "CHECK_INTERVAL", 0.01)
    monkeypatch.setattr(module, "CHECK_TIMEOUT", 0.1)
    monkeypatch.setattr(module, "SEND_TIMEOUT", 0.05)
    if fault == "byte-limit":
        monkeypatch.setattr(module, "MAX_TOTAL", 1200)

    async def scenario():
        state = SimpleNamespace(revoked=False, released=0, closed=False, sent=[])
        calls = BoundedCalls()
        disconnect = asyncio.Queue()

        def check():
            if state.revoked:
                raise Problem("Forbidden", 403, "private error")

        async def chunks(follow, tail):
            try:
                if fault == "split-utf8":
                    for part in ["한".encode()[:1], "한".encode()[1:]]:
                        yield part
                elif fault == "invalid-utf8":
                    yield b"\xff"
                else:
                    for _ in range(3):
                        if fault == "revoke":
                            state.revoked = True
                        yield b"\xe3" if fault == "pending-utf8" else b"hello\x1b[31m\n"
                        if fault in {"idle", "pending-utf8"}:
                            await asyncio.sleep(1)
                        await asyncio.sleep(0.01)
            finally:
                state.closed = True

        async def send(message):
            if message.get("body"):
                if fault == "slow-send":
                    await asyncio.sleep(1)
                assert b"\x1b" not in message["body"]
                state.sent.append(json.loads(message["body"]))
                if fault == "disconnect":
                    disconnect.put_nowait({"type": "http.disconnect"})

        def release():
            state.released += 1

        bound = SimpleNamespace(
            check=check, chunks=chunks, pod_uid="pinned", baseline={"container": "cpu"}
        )
        try:
            response = module.PodLogResponse(bound, calls, 0.1, True, 100, release)
            await asyncio.wait_for(response({"type": "http"}, disconnect.get, send), 1)
            assert state.released == 1 and state.closed
            if fault in {"none", "split-utf8", "idle", "pending-utf8"}:
                assert state.sent[-1]["type"] == "end"
                assert state.sent[-1]["reason"] == (
                    "DurationReached" if fault in {"idle", "pending-utf8"} else "SourceClosed"
                )
            else:
                assert all(v["type"] != "end" for v in state.sent)
            if fault in {"revoke", "invalid-utf8", "slow-send"}:
                assert not state.sent
            if fault == "split-utf8":
                assert state.sent[0]["text"] == "한"
        finally:
            calls.close()

    asyncio.run(scenario())
