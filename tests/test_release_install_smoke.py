"""The release install smoke remains local packaging evidence, not host acceptance."""

import hashlib
import json
import os
import tomllib
from pathlib import Path

import pytest
from gpu_platform.entrypoints.release_install_probe import RUNTIME_MODULES
from gpu_platform.entrypoints.release_storage_diagnostic_probe import expected

from scripts.verify_release_install import (
    ENTRY_POINTS,
    MODULES,
    _bounded_regular,
    _dependency_wheel_manifest,
    _regular_executable,
    _run,
    _stage_wheels,
    _validate_probe,
    _verify_recovery_help,
    _write_new,
    verify_release_install,
)


def fixture():
    packages = {
        package: {
            "version": "0.1.0",
            "module": module,
            "module_file": module.replace(".", "/") + "/__init__.py",
        }
        for package, module in MODULES.items()
    }
    entry_points = {package: sorted(entries) for package, entries in ENTRY_POINTS.items()}
    probe = {
        "storage_diagnostic": expected(),
        "packages": packages,
        "entry_points": entry_points,
        "dependencies": {},
        "runtime_imports": {
            name: {"module_file": name.replace(".", "/") + ".py", "sha256": "a" * 64}
            for name in RUNTIME_MODULES
        },
    }
    manifest = {"packages": {package: "a" * 64 for package in MODULES}}
    return probe, manifest


def test_probe_binds_exact_product_modules_and_unique_entry_points():
    probe, manifest = fixture()
    entries = _validate_probe(probe, manifest)
    assert entries == sorted(entry for entries in ENTRY_POINTS.values() for entry in entries)
    assert len(entries) == 27
    assert "gpu-platform-nri-s1-socket-lease" in entries


def test_release_entry_point_contract_matches_package_metadata():
    root = Path(__file__).resolve().parents[1]
    declared = {}
    for pyproject in sorted((root / "packages").glob("*/pyproject.toml")):
        project = tomllib.loads(pyproject.read_text())["project"]
        declared[project["name"]] = set(project.get("scripts", {}))
    assert declared == ENTRY_POINTS


@pytest.mark.parametrize("failed", [None, 0, 1, 2])
def test_recovery_help_checks_each_exact_command_and_propagates_failure(
    tmp_path, monkeypatch, failed
):
    from scripts import verify_release_install as module

    commands = module.RECOVERY_HELP_COMMANDS
    assert commands == (
        ("gpu-platform-deploy", "verify-restored-observation-archive", "--help"),
        ("python", "-m", "gpu_platform_agent.observation_outbox_backup", "capture", "--help"),
        ("python", "-m", "gpu_platform_agent.observation_outbox_backup", "verify", "--help"),
    )
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for executable in {item[0] for item in commands}:
        path = bin_dir / executable
        path.write_text("#!/bin/sh\nexit 0\n")
        path.chmod(0o700)
    calls = []
    environment = {"TEST": "isolated"}

    def run(command, *, env):
        assert env == environment
        index = len(calls)
        calls.append(command)
        assert command == [bin_dir / commands[index][0], *commands[index][1:]]
        if index == failed:
            raise ValueError("TEST subcommand unavailable")
        return b""

    monkeypatch.setattr(module, "_run", run)
    if failed is None:
        _verify_recovery_help(tmp_path, environment)
        assert len(calls) == 3
    else:
        with pytest.raises(ValueError, match="subcommand unavailable"):
            _verify_recovery_help(tmp_path, environment)
        assert len(calls) == failed + 1


def test_recovery_help_missing_dispatcher_fails_before_any_execution(tmp_path, monkeypatch):
    from scripts import verify_release_install as module

    def unexpected(*args, **kwargs):
        pytest.fail("missing dispatcher executed")

    monkeypatch.setattr(module, "_run", unexpected)
    with pytest.raises((ValueError, FileNotFoundError)):
        _verify_recovery_help(tmp_path, {})


def test_recovery_help_uses_venv_python_symlink_not_console_file_validator(tmp_path, monkeypatch):
    from scripts import verify_release_install as module

    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    python = bin_dir / "python"
    python.symlink_to("reviewed-interpreter")
    checked, calls = [], []

    def console(path):
        assert path == bin_dir / "gpu-platform-deploy"
        checked.append(path)

    def run(command, *, env):
        calls.append(command)
        return b""

    monkeypatch.setattr(module, "_regular_executable", console)
    monkeypatch.setattr(module, "_run", run)
    _verify_recovery_help(tmp_path, {})
    assert len(checked) == 1 and len(calls) == 3
    assert all(command[0] == python for command in calls[1:])


def test_probe_binds_exact_dependency_wheel_versions():
    probe, manifest = fixture()
    dependency_manifest = {
        "packages": {
            "anyio": {"version": "4.15.1"},
            "grpcio": {"version": "1.84.0"},
        }
    }
    probe["dependencies"] = {"anyio": "4.15.1", "grpcio": "1.84.0"}
    assert len(_validate_probe(probe, manifest, dependency_manifest)) == 27
    probe["dependencies"]["grpcio"] = "1.83.0"
    with pytest.raises(ValueError, match="dependency set changed"):
        _validate_probe(probe, manifest, dependency_manifest)


def test_dependency_wheel_manifest_requires_exact_hash_pinned_wheels(tmp_path):
    wheel = tmp_path / "anyio-4.15.1-py3-none-any.whl"
    wheel.write_bytes(b"wheel")
    wheel.chmod(0o644)
    digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
    requirements = f"anyio==4.15.1 --hash=sha256:{digest}\n".encode()
    result = _dependency_wheel_manifest(tmp_path, requirements)
    assert result["packages"] == {
        "anyio": {"filename": wheel.name, "sha256": digest, "version": "4.15.1"}
    }
    wheel.write_bytes(b"changed")
    with pytest.raises(ValueError, match="hash is not pinned"):
        _dependency_wheel_manifest(tmp_path, requirements)


def test_dependency_wheel_manifest_rejects_extra_duplicate_or_writable(tmp_path):
    wheel = tmp_path / "anyio-4.15.1-py3-none-any.whl"
    wheel.write_bytes(b"one")
    wheel.chmod(0o644)
    other = tmp_path / "anyio-4.15.1-1-py3-none-any.whl"
    other.write_bytes(b"two")
    other.chmod(0o644)
    requirements = (
        f"anyio==4.15.1 --hash=sha256:{hashlib.sha256(b'one').hexdigest()} "
        f"--hash=sha256:{hashlib.sha256(b'two').hexdigest()}\n"
    ).encode()
    with pytest.raises(ValueError, match="exactly one"):
        _dependency_wheel_manifest(tmp_path, requirements)
    other.unlink()
    wheel.chmod(0o664)
    with pytest.raises(ValueError, match="owner non-writable"):
        _dependency_wheel_manifest(tmp_path, requirements)
    wheel.chmod(0o644)
    (tmp_path / "unexpected.txt").write_text("unexpected")
    with pytest.raises(ValueError, match="wheel-only"):
        _dependency_wheel_manifest(tmp_path, requirements)


def test_mutable_development_lock_is_bounded_but_release_inputs_are_not(tmp_path):
    source = tmp_path / "uv.lock"
    source.write_bytes(b"locked")
    source.chmod(0o664)
    assert _bounded_regular(source, 64, allow_group_write=True) == b"locked"
    with pytest.raises(ValueError, match="owner non-writable"):
        _bounded_regular(source, 64)
    source.chmod(0o666)
    with pytest.raises(ValueError, match="owner non-writable"):
        _bounded_regular(source, 64, allow_group_write=True)


def test_staging_copies_only_the_exact_reviewed_wheel_bytes(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    one = source / "one.whl"
    two = source / "two.whl"
    one.write_bytes(b"one")
    two.write_bytes(b"two")
    one.chmod(0o644)
    two.chmod(0o644)
    hashes = {hashlib.sha256(path.read_bytes()).hexdigest() for path in (one, two)}
    staged = _stage_wheels([one, two], tmp_path / "staged", hashes)
    assert [path.read_bytes() for path in staged] == [b"one", b"two"]
    assert all((os.stat(path).st_mode & 0o777) == 0o600 for path in staged)
    one.write_bytes(b"changed")
    with pytest.raises(ValueError, match="staging input changed"):
        _stage_wheels([one, two], tmp_path / "changed", hashes)


def test_dependency_modes_are_complete_and_mutually_exclusive(tmp_path):
    with pytest.raises(ValueError, match="complete release dependency wheelhouse inputs"):
        verify_release_install(
            tmp_path,
            tmp_path / "uv",
            tmp_path / "python",
            project_root=tmp_path,
        )
    with pytest.raises(ValueError, match="mutually exclusive"):
        verify_release_install(
            tmp_path,
            tmp_path / "uv",
            tmp_path / "python",
            dependency_site=tmp_path,
            project_root=tmp_path,
            dependency_requirements=tmp_path / "requirements.txt",
            dependency_wheelhouse=tmp_path / "wheels",
        )


@pytest.mark.parametrize("packaged", [False, True])
@pytest.mark.parametrize("pilot", [False, True])
@pytest.mark.parametrize("rejected", [False, True])
def test_journey_import_modes_dispatch_same_arguments_and_preserve_failure(
    tmp_path, monkeypatch, packaged, pilot, rejected
):
    """TEST installation ports; real dispatch body, no journey/DB/GPU execution."""
    import platform
    import sys
    from types import ModuleType

    from scripts import verify_release_install as module

    probe, manifest = fixture()
    manifest.update(python_version=platform.python_version(), architecture="TEST")
    requirements = b"TEST locked requirements"
    lock = b"TEST original lock"
    sentinel = ValueError("TEST original journey failure")
    receipt = {"TEST": "original journey return"}
    calls = []
    name = "release_pilot_database_journey" if pilot else "release_user_journey"
    function = "verify_" + name
    selected = ("scripts." if packaged else "") + name

    def journey(*args, **kwargs):
        calls.append((args, kwargs))
        if rejected:
            raise sentinel
        return receipt

    def wrong(*args, **kwargs):
        pytest.fail("wrong import mode or journey selected")

    for candidate in (name, "scripts." + name):
        imported = ModuleType(candidate)
        setattr(imported, function, journey if candidate == selected else wrong)
        monkeypatch.setitem(sys.modules, candidate, imported)
    monkeypatch.setattr(module, "__package__", "scripts" if packaged else "")
    monkeypatch.setattr(module, "wheel_manifest", lambda path: manifest)
    monkeypatch.setattr(module, "_stage_wheels", lambda *args: [])
    monkeypatch.setattr(module, "_write_new", lambda *args: None)
    monkeypatch.setattr(module, "_regular_executable", lambda *args: None)
    monkeypatch.setattr(module, "_validate_runtime_wheel_imports", lambda *args: None)
    monkeypatch.setattr(module, "_verify_recovery_help", lambda *args: None)
    monkeypatch.setattr(module, "_validate_probe", lambda *args: [])
    monkeypatch.setattr(module, "_dependency_wheel_manifest", lambda *args: {"packages": {}})
    monkeypatch.setattr(
        module,
        "_bounded_regular",
        lambda path, *args, **kwargs: lock if path.name == "uv.lock" else requirements,
    )

    def run(command, *, env):
        if "export" in command:
            return requirements
        if "-c" in command:
            return json.dumps(probe).encode()
        return b""

    monkeypatch.setattr(module, "_run", run)
    options = dict(
        project_root=tmp_path,
        dependency_requirements=tmp_path / "requirements.txt",
        dependency_wheelhouse=tmp_path / "dependencies",
        **{"run_pilot_database_journey" if pilot else "run_user_journey": True},
    )
    if rejected:
        with pytest.raises(ValueError) as error:
            verify_release_install(tmp_path, tmp_path / "uv", tmp_path / "python", **options)
        assert error.value is sentinel
    else:
        result = verify_release_install(tmp_path, tmp_path / "uv", tmp_path / "python", **options)
        assert result["pilot_database_journey" if pilot else "user_journey"] is receipt
        assert not result["live_cluster_contacted"] and not result["release_candidate_accepted"]
    assert len(calls) == 1
    args, kwargs = calls[0]
    environment, output = args[:2]
    assert environment.name == "venv" and output.parent == environment.parent
    assert output.name == ("pilot-database-journey" if pilot else "user-journey")
    assert "PYTHONPATH" not in kwargs["base_env"] and "VIRTUAL_ENV" not in kwargs["base_env"]
    if pilot:
        assert args[2] is manifest
        expected_options = dict(
            include_process=False,
            include_host=False,
            include_recovery=False,
            previous_environment=None,
            previous_manifest=None,
        )
    else:
        assert len(args) == 2
        expected_options = dict(
            include_execution=False, include_recovery=False, include_disposition=False
        )
    assert {key: value for key, value in kwargs.items() if key != "base_env"} == expected_options


@pytest.mark.parametrize(
    "journey",
    [
        "run_user_journey",
        "run_execution_journey",
        "run_pilot_database_journey",
        "run_pilot_process_journey",
        "run_pilot_host_journey",
        "run_pilot_recovery_journey",
        "run_populated_recovery_journey",
        "run_disposition_recovery_journey",
    ],
)
def test_journey_requires_complete_dependency_wheelhouse(tmp_path, journey):
    with pytest.raises(ValueError, match="complete dependency wheelhouse"):
        verify_release_install(
            tmp_path,
            tmp_path / "uv",
            tmp_path / "python",
            **{journey: True},
        )


@pytest.mark.parametrize(
    "journeys",
    [
        {"run_user_journey": True, "run_execution_journey": True},
        {"run_execution_journey": True, "run_pilot_database_journey": True},
        {"run_user_journey": True, "run_pilot_database_journey": True},
        {"run_user_journey": True, "run_pilot_process_journey": True},
        {"run_execution_journey": True, "run_pilot_process_journey": True},
        {"run_pilot_database_journey": True, "run_pilot_process_journey": True},
        {"run_user_journey": True, "run_pilot_host_journey": True},
        {"run_execution_journey": True, "run_pilot_host_journey": True},
        {"run_pilot_database_journey": True, "run_pilot_host_journey": True},
        {"run_pilot_process_journey": True, "run_pilot_host_journey": True},
        {"run_user_journey": True, "run_pilot_recovery_journey": True},
        {"run_execution_journey": True, "run_pilot_recovery_journey": True},
        {"run_pilot_database_journey": True, "run_pilot_recovery_journey": True},
        {"run_pilot_process_journey": True, "run_pilot_recovery_journey": True},
        {"run_pilot_host_journey": True, "run_pilot_recovery_journey": True},
        {"run_user_journey": True, "run_populated_recovery_journey": True},
        {"run_execution_journey": True, "run_populated_recovery_journey": True},
        {"run_pilot_database_journey": True, "run_populated_recovery_journey": True},
        {"run_pilot_process_journey": True, "run_populated_recovery_journey": True},
        {"run_pilot_host_journey": True, "run_populated_recovery_journey": True},
        {"run_pilot_recovery_journey": True, "run_populated_recovery_journey": True},
        {"run_user_journey": True, "run_disposition_recovery_journey": True},
        {"run_execution_journey": True, "run_disposition_recovery_journey": True},
        {"run_pilot_database_journey": True, "run_disposition_recovery_journey": True},
        {"run_pilot_process_journey": True, "run_disposition_recovery_journey": True},
        {"run_pilot_host_journey": True, "run_disposition_recovery_journey": True},
        {"run_pilot_recovery_journey": True, "run_disposition_recovery_journey": True},
        {"run_populated_recovery_journey": True, "run_disposition_recovery_journey": True},
    ],
)
def test_user_journey_depth_is_explicit_and_exclusive(tmp_path, journeys):
    with pytest.raises(ValueError, match="choose one"):
        verify_release_install(
            tmp_path,
            tmp_path / "uv",
            tmp_path / "python",
            project_root=tmp_path,
            dependency_requirements=tmp_path / "requirements.txt",
            dependency_wheelhouse=tmp_path / "wheels",
            **journeys,
        )


@pytest.mark.parametrize(
    ("fault", "message"),
    [
        ("missing-package", "package set"),
        ("extra-package", "package set"),
        ("wrong-version", "distribution changed"),
        ("wrong-module", "distribution changed"),
        ("outside-module", "distribution changed"),
        ("missing-entry-map", "entry point set"),
        ("missing-entry", "distribution changed"),
        ("extra-entry", "distribution changed"),
        ("duplicate-entry", "distribution changed"),
        ("manifest-drift", "manifest package set"),
    ],
)
def test_probe_rejects_distribution_and_entry_point_drift(fault, message):
    probe, manifest = fixture()
    if fault == "missing-package":
        probe["packages"].pop("gpu-platform-agent")
    elif fault == "extra-package":
        probe["packages"]["other"] = probe["packages"]["gpu-platform-agent"]
    elif fault == "wrong-version":
        probe["packages"]["gpu-platform-agent"]["version"] = "0.2.0"
    elif fault == "wrong-module":
        probe["packages"]["gpu-platform-agent"]["module"] = "gpu_platform"
    elif fault == "outside-module":
        probe["packages"]["gpu-platform-agent"]["module_file"] = "other/__init__.py"
    elif fault == "missing-entry-map":
        probe["entry_points"].pop("gpu-platform-agent")
    elif fault == "missing-entry":
        probe["entry_points"]["gpu-platform-agent"].pop()
    elif fault == "extra-entry":
        probe["entry_points"]["gpu-platform-client"] = ["unexpected"]
    elif fault == "duplicate-entry":
        probe["entry_points"]["gpu-platform-cli"] = ["gpuctl", "gpuctl"]
    elif fault == "manifest-drift":
        manifest["packages"].pop("gpu-platform-agent")
    with pytest.raises(ValueError, match=message):
        _validate_probe(probe, manifest)


def test_console_script_requires_owner_nonwritable_regular_executable(tmp_path):
    executable = tmp_path / "command"
    executable.write_text("#!/bin/sh\nexit 0\n")
    executable.chmod(0o755)
    _regular_executable(executable)
    executable.chmod(0o775)
    with pytest.raises(ValueError, match="owner non-writable"):
        _regular_executable(executable)
    executable.unlink()
    executable.mkdir()
    with pytest.raises(ValueError, match="owner non-writable"):
        _regular_executable(executable)


def test_subprocess_failure_and_output_limit_fail_closed(tmp_path):
    failure = tmp_path / "failure"
    failure.write_text("#!/bin/sh\nexit 7\n")
    failure.chmod(0o755)
    with pytest.raises(ValueError, match="subprocess failed"):
        _run([failure])

    noisy = tmp_path / "noisy"
    noisy.write_text("#!/bin/sh\nexec head -c 1048577 /dev/zero\n")
    noisy.chmod(0o755)
    with pytest.raises(ValueError, match="output exceeded"):
        _run([noisy])


def test_receipt_is_new_owner_private_and_never_overwritten(tmp_path):
    output = tmp_path / "private" / "receipt.json"
    _write_new(output.resolve(), json.dumps({"contract": "test"}).encode())
    assert stat_mode(output) == 0o600
    with pytest.raises(FileExistsError):
        _write_new(output.resolve(), b"changed")
    with pytest.raises(ValueError, match="absolute"):
        _write_new(Path("relative.json"), b"value")


def stat_mode(path):
    return os.stat(path).st_mode & 0o777
