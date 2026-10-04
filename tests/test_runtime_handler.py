"""Existing custody/source/OS composition + real ELF fixture, not pilot authority."""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest
import test_runtime_allocation_head as head_fixture
import test_runtime_allocation_head_api as api_fixture
import test_scoped_runc as native_fixture
import test_systemd_deadline as os_fixture
from gpu_platform_agent.oci_deadline import OCIDeadline
from gpu_platform_agent.runtime_allocation_head import RuntimeAllocationHeadReader
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from gpu_platform_agent.runtime_handler import RuntimeHandler, RuntimeHandlerError
from gpu_platform_agent.scoped_runc import ScopedRunc
from gpu_platform_agent.scoped_runtime_guard import CurrentRuntime
from gpu_platform_agent.systemd_deadline import DeadlinePlan, usec
from gpu_platform_agent.systemd_deadline_install import SystemdDeadlineInstaller
from gpu_platform_evidence import generate
from test_workload_compiler import NOW

target = head_fixture.target
elf = native_fixture.elf
native_setup = native_fixture.setup
native_os = os_fixture.setup
head = head_fixture.setup
api_head = api_fixture.setup
metered_user = api_fixture.metered_user


def compose(head, native_setup, native_os, tmp_path, *, native_options=None):
    target, box, remote, _, *_ = head
    plan = DeadlinePlan(target, hashlib.sha256(Path("/usr/bin/sleep").read_bytes()).hexdigest())
    parent = "/system.slice/" + plan.service
    body = {"ociVersion": "1.0.2", "linux": {"cgroupsPath": OCIDeadline(plan, parent).group}}
    if native_options and native_options.get("cri") is not None:
        body["process"] = {"terminal": False}
    raw = json.dumps(body).encode()
    target = replace(target, spec_sha256=hashlib.sha256(raw).hexdigest())
    plan = replace(plan, target=target)
    clock = [NOW]
    reader = RuntimeAllocationHeadReader(
        box,
        remote,
        target,
        registration_sha256=head[3].registration_sha256,
        session_id=head[3].session_id,
        max_age=timedelta(seconds=30),
        clock=lambda: clock[0],
    )
    _, os_reader, values, os_calls, root, timer, helper = native_os
    os_reader.plan = plan
    names = {plan.service: root, plan.timer: timer, plan.stop_service: helper}
    os_reader._path = names.__getitem__
    values[(root, "Unit", "Id")]["data"] = plan.service
    values[(timer, "Unit", "Id")]["data"] = plan.timer
    values[(root, "Service", "ControlGroup")]["data"] = parent
    values[(root, "Service", "ExecStart")]["data"][0][1] = plan.anchor_command
    values[(timer, "Timer", "Unit")]["data"] = plan.stop_service
    values[(timer, "Timer", "WakeSystem")]["data"] = True
    values[(helper, "Service", "ExecStart")]["data"][0][1] = plan.stop_command
    for iface, prop, kind, value in [
        ("Unit", "Id", "s", plan.stop_service),
        ("Unit", "InvocationID", "ay", [3] * 16),
        ("Unit", "ActiveState", "s", "active"),
        ("Service", "Result", "s", "success"),
        ("Service", "ExecMainStatus", "i", 0),
        ("Service", "ExecMainExitTimestamp", "t", usec(target.binding.deadline)),
    ]:
        values[(helper, iface, prop)] = {"type": kind, "data": value}
    state = [CurrentRuntime(target.sha256, target.scope, True, True, True, False, True, False)]
    options = native_setup[3].copy()
    options["authority"] = object()  # No calls before exact custody is provisioned.
    options["oci_deadline"] = OCIDeadline(plan, parent)
    options.update(native_options or {})
    native_setup[5].joinpath("config.json").write_bytes(raw)
    adapter = ScopedRunc(target, **options)
    # Pin the exact native transport before any journal records exist.
    directory = tmp_path / "bound-handler-journal"
    authority = RuntimeDispatchAuthority(
        directory,
        target,
        adapter.custody_sha256,
        generate()[0],
        current_reader=lambda _t, _o: state[0],
        allocation_head_reader=reader,
        create=True,
    )
    adapter.authority = authority
    installs = []
    installer = SystemdDeadlineInstaller(
        authority,
        os_reader,
        run=lambda args: (installs.append(args), b"")[1],
        clock=lambda: clock[0],
    )
    handler = RuntimeHandler(authority, adapter, installer, clock=lambda: clock[0])
    return (
        handler,
        authority,
        adapter,
        installer,
        reader,
        state,
        clock,
        installs,
        values,
        root,
        timer,
        remote,
        native_setup[4],
    )


@pytest.fixture
def setup(head, native_setup, native_os, tmp_path):
    value = compose(head, native_setup, native_os, tmp_path)
    try:
        yield value
    finally:
        value[1].close()


def installed(setup):
    setup[0].install_deadline("anchor")
    setup[0].install_deadline("timer")
    assert setup[1].journal.state()["sequence"] == 6


def test_same_custody_installs_source_head_OCI_and_real_sealed_ELF_launch(setup):
    installed(setup)
    h = setup[0]
    assert h.invoke("create")["native_invoked"] and h.invoke("start")["native_invoked"]
    assert native_fixture.calls(setup[-1]) == ["create", "start"]
    assert setup[1].journal.state()["sequence"] == 10
    assert len(setup[7]) == 2 and setup[11].calls.count("receipt") == 8
    assert not setup[1].journal.state()["execution_enabled"]
    assert setup[5][0].source_current is False  # Not patched into provider state.


@pytest.mark.parametrize("stage", ["none", "anchor", "unresolved-timer", "stopped-timer"])
def test_no_launch_before_original_success_receipts_or_after_unit_stop(setup, stage):
    h, a, *_ = setup
    if stage != "none":
        h.install_deadline("anchor")
    if stage in {"unresolved-timer", "stopped-timer"}:
        if stage == "unresolved-timer":
            append = a.journal.append

            def lose(kind, op, payload):
                if kind == "Receipt":
                    raise OSError("private diagnostic text")
                return append(kind, op, payload)

            a.journal.append = lose
            with pytest.raises(RuntimeHandlerError):
                h.install_deadline("timer")
            a.journal.append = append
        else:
            h.install_deadline("timer")
            h.stop_deadline("timer")
    before = a.journal.state()["sequence"]
    with pytest.raises(RuntimeHandlerError, match="^RuntimeHandlerCompositionRejected$"):
        h.invoke("create")
    assert a.journal.state()["sequence"] == before and not native_fixture.calls(setup[-1])


@pytest.mark.parametrize(
    "field",
    [
        "allocation_current",
        "independent_deadline_current",
        "permission_current",
        "ownership_current",
        "launch_fenced",
    ],
)
def test_installed_OS_and_ACK_do_not_upgrade_separate_authority(setup, field):
    installed(setup)
    setup[5][0] = replace(setup[5][0], **{field: field == "launch_fenced"})
    with pytest.raises(RuntimeHandlerError):
        setup[0].invoke("create")
    assert "create" not in setup[1].journal.state()["operations"]
    assert not native_fixture.calls(setup[-1])


def test_recovery_only_composition_without_source_never_enables_launch(setup):
    setup[1].allocation_head_reader = None
    h = RuntimeHandler(setup[1], setup[2], setup[3], clock=lambda: NOW)
    h.install_deadline("anchor")
    h.install_deadline("timer")
    with pytest.raises(RuntimeHandlerError):
        h.invoke("create")
    assert h.invoke("kill")["native_invoked"]
    assert h.invoke("delete")["native_invoked"]
    assert native_fixture.calls(setup[-1]) == ["kill", "delete"]


def test_known_and_unresolved_replay_do_not_require_vanished_OS_or_source(setup):
    installed(setup)
    h, a, *_ = setup
    h.invoke("create")
    append = a.journal.append

    def lose(kind, op, payload):
        if kind == "Receipt":
            raise OSError("native response lost")
        return append(kind, op, payload)

    a.journal.append = lose
    with pytest.raises(RuntimeHandlerError):
        h.invoke("start")
    a.journal.append = append
    setup[11].get_session = lambda _sid: pytest.fail("must not query vanished source")
    setup[3].reader.identity = lambda _name: pytest.fail("must not query vanished unit")
    assert not h.invoke("create")["native_invoked"]
    with pytest.raises(RuntimeHandlerError):
        h.invoke("start")
    assert h.invoke("kill")["native_invoked"] and h.invoke("delete")["native_invoked"]
    assert a.journal.state()["operations"]["start"]["exit_code"] is None
    assert native_fixture.calls(setup[-1]) == ["create", "start", "kill", "delete"]


@pytest.mark.parametrize(
    "change",
    [
        "source",
        "authority",
        "native-authority",
        "plan",
        "oci-parent",
        "root-pin",
        "target",
        "diagnostic",
    ],
)
def test_changed_composition_rejected_before_OS_source_or_native_effect(setup, change):
    h, a, native, installer, *_ = setup
    if change == "source":
        a.allocation_head_reader = None
    elif change == "authority":
        installer.authority = object()
    elif change == "native-authority":
        native.authority = object()
    elif change == "plan":
        installer.reader.plan = replace(installer.plan, anchor_sha256="f" * 64)
    elif change == "oci-parent":
        native.oci_deadline = replace(
            native.oci_deadline, parent_group="/foreign/" + installer.plan.service
        )
    elif change == "root-pin":
        native.root_pin = replace(native.root_pin, inode=native.root_pin.inode + 1)
    elif change == "target":
        native.target = replace(native.target, generation=2)
    else:
        installer.reader.plan = replace(installer.plan, diagnostic=True)
    with pytest.raises(RuntimeHandlerError):
        h.invoke("create")
    with pytest.raises(RuntimeHandlerError):
        h.install_deadline("anchor")
    assert not setup[7] and not setup[11].calls and not native_fixture.calls(setup[-1])


def test_32_concurrent_launches_one_native_effect_same_immutable_journal(setup):
    installed(setup)
    with ThreadPoolExecutor(max_workers=32) as pool:
        result = list(pool.map(lambda _: setup[0].invoke("create"), range(32)))
    assert sum(r["native_invoked"] for r in result) == 1
    assert native_fixture.calls(setup[-1]) == ["create"]
    assert setup[1].journal.state()["sequence"] == 8


@pytest.mark.parametrize("field", ["permission_current", "ownership_current"])
def test_source_IO_revocation_blocks_composed_native_launch(setup, field):
    installed(setup)

    def revoke(_op, _number):
        setup[5][0] = replace(setup[5][0], **{field: False})

    setup[11].hook = revoke
    with pytest.raises(RuntimeHandlerError):
        setup[0].invoke("create")
    assert (
        not native_fixture.calls(setup[-1])
        and "create" not in setup[1].journal.state()["operations"]
    )


def test_fresh_state_with_native_PID_consumer_no_launch_source_or_unit_IO(setup):
    h, a, native, *_ = setup
    root = setup[-1]
    root.joinpath("state-output").write_text(
        json.dumps(
            {
                "id": native.target.container_id,
                "bundle": native.bundle,
                "status": "running",
                "pid": 123,
            }
        )
    )
    setup[11].get_session = lambda _sid: pytest.fail("no source dependency")
    setup[3].reader.identity = lambda _name: pytest.fail("no timer dependency")
    seen = []
    before = a.journal.state()["sequence"]
    result = h.observe_state(on_state=lambda state: seen.append(state.pid))
    assert result["state"]["pid"] == 123 and seen == [123]
    assert a.journal.state()["sequence"] == before and native_fixture.calls(root) == ["state"]


@pytest.mark.parametrize(
    "operation", ["run", "exec", "restore", "state", None, True, "create --bundle=/"]
)
def test_closed_handler_operations_no_arbitrary_argv(setup, operation):
    with pytest.raises(RuntimeHandlerError):
        setup[0].invoke(operation)
    assert not setup[7] and not native_fixture.calls(setup[-1])


@pytest.mark.parametrize("stage", ["known", "unit-unresolved", "native-unresolved"])
def test_reopened_handler_retains_original_journal_pins_and_no_retry(setup, stage):
    h, a, adapter, installer, reader, state, clock, *_ = setup
    key, directory, current = a.journal.key, a.journal.directory, a.current_reader
    append = a.journal.append
    h.install_deadline("anchor")
    if stage == "unit-unresolved":

        def lose(kind, op, payload):
            if kind == "Receipt":
                raise OSError("retained response loss")
            return append(kind, op, payload)

        a.journal.append = lose
        with pytest.raises(RuntimeHandlerError):
            h.install_deadline("timer")
        a.journal.append = append
    else:
        h.install_deadline("timer")
        h.invoke("create")
        if stage == "native-unresolved":

            def lose(kind, op, payload):
                if kind == "Receipt":
                    raise OSError("retained native loss")
                return append(kind, op, payload)

            a.journal.append = lose
            with pytest.raises(RuntimeHandlerError):
                h.invoke("start")
            a.journal.append = append
    before = a.journal.bundle()
    a.close()
    retained = RuntimeDispatchAuthority(
        directory,
        adapter.target,
        adapter.custody_sha256,
        key,
        current_reader=current,
        allocation_head_reader=reader,
    )
    try:
        adapter.authority = retained
        installer.authority = retained
        restarted = RuntimeHandler(retained, adapter, installer, clock=lambda: clock[0])
        clock[0] = installer.plan.target.binding.deadline + timedelta(seconds=1)
        setup[11].get_session = lambda _sid: pytest.fail("no source read for replay")
        assert not restarted.install_deadline("anchor")["native_invoked"]
        if stage == "unit-unresolved":
            with pytest.raises(RuntimeHandlerError):
                restarted.install_deadline("timer")
        else:
            assert not restarted.install_deadline("timer")["native_invoked"]
            assert not restarted.invoke("create")["native_invoked"]
            if stage == "native-unresolved":
                with pytest.raises(RuntimeHandlerError):
                    restarted.invoke("start")
        assert retained.journal.bundle() == before
    finally:
        retained.close()


@pytest.mark.parametrize("field", ["registration_sha256", "session_id", "max_age"])
def test_source_provisioning_policy_never_silently_rebased(setup, field):
    reader = setup[4]
    setattr(reader, field, timedelta(days=1) if field == "max_age" else "f" * 64)
    with pytest.raises(RuntimeHandlerError):
        setup[0].install_deadline("anchor")
    assert not setup[7] and not setup[11].calls and not native_fixture.calls(setup[-1])


def test_helper_facade_preserves_original_timer_pin_without_accounting(setup):
    installed(setup)
    setup[6][0] = setup[3].plan.target.binding.deadline + timedelta(seconds=1)
    assert setup[0].observe_deadline_helper()["invocations"] == {"helper": "03" * 16}
    assert setup[1].journal.state()["sequence"] == 7
    assert not setup[0].observe_deadline_helper()["accounting_eligible"]
    assert setup[1].journal.state()["sequence"] == 7 and not native_fixture.calls(setup[-1])


@pytest.mark.parametrize("field", ["permission_current", "ownership_current"])
def test_state_consumer_revocation_invalidates_read_without_history_or_return(setup, field):
    native = setup[2]
    setup[-1].joinpath("state-output").write_text(
        json.dumps(
            {
                "id": native.target.container_id,
                "bundle": native.bundle,
                "status": "running",
                "pid": 123,
            }
        )
    )

    def consume(_state):
        setup[5][0] = replace(setup[5][0], **{field: False})

    with pytest.raises(RuntimeHandlerError):
        setup[0].observe_state(on_state=consume)
    assert setup[1].journal.state()["sequence"] == 0
    assert native_fixture.calls(setup[-1]) == ["state"]


def test_real_API_head_and_handler_share_existing_central_path_without_accounting(
    api_head, native_setup, native_os, tmp_path
):
    value = compose(api_head, native_setup, native_os, tmp_path)
    try:
        installed(value)
        assert value[0].invoke("create")["native_invoked"]
        assert len(api_head[8].calls) == 20
        from test_quota_accounting import query

        assert (
            query(api_head[9], "SELECT count(*) n FROM control.serving_usage_reports")[0]["n"] == 0
        )
        assert (
            query(api_head[9], "SELECT count(*) n FROM control.allocation_authority_snapshots")[0][
                "n"
            ]
            == 1
        )
    finally:
        value[1].close()


@pytest.mark.parametrize("mode", ["revoke", "rotate"])
def test_actual_local_API_source_change_between_Create_and_Start_blocks_native(
    api_head, native_setup, native_os, tmp_path, mode
):
    from uuid import uuid4

    from test_allocation_authority_provider import source_registration
    from test_authority_source_transport import management_headers

    value = compose(api_head, native_setup, native_os, tmp_path)
    try:
        installed(value)
        value[0].invoke("create")
        registered, h = api_head[6], api_head[9]
        sid = registered["registration"]["source_id"]
        if mode == "revoke":
            response = h.client.post(
                f"/api/v1/allocation-authority-sources/{sid}:revoke",
                json={"project_id": h.project, "reason": "local handler source retire"},
                headers=management_headers(h, "handler-source-revoke", 1),
            )
        else:
            _, rotated = source_registration(
                value[2].target.scope.node_uid, value[2].target.boot_id
            )
            rotated["registration"].update(source_id=sid, revision=2)
            rotated["registration"]["scope"]["cluster_uid"] = value[2].target.scope.cluster_uid
            response = h.client.post(
                "/api/v1/allocation-authority-sources",
                json={
                    "project_id": h.project,
                    "registration": rotated,
                    "token_hash": hashlib.sha256(uuid4().hex.encode()).hexdigest(),
                    "reason": "local handler rotate",
                },
                headers=management_headers(h, "handler-source-rotate", 1),
            )
        assert response.status_code == 200
        with pytest.raises(RuntimeHandlerError):
            value[0].invoke("start")
        assert native_fixture.calls(value[-1]) == ["create"]
        assert "start" not in value[1].journal.state()["operations"]
        assert not value[0].invoke("create")["native_invoked"]
    finally:
        value[1].close()
