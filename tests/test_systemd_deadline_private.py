"""Real journal/OS codec; explicit TEST PID1 unit/job ports, no host/GPU grant."""

import ctypes as c
import socket
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
import test_runtime_gpu_deadline_kernel as f
from gpu_platform_agent import systemd_deadline_private as w
from gpu_platform_agent import systemd_private_manager as m
from gpu_platform_agent.systemd_deadline_install import DeadlineInstallError
from gpu_platform_evidence import digest
from test_systemd_private_manager import codec as codec
from test_systemd_private_manager import live_codec_pair
from test_workload_compiler import NOW

target = f.target
setup = f.setup


def test_closed_original_plan_start_and_auxiliary_helper_jobs_precede_existing_receipts(setup):
    s, plan = setup, setup["plan"]
    f.install(s)
    bus = s["manager"].bus
    assert [method for method, _ in bus.calls] == [
        "Subscribe",
        "StartTransientUnit",
        "Subscribe",
        "StartTransientUnit",
    ]
    starts = [args for method, args in bus.calls if method == "StartTransientUnit"]
    assert starts == [list(w.start_properties(plan, role, NOW)) for role in ("anchor", "timer")]
    anchor = dict((name, (sig, value)) for name, sig, value in starts[0][1])
    assert anchor["ExecStart"] == ("a(sasb)", [["/usr/bin/env", plan.anchor_command, False]])
    assert anchor["Slice"] == ("s", plan.parent_unit)
    timer = dict((name, (sig, value)) for name, sig, value in starts[1][1])
    assert "Unit" not in timer  # Read-only; not an actual transient setter.
    assert plan.timer.removesuffix(".timer") == plan.stop_service.removesuffix(".service")
    assert timer["TimersCalendar"] == ("a(ss)", [["OnCalendar", plan.calendar]])
    assert starts[1][2][0][0] == plan.stop_service
    assert all(watch.closed for watch in bus.watches) and bus.job_watch is None
    assert not s["authority"].journal.state()["accounting_eligible"]


@pytest.mark.parametrize(
    "result", ["canceled", "timeout", "failed", "dependency", "skipped", "missing"]
)
def test_accepted_job_is_not_success_and_restart_never_reissues_original_unknown(setup, result):
    s = setup
    bus = s["manager"].bus
    bus.result = result
    with pytest.raises(DeadlineInstallError):
        s["installer"].install("anchor")
    entry = s["authority"].journal.state()["operations"]["deadline-anchor"]
    assert entry["exit_code"] is None and entry["invocations"] == {}
    assert len(s["unit_calls"]) == 1
    assert bus.job_watch is None and all(watch.closed for watch in bus.watches)
    history = s["authority"].journal.bundle()
    restarted = f.reopen(s)
    bus.result = "done"
    with pytest.raises(DeadlineInstallError, match="Unresolved"):
        restarted.install("anchor")
    assert s["authority"].journal.bundle() == history and len(s["unit_calls"]) == 1


def test_effect_reply_loss_is_retained_unknown_not_recovered_by_unit_name(setup):
    s = setup
    s["manager"].bus.loss = True
    with pytest.raises(DeadlineInstallError):
        s["installer"].install("anchor")
    assert s["plan"].service in s["active"] and len(s["unit_calls"]) == 1
    history = s["authority"].journal.bundle()
    with pytest.raises(DeadlineInstallError, match="Unresolved"):
        f.reopen(s).install("anchor")
    assert s["authority"].journal.bundle() == history


@pytest.mark.parametrize("field", ["id", "job", "unit"])
def test_other_job_or_unit_cannot_complete_original_accepted_job(setup, field, monkeypatch):
    s = setup
    from runtime_private_deadline_fixture import TestJobWatch

    original = TestJobWatch.result

    def wrong(self, job, **kwargs):
        result = original(self, job, **kwargs)
        result[field] = {
            "id": 124,
            "job": "/org/freedesktop/systemd1/job/124",
            "unit": "foreign.service",
        }[field]
        return result

    monkeypatch.setattr(TestJobWatch, "result", wrong)
    with pytest.raises(DeadlineInstallError):
        s["installer"].install("anchor")
    assert s["authority"].journal.state()["operations"]["deadline-anchor"]["exit_code"] is None


def test_original_job_watch_replacement_during_job_io_cannot_complete_dispatch(setup):
    s, bus = setup, setup["manager"].bus

    def changed(method):
        if method == "JobRemoved":
            bus.job_watch = object()

    bus.hook = changed
    with pytest.raises(DeadlineInstallError):
        s["installer"].install("anchor")
    assert all(watch.closed for watch in bus.watches)
    assert s["authority"].journal.state()["operations"]["deadline-anchor"]["exit_code"] is None


@pytest.mark.parametrize("stage", ["Subscribe", "StartTransientUnit", "JobRemoved"])
def test_current_permission_revocation_around_original_job_preserves_unknown(setup, stage):
    s = setup

    def revoke(method):
        if method == stage:
            s["current"][0] = replace(s["current"][0], permission_current=False)

    s["manager"].bus.hook = revoke
    with pytest.raises(DeadlineInstallError):
        s["installer"].install("anchor")
    assert len(s["unit_calls"]) == (stage != "Subscribe")
    assert s["authority"].journal.state()["operations"]["deadline-anchor"]["exit_code"] is None
    assert not s["authority"].journal.state().get("deadline_anchor")


@pytest.mark.parametrize("changed", ["bus", "plan", "reader", "writer", "policy", "current-reader"])
def test_subscribe_slow_io_cannot_rebase_original_binding_before_effect(setup, changed):
    s = setup
    installer, bus = s["installer"], s["manager"].bus

    def drift(method):
        if method != "Subscribe":
            return
        if changed == "bus":
            s["manager"].bus = object()
        elif changed == "plan":
            installer.plan = replace(installer.plan, anchor_sha256="f" * 64)
        elif changed == "reader":
            installer.reader = object()
        elif changed == "writer":
            s["authority"].gpu_deadline_writer = object()
        elif changed == "policy":
            s["manager"].policy = replace(s["manager"].policy, library_sha256="f" * 64)
        else:
            s["authority"].current_reader = lambda *_: s["current"][0]

    bus.hook = drift
    with pytest.raises(DeadlineInstallError):
        installer.install("anchor")
    assert s["unit_calls"] == [] and bus.job_watch is None
    assert s["authority"].journal.state()["operations"]["deadline-anchor"]["exit_code"] is None


def test_durable_winner_cannot_supply_different_command_to_typed_port(setup):
    s, installer = setup, setup["installer"]
    command = installer.plan.commands(NOW)[0]
    with s["authority"].lease(s["target"], "deadline-anchor") as lease:
        installer._dispatch("deadline-anchor", command)
        assert s["authority"].journal.state()["operations"]["deadline-anchor"][
            "command_sha256"
        ] == digest(command)
        with pytest.raises(m.PrivateManagerError):
            installer.private_units.dispatch(lease, "anchor", ["/unapproved/exec"], commands_at=NOW)
    assert s["unit_calls"] == [] and s["manager"].bus.calls == []


def test_owned_stop_competition_and_restarted_receipt_do_not_repeat_job(setup):
    s = setup
    f.install(s)
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda _: s["installer"].stop("timer"), range(16)))
    assert sum(r["native_invoked"] for r in results) == 1
    assert [method for method, _ in s["manager"].bus.calls].count("StopUnit") == 1
    history = s["authority"].journal.bundle()
    assert not f.reopen(s).stop("timer")["native_invoked"]
    assert s["authority"].journal.bundle() == history


def test_original_invocation_replacement_during_subscribe_blocks_stop(setup):
    s = setup
    f.install(s)

    def replace_unit(method):
        if method == "Subscribe":
            s["values"][s["timer_path"], "Unit", "InvocationID"]["data"] = [9] * 16

    s["manager"].bus.hook = replace_unit
    with pytest.raises(DeadlineInstallError):
        s["installer"].stop("timer")
    assert len(s["unit_calls"]) == 2
    assert s["authority"].journal.state()["operations"]["deadline-stop-timer"]["exit_code"] is None


@pytest.mark.parametrize("loss", [False, True])
def test_optional_reset_is_same_original_failed_invocation_only_and_loss_stays_unknown(setup, loss):
    s = setup
    f.install(s)

    def failed_stop(command):
        if command[-2:] == ["stop", s["plan"].timer]:
            s["active"].add(s["plan"].timer)
            s["values"][s["timer_path"], "Unit", "ActiveState"]["data"] = "failed"

    def reset_loss(method):
        if loss and method == "ResetFailedUnit":
            raise OSError("TEST reset result lost")

    s["unit_hooks"][0], s["manager"].bus.hook = failed_stop, reset_loss
    if loss:
        with pytest.raises(DeadlineInstallError):
            s["installer"].stop("timer")
        history = s["authority"].journal.bundle()
        with pytest.raises(DeadlineInstallError, match="Unresolved"):
            f.reopen(s).stop("timer")
        assert s["authority"].journal.bundle() == history
    else:
        assert s["installer"].stop("timer")["native_invoked"]
    methods = [method for method, _ in s["manager"].bus.calls]
    assert methods.count("StopUnit") == methods.count("ResetFailedUnit") == 1


def decode_properties(bus, message, rows):
    bus._enter(message, "a", "(sv)")
    for name, signature, expected in rows:
        bus._enter(message, "r", "sv")
        assert bus._basic(message, "s") == name
        bus._enter(message, "v", signature)
        if signature in {"a(sasb)", "a(ss)"}:
            contents = "sasb" if signature == "a(sasb)" else "ss"
            bus._enter(message, "a", "(" + contents + ")")
            bus._enter(message, "r", contents)
            first = bus._basic(message, "s")
            if contents == "sasb":
                second = bus._array(message, "s", 32, lambda: bus._basic(message, "s"))
                actual = [[first, second, bus._basic(message, "b")]]
            else:
                actual = [[first, bus._basic(message, "s")]]
            bus._exit(message)
            bus._exit(message)
        else:
            actual = bus._basic(message, signature)
        assert actual == expected
        bus._exit(message)
        bus._exit(message)
    bus._exit(message)


@pytest.mark.parametrize("role", ["anchor", "timer"])
def test_actual_OS_codec_plan_exec_calendar_and_helper_aux_no_PID1_effect(codec, target, role):
    app = replace(f.cri.class_target(target), allocation_binding_profile=f.INTENT)
    plan = f.os_fixture(app, gpu_managed=True)["plan"]
    name, rows, aux = w.start_properties(plan, role, NOW)
    left, right = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    with left, right:
        bus, message = m._Bus(codec, left), c.c_void_p()
        try:
            assert (
                codec.sd_bus_message_new_method_call(
                    bus.bus,
                    c.byref(message),
                    m.DEST.encode(),
                    m.BASE.encode(),
                    (m.IFACE + "Manager").encode(),
                    b"StartTransientUnit",
                )
                >= 0
            )
            bus._transient_arguments(message, name, rows, aux)
            assert codec.sd_bus_message_get_signature(message, 1) == b"ssa(sv)a(sa(sv))"
            assert codec.sd_bus_message_seal(message, 1, 5_000_000) >= 0
            assert codec.sd_bus_message_rewind(message, 1) >= 0
            assert bus._basic(message, "s") == name and bus._basic(message, "s") == "fail"
            decode_properties(bus, message, rows)
            bus._enter(message, "a", "(sa(sv))")
            for unit, props in aux:
                bus._enter(message, "r", "sa(sv)")
                assert bus._basic(message, "s") == unit
                decode_properties(bus, message, props)
                bus._exit(message)
            bus._exit(message)
            assert codec.sd_bus_message_at_end(message, 1) > 0
        finally:
            if message.value is not None:
                codec.sd_bus_message_unref(message)
            bus.close()


@pytest.mark.parametrize("method,args", [("Subscribe", []), ("ResetFailedUnit", ["TEST.service"])])
def test_actual_private_codec_empty_reply_without_privileged_manager_effect(codec, method, args):
    with live_codec_pair(codec, signature="", value=None, variant=False) as (bus, calls):
        assert (
            bus.call(m.BASE, m.IFACE + "Manager", method, args, "", variant=False)
            == b'{"data":[],"type":""}'
        )
    assert calls[0][2] == method.encode()
