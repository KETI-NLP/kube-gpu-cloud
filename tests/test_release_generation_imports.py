"""Fresh TEST installations: V3 lazy providers must exist in accepted wheels."""

import hashlib
import json
import zipfile

import pytest
import test_release_runtime_imports as f
from gpu_platform.entrypoints import release_install_probe as p

from scripts import verify_release_install as verifier

installed = f.installed
inputs = f.inputs

V3_MODULES = tuple(
    "gpu_platform_agent." + name
    for name in (
        "runtime_target_driver_trace",
        "runtime_rm_os_block_trace",
        "runtime_rm_os_block_sizes",
        "runtime_rm_os_block_callers",
        "runtime_rm_rwlock_trace",
        "runtime_rm_os_error_program",
        "runtime_rm_os_error_trace",
        "runtime_rm_generation_program",
        "runtime_rm_generation_trace",
        "runtime_rm_retirement_program",
        "runtime_rm_retirement_trace",
        "runtime_rm_retained_history",
    )
) + ("gpu_platform_evidence.runtime_rm_generation",)


def test_v3_dependency_set_is_closed_unique_and_not_cli_or_plugin_discovery():
    historical = p.SCHEMA062_RUNTIME_MODULES
    assert len(historical) == len(set(historical)) == 39
    assert p._runtime_modules(62) == historical
    assert p.RUNTIME_MODULES == historical + (
        "gpu_platform.entrypoints.database_backup_capture",
        "gpu_platform.entrypoints.restore_observation_archive",
        "gpu_platform_agent.observation_outbox_backup",
    )
    assert len(p.RUNTIME_MODULES) == len(set(p.RUNTIME_MODULES)) == 42
    assert p._runtime_modules() == p.RUNTIME_MODULES
    assert len(V3_MODULES) == 13 and set(V3_MODULES) <= set(p.RUNTIME_MODULES)
    assert all("__main__" not in name and "plugin" not in name for name in p.RUNTIME_MODULES)


@pytest.mark.parametrize("name", V3_MODULES)
@pytest.mark.parametrize("fault", ["missing", "dependency", "shadowed"])
def test_every_v3_provider_is_really_imported_from_fresh_install(installed, tmp_path, name, fault):
    path = installed / (name.replace(".", "/") + ".py")
    prefix = ""
    if fault == "missing":
        path.unlink()
    elif fault == "dependency":
        path.write_text("import TEST_missing_generation_dependency\n")
    else:
        outside = tmp_path / "TEST-foreign.py"
        outside.write_text("# TEST outside wheel\n")
        prefix = (
            f"import types;shadow=types.ModuleType({name!r});"
            f"shadow.__file__={str(outside)!r};sys.modules[{name!r}]=shadow;"
        )
    result = f.run(installed, prefix)
    assert result.returncode != 0 and not result.stdout
    assert any(
        message in result.stderr
        for message in (b"ModuleNotFoundError", b"ReleaseRuntimeModuleOutsideFreshEnvironment")
    )


@pytest.mark.parametrize("name", V3_MODULES)
def test_success_then_changed_v3_dependency_is_not_adopted_on_restart(installed, name):
    first = f.run(installed)
    assert first.returncode == 0
    path = installed / (name.replace(".", "/") + ".py")
    before = path.read_bytes()
    path.write_text("raise ImportError('TEST generation dependency changed')\n")
    failed = f.run(installed)
    assert failed.returncode != 0 and not failed.stdout
    path.write_bytes(before + b"# TEST new installed generation bytes\n")
    fresh = f.run(installed)
    assert fresh.returncode == 0
    entry = json.loads(fresh.stdout)["runtime_imports"][name]
    assert entry["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert entry != json.loads(first.stdout)["runtime_imports"][name]


@pytest.mark.parametrize("name", V3_MODULES)
@pytest.mark.parametrize("fault", ["imported-hash", "duplicate", "symlink"])
def test_v3_import_bytes_require_exact_unique_regular_wheel_members(inputs, name, fault):
    _, wheels, report = inputs
    relative = name.replace(".", "/") + ".py"
    if fault == "imported-hash":
        report["probe"]["runtime_imports"][name]["sha256"] = "d" * 64
    else:
        with zipfile.ZipFile(wheels / "TEST-extra.whl", "w") as out:
            item = zipfile.ZipInfo(relative)
            item.external_attr = (0o120777 if fault == "symlink" else 0o100644) << 16
            out.writestr(item, b"# TEST duplicate or link\n")
    with pytest.raises(ValueError):
        verifier._validate_runtime_wheel_imports(report["probe"], wheels)
