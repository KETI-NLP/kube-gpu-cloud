"""Real bounded metadata IPC loss; creator/current/native/GPU are fixtures.

This deliberately stalls ONLY fixture metadata after Finish is received. It
does not diagnose the historical intermittent failures or approve native work.
"""

import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
import test_runtime_daemon_supply as f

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


@pytest.mark.parametrize("revoked", [False, True])
def test_finish_ACK_timeout_drains_original_attempt_without_releasing_or_replaying(
    planned, monkeypatch, revoked
):
    genesis = planned[0]
    with f.supply_setup(planned) as (member, owner, listener, records, _, _, _):
        owner.publish(root=str(records))
        record = records / "k8s.io" / (member.target.container_id + ".json")
        before = record.read_bytes(), record.stat().st_ino
        stop, entered = threading.Event(), threading.Event()
        original = member.finish

        def finish(failed):
            entered.set()
            return original(failed)

        monkeypatch.setattr(member, "finish", finish)
        with ThreadPoolExecutor(max_workers=2) as pool:
            task = pool.submit(owner.run, stop)
            try:
                assert f.command(
                    genesis, "supply-begin", root=str(records), namespace="k8s.io"
                ) == {"rejected": False}
                with member.mutex:
                    if revoked:
                        planned[5][0] = replace(planned[5][0], permission_current=False)
                    response = pool.submit(f.command, genesis, "supply-finish", response_timeout=75)
                    # TEST observation only: original metadata now has a
                    # 60-second IO budget; native control remains five seconds.
                    assert entered.wait(10)
                    stop.set()
                    assert response.result(timeout=80) == {"rejected": True}
                    assert not task.done() and owner.active == 1 and not member.finished
                    assert member.owner is member.control is member.plan is None
                # Native cancellation is NOT used to drain. The already
                # accepted metadata handler completes after its lock is freed,
                # even though the peer no longer has an ACK/connection.
                task.result(timeout=10)
            finally:
                stop.set()
                if member.begun and not entered.is_set():
                    f.command(genesis, "supply-finish")
        assert member.finished and member.begun and not member.attempted
        assert owner.active == 0 and owner.completed == owner.rejected == 1
        assert member.owner is member.control is member.plan is None
        assert (record.read_bytes(), record.stat().st_ino) == before
        f.first_f.unclaimed(genesis)
        # LocalSource Finish has closed the SAME connection; no invented ACK
        # or second native attempt can be manufactured by repeating Finish.
        assert f.command(genesis, "supply-finish") == {"rejected": True}
        assert (record.read_bytes(), record.stat().st_ino) == before
        f.first_f.unclaimed(genesis)
        if not revoked:
            # SAME process/member/original listener worker restart, NOT whole
            # manager crash recovery. Immutable routing CAS is metadata only;
            # it cannot reset the consumed Begin/Finish state.
            owner.close()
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
                    assert f.command(
                        genesis, "supply-begin", root=str(records), namespace="k8s.io"
                    ) == {"rejected": True}
                assert restarted.completed == restarted.rejected == 1
                assert member.finished and member.begun and not member.attempted
                assert (record.read_bytes(), record.stat().st_ino) == before
                f.first_f.unclaimed(genesis)
            finally:
                restarted.close()
