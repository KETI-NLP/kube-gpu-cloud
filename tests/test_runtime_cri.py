"""Real ELF stdio/PID + original journal; CRI/OS/current authority are fixtures."""

import hashlib
import json
import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

import pytest
import test_runtime_handler as fixtures
from gpu_platform_agent import runtime_bootstrap as bootstrap
from gpu_platform_agent import runtime_cri as cri
from gpu_platform_agent.scoped_runc import NativeTransportError, ScopedRunc
from gpu_platform_contracts.workload_bindings import ServingRuntimeClassBinding
from gpu_platform_evidence import canonical

target = fixtures.target
elf = fixtures.elf
native_setup = fixtures.native_setup
native_os = fixtures.native_os
head = fixtures.head


@pytest.fixture(scope="module")
def cri_elf(tmp_path_factory):
    compiler = shutil.which("cc")
    assert compiler is not None  # This increment requires an actual ELF test.
    binary = tmp_path_factory.mktemp("cri-elf") / "native"
    subprocess.run(
        [
            compiler,
            "-Wall",
            "-Wextra",
            "-Werror",
            "-o",
            str(binary),
            str(Path(__file__).parent / "fixtures/cri_native_fixture.c"),
        ],
        check=True,
        capture_output=True,
    )
    binary.chmod(0o755)
    return binary


def class_target(target):
    pin = ServingRuntimeClassBinding.model_validate(
        {
            "contract": "user-serving-runtime-class-v1",
            "object": {"name": "gp-scoped", "uid": "11111111-1111-4111-8111-111111111111"},
            "handler": "gp-scoped",
        }
    )
    return replace(target, binding=target.binding.model_copy(update={"runtime_class": pin}))


@pytest.fixture
def setup(head, native_setup, native_os, tmp_path, cri_elf, request):
    value = fixtures.compose(
        (class_target(head[0]), *head[1:]),
        native_setup,
        native_os,
        tmp_path,
        native_options={
            "cri": cri.CRINativeOptions(
                "/run/containerd/runc/k8s.io", **getattr(request, "param", {})
            ),
            "binary": str(cri_elf),
            "binary_sha256": hashlib.sha256(cri_elf.read_bytes()).hexdigest(),
        },
    )
    fixtures.installed(value)
    try:
        yield value
    finally:
        value[1].close()


def args(handler, operation="create", *, log=True, equals=False):
    native = handler.native
    out = ["--root", native.cri.shim_root]
    if log:
        out += ["--log", native.bundle + "/log.json", "--log-format", "json"]
    out.append(operation)
    if operation == "create":
        out += ["--bundle", native.bundle, "--pid-file", native.bundle + "/init.pid"]
        if native.cri.no_new_keyring:
            out.append("--no-new-keyring")
        if native.cri.no_pivot:
            out.append("--no-pivot")
    if operation == "delete" and native.cri.delete_force:
        out.append("--force")
    if operation == "kill" and native.cri.kill_all:
        out.append("--all")
    out.append(native.target.container_id)
    if operation == "kill":
        out.append("9")
    if equals:
        result = []
        while out:
            item = out.pop(0)
            if item in {"--root", "--log", "--log-format", "--bundle", "--pid-file"}:
                item += "=" + out.pop(0)
            result.append(item)
        return result
    return out


def invoke(handler, operation="create", **kwargs):
    return cri.invoke(args(handler, operation, **kwargs), resolve_handler=lambda _: handler)


def calls(setup):
    return fixtures.native_fixture.calls(setup[-1])


@pytest.mark.parametrize("operation", ["create", "start", "kill", "delete", "state"])
@pytest.mark.parametrize("equals", [False, True])
def test_closed_shim_argv_and_original_native_effect(setup, operation, equals):
    h = setup[0]
    if operation == "start":
        invoke(h)
    if operation == "state":
        setup[-1].joinpath("state-output").write_bytes(
            canonical(
                {
                    "id": h.native.target.container_id,
                    "bundle": h.native.bundle,
                    "status": "created",
                    "pid": 12345,
                    "annotations": {"PRIVATE": "exclude"},
                }
            )
        )
    result, output = invoke(h, operation, equals=equals)
    assert result["native_exit_code"] == 0 and result["native_invoked"]
    assert calls(setup) == (["create", "start"] if operation == "start" else [operation])
    assert not any(
        result[n]
        for n in (
            "allocation_authority_verified",
            "independent_deadline_verified",
            "physical_release_verified",
            "settlement_authorized",
        )
    )
    if operation == "state":
        assert json.loads(output) == {
            "ociVersion": "1.0.2",
            "id": h.native.target.container_id,
            "bundle": h.native.bundle,
            "status": "created",
            "pid": 12345,
        }
        assert "PRIVATE" not in output.decode()
    else:
        assert output == b""
    if operation == "create":
        assert Path(h.native.bundle, "init.pid").read_bytes() == b"12345\n"
        assert not Path(h.native.bundle, "log.json").exists()


@pytest.mark.parametrize(
    "flag",
    [
        "--systemd-cgroup",
        "--rootless=false",
        "--debug",
        "--console-socket=/tmp/socket",
        "--preserve-fds=3",
        "--detach",
        "--no-pivot",
        "--no-new-keyring",
        "--unknown",
    ],
)
def test_unknown_or_unapproved_flag_never_falls_through(setup, flag):
    h = setup[0]
    argv = args(h)
    argv.insert(-1, flag)
    with pytest.raises(cri.CRIRuntimeError, match="^RuntimeCRIInvocationRejected$"):
        cri.invoke(argv, resolve_handler=lambda _: h)
    assert calls(setup) == []
    assert setup[1].journal.state()["sequence"] == 6


@pytest.mark.parametrize(
    "operation", ["run", "exec", "restore", "resume", "update", "checkpoint", "features"]
)
def test_bypass_or_unsupported_command_rejected_before_resolver(setup, operation):
    argv = args(setup[0], "start")
    argv[argv.index("start")] = operation

    def forbidden(_):
        pytest.fail("must not call provider for unsupported command")

    with pytest.raises(cri.CRIRuntimeError):
        cri.invoke(argv, resolve_handler=forbidden)
    assert calls(setup) == []


@pytest.mark.parametrize("flag", ["--root", "--bundle", "--pid-file", "--log", "--log-format"])
def test_duplicate_or_changed_routing_cannot_select_another_target(setup, flag):
    h = setup[0]
    argv = args(h)
    index = argv.index(flag)
    for changed in [
        argv[:index] + [flag, "json" if flag == "--log-format" else "/tmp/other"] + argv[index:],
        argv[: index + 1]
        + ["text" if flag == "--log-format" else "/tmp/other"]
        + argv[index + 2 :],
    ]:
        with pytest.raises(cri.CRIRuntimeError):
            cri.invoke(changed, resolve_handler=lambda _: h)
    assert calls(setup) == []


@pytest.mark.parametrize(
    "which", ["container", "signal", "force", "all", "pid-missing", "root-missing"]
)
def test_exact_target_and_recovery_semantics_not_silently_rewritten(setup, which):
    h = setup[0]
    operation = {"signal": "kill", "force": "delete", "all": "kill"}.get(which, "create")
    argv = args(h, operation)
    if which == "container":
        argv[-1] = "f" * 64
    elif which == "signal":
        argv[-1] = "19"
    elif which in {"force", "all"}:
        argv.remove("--" + which)
    else:
        flag = "--pid-file" if which == "pid-missing" else "--root"
        index = argv.index(flag)
        del argv[index : index + 2]
    with pytest.raises(cri.CRIRuntimeError):
        cri.invoke(argv, resolve_handler=lambda _: h)
    assert calls(setup) == []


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
def test_original_current_provider_not_replaced_by_cri_pin(setup, field):
    setup[5][0] = replace(setup[5][0], **{field: field == "launch_fenced"})
    with pytest.raises(cri.CRIRuntimeError):
        invoke(setup[0])
    assert calls(setup) == []
    assert "create" not in setup[1].journal.state()["operations"]


def test_missing_provider_never_launches_default_runc(setup):
    with pytest.raises(cri.CRIRuntimeError):
        cri.invoke(args(setup[0]), resolve_handler=lambda _: None)
    assert calls(setup) == []


@pytest.mark.parametrize("behavior", ["nopid", "badpid", "sleep", "signal"])
def test_pid_handoff_failure_or_lost_effect_keeps_original_unresolved(setup, behavior):
    h = setup[0]
    setup[-1].joinpath("behavior").write_text(behavior)
    h.native.timeout = 0.05
    with pytest.raises(cri.CRIRuntimeError):
        invoke(h)
    assert setup[1].journal.state()["operations"]["create"]["exit_code"] is None
    setup[-1].joinpath("behavior").unlink()
    with pytest.raises(cri.CRIRuntimeError):
        invoke(h)
    assert calls(setup) == ["create"]


def test_known_nonzero_is_not_retried_or_pid_success(setup):
    setup[-1].joinpath("behavior").write_text("exit7")
    first, output = invoke(setup[0])
    assert first["native_exit_code"] == 7 and output == b""
    second, _ = invoke(setup[0])
    assert not second["native_invoked"] and second["native_exit_code"] == 7
    assert calls(setup) == ["create"]


def test_32_competitors_one_original_native_create(setup):
    with ThreadPoolExecutor(max_workers=8) as pool:
        values = list(pool.map(lambda _: invoke(setup[0])[0], range(32)))
    assert sum(v["native_invoked"] for v in values) == 1
    assert calls(setup) == ["create"]
    assert setup[1].journal.state()["sequence"] == 8


@pytest.mark.parametrize("which", ["missing", "symlink", "hardlink", "writable", "invalid"])
def test_known_replay_cannot_rebuild_or_recreate_bad_pid_handoff(setup, which, tmp_path):
    h = setup[0]
    invoke(h)
    pid = Path(h.native.bundle, "init.pid")
    if which == "missing":
        pid.unlink()
    elif which == "symlink":
        other = tmp_path / "other-pid"
        other.write_bytes(pid.read_bytes())
        pid.unlink()
        pid.symlink_to(other)
    elif which == "hardlink":
        os.link(pid, tmp_path / "pid-copy")
    elif which == "writable":
        pid.chmod(0o666)
    else:
        pid.write_bytes(b"2147483648\n")
    with pytest.raises(cri.CRIRuntimeError):
        invoke(h)
    assert setup[1].journal.state()["operations"]["create"]["exit_code"] == 0
    assert calls(setup) == ["create"]


def test_preexisting_pid_not_overwritten_and_is_unresolved(setup):
    pid = Path(setup[0].native.bundle, "init.pid")
    pid.write_bytes(b"7654\n")
    with pytest.raises(cri.CRIRuntimeError):
        invoke(setup[0])
    assert pid.read_bytes() == b"7654\n" and calls(setup) == []
    assert setup[1].journal.state()["operations"]["create"]["exit_code"] is None


def retained(setup, tmp_path):
    h, authority = setup[:2]
    key = tmp_path / "original-key"
    key.write_bytes(bytes.fromhex(authority.journal.key))
    key.chmod(0o600)
    return bootstrap.retain(h, key_file=str(key)), str(authority.journal.directory)


@pytest.mark.parametrize("unresolved", [False, True])
def test_original_bootstrap_restart_retains_shim_io_known_and_unresolved(
    setup, tmp_path, unresolved
):
    h = setup[0]
    digest, directory = retained(setup, tmp_path)
    if unresolved:
        original = setup[1].journal.append

        def lost(kind, *args):
            if kind == "Receipt":
                raise OSError("not-real-private-value")
            return original(kind, *args)

        setup[1].journal.append = lost
        with pytest.raises(cri.CRIRuntimeError):
            invoke(h)
        setup[1].journal.append = original
    else:
        invoke(h)
    setup[1].close()
    with bootstrap.restore(
        directory,
        digest,
        current_reader=lambda *_: setup[5][0],
        head_reader=setup[4],
        os_reader=setup[3].reader,
        clock=lambda: setup[6][0],
    ) as restored:
        assert restored.native.cri.record() == h.native.cri.record()
        if unresolved:
            with pytest.raises(cri.CRIRuntimeError):
                invoke(restored)
        else:
            assert not invoke(restored)[0]["native_invoked"]
            assert invoke(restored, "start")[0]["native_invoked"]
    assert calls(setup) == (["create"] if unresolved else ["create", "start"])


def test_custody_pin_cannot_change_shim_root_flags_after_journal_creation(setup):
    setup[0].native.cri = replace(setup[0].native.cri, no_pivot=True)
    with pytest.raises(cri.CRIRuntimeError):
        invoke(setup[0])
    assert calls(setup) == []


def test_owned_cleanup_survives_missing_launch_bundle_source_and_timer(setup):
    h = setup[0]
    invoke(h)
    shutil.move(h.native.bundle, h.native.bundle + "-retained")
    setup[5][0] = replace(
        setup[5][0],
        allocation_current=False,
        source_current=False,
        independent_deadline_current=False,
        launch_fenced=True,
    )
    h.authority.allocation_head_reader.remote = None
    assert invoke(h, "kill")[0]["native_invoked"]
    assert invoke(h, "delete")[0]["native_invoked"]
    assert calls(setup) == ["create", "kill", "delete"]


def test_closed_cli_state_write_and_lost_reply_never_publish_native_private_data(setup):
    h = setup[0]
    setup[-1].joinpath("state-output").write_bytes(
        canonical(
            {
                "id": h.native.target.container_id,
                "bundle": h.native.bundle,
                "status": "stopped",
                "pid": 0,
                "annotations": {"SECRET": "not-real-private"},
            }
        )
    )
    writes = []

    def partial(fd, raw):
        writes.append((fd, bytes(raw[:3])))
        return min(3, len(raw))

    assert cri.entry(args(h, "state"), resolve_handler=lambda _: h, write=partial) == 0
    response = b"".join(raw for fd, raw in writes if fd == 1)
    assert "SECRET" not in response.decode() and json.loads(response)["pid"] == 0
    assert "state" not in setup[1].journal.state()["operations"]
    assert cri.entry(["exec", "not-real-private"], resolve_handler=lambda _: h, write=partial) == 1
    assert b"not-real-private" not in b"".join(raw for _, raw in writes)


def test_no_cri_mode_in_legacy_custody_or_bootstrap(native_setup):
    target, _, native, options, *_ = native_setup
    explicit = ScopedRunc(target, **options, cri=None)
    assert native.cri is None and native.custody_sha256 == explicit.custody_sha256
    with pytest.raises(NativeTransportError):
        ScopedRunc(target, **options, cri=cri.CRINativeOptions("/run/containerd/runc/k8s.io"))


@pytest.mark.parametrize("field", ["no_new_keyring", "no_pivot", "delete_force", "kill_all"])
def test_installation_flags_are_closed_not_integer_bools(field):
    with pytest.raises(cri.CRIRuntimeError):
        cri.CRINativeOptions("/run/containerd/runc/k8s.io", **{field: 1})


def test_actual_elf_stdin_stdout_stderr_are_same_inherited_non_tty_channel(setup, tmp_path):
    h = setup[0]
    setup[-1].joinpath("behavior").write_text("echo")
    digest, directory = retained(setup, tmp_path)
    setup[1].close()
    # A separate real host process restores original custody. Source/OS/current
    # are positive TEST fixtures; this is not actual CRI or allocation authority.
    code = """
import sys
from gpu_platform_agent import runtime_bootstrap as b, runtime_cri as c
from gpu_platform_agent.runtime_handler import RuntimeHandler
from gpu_platform_agent.scoped_runtime_guard import CurrentRuntime
from gpu_platform_agent.runtime_dispatch_journal import RuntimeDispatchAuthority
from gpu_platform_agent.systemd_deadline_install import SystemdDeadlineInstaller
from gpu_platform_agent.systemd_deadline import SystemdDeadlineReader
from gpu_platform_evidence import canonical
from datetime import datetime
body,key,native,plan=b.load(sys.argv[1],sys.argv[2])
now=datetime.fromisoformat(sys.argv[3])
state=CurrentRuntime(native.target.sha256,native.target.scope,True,True,True,True,True,False)
a=RuntimeDispatchAuthority(sys.argv[1],native.target,native.custody_sha256,key,current_reader=lambda *_:state)
native.authority=a
h=RuntimeHandler(a,native,SystemdDeadlineInstaller(a,SystemdDeadlineReader(plan)),clock=lambda:now)
# Exercise real sealed native stdio via original guard. Handler source/OS launch
# composition is tested separately; fixture substitution is explicit here.
h.invoke=lambda operation:native.invoke(operation,clock=lambda:now)
try: status=c.entry(sys.argv[4:],resolve_handler=lambda _:h)
finally:a.close()
sys.exit(status)
"""
    result = subprocess.run(
        [
            str(Path(__file__).parents[1] / ".venv/bin/python"),
            "-c",
            code,
            directory,
            digest,
            setup[6][0].isoformat(),
            *args(h),
        ],
        input=b"fixture-user-input",
        capture_output=True,
        timeout=10,
        env=dict(os.environ, GPU_PLATFORM_NATIVE_PRIVATE_TEST="do-not-inherit"),
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == b"fixture-user-input" and result.stderr == b"fixture-user-stderr"
    assert calls(setup) == ["create"]


@pytest.mark.parametrize(
    "setup",
    [
        {"no_new_keyring": True},
        {"no_pivot": True},
        {"delete_force": False},
        {"kill_all": False},
    ],
    indirect=True,
)
def test_typed_installed_nondefault_flags_reach_only_original_native(setup, tmp_path):
    h = setup[0]
    digest, directory = retained(setup, tmp_path)
    assert bootstrap.load(directory, digest)[2].cri == h.native.cri
    invoke(h)
    invoke(h, "kill")
    invoke(h, "delete")
    assert calls(setup) == ["create", "kill", "delete"]


def test_pid_fsync_failure_after_native_preserves_original_unresolved(setup, monkeypatch):
    real = os.fsync

    def fail(fd):
        if os.readlink(f"/proc/self/fd/{fd}").endswith("/init.pid"):
            raise OSError("not-real-private-value")
        return real(fd)

    monkeypatch.setattr(os, "fsync", fail)
    with pytest.raises(cri.CRIRuntimeError):
        invoke(setup[0])
    assert Path(setup[0].native.bundle, "init.pid").read_bytes() == b"12345\n"
    assert setup[1].journal.state()["operations"]["create"]["exit_code"] is None
    assert calls(setup) == ["create"]


@pytest.mark.parametrize("change", ["permission", "clock"])
def test_handoff_io_final_permission_and_clock_rechecked(setup, monkeypatch, change):
    invoke(setup[0])
    original = cri.pid_at

    def changed(fd, **kwargs):
        value = original(fd, **kwargs)
        if change == "permission":
            setup[5][0] = replace(setup[5][0], permission_current=False)
        else:
            from datetime import timedelta

            setup[6][0] -= timedelta(microseconds=1)
        return value

    monkeypatch.setattr(cri, "pid_at", changed)
    with pytest.raises(cri.CRIRuntimeError):
        invoke(setup[0])
    assert setup[1].journal.state()["operations"]["create"]["exit_code"] == 0
    assert calls(setup) == ["create"]


def test_state_reply_write_loss_does_not_convert_into_native_retry(setup):
    h = setup[0]
    setup[-1].joinpath("state-output").write_bytes(
        canonical(
            {
                "id": h.native.target.container_id,
                "bundle": h.native.bundle,
                "status": "stopped",
                "pid": 0,
            }
        )
    )

    def lost(*_):
        raise OSError("not-real-private-value")

    assert cri.entry(args(h, "state"), resolve_handler=lambda _: h, write=lost) == 1
    assert setup[1].journal.state()["sequence"] == 6
    assert calls(setup) == ["state"]
