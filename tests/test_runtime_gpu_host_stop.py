"""Existing S1/OS codec: PID1/root/unit stop/JobRemoved positives are TEST.

No actual host scope stop, GPU/fence/physical return/settlement or parent removal.
"""

import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_gpu_host_stop as stop
from gpu_platform_agent import systemd_host_jobs as jobs
from gpu_platform_agent import systemd_private_manager as m
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_gpu_host_plan import (
    PROFILE,
    TERM_PROFILE,
    GPUHostRecoveryPlan,
    from_record,
)
from gpu_platform_evidence import canonical, digest
from test_runtime_gpu_host_install import case as case
from test_runtime_gpu_host_install import codec as codec
from test_runtime_gpu_host_install import host as host
from test_runtime_gpu_host_install import installed as installed
from test_runtime_gpu_host_install import target as target


@pytest.fixture
def recovery(host, monkeypatch):
    h = host
    h.owner.install("parent")
    h.owner.install("creator")
    operator = replace(h.plan.controller, start_ticks=909, cgroup="/TEST-external-recovery")
    controls = dict(
        operator=operator,
        dispatched=0,
        subscribed=0,
        reply_loss=False,
        result_loss=False,
        result="done",
        job="/org/freedesktop/systemd1/job/900",
        missing=False,
    )
    base = m._Bus

    class Bus(base):
        def call(self, path, interface, method, arguments, signature, *, variant):
            if method == "Subscribe":
                assert signature == "" and not arguments and not variant
                controls["subscribed"] += 1
                return canonical({"type": "", "data": []})
            if method == "StopUnit":
                assert (
                    arguments == [h.plan.creator_unit, "fail"] and signature == "o" and not variant
                )
                assert controls["subscribed"] == 1
                assert h.journal.host_status()["operations"]["creator_stop"]["response"] is None
                controls["dispatched"] += 1
                if controls["reply_loss"]:
                    raise OSError("TEST accepted stop reply lost")
                return canonical({"type": "o", "data": [controls["job"]]})
            if method == "GetUnit" and controls["missing"] and arguments == [h.plan.creator_unit]:
                raise m._MissingUnit()
            return super().call(path, interface, method, arguments, signature, variant=variant)

    class Watch:
        def __init__(self, bus, unit):
            self.unit = unit
            self.bus = bus
            bus.call(m.BASE, m.IFACE + "Manager", "Subscribe", [], "", variant=False)

        def result(self, job, *, timeout, current):
            current()
            assert timeout > 0 and job == controls["job"]
            if controls["result_loss"]:
                raise TimeoutError("TEST missing original JobRemoved")
            return dict(id=900, job=job, unit=self.unit, result=controls["result"])

        def close(self):
            pass

    monkeypatch.setattr(m, "_Bus", Bus)
    monkeypatch.setattr(jobs, "HostJobWatch", Watch)
    monkeypatch.setattr(
        ShimIdentity,
        "inspect_kernel",
        lambda pid: h.s.original if pid == 1 else controls["operator"],
    )
    monkeypatch.setattr(m, "thread_namespaces", lambda: operator.namespaces)
    plan = GPUHostRecoveryPlan(h.plan, operator)
    manager = m.PrivateSystemdManager(plan, h.s.policy)
    owner = stop.OriginalGPUHostStop(h.journal, manager)
    try:
        yield SimpleNamespace(host=h, plan=plan, manager=manager, owner=owner, controls=controls)
    finally:
        owner.close()
        manager.close()


def test_whole_original_owner_loss_recorded_scope_stop_same_S1_not_GPU_authority(
    recovery, monkeypatch
):
    s = recovery
    monkeypatch.setattr(
        s.host.owner, "_current", lambda: pytest.fail("lost original owner required")
    )
    before = s.host.journal.host_status()["event_head"]
    result = s.owner.stop()
    assert result["creator_stop_job_done"] and s.controls["dispatched"] == 1
    assert all(
        result[k] is False
        for k in (
            "parent_stopped",
            "allocation_authority_verified",
            "physical_release_verified",
            "settlement_authorized",
        )
    )
    assert s.host.journal.host_status()["event_head"] != before
    assert s.owner.stop()["stop_dispatched"] is False and s.controls["dispatched"] == 1
    assert s.host.journal.durable_status()["host_installation_pending"]
    s.controls["missing"] = True  # GC/absence not needed to prove the observed exact job result.
    fresh = stop.OriginalGPUHostStop(s.host.journal, s.manager)
    try:
        assert fresh.stop()["creator_stop_job_done"]
    finally:
        fresh.close()


def test_private_parent_stop_same_original_stream_exact_unit_no_creator_stop(recovery, monkeypatch):
    s = recovery
    bus = s.manager.bus
    original = bus.call
    calls = []

    def call(path, interface, method, arguments, signature, *, variant):
        if method == "StopUnit":
            assert arguments == [s.host.plan.parent_unit, "fail"]
            assert signature == "o" and not variant
            calls.append(tuple(arguments))
            return canonical(dict(type="o", data=[s.controls["job"]]))
        return original(path, interface, method, arguments, signature, variant=variant)

    monkeypatch.setattr(bus, "call", call)
    s.manager._watch_gpu_host_stop(role="parent")
    assert s.manager.host_watch.unit == s.host.plan.parent_unit
    job = s.manager._stop_gpu_host_parent()
    assert s.manager._gpu_host_stop_result(job, timeout=5)["unit"] == s.host.plan.parent_unit
    assert calls == [(s.host.plan.parent_unit, "fail")]
    with pytest.raises(ValueError):
        s.manager._stop_gpu_host_parent()
    with pytest.raises(ValueError):
        s.manager._stop_gpu_host_creator()
    with pytest.raises(ValueError):
        s.manager._watch_gpu_host_stop(role="creator")
    assert len(calls) == 1


def test_host_plan_v1_historical_bytes_and_v2_TERM_policy_are_distinct(host):
    legacy = replace(host.plan, termination_profile="legacy")
    record = legacy.record()
    assert record["profile"] == PROFILE and "termination_profile" not in record
    assert from_record(record).record() == record and digest(record) == legacy.sha256
    assert legacy.description("creator") == PROFILE + ":" + legacy.sha256 + ":creator"
    assert legacy.properties("creator") == [
        ("Description", "s", legacy.description("creator")),
        ("Slice", "s", legacy.parent_unit),
        ("Delegate", "b", True),
        ("PIDs", "au", [legacy.controller.pid]),
    ]
    current = host.plan.record()
    assert (
        current["profile"] == TERM_PROFILE
        and current["termination_profile"] == "creator-term-only-v1"
    )
    assert from_record(current).record() == current
    assert host.plan.sha256 != legacy.sha256 and host.plan.creator_unit != legacy.creator_unit
    assert host.plan.properties("creator")[-4:] == [
        ("KillMode", "s", "control-group"),
        ("KillSignal", "i", 15),
        ("SendSIGKILL", "b", False),
        ("TimeoutStopUSec", "t", 5_000_000),
    ]


@pytest.mark.parametrize("mutation", ["downgrade", "missing", "extra", "foreign"])
def test_host_plan_termination_profile_closed_versioned_shape(host, mutation):
    record = host.plan.record()
    if mutation == "downgrade":
        record["profile"] = PROFILE
    elif mutation == "missing":
        del record["termination_profile"]
    elif mutation == "extra":
        record["additional"] = True
    else:
        record["termination_profile"] = "SIGKILL"
    with pytest.raises(ValueError):
        from_record(record)


def test_stop_replay_operator_shape_and_phase_order_still_validated(recovery):
    s = recovery
    journal = s.host.journal
    plan, actor = s.host.plan.record(), json.loads(canonical(asdict(s.plan.controller)))
    before = journal.host_status()["event_head"]
    for phase, answer in [
        ("HostCreatorStopJob", {"job": s.controls["job"]}),
        (
            "HostCreatorStopResult",
            dict(id=900, job=s.controls["job"], unit=s.host.plan.creator_unit, result="done"),
        ),
    ]:
        with pytest.raises(ValueError):
            journal.host_creator_stop_event(plan, actor, phase, answer)
        assert journal.host_status()["event_head"] == before
    assert s.owner.stop()["creator_stop_job_done"]
    with pytest.raises(ValueError):
        journal.host_creator_stop_event(plan, {**actor, "uid": 1000}, "HostCreatorStopIntent")
    with pytest.raises(ValueError):
        journal.host_creator_stop_event(
            plan, actor, "HostCreatorStopJob", {"job": "/org/freedesktop/systemd1/job/901"}
        )
    with pytest.raises(ValueError):
        journal.host_creator_stop_event(
            plan,
            actor,
            "HostCreatorStopResult",
            dict(id=900, job=s.controls["job"], unit=s.host.plan.creator_unit, result="failed"),
        )


def test_creator_job_done_never_clears_prior_daemon_Unknown(recovery):
    s = recovery
    # Existing daemon request remains independently unresolved in the SAME S1.
    # TEST canonical request only; no daemon is launched or discovered here.
    request = dict(
        binary="/TEST/bin/containerd",
        binary_sha256="1" * 64,
        config="/TEST/runtime.toml",
        config_sha256="2" * 64,
        prefix="/TEST",
        prefix_pin=dict(device=1, inode=1, owner=0, mode=0o40700),
        timeout=5,
        execution_profile="metadata-only-v1",
    )
    s.host.journal.host_daemon_event(s.host.plan.record(), request, "HostDaemonIntent")
    assert s.owner.stop()["creator_stop_job_done"]
    assert s.host.journal.durable_status()["unknown_request_outcome"]


def test_private_CLI_replaced_same_bytes_S1_not_adopted_before_host_effect(
    recovery, monkeypatch, capsys
):
    import gpu_platform_agent.nri_s1_pilot_admission as admission
    import gpu_platform_agent.runtime_gpu_host_runtime as runtime

    h = recovery.host
    value = {
        "journal": dict(
            directory=str(h.directory), registered=h.registered, items=h.items, attempt_id=h.attempt
        ),
        "manager": {},
        "daemon": {},
    }
    monkeypatch.setattr(admission, "_private_json", lambda *args: value)
    monkeypatch.setattr(
        runtime, "_configured", lambda *args, **kwargs: (h.journal, None, None, None)
    )
    original_close = h.journal.close
    path = h.directory / "s1-install.sqlite"
    moved = h.directory / "retained-original.sqlite"

    def replace_after_read():
        original_close()
        if not moved.exists():
            path.rename(moved)
            path.write_bytes(moved.read_bytes())
            path.chmod(0o600)

    monkeypatch.setattr(h.journal, "close", replace_after_read)
    assert stop.main(["--stop-creator", "/TEST/private.json"]) == 1
    assert capsys.readouterr().out == "" and recovery.controls["dispatched"] == 0
    assert path.read_bytes() == moved.read_bytes() and path.stat().st_ino != moved.stat().st_ino


@pytest.mark.parametrize("phase", sorted(stop.PHASES))
@pytest.mark.parametrize("durable", [False, True])
def test_stop_record_reply_loss_original_context_only_no_repeat_or_adoption(
    recovery, monkeypatch, phase, durable
):
    s = recovery
    record = s.host.journal.host_creator_stop_event

    def lost(plan, operator, step, answer=None):
        if step == phase:
            if durable:
                record(plan, operator, step, answer)
            raise OSError("TEST record reply lost")
        return record(plan, operator, step, answer)

    with monkeypatch.context() as patch:
        patch.setattr(s.host.journal, "host_creator_stop_event", lost)
        with pytest.raises(OSError):
            s.owner.stop()
    assert s.controls["dispatched"] == (0 if phase == "HostCreatorStopIntent" else 1)
    if phase == "HostCreatorStopIntent":
        if durable:
            with pytest.raises(ValueError):
                s.owner.stop()
        else:
            assert s.owner.stop()["creator_stop_job_done"]
    else:
        assert s.owner.stop()["creator_stop_job_done"]
        assert s.controls["dispatched"] == 1


def test_accepted_stop_reply_loss_matching_signal_or_404_never_known(recovery):
    s = recovery
    s.controls["reply_loss"] = True
    with pytest.raises(OSError):
        s.owner.stop()
    s.controls["missing"] = True
    for owner in (s.owner, stop.OriginalGPUHostStop(s.host.journal, s.manager)):
        try:
            with pytest.raises(ValueError):
                owner.stop()
        finally:
            if owner is not s.owner:
                owner.close()
    assert (
        s.controls["dispatched"] == 1 and s.host.journal.durable_status()["unknown_request_outcome"]
    )


def test_timeout_retains_Unknown_original_subscription_later_result_no_resignal(recovery):
    s = recovery
    s.controls["result_loss"] = True
    with pytest.raises(TimeoutError):
        s.owner.stop()
    fresh = stop.OriginalGPUHostStop(s.host.journal, s.manager)
    try:
        with pytest.raises(ValueError):
            fresh.stop()
    finally:
        fresh.close()
    assert s.host.journal.durable_status()["unknown_request_outcome"]
    s.controls["result_loss"] = False
    assert s.owner.stop()["creator_stop_job_done"] and s.controls["dispatched"] == 1


@pytest.mark.parametrize("result", sorted(jobs.RESULTS - {"done"}))
def test_negative_job_terminal_is_not_success_or_return_and_never_retry(recovery, result):
    s = recovery
    s.controls["result"] = result
    outcome = s.owner.stop()
    assert outcome["creator_stop_job_terminal"] and not outcome["creator_stop_job_done"]
    assert outcome["physical_release_verified"] is False
    assert s.owner.stop()["job"] == outcome["job"] and s.controls["dispatched"] == 1


@pytest.mark.parametrize(
    "prop,kind,value",
    [
        ("InvocationID", "ay", [9] * 16),
        ("Description", "s", "foreign"),
        ("ControlGroup", "s", "/foreign"),
        ("KillMode", "s", "process"),
        ("KillSignal", "i", 9),
        ("SendSIGKILL", "b", True),
        ("TimeoutStopUSec", "t", 9),
    ],
)
def test_exact_generation_and_no_SIGKILL_policy_required_before_intent(recovery, prop, kind, value):
    s = recovery
    path = s.host.s.paths[s.host.plan.creator_unit]
    interface = "Unit" if prop in {"InvocationID", "Description"} else "Scope"
    s.host.s.values[path, interface, prop] = dict(type=kind, data=value)
    with pytest.raises(ValueError):
        s.owner.stop()
    assert (
        s.controls["dispatched"] == 0
        and "creator_stop" not in s.host.journal.host_status()["operations"]
    )


def test_current_revocation_after_durable_intent_no_unit_stop(recovery, monkeypatch):
    s = recovery
    record = s.host.journal.host_creator_stop_event

    def revoke(*args):
        result = record(*args)
        s.controls["operator"] = replace(s.plan.controller, start_ticks=888)
        return result

    monkeypatch.setattr(s.host.journal, "host_creator_stop_event", revoke)
    with pytest.raises(ValueError):
        s.owner.stop()
    assert s.controls["dispatched"] == 0
    assert s.host.journal.durable_status()["unknown_request_outcome"]


def test_same_S1_32_cleanup_intent_writers_one_winner_and_readonly_reopen(recovery):
    s = recovery
    actor = json.loads(canonical(asdict(s.plan.controller)))
    h = s.host

    def writer(_):
        journal = S1InstallJournal(h.directory, h.registered, h.items, h.attempt)
        try:
            return journal.host_creator_stop_event(h.plan.record(), actor, "HostCreatorStopIntent")
        finally:
            journal.close()

    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(writer, range(32)))
    assert results.count("IntentDurable") == 1 and results.count("UnknownRequestOutcome") == 31
    reader = S1InstallJournal(h.directory, h.registered, h.items, h.attempt, read_only=True)
    try:
        assert reader.host_status() == h.journal.host_status()
        with pytest.raises(ValueError, match="ReadOnly"):
            reader.host_creator_stop_event(h.plan.record(), actor, "HostCreatorStopIntent")
    finally:
        reader.close()
    with pytest.raises(ValueError):
        h.owner.install("creator")  # Deny-only marker; not an independent fence proof.
    assert s.controls["dispatched"] == 0


@pytest.mark.parametrize("cgroup", ["parent", "creator"])
def test_cleanup_actor_cannot_be_inside_target_and_stop_self(host, cgroup):
    actor = replace(host.plan.controller, cgroup=host.plan.group(cgroup))
    with pytest.raises(ValueError):
        GPUHostRecoveryPlan(host.plan, actor)


def test_recovery_port_never_start_or_arbitrary_parent_stop(recovery):
    s = recovery
    with pytest.raises(ValueError):
        s.manager._start_gpu_host_unit("parent")
    assert s.controls["dispatched"] == 0


def test_closed_operator_module_help_invalid_args_no_private_input(monkeypatch, capsys):
    from gpu_platform_agent import nri_s1_pilot_admission

    monkeypatch.setattr(
        nri_s1_pilot_admission, "_private_json", lambda *_: pytest.fail("private input")
    )
    assert (
        stop.main(["--help"]) == 0 and "no parent/GPU return/settlement" in capsys.readouterr().out
    )
    assert stop.main(["--stop-parent", "TEST"]) == 1
