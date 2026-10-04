"""Existing signed dispatch custody + TEST-ONLY OS/permission, no live units."""

import copy
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta

import pytest
import test_runtime_deadline_gate as gate_fixture
import test_systemd_deadline as fixture
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from gpu_platform_agent.scoped_runtime_guard import CurrentRuntime
from gpu_platform_agent.systemd_deadline_install import (
    DeadlineInstallError,
    SystemdDeadlineInstaller,
)
from gpu_platform_evidence import digest, generate
from gpu_platform_evidence import runtime_dispatch as contract
from gpu_platform_evidence.node_observation import public_key
from test_workload_compiler import NOW

elf = fixture.elf
target = fixture.target
native_setup = fixture.native_setup
native = fixture.setup
prod = gate_fixture.gate


def test_developer_probe_private_key_and_same_empty_journal_reopen(native, tmp_path, monkeypatch):
    import systemd_deadline_cpu_probe as probe

    directory = tmp_path / "private-probe"
    directory.mkdir(mode=0o700)
    monkeypatch.setattr(probe, "run", lambda _args: pytest.fail("no native commands"))
    installer, authority = probe.installer_at(directory, native[1], create=True)
    before = authority.journal.bundle()
    assert len(probe.private_read(directory / "install.key", 32)) == 32
    assert installer.plan.diagnostic
    authority.close()
    restarted, retained = probe.installer_at(directory, native[1], create=False)
    try:
        assert retained.journal.bundle() == before
        assert restarted.plan.sha256 == installer.plan.sha256
        with retained.lease(native[0].target, "state") as lease:
            current = lease.current()
        assert not current.allocation_current and not current.independent_deadline_current
        assert not current.source_current and current.launch_fenced
    finally:
        retained.close()


@pytest.mark.parametrize("kind", ["public", "symlink"])
def test_developer_probe_nonprivate_directory_rejected_before_key_or_journal(
    native, tmp_path, kind
):
    import systemd_deadline_cpu_probe as probe

    directory = tmp_path / "private-probe"
    directory.mkdir(mode=0o700)
    if kind == "public":
        directory.chmod(0o755)
    else:
        link = tmp_path / "linked-probe"
        link.symlink_to(directory, target_is_directory=True)
        directory = link
    with pytest.raises(RuntimeError, match="^PrivateInstallerProbeDirectoryRequired$"):
        probe.installer_at(directory, native[1], create=True)
    assert not (directory / "install.key").exists()
    assert not (directory / "install-journal").exists()


@pytest.fixture
def setup(native, native_setup, tmp_path):
    plan, reader, values, _, _, _, helper = native
    state = [
        CurrentRuntime(plan.target.sha256, plan.target.scope, True, True, False, False, False, True)
    ]
    key = generate()[0]
    authority = RuntimeDispatchAuthority(
        tmp_path / "journal",
        plan.target,
        native_setup[2].custody_sha256,
        key,
        current_reader=lambda _t, _o: state[0],
        create=True,
    )
    calls = []
    clock = [NOW]

    def run(args):
        calls.append(args)
        return b""

    installer = SystemdDeadlineInstaller(
        authority, reader, run=run, clock=lambda: clock[0], allow_diagnostic=True
    )
    values[(helper, "Unit", "Id")] = {"type": "s", "data": plan.stop_service}
    values[(helper, "Unit", "InvocationID")] = {"type": "ay", "data": [3] * 16}
    values[(helper, "Unit", "ActiveState")] = {"type": "s", "data": "active"}
    values[(helper, "Service", "Result")] = {"type": "s", "data": "success"}
    values[(helper, "Service", "ExecMainStatus")] = {"type": "i", "data": 0}
    values[(helper, "Service", "ExecMainExitTimestamp")] = {
        "type": "t",
        "data": fixture.d.usec(plan.target.binding.deadline),
    }
    try:
        yield (
            installer,
            authority,
            reader,
            values,
            state,
            calls,
            clock,
            key,
            native_setup[2].custody_sha256,
        )
    finally:
        authority.close()


def reopen(setup):
    installer, old, reader, _, state, calls, clock, key, custody = setup
    old.close()
    new = RuntimeDispatchAuthority(
        old.journal.directory,
        reader.plan.target,
        custody,
        key,
        current_reader=lambda _t, _o: state[0],
    )
    return SystemdDeadlineInstaller(
        new,
        reader,
        run=lambda args: (calls.append(args), b"")[1],
        clock=lambda: clock[0],
        allow_diagnostic=True,
    ), new


def test_original_anchor_timer_observations_success_receipts_and_known_reopen(setup):
    installer, authority, *_ = setup
    anchor = installer.install("anchor")
    timer = installer.install("timer")
    assert anchor["invocations"] == {"anchor": "01" * 16} and timer["invocations"] == {
        "timer": "02" * 16
    }
    assert authority.journal.state()["sequence"] == 6
    assert [r["body"]["kind"] for r in authority.journal.bundle()["records"]] == [
        "Dispatch",
        "Observation",
        "Receipt",
    ] * 2
    new, owned = reopen(setup)
    try:
        setup[6][0] = installer.plan.target.binding.deadline + timedelta(seconds=1)
        assert not new.install("anchor")["native_invoked"]
        assert not new.install("timer")["native_invoked"]
        assert len(setup[5]) == 2
        assert all(
            owned.journal.state()[k] is False
            for k in ("accounting_eligible", "release_verified", "execution_enabled")
        )
    finally:
        owned.close()


@pytest.mark.parametrize(
    "kind,committed",
    [
        ("Dispatch", False),
        ("Dispatch", True),
        ("Observation", False),
        ("Observation", True),
        ("Receipt", False),
        ("Receipt", True),
    ],
)
def test_commit_response_loss_no_reexecution_and_original_observed_pin_survives(
    setup, monkeypatch, kind, committed
):
    installer, authority, *_ = setup
    append = authority.journal.append

    def fail(stage, *args, **kw):
        if stage == kind:
            if committed:
                append(stage, *args, **kw)
            raise OSError("private node journal credential")
        return append(stage, *args, **kw)

    monkeypatch.setattr(authority.journal, "append", fail)
    with pytest.raises(DeadlineInstallError):
        installer.install("anchor")
    old = authority.journal.state()["operations"].get("deadline-anchor")
    new, owned = reopen(setup)
    try:
        if kind == "Dispatch" and not committed:
            assert new.install("anchor")["native_invoked"]
        elif kind == "Receipt" and committed:
            assert not new.install("anchor")["native_invoked"]
        else:
            with pytest.raises(DeadlineInstallError, match="^DeadlineInstallUnresolved$"):
                new.install("anchor")
            if old["invocations"]:
                assert new.stop("anchor")["native_invoked"]
                assert owned.journal.state()["operations"]["deadline-anchor"]["exit_code"] is None
            else:
                with pytest.raises(DeadlineInstallError):
                    new.stop("anchor")
        assert sum("/usr/bin/systemd-run" == c[0] for c in setup[5]) == (
            0 if kind == "Dispatch" and committed else 1
        )
    finally:
        owned.close()


def test_native_reply_lost_before_observation_is_unresolved_not_adopted_by_name(setup):
    installer = setup[0]

    def failed(args):
        setup[5].append(args)
        raise OSError("native effect happened; reply lost")

    installer.run = failed
    with pytest.raises(DeadlineInstallError):
        installer.install("anchor")
    assert setup[1].journal.state()["sequence"] == 1
    with pytest.raises(DeadlineInstallError, match="^DeadlineInstallUnresolved$"):
        installer.install("anchor")
    with pytest.raises(DeadlineInstallError):
        installer.stop("anchor")
    assert len(setup[5]) == 1


def test_32_competitors_use_one_existing_custody_one_actual_dispatch(setup):
    with ThreadPoolExecutor(max_workers=32) as pool:
        result = list(pool.map(lambda _: setup[0].install("anchor"), range(32)))
    assert sum(r["native_invoked"] for r in result) == 1 and len(setup[5]) == 1
    assert setup[1].journal.state()["sequence"] == 3


@pytest.mark.parametrize("role", ["anchor", "timer", "helper"])
def test_owned_stop_reopens_with_original_pins_without_launch_source_or_deadline(setup, role):
    installer = setup[0]
    installer.install("anchor")
    installer.install("timer")
    if role == "helper":
        setup[6][0] = installer.plan.target.binding.deadline + timedelta(seconds=1)
        installer.observe_helper()
    new, owned = reopen(setup)
    try:
        setup[6][0] = installer.plan.target.binding.deadline + timedelta(seconds=1)
        assert new.stop(role)["native_invoked"]
        assert not new.stop(role)["native_invoked"]
        assert setup[5][-1][:2] == ["/usr/bin/systemctl", "--user"]
        with pytest.raises(DeadlineInstallError):
            # Already Known remains a lookup, not another installation.
            new.install("helper")
    finally:
        owned.close()


@pytest.mark.parametrize("role", ["anchor", "timer", "helper"])
def test_changed_or_missing_invocation_never_stops_a_unit_by_name(setup, role):
    installer, _, reader, values, *_ = setup
    installer.install("anchor")
    installer.install("timer")
    if role == "helper":
        setup[6][0] = installer.plan.target.binding.deadline + timedelta(seconds=1)
        installer.observe_helper()
    name = {
        "anchor": installer.plan.service,
        "timer": installer.plan.timer,
        "helper": installer.plan.stop_service,
    }[role]
    path = reader._path(name)
    values[(path, "Unit", "InvocationID")]["data"] = [4] * 16
    before = len(setup[5])
    with pytest.raises(DeadlineInstallError):
        installer.stop(role)
    assert len(setup[5]) == before


@pytest.mark.parametrize("field", ["permission_current", "ownership_current"])
def test_current_permission_or_ownership_denial_prevents_unit_creation_and_cleanup(setup, field):
    setup[4][0] = replace(setup[4][0], **{field: False})
    with pytest.raises(DeadlineInstallError):
        setup[0].install("anchor")
    with pytest.raises(DeadlineInstallError):
        setup[0].stop("anchor")
    assert not setup[5] and setup[1].journal.state()["sequence"] == 0


@pytest.mark.parametrize("field", ["permission_current", "ownership_current"])
def test_revocation_after_effect_keeps_original_observation_without_success_receipt(setup, field):
    def run(args):
        setup[5].append(args)
        setup[4][0] = replace(setup[4][0], **{field: False})
        return b""

    setup[0].run = run
    with pytest.raises(DeadlineInstallError):
        setup[0].install("anchor")
    old = setup[1].journal.state()["operations"]["deadline-anchor"]
    assert old["exit_code"] is None and old["invocations"] == {"anchor": "01" * 16}
    assert len(setup[5]) == 1


@pytest.mark.parametrize(
    "stage", ["anchor", "timer", "helper", "stop-before", "stop-after", "reset-before"]
)
def test_permission_is_reread_after_final_native_identity_IO(setup, monkeypatch, stage):
    i, authority, reader, values, state, calls, clock, *_ = setup
    if stage != "anchor":
        i.install("anchor")
    if stage in {"timer", "helper"}:
        if stage == "helper":
            i.install("timer")
            clock[0] = i.plan.target.binding.deadline + timedelta(seconds=1)
    name = (
        i.plan.timer
        if stage == "timer"
        else (i.plan.stop_service if stage == "helper" else i.plan.service)
    )
    path = reader._path(name)
    if stage == "reset-before":
        values[(path, "Unit", "ActiveState")]["data"] = "failed"
    trigger = {"stop-before": 2, "stop-after": 3, "reset-before": 4}.get(stage, 2)
    original = reader.identity
    reads = [0]

    def identity(unit):
        pin = original(unit)
        if unit == name:
            reads[0] += 1
            if reads[0] == trigger:
                state[0] = replace(state[0], permission_current=False)
        return pin

    monkeypatch.setattr(reader, "identity", identity)
    before = len(calls)
    with pytest.raises(DeadlineInstallError):
        if stage in {"anchor", "timer"}:
            i.install(stage)
        elif stage == "helper":
            i.observe_helper()
        else:
            i.stop("anchor")
    operations = authority.journal.state()["operations"]
    if stage in {"anchor", "timer"}:
        assert operations["deadline-" + stage]["exit_code"] is None
        assert len(calls) == before + 1
    elif stage == "helper":
        assert "deadline-helper" not in operations and len(calls) == before
    else:
        assert operations["deadline-stop-anchor"]["exit_code"] is None
        assert len(calls) == before + (stage != "stop-before")
        assert not any("reset-failed" in c for c in calls)


@pytest.mark.parametrize("mode", ["expiry", "regression"])
def test_clock_after_native_effect_cannot_extend_original_start_window(setup, mode):
    if mode == "regression":
        setup[6][0] = NOW + timedelta(seconds=1)

    def run(args):
        setup[5].append(args)
        setup[6][0] = setup[0].plan.target.start_before if mode == "expiry" else NOW
        return b""

    setup[0].run = run
    with pytest.raises(DeadlineInstallError):
        setup[0].install("anchor")
    assert setup[1].journal.state()["operations"]["deadline-anchor"]["exit_code"] is None
    assert setup[1].journal.state()["operations"]["deadline-anchor"]["invocations"] == {
        "anchor": "01" * 16
    }


def test_no_timer_before_known_anchor_and_no_NEW_unit_after_owned_stop(setup):
    with pytest.raises(DeadlineInstallError):
        setup[0].install("timer")
    assert not setup[5] and setup[1].journal.state()["sequence"] == 0
    setup[0].install("anchor")
    setup[0].stop("anchor")
    with pytest.raises(DeadlineInstallError):
        setup[0].install("timer")
    assert len(setup[5]) == 2


def test_helper_is_fresh_read_retained_once_not_a_cached_return_or_GPU_release(setup):
    i = setup[0]
    i.install("anchor")
    i.install("timer")
    setup[6][0] = i.plan.target.binding.deadline + timedelta(seconds=1)
    assert i.observe_helper()["invocations"] == {"helper": "03" * 16}
    assert i.observe_helper()["execution_enabled"] is False
    assert setup[1].journal.state()["sequence"] == 7 and len(setup[5]) == 2
    path = setup[2]._path(i.plan.stop_service)
    setup[3][(path, "Service", "Result")]["data"] = "failure"
    with pytest.raises(DeadlineInstallError):
        i.observe_helper()
    assert setup[1].journal.state()["sequence"] == 7


def test_diagnostic_requires_explicit_opt_in_and_changed_plan_never_rebases(setup):
    with pytest.raises(DeadlineInstallError):
        SystemdDeadlineInstaller(setup[1], setup[2])
    setup[2].plan = replace(setup[2].plan, anchor_sha256="f" * 64)
    with pytest.raises(DeadlineInstallError):
        setup[0].install("anchor")
    assert not setup[5]


@pytest.mark.parametrize("role", [None, True, "../../foreign", "state", "run", "start"])
def test_arbitrary_operation_or_unit_name_rejected(setup, role):
    with pytest.raises(DeadlineInstallError):
        setup[0].install(role)
    with pytest.raises(DeadlineInstallError):
        setup[0].stop(role)
    assert not setup[5]


@pytest.mark.parametrize("mode", ["failed", "missing", "replaced"])
def test_optional_reset_is_planned_and_requires_same_original_failed_invocation(setup, mode):
    i, _, reader, values, *_ = setup
    i.install("anchor")
    path = reader._path(i.plan.service)

    def run(args):
        setup[5].append(args)
        if args[-2] == "stop":
            if mode == "failed":
                values[(path, "Unit", "ActiveState")]["data"] = "failed"
            elif mode == "replaced":
                values[(path, "Unit", "InvocationID")]["data"] = [4] * 16
            else:
                reader.identity = lambda _n: (_ for _ in ()).throw(OSError("not available"))
        return b""

    i.run = run
    if mode == "replaced":
        with pytest.raises(DeadlineInstallError):
            i.stop("anchor")
    else:
        i.stop("anchor")
    resets = [c for c in setup[5] if "reset-failed" in c]
    assert len(resets) == (mode == "failed")
    if resets:
        assert resets[0][-1] == i.plan.service and "--all" not in resets[0]


def test_factory_connects_retained_production_receipts_without_new_currentness_grants(
    prod, native_setup, tmp_path
):
    _, reader, *_ = prod
    target = reader.plan.target
    with RuntimeDispatchAuthority(
        tmp_path / "prod-journal",
        target,
        native_setup[2].custody_sha256,
        generate()[0],
        current_reader=lambda _t, _o: CurrentRuntime(
            target.sha256, target.scope, True, True, False, False, False, True
        ),
        create=True,
    ) as authority:
        i = SystemdDeadlineInstaller(authority, reader, run=lambda _a: b"", clock=lambda: NOW)
        with pytest.raises(DeadlineInstallError):
            i.launch_gate()
        i.install("anchor")
        with pytest.raises(DeadlineInstallError):
            i.launch_gate()
        i.install("timer")
        gate = i.launch_gate()
        assert gate.service_invocation == "01" * 16 and gate.timer_invocation == "02" * 16
        assert gate.inspect(target)["independent_deadline_verified"] is False
        i.stop("timer")
        with pytest.raises(DeadlineInstallError):
            i.launch_gate()


@pytest.mark.parametrize(
    "mode",
    [
        "zero",
        "bad-char",
        "extra-role",
        "extra-field",
        "bool-exit",
        "grant",
        "plan",
        "receipt-without-observation",
    ],
)
def test_signed_unit_observation_and_receipt_replay_is_closed_and_never_authority(setup, mode):
    setup[0].install("anchor")
    journal = setup[1].journal
    bundle = copy.deepcopy(journal.bundle())
    if mode == "receipt-without-observation":
        bundle["records"].pop(1)
        body = bundle["records"][-1]["body"]
        body["sequence"] = 2
        body["previous_hash"] = digest(bundle["records"][0])
    else:
        body = bundle["records"][-1]["body"]
        if mode == "zero":
            body["payload"]["invocations"]["anchor"] = "0" * 32
        elif mode == "bad-char":
            body["payload"]["invocations"]["anchor"] = "g" * 32
        elif mode == "extra-role":
            body["payload"]["invocations"]["timer"] = "02" * 16
        elif mode == "extra-field":
            body["payload"]["private"] = "not exposed"
        elif mode == "bool-exit":
            body["payload"]["exit_code"] = False
        elif mode == "grant":
            body["execution_enabled"] = True
        else:
            body["payload"]["plan_sha256"] = "f" * 64
    body["payload_sha256"] = digest(body["payload"])
    bundle["records"][-1] = contract.signed(setup[7], contract.JOURNAL, body)
    with pytest.raises(ValueError):
        contract.replay(bundle, journal.binding, public_key(setup[7]))
