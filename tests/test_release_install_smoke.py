"""The release install smoke remains local packaging evidence, not host acceptance."""

import json
import os
from pathlib import Path

import pytest

from scripts.verify_release_install import (
    ENTRY_POINTS,
    MODULES,
    _regular_executable,
    _run,
    _validate_probe,
    _write_new,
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
    probe = {"packages": packages, "entry_points": entry_points}
    manifest = {"packages": {package: "a" * 64 for package in MODULES}}
    return probe, manifest


def test_probe_binds_exact_product_modules_and_unique_entry_points():
    probe, manifest = fixture()
    assert _validate_probe(probe, manifest) == sorted(
        entry for entries in ENTRY_POINTS.values() for entry in entries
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
