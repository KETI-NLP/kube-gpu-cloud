"""Fold pinned Docker-save layers into a local file inventory, never an SBOM approval."""

import argparse
import hashlib
import json
import os
import stat
import subprocess
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

from scripts.inspect_nri_s1_oci_layers import IMAGE_ID, inspect_archive


def _path(name):
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts:
        raise ValueError("S1FinalFilePathInvalid")
    normalized = str(path)
    if normalized == ".":
        return None
    return normalized


def _remove(state, target):
    for name in list(state):
        if name == target or name.startswith(target + "/"):
            del state[name]


def _under(path, directory):
    return path.startswith(directory + "/") if directory else True


def _hash(stream):
    digest = hashlib.sha256()
    while chunk := stream.read(1024 * 1024):
        digest.update(chunk)
    return "sha256:" + digest.hexdigest()


def _fold_layer(state, layer):
    entries = []
    seen = set()
    whiteouts = set()
    opaque = set()
    with tarfile.open(fileobj=layer, mode="r|*") as archive:
        for member in archive:
            name = _path(member.name)
            if name is None:
                if not member.isdir():
                    raise ValueError("S1FinalFilePathInvalid")
                continue
            if name in seen:
                raise ValueError("S1FinalLayerPathDuplicate")
            seen.add(name)
            path = PurePosixPath(name)
            if path.name.startswith(".wh."):
                if not member.isfile() or member.size != 0:
                    raise ValueError("S1FinalWhiteoutInvalid")
                if path.name == ".wh..wh..opq":
                    opaque.add("" if str(path.parent) == "." else str(path.parent))
                else:
                    suffix = path.name[4:]
                    if not suffix or suffix.startswith(".wh."):
                        raise ValueError("S1FinalWhiteoutInvalid")
                    whiteouts.add(str(path.with_name(suffix)))
                continue
            if any(part.startswith(".wh.") for part in path.parts):
                raise ValueError("S1FinalFilePathInvalid")
            if member.isfile():
                stream = archive.extractfile(member)
                if stream is None:
                    raise ValueError("S1FinalFileContentInvalid")
                value = {"type": "file", "bytes": member.size, "sha256": _hash(stream)}
            elif member.isdir():
                value = {"type": "directory"}
            elif member.issym():
                value = {"type": "symlink", "target": member.linkname}
            elif member.islnk():
                target = _path(member.linkname)
                if target is None:
                    raise ValueError("S1FinalHardlinkInvalid")
                value = {"type": "hardlink", "target": target}
            else:
                raise ValueError("S1FinalFileTypeUnsupported")
            entries.append((name, value))
    # OCI whiteouts affect only lower layers, even if they occur after same-layer entries.
    for target in whiteouts:
        _remove(state, target)
    for directory in opaque:
        for name in list(state):
            if _under(name, directory):
                del state[name]
    for name, value in entries:
        parts = PurePosixPath(name).parents
        for parent in parts:
            if str(parent) == ".":
                break
            prior = state.get(str(parent))
            if prior is not None and prior["type"] != "directory":
                raise ValueError("S1FinalFileParentInvalid")
        if value["type"] == "hardlink":
            target = state.get(value["target"])
            if target is None or target["type"] not in {"file", "hardlink"}:
                raise ValueError("S1FinalHardlinkInvalid")
            value = {
                "type": "hardlink",
                "target": value["target"],
                "bytes": target["bytes"],
                "sha256": target["sha256"],
            }
        if value["type"] != "directory" or state.get(name, {}).get("type") != "directory":
            _remove(state, name)
        state[name] = value
    for name in state:
        for parent in PurePosixPath(name).parents:
            if str(parent) == ".":
                break
            prior = state.get(str(parent))
            if prior is not None and prior["type"] != "directory":
                raise ValueError("S1FinalFileParentInvalid")


def inspect_final_files(path, image_id, diff_ids):
    """Return full path/digest inventory after verifying the pinned config and layer bytes."""
    verified = inspect_archive(path, image_id, diff_ids)
    state: dict[str, dict[str, str | int]] = {}
    with tarfile.open(path, mode="r:") as archive:
        manifest_file = archive.extractfile("manifest.json")
        if manifest_file is None:
            raise ValueError("S1FinalManifestInvalid")
        manifest = json.load(manifest_file)[0]
        for layer_name in manifest["Layers"]:
            layer = archive.extractfile(layer_name)
            if layer is None:
                raise ValueError("S1FinalLayerMissing")
            _fold_layer(state, layer)
    inventory = {name: state[name] for name in sorted(state)}
    raw = json.dumps(inventory, sort_keys=True, separators=(",", ":")).encode()
    counts = {
        kind: sum(row["type"] == kind for row in inventory.values())
        for kind in ("file", "directory", "symlink", "hardlink")
    }
    return {
        "image_id": image_id,
        "layers_verified": len(verified["layers"]),
        "final_entries": len(inventory),
        "entry_types": counts,
        "inventory_sha256": hashlib.sha256(raw).hexdigest(),
        "inventory": inventory,
        "inventory_scope": "explicit final layer entries and regular-file content hashes; no ownership, mode, xattrs or package identity",
        "independent_sbom_or_registry_pull_verified": False,
        "install_authorized": False,
    }


def inspect_local_image(image_id, *, runner=subprocess.run):
    if IMAGE_ID.fullmatch(image_id) is None:
        raise ValueError("S1OCIImageIDRequired")
    inspected = runner(
        ["docker", "image", "inspect", image_id, "--format", "{{json .}}"],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if inspected.returncode or len(inspected.stdout) > 1_048_576:
        raise ValueError("S1FinalImageInspectFailed")
    try:
        info = json.loads(inspected.stdout)
    except ValueError as exc:
        raise ValueError("S1FinalImageInspectFailed") from exc
    if (
        not isinstance(info, dict)
        or info.get("Id") != image_id
        or info.get("Os") != "linux"
        or info.get("Architecture") != "amd64"
        or info.get("Config", {}).get("User") != "10001:10001"
        or info.get("Config", {}).get("Entrypoint") != ["/usr/local/bin/gpu-platform-nri-canary"]
        or info.get("RepoDigests") != []
    ):
        raise ValueError("S1FinalImageIdentityMismatch")
    diff_ids = info.get("RootFS", {}).get("Layers", [])
    with tempfile.TemporaryDirectory(prefix="gpu-s1-final-files-", dir="/tmp") as directory:
        path = Path(directory) / "image.tar"
        saved = runner(
            ["docker", "image", "save", "--output", str(path), image_id],
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
        if saved.returncode or not path.is_file():
            raise ValueError("S1FinalImageSaveFailed")
        result = inspect_final_files(path, image_id, diff_ids)
    result["architecture"] = info["Architecture"]
    return result


def write_inventory(path, inventory):
    """Write the full canonical inventory to a new private /tmp file only."""
    destination = Path(path)
    if not destination.is_absolute() or not destination.name:
        raise ValueError("S1FinalInventoryOutputInvalid")
    try:
        parent = destination.parent.resolve(strict=True)
        info = os.lstat(destination.parent)
    except OSError as exc:
        raise ValueError("S1FinalInventoryOutputInvalid") from exc
    if (
        not parent.is_relative_to("/tmp")
        or parent == Path("/tmp")
        or not stat.S_ISDIR(info.st_mode)
        or info.st_uid != os.geteuid()
        or info.st_mode & 0o077
    ):
        raise ValueError("S1FinalInventoryOutputInvalid")
    raw = json.dumps(inventory, sort_keys=True, separators=(",", ":")).encode()
    descriptor = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(descriptor, "wb") as output:
            output.write(raw)
            output.flush()
            os.fsync(output.fileno())
    except BaseException:
        destination.unlink(missing_ok=True)
        raise
    return hashlib.sha256(raw).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Pinned local S1 final file inventory, not SBOM")
    parser.add_argument("--image-id", required=True)
    parser.add_argument("--inventory-output", help="new private file under /tmp; never overwrite")
    args = parser.parse_args(argv)
    result = inspect_local_image(args.image_id)
    if args.inventory_output:
        if (
            write_inventory(args.inventory_output, result["inventory"])
            != result["inventory_sha256"]
        ):
            raise ValueError("S1FinalInventoryOutputMismatch")
    del result["inventory"]
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
