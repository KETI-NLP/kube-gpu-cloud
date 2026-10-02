"""Declared build targets never replace native installation verification."""

import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path

import pytest
from gpu_platform.entrypoints.deployment import wheel_manifest
from gpu_platform.entrypoints.deployment_config import RELEASE_PACKAGES


@pytest.fixture
def wheels(tmp_path):
    for package in RELEASE_PACKAGES:
        path = tmp_path / (package.replace("-", "_") + "-0.1.0-py3-none-any.whl")
        path.write_bytes(package.encode())
        path.chmod(0o600)
    return tmp_path


def test_default_manifest_keeps_host_metadata_and_existing_contract(wheels):
    manifest = wheel_manifest(wheels)
    assert set(manifest) == {"contract", "python_version", "architecture", "packages"}
    assert manifest["contract"] == "gpu-platform-wheel-set/v1"
    assert manifest["python_version"] == ".".join(str(part) for part in sys.version_info[:3])
    assert manifest["architecture"] == platform.machine()


@pytest.mark.parametrize("architecture", ["x86_64", "aarch64"])
def test_explicit_target_only_changes_declared_metadata_and_never_writes(wheels, architecture):
    before = {path.name: path.read_bytes() for path in wheels.iterdir()}
    host = wheel_manifest(wheels)
    target = wheel_manifest(
        wheels, target_python_version="3.12.14", target_architecture=architecture
    )
    assert target == {**host, "python_version": "3.12.14", "architecture": architecture}
    assert target["packages"] == {
        package: hashlib.sha256(package.encode()).hexdigest() for package in RELEASE_PACKAGES
    }
    assert (
        wheel_manifest(wheels, target_python_version="3.12.14", target_architecture=architecture)
        == target
    )
    assert {path.name: path.read_bytes() for path in wheels.iterdir()} == before


@pytest.mark.parametrize(
    "version,architecture",
    [
        ("3.12.14", None),
        (None, "x86_64"),
        ("3.12.14\n", "x86_64"),
        ("3.12", "x86_64"),
        ("3.13.1", "x86_64"),
        ("3.12.014", "x86_64"),
        ("3.12.-1", "x86_64"),
        (123, "x86_64"),
        (True, "x86_64"),
        ("3.12.14", "amd64"),
        ("3.12.14", "aarch64\n"),
        ("3.12.14", True),
    ],
)
def test_partial_or_invalid_target_refuses_before_wheel_io(monkeypatch, version, architecture):
    def forbidden(*_args, **_kwargs):
        pytest.fail("invalid target must not read or hash wheel files")

    monkeypatch.setattr(Path, "glob", forbidden)
    with pytest.raises(ValueError, match="target architecture pair required"):
        wheel_manifest(
            Path("/unused"), target_python_version=version, target_architecture=architecture
        )


@pytest.mark.parametrize("architecture", ["x86_64", "aarch64"])
def test_official_cli_emits_the_declared_target_without_configuration_or_database(
    wheels, architecture
):
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "gpu_platform.entrypoints.deployment",
            "manifest",
            "--wheel-dir",
            str(wheels),
            "--target-python-version",
            "3.12.14",
            "--target-architecture",
            architecture,
        ],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 0 and not result.stderr
    assert json.loads(result.stdout) == wheel_manifest(
        wheels, target_python_version="3.12.14", target_architecture=architecture
    )


@pytest.mark.parametrize(
    "options",
    [["--target-python-version", "3.12.14"], ["--target-architecture", "x86_64"]],
)
def test_official_cli_refuses_partial_target_without_output_or_wheel_read(tmp_path, options):
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "gpu_platform.entrypoints.deployment",
            "manifest",
            "--wheel-dir",
            str(tmp_path / "absent"),
            *options,
        ],
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 2 and not result.stdout
    assert "ValueError: deployment planning failed" in result.stderr
    assert not (tmp_path / "absent").exists()
