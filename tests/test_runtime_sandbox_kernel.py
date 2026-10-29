"""Read-only actual cgroup2/pidfd plus explicitly synthetic unit/kernel cases.

No unit/cgroup installation, native execution grant, GPU or pilot acceptance.
"""

import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import replace

import pytest
import test_runtime_cri as cri
import test_scoped_runtime_guard as fixture
from gpu_platform_agent import runtime_sandbox_kernel as k
from gpu_platform_agent.runtime_cri_peer import CRIPeerError, KernelProcessHandle, ShimIdentity
from gpu_platform_agent.runtime_deadline_gate import RuntimeDeadlineError, RuntimeDeadlineGate
from gpu_platform_agent.runtime_sandbox_execution import SandboxExecutionTarget
from gpu_platform_agent.runtime_sandbox_member import SandboxMemberTarget
from gpu_platform_agent.scoped_runc import opened
from gpu_platform_agent.systemd_deadline import DeadlineError
from test_runtime_sandbox_deadline_install import os_fixture
from test_workload_compiler import NOW

target = fixture.target


@pytest.fixture
def setup(target, monkeypatch):
    app = cri.class_target(target)
    member = SandboxMemberTarget(
        app.binding,
        app.group_id,
        app.generation,
        app.rank,
        app.boot_id,
        app.pod_uid,
        app.start_before,
    )
    cpu = SandboxExecutionTarget(member, "a" * 64, "b" * 64, "c" * 64, "d" * 64)
    s = os_fixture(cpu)
    s["active"].update(s["paths"])
    anchor = ShimIdentity(
        100,
        1,
        123,
        cpu.scope.boot_id,
        0,
        0,
        s["plan"].anchor_sha256,
        "/system.slice/" + s["plan"].service,
        ((1, 2), (3, 4), (5, 6)),
    )
    group = k.CgroupIdentity(17, 19, 0, 0, 0o40755)
    original = k.SandboxKernelSnapshot(
        s["plan"].sha256, cpu.sha256, "01" * 16, "02" * 16, anchor, group
    )
    state = {
        "anchor": anchor,
        "group": group,
        "manager": replace(anchor, pid=1, parent_pid=0),
        "closed": [],
    }

    class Held:
        def __init__(self, original):
            self.original = original
            self.closed = False

        def inspect(self):
            if self.closed:
                raise OSError("TEST private lost handle")
            return state["anchor"] if type(self.original) is ShimIdentity else state["group"]

        def close(self):
            self.closed = True
            state["closed"].append(self.original)

    monkeypatch.setattr(k, "KernelProcessHandle", Held)  # explicit TEST kernel incarnation.
    monkeypatch.setattr(k, "CgroupHandle", lambda _group, pin: Held(pin))
    monkeypatch.setattr(k.ShimIdentity, "inspect_kernel", lambda _pid: state["manager"])
    s.update(target=cpu, original=original, state=state)
    return s


def gate(s, custody):
    return RuntimeDeadlineGate(
        s["reader"],
        service_invocation="01" * 16,
        timer_invocation="02" * 16,
        clock=lambda: NOW,
        kernel_custody=custody,
    )


@pytest.mark.parametrize("error_type", [KeyboardInterrupt, SystemExit])
@pytest.mark.parametrize("borrowed", [False, True])
def test_original_anchor_copy_is_closed_if_group_capture_is_interrupted(
    setup, monkeypatch, error_type, borrowed
):
    s = setup
    original = s["original"]
    snapshot = k.SandboxAnchorSnapshot(
        original.plan_sha256,
        original.target_sha256,
        original.service_invocation,
        original.anchor,
        original.cgroup,
    )
    opened = []
    kernel_handle = k.KernelProcessHandle

    def tracked(value):
        result = kernel_handle(value)
        opened.append(result)
        return result

    def interrupted(*_args, **_kwargs):
        raise error_type("TEST group acquisition interrupted after original anchor copy")

    monkeypatch.setattr(k, "KernelProcessHandle", tracked)
    monkeypatch.setattr(k, "CgroupHandle", interrupted)
    descriptor = os.open("/sys/fs/cgroup", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        with pytest.raises(error_type):
            k.SandboxDeadlineAnchorCustody(
                s["reader"], snapshot, **({"group_fd": descriptor} if borrowed else {})
            )
        assert len(opened) == 1 and opened[0].closed
        assert os.fstat(descriptor).st_ino > 0  # Borrowed source is never closed by failure.
    finally:
        for held in opened:
            if not held.closed:
                held.close()  # TEST teardown also cleans the reproducing baseline.
        os.close(descriptor)


def test_same_original_CPU_kernel_snapshot_roundtrip_gate_restart_without_grant(setup):
    s = setup
    raw = json.dumps(s["original"].record())
    pin = k.SandboxKernelSnapshot.from_record(json.loads(raw))
    assert pin == s["original"] and pin.sha256 == s["original"].sha256
    for _ in range(2):
        with k.SandboxDeadlineKernelCustody(s["reader"], pin) as custody:
            result = custody.inspect(s["target"])
            assert result["kernel_custody_matches"]
            assert result["snapshot_sha256"] == pin.sha256
            assert not any(v for n, v in result.items() if n.endswith(("verified", "authorized")))
            assert gate(s, custody).inspect(s["target"])["independent_deadline_verified"] is False
        with pytest.raises(k.SandboxKernelError):
            custody.inspect(s["target"])
    assert len(s["state"]["closed"]) == 4
    assert s["unit_calls"] == []


@pytest.mark.parametrize(
    "field",
    ["pid", "start_ticks", "boot_id", "uid", "gid", "executable_sha256", "cgroup", "namespaces"],
)
def test_original_process_replaced_moved_or_lost_is_not_adopted(setup, field):
    s = setup
    with k.SandboxDeadlineKernelCustody(s["reader"], s["original"]) as custody:
        values = dict(
            pid=101,
            start_ticks=124,
            boot_id="aaaaaaaa-aaaa-4aaa-aaaa-aaaaaaaaaaaa",
            uid=1,
            gid=1,
            executable_sha256="f" * 64,
            cgroup="/foreign",
            namespaces=((1, 2), (3, 4), (5, 7)),
        )
        s["state"]["anchor"] = replace(s["original"].anchor, **{field: values[field]})
        with pytest.raises(k.SandboxKernelError, match="^RuntimeSandboxKernelRejected$"):
            custody.inspect(s["target"])


@pytest.mark.parametrize("field", ["device", "inode", "mode"])
def test_same_path_different_original_cgroup_is_rejected(setup, field):
    s = setup
    with k.SandboxDeadlineKernelCustody(s["reader"], s["original"]) as custody:
        old = getattr(s["original"].cgroup, field)
        s["state"]["group"] = replace(
            s["original"].cgroup, **{field: old + (0o100 if field == "mode" else 1)}
        )
        with pytest.raises(k.SandboxKernelError):
            custody.inspect(s["target"])


@pytest.mark.parametrize("field", ["uid", "namespaces", "boot_id"])
def test_user_or_container_manager_namespace_cannot_be_production_custody(setup, field):
    s = setup
    with k.SandboxDeadlineKernelCustody(s["reader"], s["original"]) as custody:
        changed = dict(
            uid=1000,
            namespaces=((11, 12), (13, 14), (15, 16)),
            boot_id="aaaaaaaa-aaaa-4aaa-aaaa-aaaaaaaaaaaa",
        )
        s["state"]["manager"] = replace(s["state"]["manager"], **{field: changed[field]})
        with pytest.raises(k.SandboxKernelError):
            custody.inspect(s["target"])


@pytest.mark.parametrize(
    "mode", ["service", "timer", "pid", "group", "boot", "target", "plan", "closed", "fork"]
)
def test_original_unit_clock_scope_and_handle_losses_reject_without_mutation(
    setup, mode, monkeypatch
):
    s = setup
    with k.SandboxDeadlineKernelCustody(s["reader"], s["original"]) as custody:
        target = s["target"]
        if mode in {"service", "timer"}:
            path = s["root_path"] if mode == "service" else s["timer_path"]
            s["values"][path, "Unit", "InvocationID"]["data"] = [7] * 16
        elif mode in {"pid", "group"}:
            prop, value = ("MainPID", 101) if mode == "pid" else ("ControlGroup", "/foreign")
            s["values"][s["root_path"], "Service", prop]["data"] = value
        elif mode == "boot":
            s["reader"].boot = lambda: "aaaaaaaa-aaaa-4aaa-aaaa-aaaaaaaaaaaa"
        elif mode == "target":
            target = replace(target, receipt_sha256="e" * 64)
        elif mode == "plan":
            s["reader"].plan = replace(s["plan"], anchor_sha256="e" * 64)
        elif mode == "closed":
            custody.anchor.close()
        else:
            monkeypatch.setattr(k.os, "getpid", lambda: custody.owner_pid + 1)
        with pytest.raises(k.SandboxKernelError):
            custody.inspect(target)
        assert s["unit_calls"] == []


def test_constructor_failed_after_acquisition_closes_both_original_handles(setup):
    s = setup
    s["state"]["anchor"] = replace(s["original"].anchor, start_ticks=124)
    with pytest.raises(k.SandboxKernelError):
        k.SandboxDeadlineKernelCustody(s["reader"], s["original"])
    assert s["state"]["closed"] == [s["original"].cgroup, s["original"].anchor]


def test_concurrent_readers_do_not_create_units_or_rebase_original_record(setup):
    s = setup
    with k.SandboxDeadlineKernelCustody(s["reader"], s["original"]) as custody:
        with ThreadPoolExecutor(max_workers=8) as workers:
            values = list(workers.map(lambda _: custody.inspect(s["target"]), range(32)))
        assert len({v["snapshot_sha256"] for v in values}) == 1
    assert s["unit_calls"] == []


@pytest.mark.parametrize("mode", ["pid", "group", "invocation"])
def test_unit_changes_between_first_and_second_anchor_read_are_rejected(setup, mode):
    s = setup
    old = s["reader"]._get
    calls = [0]

    def read(path, interface, name, signature):
        value = old(path, interface, name, signature)
        if name == "MainPID":
            calls[0] += 1
            if calls[0] == 1:
                prop, new = (
                    ("MainPID", 101)
                    if mode == "pid"
                    else ("ControlGroup", "/foreign")
                    if mode == "group"
                    else ("InvocationID", [7] * 16)
                )
                iface = "Unit" if mode == "invocation" else "Service"
                s["values"][s["root_path"], iface, prop]["data"] = new
        return value

    s["reader"]._get = read
    with pytest.raises(DeadlineError):
        s["reader"].anchor_process("01" * 16)


@pytest.mark.parametrize("mode", ["removed", "metadata", "pin", "late"])
def test_connected_gate_cannot_drop_kernel_custody_or_survive_IO_settings_change(setup, mode):
    s = setup
    with k.SandboxDeadlineKernelCustody(s["reader"], s["original"]) as custody:
        g = gate(s, custody)
        if mode == "removed":
            g.kernel_custody = None
        elif mode == "pin":
            with pytest.raises(RuntimeDeadlineError):
                RuntimeDeadlineGate(
                    s["reader"],
                    service_invocation="07" * 16,
                    timer_invocation="02" * 16,
                    clock=lambda: NOW,
                    kernel_custody=custody,
                )
            return
        else:
            old = custody.inspect

            def changed(target):
                value = old(target)
                if mode == "late":
                    g.clock = lambda: target.start_before
                else:
                    s["values"][s["root_path"], "Service", "KillMode"]["data"] = "process"
                return value

            custody.inspect = changed  # TEST change during real gate sequence.
        with pytest.raises(RuntimeDeadlineError):
            g.inspect(s["target"])


def test_original_unit_mapping_changed_during_manager_kernel_read_rejects(setup, monkeypatch):
    s = setup
    with k.SandboxDeadlineKernelCustody(s["reader"], s["original"]) as custody:

        def changed(_pid):
            s["values"][s["root_path"], "Service", "MainPID"]["data"] = 101
            return s["state"]["manager"]

        monkeypatch.setattr(k.ShimIdentity, "inspect_kernel", changed)
        with pytest.raises(k.SandboxKernelError):
            custody.inspect(s["target"])


@pytest.mark.parametrize(
    "mode",
    [
        "extra",
        "profile",
        "pid_bool",
        "uid",
        "namespace_tuple",
        "group_owner",
        "group_mode",
        "same_invocation",
    ],
)
def test_snapshot_contract_closed_and_cannot_smuggle_authority_or_mutable_identity(setup, mode):
    value = setup["original"].record()
    if mode == "extra":
        value["independent_deadline_verified"] = True
    elif mode == "profile":
        value["profile"] = "foreign"
    elif mode == "pid_bool":
        value["anchor"]["pid"] = True
    elif mode == "uid":
        value["anchor"]["uid"] = 1000
    elif mode == "namespace_tuple":
        value["anchor"]["namespaces"] = tuple(value["anchor"]["namespaces"])
    elif mode == "group_owner":
        value["cgroup"]["owner"] = 1000
    elif mode == "group_mode":
        value["cgroup"]["mode"] |= 0o002
    else:
        value["timer_invocation"] = value["service_invocation"]
    with pytest.raises(k.SandboxKernelError):
        k.SandboxKernelSnapshot.from_record(value)


def test_actual_existing_cgroup2_inode_read_only_held_and_reopened():
    # Only the already mounted host root is read; no leaf creation or writes.
    with opened("/sys/fs/cgroup", directory=True) as fd:
        original = k.CgroupIdentity.read(fd)
    with k.CgroupHandle("/", original) as held:
        assert not os.get_inheritable(held.fd)
        assert held.inspect() == original
    with pytest.raises(k.SandboxKernelError):
        held.inspect()


def test_actual_tmp_directory_not_kernel_cgroup_even_with_same_mode_owner(tmp_path):
    fd = os.open(tmp_path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        with pytest.raises(k.SandboxKernelError):
            k.CgroupIdentity.read(fd)
    finally:
        os.close(fd)


def test_actual_original_sleep_pidfd_exit_cannot_be_numerically_readopted():
    with subprocess.Popen(["/usr/bin/sleep", "60"]) as child:
        original = ShimIdentity.inspect_kernel(child.pid)
        with KernelProcessHandle(original) as held:
            assert held.inspect() == original
            child.terminate()
            child.wait(timeout=5)
            with pytest.raises(CRIPeerError):
                held.inspect()


def test_held_cgroup_path_replacement_is_rejected_and_constructor_FD_is_closed(
    tmp_path, monkeypatch
):
    # TEST files stand in for cgroup identity only; never real cgroup changes.
    path = tmp_path / "original"
    path.mkdir()
    old_fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    replacement = [False]
    acquired = []
    original = k.CgroupIdentity(17, 19, 0, 0, 0o40755)

    @contextmanager
    def open_fixture(*_args, **_kwargs):
        fd = os.dup(old_fd)
        acquired.append(fd)
        try:
            yield fd
        finally:
            os.close(fd)

    def read_fixture(fd):
        # Held descriptor stays original; fresh pathname now points elsewhere.
        return replace(original, inode=20) if replacement[0] and fd == acquired[-1] else original

    monkeypatch.setattr(k, "opened", open_fixture)
    monkeypatch.setattr(k.CgroupIdentity, "read", read_fixture)
    try:
        with k.CgroupHandle("/TEST", original) as held:
            replacement[0] = True
            with pytest.raises(k.SandboxKernelError):
                held.inspect()
        with pytest.raises(OSError):
            os.fstat(acquired[-1])
        with pytest.raises(k.SandboxKernelError):
            k.CgroupHandle("/TEST", original)
    finally:
        os.close(old_fd)
