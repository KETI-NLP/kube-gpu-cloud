"""Installed Finish uncertainty is NOT confirmed native denial or a retry grant.

Actual local Go/Python/kernel transport; creator, policy, OS/GPU are fixtures.
This does not reproduce or resolve the historical full-cohort Finish failure.
"""

import select
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
import test_runtime_cri_launch_owner as original
import test_runtime_provision as provision_f
from gpu_platform_agent import runtime_cri_control as control

target = original.target
elf = original.elf
native_setup = original.native_setup
native_os = original.native_os
head = original.head
handler_setup = original.handler_setup
gpu_setup = original.gpu_setup
image_native = original.image_native
inputs = original.inputs
incoming = original.incoming
genesis = original.genesis
oracle = original.oracle
original_go_manager = original.original_go_manager


@pytest.mark.parametrize("fault", ["lost", "wrong-request-digest"])
def test_installed_finish_uncertainty_preserves_original_factory_without_retry(
    genesis, monkeypatch, fault
):
    reply, attempts = control.PreCreateControl._reply, []

    def failed_finish(channel, query, value):
        if value == "finished":
            attempts.append(query.copy())
            if fault == "lost":
                raise OSError("TEST Finish ACK lost")
            # Send a syntactically valid ACK for a DIFFERENT request. No new
            # query/target/owner is enrolled; the original Go client must reject.
            query = query | {"container_id": "b" * 64}
        return reply(channel, query, value)

    monkeypatch.setattr(control.PreCreateControl, "_reply", staticmethod(failed_finish))
    with tempfile.TemporaryDirectory(prefix="gp-finish-", dir="/tmp") as directory:
        root = original.namespace(Path(directory))
        with original.owner_setup(genesis) as (owner, server, receipt, _):
            owner.publish("k8s.io", root=str(root))
            record = root / "k8s.io" / (server.target.container_id + ".json")
            raw, inode = record.read_bytes(), record.stat().st_ino
            stop = threading.Event()
            with ThreadPoolExecutor(max_workers=1) as pool:
                service = pool.submit(owner.run, stop)
                try:
                    original.l.c.command(
                        genesis[4],
                        operation="installed-control",
                        root=str(root),
                        namespace="k8s.io",
                    )
                    original.l.c.state(genesis[4], "prepared")
                    assert owner.active == 1
                    stop.set()  # Original accepted call drains, never cancels Create.
                    assert not service.done()
                    original.l.c.dispatch(genesis, receipt)
                    until = time.monotonic() + 60  # TEST observation, not a native deadline.
                    while server.owner.completed < 1:
                        assert time.monotonic() < until
                        select.select([], [], [], 0.005)
                    first = server.first
                    assert first.node is not None and server.owner.rejected == 1
                    journal = first.node.handler.authority.journal
                    history = journal.bundle()
                    assert provision_f.fixtures.calls(genesis[-1][-1]) == []

                    original.l.c.command(genesis[4], operation="finish")
                    # NEVER accept generic "error" as "finished-denied". This
                    # explicit negative case requires the unconfirmed outcome.
                    outcome = original.l.c.state(genesis[4], "error")
                    service.result(timeout=15)
                    assert outcome == {"state": "error", "calls": 2}
                    assert owner.completed == 1 and owner.active == 0
                    assert owner.rejected == (1 if fault == "lost" else 0)
                    assert len(attempts) == 1
                    assert attempts[0]["operation"] == "finish" and attempts[0]["sequence"] == 2
                    assert server.used and server.first is first
                    assert journal.bundle() == history
                    assert provision_f.fixtures.calls(genesis[-1][-1]) == []
                    assert record.read_bytes() == raw and record.stat().st_ino == inode

                    failure = server.diagnostic()["failure"]
                    if fault == "lost":
                        assert failure["stage"] == "finish-ack" and failure["finish_received"]
                        assert failure["operation"] == "finish" and failure["sequence"] == 2
                    else:
                        # Sending the ACK is not proof the original client
                        # accepted it. Missing server failure is not success.
                        assert failure is None and first.origin.closed
                    assert original.l.c.command(
                        genesis[4],
                        operation="installed-control",
                        root=str(root),
                        namespace="k8s.io",
                    ) == {"error": True}
                    assert original.l.c.command(genesis[4], operation="status") == outcome
                    assert journal.bundle() == history and len(attempts) == 1
                    assert provision_f.fixtures.calls(genesis[-1][-1]) == []
                finally:
                    stop.set()
                    service.result(timeout=15)
