"""Actual local shim/child/leases; provider/OS/GPU remain explicit fixtures."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from threading import RLock

import pytest
import test_runtime_cri_first_create as f
import test_runtime_cri_genesis as g
import test_runtime_cri_origin as origin_f
from gpu_platform_agent import runtime_cri_precreate as pre
from gpu_platform_agent.runtime_cri import CRIInvocation

target = g.target
elf = g.elf
native_setup = g.native_setup
native_os = g.native_os
head = g.head
handler_setup = g.handler_setup
gpu_setup = g.gpu_setup
image_native = g.image_native
inputs = g.inputs
incoming = g.incoming
genesis = g.genesis
original_manager_children = f.original_manager_children


@pytest.fixture(autouse=True)
def concurrent_connect(original_manager_children, monkeypatch):
    # genesis already retains a fixture scope. Let the actual local service
    # accept this manager's separate pre-Create connection concurrently.
    script = origin_f.SERVER.replace(
        "  c,_=listener.accept()",
        "  c,_=listener.accept()\n  threading.Thread(target=serve,daemon=True).start()",
    )
    assert script != origin_f.SERVER
    monkeypatch.setattr(origin_f, "SERVER", script)


@contextmanager
def prepared(genesis, prefix, **changes):
    target, handoff, factory, origin, *_ = genesis
    with pre.precreate_scope(
        origin.endpoint,
        origin.identity.executable_sha256,
        prefix,
        target=target,
        handoff=handoff,
        factory=factory,
        **changes,
    ) as first:
        yield first


def test_precreate_does_not_hold_original_thread_owned_lease_during_native(genesis):
    lock = RLock()
    entries = []

    @contextmanager
    def original_lease(target):
        acquired = lock.acquire(timeout=5)
        assert acquired, "pre-Create must not lock out the same original BinaryName worker"
        entries.append(target)
        try:
            yield
        finally:
            lock.release()

    genesis[1]["creation_lease"] = genesis[2]["creation_lease"] = original_lease
    with f.child(genesis) as (pid, prefix):
        first = None
        try:
            with prepared(genesis, prefix) as first:
                assert not first.started and first.node is None

                def original_worker():
                    with f.scope(first, pid, CRIInvocation.parse(f.argv(genesis))) as (h, current):
                        current()
                        return h

                with ThreadPoolExecutor(max_workers=1) as pool:
                    handler = pool.submit(original_worker).result(timeout=10)
                assert handler is first.node.handler
                assert not first.origin.closed
            assert first.origin.closed and not first.closed
            # Later original calls need no RPC or expired initial origin scope.
            with f.scope(first, pid, CRIInvocation.parse(f.argv(genesis))) as (same, current):
                assert same is handler
                current()
            assert len(entries) >= 6
            # Existing factory hardens spec_sha256 on the SAME immutable
            # allocation identity; target object identity is not the lease key.
            assert all(
                (t.container_id, t.boot_id, t.allocation_sha256)
                == (genesis[0].container_id, genesis[0].boot_id, genesis[0].allocation_sha256)
                for t in entries
            )
        finally:
            if first is not None:
                f.finish(first)


@pytest.mark.parametrize("failure", ["before", "after", "closed", "origin"])
def test_failed_native_handoff_preserves_original_claim_and_history(genesis, failure):
    with f.child(genesis) as (pid, prefix):
        first = None
        before = None
        try:
            with pytest.raises(pre.CRIPreCreateError):
                with prepared(genesis, prefix) as first:
                    if failure == "before":
                        raise OSError("private native failure")
                    with f.scope(first, pid, CRIInvocation.parse(f.argv(genesis))):
                        pass
                    before = first.node.handler.authority.journal.state()
                    if failure == "after":
                        raise OSError("private post-create response loss")
                    if failure == "closed":
                        first.close()
                    if failure == "origin":
                        first.origin.close()
            assert first.closed and first.origin.closed
            if failure == "before":
                f.unclaimed(genesis)
            else:
                assert first.node.handler.authority.journal.state() == before
                assert first.receipt
        finally:
            if first is not None:
                f.finish(first)


def test_native_success_without_first_factory_is_not_adopted(genesis):
    with f.child(genesis) as (_, prefix):
        with pytest.raises(pre.CRIPreCreateError):
            with prepared(genesis, prefix) as first:
                f.unclaimed(genesis)
        assert first.closed and first.origin.closed
        f.unclaimed(genesis)


def test_wrong_endpoint_does_not_query_or_claim(genesis):
    with pytest.raises(pre.CRIPreCreateError, match="^RuntimeCRIPreCreateRejected$"):
        with pre.precreate_scope(
            object(),
            "a" * 64,
            ("/untrusted",),
            target=genesis[0],
            handoff=genesis[1],
            factory=genesis[2],
        ):
            pytest.fail("must not enter")
    f.unclaimed(genesis)
