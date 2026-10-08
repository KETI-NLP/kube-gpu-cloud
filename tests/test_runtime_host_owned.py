"""Real original CPU/GPU signed bootstraps/S1/flocks/ELF, TEST host/OS/BPF.

Two original publications, not post-hoc adopted CPU metadata or GPU authority.
No actual pilot/GPU/source enforcement, physical release or accounting.
"""

import io
import json
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from datetime import timedelta
from types import SimpleNamespace
from uuid import uuid4

import pytest
import test_runtime_gpu_owned_graph as gpu
import test_runtime_sandbox_current as cpu
from gpu_platform_agent import runtime_host_owned as owned
from gpu_platform_agent import runtime_sandbox_host_reference as reference
from gpu_platform_agent.authority_relay import AuthorityRemote
from gpu_platform_agent.runtime_gpu_host_runtime import OriginalGPUHostRuntime
from gpu_platform_agent.runtime_sandbox_execution import SandboxExecutionTarget
from gpu_platform_evidence import canonical, digest, runtime_permissions

target = gpu.target
elf = gpu.elf
native_setup = gpu.native_setup
native_os = gpu.native_os
head = gpu.head
handler_setup = gpu.handler_setup
gpu_setup = gpu.gpu_setup
image_native = gpu.image_native
inputs = gpu.inputs
prepared = gpu.prepared
setup = gpu.setup
retained = gpu.retained


class CPUPermissionFixture:
    def __init__(self, clock):
        self.clock = clock

    def open(self, request, timeout):
        query = json.loads(request.data)
        runtime_permissions.request(query)
        assert query["profile"] == runtime_permissions.SANDBOX_PROFILE
        ref = query["reference"]
        return io.BytesIO(
            canonical(
                dict(
                    profile=query["profile"],
                    request_sha256=digest(query),
                    target_sha256=ref["target_sha256"],
                    custody_sha256=ref["custody_sha256"],
                    observed_at=self.clock().isoformat(),
                    permission_current=True,
                    ownership_current=True,
                    **runtime_permissions.CEILING,
                )
            )
        )


@pytest.fixture
def joint(retained, tmp_path, elf, monkeypatch, request):
    g = retained
    gs = g["s"]
    directory = tmp_path / "original-cpu-TEST"
    directory.mkdir(mode=0o700)
    original_target = gs["bundle"].target
    field = getattr(request, "param", None)
    if field == "binding":
        original_target = replace(
            original_target,
            binding=original_target.binding.model_copy(update={"policy_sha256": "f" * 64}),
        )
    elif field == "borrower":
        pass
    elif field is not None:
        changed = dict(
            group_id=str(uuid4()),
            pod_uid=str(uuid4()),
            generation=original_target.generation + 1,
            start_before=original_target.start_before - timedelta(microseconds=1),
        )
        original_target = replace(original_target, **{field: changed[field]})
    first = cpu.first.setup.__wrapped__(original_target, directory, elf, monkeypatch)
    s = next(first)
    s["remote"] = s["original"].remote
    # Explicit TEST nonce/permission wire, no actual central grant.
    s["remote"].clock = gs["factory"]["clock"]
    s["remote"].transport = AuthorityRemote(
        "allocation",
        "http://127.0.0.1",
        "TEST-cpu-permission-not-a-real-credential",
        opener=CPUPermissionFixture(s["remote"].clock),
    )
    s["now"] = s["remote"].clock()
    s["kwargs"].update(permission_remote=s["remote"], clock=s["remote"].clock)
    s["kwargs"]["cri"] = replace(s["kwargs"]["cri"], delete_force=False, kill_all=False)
    manager = cpu.current.PrivateSystemdManager
    gpu_init, gpu_read, gpu_current, gpu_close = (
        manager.__init__,
        manager.__call__,
        manager._current,
        manager.close,
    )
    original_cpu = cpu.setup.__wrapped__(s, monkeypatch)
    s = next(original_cpu)
    cpu_init, cpu_read, cpu_current, cpu_close = (
        manager.__init__,
        manager.__call__,
        manager._current,
        manager.close,
    )

    def is_cpu(m):
        return type(m.plan.target) is SandboxExecutionTarget

    def init(m, plan, policy, *, controller, worker=None):
        port = cpu_init if type(plan.target) is SandboxExecutionTarget else gpu_init
        port(m, plan, policy, controller=controller, worker=worker)

    monkeypatch.setattr(manager, "__init__", init)
    monkeypatch.setattr(
        manager, "__call__", lambda m, a: (cpu_read if is_cpu(m) else gpu_read)(m, a)
    )
    monkeypatch.setattr(
        manager, "_current", lambda m: (cpu_current if is_cpu(m) else gpu_current)(m)
    )
    monkeypatch.setattr(manager, "close", lambda m: (cpu_close if is_cpu(m) else gpu_close)(m))
    # CPU is originally published under the SAME retained S1 creator/init,
    # BEFORE closed GPU inventory. Only TEST host views are projected here.
    s["native_current"].close()
    creator = gs["installation"].controller
    s["installation"] = replace(
        s["installation"], controller=creator, manager=gs["installation"].manager
    )
    s["current_fixture"].update(controller=creator, manager=gs["installation"].manager.original)
    s["native_current"] = cpu.current.InstalledSandboxCurrent(s["installation"], s["original"])
    runtime = object.__new__(OriginalGPUHostRuntime)
    runtime.host = SimpleNamespace(journal=gs["s1"], plan=gs["host_plan"])
    runtime.current = lambda: None  # TEST host projection, never a real grant.
    port = reference.OriginalSandboxHostReferenceCapture(runtime, s["original"])
    s["kwargs"].update(current_reader=s["native_current"], host_reference=port)
    try:
        with cpu.first.caller(s) as (original, scope):
            handler, receipt = cpu.create(s, original, scope)
        handler.install_deadline("anchor")
        handler.install_deadline("timer")
        handler.authority.close()
        s["native_current"].close()
        s["current_fixture"]["controller"] = g["actor"]
        s["original"].lost = True
        refs = [gpu.original_reference(g["directory"], g["receipt"])]
        if field == "borrower":
            gpu.members.__wrapped__(g, tmp_path)
            refs = g["member_refs"]
        gpu.close_inventory(g, refs)
        g["cpu"], g["cpu_receipt"] = s, receipt
        yield g
    finally:
        original_cpu.close()
        first.close()


@contextmanager
def restore(s):
    gs = s["s"]
    with owned.restore_owned_host(
        gs["s1"],
        gs["host_plan"],
        actor=s["actor"],
        permission_remotes={r["binding"]["target_sha256"]: s["remote"] for r in s["member_refs"]},
        sandbox_permission_remote=s["cpu"]["remote"],
        clock=gs["factory"]["clock"],
    ) as owner:
        owner.sandbox.runtime.handler.installer.run = s["cpu"]["run"]  # TEST OS effects only.
        yield owner


def test_joint_original_signed_cleanup_gpu_before_cpu_restart_no_repeat(joint):
    s = joint
    before = s["s"]["s1"].host_read()
    with restore(s) as owner:
        result = owner.cleanup()
        assert result["original_app_cleanup_recorded"]
        assert result["gpu"]["original_app_cleanup_recorded"]
        assert result["sandbox_receipt"]["required_operations"] == [
            "deadline-stop-timer",
            "deadline-stop-anchor",
        ]
        assert not any(
            result[k]
            for k in (
                "parent_stopped",
                "root_detached",
                "physical_release_verified",
                "settlement_authorized",
            )
        )
        assert not owner.cleanup()["sandbox_results"]
    assert owner.closed and owner.gpu.closed and owner.sandbox.closed
    assert s["s"]["s1"].host_read() == before
    with restore(s) as owner:
        result = owner.cleanup()
        assert not result["gpu"]["member_results"] and not result["sandbox_results"]


def test_competing_session_does_not_yield_or_close_original(joint):
    with restore(joint) as owner:
        with pytest.raises(owned.HostOwnedRecoveryError):
            with restore(joint):
                pytest.fail("another original dispatch flock was acquired")
        owner.current()
        owner.cleanup()


def test_concurrent_joint_cleanup_original_effects_once(joint):
    with restore(joint) as owner:
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(lambda _: owner.cleanup(), range(8)))
        assert all(r["original_app_cleanup_recorded"] for r in results)
        assert sum(len(r["gpu"]["member_results"]) for r in results) == 3
        assert sum(len(r["sandbox_results"]) for r in results) == 2


@pytest.mark.parametrize("side", ["cpu", "gpu"])
@pytest.mark.parametrize("bit", ["permission_current", "ownership_current"])
def test_either_current_right_denied_before_effect_preserves_journals(joint, side, bit):
    with restore(joint) as owner:
        h = owner.sandbox.runtime.handler
        old = [h.authority.journal.bundle(), owner.gpu.root_node.handler.authority.journal.bundle()]
        remote = joint["cpu"]["remote"] if side == "cpu" else joint["remote"]
        inspect = remote.inspect
        remote.inspect = lambda *a, **k: inspect(*a, **k) | {bit: False}
        with pytest.raises(owned.HostOwnedRecoveryError):
            owner.cleanup()
        assert old == [
            h.authority.journal.bundle(),
            owner.gpu.root_node.handler.authority.journal.bundle(),
        ]


def test_cpu_revocation_after_first_gpu_receipt_stops_next_gpu_and_cpu(joint):
    with restore(joint) as owner:
        node = owner.gpu.root_node
        dispatch = node.dispatch
        remote = joint["cpu"]["remote"]
        inspect = remote.inspect

        def revoke(query):
            answer = dispatch(query)
            remote.inspect = lambda *a, **k: inspect(*a, **k) | {"ownership_current": False}
            return answer

        node.dispatch = revoke
        with pytest.raises(owned.HostOwnedRecoveryError):
            owner.cleanup()
        ops = node.handler.authority.journal.state()["operations"]
        assert ops["deadline-stop-timer"]["exit_code"] == 0
        assert "device-deny" not in ops
        assert (
            "deadline-stop-timer"
            not in owner.sandbox.runtime.handler.authority.journal.state()["operations"]
        )
        remote.inspect = inspect
    with restore(joint) as owner:
        result = owner.cleanup()
        assert result["original_app_cleanup_recorded"]
        assert len(result["gpu"]["member_results"]) == 2


def test_closed_joint_session_denies_effects(joint):
    with restore(joint) as owner:
        pass
    with pytest.raises(owned.HostOwnedRecoveryError):
        owner.cleanup()


@pytest.mark.parametrize(
    "joint", ["binding", "group_id", "generation", "pod_uid", "start_before"], indirect=True
)
def test_foreign_original_signed_cpu_member_rejected_no_partial_yield_or_effect(joint):
    # Different identity was ORIGINAL before first publication; signatures stay
    # valid. Whole-group recovery must reject, not re-sign/adopt either artifact.
    before = joint["s"]["s1"].host_read()
    with pytest.raises(owned.HostOwnedRecoveryError):
        with restore(joint):
            pytest.fail("foreign original CPU member was accepted")
    with gpu.restore(joint) as graph:
        assert (
            "deadline-stop-timer"
            not in graph.root_node.handler.authority.journal.state()["operations"]
        )
    assert joint["s"]["s1"].host_read() == before


@pytest.mark.parametrize("joint", ["borrower"], indirect=True)
def test_original_borrower_graph_and_cpu_same_pod_no_effect_for_unused_member(joint):
    with restore(joint) as owner:
        assert len(owner.gpu.nodes) == 2
        result = owner.cleanup()
        assert result["original_app_cleanup_recorded"]
        assert len(result["gpu"]["member_results"]) == 3
        borrower = next(n for sha, n in owner.gpu.nodes.items() if sha != owner.gpu.root_sha256)
        assert not borrower.handler.authority.journal.state()["operations"]


@pytest.mark.parametrize("side", ["cpu", "gpu"])
def test_known_cleanup_receipt_ack_loss_reopen_skips_original_effect(joint, side):
    with restore(joint) as owner:
        if side == "gpu":
            node = owner.gpu.root_node
            original = node.dispatch

            def lost(query):
                original(query)
                raise OSError("TEST ACK lost after durable GPU receipt")

            node.dispatch = lost
        else:
            original = owner.sandbox.stop_deadline

            def lost(role):
                original(role)
                raise OSError("TEST ACK lost after durable CPU receipt")

            owner.sandbox.stop_deadline = lost
        with pytest.raises(owned.HostOwnedRecoveryError):
            owner.cleanup()
        h = owner.sandbox.runtime.handler if side == "cpu" else owner.gpu.root_node.handler
        assert h.authority.journal.state()["operations"]["deadline-stop-timer"]["exit_code"] == 0
    with restore(joint) as owner:
        result = owner.cleanup()
        assert result["original_app_cleanup_recorded"]
        assert len(result["gpu"]["member_results"]) == (2 if side == "gpu" else 0)
        assert len(result["sandbox_results"]) == (2 if side == "gpu" else 1)


@pytest.mark.parametrize("side", ["cpu", "gpu"])
def test_unknown_cleanup_receipt_loss_never_retries_effect_or_completes(joint, side, monkeypatch):
    with restore(joint) as owner:
        h = owner.sandbox.runtime.handler if side == "cpu" else owner.gpu.root_node.handler
        journal = h.authority.journal
        append = journal.append

        def lost(kind, *args):
            if kind == "Receipt" and args[-1].get("operation") == "deadline-stop-timer":
                raise OSError("TEST receipt lost after original stop effect")
            return append(kind, *args)

        with monkeypatch.context() as m:
            m.setattr(journal, "append", lost)
            with pytest.raises(owned.HostOwnedRecoveryError):
                owner.cleanup()
        assert journal.state()["operations"]["deadline-stop-timer"]["exit_code"] is None
        history = journal.bundle()
    with restore(joint) as owner:
        h = owner.sandbox.runtime.handler if side == "cpu" else owner.gpu.root_node.handler
        with pytest.raises(owned.HostOwnedRecoveryError):
            owner.cleanup()
        assert h.authority.journal.bundle() == history


@pytest.mark.parametrize("side", ["cpu", "gpu"])
def test_original_unknown_create_not_resolved_by_other_cleanup(joint, side):
    from gpu_platform_evidence.runtime_dispatch import operation_id

    with restore(joint) as owner:
        h = owner.sandbox.runtime.handler if side == "cpu" else owner.gpu.root_node.handler
        journal = h.authority.journal
        # Explicit TEST original intent, never a real native/create grant.
        journal.append(
            "Dispatch",
            operation_id(journal.binding, "create"),
            dict(operation="create", target_sha256=h.native.target.sha256),
        )
        if side == "gpu":
            with pytest.raises(owned.HostOwnedRecoveryError):
                owner.cleanup()
            assert (
                "deadline-stop-timer"
                not in owner.sandbox.runtime.handler.authority.journal.state()["operations"]
            )
        else:
            result = owner.cleanup()
            assert not result["original_app_cleanup_recorded"]
            assert result["sandbox_receipt"]["unresolved_operations"] == ["create"]
        assert journal.state()["operations"]["create"]["exit_code"] is None


def test_cpu_flock_conflict_closes_partial_gpu_graph_not_original_cpu(joint):
    from gpu_platform_agent.runtime_sandbox_host_recovery import restore_owned_sandbox

    gs = joint["s"]
    with restore_owned_sandbox(
        gs["s1"],
        gs["host_plan"],
        joint["actor"],
        permission_remote=joint["cpu"]["remote"],
        clock=gs["factory"]["clock"],
    ) as held:
        with pytest.raises(owned.HostOwnedRecoveryError):
            with restore(joint):
                pytest.fail("CPU flock conflict yielded partial owner")
        held.current()
        with gpu.restore(joint) as graph:
            graph.current()  # GPU flock from failed joint restore was released.
    with restore(joint) as owner:
        assert owner.cleanup()["original_app_cleanup_recorded"]


def test_unhandled_cleanup_failure_closes_both_originals_with_closed_owner_error(joint):
    with pytest.raises(owned.HostOwnedRecoveryError, match="^RuntimeHostOwnedRecoveryRejected$"):
        with restore(joint) as owner:
            remote = joint["cpu"]["remote"]
            inspect = remote.inspect
            remote.inspect = lambda *a, **k: inspect(*a, **k) | {"permission_current": False}
            owner.cleanup()
    assert owner.closed and owner.gpu.closed and owner.sandbox.closed
    assert owner.sandbox.runtime.handler.authority.closed
    remote.inspect = inspect
    with restore(joint) as owner:
        owner.current()
