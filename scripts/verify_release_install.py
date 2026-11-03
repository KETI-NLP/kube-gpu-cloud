"""Install the seven release wheels into a fresh venv and smoke every CLI.

The optional dependency site is a local development bridge only.  Product
modules must still resolve from the fresh environment; the result explicitly
does not claim an independently installable third-party wheelhouse or a pilot
host acceptance.
"""

import argparse
import hashlib
import json
import os
import platform
import re
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from gpu_platform.entrypoints.deployment import wheel_manifest
from gpu_platform.entrypoints.deployment_config import RELEASE_PACKAGES as RELEASE_PACKAGES
from gpu_platform.entrypoints.release_install_probe import (
    ENTRY_POINTS as ENTRY_POINTS,
)
from gpu_platform.entrypoints.release_install_probe import (
    MODULES,
    PROBE,
    RECOVERY_HELP_COMMANDS,
    RUNTIME_PROBE,
    SCHEMA062_PROBE,
    _runtime_modules,
)
from gpu_platform.entrypoints.release_install_probe import (
    RUNTIME_MODULES as RUNTIME_MODULES,
)
from gpu_platform.entrypoints.release_install_probe import (
    _validate_probe as _validate_probe,
)

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.install_runtime_pilot_inputs import source_payload  # noqa: E402

CONTRACT = "gpu-platform-release-install-smoke/v2"
MAX_OUTPUT = 1024 * 1024
MAX_REQUIREMENTS = 4 * 1024 * 1024
MAX_WHEEL = 256 * 1024 * 1024
DEPENDENCY_EXPORT_ARGS = (
    "export",
    "--all-packages",
    "--no-dev",
    "--no-emit-workspace",
    "--frozen",
    "--format",
    "requirements.txt",
    "--no-header",
    "--no-annotate",
)
RUNTIME_IMAGE_ID = re.compile(r"sha256:[a-f0-9]{64}\Z")
RUNTIME_PYTHON = "3.12.14"
RUNTIME_INSTALLERS = {"pip": "25.0.1"}


def _verify_recovery_help(environment, command_env):
    for executable, *arguments in RECOVERY_HELP_COMMANDS:
        path = environment / "bin" / executable
        # uv's interpreter is a symlink, not a generated console script. Use the
        # same interpreter already used by the isolated import/dependency probe.
        if executable != "python":
            _regular_executable(path)
        _run([path, *arguments], env=command_env)


def _runtime_payload(wheel_dir, project_root):
    """Bind all package data, including SQL/protobuf, to wheels and current source."""
    payload = {}
    for path in sorted(Path(wheel_dir).glob("*.whl")):
        with zipfile.ZipFile(path) as archive:
            for item in archive.infolist():
                if item.is_dir() or ".dist-info/" in item.filename:
                    continue
                name = item.filename
                if (
                    name in payload
                    or name.split("/", 1)[0] not in MODULES.values()
                    or ".." in Path(name).parts
                    or item.file_size > MAX_WHEEL
                ):
                    raise ValueError("release runtime wheel payload is invalid")
                payload[name] = hashlib.sha256(archive.read(item)).hexdigest()
    source = source_payload(project_root)
    if not payload or payload != source:
        raise ValueError("release runtime wheels differ from current source")
    return payload


def _validate_runtime_wheel_imports(probe, wheel_dir, *, source_schema_version=None):
    """Actual imported bytes must match the SAME bounded product wheel set."""
    expected = {name.replace(".", "/") + ".py" for name in _runtime_modules(source_schema_version)}
    hashes = {}
    for path in sorted(Path(wheel_dir).glob("*.whl")):
        with zipfile.ZipFile(path) as archive:
            for item in archive.infolist():
                if item.filename not in expected:
                    continue
                if (
                    item.filename in hashes
                    or item.is_dir()
                    or item.file_size > MAX_OUTPUT
                    or stat.S_IFMT(item.external_attr >> 16) not in {0, stat.S_IFREG}
                ):
                    raise ValueError("invalid release runtime module wheel payload")
                hashes[item.filename] = hashlib.sha256(archive.read(item)).hexdigest()
    imported = {r["module_file"]: r["sha256"] for r in probe["runtime_imports"].values()}
    if set(hashes) != expected or imported != hashes:
        raise ValueError("release runtime module bytes differ from wheels")


def _runtime_dependencies(requirements):
    # Metadata parsing is a verifier-tool dependency, not a prerequisite for
    # isolated --help or the shared stdlib-only runtime probe contract.
    from packaging.requirements import Requirement
    from packaging.utils import canonicalize_name

    pins: dict[str, dict[str, str]] = {}
    for line in requirements.decode().splitlines():
        if not line.strip() or line[0].isspace() or line.startswith("#"):
            continue
        requirement = Requirement(line.split(" --hash=", 1)[0].rstrip("\\").strip())
        versions = list(requirement.specifier)
        if len(versions) != 1 or versions[0].operator != "==":
            raise ValueError("release runtime dependency pin is invalid")
        if requirement.marker and not requirement.marker.evaluate(
            {
                "python_full_version": RUNTIME_PYTHON,
                "python_version": "3.12",
                "sys_platform": "linux",
                "platform_machine": "x86_64",
                "platform_python_implementation": "CPython",
                "implementation_name": "cpython",
            }
        ):
            continue
        name = canonicalize_name(requirement.name)
        if name in pins or name in MODULES or name in RUNTIME_INSTALLERS:
            raise ValueError("release runtime dependency pin is invalid")
        pins[name] = {"version": versions[0].version}
    if not pins:
        raise ValueError("release runtime dependency pin is invalid")
    pins.update({name: {"version": version} for name, version in RUNTIME_INSTALLERS.items()})
    return {"packages": pins}


def _image_run(command, runner):
    try:
        result = runner(command, capture_output=True, text=True, timeout=120, check=False)
    except (OSError, subprocess.TimeoutExpired):
        raise ValueError("release runtime subprocess failed") from None
    if result.returncode or len(result.stdout) > MAX_OUTPUT or len(result.stderr) > MAX_OUTPUT:
        raise ValueError("release runtime subprocess failed")
    return result.stdout


def verify_release_runtime_image(wheel_dir, image_id, uv, project_root, *, runner=subprocess.run):
    """Local immutable-image packaging check, not import/rollout or P1/P2 acceptance."""
    if not isinstance(image_id, str) or not RUNTIME_IMAGE_ID.fullmatch(image_id):
        raise ValueError("exact release runtime image ID required")
    manifest = wheel_manifest(Path(wheel_dir))
    payload = _runtime_payload(wheel_dir, project_root)
    lock = (Path(project_root) / "uv.lock").read_bytes()
    requirements = _run([uv, *DEPENDENCY_EXPORT_ARGS, "--offline", "--directory", project_root])
    dependencies = _runtime_dependencies(requirements)
    try:
        inspected = json.loads(_image_run(["docker", "image", "inspect", image_id], runner))
    except json.JSONDecodeError:
        raise ValueError("release runtime image inspect is invalid") from None
    if (
        not isinstance(inspected, list)
        or len(inspected) != 1
        or not isinstance(inspected[0], dict)
        or inspected[0].get("Id") != image_id
        or inspected[0].get("Architecture") != "amd64"
        or inspected[0].get("Os") != "linux"
        or not isinstance(inspected[0].get("Config"), dict)
        or inspected[0]["Config"].get("User") != "10001:10001"
    ):
        raise ValueError("release runtime image inspect is invalid")
    command = [
        "docker",
        "run",
        "--rm",
        "--pull=never",
        "--network",
        "none",
        "--read-only",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--user",
        "10001:10001",
        "--entrypoint",
        "/usr/local/bin/python3.12",
        image_id,
    ]
    code = "import sys,json;" + RUNTIME_PROBE
    try:
        result = json.loads(
            _image_run([*command, "-c", code, json.dumps(MODULES), "", PROBE], runner)
        )
    except json.JSONDecodeError:
        raise ValueError("release runtime probe is invalid") from None
    if (
        not isinstance(result, dict)
        or set(result)
        != {"probe", "payload", "release", "python_version", "architecture", "uid", "gid"}
        or result["release"]
        != {**manifest, "python_version": RUNTIME_PYTHON, "architecture": "x86_64"}
        or result["python_version"] != RUNTIME_PYTHON
        or result["architecture"] != "x86_64"
        or result["uid"] != 10001
        or result["gid"] != 10001
        or result["payload"] != payload
    ):
        raise ValueError("release runtime probe is invalid")
    entries = _validate_probe(result["probe"], manifest, dependencies)
    _validate_runtime_wheel_imports(result["probe"], wheel_dir)
    _image_run([*command, "-m", "pip", "check"], runner)
    for entry in entries:
        _image_run(
            [
                *command,
                "-c",
                "import os,sys;os.execv(sys.argv[1],sys.argv[1:])",
                "/usr/local/bin/" + entry,
                "--help",
            ],
            runner,
        )
    for executable, *arguments in RECOVERY_HELP_COMMANDS:
        target = "python3.12" if executable == "python" else executable
        _image_run(
            [
                *command,
                "-c",
                "import os,sys;os.execv(sys.argv[1],sys.argv[1:])",
                "/usr/local/bin/" + target,
                *arguments,
            ],
            runner,
        )
    if (
        wheel_manifest(Path(wheel_dir)) != manifest
        or _runtime_payload(wheel_dir, project_root) != payload
        or (Path(project_root) / "uv.lock").read_bytes() != lock
    ):
        raise ValueError("release runtime inputs changed during verification")
    return {
        "contract": "gpu-platform-release-runtime-image-smoke/v1",
        "image_config_id": image_id,
        "python_version": RUNTIME_PYTHON,
        "architecture": "amd64",
        "product_wheels": len(MODULES),
        "source_wheel_installed_payload_files": len(payload),
        "payload_sha256": hashlib.sha256(_canonical(payload)).hexdigest(),
        "product_wheel_manifest_sha256": hashlib.sha256(
            _canonical(manifest["packages"])
        ).hexdigest(),
        "uv_lock_sha256": hashlib.sha256(lock).hexdigest(),
        "dependency_requirements_sha256": hashlib.sha256(requirements).hexdigest(),
        "runtime_dependencies": len(dependencies["packages"]) - len(RUNTIME_INSTALLERS),
        "base_installers": RUNTIME_INSTALLERS.copy(),
        "console_entry_points_executed": len(entries),
        "recovery_help_commands_executed": len(RECOVERY_HELP_COMMANDS),
        "release_runtime_modules_imported": len(result["probe"]["runtime_imports"]),
        "storage_diagnostic": result["probe"]["storage_diagnostic"],
        "network": "none",
        "host_mounts": 0,
        "read_only_rootfs": True,
        "pip_check_passed": True,
        "live_cluster_contacted": False,
        "managed_database_contacted": False,
        "pilot_host_accepted": False,
        "release_candidate_accepted": False,
    }


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def _run(command, *, env=None):
    try:
        result = subprocess.run(
            [str(item) for item in command],
            stdin=subprocess.DEVNULL,
            capture_output=True,
            env=env,
            check=False,
            timeout=120,
            umask=0o022,
        )
    except (OSError, subprocess.TimeoutExpired):
        raise ValueError("release install subprocess failed") from None
    if len(result.stdout) > MAX_OUTPUT or len(result.stderr) > MAX_OUTPUT:
        raise ValueError("release install subprocess output exceeded limit")
    if result.returncode != 0:
        raise ValueError("release install subprocess failed")
    return result.stdout


def _regular_executable(path):
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise ValueError("release console entry point is unavailable") from None
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.geteuid()
            or info.st_mode & 0o022
            or not info.st_mode & 0o111
            or info.st_nlink != 1
            or info.st_size > MAX_OUTPUT
        ):
            raise ValueError("owner non-writable release console entry point required")
    finally:
        os.close(descriptor)


def _bounded_regular(path, maximum, *, allow_group_write=False):
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        raise ValueError("release dependency input is unavailable") from None
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.geteuid()
            or info.st_mode & (0o002 if allow_group_write else 0o022)
            or info.st_nlink != 1
            or info.st_size > maximum
        ):
            raise ValueError("owner non-writable release dependency input required")
        value = os.read(descriptor, maximum + 1)
        if len(value) > maximum:
            raise ValueError("release dependency input exceeded limit")
        return value
    finally:
        os.close(descriptor)


def _dependency_wheel_manifest(directory, requirements):
    from packaging.utils import canonicalize_name, parse_wheel_filename

    directory = Path(directory)
    try:
        entries = list(directory.iterdir())
    except OSError:
        raise ValueError("release dependency wheelhouse is unavailable") from None
    if not entries or any(path.suffix != ".whl" for path in entries):
        raise ValueError("wheel-only release dependency directory required")
    allowed_hashes = {
        value.removeprefix("--hash=sha256:")
        for value in requirements.decode().replace("\\\n", " ").split()
        if value.startswith("--hash=sha256:")
    }
    if not allowed_hashes:
        raise ValueError("hash-pinned release dependency requirements required")
    packages = {}
    for path in sorted(entries):
        raw = _bounded_regular(path, MAX_WHEEL)
        digest = hashlib.sha256(raw).hexdigest()
        if digest not in allowed_hashes:
            raise ValueError("release dependency wheel hash is not pinned")
        try:
            name, version, _build, _tags = parse_wheel_filename(path.name)
        except ValueError:
            raise ValueError("invalid release dependency wheel filename") from None
        name = canonicalize_name(name)
        if name in packages:
            raise ValueError("exactly one release dependency wheel per package required")
        packages[name] = {
            "version": str(version),
            "filename": path.name,
            "sha256": digest,
        }
    return {
        "contract": "gpu-platform-dependency-wheel-set/v1",
        "packages": dict(sorted(packages.items())),
    }


def _stage_wheels(paths, output, expected_hashes):
    output.mkdir(mode=0o700)
    expected_hashes = set(expected_hashes)
    seen = set()
    staged = []
    for path in sorted(paths):
        raw = _bounded_regular(path, MAX_WHEEL)
        digest = hashlib.sha256(raw).hexdigest()
        if digest not in expected_hashes or digest in seen:
            raise ValueError("release wheel staging input changed")
        target = output / path.name
        _write_new(target, raw)
        staged.append(target)
        seen.add(digest)
    if seen != expected_hashes:
        raise ValueError("release wheel staging set changed")
    return staged


def _write_new(path, value):
    path = Path(path)
    if not path.is_absolute():
        raise ValueError("absolute release install output required")
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(descriptor, "wb", closefd=False) as stream:
            stream.write(value)
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        os.close(descriptor)


def _install_previous_release(
    directory, root, uv, python, requirements, dependencies, dependency_manifest, env
):
    """Stage supplied old wheels by hash; never substitute current source as old code."""
    manifest = wheel_manifest(directory)
    if manifest["python_version"] != platform.python_version():
        raise ValueError("previous release Python version changed")
    staged = root / "previous-wheels"
    wheels = _stage_wheels(sorted(directory.glob("*.whl")), staged, manifest["packages"].values())
    environment = root / "previous-venv"
    _run([uv, "venv", "--python", python, environment], env=env)
    installed_python = environment / "bin/python"
    _run(
        [
            uv,
            "pip",
            "install",
            "--offline",
            "--no-index",
            "--find-links",
            dependencies,
            "--require-hashes",
            "--no-deps",
            "--python",
            installed_python,
            "--requirements",
            requirements,
        ],
        env=env,
    )
    _run(
        [uv, "pip", "install", "--offline", "--no-deps", "--python", installed_python, *wheels],
        env=env,
    )
    raw = _run(
        [installed_python, "-c", SCHEMA062_PROBE, json.dumps(MODULES, sort_keys=True), ""], env=env
    )
    try:
        probe = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("invalid previous release install probe output") from None
    entries = _validate_probe(probe, manifest, dependency_manifest, source_schema_version=62)
    _validate_runtime_wheel_imports(probe, staged, source_schema_version=62)
    _run([uv, "pip", "check", "--python", installed_python], env=env)
    for entry in entries:
        executable = environment / "bin" / entry
        _regular_executable(executable)
        _run([executable, "--help"], env=env)
    if wheel_manifest(directory) != manifest:
        raise ValueError("previous release wheels changed during install")
    return environment, manifest


def verify_release_install(
    wheel_dir,
    uv,
    python,
    dependency_site=None,
    project_root=None,
    dependency_requirements=None,
    dependency_wheelhouse=None,
    run_user_journey=False,
    run_execution_journey=False,
    run_pilot_database_journey=False,
    run_pilot_process_journey=False,
    run_pilot_host_journey=False,
    run_pilot_recovery_journey=False,
    run_populated_recovery_journey=False,
    run_disposition_recovery_journey=False,
    upgrade_from_wheel_dir=None,
):
    wheel_dir = Path(wheel_dir).resolve()
    uv = Path(uv).resolve()
    python = Path(python).resolve()
    dependency_site = Path(dependency_site).resolve() if dependency_site else None
    dependency_values = (project_root, dependency_requirements, dependency_wheelhouse)
    complete_wheelhouse = all(value is not None for value in dependency_values)
    if any(value is not None for value in dependency_values) and not complete_wheelhouse:
        raise ValueError("complete release dependency wheelhouse inputs required")
    if dependency_site is not None and complete_wheelhouse:
        raise ValueError("release dependency bridge and wheelhouse are mutually exclusive")
    journey_depths = (
        run_user_journey,
        run_execution_journey,
        run_pilot_database_journey,
        run_pilot_process_journey,
        run_pilot_host_journey,
        run_pilot_recovery_journey,
        run_populated_recovery_journey,
        run_disposition_recovery_journey,
        upgrade_from_wheel_dir is not None,
    )
    if any(journey_depths) and not complete_wheelhouse:
        raise ValueError("release journey requires the complete dependency wheelhouse")
    if sum(journey_depths) > 1:
        raise ValueError("choose one release journey depth")
    project_root = Path(project_root).resolve() if project_root else None
    dependency_requirements = (
        Path(dependency_requirements).resolve() if dependency_requirements else None
    )
    dependency_wheelhouse = Path(dependency_wheelhouse).resolve() if dependency_wheelhouse else None
    manifest = wheel_manifest(wheel_dir)
    if manifest["python_version"] != platform.python_version():
        raise ValueError("release wheel Python version changed")
    if dependency_site is not None and not dependency_site.is_dir():
        raise ValueError("release dependency site is unavailable")
    source_wheels = sorted(wheel_dir.glob("*.whl"))
    previous_directory = (
        Path(upgrade_from_wheel_dir).resolve() if upgrade_from_wheel_dir is not None else None
    )
    if previous_directory == wheel_dir:
        raise ValueError("separate previous and current wheel directories required")
    previous_manifest = None
    journey = None
    with tempfile.TemporaryDirectory(prefix="gpu-platform-release-install-", dir="/tmp") as raw:
        root = Path(raw)
        environment = root / "venv"
        cache = root / "uv-cache"
        command_env = {
            key: value
            for key, value in os.environ.items()
            if key not in {"PYTHONHOME", "PYTHONPATH", "VIRTUAL_ENV"}
        }
        command_env.update({"UV_CACHE_DIR": str(cache), "UV_LINK_MODE": "copy"})
        dependency_manifest = None
        requirements = None
        lock_sha256 = None
        lock_bytes = None
        if complete_wheelhouse:
            requirements = _bounded_regular(dependency_requirements, MAX_REQUIREMENTS)
            current_export = _run(
                [uv, *DEPENDENCY_EXPORT_ARGS, "--directory", project_root], env=command_env
            )
            if requirements != current_export:
                raise ValueError("release dependency requirements differ from current lock export")
            lock_bytes = _bounded_regular(
                project_root / "uv.lock", MAX_REQUIREMENTS, allow_group_write=True
            )
            lock_sha256 = hashlib.sha256(lock_bytes).hexdigest()
            dependency_manifest = _dependency_wheel_manifest(dependency_wheelhouse, requirements)
        wheels = _stage_wheels(
            source_wheels,
            root / "product-wheels",
            manifest["packages"].values(),
        )
        staged_requirements = None
        staged_dependency_wheelhouse = None
        if complete_wheelhouse:
            assert requirements is not None and dependency_manifest is not None
            staged_requirements = root / "requirements.txt"
            _write_new(staged_requirements, requirements)
            staged_dependency_wheelhouse = root / "dependency-wheels"
            _stage_wheels(
                sorted(dependency_wheelhouse.glob("*.whl")),
                staged_dependency_wheelhouse,
                (item["sha256"] for item in dependency_manifest["packages"].values()),
            )
        _run([uv, "venv", "--python", python, environment], env=command_env)
        installed_python = environment / "bin/python"
        if complete_wheelhouse:
            _run(
                [
                    uv,
                    "pip",
                    "install",
                    "--offline",
                    "--no-index",
                    "--find-links",
                    staged_dependency_wheelhouse,
                    "--require-hashes",
                    "--no-deps",
                    "--python",
                    installed_python,
                    "--requirements",
                    staged_requirements,
                ],
                env=command_env,
            )
        _run(
            [uv, "pip", "install", "--offline", "--no-deps", "--python", installed_python, *wheels],
            env=command_env,
        )
        raw_probe = _run(
            [
                installed_python,
                "-c",
                PROBE,
                json.dumps(MODULES, sort_keys=True),
                str(dependency_site) if dependency_site is not None else "",
            ],
            env=command_env,
        )
        try:
            probe = json.loads(raw_probe)
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ValueError("invalid release install probe output") from None
        entries = _validate_probe(probe, manifest, dependency_manifest)
        _validate_runtime_wheel_imports(probe, root / "product-wheels")
        if complete_wheelhouse:
            _run([uv, "pip", "check", "--python", installed_python], env=command_env)
        bootstrap = root / "bootstrap"
        bootstrap.mkdir(mode=0o700)
        if dependency_site is not None:
            (bootstrap / "sitecustomize.py").write_text(
                "import sys\nsys.path.append(" + repr(str(dependency_site)) + ")\n"
            )
        smoke_env = {**command_env, "PYTHONPATH": str(bootstrap)}
        for entry in entries:
            executable = environment / "bin" / entry
            _regular_executable(executable)
            _run([executable, "--help"], env=smoke_env)
        _verify_recovery_help(environment, smoke_env)
        previous_environment = None
        if previous_directory is not None:
            previous_environment, previous_manifest = _install_previous_release(
                previous_directory,
                root,
                uv,
                python,
                staged_requirements,
                staged_dependency_wheelhouse,
                dependency_manifest,
                command_env,
            )
        if (
            run_user_journey
            or run_execution_journey
            or run_populated_recovery_journey
            or run_disposition_recovery_journey
        ):
            if __package__:
                from scripts.release_user_journey import verify_release_user_journey
            else:
                from release_user_journey import (
                    verify_release_user_journey as standalone_user_journey,
                )

                verify_release_user_journey = standalone_user_journey

            journey = verify_release_user_journey(
                environment,
                root / "user-journey",
                base_env=command_env,
                include_execution=(
                    run_execution_journey
                    or run_populated_recovery_journey
                    or run_disposition_recovery_journey
                ),
                include_recovery=(
                    run_populated_recovery_journey or run_disposition_recovery_journey
                ),
                include_disposition=run_disposition_recovery_journey,
            )
        elif (
            run_pilot_database_journey
            or run_pilot_process_journey
            or run_pilot_host_journey
            or run_pilot_recovery_journey
            or previous_environment is not None
        ):
            if __package__:
                from scripts.release_pilot_database_journey import (
                    verify_release_pilot_database_journey,
                )
            else:
                from release_pilot_database_journey import (
                    verify_release_pilot_database_journey as standalone_pilot_journey,
                )

                verify_release_pilot_database_journey = standalone_pilot_journey

            journey = verify_release_pilot_database_journey(
                environment,
                root / "pilot-database-journey",
                manifest,
                base_env=command_env,
                include_process=(
                    run_pilot_process_journey
                    or run_pilot_host_journey
                    or run_pilot_recovery_journey
                ),
                include_host=run_pilot_host_journey or run_pilot_recovery_journey,
                include_recovery=run_pilot_recovery_journey,
                previous_environment=previous_environment,
                previous_manifest=previous_manifest,
            )
        if (
            previous_directory is not None
            and wheel_manifest(previous_directory) != previous_manifest
        ):
            raise ValueError("previous release wheels changed during upgrade verification")
        if (
            complete_wheelhouse
            and _bounded_regular(project_root / "uv.lock", MAX_REQUIREMENTS, allow_group_write=True)
            != lock_bytes
        ):
            raise ValueError("release lock changed during install verification")
    result = {
        "contract": CONTRACT,
        "wheel_manifest_sha256": hashlib.sha256(_canonical(manifest)).hexdigest(),
        "python_version": manifest["python_version"],
        "architecture": manifest["architecture"],
        "product_wheels_installed": len(manifest["packages"]),
        "product_modules_imported_from_fresh_environment": len(probe["packages"]),
        "release_runtime_modules_imported": len(probe["runtime_imports"]),
        "storage_diagnostic": probe["storage_diagnostic"],
        "console_entry_points_executed": len(entries),
        "recovery_help_commands_executed": len(RECOVERY_HELP_COMMANDS),
        "offline_product_install": True,
        "dependency_wheels_installed": len(probe["dependencies"]),
        "dependency_wheel_manifest_sha256": (
            hashlib.sha256(_canonical(dependency_manifest)).hexdigest()
            if dependency_manifest
            else None
        ),
        "dependency_requirements_sha256": (
            hashlib.sha256(requirements).hexdigest() if requirements else None
        ),
        "uv_lock_sha256": lock_sha256,
        "third_party_dependencies_installed_from_wheelhouse": complete_wheelhouse,
        "development_dependency_bridge_used": dependency_site is not None,
        "fresh_virtual_environment": True,
        "live_cluster_contacted": False,
        "managed_database_contacted": False,
        "pilot_host_accepted": False,
        "release_candidate_accepted": False,
    }
    if journey is not None:
        if previous_directory is not None:
            journey_contract = "gpu-platform-installed-release-pilot-upgrade-journey/v1"
            journey_key = "pilot_upgrade_journey"
        elif run_disposition_recovery_journey:
            journey_contract = "gpu-platform-installed-release-disposition-recovery-journey/v1"
            journey_key = "disposition_recovery_journey"
        elif run_populated_recovery_journey:
            journey_contract = "gpu-platform-installed-release-populated-recovery-journey/v1"
            journey_key = "populated_recovery_journey"
        elif run_pilot_recovery_journey:
            journey_contract = "gpu-platform-installed-release-pilot-recovery-journey/v1"
            journey_key = "pilot_recovery_journey"
        elif run_pilot_host_journey:
            journey_contract = "gpu-platform-installed-release-pilot-host-journey/v1"
            journey_key = "pilot_host_journey"
        elif run_pilot_process_journey:
            journey_contract = "gpu-platform-installed-release-pilot-process-journey/v1"
            journey_key = "pilot_process_journey"
        elif run_pilot_database_journey:
            journey_contract = "gpu-platform-installed-release-pilot-database-journey/v1"
            journey_key = "pilot_database_journey"
        elif run_execution_journey:
            journey_contract = "gpu-platform-installed-release-execution-journey/v1"
            journey_key = "user_journey"
        else:
            journey_contract = "gpu-platform-installed-release-user-journey/v1"
            journey_key = "user_journey"
        result = {
            "contract": journey_contract,
            "release_install_contract": CONTRACT,
            **{key: value for key, value in result.items() if key != "contract"},
            journey_key: journey,
        }
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--wheel-dir", type=Path, required=True)
    parser.add_argument("--uv", type=Path, required=True)
    parser.add_argument("--python", type=Path)
    parser.add_argument(
        "--runtime-image-id", help="Local exact image ID; no cluster import or rollout"
    )
    parser.add_argument("--dependency-site", type=Path)
    parser.add_argument("--project-root", type=Path)
    parser.add_argument("--dependency-requirements", type=Path)
    parser.add_argument("--dependency-wheelhouse", type=Path)
    parser.add_argument("--run-user-journey", action="store_true")
    parser.add_argument("--run-execution-journey", action="store_true")
    parser.add_argument("--run-pilot-database-journey", action="store_true")
    parser.add_argument("--run-pilot-process-journey", action="store_true")
    parser.add_argument("--run-pilot-host-journey", action="store_true")
    parser.add_argument("--run-pilot-recovery-journey", action="store_true")
    parser.add_argument("--run-populated-recovery-journey", action="store_true")
    parser.add_argument("--run-disposition-recovery-journey", action="store_true")
    parser.add_argument(
        "--upgrade-from-wheel-dir",
        type=Path,
        help="Offline schema062 wheel set for the same fixture upgrade journey",
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.runtime_image_id:
        if not args.project_root or any(
            value
            for key, value in vars(args).items()
            if key.startswith("run_")
            or key
            in {
                "python",
                "dependency_site",
                "dependency_requirements",
                "dependency_wheelhouse",
                "upgrade_from_wheel_dir",
            }
        ):
            parser.error("runtime image requires project-root and excludes venv/journey options")
        result = verify_release_runtime_image(
            args.wheel_dir, args.runtime_image_id, args.uv, args.project_root
        )
    else:
        if not args.python:
            parser.error("venv install requires --python")
        result = verify_release_install(
            args.wheel_dir,
            args.uv,
            args.python,
            dependency_site=args.dependency_site,
            project_root=args.project_root,
            dependency_requirements=args.dependency_requirements,
            dependency_wheelhouse=args.dependency_wheelhouse,
            run_user_journey=args.run_user_journey,
            run_execution_journey=args.run_execution_journey,
            run_pilot_database_journey=args.run_pilot_database_journey,
            run_pilot_process_journey=args.run_pilot_process_journey,
            run_pilot_host_journey=args.run_pilot_host_journey,
            run_pilot_recovery_journey=args.run_pilot_recovery_journey,
            run_populated_recovery_journey=args.run_populated_recovery_journey,
            run_disposition_recovery_journey=args.run_disposition_recovery_journey,
            upgrade_from_wheel_dir=args.upgrade_from_wheel_dir,
        )
    encoded = json.dumps(result, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    if args.output:
        _write_new(args.output, encoded)
    print(encoded.decode(), end="")


if __name__ == "__main__":
    main()
