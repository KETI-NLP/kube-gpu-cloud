"""Real signed journal; PID1/root/OS/kernel positives are explicit TEST ports.

No host unit, BPF/GPU effect, native current grant, physical return or settlement.
"""

import copy
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace
from types import SimpleNamespace

import pytest
import test_runtime_cri as cri
import test_scoped_runtime_guard as fixture
from gpu_platform_agent import runtime_gpu_deadline_kernel as k
from gpu_platform_agent import runtime_sandbox_kernel as common
from gpu_platform_agent.runtime_cri_peer import ShimIdentity
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from gpu_platform_agent.runtime_gpu_host_admission import OriginalGPUHostAdmission
from gpu_platform_agent.runtime_gpu_host_runtime import OriginalGPUHostRuntime
from gpu_platform_agent.scoped_runc import opened
from gpu_platform_agent.scoped_runtime_guard import CurrentRuntime
from gpu_platform_agent.systemd_deadline_install import (
    DeadlineInstallError,
    SystemdDeadlineInstaller,
)
from gpu_platform_agent.systemd_private_manager import PrivateManagerPolicy, PrivateSystemdManager
from gpu_platform_evidence import generate
from gpu_platform_evidence import runtime_gpu_deadline_kernel as contract
from gpu_platform_evidence.runtime_allocation import INTENT
from runtime_private_deadline_fixture import configure as configure_private
from test_runtime_sandbox_deadline_install import os_fixture
from test_workload_compiler import NOW

target = fixture.target


@pytest.fixture
def setup(target, tmp_path, monkeypatch):
    app = replace(cri.class_target(target), allocation_binding_profile=INTENT)
    s = os_fixture(app, gpu_managed=True)
    plan, reader = s["plan"], s["reader"]
    group = common.CgroupIdentity(17, 19, 0, 0, 0o40755)
    anchor = ShimIdentity(
        100,
        1,
        123,
        app.boot_id,
        0,
        0,
        plan.anchor_sha256,
        plan.anchor_group,
        ((1, 2), (3, 4), (5, 6)),
    )
    init = replace(anchor, pid=1, parent_pid=0, cgroup="/init.scope", executable_sha256="a" * 64)
    creator = replace(
        init,
        pid=os.getpid(),
        parent_pid=1,
        cgroup=plan.anchor_group.rsplit("/", 1)[0] + "/TEST-creator",
    )
    shim = replace(creator, pid=101, parent_pid=creator.pid)
    state = dict(anchor=anchor, group=group, manager=init, live=True, captures=0, handles=[])

    class Held:
        def __init__(self, original):
            self.original, self.closed = original, False
            state["handles"].append(self)
            self.inspect()

        def inspect(self):
            if self.closed or not state["live"]:
                raise OSError("TEST original kernel handle lost")
            return state["anchor"] if type(self.original) is ShimIdentity else state["group"]

        def close(self):
            self.closed = True

    def identity(pid):
        if pid == 100:
            state["captures"] += 1
            return state["anchor"]
        assert pid == 1
        return state["manager"]

    @contextmanager
    def capture_group(path, *, directory):
        assert path == "/sys/fs/cgroup" + plan.anchor_group and directory
        with opened("/sys/fs/cgroup", directory=True) as fd:
            yield fd  # TEST projection only; real group creation/inode authority is absent.

    monkeypatch.setattr(common, "KernelProcessHandle", Held)

    def held_group(path, original, *, kernel_fd=None):
        if kernel_fd is not None:
            assert os.fstat(kernel_fd).st_ino > 0  # TEST projection, not an actual GPU cgroup.
        return Held(original)

    monkeypatch.setattr(common, "CgroupHandle", held_group)
    monkeypatch.setattr(common.ShimIdentity, "inspect_kernel", identity)
    monkeypatch.setattr(k, "opened", capture_group)
    monkeypatch.setattr(k.CgroupIdentity, "read", lambda fd: state["group"])
    manager = object.__new__(PrivateSystemdManager)
    manager.owner_pid, manager.lock, manager.host = os.getpid(), threading.RLock(), False
    manager.plan, manager.controller, manager.worker = plan, creator, shim
    manager.policy = PrivateManagerPolicy(init, "a" * 64, "/TEST/libsystemd.so", "b" * 64)
    manager._current = lambda: None  # TEST original private PID1/stream port only.
    configure_private(s, manager, monkeypatch)
    read = reader.run

    def command(self, args):
        assert self is manager
        return (
            read(args)
            if args[0] == "/usr/bin/busctl"
            and "get-property" in args
            or (args[0] == "/usr/bin/busctl" and "GetUnit" in args)
            else s["run"](args)
        )

    monkeypatch.setattr(PrivateSystemdManager, "__call__", command)
    reader.run = manager
    owner = SimpleNamespace(metadata=threading.RLock(), creator_identity=creator)
    runtime = object.__new__(OriginalGPUHostRuntime)
    runtime.owner, runtime.lock = owner, threading.RLock()
    runtime.host = SimpleNamespace(
        plan=SimpleNamespace(scope=app.scope, sha256="c" * 64),
        manager=SimpleNamespace(policy=manager.policy),
    )
    runtime.current = runtime._admission = lambda: None  # TEST S1/root/creator positives.
    runtime.admission = OriginalGPUHostAdmission(runtime)
    key = generate()[0]
    current = [CurrentRuntime(app.sha256, app.scope, True, True, False, False, False, True)]
    authority = RuntimeDispatchAuthority(
        tmp_path / "journal",
        app,
        "d" * 64,
        key,
        current_reader=lambda target, operation: current[0],
        create=True,
    )
    authority.bind_gpu_host_admission(runtime.admission)
    installer = SystemdDeadlineInstaller(authority, reader, clock=lambda: NOW)
    installer.require_gpu_kernel(runtime, shim)
    s.update(
        target=app,
        state=state,
        manager=manager,
        runtime=runtime,
        shim=shim,
        current=current,
        authority=authority,
        installer=installer,
        key=key,
    )
    yield s
    s["authority"].close()


def reopen(s):
    old = s["authority"]
    old.close()
    authority = RuntimeDispatchAuthority(
        old.journal.directory,
        s["target"],
        "d" * 64,
        s["key"],
        current_reader=lambda target, operation: s["current"][0],
    )
    authority.bind_gpu_host_admission(s["runtime"].admission)
    s["authority"] = authority
    return SystemdDeadlineInstaller(authority, s["reader"], clock=lambda: NOW)


def install(s):
    s["installer"].install("anchor")
    s["installer"].install("timer")


def test_first_capture_keeps_original_group_FD_until_custody_owns_duplicate(setup, monkeypatch):
    s = setup
    s["installer"].install("anchor")

    def initialize(self, reader, snapshot, *, group_fd):
        assert os.fstat(group_fd).st_ino > 0  # Still inside ORIGINAL opened context.
        self.retained_group_fd = group_fd

    monkeypatch.setattr(common._SandboxKernelCustody, "__init__", initialize)
    held = k.GPUDeadlineAnchorCustody.capture(s["reader"], "01" * 16)
    assert held.retained_group_fd > 2
    with pytest.raises(OSError):
        os.fstat(held.retained_group_fd)  # TEST constructor deliberately skipped duplication.


def test_first_original_GPU_capture_transfer_same_journal_then_signed_restart_without_grant(setup):
    s = setup
    installer, authority = s["installer"], s["authority"]
    assert installer.run is s["manager"]
    installer.install("anchor")
    held = authority.gpu_deadline_anchor_custody
    original_handles = held.anchor, held.group
    installer.install("timer")
    custody = authority.gpu_deadline_kernel_custody
    assert (custody.anchor, custody.group) == original_handles and held.anchor is held.group is None
    raw = custody.original.record()
    assert k.GPUKernelSnapshot.from_record(json.loads(json.dumps(raw))) == custody.original
    history = authority.journal.bundle()
    assert [row["body"]["kind"] for row in history["records"]] == [
        "Dispatch",
        "Observation",
        "GPUDeadlineAnchor",
        "Receipt",
        "Dispatch",
        "Observation",
        "GPUDeadlineKernel",
        "Receipt",
    ]
    assert s["state"]["captures"] == 1 and len(s["state"]["handles"]) == 2
    assert installer.launch_gate().inspect(s["target"])["independent_deadline_verified"] is False
    with authority.lease(s["target"], "state") as lease:
        assert not lease.current().independent_deadline_current
    for role in ("anchor", "timer"):
        assert not installer.install(role)["native_invoked"]
    restarted = reopen(s)
    assert all(h.closed for h in original_handles)
    assert restarted.launch_gate().kernel_custody.original.record() == raw
    assert s["authority"].journal.bundle() == history and s["state"]["captures"] == 1
    assert len(s["unit_calls"]) == 2
    assert not any(
        s["authority"].journal.state()[name]
        for name in ("accounting_eligible", "release_verified", "execution_enabled")
    )


def test_32_competing_GPU_installations_one_original_anchor_timer_capture(setup):
    s = setup
    with ThreadPoolExecutor(8) as pool:
        anchors = list(pool.map(lambda _: s["installer"].install("anchor"), range(32)))
        timers = list(pool.map(lambda _: s["installer"].install("timer"), range(32)))
    assert (
        sum(v["native_invoked"] for v in anchors) == sum(v["native_invoked"] for v in timers) == 1
    )
    assert len(s["unit_calls"]) == 2 and s["state"]["captures"] == 1
    assert s["authority"].journal.state()["sequence"] == 8


@pytest.mark.parametrize("mode", ["same", "exit", "pid-reuse", "group-inode", "manager-namespace"])
def test_original_anchor_restart_never_recaptures_or_adopts_current_match(setup, monkeypatch, mode):
    s = setup
    s["installer"].install("anchor")
    history = s["authority"].journal.bundle()
    restarted = reopen(s)
    monkeypatch.setattr(
        k.GPUDeadlineAnchorCustody, "capture", lambda *_: pytest.fail("no recapture")
    )
    if mode == "exit":
        s["state"]["live"] = False
    elif mode == "pid-reuse":
        s["state"]["anchor"] = replace(s["state"]["anchor"], start_ticks=124)
    elif mode == "group-inode":
        s["state"]["group"] = replace(s["state"]["group"], inode=20)
    elif mode == "manager-namespace":
        s["state"]["manager"] = replace(
            s["state"]["manager"], namespaces=((7, 8), (9, 10), (11, 12))
        )
    if mode == "same":
        assert restarted.install("timer")["native_invoked"]
        assert len(s["unit_calls"]) == 2
    else:
        with pytest.raises(DeadlineInstallError):
            restarted.install("timer")
        assert len(s["unit_calls"]) == 1 and s["authority"].journal.bundle() == history
    assert s["state"]["captures"] == 1


@pytest.mark.parametrize("stage", ["GPUDeadlineAnchor", "GPUDeadlineKernel"])
@pytest.mark.parametrize("committed", [False, True])
def test_GPU_kernel_record_reply_loss_keeps_Unresolved_and_no_native_retry(
    setup, monkeypatch, stage, committed
):
    s = setup
    role = "anchor" if stage == "GPUDeadlineAnchor" else "timer"
    if role == "timer":
        s["installer"].install("anchor")
    append = s["authority"].journal.append

    def loss(kind, *args):
        if kind == stage:
            if committed:
                append(kind, *args)
            raise OSError("TEST private original publication error")
        return append(kind, *args)

    with monkeypatch.context() as patch:
        patch.setattr(s["authority"].journal, "append", loss)
        with pytest.raises(DeadlineInstallError):
            s["installer"].install(role)
    history, count = s["authority"].journal.bundle(), len(s["unit_calls"])
    state = s["authority"].journal.state()
    assert state["operations"]["deadline-" + role]["exit_code"] is None
    assert (
        ("deadline_anchor" if role == "anchor" else "deadline_kernel") in state
        if committed
        else ("deadline_anchor" if role == "anchor" else "deadline_kernel") not in state
    )
    restarted = reopen(s)
    with pytest.raises(DeadlineInstallError, match="Unresolved"):
        restarted.install(role)
    assert s["authority"].journal.bundle() == history and len(s["unit_calls"]) == count
    assert s["state"]["captures"] == 1


@pytest.mark.parametrize(
    "field", ["profile", "extra", "birth", "namespaces", "parent", "timer", "scope"]
)
def test_GPU_kernel_closed_original_record_rejects_foreign_fields(setup, field):
    s = setup
    install(s)
    raw = copy.deepcopy(s["authority"].journal.state()["deadline_kernel"])
    if field == "profile":
        raw["profile"] = "runtime-sandbox-deadline-kernel/v1"
    elif field == "extra":
        raw["physical_release_verified"] = True
    elif field == "birth":
        raw["anchor"]["start_ticks"] = True
    elif field == "namespaces":
        raw["anchor"]["namespaces"] = [[1, 2]]
    elif field == "parent":
        raw["anchor"]["cgroup"] = "/system.slice/" + s["plan"].service
    elif field == "timer":
        raw["timer_invocation"] = raw["service_invocation"]
    else:
        raw["target_sha256"] = True
    with pytest.raises(ValueError):
        k.GPUKernelSnapshot.from_record(raw)


@pytest.mark.parametrize(
    "change", ["manager", "worker", "controller", "policy", "plan", "mode-pin"]
)
def test_GPU_new_installation_requires_same_original_private_manager_before_effect(setup, change):
    s = setup
    history = s["authority"].journal.bundle()
    if change == "manager":
        s["reader"].run = lambda args: b""
    elif change == "worker":
        s["manager"].worker = replace(s["shim"], start_ticks=s["shim"].start_ticks + 1)
    elif change == "controller":
        s["manager"].controller = replace(s["manager"].controller, start_ticks=124)
    elif change == "policy":
        s["manager"].policy = replace(s["manager"].policy, library_sha256="f" * 64)
    elif change == "plan":
        s["manager"].plan = replace(s["plan"], anchor_sha256="f" * 64)
    else:
        s["authority"].gpu_deadline_reader_pin = None
    with pytest.raises(ValueError):
        s["installer"].require_gpu_kernel(s["runtime"], s["shim"])
    assert s["authority"].journal.bundle() == history and s["unit_calls"] == []


def test_CPU_GPU_kernel_profiles_and_custody_cannot_cross(setup):
    s = setup
    install(s)
    original = s["authority"].gpu_deadline_kernel_custody.original
    with pytest.raises(ValueError):
        common.SandboxKernelSnapshot.from_record(original.record())
    with pytest.raises(ValueError):
        common.SandboxDeadlineKernelCustody(s["reader"], original)
    with pytest.raises(ValueError):
        contract.snapshot(original.record() | {"profile": "runtime-sandbox-deadline-kernel/v1"})


def test_legacy_unmarked_GPU_units_are_not_upgraded_to_original_kernel_custody(setup):
    from gpu_platform_evidence import digest

    s = setup
    installer = s["installer"]
    # Explicit historical TEST receipt, never a production opt-out.
    command = installer.plan.commands(NOW)[0]
    installer._append(
        "Dispatch",
        "deadline-anchor",
        {
            "operation": "deadline-anchor",
            "target_sha256": s["target"].sha256,
            "plan_sha256": s["plan"].sha256,
            "command_sha256": digest(command),
        },
    )
    s["run"](command)
    installer._append(
        "Observation",
        "deadline-anchor",
        {"operation": "deadline-anchor", "invocations": {"anchor": "01" * 16}},
    )
    installer._append(
        "Receipt",
        "deadline-anchor",
        {"operation": "deadline-anchor", "exit_code": 0, "invocations": {"anchor": "01" * 16}},
    )
    history = s["authority"].journal.bundle()
    with pytest.raises(DeadlineInstallError):
        installer.require_gpu_kernel(s["runtime"], s["shim"])
    assert s["authority"].journal.bundle() == history and s["state"]["captures"] == 0


@pytest.mark.parametrize("stage", ["GPUDeadlineAnchor", "GPUDeadlineKernel"])
def test_permission_revoked_after_original_kernel_record_retains_Unresolved_without_replay(
    setup, monkeypatch, stage
):
    s = setup
    role = "anchor" if stage == "GPUDeadlineAnchor" else "timer"
    if role == "timer":
        s["installer"].install("anchor")
    original = s["authority"].journal.append

    def revoked(kind, *args):
        result = original(kind, *args)
        if kind == stage:
            s["current"][0] = replace(s["current"][0], permission_current=False)
        return result

    monkeypatch.setattr(s["authority"].journal, "append", revoked)
    with pytest.raises(DeadlineInstallError):
        s["installer"].install(role)
    history = s["authority"].journal.bundle()
    assert s["authority"].journal.state()["operations"]["deadline-" + role]["exit_code"] is None
    assert "deadline_anchor" in s["authority"].journal.state()
    count = len(s["unit_calls"])
    with pytest.raises(DeadlineInstallError):
        s["installer"].install(role)
    assert s["authority"].journal.bundle() == history and len(s["unit_calls"]) == count


@pytest.mark.parametrize("field", ["target_kind", "anchor_kind", "kernel_kind"])
def test_GPU_custody_type_policy_drift_is_not_a_CPU_fallback(setup, field):
    s = setup
    install(s)
    held = s["authority"].gpu_deadline_kernel_custody
    history = s["authority"].journal.bundle()
    setattr(held, field, object)
    with pytest.raises(ValueError):
        held.inspect(s["target"])
    assert s["authority"].journal.bundle() == history


def test_GPU_timer_cannot_mix_CPU_identity_profile_in_same_signed_journal(setup):
    from gpu_platform_evidence import digest
    from gpu_platform_evidence import runtime_dispatch as dispatch
    from gpu_platform_evidence.runtime_sandbox_kernel import ANCHOR_PROFILE as CPU_PROFILE

    s = setup
    s["installer"].install("anchor")
    journal = s["authority"].journal
    history = journal.bundle()
    with pytest.raises(ValueError):
        journal.append(
            "Dispatch",
            dispatch.operation_id(journal.binding, "deadline-timer"),
            {
                "operation": "deadline-timer",
                "target_sha256": s["target"].sha256,
                "plan_sha256": s["plan"].sha256,
                "command_sha256": digest(s["plan"].commands(NOW)[1]),
                "kernel_identity_profile": CPU_PROFILE,
            },
        )
    assert journal.bundle() == history and len(s["unit_calls"]) == 1
