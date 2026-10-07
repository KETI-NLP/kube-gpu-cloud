"""Actual local API/fresh PG/kernel/ELF/journal; OS/native/Pod/TLS are fixtures.

No real systemd units, cgroups, runc, pause, GPU or physical release are asserted.
"""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict, replace

import pytest
import test_runtime_sandbox_central_install as central
import test_runtime_sandbox_execution as execution
import test_runtime_sandbox_launch as launch
import test_runtime_sandbox_provision as first
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent.oci_deadline import OCIDeadline
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchError
from gpu_platform_agent.runtime_handler import RuntimeHandlerError
from gpu_platform_agent.runtime_provision import ProvisionError
from gpu_platform_agent.runtime_sandbox_execution import PROFILE as CPU_PROFILE
from gpu_platform_agent.runtime_sandbox_execution import SandboxExecutionError, SandboxSpec
from gpu_platform_agent.runtime_sandbox_inputs import capture
from gpu_platform_agent.runtime_sandbox_member import OriginalSandboxMemberPreparation
from gpu_platform_agent.systemd_deadline import (
    DeadlinePlan,
    SystemdDeadlineReader,
    sandbox_service,
    usec,
)
from gpu_platform_agent.systemd_deadline_install import SystemdDeadlineInstaller
from gpu_platform_evidence import canonical, digest
from runtime_member_fixture import member_fixture
from runtime_sandbox_kernel_fixture import configure_kernel
from runtime_sandbox_process_fixture import configure_process
from test_administration import membership
from test_runtime_permission_api import counts
from test_runtime_sandbox_member import placement_case as placement_case
from test_runtime_sandbox_member import registry_case as registry_case
from test_runtime_sandbox_member import sandbox as sandbox

elf = first.elf
oracle = launch.oracle
base = central.setup


def os_fixture(target, *, gpu_managed=False):
    with open("/usr/bin/sleep", "rb") as stream:
        plan = DeadlinePlan(
            target, hashlib.sha256(stream.read()).hexdigest(), gpu_managed=gpu_managed
        )
    paths = {
        plan.service: "/org/freedesktop/systemd1/unit/root",
        plan.timer: "/org/freedesktop/systemd1/unit/timer",
        plan.stop_service: "/org/freedesktop/systemd1/unit/helper",
    }
    root, timer, helper = paths.values()
    values = {}

    def prop(path, iface, name, signature, value):
        values[path, iface, name] = {"type": signature, "data": value}

    for name, path in paths.items():
        prop(path, "Unit", "Id", "s", name)
        prop(
            path,
            "Unit",
            "InvocationID",
            "ay",
            [1 if path == root else 2 if path == timer else 3] * 16,
        )
        prop(path, "Unit", "ActiveState", "s", "active")
    prop(root, "Unit", "SubState", "s", "running")
    for name, signature, value in [
        ("KillMode", "s", "control-group"),
        ("KillSignal", "i", 9),
        ("SendSIGKILL", "b", True),
        ("Restart", "s", "no"),
        ("Type", "s", "exec"),
        ("Delegate", "b", True),
        ("TimeoutStopUSec", "t", 1000000),
        ("RuntimeMaxUSec", "t", 10000000),
        ("ControlGroup", "s", plan.anchor_group),
        ("MainPID", "u", 100),
        (
            "ExecStart",
            "a(sasbttttuii)",
            [["/usr/bin/env", plan.anchor_command, False, 0, 0, 0, 0, 0, 0, 0]],
        ),
    ]:
        prop(root, "Service", name, signature, value)
    if gpu_managed:
        parent = "/org/freedesktop/systemd1/unit/gpuparent"
        paths[plan.parent_unit] = parent
        prop(parent, "Unit", "Id", "s", plan.parent_unit)
        prop(parent, "Unit", "InvocationID", "ay", [4] * 16)
        prop(parent, "Unit", "ActiveState", "s", "active")
        prop(parent, "Unit", "SubState", "s", "active")
        prop(parent, "Slice", "ControlGroup", "s", plan.anchor_group.rsplit("/", 1)[0])
        prop(root, "Service", "Slice", "s", plan.parent_unit)
    prop(timer, "Unit", "SubState", "s", "waiting")
    for name, signature, value in [
        ("Unit", "s", plan.stop_service),
        ("AccuracyUSec", "t", 1),
        ("RandomizedDelayUSec", "t", 0),
        ("Persistent", "b", True),
        ("WakeSystem", "b", True),
        ("NextElapseUSecRealtime", "t", usec(target.binding.deadline)),
        (
            "TimersCalendar",
            "a(sst)",
            [["OnCalendar", plan.calendar, usec(target.binding.deadline)]],
        ),
    ]:
        prop(timer, "Timer", name, signature, value)
    for name, signature, value in [
        (
            "ExecStart",
            "a(sasbttttuii)",
            [["/usr/bin/env", plan.stop_command, False, 0, 0, 0, 0, 0, 0, 0]],
        ),
        ("Type", "s", "oneshot"),
        ("Restart", "s", "no"),
        ("RemainAfterExit", "b", True),
        ("TimeoutStartUSec", "t", 5000000),
        ("Result", "s", "success"),
        ("ExecMainStatus", "i", 0),
        ("ExecMainExitTimestamp", "t", usec(target.binding.deadline)),
    ]:
        prop(helper, "Service", name, signature, value)
    active, calls, hooks = ({plan.parent_unit} if gpu_managed else set()), [], [lambda *_: None]

    def read(args):
        if args[4] == "call":
            name = args[-1]
            if name not in active:
                raise OSError("TEST unit unavailable")
            return canonical({"type": "o", "data": [paths[name]]})
        return canonical(values[args[-3], args[-2].split(".")[-1], args[-1]])

    reader = SystemdDeadlineReader(plan, run=read, boot=lambda: target.scope.boot_id)

    def run(args):
        calls.append(args)
        if args[0] == "/usr/bin/systemd-run":
            name = next(v.removeprefix("--unit=") for v in args if v.startswith("--unit="))
            active.add(name)
            if name == plan.stop_service:
                active.add(plan.timer)
        elif args[-2] == "stop":
            active.discard(args[-1])
        hooks[0](args)
        return b""

    return dict(
        plan=plan,
        reader=reader,
        values=values,
        paths=paths,
        active=active,
        unit_calls=calls,
        unit_hooks=hooks,
        run=run,
        root_path=root,
        timer_path=timer,
        helper_path=helper,
    )


def configure(s, monkeypatch):
    t = s["target"]
    group = "/system.slice/" + sandbox_service(t.member, t.receipt_sha256, t.container_id)
    body = deepcopy(s["body"])
    body["linux"]["cgroupsPath"] = group + "/pause-" + t.container_id
    raw = canonical(body)
    policy = replace(
        s["policy"],
        spec_sha256=hashlib.sha256(raw).hexdigest(),
        deadline_parent_group=group,
        bundle=str(s["bundle"]),
        image=replace(s["policy"].image, root=str(s["bundle"] / "rootfs")),
    )
    target = replace(t, spec_sha256=policy.spec_sha256, policy_sha256=policy.sha256)
    s["bundle"].joinpath("config.json").write_bytes(
        raw
    )  # TEST approved original OCI BEFORE custody.
    s.update(target=target, policy=policy, body=body, raw=raw)
    s["state"][0] = replace(
        s["state"][0], target_sha256=target.sha256, independent_deadline_current=False
    )
    os = os_fixture(target)
    s.update(os)
    inputs = s["factory"] if "factory" in s else s["kwargs"]
    inputs.update(deadline_anchor_sha256=os["plan"].anchor_sha256, os_reader=os["reader"])
    if "arguments" in s:
        s["arguments"].update(
            expected_spec_sha256=policy.spec_sha256, deadline_anchor_sha256=os["plan"].anchor_sha256
        )
    configure_kernel(s, monkeypatch)
    configure_process(s, monkeypatch)
    return s


@pytest.fixture
def setup(base, monkeypatch):
    return configure(base, monkeypatch)


def create(s, original, scope):
    handler, receipt = first.create(s, original, scope)
    handler.installer.run = s["run"]  # TEST-ONLY native OS adapter, never a grant.
    return handler, receipt


def install(handler):
    handler.install_deadline("anchor")
    handler.install_deadline("timer")


def restored(s, receipt, **kwargs):
    result = central.restore(s, receipt, os_reader=s["reader"], **kwargs)
    result.handler.installer.run = s["run"]
    return result


def test_CPU_prepare_without_deadline_then_same_units_guard_and_signed_restart(h, setup):
    s = setup
    before = counts(h)
    with first.caller(s) as (original, scope):
        handler, receipt = create(s, original, scope)
        assert s["unit_calls"] == first.calls(s["root"]) == []
        with pytest.raises(RuntimeHandlerError):
            handler.invoke("create")
        assert not handler.authority.journal.state()["operations"]
        install(handler)
        with pytest.raises(RuntimeHandlerError):
            handler.invoke("create")  # OS metadata is NOT native authority.
        assert first.calls(s["root"]) == []
        s["state"][0] = replace(
            s["state"][0], independent_deadline_current=True
        )  # explicit TEST native proof
        assert handler.invoke("create")["native_invoked"]
        body, _, _, plan = bootstrap.load(s["directory"], receipt)
        assert plan.sha256 == s["plan"].sha256 == body["plan_sha256"]
        assert body["sandbox_spec"]["deadline_parent_group"] == s["policy"].deadline_parent_group
        old = handler.authority.journal.bundle()
        handler.authority.close()
        with restored(s, receipt) as retained:
            assert retained.authority.journal.bundle() == old
            assert not retained.install_deadline("anchor")["native_invoked"]
            assert not retained.invoke("create")["native_invoked"]
            assert retained.invoke("start")["native_invoked"]
        assert len(s["unit_calls"]) == 2
    assert [v for v in first.calls(s["root"]) if v != "state"] == ["create", "start"]
    assert "state" in first.calls(s["root"]) and counts(h) == before


@pytest.mark.parametrize(
    "bit", ["permission_current", "ownership_current", "source_current", "launch_fenced"]
)
def test_CPU_prepare_keeps_all_other_admission_gates_before_claim(setup, bit):
    s = setup
    s["state"][0] = replace(s["state"][0], **{bit: bit == "launch_fenced"})
    with first.caller(s) as (original, scope), pytest.raises(ProvisionError):
        create(s, original, scope)
    first.unclaimed(s)


@pytest.mark.parametrize(
    "bad", ["legacy-group", "other-group", "missing-central", "anchor-hash", "foreign-reader"]
)
def test_CPU_deadline_bound_first_inputs_are_closed_before_claim(setup, bad):
    s = setup
    kwargs = {}
    if bad in {"legacy-group", "other-group"}:
        s["policy"] = replace(
            s["policy"],
            deadline_parent_group=None
            if bad == "legacy-group"
            else "/system.slice/foreign.service",
        )
        s["target"] = replace(s["target"], policy_sha256=s["policy"].sha256)
        s["state"][0] = replace(s["state"][0], target_sha256=s["target"].sha256)
    elif bad == "missing-central":
        kwargs["permission_remote"] = None
    elif bad == "anchor-hash":
        kwargs["deadline_anchor_sha256"] = "0" * 64
    else:
        kwargs["os_reader"] = lambda: True
    with first.caller(s) as (original, scope), pytest.raises(ProvisionError):
        first.create(s, original, scope, **kwargs)
    first.unclaimed(s)


def test_CPU_policy_legacy_hash_and_exact_new_group_not_rewrite(setup):
    s = setup
    legacy = replace(s["policy"], deadline_parent_group=None)
    old = asdict(legacy)
    old.pop("deadline_parent_group")
    assert old.pop("user_policy") is None
    assert legacy.sha256 == digest(old | {"profile": CPU_PROFILE + "-policy"})
    assert "deadline_parent_group" not in legacy.record()
    assert SandboxSpec.from_record(legacy.record()) == legacy
    assert SandboxSpec.from_record(s["policy"].record()) == s["policy"]
    scope = OCIDeadline(s["plan"], s["policy"].deadline_parent_group)
    assert scope.group == s["body"]["linux"]["cgroupsPath"]
    assert scope.spec(s["raw"])["cgroup_binding_matches"]
    changed = deepcopy(s["body"])
    changed["linux"]["cgroupsPath"] = "/gpu-platform/pause-" + s["target"].container_id
    with pytest.raises(SandboxExecutionError):
        s["policy"].spec(canonical(changed), s["target"], bundle=str(s["bundle"]))
    assert s["bundle"].joinpath("config.json").read_bytes() == s["raw"]


@pytest.mark.parametrize(
    "stage,committed",
    [
        ("Dispatch", False),
        ("Dispatch", True),
        ("Observation", False),
        ("Observation", True),
        ("Receipt", False),
        ("Receipt", True),
    ],
)
def test_CPU_unit_append_loss_same_journal_no_reinstall_or_second_native(
    setup, monkeypatch, stage, committed
):
    s = setup
    with first.caller(s) as (original, scope):
        handler, receipt = create(s, original, scope)
        append = handler.authority.journal.append

        def failed(kind, *args, **kwargs):
            if kind == stage:
                if committed:
                    append(kind, *args, **kwargs)
                raise OSError("TEST unit publication loss")
            return append(kind, *args, **kwargs)

        with monkeypatch.context() as patch:
            patch.setattr(handler.authority.journal, "append", failed)
            with pytest.raises(RuntimeHandlerError):
                handler.install_deadline("anchor")
        effects = len(s["unit_calls"])
        before = handler.authority.journal.bundle()
        handler.authority.close()
        with restored(s, receipt) as retained:
            assert retained.authority.journal.bundle() == before
            if stage == "Dispatch" and not committed:
                assert retained.install_deadline("anchor")["native_invoked"]
                assert len(s["unit_calls"]) == effects + 1
            elif stage == "Receipt" and committed:
                assert not retained.install_deadline("anchor")["native_invoked"]
                assert len(s["unit_calls"]) == effects
            else:
                with pytest.raises(RuntimeHandlerError):
                    retained.install_deadline("anchor")
                assert len(s["unit_calls"]) == effects
            assert first.calls(s["root"]) == []


def test_CPU_32_unit_contenders_one_effect_and_same_known_outcome(setup):
    s = setup
    with first.caller(s) as (original, scope):
        handler, _ = create(s, original, scope)
        with ThreadPoolExecutor(max_workers=32) as pool:
            results = list(pool.map(lambda _: handler.install_deadline("anchor"), range(32)))
        assert sum(r["native_invoked"] for r in results) == 1
        assert len(s["unit_calls"]) == 1 and first.calls(s["root"]) == []
        assert s["kernel_fixture"]["captures"] == 1
        assert len(s["kernel_fixture"]["handles"]) == 2


@pytest.mark.parametrize("changed", ["permission", "source", "fence", "clock", "boot"])
def test_CPU_unit_effect_revocation_after_observation_retains_unresolved(setup, changed):
    s = setup
    with first.caller(s) as (original, scope):
        handler, receipt = create(s, original, scope)

        def revoke(_):
            if changed == "boot":
                s["reader"].boot = lambda: "00000000-0000-4000-8000-000000000000"
            elif changed == "clock":
                handler.installer.clock = lambda: s["target"].binding.deadline
            else:
                bit = {
                    "permission": "permission_current",
                    "source": "source_current",
                    "fence": "launch_fenced",
                }[changed]
                s["state"][0] = replace(s["state"][0], **{bit: changed == "fence"})

        s["unit_hooks"][0] = revoke
        with pytest.raises(RuntimeHandlerError):
            handler.install_deadline("anchor")
        entry = handler.authority.journal.state()["operations"]["deadline-anchor"]
        assert entry["exit_code"] is None and entry["invocations"] == {"anchor": "01" * 16}
        handler.authority.close()  # Inspector cannot acquire a competing owner flock.
        assert bootstrap.inspect(s["directory"], receipt)["operations"] == {
            "deadline-anchor": "Unresolved"
        }
        assert first.calls(s["root"]) == []


@pytest.mark.parametrize(
    "changed",
    [
        "group",
        "timer-invocation",
        "anchor-invocation",
        "wake",
        "timer-deadline",
        "helper-command",
        "boot",
    ],
)
def test_CPU_launch_requires_exact_original_production_units_and_scope(setup, changed):
    s = setup
    with first.caller(s) as (original, scope):
        handler, _ = create(s, original, scope)
        install(handler)
        s["state"][0] = replace(s["state"][0], independent_deadline_current=True)
        root, timer, helper = s["root_path"], s["timer_path"], s["helper_path"]
        fields = {
            "group": (root, "Service", "ControlGroup", "/other/" + s["plan"].service),
            "timer-invocation": (timer, "Unit", "InvocationID", [4] * 16),
            "anchor-invocation": (root, "Unit", "InvocationID", [4] * 16),
            "wake": (timer, "Timer", "WakeSystem", False),
            "timer-deadline": (timer, "Timer", "NextElapseUSecRealtime", 0),
            "helper-command": (
                helper,
                "Service",
                "ExecStart",
                [["/usr/bin/env", ["/usr/bin/false"], False, 0, 0, 0, 0, 0, 0, 0]],
            ),
        }
        if changed == "boot":
            s["reader"].boot = lambda: "00000000-0000-4000-8000-000000000000"
        else:
            path, iface, prop, value = fields[changed]
            s["values"][path, iface, prop]["data"] = value
        with pytest.raises(RuntimeHandlerError):
            handler.invoke("create")
        assert first.calls(s["root"]) == []


def test_CPU_owned_stop_after_new_admission_loss_no_release_or_reentry(h, setup):
    s = setup
    with first.caller(s) as (original, scope):
        handler, receipt = create(s, original, scope)
        install(handler)
        s["state"][0] = replace(s["state"][0], independent_deadline_current=True)
        assert handler.invoke("create")["native_invoked"]
        handler.authority.close()
        assert membership(h).status_code == 200
        s["original"].lost = True
        s["state"][0] = replace(
            s["state"][0],
            source_current=False,
            independent_deadline_current=False,
            launch_fenced=True,
        )
        with restored(s, receipt, recovery_only=True) as retained:
            assert not retained.invoke("create")["native_invoked"]
            assert retained.invoke("kill")["native_invoked"]
            for role in ("timer", "anchor"):
                result = retained.stop_deadline(role)
                assert result["native_invoked"] and not result["release_verified"]
            with pytest.raises(RuntimeHandlerError):
                retained.invoke("start")
    assert [v for v in first.calls(s["root"]) if v != "state"] == ["create", "kill"]


def test_CPU_legacy_authority_cannot_acquire_unit_lease(base):
    s = base
    with first.caller(s) as (original, scope):
        handler, _ = first.create(s, original, scope)
        with pytest.raises(RuntimeDispatchError):
            with handler.authority.lease(s["target"], "deadline-anchor"):
                pass


def test_CPU_native_revocation_during_original_source_IO_precedes_unit_dispatch(setup, monkeypatch):
    s = setup
    with first.caller(s) as (original, scope):
        handler, _ = create(s, original, scope)
        refresh = s["original"]._refresh

        def revoke_after_source():
            result = refresh()
            s["state"][0] = replace(s["state"][0], permission_current=False)
            return result

        monkeypatch.setattr(s["original"], "_refresh", revoke_after_source)
        with pytest.raises(RuntimeHandlerError):
            handler.install_deadline("anchor")
        assert not handler.authority.journal.state()["operations"]
        assert s["unit_calls"] == first.calls(s["root"]) == []


@pytest.mark.parametrize("changed", ["anchor", "plan", "diagnostic", "callback"])
def test_CPU_signed_OS_reader_cannot_be_rebased_on_restore(setup, changed):
    s = setup
    with first.caller(s) as (original, scope):
        handler, receipt = create(s, original, scope)
        handler.authority.close()
        reader = s["reader"]
        if changed == "callback":

            def reader():
                return True
        elif changed == "anchor":
            reader.plan = replace(reader.plan, anchor_sha256="0" * 64)
        elif changed == "plan":
            reader.plan = replace(reader.plan, target=replace(s["target"], container_id="0" * 64))
        else:
            with pytest.raises(ValueError):
                replace(reader.plan, diagnostic=True)
            return
        with pytest.raises(bootstrap.RuntimeBootstrapError):
            central.restore(s, receipt, os_reader=reader)
        assert s["unit_calls"] == first.calls(s["root"]) == []
        assert bootstrap.inspect(s["directory"], receipt)["operations"] == {}


def test_CPU_deadline_helper_same_original_observation_not_release(setup):
    s = setup
    with first.caller(s) as (original, scope):
        handler, receipt = create(s, original, scope)
        install(handler)
        handler.installer.clock = lambda: s["target"].binding.deadline
        result = handler.observe_deadline_helper()
        assert result["invocations"] == {"helper": "03" * 16}
        assert not result["release_verified"] and not result["accounting_eligible"]
        handler.authority.close()
        assert (
            bootstrap.inspect(s["directory"], receipt)["operations"]["deadline-helper"] == "Known"
        )
        assert first.calls(s["root"]) == []


@pytest.fixture
def source_setup(h, sandbox, tmp_path, elf, oracle, monkeypatch):
    launch.original_go_manager.__wrapped__(oracle, monkeypatch)
    member, now = sandbox
    remote = central.remote(h, now)

    def approved_fixture(target):
        return member_fixture(target, remote.prepare_member(target, current=lambda: None))

    monkeypatch.setattr(execution, "member_fixture", approved_fixture)
    monkeypatch.setattr(launch, "NOW", now)
    fixture = launch.setup.__wrapped__(member, tmp_path, elf, monkeypatch)
    s = next(fixture)
    original = OriginalSandboxMemberPreparation(
        s["source"].member,
        remote,
        s["original"].graph.upstream,
        creation_lease=s["original"].creation_lease,
        current=lambda: None,
    )
    original.accept(json.loads(s["original"].graph.receipt))
    s["original"] = original
    s["factory"].update(preparation=original, permission_remote=remote)
    s = configure(s, monkeypatch)
    s["plan_inputs"] = capture(s["source"], original, **s["arguments"])
    # Existing fixture first() uses this field for the deferred input, not the OS plan.
    os_plan = s["plan"]
    s["plan"] = s["plan_inputs"]
    s["os_plan"] = os_plan
    init = SystemdDeadlineInstaller.__init__

    def fixture_installer(installer, *args, **kwargs):
        init(installer, *args, **kwargs)
        installer.run = s["run"]

    monkeypatch.setattr(SystemdDeadlineInstaller, "__init__", fixture_installer)
    try:
        yield s
    finally:
        fixture.close()


@pytest.mark.parametrize("result", ["success", "loss", "native-not-current", "unit-replaced"])
def test_CPU_original_first_source_installs_retained_units_before_native_and_keeps_loss(
    source_setup, result
):
    s = source_setup

    def effect(args):
        if any(v == "--unit=" + s["os_plan"].stop_service for v in args):
            if result == "loss":
                raise OSError("TEST original timer result lost")
            # Explicit TEST native provider, never promote OS metadata in product.
            s["state"][0] = replace(
                s["state"][0], independent_deadline_current=result != "native-not-current"
            )
            if result == "unit-replaced":
                s["values"][s["root_path"], "Unit", "InvocationID"]["data"] = [4] * 16

    s["unit_hooks"][0] = effect
    assert not s["rootfs"].exists()
    launch.mount(s)
    with launch.origin_scope(s) as origin, launch.child(s) as (pid, prefix):
        authorizer = launch.first(s, origin, prefix)
        if result == "loss":
            with pytest.raises(ValueError):
                with launch.scope(authorizer, pid, launch.argv(s)):
                    pass
            assert authorizer.started and authorizer.node is not None and authorizer.bound is None
            handler = authorizer.node.handler
            assert (
                handler.authority.journal.state()["operations"]["deadline-timer"]["exit_code"]
                is None
            )
            directory = str(handler.authority.journal.directory)
            handler.authority.close()
            assert (
                bootstrap.inspect(directory, authorizer.receipt)["operations"]["deadline-timer"]
                == "Unresolved"
            )
            assert first.calls(s["root"]) == []
        elif result != "success":
            with pytest.raises(ValueError):
                with launch.scope(authorizer, pid, launch.argv(s)):
                    pass
            assert authorizer.started and authorizer.node is not None
            assert len(s["unit_calls"]) == 2
            entries = authorizer.node.handler.authority.journal.state()["operations"]
            # Replacement may be detected by the installer's final readback
            # even before binding the CRI authorizer. Preserve that uncertainty.
            if result == "unit-replaced":
                assert authorizer.bound is None and entries["deadline-timer"]["exit_code"] is None
            else:
                assert authorizer.bound is not None and entries["deadline-timer"]["exit_code"] == 0
            assert "create" not in entries
            assert first.calls(s["root"]) == []
        else:
            with launch.scope(authorizer, pid, launch.argv(s)) as (handler, _):
                assert len(s["unit_calls"]) == 2
                assert handler.invoke("create")["native_invoked"]
            assert [v for v in first.calls(s["root"]) if v != "state"] == ["create"]
