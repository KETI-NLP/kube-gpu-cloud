"""Cross-check a pinned S1 layer inventory against Docker's flattened export."""

import argparse
import hashlib
import json
import os
import stat
import tarfile
from pathlib import Path, PurePosixPath

from scripts.inspect_nri_s1_oci_layers import IMAGE_ID

MAX_INVENTORY_BYTES = 20 * 1024 * 1024
MAX_EXPORT_BYTES = 1024 * 1024 * 1024
MAX_EXPORT_MEMBERS = 2_000_000
DOCKER_ADDED_CONTENTS = {".dockerenv", "dev/console", "etc/hosts"}
DOCKER_REPLACED_CONTENTS = {"etc/hostname", "etc/resolv.conf"}
DOCKER_ADDED_SYMLINKS = {"etc/mtab": "/proc/mounts"}


def _name(raw):
    path = PurePosixPath(raw)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError("S1ExportPathInvalid")
    value = str(path)
    return None if value == "." else value


def _hash(stream):
    digest = hashlib.sha256()
    while chunk := stream.read(1024 * 1024):
        digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def load_inventory(path, expected_sha256):
    """Require the prior canonical private inventory, not an arbitrary claim file."""
    if len(expected_sha256) != 64 or any(ch not in "0123456789abcdef" for ch in expected_sha256):
        raise ValueError("S1ExportInventoryHashInvalid")
    source = Path(path)
    info = os.lstat(source)
    if (
        not stat.S_ISREG(info.st_mode)
        or info.st_uid != os.geteuid()
        or info.st_nlink != 1
        or info.st_mode & 0o077
        or not 0 < info.st_size <= MAX_INVENTORY_BYTES
    ):
        raise ValueError("S1ExportInventoryFileInvalid")
    fd = os.open(source, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        opened = os.fstat(stream.fileno())
        if (opened.st_dev, opened.st_ino) != (info.st_dev, info.st_ino):
            raise ValueError("S1ExportInventoryFileChanged")
        raw = stream.read(MAX_INVENTORY_BYTES + 1)
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("S1ExportInventoryHashMismatch")
    try:
        inventory = json.loads(raw)
    except ValueError as exc:
        raise ValueError("S1ExportInventoryInvalid") from exc
    if not isinstance(inventory, dict) or any(
        _name(name) != name
        or not isinstance(row, dict)
        or row.get("type") not in {"file", "directory", "symlink", "hardlink"}
        for name, row in inventory.items()
    ):
        raise ValueError("S1ExportInventoryInvalid")
    if json.dumps(inventory, sort_keys=True, separators=(",", ":")).encode() != raw:
        raise ValueError("S1ExportInventoryInvalid")
    return inventory


def compare_export(path, inventory, image_id):
    """Read Docker export without extracting; compare all explicit non-directory paths."""
    if IMAGE_ID.fullmatch(image_id) is None:
        raise ValueError("S1ExportImageIDInvalid")
    info = os.lstat(path)
    if (
        not stat.S_ISREG(info.st_mode)
        or info.st_uid != os.geteuid()
        or info.st_nlink != 1
        or info.st_mode & 0o077
    ):
        raise ValueError("S1ExportFileInvalid")
    if info.st_size > MAX_EXPORT_BYTES:
        raise ValueError("S1ExportTooLarge")
    expected_contents = {
        name: row["sha256"]
        for name, row in inventory.items()
        if row["type"] in {"file", "hardlink"}
    }
    expected_symlinks = {
        name: row["target"] for name, row in inventory.items() if row["type"] == "symlink"
    }
    actual_contents = {}
    actual_symlinks = {}
    seen = set()
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        opened = os.fstat(stream.fileno())
        if (opened.st_dev, opened.st_ino) != (info.st_dev, info.st_ino):
            raise ValueError("S1ExportFileChanged")
        with tarfile.open(fileobj=stream, mode="r:") as archive:
            for index, member in enumerate(archive):
                if index >= MAX_EXPORT_MEMBERS:
                    raise ValueError("S1ExportMemberLimit")
                name = _name(member.name)
                if name is None:
                    if not member.isdir():
                        raise ValueError("S1ExportPathInvalid")
                    continue
                if name in seen:
                    raise ValueError("S1ExportPathDuplicate")
                seen.add(name)
                if member.isfile() or member.islnk():
                    if member.islnk() and _name(member.linkname) is None:
                        raise ValueError("S1ExportHardlinkInvalid")
                    try:
                        content = archive.extractfile(member)
                    except (KeyError, tarfile.TarError) as exc:
                        raise ValueError("S1ExportHardlinkInvalid") from exc
                    if content is None:
                        raise ValueError("S1ExportContentInvalid")
                    actual_contents[name] = _hash(content)
                elif member.issym():
                    actual_symlinks[name] = member.linkname
                elif not member.isdir():
                    raise ValueError("S1ExportTypeUnsupported")
    expected_content_paths = set(expected_contents)
    actual_content_paths = set(actual_contents)
    expected_link_paths = set(expected_symlinks)
    actual_link_paths = set(actual_symlinks)
    missing_contents = expected_content_paths - actual_content_paths
    extra_contents = actual_content_paths - expected_content_paths
    changed_contents = {
        name
        for name in expected_content_paths & actual_content_paths
        if expected_contents[name] != actual_contents[name]
    }
    missing_symlinks = expected_link_paths - actual_link_paths
    extra_symlinks = actual_link_paths - expected_link_paths
    changed_symlinks = {
        name
        for name in expected_link_paths & actual_link_paths
        if expected_symlinks[name] != actual_symlinks[name]
    }
    if (
        missing_contents
        or extra_contents - DOCKER_ADDED_CONTENTS
        or changed_contents - DOCKER_REPLACED_CONTENTS
        or missing_symlinks
        or changed_symlinks
        or extra_symlinks - DOCKER_ADDED_SYMLINKS.keys()
        or any(actual_symlinks[name] != DOCKER_ADDED_SYMLINKS[name] for name in extra_symlinks)
    ):
        differences = {
            "missing_contents": len(missing_contents),
            "extra_contents": len(extra_contents),
            "changed_contents": len(changed_contents),
            "missing_symlinks": len(missing_symlinks),
            "extra_symlinks": len(extra_symlinks),
            "changed_symlinks": len(changed_symlinks),
        }
        raise ValueError("S1ExportInventoryMismatch " + json.dumps(differences, sort_keys=True))
    return {
        "image_id": image_id,
        "contents_matched": len(expected_contents) - len(changed_contents),
        "symlinks_matched": len(expected_symlinks),
        "docker_materialized_content_paths_excluded": sorted(extra_contents | changed_contents),
        "docker_materialized_symlink_paths_excluded": sorted(extra_symlinks),
        "non_directory_paths_match_except_reported_docker_materialization": True,
        "independent_sbom_or_registry_pull_verified": False,
        "install_authorized": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Compare S1 inventory to a pinned Docker export")
    parser.add_argument("--image-id", required=True)
    parser.add_argument("--inventory", required=True)
    parser.add_argument("--inventory-sha256", required=True)
    parser.add_argument("--export-tar", required=True)
    args = parser.parse_args(argv)
    inventory = load_inventory(args.inventory, args.inventory_sha256)
    print(json.dumps(compare_export(args.export_tar, inventory, args.image_id), sort_keys=True))


if __name__ == "__main__":
    main()
