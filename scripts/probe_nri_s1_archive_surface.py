"""Inspect pinned S1 image first-party Python sources without executing archives.

This is a lexical import-closure check, not transitive/native reachability proof.
Run in a non-root, offline, read-only container with the private image inventory
supplied on stdin; never mount credentials, a host socket, or a preserved DB.
"""

import ast
import hashlib
import importlib
import json
import sys
from pathlib import Path

PACKAGES = ("gpu_platform_agent", "gpu_platform_evidence")
ENTRY_MODULES = (
    "gpu_platform_agent.nri_canary",
    "gpu_platform_agent.nri_identity",
)
REQUIRED_ACTIVE = {
    *ENTRY_MODULES,
    "gpu_platform_agent.kubernetes_http",
    "gpu_platform_agent.nri_observer",
    "gpu_platform_agent.observation_outbox",
    "gpu_platform_evidence.nri_wire",
}
ARCHIVE_OR_PROCESS_MODULES = {"tarfile", "zipfile", "gzip", "bz2", "lzma", "shutil", "subprocess"}
DYNAMIC_CALLS = {"__import__", "eval", "exec", "importlib.import_module", "os.system", "os.popen"}


def source_references(raw):
    """Return direct archive/process imports and dynamic dispatch call sites."""
    tree = ast.parse(raw)
    references = []
    bindings = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                bindings[alias.asname or alias.name.split(".")[0]] = (
                    alias.name if alias.asname else alias.name.split(".")[0]
                )
        elif isinstance(node, ast.ImportFrom) and node.module:
            for alias in node.names:
                bindings[alias.asname or alias.name] = node.module + "." + alias.name
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] in ARCHIVE_OR_PROCESS_MODULES:
                    references.append((node.lineno, "import", alias.name))
        elif isinstance(node, ast.ImportFrom) and node.module:
            if node.module.split(".")[0] in ARCHIVE_OR_PROCESS_MODULES:
                references.append((node.lineno, "import", node.module))
            for alias in node.names:
                if node.module + "." + alias.name in DYNAMIC_CALLS:
                    references.append((node.lineno, "import", node.module + "." + alias.name))
        elif isinstance(node, ast.Call):
            name = node.func
            parts = []
            while isinstance(name, ast.Attribute):
                parts.append(name.attr)
                name = name.value
            if isinstance(name, ast.Name):
                parts.append(bindings.get(name.id, name.id))
                called = ".".join(reversed(parts))
                if called in DYNAMIC_CALLS:
                    references.append((node.lineno, "dynamic_call", called))
    return sorted(set(references))


def verify_source_inventory(roots, inventory):
    """Bind every installed first-party .py byte to the independent final-file inventory."""
    if not isinstance(inventory, dict):
        raise ValueError("S1ArchiveInventoryInvalid")
    actual = {}
    for root in roots:
        for path in root.rglob("*.py"):
            if not path.is_file() or path.is_symlink():
                raise ValueError("S1ArchiveSourceFileInvalid")
            key = path.as_posix().lstrip("/")
            actual[key] = path
    expected = {
        key
        for key in inventory
        if any(key.startswith(root.as_posix().lstrip("/") + "/") for root in roots)
        and key.endswith(".py")
    }
    if not actual or set(actual) != expected:
        raise ValueError("S1ArchiveSourceSetChanged")
    for key, path in actual.items():
        item = inventory[key]
        if not isinstance(item, dict) or item.get("type") != "file":
            raise ValueError("S1ArchiveSourceInventoryInvalid")
        if item.get("sha256") != "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest():
            raise ValueError("S1ArchiveSourceHashChanged")
    return actual


def probe(inventory):
    for name in ENTRY_MODULES:
        importlib.import_module(name)
    roots = []
    for name in PACKAGES:
        module = sys.modules[name]
        roots.append(Path(module.__file__).resolve().parent)
    sources = verify_source_inventory(roots, inventory)
    active_paths = {
        Path(module.__file__).resolve().as_posix().lstrip("/")
        for name, module in sys.modules.items()
        if any(name == package or name.startswith(package + ".") for package in PACKAGES)
        and isinstance(getattr(module, "__file__", None), str)
        and module.__file__.endswith(".py")
    }
    if not REQUIRED_ACTIVE.issubset(sys.modules) or not active_paths <= set(sources):
        raise ValueError("S1ArchiveImportClosureChanged")
    active = []
    inactive = []
    for key, path in sorted(sources.items()):
        for line, kind, name in source_references(path.read_bytes()):
            (active if key in active_paths else inactive).append(
                {"source": key, "line": line, "kind": kind, "name": name}
            )
    if active:
        raise ValueError("S1ArchiveActiveDirectReference")
    installed_commands = {
        name: inventory.get("usr/bin/" + name, {}).get("type") == "file"
        for name in ("gzip", "perl", "tar")
    }
    archive_modules = {
        "python_tarfile": inventory.get("usr/local/lib/python3.12/tarfile.py", {}).get("type")
        == "file",
        "perl_archive_tar": any(key.endswith("/Archive/Tar.pm") for key in inventory),
        "perl_io_uncompress_unzip": any(
            key.endswith("/IO/Uncompress/Unzip.pm") for key in inventory
        ),
    }
    return {
        "scanned_first_party_packages": list(PACKAGES),
        "first_party_source_files_hashed": len(sources),
        "first_party_modules_in_import_closure": len(active_paths),
        "active_direct_archive_or_process_references": active,
        "inactive_direct_archive_or_process_references": inactive,
        "installed_archive_command_tools": installed_commands,
        "installed_archive_modules": archive_modules,
        "dynamic_or_native_reachability": "unproven",
        "archive_cve_acceptance": False,
        "install_authorized": False,
    }


if __name__ == "__main__":
    print(json.dumps(probe(json.load(sys.stdin)), sort_keys=True))
