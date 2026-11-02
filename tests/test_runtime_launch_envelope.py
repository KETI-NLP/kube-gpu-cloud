"""Deny-only FIRST preflight; capability positives are explicitly TEST.

Real /tmp S1 and local ELF/exec owners; no cluster, CNI, GPU or native grant.
The preflight does not replace original launch rechecks or Owned recovery.
"""

import hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from gpu_platform_agent import runtime_daemon_process as daemon
from gpu_platform_agent import runtime_gpu_host_bootstrap as bootstrap
from gpu_platform_agent import runtime_gpu_host_runtime as runtime
from gpu_platform_agent import runtime_sandbox_current as native
from gpu_platform_agent.nri_s1_install_journal import S1InstallJournal
from test_runtime_daemon_process import elf as elf
from test_runtime_daemon_process import installed as installed
from test_runtime_gpu_host_bootstrap import inputs, journal_args, plan
from test_runtime_gpu_host_execution import declaration as declaration
from test_runtime_gpu_host_execution import target as target
from test_runtime_gpu_host_startup import declaration as legacy_inputs

REQUIRED = daemon.CNI_CAPS | daemon._SETPCAP


@pytest.fixture
def test_root(monkeypatch):
    # TEST invoking identity only. No setuid/capset or privileged child.
    monkeypatch.setattr(daemon.os, "getuid", lambda: 0)
    monkeypatch.setattr(daemon.os, "getgid", lambda: 0)


@pytest.mark.parametrize("bit", [8, 12, 13, 21])
@pytest.mark.parametrize("field", [0, 1, 2])
def test_each_required_effective_permitted_bounding_bit_missing_denies(
    test_root, monkeypatch, bit, field
):
    values = [REQUIRED] * 3
    values[field] &= ~(1 << bit)
    monkeypatch.setattr(native, "capabilities", lambda: tuple(values))
    with pytest.raises(daemon.DaemonProcessError, match="RuntimeOriginalDaemonProcessRejected"):
        daemon.validate_execution_envelope(daemon.ROOTFUL_CNI)


@pytest.mark.parametrize("uid,gid", [(1, 0), (0, 1), (1, 1)])
def test_nonroot_cannot_use_capability_projection(monkeypatch, uid, gid):
    monkeypatch.setattr(daemon.os, "getuid", lambda: uid)
    monkeypatch.setattr(daemon.os, "getgid", lambda: gid)
    monkeypatch.setattr(native, "capabilities", lambda: pytest.fail("must deny before caps"))
    with pytest.raises(daemon.DaemonProcessError):
        daemon.validate_execution_envelope(daemon.ROOTFUL_CNI)


@pytest.mark.parametrize("profile", [None, True, "unknown", {"profile": daemon.ROOTFUL_CNI}])
def test_no_custom_mask_or_profile(profile):
    with pytest.raises(daemon.DaemonProcessError):
        daemon.validate_execution_envelope(profile)


def test_metadata_needs_no_fresh_root_or_capability_check(monkeypatch):
    monkeypatch.setattr(daemon.os, "getuid", lambda: pytest.fail("root check"))
    monkeypatch.setattr(native, "capabilities", lambda: pytest.fail("capability read"))
    assert daemon.validate_execution_envelope(daemon.METADATA_ONLY) is None


def test_success_is_not_a_grant_and_next_check_observes_revocation(test_root, monkeypatch):
    state = [REQUIRED] * 3
    monkeypatch.setattr(native, "capabilities", lambda: tuple(state))
    assert daemon.validate_execution_envelope(daemon.ROOTFUL_CNI) is None
    state[2] &= ~(1 << 12)
    with pytest.raises(daemon.DaemonProcessError):
        daemon.validate_execution_envelope(daemon.ROOTFUL_CNI)


def startup(tmp_path):
    value = inputs(tmp_path)
    value["daemon"]["execution_profile"] = daemon.ROOTFUL_CNI
    return value


@pytest.mark.parametrize("retained", [False, True])
def test_missing_envelope_before_pin_token_or_writable_S1(tmp_path, monkeypatch, retained):
    value = startup(tmp_path)
    directory = tmp_path / "install"
    if retained:
        writer = S1InstallJournal(**journal_args(value))
        writer.begin_host_install(plan(writer).record(), "parent")
        writer.close()
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.iterdir()}
    monkeypatch.setattr(native, "capabilities", lambda: (0, 0, 0))
    original_pin_inputs = runtime._link_pin_inputs

    def pin_inputs(*args, current):
        assert not current, "pin IO before deny"
        return original_pin_inputs(*args, current=False)

    monkeypatch.setattr(runtime, "_link_pin_inputs", pin_inputs)
    monkeypatch.setattr(bootstrap, "OriginalGPUNodeBootstrap", lambda *_: pytest.fail("Kube IO"))
    for _ in range(2):  # Restart/repeated rejection must not consume or rewrite FIRST.
        with pytest.raises(daemon.DaemonProcessError):
            runtime._configured(value, readonly=False)
        assert before == {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in directory.iterdir()
        }


def test_concurrent_denials_leave_first_store_absent(tmp_path, monkeypatch):
    value = startup(tmp_path)
    monkeypatch.setattr(native, "capabilities", lambda: (0, 0, 0))

    def reject(_):
        with pytest.raises(daemon.DaemonProcessError):
            runtime._configured(value, readonly=False)

    with ThreadPoolExecutor(max_workers=16) as pool:
        list(pool.map(reject, range(32)))
    assert list((tmp_path / "install").iterdir()) == []


@pytest.mark.parametrize("family", ["v3", "v4"])
def test_explicit_execution_denies_before_opening_source_or_S1(
    tmp_path, declaration, monkeypatch, family
):
    if family == "v3":
        value = legacy_inputs(tmp_path) | dict(
            profile=runtime.EXECUTION_STARTUP_PROFILE,
            execution=declaration,
            link_pin=dict(
                directory="/TEST/pin",
                directory_pin=dict(device=1, inode=2, owner=0, mode=0o40700),
            ),
        )
        value["daemon"]["execution_profile"] = daemon.ROOTFUL_CNI
    else:
        value = startup(tmp_path)
        value["execution"] = declaration
        from gpu_platform_agent.runtime_gpu_host_execution import _target

        scope = _target(declaration).scope
        declared = value["journal"]["host_bootstrap"]["target"]
        for name in ("cluster_uid", "node_uid", "boot_id"):
            declared[name] = getattr(scope, name)
    # Full existing closed execution decoder succeeds first, without I/O.
    runtime._startup_inputs(value)
    monkeypatch.setattr(native, "capabilities", lambda: (0, 0, 0))
    monkeypatch.setattr(bootstrap, "OriginalGPUNodeBootstrap", lambda *_: pytest.fail("Kube IO"))
    with pytest.raises(daemon.DaemonProcessError):
        runtime._configured(value, readonly=False)
    assert list((tmp_path / "install").iterdir()) == []


def test_readonly_unknown_history_needs_no_new_launch_envelope(tmp_path, monkeypatch):
    value = startup(tmp_path)
    writer = S1InstallJournal(**journal_args(value))
    writer.begin_host_install(plan(writer).record(), "parent")
    expected = writer.host_status()
    writer.close()
    file = tmp_path / "install/s1-install.sqlite"
    raw = file.read_bytes()
    monkeypatch.setattr(
        runtime, "validate_execution_envelope", lambda *_: pytest.fail("NEW launch permission")
    )
    reader, manager, host, params = runtime._configured(value, readonly=True)
    try:
        assert manager is host is params is None
        assert reader.host_status() == expected
        assert expected["unknown_request_outcome"] is True
    finally:
        reader.close()
    assert file.read_bytes() == raw


@pytest.mark.parametrize("launch_check", [1, 2, 3])
def test_original_process_rechecks_after_early_success_before_spawn(
    installed, monkeypatch, launch_check
):
    # Real original ELF/process owner, TEST deny injection. Metadata execution
    # avoids giving a local child CNI privileges in order to test this ordering.
    process = daemon.OriginalDaemonProcess(**installed)
    calls = []

    def revoke(profile):
        calls.append(profile)
        if len(calls) == launch_check:
            raise daemon.DaemonProcessError()

    monkeypatch.setattr(daemon, "validate_execution_envelope", revoke)
    try:
        with pytest.raises(daemon.DaemonProcessError):
            process.start()
        assert process.child is process.raw_pidfd is None
        assert not process.attempted
        assert not list(Path(process.prefix).glob("original-daemon*.private.log"))
        assert calls == [daemon.METADATA_ONLY] * launch_check
    finally:
        process.close()
