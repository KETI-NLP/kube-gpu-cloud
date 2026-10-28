"""Real immutable installation files, never TEST native/Root authority."""

import ast
import copy
import hashlib
import io
import json
import os
import stat
import subprocess
import sys
import tarfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
import test_runtime_pilot_inputs as prepare_f

from scripts import install_runtime_pilot_inputs as module


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def test_original_release_probe_base_and_reviewed_import_extension_AST_preserved():
    from gpu_platform.entrypoints import release_install_probe

    repo = Path(module.__file__).resolve().parent.parent
    original = subprocess.check_output(
        ["git", "show", "8c4a68f:scripts/verify_release_install.py"], cwd=repo
    ).decode()
    current = Path(release_install_probe.__file__).read_text()
    names = {"MODULES", "ENTRY_POINTS", "RUNTIME_PROBE"}

    def declarations(raw):
        value = {}
        for node in ast.parse(raw).body:
            name = (
                node.name
                if isinstance(node, ast.FunctionDef)
                else node.targets[0].id
                if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                else None
            )
            if name in names:
                value[name] = ast.dump(node, include_attributes=False)
        assert set(value) == names
        return value

    reviewed = subprocess.check_output(
        [
            "git",
            "show",
            "5aada06:packages/server/src/gpu_platform/entrypoints/release_install_probe.py",
        ],
        cwd=repo,
    ).decode()
    before, extension, actual = map(declarations, (original, reviewed, current))
    # Package, entrypoint and full-payload checks remain byte-for-byte AST equal.
    # Current-only declarations are a reviewed additive change below; the old
    # schema062 generated probe itself must remain EXACTLY the historical bytes.
    for name in names:
        assert actual[name] == extension[name] == before[name], name
    namespace = {}
    exec(compile(reviewed, "reviewed-schema062-probe", "exec"), namespace)
    assert release_install_probe.SCHEMA062_PROBE == namespace["SCHEMA062_PROBE"]
    assert release_install_probe.SCHEMA062_RUNTIME_MODULES == namespace["SCHEMA062_RUNTIME_MODULES"]
    expected = namespace["_PROBE"].replace(
        "__RUNTIME_MODULES__", repr(release_install_probe.RUNTIME_MODULES)
    )
    expected = expected.replace(
        "\ndependencies = {}\n",
        "\nfrom gpu_platform.entrypoints.release_storage_diagnostic_probe import inspect\n"
        "storage_diagnostic = inspect()\ndependencies = {}\n",
    ).replace(
        '"runtime_imports": runtime_imports}',
        "\"runtime_imports\": runtime_imports, 'storage_diagnostic': storage_diagnostic}",
    )
    assert release_install_probe.PROBE == expected


def test_runtime_import_extension_is_additive_to_original_package_and_dependency_checks():
    from gpu_platform.entrypoints import release_install_probe

    repo = Path(module.__file__).resolve().parent.parent
    original = ast.parse(
        subprocess.check_output(
            ["git", "show", "8c4a68f:scripts/verify_release_install.py"], cwd=repo
        ).decode()
    )
    current = ast.parse(Path(release_install_probe.__file__).read_text())
    before_validator = next(
        n for n in original.body if isinstance(n, ast.FunctionDef) and n.name == "_validate_probe"
    )
    validator = copy.deepcopy(
        next(
            n
            for n in current.body
            if isinstance(n, ast.FunctionDef) and n.name == "_validate_probe"
        )
    )
    assert [argument.arg for argument in validator.args.kwonlyargs] == ["source_schema_version"]
    assert [ast.unparse(value) for value in validator.args.kw_defaults] == ["None"]
    assert ast.unparse(validator.body.pop(0)) == (
        "modules = _runtime_modules(source_schema_version)"
    )
    validator.args.kwonlyargs = []
    validator.args.kw_defaults = []
    allowed_keys = validator.body[0].test.values[1].comparators[0]
    assert isinstance(allowed_keys, ast.BinOp) and isinstance(allowed_keys.op, ast.BitOr)
    assert ast.unparse(allowed_keys.right) == (
        "{'storage_diagnostic'} if source_schema_version is None else set()"
    )
    validator.body[0].test.values[1].comparators[0] = allowed_keys.left
    allowed_keys = allowed_keys.left
    assert isinstance(allowed_keys, ast.Set)
    assert [n.value for n in allowed_keys.elts].count("runtime_imports") == 1
    allowed_keys.elts = [n for n in allowed_keys.elts if n.value != "runtime_imports"]
    assert isinstance(validator.body[1], ast.Assign)
    assert ast.unparse(validator.body[1]) == "imports = probe['runtime_imports']"
    assert isinstance(validator.body[2], ast.If) and isinstance(validator.body[3], ast.For)
    assert ast.unparse(validator.body[2].test) == (
        "not isinstance(imports, dict) or set(imports) != set(modules)"
    )
    assert ast.unparse(validator.body[4]) == (
        "if source_schema_version is None:\n"
        "    from gpu_platform.entrypoints.release_storage_diagnostic_probe import validate\n"
        "    validate(probe['storage_diagnostic'])"
    )
    del validator.body[4]
    validator.body[1:4] = []
    assert ast.dump(validator) == ast.dump(before_validator)

    before_probe = next(
        n.value.value
        for n in original.body
        if isinstance(n, ast.Assign)
        and isinstance(n.targets[0], ast.Name)
        and n.targets[0].id == "PROBE"
    )
    probe = ast.parse(release_install_probe.PROBE)
    assert ast.unparse(probe.body.pop(0)) == "import hashlib"
    index = next(i for i, n in enumerate(probe.body) if ast.unparse(n) == "runtime_imports = {}")
    assert isinstance(probe.body[index + 1], ast.For)
    assert ast.unparse(probe.body[index + 2]) == (
        "from gpu_platform.entrypoints.release_storage_diagnostic_probe import inspect"
    )
    assert ast.unparse(probe.body[index + 3]) == "storage_diagnostic = inspect()"
    assert ast.unparse(probe.body[index + 4]) == "dependencies = {}"
    del probe.body[index : index + 4]
    reports = [
        n
        for n in ast.walk(probe)
        if isinstance(n, ast.Dict)
        and any(isinstance(k, ast.Constant) and k.value == "runtime_imports" for k in n.keys)
    ]
    assert len(reports) == 1
    report = reports[0]
    index = next(i for i, k in enumerate(report.keys) if k.value == "runtime_imports")
    assert ast.unparse(report.values[index]) == "runtime_imports"
    del report.keys[index], report.values[index]
    index = next(i for i, k in enumerate(report.keys) if k.value == "storage_diagnostic")
    assert ast.unparse(report.values[index]) == "storage_diagnostic"
    del report.keys[index], report.values[index]
    assert ast.dump(probe) == ast.dump(ast.parse(before_probe))


def test_packaged_probe_does_not_import_development_only_packaging():
    from gpu_platform.entrypoints import release_install_probe

    for node in ast.walk(ast.parse(Path(release_install_probe.__file__).read_text())):
        if isinstance(node, ast.Import):
            assert all(not alias.name.startswith("packaging") for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert not (node.module or "").startswith("packaging")


def test_actual_installer_payload_probe_runs_in_isolated_fresh_process(tmp_path):
    from gpu_platform.entrypoints.release_install_probe import RUNTIME_PROBE

    # Execute the exact nested command from the installer, not a corrected TEST copy.
    function = next(
        node
        for node in ast.parse(Path(module.__file__).read_text()).body
        if isinstance(node, ast.FunctionDef) and node.name == "install_python"
    )
    outer = next(
        node.value.value
        for node in ast.walk(function)
        if isinstance(node, ast.Assign)
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id == "code"
        and isinstance(node.value, ast.Constant)
    )
    command = next(
        node
        for node in ast.parse(outer).body
        if isinstance(node, ast.Assign)
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id == "code"
    )
    scope = {"RUNTIME_PROBE": RUNTIME_PROBE}
    exec(compile(ast.Module(body=[command], type_ignores=[]), "installer-command", "exec"), scope)
    package = tmp_path / "fixture_package"
    package.mkdir()
    (package / "__init__.py").write_bytes(b"# TEST payload, no native rights\n")
    probe = (
        "import sys,json,importlib,types;from pathlib import Path;"
        "expected={'fixture':'fixture_package'};"
        f"importlib.import_module=lambda name:types.SimpleNamespace(__file__={str(package / '__init__.py')!r});"
        "print('{}')"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-c", scope["code"], "{}", "", probe],
        cwd=tmp_path,
        capture_output=True,
        timeout=20,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == {
        "payload": {"fixture_package/__init__.py": sha((package / "__init__.py").read_bytes())}
    }


def test_actual_installer_private_temp_environment_for_existing_image_verifier(tmp_path):
    # Execute the exact environment and mkdir statements, not a TEST-only TMPDIR fix.
    function = next(
        node
        for node in ast.parse(Path(module.__file__).read_text()).body
        if isinstance(node, ast.FunctionDef) and node.name == "install_python"
    )
    environment = next(
        node
        for node in ast.walk(function)
        if isinstance(node, ast.Assign)
        and isinstance(node.targets[0], ast.Name)
        and node.targets[0].id == "env"
    )
    create = next(
        node
        for node in ast.walk(function)
        if isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Call)
        and ast.unparse(node.value.func) == "os.mkdir"
        and ast.unparse(node.value.args[0]) == "root / 'tmp'"
    )
    scope = {"root": tmp_path, "os": os}
    exec(
        compile(ast.Module(body=[environment, create], type_ignores=[]), "installer-temp", "exec"),
        scope,
    )
    assert stat.S_IMODE((tmp_path / "tmp").stat().st_mode) == 0o700
    code = (
        "import os,tempfile;from pathlib import Path;"
        "file=tempfile.TemporaryFile();"
        "assert os.readlink('/proc/self/fd/'+str(file.fileno())).startswith(os.environ['TMPDIR']+'/');"
        "file.write(b'TEST-only');file.close();"
        "assert not list(Path(os.environ['TMPDIR']).iterdir())"
    )
    result = subprocess.run(
        [sys.executable, "-I", "-c", code],
        env=scope["env"],
        cwd=tmp_path,
        capture_output=True,
        timeout=20,
        check=False,
    )
    assert result.returncode == 0, result.stderr


@pytest.fixture
def inputs(tmp_path):
    source = prepare_f.inputs.__wrapped__(tmp_path)
    result = prepare_f.build(source)
    capsule = source["kwargs"]["output_dir"] / "inputs.tar"
    return dict(capsule=capsule, pin=result["capsule_sha256"], destination=tmp_path / "installed")


def install(s):
    return module.install_files(s["capsule"], s["pin"], s["destination"])


def rewrite(s, mutate):
    entries = []
    with tarfile.open(s["capsule"]) as original:
        for member in original:
            entries.append([member, original.extractfile(member).read()])
    mutate(entries)
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode="w", format=tarfile.PAX_FORMAT) as archive:
        for member, body in entries:
            if member.isfile():
                member.size = len(body)
                archive.addfile(member, io.BytesIO(body))
            else:
                archive.addfile(member)
    s["capsule"].write_bytes(raw.getvalue())
    s["pin"] = sha(raw.getvalue())  # Independent explicit TEST approval, not runtime authority.


def test_exact_regular_layout_private_output_no_native_or_python_start(inputs):
    manifest = install(inputs)
    destination = inputs["destination"]
    assert stat.S_IMODE(destination.stat().st_mode) == 0o700
    for name, item in manifest["files"].items():
        path = destination / name
        assert sha(path.read_bytes()) == item["sha256"]
        assert stat.S_IMODE(path.stat().st_mode) == item["mode"]
    assert not (destination / "python").exists()
    assert manifest["metadata_is_not_execution_authority"]
    assert not manifest["pilot_installed"] and not manifest["daemon_started"]


@pytest.mark.parametrize("mask", [0o000, 0o022, 0o027, 0o077], ids=["000", "022", "027", "077"])
def test_install_modes_do_not_depend_on_caller_umask(inputs, mask):
    # umask is process-global: exercise each host policy only in its own child,
    # never change permissions of an existing installation or the pytest parent.
    code = """
import json,os,stat,sys
from pathlib import Path
from scripts import install_runtime_pilot_inputs as installer
os.umask(int(sys.argv[4]))
root=Path(sys.argv[3])
value=installer.install_files(sys.argv[1],sys.argv[2],root)
assert stat.S_IMODE(root.stat().st_mode)==0o700
assert stat.S_IMODE((root/'manifest.json').stat().st_mode)==0o600
for name,item in value['files'].items():
 assert stat.S_IMODE((root/name).stat().st_mode)==item['mode']
assert not value['pilot_installed'] and not value['daemon_started']
print(json.dumps(dict(exact_modes=True,host_installed=False)))
"""
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            "-c",
            code,
            str(inputs["capsule"]),
            inputs["pin"],
            str(inputs["destination"]),
            str(mask),
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == {"exact_modes": True, "host_installed": False}


def test_mode_application_failure_retains_private_partial_without_receipt(inputs, monkeypatch):
    def denied(*args):
        raise OSError("TEST fchmod denied")

    monkeypatch.setattr(module.os, "fchmod", denied)
    with pytest.raises(module.InstallationError):
        install(inputs)
    destination = inputs["destination"]
    assert stat.S_IMODE(destination.stat().st_mode) == 0o700
    assert sorted(p.name for p in destination.iterdir()) == ["manifest.json"]
    assert stat.S_IMODE((destination / "manifest.json").stat().st_mode) == 0o600
    assert not (destination / "python").exists()
    # A partial destination is retained, never adopted by an implicit retry.
    with pytest.raises(module.InstallationError):
        install(inputs)


@pytest.mark.parametrize(
    "bad",
    [
        "pin",
        "symlink",
        "ancestor",
        "FIFO",
        "directory",
        "writable",
        "hardlink",
        "relative-output",
        "shared-parent",
        "existing",
        "existing-symlink",
    ],
)
def test_unapproved_input_or_destination_never_adopted(inputs, bad, tmp_path):
    s = inputs
    if bad == "pin":
        s["pin"] = "f" * 64
    elif bad == "symlink":
        original = tmp_path / "retained-capsule"
        s["capsule"].rename(original)
        s["capsule"].symlink_to(original)
    elif bad == "ancestor":
        alias = tmp_path / "alias"
        alias.symlink_to(s["capsule"].parent, target_is_directory=True)
        s["capsule"] = alias / s["capsule"].name
    elif bad in {"FIFO", "directory"}:
        s["capsule"].unlink()
        os.mkfifo(s["capsule"]) if bad == "FIFO" else s["capsule"].mkdir()
    elif bad == "writable":
        s["capsule"].chmod(0o660)
    elif bad == "hardlink":
        os.link(s["capsule"], tmp_path / "retained-capsule")
    elif bad == "relative-output":
        s["destination"] = Path("relative-output")
    elif bad == "shared-parent":
        parent = tmp_path / "shared"
        parent.mkdir()
        parent.chmod(0o777)
        s["destination"] = parent / "installed"
    elif bad == "existing":
        s["destination"].mkdir()
        (s["destination"] / "retained").write_bytes(b"do not adopt")
    else:
        s["destination"].symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(module.InstallationError, match="^RuntimePilotInstallationRejected$"):
        install(s)
    if bad == "existing":
        assert (s["destination"] / "retained").read_bytes() == b"do not adopt"
    elif bad == "existing-symlink":
        assert s["destination"].is_symlink()
    else:
        assert not s["destination"].exists()


@pytest.mark.parametrize(
    "bad",
    [
        "duplicate-header",
        "traversal",
        "symlink",
        "pax",
        "owner",
        "extra",
        "mode",
        "manifest-duplicate",
        "manifest-hash",
        "manifest-architecture",
        "manifest-authority",
        "manifest-bool-size",
    ],
)
def test_changed_or_nonregular_capsule_is_rejected_before_output(inputs, bad):
    def mutate(entries):
        member, body = entries[1]
        if bad == "duplicate-header":
            entries.append([member, body])
        elif bad == "traversal":
            member.name = "../escape"
        elif bad == "symlink":
            member.type, member.linkname = tarfile.SYMTYPE, "/etc/passwd"
        elif bad == "pax":
            member.pax_headers = {"comment": "not approved"}
        elif bad == "owner":
            member.uid = 123
        elif bad == "extra":
            extra = tarfile.TarInfo("arbitrary-command")
            entries.append([extra, b"never execute"])
        elif bad == "mode":
            member.mode = 0o4755
        elif bad == "manifest-duplicate":
            entries[0][1] = b'{"architecture":"foreign",' + entries[0][1][1:]
        else:
            manifest = json.loads(entries[0][1])
            if bad == "manifest-hash":
                manifest["files"][member.name]["sha256"] = "f" * 64
            elif bad == "manifest-architecture":
                manifest["architecture"] = "foreign"
            elif bad == "manifest-authority":
                manifest["metadata_is_not_execution_authority"] = False
            else:
                manifest["files"][member.name]["bytes"] = True
            entries[0][1] = json.dumps(manifest).encode()

    rewrite(inputs, mutate)
    with pytest.raises(module.InstallationError):
        install(inputs)
    assert not inputs["destination"].exists()


def test_32_concurrent_installers_one_output_restart_never_overwrites(inputs):
    def attempt(_):
        try:
            return install(inputs)
        except module.InstallationError:
            return None

    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(attempt, range(32)))
    assert sum(value is not None for value in results) == 1
    body = (inputs["destination"] / "manifest.json").read_bytes()
    with pytest.raises(module.InstallationError):
        install(inputs)
    assert (inputs["destination"] / "manifest.json").read_bytes() == body


def test_fsync_failure_retains_partial_and_restart_is_not_adoption(inputs, monkeypatch):
    original = module.os.fsync
    monkeypatch.setattr(
        module.os, "fsync", lambda _: (_ for _ in ()).throw(OSError("TEST fsync failure"))
    )
    with pytest.raises(module.InstallationError):
        install(inputs)
    body = (inputs["destination"] / "manifest.json").read_bytes()
    monkeypatch.setattr(module.os, "fsync", original)
    with pytest.raises(module.InstallationError):
        install(inputs)
    assert (inputs["destination"] / "manifest.json").read_bytes() == body


def test_partial_copy_failure_retained_not_success_or_restart_adoption(inputs, monkeypatch):
    original = module.write

    def fail(fd, name, raw, mode):
        original(fd, name, raw, mode)
        if name == "containerd":
            raise OSError("TEST copy failure after immutable byte write")

    monkeypatch.setattr(module, "write", fail)
    with pytest.raises(module.InstallationError):
        install(inputs)
    assert (inputs["destination"] / "bin/containerd").is_file()
    monkeypatch.setattr(module, "write", original)
    with pytest.raises(module.InstallationError):
        install(inputs)


def test_standard_library_bootstrap_cli_from_unrelated_directory(tmp_path):
    result = subprocess.run(
        [sys.executable, "-I", "-S", str(Path(module.__file__).resolve()), "--help"],
        cwd=tmp_path,
        capture_output=True,
        timeout=20,
        check=False,
    )
    assert result.returncode == 0 and b"--python-sha256" in result.stdout
    assert not list(tmp_path.iterdir())


def test_unprivileged_CLI_never_installs_or_executes(inputs, monkeypatch):
    monkeypatch.setattr(module.os, "geteuid", lambda: 10001)
    with pytest.raises(SystemExit) as result:
        module.main(
            [
                "--capsule",
                str(inputs["capsule"]),
                "--capsule-sha256",
                inputs["pin"],
                "--python",
                "/unapproved-python",
                "--python-sha256",
                "f" * 64,
            ]
        )
    assert result.value.code == 1 and not inputs["destination"].exists()


@pytest.fixture
def fresh_inputs(tmp_path):
    source = prepare_f.fresh(prepare_f.inputs.__wrapped__(tmp_path))
    result = prepare_f.build(source)
    return dict(
        capsule=source["kwargs"]["output_dir"] / "inputs.tar",
        pin=result["capsule_sha256"],
        destination=tmp_path / "fresh-installed",
    )


def test_fresh_32_contenders_one_output_and_response_loss_no_adoption(fresh_inputs):
    with ThreadPoolExecutor(8) as pool:

        def attempt(_):
            try:
                return install(fresh_inputs)
            except module.InstallationError:
                return None

        values = list(pool.map(attempt, range(32)))
    assert sum(v is not None for v in values) == 1
    pin = (fresh_inputs["destination"] / "manifest.json").read_bytes()
    assert module.installation_prefix(json.loads(pin)) == module.FRESH_PREFIX
    with pytest.raises(module.InstallationError):
        install(fresh_inputs)
    assert (fresh_inputs["destination"] / "manifest.json").read_bytes() == pin


@pytest.mark.parametrize(
    "bad",
    [
        "unknown-profile",
        "foreign-prefix",
        "missing-prefix",
        "legacy-confusion",
        "config",
        "ttrpc",
        "debug",
    ],
)
def test_fresh_self_hashed_capsule_cannot_redirect_existing_runtime(fresh_inputs, bad):
    def mutate(entries):
        manifest = json.loads(entries[0][1])
        if bad == "unknown-profile":
            manifest["contract"] += "/arbitrary"
        elif bad == "foreign-prefix":
            manifest["installation_prefix"] = str(module.PREFIX)
        elif bad == "missing-prefix":
            del manifest["installation_prefix"]
        elif bad == "legacy-confusion":
            manifest["contract"] = module.PROFILE
        else:
            entry = next(e for e in entries if e[0].name == "runtime.toml")
            if bad == "config":
                entry[1] = entry[1].replace(
                    str(module.FRESH_PREFIX).encode(), str(module.PREFIX).encode()
                )
            elif bad == "ttrpc":
                entry[1] = entry[1].replace(
                    (str(module.FRESH_PREFIX) + "/state/containerd.ttrpc").encode(),
                    b"/run/containerd/containerd.ttrpc",
                )
            else:
                entry[1] += b'\n[debug]\naddress = "/run/containerd/debug.sock"\n'
            manifest["files"]["runtime.toml"].update(sha256=sha(entry[1]), bytes=len(entry[1]))
        entries[0][1] = json.dumps(manifest).encode()

    rewrite(fresh_inputs, mutate)
    with pytest.raises(module.InstallationError):
        install(fresh_inputs)
    assert not fresh_inputs["destination"].exists()


def test_fresh_partial_fsync_failure_never_reentered(fresh_inputs, monkeypatch):
    test_fsync_failure_retains_partial_and_restart_is_not_adoption(fresh_inputs, monkeypatch)


def test_fresh_python_cannot_use_legacy_installation(fresh_inputs, monkeypatch):
    manifest = install(fresh_inputs)
    calls = []
    monkeypatch.setattr(module.subprocess, "run", lambda *a, **kw: calls.append(a))
    with pytest.raises(module.InstallationError):
        module.install_python(module.PREFIX, manifest, python="/unapproved", python_sha256="f" * 64)
    assert not calls


def test_fresh_CLI_uses_validated_capsule_destination_not_caller_path(monkeypatch):
    manifest = {"contract": module.FRESH_PROFILE, "installation_prefix": str(module.FRESH_PREFIX)}
    calls = []
    monkeypatch.setattr(module.os, "geteuid", lambda: 0)
    monkeypatch.setattr(module, "verify_python_input", lambda *a: None)
    monkeypatch.setattr(module, "install_files", lambda *a: calls.append(a) or manifest)
    monkeypatch.setattr(module, "install_python", lambda *a, **kw: calls.append(a) or {})
    module.main(
        [
            "--capsule",
            "/TEST/capsule",
            "--capsule-sha256",
            "f" * 64,
            "--python",
            "/TEST/python",
            "--python-sha256",
            "e" * 64,
        ]
    )
    assert calls == [("/TEST/capsule", "f" * 64), (module.FRESH_PREFIX, manifest)]


def test_default_host_install_is_root_only_before_reading_inputs(monkeypatch):
    monkeypatch.setattr(module.os, "geteuid", lambda: 10001)
    with pytest.raises(module.InstallationError):
        module.install_files("/unapproved", "f" * 64)


@pytest.mark.parametrize(
    "bad", ["symlink", "FIFO", "writable", "hardlink", "hash", "bool-pin", "missing"]
)
def test_python_input_preflight_never_executes_or_consumes_output(tmp_path, monkeypatch, bad):
    p = tmp_path / "python"
    raw = b"TEST interpreter bytes, never executable authority"
    p.write_bytes(raw)
    p.chmod(0o600)
    pin = sha(raw)
    if bad == "symlink":
        p.rename(tmp_path / "retained-python")
        p.symlink_to(tmp_path / "retained-python")
    elif bad == "FIFO":
        p.unlink()
        os.mkfifo(p)
    elif bad == "writable":
        p.chmod(0o660)
    elif bad == "hardlink":
        os.link(p, tmp_path / "retained-python")
    elif bad == "hash":
        pin = "f" * 64
    elif bad == "missing":
        p.unlink()
    else:
        pin = True
    calls = []
    monkeypatch.setattr(module.subprocess, "run", lambda *a, **kw: calls.append(a))
    with pytest.raises(module.InstallationError):
        module.verify_python_input(p, pin)
    assert not calls and not (tmp_path / "installed").exists()


def test_python_input_preflight_validates_bytes_without_execution(tmp_path, monkeypatch):
    p = tmp_path / "python"
    raw = b"TEST opaque interpreter bytes"
    p.write_bytes(raw)
    p.chmod(0o600)
    calls = []
    monkeypatch.setattr(module.subprocess, "run", lambda *a, **kw: calls.append(a))
    module.verify_python_input(p, sha(raw))
    assert not calls


def test_cli_interpreter_failure_precedes_capsule_and_prefix_consumption(monkeypatch):
    calls = []
    monkeypatch.setattr(module.os, "geteuid", lambda: 0)

    def fail(*a):
        calls.append("python-rejected")
        raise module.InstallationError()

    monkeypatch.setattr(module, "verify_python_input", fail)
    monkeypatch.setattr(module, "install_files", lambda *a: calls.append("staging"))
    monkeypatch.setattr(module, "install_python", lambda *a, **kw: calls.append("environment"))
    with pytest.raises(SystemExit) as result:
        module.main(
            [
                "--capsule",
                "/unapproved",
                "--capsule-sha256",
                "f" * 64,
                "--python",
                "/symlink",
                "--python-sha256",
                "e" * 64,
            ]
        )
    assert result.value.code == 1 and calls == ["python-rejected"]


@pytest.mark.parametrize(
    "machine,architecture", [("unknown", "amd64"), ("aarch64", "amd64"), ("x86_64", "arm64")]
)
def test_host_architecture_mismatch_rejected_without_io(monkeypatch, machine, architecture):
    monkeypatch.setattr(module.platform, "machine", lambda: machine)
    with pytest.raises(module.InstallationError):
        module.host_compatible(architecture)


def test_ready_capsule_preserves_failed_v2_and_uses_distinct_fixed_output(tmp_path):
    source = prepare_f.fresh(prepare_f.inputs.__wrapped__(tmp_path))
    source["config"].write_text(
        source["config"]
        .read_text()
        .replace(prepare_f.module.FRESH_PREFIX, prepare_f.module.READY_PREFIX)
    )
    source["kwargs"]["profile"] = prepare_f.module.READY_PROFILE
    result = prepare_f.build(source)
    s = dict(
        capsule=source["kwargs"]["output_dir"] / "inputs.tar",
        pin=result["capsule_sha256"],
        destination=tmp_path / "ready",
    )
    old = tmp_path / "failed-v2"
    old.mkdir()
    (old / "Unknown").write_bytes(b"original failed output retained")
    manifest = install(s)
    assert module.installation_prefix(manifest) == module.READY_PREFIX
    assert (old / "Unknown").read_bytes() == b"original failed output retained"
    with pytest.raises(module.InstallationError):
        install(s)
    manifest["installation_prefix"] = str(module.FRESH_PREFIX)
    with pytest.raises(module.InstallationError):
        module.installation_prefix(manifest)


def test_ready_partial_fsync_failure_never_reentered(tmp_path, monkeypatch):
    source = prepare_f.fresh(prepare_f.inputs.__wrapped__(tmp_path))
    source["config"].write_text(
        source["config"]
        .read_text()
        .replace(prepare_f.module.FRESH_PREFIX, prepare_f.module.READY_PREFIX)
    )
    source["kwargs"]["profile"] = prepare_f.module.READY_PROFILE
    result = prepare_f.build(source)
    s = dict(
        capsule=source["kwargs"]["output_dir"] / "inputs.tar",
        pin=result["capsule_sha256"],
        destination=tmp_path / "ready",
    )
    test_fsync_failure_retains_partial_and_restart_is_not_adoption(s, monkeypatch)
