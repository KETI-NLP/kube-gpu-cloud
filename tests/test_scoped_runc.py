"""Actual ELF process/FD tests behind fixture custody, not actual allocation."""

import gc
import hashlib
import os
import shutil
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import pytest
import test_scoped_runtime_guard as fixture_guard
from gpu_platform_agent import scoped_runc as native
from gpu_platform_agent import scoped_runtime_guard as guard
from test_workload_compiler import NOW

target = fixture_guard.target
Authority = fixture_guard.Authority


@pytest.fixture(scope="module")
def elf(tmp_path_factory):
    compiler = shutil.which("cc")
    if compiler is None:
        pytest.skip("native ELF transport fixture requires a C compiler")
    directory = tmp_path_factory.mktemp("native-elf")
    binary = directory / "native"
    subprocess.run(
        [
            compiler,
            "-Wall",
            "-Wextra",
            "-Werror",
            "-o",
            str(binary),
            str(Path(__file__).parent / "fixtures/scoped_native_fixture.c"),
        ],
        check=True,
        capture_output=True,
    )
    binary.chmod(0o755)
    return binary


@pytest.fixture
def setup(target, tmp_path, elf):
    root, bundle, binary = tmp_path / "runtime", tmp_path / "bundle", tmp_path / "binary"
    root.mkdir(mode=0o700)
    bundle.mkdir(mode=0o700)
    spec = bundle / "config.json"
    spec.write_bytes(b'{"ociVersion":"1.0.2"}')
    spec.chmod(0o600)
    shutil.copyfile(elf, binary)
    binary.chmod(0o755)
    target = replace(target, spec_sha256=hashlib.sha256(spec.read_bytes()).hexdigest())
    authority = Authority(target, tmp_path / "fixture.sqlite")
    options = dict(
        authority=authority,
        binary=str(binary),
        binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
        root=str(root),
        root_pin=native.DirectoryPin.capture(str(root)),
        bundle=str(bundle),
        bundle_pin=native.DirectoryPin.capture(str(bundle)),
        timeout=1,
    )
    adapter = native.ScopedRunc(target, **options)
    return target, authority, adapter, options, root, bundle, binary


def run(setup, operation="create"):
    return setup[2].invoke(operation, clock=lambda: NOW)


def calls(root):
    path = root / "calls"
    return path.read_text().splitlines() if path.exists() else []


@pytest.mark.parametrize("operation", ["create", "start", "kill", "delete", "state"])
def test_real_process_fixed_argv_fds_no_environment_or_output(setup, monkeypatch, capfd, operation):
    monkeypatch.setenv("GPU_PLATFORM_NATIVE_PRIVATE_TEST", "must-not-inherit")
    result = run(setup, operation)
    assert result["native_exit_code"] == 0 and result["native_invoked"]
    assert calls(setup[4]) == [operation]
    assert capfd.readouterr() == ("", "")
    assert all(
        result[k] is False
        for k in (
            "allocation_authority_verified",
            "independent_deadline_verified",
            "physical_release_verified",
            "settlement_authorized",
        )
    )


@pytest.mark.parametrize(
    "operation",
    [
        "run",
        "exec",
        "restore",
        "resume",
        "update",
        "checkpoint",
        "create --bundle=/",
        "delete --force",
        None,
    ],
)
def test_no_arbitrary_argv_or_bypass(setup, operation):
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardOperationUnsupported$"):
        run(setup, operation)
    assert calls(setup[4]) == []


@pytest.mark.parametrize(
    "field",
    [
        "permission_current",
        "ownership_current",
        "allocation_current",
        "source_current",
        "independent_deadline_current",
    ],
)
@pytest.mark.parametrize("operation", ["create", "start"])
def test_existing_guard_rejects_before_native_process(setup, field, operation):
    setup[1].state = replace(setup[1].state, **{field: False})
    with pytest.raises(guard.RuntimeGuardError):
        run(setup, operation)
    assert calls(setup[4]) == []


def test_known_restart_replays_without_second_native_process(setup):
    assert run(setup)["native_invoked"]
    restarted = native.ScopedRunc(
        setup[0], **{**setup[3], "authority": Authority(setup[0], setup[1].path)}
    )
    assert not restarted.invoke("create", clock=lambda: NOW)["native_invoked"]
    assert calls(setup[4]) == ["create"]


@pytest.mark.parametrize("mode", ["sleep", "signal"])
def test_timeout_or_signal_unresolved_never_retried_after_restart(setup, mode):
    (setup[4] / "behavior").write_text(mode)
    setup[2].timeout = 0.05
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardNativeOutcomeUnknown$"):
        run(setup)
    restarted = native.ScopedRunc(setup[0], **setup[3])
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardReconciliationRequired$"):
        restarted.invoke("create", clock=lambda: NOW)
    assert calls(setup[4]) == ["create"]


def test_nonzero_exit_is_known_not_release_and_not_retried(setup):
    (setup[4] / "behavior").write_text("exit7")
    assert run(setup)["native_exit_code"] == 7
    assert run(setup)["native_invoked"] is False
    assert calls(setup[4]) == ["create"]


def test_32_competitors_single_actual_native_process(setup):
    barrier = threading.Barrier(32)

    def compete(_):
        barrier.wait()
        return run(setup)

    with ThreadPoolExecutor(max_workers=32) as executor:
        results = list(executor.map(compete, range(32)))
    assert sum(r["native_invoked"] for r in results) == 1
    assert calls(setup[4]) == ["create"]


@pytest.mark.parametrize("operation", ["kill", "delete", "state"])
def test_owned_recovery_and_state_do_not_require_original_spec(setup, operation):
    shutil.rmtree(setup[5])
    setup[1].state = replace(
        setup[1].state,
        source_current=False,
        allocation_current=False,
        independent_deadline_current=False,
        launch_fenced=True,
    )
    assert run(setup, operation)["native_exit_code"] == 0


def test_state_is_fresh_and_does_not_write_intent(setup):
    setup[1].fail = "intent"
    assert run(setup, "state")["native_exit_code"] == 0
    assert run(setup, "state")["native_exit_code"] == 0
    assert calls(setup[4]) == ["state", "state"]


@pytest.mark.parametrize(
    "change",
    [
        "binary-bytes",
        "binary-mode",
        "binary-link",
        "binary-script",
        "spec-bytes",
        "spec-mode",
        "spec-link",
        "spec-fifo",
        "root-mode",
        "root-replace",
        "bundle-replace",
        "ancestor-link",
    ],
)
def test_path_identity_and_bytes_changes_do_not_rebase_or_execute(setup, change):
    _, _, _, _, root, bundle, binary = setup
    spec = bundle / "config.json"
    if change == "binary-bytes":
        binary.write_bytes(b"private changed binary")
    elif change == "binary-mode":
        binary.chmod(0o777)
    elif change == "binary-link":
        os.link(binary, binary.with_name("alias"))
    elif change == "binary-script":
        binary.write_bytes(b"#!/bin/sh\nexit 0\n")
        setup[2].binary_sha256 = hashlib.sha256(binary.read_bytes()).hexdigest()
    elif change == "spec-bytes":
        spec.write_bytes(b"private changed spec")
    elif change == "spec-mode":
        spec.chmod(0o644)
    elif change in {"spec-link", "spec-fifo"}:
        spec.unlink()
        spec.symlink_to(binary) if change == "spec-link" else os.mkfifo(spec)
    elif change == "root-mode":
        root.chmod(0o755)
    elif change in {"root-replace", "bundle-replace"}:
        path = root if change == "root-replace" else bundle
        path.rename(path.with_name("old"))
        path.mkdir(mode=0o700)
    else:
        parent = root.parent
        replacement = parent.with_name(parent.name + "-moved")
        parent.rename(replacement)
        parent.symlink_to(replacement, target_is_directory=True)
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardNativeOutcomeUnknown$"):
        run(setup)
    assert calls(root) == []
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardReconciliationRequired$"):
        run(setup)


@pytest.mark.parametrize(
    "value", [None, "relative", "/tmp/../binary", "/tmp//binary", "/tmp/binary/", "/tmp/\x00binary"]
)
def test_bad_configuration_is_redacted(setup, value):
    with pytest.raises(native.NativeTransportError, match="^ScopedNativeTransportRejected$"):
        native.ScopedRunc(setup[0], **{**setup[3], "binary": value})


@pytest.mark.parametrize("value", [True, 0, -1, 31, float("inf"), float("nan"), "8"])
def test_timeout_is_bounded_and_strict(setup, value):
    with pytest.raises(native.NativeTransportError):
        native.ScopedRunc(setup[0], **{**setup[3], "timeout": value})


def test_no_default_authority_and_no_automatic_root_creation(setup):
    with pytest.raises(native.NativeTransportError):
        native.ScopedRunc(setup[0], **{**setup[3], "authority": None})
    with pytest.raises(native.NativeTransportError):
        native.DirectoryPin.capture(str(setup[4] / "not-created"))
    assert not (setup[4] / "not-created").exists()


def test_sealed_executable_cannot_be_modified_or_replaced_by_path(setup):
    with native.sealed_binary(str(setup[6]), setup[3]["binary_sha256"]) as fd:
        with pytest.raises(OSError):
            os.write(fd, b"changed")
        original = os.pread(fd, 4, 0)
        setup[6].write_bytes(b"replaced after snapshot")
        assert os.pread(fd, 4, 0) == original == b"\x7fELF"


def test_repeated_failure_does_not_leak_descriptors(setup):
    # Legacy SQLite fixture contexts may close during cyclic GC; clear these
    # before the exact baseline rather than accepting a net FD decrease.
    gc.collect()
    before = len(os.listdir("/proc/self/fd"))
    for _ in range(50):
        with pytest.raises(native.NativeTransportError):
            with native.sealed_binary(str(setup[6]), "f" * 64):
                pytest.fail("hash mismatch accepted")
    assert len(os.listdir("/proc/self/fd")) == before


@pytest.mark.parametrize("change", ["source", "permission", "fence", "clock", "expiry"])
def test_preparation_cannot_extend_currentness_or_original_start_window(setup, monkeypatch, change):
    original = native.sealed_binary
    from contextlib import contextmanager

    @contextmanager
    def preparing(*args):
        with original(*args) as fd:
            if change in {"source", "permission", "fence"}:
                field = {
                    "source": "source_current",
                    "permission": "permission_current",
                    "fence": "launch_fenced",
                }[change]
                setup[1].state = replace(setup[1].state, **{field: change == "fence"})
            yield fd

    monkeypatch.setattr(native, "sealed_binary", preparing)
    times = iter(
        [
            NOW,
            NOW,
            NOW,
            NOW,
            NOW - timedelta(seconds=1)
            if change == "clock"
            else NOW + timedelta(seconds=31)
            if change == "expiry"
            else NOW,
        ]
    )
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardNativeOutcomeUnknown$"):
        setup[2].invoke("create", clock=lambda: next(times))
    assert calls(setup[4]) == []
    with pytest.raises(guard.RuntimeGuardError):
        run(setup)
    assert calls(setup[4]) == []


def test_spec_changed_after_effect_is_unknown_not_no_effect_or_success(setup, monkeypatch):
    original = native.subprocess.Popen

    def changed(*args, **kwargs):
        child = original(*args, **kwargs)
        wait = child.wait

        def post_wait(*args, **kwargs):
            code = wait(*args, **kwargs)
            (setup[5] / "config.json").write_bytes(b"post-native private mutation")
            return code

        child.wait = post_wait
        return child

    monkeypatch.setattr(native.subprocess, "Popen", changed)
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardNativeOutcomeUnknown$"):
        run(setup)
    assert calls(setup[4]) == ["create"]
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardReconciliationRequired$"):
        run(setup)
    assert calls(setup[4]) == ["create"]


@pytest.mark.parametrize("failure,known", [("finish", False), ("finish-response", True)])
def test_native_result_commit_loss_uses_existing_guard_reconciliation(setup, failure, known):
    setup[1].fail = failure
    with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardNativeOutcomeUnknown$"):
        run(setup)
    setup[1].fail = None
    if known:
        assert run(setup)["native_invoked"] is False
    else:
        with pytest.raises(guard.RuntimeGuardError, match="^RuntimeGuardReconciliationRequired$"):
            run(setup)
    assert calls(setup[4]) == ["create"]
