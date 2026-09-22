"""Compare a pinned local Syft SBOM with S1 package and final-file observations."""

import argparse
import hashlib
import json
import os
import re
import stat
from pathlib import PurePosixPath

from scripts.inspect_nri_s1_image import _name as normalized_package_name
from scripts.inspect_nri_s1_oci_layers import IMAGE_ID

MAX_JSON_BYTES = 32 * 1024 * 1024
SHA256 = re.compile(r"[a-f0-9]{64}\Z")


def read_private_json(path, expected_sha256):
    """Read one exact owner-only artifact and reject symlink/size/hash drift."""
    if SHA256.fullmatch(expected_sha256) is None:
        raise ValueError("S1SyftArtifactHashInvalid")
    info = os.lstat(path)
    if (
        not stat.S_ISREG(info.st_mode)
        or info.st_uid != os.geteuid()
        or info.st_nlink != 1
        or info.st_mode & 0o077
        or not 0 < info.st_size <= MAX_JSON_BYTES
    ):
        raise ValueError("S1SyftArtifactFileInvalid")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as stream:
        opened = os.fstat(stream.fileno())
        if (opened.st_dev, opened.st_ino) != (info.st_dev, info.st_ino):
            raise ValueError("S1SyftArtifactFileChanged")
        raw = stream.read(MAX_JSON_BYTES + 1)
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("S1SyftArtifactHashMismatch")
    try:
        return json.loads(raw)
    except ValueError as exc:
        raise ValueError("S1SyftArtifactJSONInvalid") from exc


def _kind(component):
    properties = component.get("properties", [])
    if not isinstance(properties, list):
        raise ValueError("S1SyftComponentInvalid")
    kinds = [
        row.get("value")
        for row in properties
        if isinstance(row, dict) and row.get("name") == "syft:package:type"
    ]
    if len(kinds) > 1:
        raise ValueError("S1SyftComponentInvalid")
    return kinds[0] if kinds else None


def _installed(rows, *, python):
    if not isinstance(rows, list):
        raise ValueError("S1SyftLocalInventoryInvalid")
    result = {}
    for row in rows:
        if (
            not isinstance(row, dict)
            or not isinstance(row.get("name"), str)
            or not isinstance(row.get("version"), str)
        ):
            raise ValueError("S1SyftLocalInventoryInvalid")
        name = normalized_package_name(row["name"]) if python else row["name"]
        if not name or not row["version"] or name in result:
            raise ValueError("S1SyftLocalInventoryInvalid")
        result[name] = row["version"]
    return result


def verify(sbom, final_inventory, local_packages, image_id):
    """Fail on package or catalogued-file drift; report scanner coverage honestly."""
    if IMAGE_ID.fullmatch(image_id) is None or not isinstance(final_inventory, dict):
        raise ValueError("S1SyftImageOrInventoryInvalid")
    if not isinstance(local_packages, dict) or local_packages.get("image_id") != image_id:
        raise ValueError("S1SyftLocalInventoryInvalid")
    if (
        not isinstance(sbom, dict)
        or sbom.get("bomFormat") != "CycloneDX"
        or sbom.get("specVersion") != "1.7"
        or not isinstance(sbom.get("components"), list)
        or sbom.get("metadata", {}).get("component", {}).get("name") != "/image.tar"
        or sbom.get("metadata", {}).get("tools", {}).get("components")
        != [{"type": "application", "author": "anchore", "name": "syft", "version": "1.52.0"}]
    ):
        raise ValueError("S1SyftDocumentInvalid")
    packages: dict[str, dict[str, str]] = {"deb": {}, "python": {}}
    license_rows = {"deb": 0, "python": 0}
    file_hashes = {}
    binary_components = 0
    for component in sbom["components"]:
        if not isinstance(component, dict):
            raise ValueError("S1SyftComponentInvalid")
        kind = _kind(component)
        if kind in packages:
            name = component.get("name")
            version = component.get("version")
            if not isinstance(name, str) or not isinstance(version, str):
                raise ValueError("S1SyftComponentInvalid")
            if kind == "python":
                name = normalized_package_name(name)
            if not name or not version or name in packages[kind]:
                raise ValueError("S1SyftComponentInvalid")
            packages[kind][name] = version
            if component.get("licenses"):
                license_rows[kind] += 1
        elif kind == "binary":
            binary_components += 1
        if component.get("type") == "file":
            raw_name = component.get("name")
            if not isinstance(raw_name, str) or not raw_name.startswith("/"):
                raise ValueError("S1SyftFileInvalid")
            path = PurePosixPath(raw_name)
            name = str(path).removeprefix("/")
            if ".." in path.parts or not name or name in file_hashes:
                raise ValueError("S1SyftFileInvalid")
            hashes = component.get("hashes")
            if not isinstance(hashes, list):
                raise ValueError("S1SyftFileInvalid")
            sha256_values = [
                row.get("content")
                for row in hashes
                if isinstance(row, dict) and row.get("alg") == "SHA-256"
            ]
            if (
                len(sha256_values) != 1
                or not isinstance(sha256_values[0], str)
                or SHA256.fullmatch(sha256_values[0]) is None
            ):
                raise ValueError("S1SyftFileInvalid")
            file_hashes[name] = "sha256:" + sha256_values[0]
    if packages["deb"] != _installed(local_packages.get("os_packages"), python=False):
        raise ValueError("S1SyftOSPackagesMismatch")
    if packages["python"] != _installed(local_packages.get("python_packages"), python=True):
        raise ValueError("S1SyftPythonPackagesMismatch")
    for name, digest in file_hashes.items():
        row = final_inventory.get(name)
        if (
            not isinstance(row, dict)
            or row.get("type") not in {"file", "hardlink"}
            or row.get("sha256") != digest
        ):
            raise ValueError("S1SyftFileHashMismatch")
    final_content_count = sum(
        isinstance(row, dict) and row.get("type") in {"file", "hardlink"}
        for row in final_inventory.values()
    )
    return {
        "image_id_from_local_package_inspection": image_id,
        "syft_version": "1.52.0",
        "dpkg_packages_matched": len(packages["deb"]),
        "python_packages_matched": len(packages["python"]),
        "binary_components_unreviewed": binary_components,
        "catalogued_file_hashes_matched": len(file_hashes),
        "final_regular_and_hardlink_entries": final_content_count,
        "final_file_hashes_not_catalogued_by_syft": final_content_count - len(file_hashes),
        "package_license_rows": license_rows,
        "all_package_license_rows_present": all(
            license_rows[kind] == len(packages[kind]) for kind in packages
        ),
        "all_final_regular_and_hardlink_hashes_covered": len(file_hashes) == final_content_count,
        "complete_oci_os_sbom_verified": False,
        "sbom_embeds_pinned_image_id": sbom["metadata"]["component"].get("version") == image_id,
        "vulnerability_reviewed": False,
        "registry_pull_verified": False,
        "install_authorized": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Compare pinned local Syft SBOM with S1 inventories"
    )
    parser.add_argument("--image-id", required=True)
    for name in ("sbom", "inventory", "packages"):
        parser.add_argument("--" + name, required=True)
        parser.add_argument("--" + name + "-sha256", required=True)
    args = parser.parse_args(argv)
    sbom = read_private_json(args.sbom, args.sbom_sha256)
    inventory = read_private_json(args.inventory, args.inventory_sha256)
    packages = read_private_json(args.packages, args.packages_sha256)
    print(json.dumps(verify(sbom, inventory, packages, args.image_id), sort_keys=True))


if __name__ == "__main__":
    main()
