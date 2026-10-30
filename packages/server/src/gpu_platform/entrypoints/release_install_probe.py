"""Existing release probes, without development-only packaging dependency.

No authority, bridge, installation or accounting. Only closed help/import probes.
"""

import re

from gpu_platform.entrypoints.deployment_config import RELEASE_PACKAGES

MODULES = {
    "gpu-platform-agent": "gpu_platform_agent",
    "gpu-platform-cli": "gpu_platform_cli",
    "gpu-platform-client": "gpu_platform_client",
    "gpu-platform-contracts": "gpu_platform_contracts",
    "gpu-platform-evidence": "gpu_platform_evidence",
    "gpu-platform-server": "gpu_platform",
    "gpu-platform-training-sdk": "gpu_platform_sdk",
}

# Closed release-critical imports only: never auto-import __main__ or discover
# arbitrary plugins. Importing these providers must not open host/GPU/DB ports.
SCHEMA062_RUNTIME_MODULES = tuple(
    "gpu_platform_agent." + name
    for name in (
        "runtime_gpu_host_runtime",
        "runtime_gpu_host_execution",
        "runtime_target_driver",
        "runtime_target_driver_actor",
        "runtime_target_driver_preflight",
        "runtime_target_driver_trace",
        "runtime_target_trace_pins",
        "runtime_target_capture_recovery",
        "runtime_allocation_recovery",
        "runtime_release_recovery",
        "runtime_uvm_release_trace",
        "runtime_gpu_physical_fact",
        "runtime_gpu_release_sources",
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
        "runtime_rm_resource_program",
        "runtime_rm_resource_graph",
        "runtime_rm_resource_history",
        "runtime_rm_resource_report",
        "runtime_rm_imported_sgt",
        "runtime_rm_imported_resource_graph",
        "runtime_rm_export_private",
    )
) + (
    "gpu_platform_evidence.runtime_target_driver",
    "gpu_platform_evidence.runtime_target_trace_pins",
    "gpu_platform_evidence.runtime_rm_driver",
    "gpu_platform_evidence.runtime_rm_generation",
    "gpu_platform_evidence.runtime_rm_resource_graph",
    "gpu_platform_evidence.runtime_rm_imported_sgt",
    "gpu_platform_evidence.runtime_rm_imported_resource_graph",
    "gpu_platform_evidence.runtime_rm_export_private",
)
RUNTIME_MODULES = SCHEMA062_RUNTIME_MODULES + (
    "gpu_platform.entrypoints.database_backup_capture",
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

# Current release only. Historical schema062 wheels do not contain these APIs.
# Top-level --help does not parse nested commands or load module-only CLIs.
RECOVERY_HELP_COMMANDS = (
    ("gpu-platform-deploy", "verify-restored-observation-archive", "--help"),
    ("python", "-m", "gpu_platform_agent.observation_outbox_backup", "capture", "--help"),
    ("python", "-m", "gpu_platform_agent.observation_outbox_backup", "verify", "--help"),
)


def _runtime_modules(source_schema_version=None):
    if source_schema_version is None:
        return RUNTIME_MODULES
    if type(source_schema_version) is int and source_schema_version == 62:
        return SCHEMA062_RUNTIME_MODULES
    raise ValueError("unsupported historical release import profile")


ENTRY_POINTS = {
    "gpu-platform-agent": {
        "gpu-platform-authority-acceptance",
        "gpu-platform-runtime-custody",
        "gpu-platform-runtime-cri",
        "gpu-platform-authority-relay",
        "gpu-platform-boundary",
        "gpu-platform-checkpoints",
        "gpu-platform-node-observer",
        "gpu-platform-nri-canary",
        "gpu-platform-nri-s1-host-preflight",
        "gpu-platform-nri-s1-live-stage",
        "gpu-platform-nri-s1-pilot-admission",
        "gpu-platform-nri-s1-pilot-install-step",
        "gpu-platform-nri-s1-pilot-lifecycle",
        "gpu-platform-nri-s1-pilot-rollback-step",
        "gpu-platform-nri-s1-render",
        "gpu-platform-nri-s1-socket-lease",
        "gpu-platform-observer",
        "gpu-platform-pod-reports",
        "gpu-platform-report-relay",
        "gpu-platform-workload-compile",
    },
    "gpu-platform-cli": {"gpuctl"},
    "gpu-platform-client": set(),
    "gpu-platform-contracts": set(),
    "gpu-platform-evidence": set(),
    "gpu-platform-server": {
        "gpu-platform-bootstrap",
        "gpu-platform-catalog",
        "gpu-platform-deploy",
        "gpu-platform-identity",
        "gpu-platform-server",
        "gpu-platform-serving-settlement-bridge",
    },
    "gpu-platform-training-sdk": set(),
}


RUNTIME_PROBE = r"""
import contextlib, hashlib, io, os, platform
capture = io.StringIO()
with contextlib.redirect_stdout(capture):
    exec(sys.argv[3])
probe = json.loads(capture.getvalue())
payload = {}
for module in expected.values():
    package_root = Path(importlib.import_module(module).__file__).resolve().parent
    for path in sorted(package_root.rglob('*')):
        if '__pycache__' in path.parts or path.suffix == '.pyc':
            continue
        if path.is_symlink():
            raise SystemExit('RuntimePayloadNotRegular')
        if path.is_dir():
            continue
        if not path.is_file():
            raise SystemExit('RuntimePayloadNotRegular')
        payload[path.relative_to(package_root.parent).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
release = json.loads(Path('/opt/gpu-platform-release/release.json').read_text())
print(json.dumps({'probe': probe, 'payload': payload, 'release': release, 'python_version': platform.python_version(),
                  'architecture': platform.machine(), 'uid': os.geteuid(), 'gid': os.getegid()}, sort_keys=True))
"""


_PROBE = r"""
import hashlib
import importlib
import importlib.metadata
import json
import re
import site
import sys
from pathlib import Path

expected = json.loads(sys.argv[1])
dependency_site = sys.argv[2]
if dependency_site:
    sys.path.append(dependency_site)
roots = [Path(item).resolve() for item in site.getsitepackages()]
packages = {}
entry_points = {}
product_names = {re.sub(r"[-_.]+", "-", name).lower() for name in expected}
for package, module_name in sorted(expected.items()):
    distribution = importlib.metadata.distribution(package)
    distribution_root = Path(distribution._path).resolve()
    if not any(distribution_root.is_relative_to(root) for root in roots):
        raise SystemExit("ReleaseDistributionOutsideFreshEnvironment:" + package)
    module = importlib.import_module(module_name)
    module_path = Path(module.__file__).resolve()
    if not any(module_path.is_relative_to(root) for root in roots):
        raise SystemExit("ReleaseModuleOutsideFreshEnvironment:" + package)
    packages[package] = {
        "version": distribution.version,
        "module": module_name,
        "module_file": module_path.relative_to(next(root for root in roots if module_path.is_relative_to(root))).as_posix(),
    }
    entry_points[package] = sorted(
        item.name for item in distribution.entry_points if item.group == "console_scripts"
    )
runtime_imports = {}
for name in __RUNTIME_MODULES__:
    module = importlib.import_module(name)
    path = Path(module.__file__).resolve()
    relative = name.replace('.', '/') + '.py'
    if not any(path == root / relative for root in roots):
        raise SystemExit("ReleaseRuntimeModuleOutsideFreshEnvironment:" + name)
    with path.open('rb') as stream:
        raw = stream.read(1024 * 1024 + 1)
    if len(raw) > 1024 * 1024:
        raise SystemExit("ReleaseRuntimeModuleTooLarge:" + name)
    runtime_imports[name] = {'module_file': relative, 'sha256': hashlib.sha256(raw).hexdigest()}
__CURRENT_DECLARATIONS__
dependencies = {}
for root in roots:
    for distribution in importlib.metadata.distributions(path=[str(root)]):
        name = re.sub(r"[-_.]+", "-", distribution.metadata["Name"]).lower()
        if name in product_names:
            continue
        if name in dependencies:
            raise SystemExit("DuplicateReleaseDependency:" + name)
        dependencies[name] = distribution.version
print(
    json.dumps(
        {"packages": packages, "entry_points": entry_points, "dependencies": dependencies,
         "runtime_imports": runtime_imports__CURRENT_FIELDS__},
        sort_keys=True,
    )
)
"""
PROBE = (
    _PROBE.replace("__RUNTIME_MODULES__", repr(RUNTIME_MODULES))
    .replace(
        "__CURRENT_DECLARATIONS__",
        "from gpu_platform.entrypoints.release_storage_diagnostic_probe import inspect\nstorage_diagnostic = inspect()",
    )
    .replace("__CURRENT_FIELDS__", ", 'storage_diagnostic': storage_diagnostic")
)
SCHEMA062_PROBE = (
    _PROBE.replace("__RUNTIME_MODULES__", repr(SCHEMA062_RUNTIME_MODULES))
    .replace("__CURRENT_DECLARATIONS__\n", "")
    .replace("__CURRENT_FIELDS__", "")
)


def _validate_probe(probe, manifest, dependency_manifest=None, *, source_schema_version=None):
    modules = _runtime_modules(source_schema_version)
    if not isinstance(probe, dict) or set(probe) != {
        "packages",
        "entry_points",
        "dependencies",
        "runtime_imports",
    } | ({"storage_diagnostic"} if source_schema_version is None else set()):
        raise ValueError("invalid release install probe")
    imports = probe["runtime_imports"]
    if not isinstance(imports, dict) or set(imports) != set(modules):
        raise ValueError("installed release runtime module set changed")
    for name, item in imports.items():
        if (
            not isinstance(item, dict)
            or set(item) != {"module_file", "sha256"}
            or item["module_file"] != name.replace(".", "/") + ".py"
            or not isinstance(item["sha256"], str)
            or re.fullmatch("[0-9a-f]{64}", item["sha256"]) is None
        ):
            raise ValueError("installed release runtime module changed")
    if source_schema_version is None:
        from gpu_platform.entrypoints.release_storage_diagnostic_probe import validate

        validate(probe["storage_diagnostic"])
    packages = probe["packages"]
    entry_points = probe["entry_points"]
    if not isinstance(packages, dict) or set(packages) != set(RELEASE_PACKAGES):
        raise ValueError("installed release package set changed")
    if not isinstance(entry_points, dict) or set(entry_points) != set(RELEASE_PACKAGES):
        raise ValueError("installed release entry point set changed")
    if set(manifest.get("packages", {})) != set(RELEASE_PACKAGES):
        raise ValueError("release wheel manifest package set changed")
    all_entries = []
    for package, module_name in MODULES.items():
        item = packages.get(package)
        entries = entry_points.get(package)
        if (
            not isinstance(item, dict)
            or set(item) != {"version", "module", "module_file"}
            or item["version"] != "0.1.0"
            or item["module"] != module_name
            or not isinstance(item["module_file"], str)
            or not item["module_file"].startswith(module_name.replace(".", "/"))
            or not isinstance(entries, list)
            or set(entries) != ENTRY_POINTS[package]
            or len(entries) != len(ENTRY_POINTS[package])
        ):
            raise ValueError("installed release distribution changed")
        all_entries.extend(entries)
    expected_entry_count = sum(len(entries) for entries in ENTRY_POINTS.values())
    if len(all_entries) != len(set(all_entries)) or len(all_entries) != expected_entry_count:
        raise ValueError("release console entry point set is invalid")
    dependencies = probe["dependencies"]
    if not isinstance(dependencies, dict) or any(
        not isinstance(name, str) or not isinstance(version, str)
        for name, version in dependencies.items()
    ):
        raise ValueError("invalid installed release dependency set")
    expected_dependencies = {
        name: item["version"]
        for name, item in (dependency_manifest or {"packages": {}})["packages"].items()
    }
    if dependencies != expected_dependencies:
        raise ValueError("installed release dependency set changed")
    return sorted(all_entries)
