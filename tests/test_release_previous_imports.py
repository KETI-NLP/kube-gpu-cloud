"""An explicit old062 import profile never weakens the current release probe."""

import hashlib
import json
import subprocess
import sys
import zipfile

import pytest
from gpu_platform.entrypoints import release_install_probe as p
from test_release_install_smoke import fixture as probe_fixture
from test_release_runtime_imports import installed as installed

from scripts import verify_release_install as m

CAPTURE = "gpu_platform.entrypoints.database_backup_capture"
CURRENT_ONLY = (
    CAPTURE,
    "gpu_platform.entrypoints.restore_observation_archive",
    "gpu_platform_agent.observation_outbox_backup",
    "gpu_platform.entrypoints.release_storage_diagnostic_probe",
    "gpu_platform_agent.rm_client_storage_capture",
    "gpu_platform_agent.rm_client_storage_decode",
    "gpu_platform_agent.rm_client_storage_program",
    "gpu_platform_agent.rm_client_storage_trace",
    "gpu_platform_agent.runtime_rm_history_capture",
    "gpu_platform_agent.runtime_rm_user_tasks",
    "gpu_platform_evidence.runtime_gsp_diagnostic",
    "gpu_platform_evidence.runtime_task_process_window",
    "gpu_platform_evidence.runtime_operating_review",
    "gpu_platform.adapters.postgres.runtime_operating_review",
    "gpu_platform.domain.serving_operating_release",
)


def previous():
    result, manifest = probe_fixture()
    result.pop("storage_diagnostic")
    for name in CURRENT_ONLY:
        result["runtime_imports"].pop(name)
    return result, manifest


def test_closed_old_profile_does_not_relax_current_imports():
    result, manifest = previous()
    assert len(p.RUNTIME_MODULES) == 54 and len(p.SCHEMA062_RUNTIME_MODULES) == 39
    assert p.RUNTIME_MODULES == p.SCHEMA062_RUNTIME_MODULES + CURRENT_ONLY
    assert len(p._validate_probe(result, manifest, source_schema_version=62)) == 27
    with pytest.raises(ValueError, match="invalid release install probe"):
        p._validate_probe(result, manifest)
    current, _ = probe_fixture()
    with pytest.raises(ValueError, match="invalid release install probe"):
        p._validate_probe(current, manifest, source_schema_version=62)


@pytest.mark.parametrize("version", [True, False, 0, 53, 61, 63, 64, "62", 62.0])
def test_unknown_historical_profile_rejected_without_wheel_contact(version, tmp_path):
    result, manifest = previous()
    with pytest.raises(ValueError, match="historical release import profile"):
        p._validate_probe(result, manifest, source_schema_version=version)
    with pytest.raises(ValueError, match="historical release import profile"):
        m._validate_runtime_wheel_imports(
            result, tmp_path / "absent", source_schema_version=version
        )


@pytest.mark.parametrize("fault", ["missing", "extra", "hash", "path"])
def test_old_profile_is_still_exact_and_fail_closed(fault):
    result, manifest = previous()
    name = p.SCHEMA062_RUNTIME_MODULES[0]
    if fault == "missing":
        result["runtime_imports"].pop(name)
    elif fault == "extra":
        result["runtime_imports"]["arbitrary.module"] = result["runtime_imports"][name]
    else:
        result["runtime_imports"][name]["sha256" if fault == "hash" else "module_file"] = "invalid"
    with pytest.raises(ValueError, match="runtime module"):
        p._validate_probe(result, manifest, source_schema_version=62)


def test_real_old_probe_succeeds_but_current_probe_requires_new_module(installed):
    (installed / (CAPTURE.replace(".", "/") + ".py")).unlink()
    code = "import site,sys;sys.path.insert(0,sys.argv[1]);site.getsitepackages=lambda root=sys.argv[1]:[root];sys.argv=sys.argv[2:];exec(sys.argv[0])"

    def run(probe):
        return subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                "-c",
                code,
                str(installed),
                probe,
                json.dumps(p.MODULES),
                "",
            ],
            capture_output=True,
            timeout=20,
        )

    old = run(p.SCHEMA062_PROBE)
    assert old.returncode == 0, old.stderr
    _, manifest = previous()
    assert len(p._validate_probe(json.loads(old.stdout), manifest, source_schema_version=62)) == 27
    current = run(p.PROBE)
    assert current.returncode != 0 and CAPTURE.encode() in current.stderr and not current.stdout


@pytest.mark.parametrize("fault", [None, "imported-hash", "missing-wheel", "duplicate"])
def test_old_imports_match_exact_same_wheel_bytes(tmp_path, fault):
    result, _ = previous()
    with zipfile.ZipFile(tmp_path / "old.whl", "w") as out:
        for name, item in result["runtime_imports"].items():
            raw = b"# TEST old installed module\n"
            item["sha256"] = hashlib.sha256(raw).hexdigest()
            if fault == "missing-wheel" and name == p.SCHEMA062_RUNTIME_MODULES[0]:
                continue
            out.writestr(item["module_file"], raw)
    if fault == "imported-hash":
        result["runtime_imports"][p.SCHEMA062_RUNTIME_MODULES[0]]["sha256"] = "d" * 64
    elif fault == "duplicate":
        with zipfile.ZipFile(tmp_path / "extra.whl", "w") as out:
            out.writestr(p.SCHEMA062_RUNTIME_MODULES[0].replace(".", "/") + ".py", b"# duplicate")
    if fault is None:
        m._validate_runtime_wheel_imports(result, tmp_path, source_schema_version=62)
        with pytest.raises(ValueError, match="bytes differ from wheels"):
            m._validate_runtime_wheel_imports(result, tmp_path)
    else:
        with pytest.raises(ValueError, match="runtime module"):
            m._validate_runtime_wheel_imports(result, tmp_path, source_schema_version=62)
