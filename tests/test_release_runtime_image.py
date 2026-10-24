"""Synthetic exact-image responses are packaging tests, never live acceptance."""

import copy
import hashlib
import json
import subprocess
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest
from gpu_platform.entrypoints.release_storage_diagnostic_probe import expected

from scripts import verify_release_install as audit

IMAGE = "sha256:" + "a" * 64
REQUIREMENTS = b"anyio==4.15.1 --hash=sha256:" + b"b" * 64 + b"\n"


@pytest.fixture
def inputs(tmp_path, monkeypatch):
    wheels = tmp_path / "wheels"
    wheels.mkdir()
    for index, (package, module) in enumerate(audit.MODULES.items()):
        directory = tmp_path / "packages" / str(index) / "src" / module
        directory.mkdir(parents=True)
        (directory / "__init__.py").write_bytes(b"# product\n")
        (directory / "schema.sql").write_bytes(b"-- immutable\n")
        for name in audit.RUNTIME_MODULES:
            if name.split(".")[0] == module:
                target = directory.parent / (name.replace(".", "/") + ".py")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(b"# runtime\n")
        with zipfile.ZipFile(
            wheels / (package.replace("-", "_") + "-0.1.0-py3-none-any.whl"), "w"
        ) as archive:
            archive.writestr(module + "/__init__.py", b"# product\n")
            archive.writestr(module + "/schema.sql", b"-- immutable\n")
            for name in audit.RUNTIME_MODULES:
                if name.split(".")[0] == module:
                    archive.writestr(name.replace(".", "/") + ".py", b"# runtime\n")
        (wheels / (package.replace("-", "_") + "-0.1.0-py3-none-any.whl")).chmod(0o600)
    (tmp_path / "uv.lock").write_bytes(b"frozen")
    monkeypatch.setattr(audit, "_run", lambda command: REQUIREMENTS)
    manifest = audit.wheel_manifest(wheels)
    probe = {
        "storage_diagnostic": expected(),
        "packages": {
            package: {"version": "0.1.0", "module": module, "module_file": module + "/__init__.py"}
            for package, module in audit.MODULES.items()
        },
        "entry_points": {
            package: sorted(entries) for package, entries in audit.ENTRY_POINTS.items()
        },
        "dependencies": {"anyio": "4.15.1", **audit.RUNTIME_INSTALLERS},
        "runtime_imports": {
            name: {
                "module_file": name.replace(".", "/") + ".py",
                "sha256": hashlib.sha256(b"# runtime\n").hexdigest(),
            }
            for name in audit.RUNTIME_MODULES
        },
    }
    result = {
        "probe": probe,
        "payload": audit._runtime_payload(wheels, tmp_path),
        "release": {**manifest, "python_version": audit.RUNTIME_PYTHON, "architecture": "x86_64"},
        "python_version": audit.RUNTIME_PYTHON,
        "architecture": "x86_64",
        "uid": 10001,
        "gid": 10001,
    }
    return tmp_path, wheels, result


def runner_for(result, *, inspect_change=None, probe_change=None, fault=None, after_cli=None):
    calls = []

    def runner(command, **kwargs):
        calls.append(command)
        assert kwargs == {"capture_output": True, "text": True, "timeout": 120, "check": False}
        if command[:3] == ["docker", "image", "inspect"]:
            value = [
                {
                    "Id": IMAGE,
                    "Os": "linux",
                    "Architecture": "amd64",
                    "Config": {"User": "10001:10001"},
                }
            ]
            if inspect_change:
                inspect_change(value)
        elif command[-1] == audit.PROBE:
            value = copy.deepcopy(result)
            if probe_change:
                probe_change(value)
        else:
            if after_cli and command[-1] == "--help":
                after_cli()
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        if fault == "timeout":
            raise subprocess.TimeoutExpired(command, 120)
        return SimpleNamespace(
            returncode=1 if fault == "exit" else 0,
            stdout="not-json" if fault == "json" else json.dumps(value),
            stderr="sensitive" * audit.MAX_OUTPUT if fault == "large" else "",
        )

    return runner, calls


def verify(inputs, runner):
    root, wheels, _ = inputs
    return audit.verify_release_runtime_image(wheels, IMAGE, "/fake/uv", root, runner=runner)


def test_exact_image_has_only_offline_nonroot_readonly_checks_and_reopens(inputs):
    runner, calls = runner_for(inputs[2])
    first = verify(inputs, runner)
    assert first == verify(inputs, runner)
    assert first["source_wheel_installed_payload_files"] == 14 + len(audit.RUNTIME_MODULES)
    assert first["release_runtime_modules_imported"] == len(audit.RUNTIME_MODULES)
    assert first["storage_diagnostic"] == expected()
    consoles = {name for entries in audit.ENTRY_POINTS.values() for name in entries}
    assert first["console_entry_points_executed"] == len(consoles)
    assert first["runtime_dependencies"] == 1
    assert first["release_candidate_accepted"] is False
    assert first["live_cluster_contacted"] is False
    assert first["recovery_help_commands_executed"] == 3
    assert len(calls) == 2 * (len(consoles) + 3 + 3)
    assert {
        Path(command[-2]).name
        for command in calls
        if command[-1] == "--help" and len(command) >= 3 and command[-3].endswith("sys.argv[1:])")
    } == consoles
    for executable, *arguments in audit.RECOVERY_HELP_COMMANDS:
        target = "python3.12" if executable == "python" else executable
        assert (
            sum(
                call[-len(arguments) - 1 :] == ["/usr/local/bin/" + target, *arguments]
                for call in calls
            )
            == 2
        )
    for command in calls:
        if command[1] != "run":
            continue
        assert command[:6] == ["docker", "run", "--rm", "--pull=never", "--network", "none"]
        assert "--read-only" in command and "--cap-drop" in command
        assert command[command.index("--user") + 1] == "10001:10001"
        assert command[command.index("--entrypoint") + 2] == IMAGE
        assert "--mount" not in command and "-v" not in command


@pytest.mark.parametrize("image", ["tag:latest", "sha256:" + "A" * 64, "sha256:" + "a" * 63, None])
def test_tags_or_malformed_ids_never_start_docker(inputs, image):
    runner, calls = runner_for(inputs[2])
    with pytest.raises(ValueError, match="exact release"):
        audit.verify_release_runtime_image(inputs[1], image, "/fake/uv", inputs[0], runner=runner)
    assert calls == []


@pytest.mark.parametrize(
    "field,value",
    [
        ("Id", "sha256:" + "c" * 64),
        ("Architecture", "arm64"),
        ("Os", "windows"),
        ("Config", None),
        ("Config", {"User": "root"}),
    ],
)
def test_wrong_inspect_identity_never_runs_image(inputs, field, value):
    runner, calls = runner_for(
        inputs[2], inspect_change=lambda rows: rows[0].update({field: value})
    )
    with pytest.raises(ValueError, match="inspect"):
        verify(inputs, runner)
    assert len(calls) == 1


@pytest.mark.parametrize(
    "field,value",
    [
        ("python_version", "3.12.10"),
        ("architecture", "aarch64"),
        ("uid", 0),
        ("gid", 0),
        ("payload", {}),
        ("release", {}),
    ],
)
def test_incomplete_wrong_runtime_or_manifest_stops_before_cli(inputs, field, value):
    runner, calls = runner_for(inputs[2], probe_change=lambda row: row.update({field: value}))
    with pytest.raises(ValueError, match="probe"):
        verify(inputs, runner)
    assert len(calls) == 2


@pytest.mark.parametrize("fault", ["timeout", "exit", "json", "large"])
def test_bounded_failures_do_not_leak_subprocess_output(inputs, fault):
    runner, _ = runner_for(inputs[2], fault=fault)
    with pytest.raises(ValueError) as error:
        verify(inputs, runner)
    assert "sensitive" not in str(error.value)


@pytest.mark.parametrize(
    "change", ["extra_dependency", "wrong_version", "missing_cli", "payload_byte"]
)
def test_runtime_drift_is_not_accepted(inputs, change):
    def mutate(row):
        if change == "extra_dependency":
            row["probe"]["dependencies"]["pytest"] = "9.0.0"
        elif change == "wrong_version":
            row["probe"]["dependencies"]["anyio"] = "4.0.0"
        elif change == "missing_cli":
            row["probe"]["entry_points"]["gpu-platform-cli"] = []
        else:
            row["payload"]["gpu_platform/schema.sql"] = "c" * 64

    runner, _ = runner_for(inputs[2], probe_change=mutate)
    with pytest.raises(ValueError):
        verify(inputs, runner)


@pytest.mark.parametrize("target", ["source", "lock", "wheel"])
def test_input_change_during_cli_checks_fails_final_fingerprint(inputs, target):
    root, wheels, result = inputs

    def mutate():
        if target == "lock":
            (root / "uv.lock").write_bytes(b"changed")
        elif target == "source":
            (root / "packages/0/src/gpu_platform_agent/__init__.py").write_bytes(b"changed")
        else:
            path = next(wheels.glob("*.whl"))
            if not getattr(mutate, "changed", False):
                with zipfile.ZipFile(path, "a") as archive:
                    archive.writestr("extra.dist-info/new", b"changed")
                mutate.changed = True

    runner, _ = runner_for(result, after_cli=mutate)
    with pytest.raises(ValueError):
        verify(inputs, runner)


def test_source_mismatch_and_symlink_are_rejected_before_docker(inputs):
    root, wheels, result = inputs
    source = root / "packages/0/src/gpu_platform_agent/__init__.py"
    source.write_bytes(b"changed")
    runner, calls = runner_for(result)
    with pytest.raises(ValueError, match="current source"):
        verify(inputs, runner)
    source.write_bytes(b"# product\n")
    source.unlink()
    source.symlink_to(root / "uv.lock")
    with pytest.raises(ValueError, match="not regular"):
        audit._runtime_payload(wheels, root)
    assert calls == []


def test_dependency_markers_are_evaluated_for_target_not_development_host():
    requirements = (
        REQUIREMENTS
        + b"colorama==0.4.6 ; sys_platform == 'win32' \\\n"
        + b"    --hash=sha256:"
        + b"c" * 64
        + b"\n"
    )
    assert audit._runtime_dependencies(requirements)["packages"] == {
        "anyio": {"version": "4.15.1"},
        "pip": {"version": "25.0.1"},
    }
    with pytest.raises(ValueError, match="pin"):
        audit._runtime_dependencies(b"anyio>=4\n")
    with pytest.raises(ValueError, match="pin"):
        audit._runtime_dependencies(REQUIREMENTS + REQUIREMENTS)


def test_payload_fingerprint_is_canonical(inputs):
    runner, _ = runner_for(inputs[2])
    assert (
        verify(inputs, runner)["payload_sha256"]
        == hashlib.sha256(audit._canonical(inputs[2]["payload"])).hexdigest()
    )


@pytest.mark.parametrize("failed_call", [2, 3, 4, 31, 32, 33])
def test_manifest_permission_pip_or_cli_failure_cannot_be_a_success(inputs, failed_call):
    delegate, calls = runner_for(inputs[2])

    def runner(command, **kwargs):
        response = delegate(command, **kwargs)
        if len(calls) == failed_call:
            return SimpleNamespace(returncode=1, stdout="", stderr="private diagnostic")
        return response

    with pytest.raises(ValueError, match="subprocess") as error:
        verify(inputs, runner)
    assert "private" not in str(error.value)
    assert len(calls) == failed_call


def test_runtime_probe_python_is_syntactically_valid():
    compile("import sys,json;" + audit.RUNTIME_PROBE, "runtime-probe", "exec")


def test_offline_recipe_preserves_private_context_but_readable_image_manifest():
    recipe = (
        Path(__file__).resolve().parents[1] / "deploy/pilot-runtime/Containerfile"
    ).read_text()
    assert "ARG REVIEWED_BASE\nFROM ${REVIEWED_BASE}" in recipe
    assert "COPY --chmod=644 release.json" in recipe
    assert "--no-index --no-deps --force-reinstall" in recipe
    assert "USER 10001:10001" in recipe
    assert "apt-get" not in recipe and "curl " not in recipe
