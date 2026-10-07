"""Real original S1/signed journals; parent/PID1/job results explicitly TEST."""

import copy
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict

import pytest
from gpu_platform_agent import runtime_gpu_owned as owned
from gpu_platform_agent import runtime_gpu_parent_stop as parent
from gpu_platform_agent.runtime_gpu_app_cleanup import cleanup_apps
from gpu_platform_agent.runtime_gpu_current import GPUCurrentError
from gpu_platform_agent.runtime_gpu_host_plan import GPUHostRecoveryPlan
from gpu_platform_agent.systemd_private_manager import PrivateSystemdManager
from gpu_platform_evidence import canonical
from test_runtime_gpu_app_cleanup import (
    elf as elf,
)
from test_runtime_gpu_app_cleanup import (
    gpu_setup as gpu_setup,
)
from test_runtime_gpu_app_cleanup import (
    handler_setup as handler_setup,
)
from test_runtime_gpu_app_cleanup import (
    head as head,
)
from test_runtime_gpu_app_cleanup import (
    image_native as image_native,
)
from test_runtime_gpu_app_cleanup import (
    inputs as inputs,
)
from test_runtime_gpu_app_cleanup import (
    members as members,
)
from test_runtime_gpu_app_cleanup import (
    native_os as native_os,
)
from test_runtime_gpu_app_cleanup import (
    native_setup as native_setup,
)
from test_runtime_gpu_app_cleanup import (
    prepared as prepared,
)
from test_runtime_gpu_app_cleanup import (
    retained as retained,
)
from test_runtime_gpu_app_cleanup import (
    setup as setup,
)
from test_runtime_gpu_app_cleanup import (
    shared as shared,
)
from test_runtime_gpu_app_cleanup import (
    target as target,
)
from test_runtime_gpu_owned_graph import restore


@pytest.fixture
def ready(shared, monkeypatch):
    s = shared
    j, plan = s["s"]["s1"], s["s"]["host_plan"]
    actor = json.loads(canonical(asdict(s["actor"])))
    job = "/org/freedesktop/systemd1/job/900"
    j.host_creator_stop_event(plan.record(), actor, "HostCreatorStopIntent")
    j.host_creator_stop_event(plan.record(), actor, "HostCreatorStopJob", dict(job=job))
    j.host_creator_stop_event(
        plan.record(),
        actor,
        "HostCreatorStopResult",
        dict(id=900, job=job, unit=plan.creator_unit, result="done"),
    )
    controls = dict(
        dispatched=0,
        subscribed=0,
        reply_loss=False,
        result_loss=False,
        result="done",
        invocation="1" * 32,
        group_live=True,
        central_hook=lambda: None,
    )
    manager = object.__new__(PrivateSystemdManager)
    manager.plan = GPUHostRecoveryPlan(plan, s["actor"])
    manager._boot = lambda: controls["central_hook"]()
    original_call = PrivateSystemdManager.__call__

    def call(self, argv):
        if self is not manager:
            return original_call(self, argv)
        if "GetUnit" in argv:
            assert argv[-1] == plan.parent_unit
            return canonical(dict(type="o", data=["/org/freedesktop/systemd1/unit/TESTparent"]))
        prop = argv[-1]
        value = {
            "Id": ("s", plan.parent_unit),
            "Description": ("s", plan.description("parent")),
            "InvocationID": ("ay", list(bytes.fromhex(controls["invocation"]))),
            "ActiveState": ("s", "active"),
            "SubState": ("s", "active"),
            "ControlGroup": ("s", plan.group("parent")),
        }[prop]
        return canonical(dict(type=value[0], data=value[1]))

    def watch(*, role):
        assert role == "parent"
        controls["subscribed"] += 1

    def stop():
        assert controls["subscribed"] == 1
        assert j.host_read()["operations"]["parent_stop"]["response"] is None
        controls["dispatched"] += 1
        if controls["reply_loss"]:
            raise OSError("TEST accepted job reply lost")
        return job

    def result(value, *, timeout):
        assert value == job and 0 < timeout <= 60
        if controls["result_loss"]:
            raise TimeoutError("TEST original job result not observed")
        controls["group_live"] = False
        return dict(id=900, job=job, unit=plan.parent_unit, result=controls["result"])

    class Group(owned.CgroupHandle):
        def inspect(self):
            assert controls["group_live"]
            return super().inspect()

    monkeypatch.setattr(parent, "CgroupHandle", Group)
    monkeypatch.setattr(PrivateSystemdManager, "__call__", call)
    manager._watch_gpu_host_stop, manager._stop_gpu_host_parent = watch, stop
    manager._gpu_host_stop_result = result
    s["parent_manager"], s["parent_controls"] = manager, controls
    return s


def test_all_original_app_heads_before_parent_effect_known_job_no_GPU_return(ready):
    s = ready
    with restore(s) as g:
        assert cleanup_apps(g)["original_app_cleanup_recorded"]
        owner = parent.OriginalGPUParentStop(g, s["parent_manager"])
        try:
            before = {sha: n.handler.authority.journal.bundle() for sha, n in g.nodes.items()}
            result = owner.stop()
            assert result["parent_stop_job_done"] and result["stop_dispatched"]
            assert s["parent_controls"]["dispatched"] == 1
            assert not any(
                result[k]
                for k in (
                    "root_detached",
                    "allocation_authority_verified",
                    "physical_release_verified",
                    "settlement_authorized",
                )
            )
            assert owner.stop()["stop_dispatched"] is False
            assert {
                sha: n.handler.authority.journal.bundle() for sha, n in g.nodes.items()
            } == before
            with pytest.raises(GPUCurrentError):
                g.dispatch_all("kill")  # No native/current/admission reuse after parent stop.
        finally:
            owner.close()
    # Separate metadata restart; not a new native provider or parent effect.
    recorded = parent.recorded_parent_stop(s["s"]["s1"], s["s"]["host_plan"])
    assert recorded["parent_stop_job_done"] and not recorded["stop_dispatched"]
    assert s["parent_controls"]["dispatched"] == 1


def test_unfinished_original_app_blocks_parent_before_intent(ready):
    s = ready
    with restore(s) as g:
        before = s["s"]["s1"].host_read()
        owner = parent.OriginalGPUParentStop(g, s["parent_manager"])
        try:
            with pytest.raises(GPUCurrentError):
                owner.stop()
            assert s["s"]["s1"].host_read() == before
            assert s["parent_controls"]["dispatched"] == 0
        finally:
            owner.close()


@pytest.mark.parametrize("loss", ["reply_loss", "result_loss"])
def test_unknown_parent_stop_never_reissued_after_actor_restart(ready, loss):
    s = ready
    with restore(s) as g:
        cleanup_apps(g)
        owner = parent.OriginalGPUParentStop(g, s["parent_manager"])
        s["parent_controls"][loss] = True
        try:
            with pytest.raises(GPUCurrentError):
                owner.stop()
            state = s["s"]["s1"].host_read()["operations"]["parent_stop"]
            assert state["response"] is None
            assert s["parent_controls"]["dispatched"] == 1
            with pytest.raises(GPUCurrentError):
                parent.OriginalGPUParentStop(g, s["parent_manager"])
            with pytest.raises(ValueError):
                parent.recorded_parent_stop(s["s"]["s1"], s["s"]["host_plan"])
        finally:
            owner.close()
    # TEST parent still exists; reconstructed graph must not silently adopt/retry.
    with restore(s) as g:
        with pytest.raises(GPUCurrentError):
            parent.OriginalGPUParentStop(g, s["parent_manager"])
    assert s["parent_controls"]["dispatched"] == 1


def test_same_original_job_listener_can_finish_after_timeout_without_resignal(ready):
    s = ready
    with restore(s) as g:
        cleanup_apps(g)
        owner = parent.OriginalGPUParentStop(g, s["parent_manager"])
        try:
            s["parent_controls"]["result_loss"] = True
            with pytest.raises(GPUCurrentError):
                owner.stop()
            s["parent_controls"]["result_loss"] = False
            assert owner.stop()["parent_stop_job_done"]
            assert s["parent_controls"]["dispatched"] == 1
        finally:
            owner.close()


@pytest.mark.parametrize("result", ["failed", "canceled", "timeout", "dependency", "skipped"])
def test_terminal_non_done_job_preserved_not_parent_done(ready, result):
    s = ready
    with restore(s) as g:
        cleanup_apps(g)
        owner = parent.OriginalGPUParentStop(g, s["parent_manager"])
        try:
            s["parent_controls"]["result"] = result
            receipt = owner.stop()
            assert receipt["parent_stop_job_terminal"] and not receipt["parent_stop_job_done"]
            assert owner.stop()["job"]["result"] == result
            assert s["parent_controls"]["dispatched"] == 1
        finally:
            owner.close()


def test_original_parent_invocation_reuse_rejected_before_effect(ready):
    s = ready
    with restore(s) as g:
        cleanup_apps(g)
        owner = parent.OriginalGPUParentStop(g, s["parent_manager"])
        try:
            s["parent_controls"]["invocation"] = "2" * 32
            with pytest.raises(GPUCurrentError):
                owner.stop()
            assert s["parent_controls"]["dispatched"] == 0
            assert "parent_stop" not in s["s"]["s1"].host_read()["operations"]
        finally:
            owner.close()


def test_eight_parent_contenders_exact_one_original_job(ready):
    with restore(ready) as g:
        cleanup_apps(g)
        owner = parent.OriginalGPUParentStop(g, ready["parent_manager"])
        try:
            with ThreadPoolExecutor(max_workers=8) as executor:
                results = list(executor.map(lambda _: owner.stop(), range(8)))
            assert all(r["parent_stop_job_done"] for r in results)
            assert sum(r["stop_dispatched"] for r in results) == 1
            assert ready["parent_controls"]["dispatched"] == 1
        finally:
            owner.close()


def test_parent_proof_changed_or_incomplete_members_transaction_rolls_back(ready):
    with restore(ready) as g:
        cleanup_apps(g)
        owner = parent.OriginalGPUParentStop(g, ready["parent_manager"])
        try:
            owner.stop()
            before = g.journal.host_read()
            invalid = copy.deepcopy(owner.proof)
            invalid["member_heads"].pop(g.root_sha256)
            with pytest.raises(ValueError):
                g.journal.host_parent_stop_event(
                    g.plan.record(),
                    json.loads(canonical(asdict(g.actor))),
                    invalid,
                    "HostParentStopIntent",
                )
            assert g.journal.host_read() == before
        finally:
            owner.close()


@pytest.mark.parametrize("after_effect", [False, True])
def test_all_member_permission_revocation_around_durable_parent_effect(
    ready, monkeypatch, after_effect
):
    s = ready
    with restore(s) as g:
        cleanup_apps(g)
        owner = parent.OriginalGPUParentStop(g, s["parent_manager"])
        original = s["remote"].inspect
        borrower = next(sha for sha in g.nodes if sha != g.root_sha256)

        def inspect(ref, operation, phase):
            value = original(ref, operation, phase)
            state = g.journal.host_read()["operations"].get("parent_stop")
            if (
                state is not None
                and (not after_effect or state["job"] is not None)
                and ref["target_sha256"] == borrower
            ):
                value["ownership_current"] = False
            return value

        monkeypatch.setattr(s["remote"], "inspect", inspect)
        try:
            with pytest.raises(GPUCurrentError):
                owner.stop()
            state = g.journal.host_read()["operations"]["parent_stop"]
            assert state["response"] is None
            assert s["parent_controls"]["dispatched"] == int(after_effect)
            assert (state["job"] is not None) == after_effect
        finally:
            owner.close()


def test_original_member_head_drift_after_intent_blocks_parent_effect(ready, monkeypatch):
    from gpu_platform_evidence.runtime_dispatch import operation_id

    with restore(ready) as g:
        cleanup_apps(g)
        owner = parent.OriginalGPUParentStop(g, ready["parent_manager"])
        original = ready["remote"].inspect
        changed = []

        def inspect(ref, operation, phase):
            value = original(ref, operation, phase)
            if "parent_stop" in g.journal.host_read()["operations"] and not changed:
                j = g.root_node.handler.authority.journal
                # Explicit TEST competing signed original Owned record.
                j.append(
                    "Dispatch",
                    operation_id(j.binding, "kill"),
                    dict(operation="kill", target_sha256=g.root_sha256),
                )
                changed.append(True)
            return value

        monkeypatch.setattr(ready["remote"], "inspect", inspect)
        try:
            with pytest.raises(GPUCurrentError):
                owner.stop()
            assert changed and ready["parent_controls"]["dispatched"] == 0
            assert g.journal.host_read()["operations"]["parent_stop"]["response"] is None
        finally:
            owner.close()


def test_different_parent_controllers_race_original_inventory_cannot_duplicate_job(ready):
    with restore(ready) as g:
        cleanup_apps(g)
        owners = [parent.OriginalGPUParentStop(g, ready["parent_manager"]) for _ in range(2)]

        def run(owner):
            try:
                return owner.stop()
            except GPUCurrentError:
                return None

        try:
            with ThreadPoolExecutor(max_workers=2) as executor:
                results = list(executor.map(run, owners))
            assert sum(r is not None and r["stop_dispatched"] for r in results) == 1
            assert ready["parent_controls"]["dispatched"] == 1
            assert parent.recorded_parent_stop(g.journal, g.plan)["parent_stop_job_done"]
        finally:
            for owner in owners:
                owner.close()


def test_no_creator_known_done_blocks_parent_controller_without_new_effect(shared):
    with restore(shared) as g:
        manager = object.__new__(PrivateSystemdManager)
        manager.plan = GPUHostRecoveryPlan(g.plan, g.actor)
        manager._boot = lambda: None
        before = g.journal.host_read()
        with pytest.raises(GPUCurrentError):
            parent.OriginalGPUParentStop(g, manager)
        assert g.journal.host_read() == before
