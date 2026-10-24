"""Real isolated import/metadata processes; TEST distributions, never host ports."""

import hashlib
import json
import subprocess
import sys
import zipfile

import pytest
from gpu_platform.entrypoints import release_install_probe as p
from gpu_platform.entrypoints.release_storage_diagnostic_probe import expected
from test_release_install_smoke import fixture as probe_fixture
from test_release_runtime_image import inputs as inputs

from scripts import verify_release_install as m


@pytest.fixture
def installed(tmp_path):
    root = tmp_path / "site"
    root.mkdir()
    for package, module in p.MODULES.items():
        target = root / module
        target.mkdir()
        (target / "__init__.py").write_text("# TEST installed package\n")
        # A recursive discovery/import would execute this. The closed import
        # set must never discover plugin/CLI entrypoints or invoke main().
        (target / "__main__.py").write_text("raise AssertionError('TEST not an import target')\n")
        metadata = root / (package.replace("-", "_") + "-0.1.0.dist-info")
        metadata.mkdir()
        (metadata / "METADATA").write_text(f"Name: {package}\nVersion: 0.1.0\n")
        (metadata / "entry_points.txt").write_text(
            "[console_scripts]\n"
            + "".join(f"{entry} = {module}:main\n" for entry in sorted(p.ENTRY_POINTS[package]))
        )
    for name in p.RUNTIME_MODULES:
        path = root / (name.replace(".", "/") + ".py")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# TEST imported runtime\n")
    # TEST metadata fixture only. Actual declaration inspection is tested with
    # real source and separately in a fresh wheel-only installation.
    (root / "gpu_platform/entrypoints/release_storage_diagnostic_probe.py").write_text(
        "def inspect():\n    return " + repr(expected()) + "\n"
    )
    return root


def run(root, prefix=""):
    code = (
        "import site,sys;sys.path.insert(0,sys.argv[1]);"
        "site.getsitepackages=lambda root=sys.argv[1]:[root];"
        "sys.argv=sys.argv[2:];" + prefix + "exec(sys.argv[0])"
    )
    return subprocess.run(
        [sys.executable, "-I", "-B", "-c", code, str(root), p.PROBE, json.dumps(p.MODULES), ""],
        capture_output=True,
        timeout=20,
    )


def test_real_imports_are_exact_fresh_module_paths_and_wheel_comparable_hashes(installed):
    row = run(installed)
    assert row.returncode == 0, row.stderr
    result = json.loads(row.stdout)
    _, manifest = probe_fixture()
    assert len(p._validate_probe(result, manifest)) == 27
    assert set(result["runtime_imports"]) == set(p.RUNTIME_MODULES)
    for name, item in result["runtime_imports"].items():
        assert item["module_file"] == name.replace(".", "/") + ".py"
        assert (
            item["sha256"]
            == hashlib.sha256((installed / item["module_file"]).read_bytes()).hexdigest()
        )


@pytest.mark.parametrize(
    "name",
    [
        "gpu_platform.entrypoints.restore_observation_archive",
        "gpu_platform_agent.observation_outbox_backup",
    ],
)
def test_current_recovery_module_missing_is_not_accepted(installed, name):
    (installed / (name.replace(".", "/") + ".py")).unlink()
    assert run(installed).returncode != 0


def test_historical062_probe_does_not_require_current_recovery_modules(installed, monkeypatch):
    for name in set(p.RUNTIME_MODULES) - set(p.SCHEMA062_RUNTIME_MODULES):
        (installed / (name.replace(".", "/") + ".py")).unlink()
    monkeypatch.setattr(p, "PROBE", p.SCHEMA062_PROBE)
    row = run(installed)
    assert row.returncode == 0, row.stderr
    result = json.loads(row.stdout)
    _, manifest = probe_fixture()
    assert len(p._validate_probe(result, manifest, source_schema_version=62)) == 27
    assert set(result["runtime_imports"]) == set(p.SCHEMA062_RUNTIME_MODULES)
    assert len(result["runtime_imports"]) == 39


@pytest.mark.parametrize("fault", ["missing", "dependency", "outside", "oversize"])
def test_missing_unloadable_shadowed_or_unbounded_runtime_does_not_pass(installed, tmp_path, fault):
    name = "gpu_platform_agent.runtime_target_driver_preflight"
    path = installed / (name.replace(".", "/") + ".py")
    prefix = ""
    if fault == "missing":
        path.unlink()
    elif fault == "dependency":
        path.write_text("import TEST_missing_runtime_dependency\n")
    elif fault == "oversize":
        path.write_text("#" + "x" * (1024 * 1024))
    else:
        foreign = tmp_path / "foreign.py"
        foreign.write_text("# TEST outside environment\n")
        prefix = (
            f"import types;shadow=types.ModuleType({name!r});"
            f"shadow.__file__={str(foreign)!r};sys.modules[{name!r}]=shadow;"
        )
    result = run(installed, prefix)
    assert result.returncode != 0 and not result.stdout
    expected = {
        "missing": b"ModuleNotFoundError",
        "dependency": b"TEST_missing_runtime_dependency",
        "outside": b"ReleaseRuntimeModuleOutsideFreshEnvironment",
        "oversize": b"ReleaseRuntimeModuleTooLarge",
    }
    assert expected[fault] in result.stderr


def test_failed_import_then_fresh_process_never_reuses_cached_success(installed):
    assert run(installed).returncode == 0
    path = installed / "gpu_platform_agent/runtime_target_capture_recovery.py"
    path.write_text("raise ImportError('TEST changed dependency')\n")
    failed = run(installed)
    assert failed.returncode != 0 and b"TEST changed dependency" in failed.stderr
    path.write_text("# TEST corrected installed bytes\n")
    result = run(installed)
    assert result.returncode == 0
    item = json.loads(result.stdout)["runtime_imports"][
        "gpu_platform_agent.runtime_target_capture_recovery"
    ]
    assert item["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.mark.parametrize("fault", ["missing", "extra", "path", "hash", "shape"])
def test_probe_refuses_incomplete_or_malformed_import_receipt(fault):
    result, manifest = probe_fixture()
    name = p.RUNTIME_MODULES[0]
    if fault == "missing":
        result["runtime_imports"].pop(name)
    elif fault == "extra":
        result["runtime_imports"]["arbitrary.module"] = result["runtime_imports"][name]
    elif fault == "shape":
        result["runtime_imports"][name]["authority"] = True
    else:
        key = "module_file" if fault == "path" else "sha256"
        result["runtime_imports"][name][key] = "invalid"
    with pytest.raises(ValueError, match="runtime module"):
        p._validate_probe(result, manifest)


@pytest.mark.parametrize("fault", ["imported-hash", "missing-wheel", "duplicate", "symlink"])
def test_imported_bytes_must_match_same_unique_regular_wheel_members(inputs, fault):
    _, wheels, report = inputs
    name = p.RUNTIME_MODULES[0]
    relative = name.replace(".", "/") + ".py"
    if fault == "imported-hash":
        report["probe"]["runtime_imports"][name]["sha256"] = "d" * 64
    elif fault == "missing-wheel":
        (wheels / "gpu_platform_agent-0.1.0-py3-none-any.whl").unlink()
    else:
        with zipfile.ZipFile(wheels / "TEST-extra.whl", "w") as out:
            item = zipfile.ZipInfo(relative)
            item.external_attr = (0o120777 if fault == "symlink" else 0o100644) << 16
            out.writestr(item, b"# duplicate or foreign\n")
    with pytest.raises(ValueError):
        m._validate_runtime_wheel_imports(report["probe"], wheels)
