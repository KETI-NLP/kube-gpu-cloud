"""Existing release probes, without development-only packaging dependency.

No authority, bridge, installation or accounting. CLI checks remain unchanged.
"""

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


PROBE = r"""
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
        {"packages": packages, "entry_points": entry_points, "dependencies": dependencies},
        sort_keys=True,
    )
)
"""


def _validate_probe(probe, manifest, dependency_manifest=None):
    if not isinstance(probe, dict) or set(probe) != {
        "packages",
        "entry_points",
        "dependencies",
    }:
        raise ValueError("invalid release install probe")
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
