"""Local held-kernel IPC and TEST member/current, not actual GPU authority."""

import json
import socket
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
import test_runtime_daemon_supply as f
from gpu_platform_agent.runtime_cri_transport import send
from runtime_member_fixture import member_fixture

target = f.target
elf = f.elf
native_setup = f.native_setup
native_os = f.native_os
head = f.head
handler_setup = f.handler_setup
gpu_setup = f.gpu_setup
image_native = f.image_native
inputs = f.inputs
incoming = f.incoming
genesis = f.genesis
planned = f.planned
oracle = f.oracle
original_go_manager = f.original_go_manager


def query(member, operation, sequence):
    value = {
        "profile": f.module.PROFILE,
        "sequence": sequence,
        "operation": operation,
        "namespace": member.namespace,
        "container_id": member.target.container_id,
    }
    if operation == "begin":
        value["original_container"] = member_fixture(member.target)[1]
    if operation == "finish":
        value["failed"] = True
    return value


@pytest.mark.parametrize("operation", ["current", "finish"])
def test_idle_receive_unbounded_but_each_ack_keeps_original_reply_bound(
    planned, monkeypatch, operation
):
    recorded = []
    original = f.module.send

    def observe(channel, value, limit):
        recorded.append((value["state"], channel.gettimeout()))
        return original(channel, value, limit)

    monkeypatch.setattr(f.module, "send", observe)
    with f.supply_setup(planned, self_peer=True) as (member, owner, listener, _, _, _, _):
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as client:
            client.settimeout(10)
            client.connect(owner.path)
            channel, _ = listener.accept()
            with channel, ThreadPoolExecutor(max_workers=1) as pool:
                work = pool.submit(owner.handle, channel)
                try:
                    send(client, query(member, "begin", 0), f.module.LIMIT)
                    assert json.loads(client.recv(f.module.LIMIT))["state"] == "begin"
                    # Real local silence exceeds the initial/reply bound, but
                    # neither closes the accepted metadata lifetime nor grants
                    # execution. Observe the original exact socket, no mock IO.
                    until = time.monotonic() + 10
                    while channel.gettimeout() is not None:
                        assert not work.done() and time.monotonic() < until
                        threading.Event().wait(0.005)
                    threading.Event().wait(5.2)
                    assert not work.done()
                    send(client, query(member, operation, 1), f.module.LIMIT)
                    assert json.loads(client.recv(f.module.LIMIT))["state"] == operation
                    if operation == "current":
                        send(client, query(member, "finish", 2), f.module.LIMIT)
                        assert json.loads(client.recv(f.module.LIMIT))["state"] == "finish"
                    work.result(timeout=10)
                finally:
                    client.close()  # Own original TEST connection only.
                    if not work.done():
                        with pytest.raises(f.module.DaemonSupplyError):
                            work.result(timeout=10)
            assert recorded == [
                (state, 5.0)
                for state in (
                    ["begin", "current", "finish"]
                    if operation == "current"
                    else ["begin", "finish"]
                )
            ]
            assert member.begun and member.finished and not member.attempted
            assert member.owner is member.control is member.plan is None
            f.first_f.unclaimed(planned[0])


def test_finish_backpressure_times_out_without_replay_release_or_history_loss(planned, monkeypatch):
    blocked = threading.Event()
    original = f.module.send
    state = {}

    def backpressure(channel, value, limit):
        if value["state"] == "finish":
            state["timeout"] = channel.gettimeout()
            # Fill this own TEST socket's kernel send queue; no fake positive
            # provider, native execution, signal, peer replacement or accounting.
            channel.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 4096)
            channel.setblocking(False)
            try:
                while True:
                    channel.send(b"TEST unread metadata backlog")
            except BlockingIOError:
                pass
            channel.settimeout(state["timeout"])
            blocked.set()
            state["started"] = time.monotonic()
        return original(channel, value, limit)

    monkeypatch.setattr(f.module, "send", backpressure)
    with f.supply_setup(planned, self_peer=True) as (member, owner, listener, records, _, _, _):
        owner.publish(root=str(records))
        record = Path(records) / "k8s.io" / (member.target.container_id + ".json")
        history = record.read_bytes(), record.stat().st_ino
        with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as client:
            client.settimeout(10)
            client.connect(owner.path)
            channel, _ = listener.accept()
            with channel, ThreadPoolExecutor(max_workers=1) as pool:
                work = pool.submit(owner.handle, channel)
                try:
                    send(client, query(member, "begin", 0), f.module.LIMIT)
                    assert json.loads(client.recv(f.module.LIMIT))["state"] == "begin"
                    send(client, query(member, "finish", 1), f.module.LIMIT)
                    assert blocked.wait(10)
                    # Baseline None fails promptly, then finally closes only
                    # this TEST peer so an unbounded executor cannot deadlock.
                    assert state["timeout"] == 5.0
                    assert member.finished and not member.attempted
                    with pytest.raises(f.module.DaemonSupplyError):
                        work.result(timeout=10)
                    assert 4.5 <= time.monotonic() - state["started"] < 10
                finally:
                    client.close()
                    if not work.done():
                        with pytest.raises(f.module.DaemonSupplyError):
                            work.result(timeout=10)
        assert (record.read_bytes(), record.stat().st_ino) == history
        assert member.begun and member.finished and member.owner is None
        diagnostic, failure = owner.diagnostic(), owner.failure
        assert type(failure) is f.module.SourceFailure
        assert failure.stage == "source-ack" and failure.operation == "finish"
        assert failure.sequence == 1 and failure.finish_received
        assert 4.5 <= failure.stage_elapsed_seconds <= failure.elapsed_seconds
        assert not any(
            diagnostic[name]
            for name in (
                "native_execution_granted",
                "physical_release_verified",
                "settlement_authorized",
            )
        )
        f.first_f.unclaimed(planned[0])
        # Restart the SAME original listener/member, never reset Begin/Finish.
        owner.close()
        assert owner.diagnostic() == diagnostic and owner.failure is failure
        restarted = f.module.OriginalDaemonOwner(
            member,
            listener,
            owner.path,
            owner.parent_pin,
            owner.socket_pin,
            daemon_handle=owner.daemon_handle,
        )
        try:
            restarted.publish(root=str(records))
            with f.serving(restarted):
                # SAME authenticated original peer, not a foreign Go process
                # rejected before the consumed member can be checked.
                with socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as client:
                    client.settimeout(10)
                    client.connect(restarted.path)
                    send(client, query(member, "begin", 0), f.module.LIMIT)
                    assert client.recv(f.module.LIMIT) == b""
            assert restarted.completed == restarted.rejected == 1
            assert (record.read_bytes(), record.stat().st_ino) == history
            f.first_f.unclaimed(planned[0])
        finally:
            restarted.close()
