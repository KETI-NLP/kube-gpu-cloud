"""Real local kernel identities/concurrency; member/central/native are TEST data.

No v5 node install, sole-creator/native/OS/GPU/settlement authority acceptance.
"""

import os
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import pytest
import test_runtime_cri as cri
import test_runtime_sandbox_service as service_f
from gpu_platform_agent.runtime_creator_lease import (
    CreatorLeaseError,
    OriginalDaemonCreator,
    OriginalSandboxCreationLease,
)
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_sandbox_member import (
    OriginalSandboxMemberPreparation,
    SandboxMemberTarget,
)

target = cri.target


def member_for(target):
    app = cri.class_target(target)
    return SandboxMemberTarget(
        app.binding,
        app.group_id,
        app.generation,
        app.rank,
        Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
        app.pod_uid,
        app.start_before,
    )


@contextmanager
def original(member):
    child = subprocess.Popen(
        [
            sys.executable,
            "-I",
            "-B",
            "-c",
            "import sys;print('ready',flush=True);sys.stdin.buffer.read()",
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    )
    try:
        assert child.stdout.readline() == b"ready\n"
        with (
            KernelProcessHandle(ShimIdentity.inspect_kernel(os.getpid())) as creator,
            KernelProcessHandle(ShimIdentity.inspect_kernel(child.pid)) as daemon,
        ):
            owner = OriginalDaemonCreator(creator, daemon, member.scope)
            try:
                yield owner, owner.member(member), child
            finally:
                owner.close()
                assert creator.fd is not None and daemon.fd is not None
    finally:
        child.stdin.close()
        child.wait(timeout=5)
        child.stdout.close()


@pytest.fixture
def installed(target):
    member = member_for(target)
    with original(member) as (owner, lease, child):
        yield owner, lease, child, member


def test_rpc_waits_for_cross_thread_callback_without_shared_RLock_deadlock(installed):
    owner, lease, _, member = installed
    entered, done = threading.Event(), threading.Event()
    with ThreadPoolExecutor(max_workers=1) as workers:
        with lease.rpc(member):

            def callback():
                with lease(member):
                    owner.current()
                    lease.current()
                    entered.set()
                done.set()

            future = workers.submit(callback)
            # TEST observation bound, never native timeout/cleanup/release.
            assert entered.wait(5) and done.wait(5)
            future.result()
            assert owner.active_member == member.sha256
    assert owner.active_member is owner.active_thread is None


def test_32_admission_RPCs_use_one_original_coordinator_serially(installed):
    owner, lease, _, member = installed
    counts = [0, 0, 0]
    callbacks = ThreadPoolExecutor(max_workers=1)
    try:

        def rpc(_):
            with lease.rpc(member):
                counts[0] += 1
                counts[1] = max(counts[1], counts[0])

                def callback():
                    with lease(member):
                        counts[2] += 1

                callbacks.submit(callback).result(timeout=5)
                counts[0] -= 1

        with ThreadPoolExecutor(max_workers=32) as workers:
            list(workers.map(rpc, range(32)))
    finally:
        callbacks.shutdown()
    assert counts == [0, 1, 32]
    owner.current()


def test_waiting_RPCs_never_replay_original_response_loss(installed):
    owner, lease, _, member = installed
    active, release = threading.Event(), threading.Event()
    effects = []

    def first():
        with pytest.raises(CreatorLeaseError):
            with lease.rpc(member):
                effects.append("original")
                active.set()
                assert release.wait(5)  # TEST coordination, not native timeout.
                raise ValueError("TEST lost response after original effect")

    def queued():
        with pytest.raises(CreatorLeaseError):
            with lease.rpc(member):
                effects.append("replayed")

    with ThreadPoolExecutor(max_workers=9) as workers:
        initial = workers.submit(first)
        assert active.wait(5)
        waiting = [workers.submit(queued) for _ in range(8)]
        release.set()
        initial.result(timeout=5)
        for future in waiting:
            future.result(timeout=5)
    assert effects == ["original"] and owner._lost
    assert owner.active_member is owner.active_thread is None


def test_other_member_shares_RPC_lock_but_not_reference_or_failed_preparation(installed):
    owner, lease, _, member = installed
    other = replace(member, pod_uid=str(uuid4()))
    second = owner.member(other)
    assert second.owner.operations is lease.owner.operations
    with pytest.raises(CreatorLeaseError):
        with lease(other):
            pass
    with second(other):
        second.current()
    with pytest.raises(CreatorLeaseError):
        with lease(member):
            raise ValueError("TEST revoked preparation")
    with pytest.raises(CreatorLeaseError):
        lease.current()
    with second(other):
        second.current()  # No active RPC uncertainty or node-wide failure.


@pytest.mark.parametrize("error", [ValueError("secret-not-exposed"), KeyboardInterrupt()])
def test_RPC_response_loss_or_interrupt_consumes_original_not_release_or_replay(installed, error):
    owner, lease, _, member = installed
    expected = CreatorLeaseError if isinstance(error, Exception) else KeyboardInterrupt
    with pytest.raises(expected) as caught:
        with lease.rpc(member):
            raise error
    assert "secret-not-exposed" not in str(caught.value)
    assert owner.active_thread is owner.active_member is None
    with pytest.raises(CreatorLeaseError):
        with lease.rpc(member):
            pytest.fail("replayed consumed RPC")
    owner.close()
    owner.close()  # No current/capability/central recheck for metadata close.
    assert owner.creator.inspect() == owner.creator_identity


def test_callback_failure_is_not_hidden_by_successful_RPC_return(installed):
    owner, lease, _, member = installed
    with ThreadPoolExecutor(max_workers=1) as workers:
        with pytest.raises(CreatorLeaseError):
            with lease.rpc(member):

                def failed():
                    with lease(member):
                        raise ValueError("TEST callback error")

                with pytest.raises(CreatorLeaseError):
                    workers.submit(failed).result(timeout=5)
                # Daemon could return an ambiguous reply; post-current rejects it.
    with pytest.raises(CreatorLeaseError):
        owner.current()


def test_same_thread_nested_RPC_rejected_not_waited(installed):
    _, lease, _, member = installed
    with lease.rpc(member):
        with pytest.raises(CreatorLeaseError):
            with lease.rpc(member):
                pytest.fail("nested RPC")
        with lease(member):
            lease.current()  # Metadata reentry remains allowed.


def test_close_from_callback_does_not_wait_for_its_waiting_RPC(installed):
    owner, lease, _, member = installed
    with ThreadPoolExecutor(max_workers=1) as workers:
        with pytest.raises(CreatorLeaseError):
            with lease.rpc(member):

                def stop():
                    with lease(member):
                        owner.close()

                with pytest.raises(CreatorLeaseError):
                    workers.submit(stop).result(timeout=5)
    assert owner.creator.fd is not None and owner.daemon_handle.fd is not None


@pytest.mark.parametrize(
    "change", ["scope", "target", "creator", "daemon", "metadata-lock", "rpc-lock"]
)
def test_installed_policy_or_target_drift_never_admits_RPC(installed, change):
    owner, lease, _, member = installed
    if change == "scope":
        owner.scope = replace(owner.scope, node_uid=str(uuid4()))
    elif change == "target":
        lease.target = replace(member, pod_uid=str(uuid4()))
    elif change == "creator":
        owner.creator = owner.daemon_handle
    elif change == "daemon":
        owner.daemon_handle = owner.creator
    elif change == "metadata-lock":
        owner.metadata = threading.RLock()
    else:
        owner.operations = threading.Lock()
    with pytest.raises(CreatorLeaseError):
        with lease.rpc(member):
            pytest.fail("drift admitted")


def test_daemon_exit_then_metadata_close_retains_borrowed_original_FDs(installed):
    owner, lease, child, member = installed
    child.stdin.close()
    child.wait(timeout=5)
    with pytest.raises(CreatorLeaseError):
        with lease.rpc(member):
            pytest.fail("dead original adopted")
    owner.close()
    assert owner.creator.fd is not None and owner.daemon_handle.fd is not None


def test_wrong_type_foreign_creator_and_scope_rejected_before_member(installed):
    owner, _, _, member = installed
    with pytest.raises(CreatorLeaseError):
        OriginalSandboxCreationLease(owner, member)
    with pytest.raises(CreatorLeaseError):
        OriginalDaemonCreator(object(), owner.daemon_handle, member.scope)
    with pytest.raises(CreatorLeaseError):
        OriginalDaemonCreator(owner.daemon_handle, owner.creator, member.scope)
    with pytest.raises(CreatorLeaseError):
        owner.member(replace(member, boot_id=str(uuid4())))
    owner.current()


# Existing source/Go/kernel composition with explicit TEST central/Root/native.
elf = service_f.elf
base = service_f.base
oracle = service_f.oracle
original_go_manager = service_f.original_go_manager
setup = service_f.setup


def test_same_concrete_lease_composes_real_source_callback_and_worker_restart(setup):
    s = setup
    owners = []

    def install(value):
        owner = OriginalDaemonCreator(
            value["creator"], value["daemon_handle"], value["factory"]["preparation"].target.scope
        )
        lease = owner.member(value["factory"]["preparation"].target)
        old = value["factory"]["preparation"]
        preparation = OriginalSandboxMemberPreparation(
            old.target, old.remote, old.graph.upstream, creation_lease=lease, current=lease.current
        )
        value["factory"].update(preparation=preparation, creation_lease=lease)
        owners.append((owner, lease))

    with service_f.service(s, mutate=install) as (obj, _, _):
        owner, lease = owners[0]
        p = obj.factory["preparation"]
        assert p.creation_lease is obj.plan.creation_lease is lease
        obj.start()
        with lease.rpc(p.target):
            assert service_f.begin(s, obj) == {"rejected": False}
        assert p.graph.attempted and obj.plan.member.begun
        with lease.rpc(p.target):
            assert service_f.launch.c.command(s["process"], operation="supply-publish") == {
                "rejected": False
            }
        obj.stop_worker()
        obj.start()
        assert obj.factory["creation_lease"] is lease and lease.owner is owner
        # Accepted source metadata drains only after its original Go Finish.
        # close() must not cancel it or treat a TEST observation bound as release.
        with lease.rpc(p.target):
            assert service_f.launch.c.command(s["process"], operation="supply-finish") == {
                "rejected": False
            }
        assert obj.plan.member.control.first is None
        obj.close()
        owner.close()
        service_f.launch.unclaimed(s)


def test_service_rejects_different_held_creator_before_any_listener(setup):
    s = setup

    def install(value):
        owner = OriginalDaemonCreator(
            value["creator"], value["daemon_handle"], value["factory"]["preparation"].target.scope
        )
        lease = owner.member(value["factory"]["preparation"].target)
        old = value["factory"]["preparation"]
        value["factory"]["preparation"] = OriginalSandboxMemberPreparation(
            old.target,
            old.remote,
            old.graph.upstream,
            creation_lease=lease,
            current=lease.current,
        )
        value["factory"]["creation_lease"] = lease
        # Same PID identity but DIFFERENT held owner object: not the original lease.
        value["creator"] = KernelProcessHandle(owner.creator_identity)

    def failed(value):
        assert not any(Path(value["layout"].directory).iterdir())
        value["creator"].close()

    with pytest.raises(service_f.module.SandboxServiceError):
        with service_f.service(s, mutate=install, failed=failed):
            pytest.fail("foreign holder adopted")
