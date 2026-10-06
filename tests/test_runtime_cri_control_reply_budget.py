"""Real TEST kernel ACK queues only; no native/source/allocation authority."""

import json
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from gpu_platform_agent import runtime_cri_control as module
from gpu_platform_evidence import digest


def query(state):
    operation, sequence = {
        "prepared": ("prepare", 0),
        "checked": ("check", 1),
        "finished": ("finish", 2),
    }[state]
    return {
        "profile": module.PROFILE,
        "sequence": sequence,
        "operation": operation,
        "container_id": "a" * 64,
        "bundle": "/tmp/TEST-original-control-bundle",
    }


@pytest.mark.parametrize("previous", [None, 5.0, 0.25, 0.0])
@pytest.mark.parametrize("state", ["prepared", "checked", "finished"])
def test_each_control_ack_has_bound_and_restores_same_receive_budget(monkeypatch, previous, state):
    original = module.send
    observed = []

    def observe(channel, value, limit):
        observed.append(channel.gettimeout())
        return original(channel, value, limit)

    monkeypatch.setattr(module, "send", observe)
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    with left, right:
        left.settimeout(previous)
        right.settimeout(5)
        value = query(state)
        module.PreCreateControl._reply(left, value, state)
        assert observed == [5.0 if previous is None else min(previous, 5.0)]
        assert left.gettimeout() == previous
        assert json.loads(right.recv(module.LIMIT)) == {
            "profile": module.PROFILE,
            "sequence": value["sequence"],
            "operation": value["operation"],
            "request_sha256": digest(value),
            "state": state,
        }


def test_unread_finish_ack_times_out_without_changing_accepted_idle_lifetime(monkeypatch):
    original = module.send
    entered = threading.Event()
    observed = []

    def observe(channel, value, limit):
        observed.append(channel.gettimeout())
        entered.set()
        return original(channel, value, limit)

    monkeypatch.setattr(module, "send", observe)
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
    with left, right:
        left.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 4096)
        left.setblocking(False)
        try:
            while True:
                left.send(b"TEST unread control metadata")
        except BlockingIOError:
            pass
        left.settimeout(None)
        with ThreadPoolExecutor(max_workers=1) as pool:
            began = time.monotonic()
            task = pool.submit(module.PreCreateControl._reply, left, query("finished"), "finished")
            try:
                assert entered.wait(10)
                assert observed == [5.0]
                with pytest.raises(TimeoutError):
                    task.result(timeout=10)
                assert 4.5 <= time.monotonic() - began < 10
                assert left.gettimeout() is None
            finally:
                right.close()  # Only this own TEST peer, no signal/effect/slot cancellation.
                if not task.done():
                    with pytest.raises(OSError):
                        task.result(timeout=10)
