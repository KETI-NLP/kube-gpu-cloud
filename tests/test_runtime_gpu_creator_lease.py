"""Actual local pidfds and mixed creator IO; GPU/current/native are TEST data.

No hardware allocation, actual v5/kubelet routing, release or accounting grant.
"""

import os
import socket
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import pytest
import test_runtime_creator_lease as cpu
import test_runtime_cri as cri
import test_scoped_runtime_guard as guard_f
from gpu_platform_agent import runtime_creator_lease as module
from gpu_platform_agent import runtime_daemon_supply as supply
from gpu_platform_agent.runtime_cri_peer import KernelProcessHandle
from gpu_platform_agent.runtime_cri_transport import SocketPin
from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget
from gpu_platform_agent.scoped_runc import DirectoryPin

target = guard_f.target


@pytest.fixture
def installed(target):
    app = replace(
        cri.class_target(target),
        boot_id=Path("/proc/sys/kernel/random/boot_id").read_text().strip(),
    )
    member = SandboxMemberTarget(
        app.binding,
        app.group_id,
        app.generation,
        app.rank,
        app.boot_id,
        app.pod_uid,
        app.start_before,
    )
    with cpu.original(member) as (owner, sandbox, child):
        yield owner, sandbox, child, member, app


def test_gpu_and_cpu_use_same_original_creator_and_metadata_RPC_locks(installed):
    owner, sandbox, _, member, app = installed
    gpu = owner.application(app)
    assert type(gpu).__name__ == "OriginalGPUCreationLease"
    assert gpu.owner is sandbox.owner is owner
    assert gpu.owner.metadata is sandbox.owner.metadata
    assert gpu.owner.operations is sandbox.owner.operations
    assert repr(gpu) == "OriginalGPUCreationLease()"
    gpu.check_service(owner.creator, owner.daemon_handle, app)
    with gpu(app), sandbox(member):
        gpu.current()
        sandbox.current()


def test_GPU_RPC_allows_original_cross_thread_callback_and_CPU_metadata(installed):
    owner, sandbox, _, member, app = installed
    gpu = owner.application(app)
    with ThreadPoolExecutor(max_workers=1) as workers:
        with gpu.rpc(app):

            def callback():
                with gpu(app), sandbox(member):
                    assert owner.active_member == app.sha256
                    gpu.current()
                    sandbox.current()

            workers.submit(callback).result(timeout=5)
    assert owner.active_member is owner.active_thread is None


def test_mixed_GPU_CPU_RPCs_never_overlap_or_recreate_creator(installed):
    owner, sandbox, _, member, app = installed
    gpu = owner.application(app)
    counts = [0, 0, 0]

    def run(index):
        lease, subject = (gpu, app) if index % 2 else (sandbox, member)
        with lease.rpc(subject):
            counts[0] += 1
            counts[1] = max(counts[1], counts[0])
            assert owner.active_member == subject.sha256
            with lease(subject):
                lease.current()
            counts[2] += 1
            counts[0] -= 1

    with ThreadPoolExecutor(max_workers=8) as workers:
        list(workers.map(run, range(16)))
    assert counts == [0, 1, 16]
    assert gpu.owner.creator is sandbox.owner.creator is owner.creator
    owner.current()


@pytest.mark.parametrize(
    "field",
    [
        "container_id",
        "allocation_sha256",
        "allocation_id",
        "generation",
        "pod_uid",
        "group_id",
        "spec_sha256",
        "start_before",
        "binding",
        "boot_id",
    ],
)
def test_GPU_target_drift_is_rejected_before_RPC_effect(installed, field):
    _, _, _, _, app = installed
    gpu = installed[0].application(app)
    if field in {"container_id", "allocation_sha256", "spec_sha256"}:
        value = "f" * 64
    elif field == "generation":
        value = app.generation + 1
    elif field == "start_before":
        value = app.binding.issued_at
    elif field == "binding":
        value = app.binding.model_copy(update={"run_as_user": app.binding.run_as_user + 1})
    else:
        value = str(uuid4())
    wrong = replace(app, **{field: value})
    with pytest.raises(module.CreatorLeaseError):
        with gpu.rpc(wrong):
            pytest.fail("changed target admitted")
    gpu.current()  # Rejected input before entry is not uncertain native IO.


def test_GPU_CPU_types_cannot_substitute_for_one_another(installed):
    owner, sandbox, _, member, app = installed
    gpu = owner.application(app)
    for lease, wrong in ((gpu, member), (sandbox, app)):
        with pytest.raises(module.CreatorLeaseError):
            with lease(wrong):
                pytest.fail("CPU/GPU substituted")
    with pytest.raises(module.CreatorLeaseError):
        owner.application(member)
    with pytest.raises(module.CreatorLeaseError):
        owner.member(app)
    gpu.current()
    sandbox.current()


@pytest.mark.parametrize("field", ["boot_id", "rank", "binding"])
def test_GPU_application_outside_installed_scope_rejected(installed, field):
    owner, _, _, _, app = installed
    if field == "boot_id":
        other = replace(app, boot_id=str(uuid4()))
    elif field == "rank":
        other = replace(app, rank=1)
    else:
        other = replace(app, binding=app.binding.model_copy(update={"cluster_uid": uuid4()}))
    with pytest.raises(module.CreatorLeaseError):
        owner.application(other)
    owner.current()


@pytest.mark.parametrize("role", ["GPU", "CPU"])
def test_lost_original_response_blocks_both_roles_without_replay_or_release(installed, role):
    owner, sandbox, _, member, app = installed
    gpu = owner.application(app)
    first, subject = (gpu, app) if role == "GPU" else (sandbox, member)
    with pytest.raises(module.CreatorLeaseError) as caught:
        with first.rpc(subject):
            raise ValueError("TEST secret-not-exposed after uncertain effect")
    assert "secret-not-exposed" not in str(caught.value)
    for lease, subject in ((gpu, app), (sandbox, member)):
        with pytest.raises(module.CreatorLeaseError):
            with lease.rpc(subject):
                pytest.fail("uncertain admission replayed")
    owner.close()
    assert owner.creator.fd is not None and owner.daemon_handle.fd is not None


def test_GPU_callback_failure_consumes_only_its_preparation_without_RPC(installed):
    owner, sandbox, _, member, app = installed
    gpu = owner.application(app)
    with pytest.raises(module.CreatorLeaseError):
        with gpu(app):
            raise ValueError("TEST revoked preparation")
    with pytest.raises(module.CreatorLeaseError):
        gpu.current()
    with sandbox(member):
        sandbox.current()
    owner.current()


def test_GPU_waiting_RPC_never_replays_after_CPU_response_loss(installed):
    _, sandbox, _, member, app = installed
    gpu = installed[0].application(app)
    active, proceed = threading.Event(), threading.Event()
    effects = []

    def original():
        with pytest.raises(module.CreatorLeaseError):
            with sandbox.rpc(member):
                effects.append("original")
                active.set()
                assert proceed.wait(5)
                raise ValueError("TEST original response lost")

    def queued():
        with pytest.raises(module.CreatorLeaseError):
            with gpu.rpc(app):
                effects.append("replay")

    with ThreadPoolExecutor(max_workers=2) as workers:
        one = workers.submit(original)
        assert active.wait(5)
        two = workers.submit(queued)
        proceed.set()
        one.result(timeout=5)
        two.result(timeout=5)
    assert effects == ["original"]


def test_original_daemon_exit_cannot_rebind_GPU_or_CPU(installed):
    owner, sandbox, child, member, app = installed
    gpu = owner.application(app)
    child.stdin.close()
    child.wait(timeout=5)
    for lease, subject in ((gpu, app), (sandbox, member)):
        with pytest.raises(module.CreatorLeaseError):
            with lease.rpc(subject):
                pytest.fail("dead daemon adopted")
    owner.close()
    assert owner.creator.fd is not None and owner.daemon_handle.fd is not None


def test_closed_original_owner_is_not_a_new_GPU_creator(installed):
    owner, _, _, _, app = installed
    gpu = owner.application(app)
    owner.close()
    with pytest.raises(module.CreatorLeaseError):
        gpu.current()
    with pytest.raises(module.CreatorLeaseError):
        owner.application(app)


def test_forked_view_is_rejected_before_inherited_GPU_metadata_lock(installed, monkeypatch):
    owner, _, _, _, app = installed
    gpu = owner.application(app)
    with monkeypatch.context() as changed:
        changed.setattr(os, "getpid", lambda: owner.pid + 1)
        with pytest.raises(module.CreatorLeaseError):
            gpu.current()
        with pytest.raises(module.CreatorLeaseError):
            with gpu.rpc(app):
                pytest.fail("forked RPC accepted")
    gpu.current()


def test_GPU_service_cannot_replace_original_held_handles(installed):
    owner, _, _, _, app = installed
    gpu = owner.application(app)
    with pytest.raises(module.CreatorLeaseError):
        gpu.check_service(owner.daemon_handle, owner.creator, app)
    gpu.current()


@pytest.mark.parametrize("role", ["GPU", "CPU"])
def test_lease_class_drift_cannot_change_original_target_kind(installed, role):
    owner, sandbox, _, _, app = installed
    gpu = owner.application(app)
    lease, replacement = (
        (gpu, module.OriginalSandboxCreationLease)
        if role == "GPU"
        else (sandbox, module.OriginalGPUCreationLease)
    )
    lease.__class__ = replacement
    with pytest.raises(module.CreatorLeaseError):
        lease.current()
    owner.current()


def test_GPU_lease_rejects_unsealed_constructor_and_subclass(installed):
    owner, _, _, _, app = installed
    with pytest.raises(module.CreatorLeaseError):
        module.OriginalGPUCreationLease(owner, app)

    class ForeignLease(module.OriginalGPUCreationLease):
        pass

    # TEST exercises even module-internal construction; marker is not a grant.
    with pytest.raises(module.CreatorLeaseError):
        ForeignLease(owner, app, _seal=module._MEMBER)
    owner.current()


@pytest.mark.parametrize("change", ["none", "creator-holder", "daemon-holder", "target"])
def test_GPU_source_constructor_checks_same_originals_before_listener_ownership(
    installed, tmp_path, change
):
    owner, _, _, _, app = installed
    gpu = owner.application(app)
    # Explicit TEST metadata shell, NOT a real enrolled member/factory or rights.
    member = object.__new__(supply.OriginalDaemonMember)
    member.creator, member.target = owner.creator, app
    member.factory, member.current = {"creation_lease": gpu}, gpu.current
    if change == "target":
        member.target = replace(app, pod_uid=str(uuid4()))
    with (
        KernelProcessHandle(owner.creator_identity) as new_creator,
        KernelProcessHandle(owner.daemon_identity) as new_daemon,
        socket.socket(socket.AF_UNIX, socket.SOCK_SEQPACKET) as listener,
    ):
        if change == "creator-holder":
            member.creator = new_creator  # Same PID bytes; NOT the held original.
        daemon = new_daemon if change == "daemon-holder" else owner.daemon_handle
        path = str(tmp_path / "gpu-source")
        listener.bind(path)
        os.chmod(path, 0o600)
        listener.listen(8)
        listener.setblocking(False)
        args = (
            member,
            listener,
            path,
            DirectoryPin.capture(str(tmp_path)),
            SocketPin.capture(path),
        )
        if change == "none":
            source = supply.OriginalDaemonOwner(*args, daemon_handle=daemon)
            try:
                source._current()
                assert source.creator is gpu.owner.creator
                assert source.daemon_handle is gpu.owner.daemon_handle
            finally:
                source.close()
        else:
            with pytest.raises(supply.DaemonSupplyError):
                supply.OriginalDaemonOwner(*args, daemon_handle=daemon)
            # No listener ownership on a rejected binding; can hand the SAME
            # original listening socket to the correctly bound metadata shell.
            member.creator, member.target = owner.creator, app
            source = supply.OriginalDaemonOwner(*args, daemon_handle=owner.daemon_handle)
            source.close()
        assert listener.fileno() >= 0
    gpu.current()
