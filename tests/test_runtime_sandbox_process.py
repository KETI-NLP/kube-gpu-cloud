"""Original native State continuity; positive CPU/kernel/rights are fixtures."""

import hashlib
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace

import pytest
import test_runtime_sandbox_execution as execution
from gpu_platform_agent import runtime_sandbox_process as p
from gpu_platform_agent import scoped_runtime_guard as guard
from gpu_platform_agent.scoped_runc import sealed_binary
from gpu_platform_evidence import runtime_dispatch as contract
from runtime_sandbox_process_fixture import configure_process, state_output
from test_workload_compiler import NOW

target = execution.target
elf = execution.elf
base = execution.setup


@pytest.fixture
def setup(base, monkeypatch):
    s = base
    configure_process(s, monkeypatch)

    def base_reader(target, operation):
        if s.get("recursive", False):
            return s["reader"](target, operation)
        return s["state"][0]

    s["authority"].current_reader = base_reader
    s["reader"] = p.SandboxNativeCurrentReader(s["authority"], s["adapter"], clock=lambda: NOW)
    return s


def invoke(s, operation):
    return s["adapter"].invoke(operation, clock=lambda: NOW)


def calls(s):
    return execution.native_fixture.calls(s["root"])


def reopen(s):
    authority = execution.reopen(s)
    s["reader"] = p.SandboxNativeCurrentReader(authority, s["adapter"], clock=lambda: NOW)
    return authority


def test_automatic_original_create_capture_before_receipt_start_and_known_no_new_capture(setup):
    s = setup
    value = invoke(s, "create")
    assert value["native_invoked"] and value["physical_release_verified"] is False
    raw = s["authority"].journal.state()["sandbox_process"]
    assert raw == s["reader"].custody.original.record()
    assert s["authority"].journal.state()["operations"]["create"]["process_identity_required"]
    records = s["authority"].journal.bundle()["records"]
    assert [r["body"]["kind"] for r in records] == ["Dispatch", "SandboxProcess", "Receipt"]
    assert len(s["process_fixture"]["handles"]) == 2
    captured = s["process_fixture"]["captures"]
    assert not invoke(s, "create")["native_invoked"]
    assert s["process_fixture"]["captures"] == captured
    assert invoke(s, "start")["native_invoked"]
    assert len(s["process_fixture"]["handles"]) == 2


@pytest.mark.parametrize(
    "changed", ["pid", "start", "group", "namespace", "uid", "boot", "exit", "stopped"]
)
def test_replaced_or_absent_original_process_denies_new_start_not_owned_cleanup(setup, changed):
    s = setup
    invoke(s, "create")
    original = s["process_fixture"]["process"]
    if changed == "pid":
        state_output(s, pid=201)
    elif changed == "stopped":
        state_output(s, status="stopped", pid=0)
    elif changed == "exit":
        s["process_fixture"]["live"] = False
    elif changed == "group":
        s["process_fixture"]["group"] = replace(s["process_fixture"]["group"], inode=99)
    else:
        field, value = {
            "start": ("start_ticks", 322),
            "namespace": (
                "namespaces",
                ((2, 3), (4, 5), (6, 7), (8, 9), (10, 11), (12, 13), (14, 15)),
            ),
            "uid": ("uid", 1),
            "boot": ("boot_id", "11111111-1111-4111-8111-111111111111"),
        }[changed]
        s["process_fixture"]["process"] = replace(original, **{field: value})
    history = s["authority"].journal.bundle()
    with pytest.raises(guard.RuntimeGuardError):
        invoke(s, "start")
    assert s["authority"].journal.bundle() == history
    assert invoke(s, "kill")["native_invoked"]
    assert [v for v in calls(s) if v != "state"] == ["create", "kill"]


@pytest.mark.parametrize("committed", [False, True])
def test_publication_loss_keeps_unresolved_original_no_adoption_or_reexecution(
    setup, monkeypatch, committed
):
    s = setup
    append = s["authority"].journal.append

    def loss(kind, *args):
        if kind == "SandboxProcess":
            if committed:
                append(kind, *args)
            raise OSError("TEST publication reply lost")
        return append(kind, *args)

    with monkeypatch.context() as patch:
        patch.setattr(s["authority"].journal, "append", loss)
        with pytest.raises(guard.RuntimeGuardError):
            invoke(s, "create")
    history = s["authority"].journal.bundle()
    assert s["authority"].journal.state()["operations"]["create"]["exit_code"] is None
    assert ("sandbox_process" in s["authority"].journal.state()) is committed
    with reopen(s):
        with pytest.raises(guard.RuntimeGuardError):
            invoke(s, "create")
        assert s["adapter"].authority.journal.bundle() == history
        assert invoke(s, "delete")["native_invoked"]
    assert calls(s).count("create") == 1


def test_signed_restore_uses_exact_original_only_and_known_survives_exit(setup):
    s = setup
    invoke(s, "create")
    raw = s["authority"].journal.state()["sandbox_process"]
    with reopen(s):
        assert invoke(s, "start")["native_invoked"]
        assert s["reader"].custody.original.record() == raw
        s["process_fixture"]["live"] = False
        assert not invoke(s, "create")["native_invoked"]
        assert not invoke(s, "start")["native_invoked"]


@pytest.mark.parametrize(
    "field",
    [
        "permission_current",
        "ownership_current",
        "source_current",
        "independent_deadline_current",
        "launch_fenced",
    ],
)
def test_kernel_and_state_never_mint_native_permission_source_deadline_or_fence(setup, field):
    s = setup
    invoke(s, "create")
    s["state"][0] = replace(s["state"][0], **{field: field == "launch_fenced"})
    history = s["authority"].journal.bundle()
    with pytest.raises(guard.RuntimeGuardError):
        invoke(s, "start")
    assert s["authority"].journal.bundle() == history
    assert "start" not in calls(s)


def test_marker_cannot_drop_reader_or_swallow_raw_publication(setup, monkeypatch):
    s = setup
    append = s["authority"].journal.append

    def omit(kind, *args):
        return s["authority"].journal.state() if kind == "SandboxProcess" else append(kind, *args)

    monkeypatch.setattr(s["authority"].journal, "append", omit)
    with pytest.raises(guard.RuntimeGuardError):
        invoke(s, "create")
    assert s["authority"].journal.state()["operations"]["create"]["exit_code"] is None
    s["authority"].current_reader = lambda *_: s["state"][0]
    with pytest.raises(guard.RuntimeGuardError):
        invoke(s, "kill")


def test_32_competitors_one_create_two_original_handles_no_recursive_state(setup):
    s = setup
    with ThreadPoolExecutor(max_workers=8) as pool:
        values = list(pool.map(lambda _: invoke(s, "create"), range(32)))
    assert sum(v["native_invoked"] for v in values) == 1
    assert calls(s).count("create") == 1
    assert len(s["process_fixture"]["handles"]) == 2


@pytest.mark.parametrize("mode", ["recursive", "replacement"])
def test_recursive_original_reader_rejected_not_recursion_limit(setup, mode):
    s = setup
    original = s["reader"].original_reader

    if mode == "recursive":
        s["recursive"] = True
    else:
        s["reader"].original_reader = lambda *_: s["state"][0]
    with pytest.raises(guard.RuntimeGuardError):
        invoke(s, "create")
    assert s["authority"].journal.bundle()["records"] == []
    s["reader"].original_reader = original


def test_actual_read_only_pidfd_continuity_exit_is_not_physical_release():
    # Actual kernel, local sleep only; no cgroup/systemd or native-container write.
    with subprocess.Popen(
        ["/usr/bin/sleep", "30"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    ) as child:
        original = p.NativeProcessIdentity.inspect_kernel(child.pid)
        with p._InitHandle(original) as held:
            assert held.inspect() == original
            child.terminate()
            child.wait(timeout=3)
            with pytest.raises(p.SandboxProcessError):
                held.inspect()


def test_actual_memfd_init_inspection_does_not_confuse_anonymous_exec_with_pid_reuse():
    with open("/usr/bin/sleep", "rb") as stream:
        approved = hashlib.sha256(stream.read()).hexdigest()
    with sealed_binary("/usr/bin/sleep", approved) as fd:
        with subprocess.Popen(
            [f"/proc/self/fd/{fd}", "30"],
            pass_fds=(fd,),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ) as child:
            try:
                original = p.NativeProcessIdentity.inspect_kernel(child.pid)
                with p._InitHandle(original) as held:
                    assert held.inspect() == original
            finally:
                child.terminate()
                child.wait(timeout=3)


@pytest.mark.parametrize("stage", ["State", "post_capture", "failed_native"])
def test_capture_or_native_failure_never_publishes_success_process(setup, monkeypatch, stage):
    s = setup
    if stage == "State":
        state_output(s, status="running")
    elif stage == "failed_native":
        s["root"].joinpath("behavior").write_text("exit7")
        assert invoke(s, "create")["native_exit_code"] == 7
        assert "sandbox_process" not in s["authority"].journal.state()
        assert s["process_fixture"]["handles"] == []
        return
    else:
        original_inspect = p.SandboxProcessCustody.inspect

        def revoke(held, state=None):
            result = original_inspect(held, state)
            if state is not None:
                s["state"][0] = replace(s["state"][0], permission_current=False)
            return result

        monkeypatch.setattr(p.SandboxProcessCustody, "inspect", revoke)
    with pytest.raises(guard.RuntimeGuardError):
        invoke(s, "create")
    assert s["authority"].journal.state()["operations"]["create"]["exit_code"] is None
    assert "sandbox_process" not in s["authority"].journal.state()
    s["authority"].close()
    assert all(h.closed for h in s["process_fixture"]["handles"])


def test_closed_process_contract_original_scope_and_duplicate_record(setup):
    s = setup
    invoke(s, "create")
    raw = s["authority"].journal.state()["sandbox_process"]
    assert p.SandboxProcessSnapshot.from_record(raw).record() == raw
    with pytest.raises(p.SandboxProcessError):
        p.SandboxProcessSnapshot.from_record(raw | {"permission_current": True})
    with pytest.raises(ValueError):
        s["authority"].journal.append(
            "SandboxProcess", contract.process_record_id(s["authority"].journal.binding, raw), raw
        )


def test_missing_original_native_success_frame_cannot_adopt_state_into_unresolved(setup):
    s = setup
    with s["authority"].lease(s["target"], "create") as lease:
        lease.intent()  # TEST pending original dispatch, no native effect.
        with pytest.raises(p.SandboxProcessError):
            s["reader"].after_create()
    assert "sandbox_process" not in s["authority"].journal.state()
    assert s["process_fixture"]["handles"] == []
    assert calls(s) == []
