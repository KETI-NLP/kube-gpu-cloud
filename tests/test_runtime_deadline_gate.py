"""Native typed readback + original custody linkage, not actual pilot authority."""

import hashlib
from dataclasses import replace
from datetime import timedelta

import pytest
import test_runtime_allocation_head as head_fixture
import test_systemd_deadline as deadline_fixture
from gpu_platform_agent.runtime_deadline_gate import RuntimeDeadlineError, RuntimeDeadlineGate
from gpu_platform_agent.systemd_deadline import DeadlinePlan
from test_workload_compiler import NOW

elf = deadline_fixture.elf
target = deadline_fixture.target
native_setup = deadline_fixture.native_setup
native = deadline_fixture.setup
setup = head_fixture.setup
integration = head_fixture.integration


@pytest.fixture
def gate(native):
    _, reader, values, calls, root, timer, stop = native
    old = reader.plan
    with open("/usr/bin/sleep", "rb") as stream:
        plan = DeadlinePlan(old.target, hashlib.sha256(stream.read()).hexdigest())
    reader.plan = plan
    values[(root, "Unit", "Id")]["data"] = plan.service
    values[(timer, "Unit", "Id")]["data"] = plan.timer
    values[(root, "Service", "ControlGroup")]["data"] = "/system.slice/" + plan.service
    values[(root, "Service", "ExecStart")]["data"][0][1] = plan.anchor_command
    values[(timer, "Timer", "Unit")]["data"] = plan.stop_service
    values[(timer, "Timer", "WakeSystem")]["data"] = True
    values[(stop, "Service", "ExecStart")]["data"][0][1] = plan.stop_command
    old_run = reader.run
    aliases = {
        plan.service: old.service,
        plan.timer: old.timer,
        plan.stop_service: old.stop_service,
    }

    def run(args):
        if args[4] == "call":
            args = [*args[:-1], aliases[args[-1]]]
        return old_run(args)

    reader.run = run
    clock = [NOW]
    gate = RuntimeDeadlineGate(
        reader, service_invocation="01" * 16, timer_invocation="02" * 16, clock=lambda: clock[0]
    )
    return gate, reader, values, calls, root, timer, stop, clock


def test_read_only_production_metadata_is_not_independent_deadline_or_GPU_grant(gate):
    result = gate[0].inspect(gate[1].plan.target)
    assert result["native_metadata_matches"] and result["production_OS_timer_metadata_current"]
    assert all(
        result[k] is False
        for k in (
            "independent_deadline_verified",
            "allocation_authority_verified",
            "physical_release_verified",
            "settlement_authorized",
        )
    )
    assert all(args[4] in {"call", "get-property"} for args in gate[3])


@pytest.mark.parametrize("mode", ["timer", "service", "wake", "unit", "boot", "anchor"])
def test_original_native_invocation_timer_boot_and_anchor_changes_reject(gate, mode):
    g, reader, values, _, root, timer, _, _ = gate
    if mode == "timer":
        values[(timer, "Unit", "InvocationID")]["data"] = [3] * 16
    elif mode == "service":
        values[(root, "Unit", "InvocationID")]["data"] = [4] * 16
    elif mode == "wake":
        values[(timer, "Timer", "WakeSystem")]["data"] = False
    elif mode == "unit":
        values[(timer, "Timer", "Unit")]["data"] = "foreign.service"
    elif mode == "boot":
        reader.boot = lambda: "aaaaaaaa-aaaa-4aaa-aaaa-aaaaaaaaaaaa"
    else:
        reader.plan = replace(reader.plan, anchor_sha256="f" * 64)
    with pytest.raises(RuntimeDeadlineError, match="^RuntimeNativeDeadlineRejected$"):
        g.inspect(reader.plan.target)


@pytest.mark.parametrize(
    "pins",
    [
        ("0" * 32, "02" * 16),
        ("01" * 16, "01" * 16),
        ("private-value", "02" * 16),
        (True, "02" * 16),
        ("01" * 16, "g" * 32),
    ],
)
def test_retained_invocation_pins_must_be_exact_distinct_nonzero_hex(gate, pins):
    with pytest.raises(RuntimeDeadlineError):
        RuntimeDeadlineGate(
            gate[1], service_invocation=pins[0], timer_invocation=pins[1], clock=lambda: NOW
        )


def test_user_manager_diagnostic_cannot_be_production_launch_gate(native):
    with pytest.raises(RuntimeDeadlineError):
        RuntimeDeadlineGate(
            native[1], service_invocation="01" * 16, timer_invocation="02" * 16, clock=lambda: NOW
        )


@pytest.mark.parametrize("mode", ["late", "regression", "unavailable", "target"])
def test_slow_native_read_and_clock_or_target_change_cannot_rebase_start_window(gate, mode):
    g, reader, _, _, _, _, _, clock = gate
    original = reader.inspect
    target = reader.plan.target

    def inspect(*args, **kwargs):
        result = original(*args, **kwargs)
        if mode == "late":
            clock[0] = target.start_before
        elif mode == "regression":
            clock[0] -= timedelta(seconds=1)
        elif mode == "unavailable":
            raise OSError("private node credential must not be disclosed")
        return result

    reader.inspect = inspect
    if mode == "target":
        target = replace(target, allocation_sha256="f" * 64)
    with pytest.raises(RuntimeDeadlineError, match="^RuntimeNativeDeadlineRejected$"):
        g.inspect(target)


@pytest.mark.parametrize(
    "field,value",
    [
        ("independent_deadline_verified", True),
        ("production_OS_timer_metadata_current", 1),
        ("allocation_authority_verified", 0),
        ("physical_release_verified", True),
        ("settlement_authorized", True),
        ("deadline_us", True),
        ("target_sha256", "f" * 64),
        ("plan_sha256", "f" * 64),
        ("timer_invocation", "03" * 16),
        ("private_unknown", "not-public"),
    ],
)
def test_native_projection_is_closed_and_does_not_grant_authority(gate, field, value):
    original = gate[1].inspect
    gate[1].inspect = lambda *a, **kw: original(*a, **kw) | {field: value}
    with pytest.raises(RuntimeDeadlineError):
        gate[0].inspect(gate[1].plan.target)


@pytest.fixture
def connected(integration, gate):
    adapter, authority, *_ = integration
    g, reader, values, _, root, timer, stop, _ = gate
    old = reader.plan
    plan = replace(old, target=adapter.target)
    reader.plan = plan
    original = reader.run
    names = {plan.service: old.service, plan.timer: old.timer, plan.stop_service: old.stop_service}
    reader.run = lambda args: (
        original([*args[:-1], names[args[-1]]]) if args[4] == "call" else original(args)
    )
    values[(root, "Unit", "Id")]["data"] = plan.service
    values[(timer, "Unit", "Id")]["data"] = plan.timer
    values[(root, "Service", "ControlGroup")]["data"] = "/system.slice/" + plan.service
    values[(timer, "Timer", "Unit")]["data"] = plan.stop_service
    values[(stop, "Service", "ExecStart")]["data"][0][1] = plan.stop_command
    g = RuntimeDeadlineGate(
        reader, service_invocation="01" * 16, timer_invocation="02" * 16, clock=lambda: NOW
    )
    authority.native_deadline_gate = g
    return integration, g, reader, values, timer


def test_existing_custody_gets_four_native_reads_and_cannot_upgrade_provider_deadline(connected):
    integration, gate, *_ = connected
    calls = []
    original = gate.inspect
    gate.inspect = lambda target: (calls.append(target.sha256), original(target))[1]
    integration[2][0] = replace(integration[2][0], independent_deadline_current=False)
    with pytest.raises(head_fixture.guard.RuntimeGuardError):
        head_fixture.run(integration)
    assert len(calls) == 1 and not head_fixture.native_fixture.calls(integration[3])
    integration[2][0] = replace(integration[2][0], independent_deadline_current=True)
    calls.clear()
    assert head_fixture.run(integration)["native_invoked"]
    assert len(calls) == 4 and integration[4].calls.count("receipt") == 5


@pytest.mark.parametrize("phase", [1, 2, 3, 4])
def test_native_timer_loss_before_or_after_effect_preserves_dispatch_and_owned_recovery(
    connected, phase
):
    integration, g, reader, values, timer = connected
    original = reader.inspect
    calls = []

    def inspect(*args, **kw):
        calls.append(1)
        if len(calls) == phase:
            values[(timer, "Timer", "WakeSystem")]["data"] = False
        return original(*args, **kw)

    reader.inspect = inspect
    with pytest.raises(head_fixture.guard.RuntimeGuardError):
        head_fixture.run(integration)
    assert integration[1].journal.state()["sequence"] == (0 if phase == 1 else 1)
    assert head_fixture.native_fixture.calls(integration[3]) == (["create"] if phase == 4 else [])
    if phase != 1:
        count = len(calls)
        with pytest.raises(
            head_fixture.guard.RuntimeGuardError, match="^RuntimeGuardReconciliationRequired$"
        ):
            head_fixture.run(integration)
        assert len(calls) == count
        assert head_fixture.run(integration, "delete")["native_invoked"]
        assert len(calls) == count


@pytest.mark.parametrize(
    "field",
    [
        "permission_current",
        "ownership_current",
        "allocation_current",
        "independent_deadline_current",
        "launch_fenced",
    ],
)
def test_provider_rechecked_after_native_OS_IO(connected, field):
    integration, _, reader, *_ = connected
    original = reader.inspect

    def inspect(*args, **kw):
        result = original(*args, **kw)
        integration[2][0] = replace(integration[2][0], **{field: field == "launch_fenced"})
        return result

    reader.inspect = inspect
    with pytest.raises(head_fixture.guard.RuntimeGuardError):
        head_fixture.run(integration)
    assert not head_fixture.native_fixture.calls(integration[3])
    assert integration[1].journal.state()["sequence"] == 0


def test_source_age_is_checked_after_slow_native_OS_lookup(connected):
    integration, _, reader, *_ = connected
    clock = [NOW]
    integration[5].clock = lambda: clock[0]
    original = reader.inspect

    def inspect(*args, **kwargs):
        result = original(*args, **kwargs)
        clock[0] += timedelta(seconds=31)
        return result

    reader.inspect = inspect
    with pytest.raises(head_fixture.guard.RuntimeGuardError):
        head_fixture.run(integration)
    assert not head_fixture.native_fixture.calls(integration[3])
    assert integration[1].journal.state()["sequence"] == 0


def test_reopened_gate_retains_original_invocation_instead_of_rebasing_to_new_unit(gate):
    g, reader, values, _, _, timer, _, _ = gate
    values[(timer, "Unit", "InvocationID")]["data"] = [3] * 16
    reopened = RuntimeDeadlineGate(
        reader,
        service_invocation=g.service_invocation,
        timer_invocation=g.timer_invocation,
        clock=lambda: NOW,
    )
    with pytest.raises(RuntimeDeadlineError):
        reopened.inspect(reader.plan.target)
