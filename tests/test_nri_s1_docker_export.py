"""Flattened-export comparison is a local cross-check, not independent SBOM proof."""

import io
import json
import tarfile
from hashlib import sha256

import pytest

from scripts import compare_nri_s1_docker_export as check

IMAGE_ID = "sha256:" + "a" * 64


def _export(tmp_path, entries):
    path = tmp_path / "export.tar"
    with tarfile.open(path, "w:") as archive:
        for name, value in entries:
            member = tarfile.TarInfo(name)
            kind = value["type"]
            if kind == "file":
                raw = value["content"]
                member.size = len(raw)
                archive.addfile(member, io.BytesIO(raw))
            else:
                member.type = {
                    "directory": tarfile.DIRTYPE,
                    "symlink": tarfile.SYMTYPE,
                    "hardlink": tarfile.LNKTYPE,
                    "fifo": tarfile.FIFOTYPE,
                }[kind]
                member.linkname = value.get("target", "")
                archive.addfile(member)
    path.chmod(0o600)
    return path


def _inventory():
    digest = "sha256:" + sha256(b"old").hexdigest()
    return {
        "regular": {"type": "file", "bytes": 3, "sha256": digest},
        "alias": {"type": "hardlink", "target": "regular", "bytes": 3, "sha256": digest},
        "sym": {"type": "symlink", "target": "regular"},
        "dir": {"type": "directory"},
    }


def test_flat_export_matches_regular_hardlink_and_symlink(tmp_path):
    path = _export(
        tmp_path,
        [
            ("regular", {"type": "file", "content": b"old"}),
            ("alias", {"type": "hardlink", "target": "regular"}),
            ("sym", {"type": "symlink", "target": "regular"}),
            ("dir", {"type": "directory"}),
        ],
    )
    result = check.compare_export(path, _inventory(), IMAGE_ID)
    assert result["contents_matched"] == 2
    assert result["symlinks_matched"] == 1
    assert result["non_directory_paths_match_except_reported_docker_materialization"] is True
    assert result["independent_sbom_or_registry_pull_verified"] is False
    assert result["install_authorized"] is False


def test_exact_docker_materialized_paths_are_excluded_and_reported(tmp_path):
    inventory = _inventory()
    digest = "sha256:" + sha256(b"image").hexdigest()
    inventory["etc/hostname"] = {"type": "file", "bytes": 5, "sha256": digest}
    inventory["etc/resolv.conf"] = {"type": "file", "bytes": 5, "sha256": digest}
    path = _export(
        tmp_path,
        [
            ("regular", {"type": "file", "content": b"old"}),
            ("alias", {"type": "hardlink", "target": "regular"}),
            ("sym", {"type": "symlink", "target": "regular"}),
            (".dockerenv", {"type": "file", "content": b""}),
            ("dev/console", {"type": "file", "content": b""}),
            ("etc/hosts", {"type": "file", "content": b"host"}),
            ("etc/hostname", {"type": "file", "content": b"runtime"}),
            ("etc/resolv.conf", {"type": "file", "content": b"runtime"}),
            ("etc/mtab", {"type": "symlink", "target": "/proc/mounts"}),
        ],
    )
    result = check.compare_export(path, inventory, IMAGE_ID)
    assert result["contents_matched"] == 2
    assert result["symlinks_matched"] == 1
    assert result["docker_materialized_content_paths_excluded"] == [
        ".dockerenv",
        "dev/console",
        "etc/hostname",
        "etc/hosts",
        "etc/resolv.conf",
    ]
    assert result["docker_materialized_symlink_paths_excluded"] == ["etc/mtab"]


def test_unexpected_mtab_target_is_not_excluded(tmp_path):
    path = _export(
        tmp_path,
        [
            ("regular", {"type": "file", "content": b"old"}),
            ("alias", {"type": "hardlink", "target": "regular"}),
            ("sym", {"type": "symlink", "target": "regular"}),
            ("etc/mtab", {"type": "symlink", "target": "/wrong"}),
        ],
    )
    with pytest.raises(ValueError, match="S1ExportInventoryMismatch"):
        check.compare_export(path, _inventory(), IMAGE_ID)


@pytest.mark.parametrize(
    "entries,reason",
    [
        ([("regular", {"type": "file", "content": b"new"})], "S1ExportInventoryMismatch"),
        ([("../escape", {"type": "file", "content": b"old"})], "S1ExportPathInvalid"),
        (
            [
                ("regular", {"type": "file", "content": b"old"}),
                ("regular", {"type": "file", "content": b"old"}),
            ],
            "S1ExportPathDuplicate",
        ),
        ([("device", {"type": "fifo"})], "S1ExportTypeUnsupported"),
        ([("alias", {"type": "hardlink", "target": "missing"})], "S1ExportHardlinkInvalid"),
    ],
)
def test_flat_export_mismatch_or_invalid_archive_fails(tmp_path, entries, reason):
    path = _export(tmp_path, entries)
    with pytest.raises(ValueError, match=reason):
        check.compare_export(path, _inventory(), IMAGE_ID)


def test_private_inventory_hash_pin_and_no_symlink(tmp_path):
    inventory = _inventory()
    raw = json.dumps(inventory, sort_keys=True, separators=(",", ":")).encode()
    path = tmp_path / "inventory.json"
    path.write_bytes(raw)
    path.chmod(0o600)
    digest = sha256(raw).hexdigest()
    assert check.load_inventory(path, digest) == inventory
    with pytest.raises(ValueError, match="S1ExportInventoryHashMismatch"):
        check.load_inventory(path, "0" * 64)
    path.chmod(0o644)
    with pytest.raises(ValueError, match="S1ExportInventoryFileInvalid"):
        check.load_inventory(path, digest)
    link = tmp_path / "symlink.json"
    link.symlink_to(path)
    with pytest.raises(ValueError, match="S1ExportInventoryFileInvalid"):
        check.load_inventory(link, digest)


def test_noncanonical_inventory_rejected(tmp_path):
    path = tmp_path / "inventory.json"
    raw = json.dumps(_inventory(), indent=2).encode()
    path.write_bytes(raw)
    path.chmod(0o600)
    with pytest.raises(ValueError, match="S1ExportInventoryInvalid"):
        check.load_inventory(path, sha256(raw).hexdigest())


def test_export_file_must_be_private_regular_not_symlink(tmp_path):
    path = _export(tmp_path, [("regular", {"type": "file", "content": b"old"})])
    path.chmod(0o644)
    with pytest.raises(ValueError, match="S1ExportFileInvalid"):
        check.compare_export(path, _inventory(), IMAGE_ID)
    link = tmp_path / "alias.tar"
    link.symlink_to(path)
    with pytest.raises(ValueError, match="S1ExportFileInvalid"):
        check.compare_export(link, _inventory(), IMAGE_ID)
