"""The S1 archive probe reports direct references, never CVE clearance."""

import hashlib
from pathlib import Path

import pytest

from scripts.probe_nri_s1_archive_surface import source_references, verify_source_inventory


def test_current_first_party_archive_reference_inventory_is_reviewed():
    repository = Path(__file__).resolve().parents[1]
    roots = [
        repository / "packages" / package / "src" / f"gpu_platform_{package}"
        for package in ("agent", "evidence")
    ]
    references = sorted(
        (source.relative_to(repository).as_posix(), kind, name)
        for root in roots
        for source in root.rglob("*.py")
        for _line, kind, name in source_references(source.read_bytes())
    )
    # Reviewed explicit imports, NOT CVE clearance or transitive reachability.
    # Package-relative paths also reject a same-basename replacement/addition.
    prefix = "packages/agent/src/gpu_platform_agent/"
    assert references == [
        (prefix + "device_enforcement_probe.py", "import", "subprocess"),
        (prefix + "gpu_device_spec.py", "import", "subprocess"),
        (prefix + "node_runtime.py", "import", "subprocess"),
        (prefix + "runtime_daemon_process.py", "import", "subprocess"),
        (prefix + "runtime_image.py", "import", "gzip"),
        (prefix + "runtime_image.py", "import", "tarfile"),
        # Fixed sealed shim/FD exchange; no command selected by an archive.
        (prefix + "runtime_image_cache.py", "import", "subprocess"),
        # Bounded original gzip layer parsing; no external extraction command.
        (prefix + "runtime_image_prepare.py", "import", "gzip"),
        (prefix + "runtime_kubelet_frontend.py", "import", "subprocess"),
        # Fixed isolated same-future-child bootstrap; original OCI verifier.
        (prefix + "runtime_kubelet_images.py", "import", "subprocess"),
        (prefix + "runtime_kubelet_manager.py", "import", "subprocess"),
        # Fixed isolated Python bootstrap/control FD; no archive extraction.
        (prefix + "runtime_native_fd_keeper.py", "import", "subprocess"),
        (prefix + "runtime_rm_dmabuf_recipient.py", "import", "subprocess"),
        (prefix + "scoped_runc.py", "import", "subprocess"),
    ]


def test_source_scanner_ignores_comments_and_strings_but_finds_direct_calls():
    raw = b"""# import tarfile
message = "shutil.unpack_archive"
import tarfile as tar
from zipfile import ZipFile
import subprocess
import importlib.resources
import os as operating
from os import system as shell
from importlib import import_module as load
tar.open("untrusted.tar")
subprocess.Popen(["tar"])
__import__("tarfile")
importlib.import_module("tarfile")
operating.system("tar -xf untrusted.tar")
shell("tar -xf untrusted.tar")
load("tarfile")
"""
    assert source_references(raw) == [
        (3, "import", "tarfile"),
        (4, "import", "zipfile"),
        (5, "import", "subprocess"),
        (8, "import", "os.system"),
        (9, "import", "importlib.import_module"),
        (12, "dynamic_call", "__import__"),
        (13, "dynamic_call", "importlib.import_module"),
        (14, "dynamic_call", "os.system"),
        (15, "dynamic_call", "os.system"),
        (16, "dynamic_call", "importlib.import_module"),
    ]


def test_inventory_binds_installed_source_bytes_and_complete_file_set(tmp_path):
    root = tmp_path / "gpu_platform_agent"
    root.mkdir()
    source = root / "nri_canary.py"
    source.write_text("value = 1\n")
    key = source.as_posix().lstrip("/")
    inventory = {
        key: {
            "type": "file",
            "sha256": "sha256:" + hashlib.sha256(source.read_bytes()).hexdigest(),
        }
    }
    assert verify_source_inventory([root], inventory) == {key: source}
    source.write_text("value = 2\n")
    with pytest.raises(ValueError, match="S1ArchiveSourceHashChanged"):
        verify_source_inventory([root], inventory)
    source.unlink()
    with pytest.raises(ValueError, match="S1ArchiveSourceSetChanged"):
        verify_source_inventory([root], inventory)


def test_inventory_rejects_unlisted_or_linked_source(tmp_path):
    root = tmp_path / "gpu_platform_agent"
    root.mkdir()
    source = root / "nri_canary.py"
    source.write_text("value = 1\n")
    with pytest.raises(ValueError, match="S1ArchiveSourceSetChanged"):
        verify_source_inventory([root], {})
    source.unlink()
    other = tmp_path / "other.py"
    other.write_text("value = 1\n")
    source.symlink_to(other)
    with pytest.raises(ValueError, match="S1ArchiveSourceFileInvalid"):
        verify_source_inventory([root], {})
