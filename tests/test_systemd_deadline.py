"""Typed native readback + failure tests; no live systemd mutations here."""

import hashlib
import json
from dataclasses import replace

import pytest
import test_scoped_runc as native_fixture
from gpu_platform_agent import systemd_deadline as d
from test_workload_compiler import NOW

elf = native_fixture.elf
target = native_fixture.target
native_setup = native_fixture.setup


@pytest.fixture
def setup(native_setup):
    target, _, _, _, _, _, binary = native_setup
    plan = d.DeadlinePlan(
        target, hashlib.sha256(binary.read_bytes()).hexdigest(), str(binary), True
    )

    def call(path, iface, prop, signature, value):
        return ((path, iface, prop), {"type": signature, "data": value})

    root, timer, stop = ["/org/freedesktop/systemd1/unit/" + n for n in ["root", "timer", "stop"]]
    values = dict(
        [
            call(root, "Unit", "Id", "s", plan.service),
            call(timer, "Unit", "Id", "s", plan.timer),
            call(root, "Unit", "InvocationID", "ay", [1] * 16),
            call(timer, "Unit", "InvocationID", "ay", [2] * 16),
            call(root, "Unit", "ActiveState", "s", "active"),
            call(root, "Unit", "SubState", "s", "running"),
            call(root, "Service", "KillMode", "s", "control-group"),
            call(root, "Service", "KillSignal", "i", 9),
            call(root, "Service", "SendSIGKILL", "b", True),
            call(root, "Service", "Restart", "s", "no"),
            call(root, "Service", "Type", "s", "exec"),
            call(root, "Service", "Delegate", "b", True),
            call(root, "Service", "TimeoutStopUSec", "t", 1000000),
            call(root, "Service", "RuntimeMaxUSec", "t", 10000000),
            call(root, "Service", "ControlGroup", "s", "/user.slice/" + plan.service),
            call(root, "Service", "MainPID", "u", 100),
            call(
                root,
                "Service",
                "ExecStart",
                "a(sasbttttuii)",
                [["/usr/bin/env", plan.anchor_command, False, 0, 0, 0, 0, 0, 0, 0]],
            ),
            call(timer, "Unit", "ActiveState", "s", "active"),
            call(timer, "Unit", "SubState", "s", "waiting"),
            call(timer, "Timer", "Unit", "s", plan.stop_service),
            call(timer, "Timer", "AccuracyUSec", "t", 1),
            call(timer, "Timer", "RandomizedDelayUSec", "t", 0),
            call(timer, "Timer", "Persistent", "b", True),
            call(timer, "Timer", "WakeSystem", "b", False),
            call(
                timer, "Timer", "NextElapseUSecRealtime", "t", d.usec(plan.target.binding.deadline)
            ),
            call(
                timer,
                "Timer",
                "TimersCalendar",
                "a(sst)",
                [["OnCalendar", plan.calendar, d.usec(plan.target.binding.deadline)]],
            ),
            call(
                stop,
                "Service",
                "ExecStart",
                "a(sasbttttuii)",
                [["/usr/bin/env", plan.stop_command, False, 0, 0, 0, 0, 0, 0, 0]],
            ),
            call(stop, "Service", "Type", "s", "oneshot"),
            call(stop, "Service", "Restart", "s", "no"),
            call(stop, "Service", "RemainAfterExit", "b", True),
            call(stop, "Service", "TimeoutStartUSec", "t", 5000000),
        ]
    )
    names = {plan.service: root, plan.timer: timer, plan.stop_service: stop}
    calls = []

    def run(args):
        calls.append(args)
        if args[4] == "call":
            return json.dumps({"type": "o", "data": [names[args[-1]]]}).encode()
        return json.dumps(values[(args[-3], args[-2].split(".")[-1], args[-1])]).encode()

    reader = d.SystemdDeadlineReader(plan, run=run, boot=lambda: target.boot_id)
    return plan, reader, values, calls, root, timer, stop


def inspect(setup, now=NOW):
    return setup[1].inspect("01" * 16, "02" * 16, now=now)


def test_diagnostic_readback_never_conveys_production_or_release_authority(setup):
    result = inspect(setup)
    assert result["native_metadata_matches"]
    assert all(
        result[k] is False
        for k in [
            "production_OS_timer_metadata_current",
            "independent_deadline_verified",
            "allocation_authority_verified",
            "physical_release_verified",
            "settlement_authorized",
        ]
    )
    assert all(args[4] in {"call", "get-property"} for args in setup[3])


def test_fixed_commands_absolute_calendar_whole_group_no_restart_or_caller_environment(setup):
    commands = setup[0].commands(NOW)
    root, timer = commands
    assert "--property=KillMode=control-group" in root and "--property=Restart=no" in root
    assert (
        "--on-calendar=" + setup[0].calendar in timer and "--timer-property=WakeSystem=no" in timer
    )
    assert (
        "--timer-property=AccuracySec=1us" in timer
        and "--timer-property=RandomizedDelaySec=0" in timer
    )
    assert root[-len(setup[0].anchor_command) :] == setup[0].anchor_command
    assert timer[-len(setup[0].stop_command) :] == setup[0].stop_command
    assert "--replace" not in root + timer and "-i" in root and "-i" in timer


@pytest.mark.parametrize(
    "interface,property,value",
    [
        ("Unit", "ActiveState", "inactive"),
        ("Unit", "SubState", "exited"),
        ("Unit", "InvocationID", [3] * 16),
        ("Service", "KillMode", "process"),
        ("Service", "KillSignal", 15),
        ("Service", "SendSIGKILL", False),
        ("Service", "Restart", "always"),
        ("Service", "Type", "simple"),
        ("Service", "Delegate", False),
        ("Service", "RuntimeMaxUSec", 2**63 - 1),
        ("Service", "TimeoutStopUSec", 1000001),
        ("Service", "RuntimeMaxUSec", 2**64 - 1),
        ("Service", "MainPID", 0),
        ("Service", "ControlGroup", "/user.slice/foreign.service"),
        (
            "Service",
            "ExecStart",
            [["/usr/bin/env", ["private different binary"], False, 0, 0, 0, 0, 0, 0, 0]],
        ),
    ],
)
def test_guardian_change_denies_currentness(setup, interface, property, value):
    setup[2][(setup[4], interface, property)]["data"] = value
    with pytest.raises(d.DeadlineError, match="^SystemdDeadlineRejected$"):
        inspect(setup)


@pytest.mark.parametrize(
    "interface,property,value",
    [
        ("Unit", "ActiveState", "inactive"),
        ("Unit", "SubState", "elapsed"),
        ("Unit", "InvocationID", [4] * 16),
        ("Timer", "Unit", "foreign.service"),
        ("Timer", "AccuracyUSec", 60000000),
        ("Timer", "RandomizedDelayUSec", 1),
        ("Timer", "Persistent", False),
        ("Timer", "WakeSystem", True),
        ("Timer", "NextElapseUSecRealtime", 0),
        ("Timer", "TimersCalendar", [["OnCalendar", "*-*-* 12:00:00 UTC", 0]]),
    ],
)
def test_timer_change_denies_currentness(setup, interface, property, value):
    setup[2][(setup[5], interface, property)]["data"] = value
    with pytest.raises(d.DeadlineError):
        inspect(setup)


@pytest.mark.parametrize(
    "property,value",
    [
        ("Type", "simple"),
        ("Restart", "always"),
        ("RemainAfterExit", False),
        ("TimeoutStartUSec", 5000001),
        (
            "ExecStart",
            [["/bin/sh", ["/bin/sh", "-c", "private input"], False, 0, 0, 0, 0, 0, 0, 0]],
        ),
    ],
)
def test_stop_helper_semantics_must_match(setup, property, value):
    setup[2][(setup[6], "Service", property)]["data"] = value
    with pytest.raises(d.DeadlineError):
        inspect(setup)


@pytest.mark.parametrize(
    "signature,data",
    [
        ("b", "true"),
        ("b", 1),
        ("t", True),
        ("t", -1),
        ("t", 2**64),
        ("u", 2**32),
        ("i", 2**31),
        ("i", -(2**31) - 1),
        ("s", None),
        ("ay", [0] * 15),
        ("ay", [False] * 16),
        ("ay", [256] * 16),
        ("o", ["/foreign/object"]),
    ],
)
def test_typed_transport_is_strict_not_coerced(signature, data):
    with pytest.raises(ValueError):
        d.typed(json.dumps({"type": signature, "data": data}).encode(), signature)


@pytest.mark.parametrize(
    "raw",
    [
        b'{"type":"b","type":"b","data":true}',
        b'{"type":"b","data":NaN}',
        b'{"type":"b","data":true,"private":"extra"}',
        b"[]",
        b"{}",
        b"x",
        pytest.param(b"x" * 65537, id="oversized"),
    ],
)
def test_bad_transport_rejected(raw):
    with pytest.raises(ValueError):
        d.typed(raw, "b")


def test_original_deadline_and_start_window_not_extended_by_restart(setup):
    with pytest.raises(d.DeadlineError):
        inspect(setup, now=setup[0].target.binding.deadline)
    with pytest.raises(d.DeadlineError):
        setup[0].commands(setup[0].target.start_before)
    assert replace(setup[0]).calendar == setup[0].calendar


def test_boot_change_between_reads_denied(setup):
    boot = iter([setup[0].target.boot_id, "00000000-0000-0000-0000-000000000000"])
    setup[1].boot = lambda: next(boot)
    with pytest.raises(d.DeadlineError):
        inspect(setup)


def test_missing_unit_is_unknown_not_physical_release(setup):
    def fail(args):
        raise OSError("private socket credential detail")

    setup[1].run = fail
    with pytest.raises(d.DeadlineError, match="^SystemdDeadlineRejected$"):
        inspect(setup)


def test_generation_has_different_units_and_no_alias_to_prior_timer(setup):
    new = replace(setup[0], target=replace(setup[0].target, generation=2))
    assert {new.service, new.stop_service, new.timer}.isdisjoint(
        {setup[0].service, setup[0].stop_service, setup[0].timer}
    )


def test_nested_target_metadata_detached(setup):
    original = setup[0].target.binding.model_dump_json()
    plan = replace(setup[0])
    assert plan.target.binding.model_dump_json() == original
    assert plan.target.binding is not setup[0].target.binding


def test_calendar_extra_schedule_or_periodicity_rejected_even_same_next_deadline(setup):
    setup[2][(setup[5], "Timer", "TimersCalendar")]["data"][0][1] = "*-*-* 12:00:00 UTC"
    with pytest.raises(d.DeadlineError):
        inspect(setup)


@pytest.mark.parametrize("unit", ["service", "timer"])
def test_unit_replaced_during_readback_rejected(setup, unit):
    original = setup[1].run
    path = setup[4] if unit == "service" else setup[5]
    seen = 0

    def race(args):
        nonlocal seen
        if args[-1] == "InvocationID" and args[-3] == path:
            seen += 1
            if seen == 2:
                return json.dumps({"type": "ay", "data": [3] * 16}).encode()
        return original(args)

    setup[1].run = race
    with pytest.raises(d.DeadlineError):
        inspect(setup)


@pytest.mark.parametrize(
    "property,index,value",
    [
        ("TimersCalendar", 2, True),
        ("TimersCalendar", 2, -1),
        ("ExecStart", 2, 0),
        ("ExecStart", 3, True),
        ("ExecStart", 7, -1),
        ("ExecStart", 8, 2**31),
        ("ExecStart", 1, [False]),
    ],
)
def test_nested_typed_rows_not_coerced(setup, property, index, value):
    path, interface = (setup[5], "Timer") if property == "TimersCalendar" else (setup[4], "Service")
    setup[2][(path, interface, property)]["data"][0][index] = value
    with pytest.raises(d.DeadlineError):
        inspect(setup)


def test_production_plan_cannot_accept_diagnostic_anchor(setup):
    with pytest.raises(d.DeadlineError):
        replace(setup[0], diagnostic=False)


def test_negative_i32_transport_is_signed():
    assert d.typed(b'{"type":"i","data":-1}', "i") == -1


def test_original_anchor_changed_before_inspect_rejected(setup):
    with open(setup[0].anchor, "ab") as file:
        file.write(b"changed")
    with pytest.raises(d.DeadlineError):
        inspect(setup)
