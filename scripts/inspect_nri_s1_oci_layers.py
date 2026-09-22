"""Hash every byte of a pinned local Docker-save image; not an SBOM or registry proof."""

import argparse
import hashlib
import json
import re
import subprocess
import tarfile
import tempfile
from pathlib import Path, PurePosixPath

IMAGE_ID = re.compile(r"sha256:[a-f0-9]{64}\Z")
MAX_ARCHIVE_BYTES = 1_073_741_824
MAX_LAYER_BYTES = 536_870_912
MAX_LAYER_MEMBERS = 2_000_000


def _digest_stream(stream):
    head = hashlib.sha256()
    while chunk := stream.read(1024 * 1024):
        head.update(chunk)
    return "sha256:" + head.hexdigest()


def _member(archive, name):
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or name != str(path):
        raise ValueError("S1OCIArchivePathInvalid")
    try:
        member = archive.getmember(name)
    except KeyError as exc:
        raise ValueError("S1OCIArchiveMemberMissing") from exc
    if not member.isfile():
        raise ValueError("S1OCIArchiveMemberInvalid")
    return member


def inspect_archive(path, expected_image_id, expected_diff_ids):
    """Verify config hash and all layer diffIDs, counting nested tar members without extracting."""
    if IMAGE_ID.fullmatch(expected_image_id) is None or not expected_diff_ids:
        raise ValueError("S1OCIImageIDRequired")
    if any(IMAGE_ID.fullmatch(value) is None for value in expected_diff_ids):
        raise ValueError("S1OCIDiffIDInvalid")
    if Path(path).stat().st_size > MAX_ARCHIVE_BYTES:
        raise ValueError("S1OCIArchiveTooLarge")
    with tarfile.open(path, mode="r:") as archive:
        members = archive.getmembers()
        if len({member.name for member in members}) != len(members):
            raise ValueError("S1OCIArchiveMemberDuplicate")
        manifest_member = _member(archive, "manifest.json")
        if manifest_member.size > 1_048_576:
            raise ValueError("S1OCIArchiveManifestInvalid")
        manifest_file = archive.extractfile(manifest_member)
        if manifest_file is None:
            raise ValueError("S1OCIArchiveMemberInvalid")
        manifest = json.load(manifest_file)
        if type(manifest) is not list or len(manifest) != 1:
            raise ValueError("S1OCIArchiveManifestInvalid")
        item = manifest[0]
        if type(item) is not dict or type(item.get("Layers")) is not list:
            raise ValueError("S1OCIArchiveManifestInvalid")
        layers = item["Layers"]
        if (
            len(layers) != len(expected_diff_ids)
            or len(set(layers)) != len(layers)
            or type(item.get("Config")) is not str
            or any(type(name) is not str for name in layers)
        ):
            raise ValueError("S1OCIArchiveManifestInvalid")
        config_member = _member(archive, item["Config"])
        if config_member.size > 4_194_304:
            raise ValueError("S1OCIConfigIDMismatch")
        config_file = archive.extractfile(config_member)
        if config_file is None:
            raise ValueError("S1OCIConfigIDMismatch")
        config = config_file.read()
        if "sha256:" + hashlib.sha256(config).hexdigest() != expected_image_id:
            raise ValueError("S1OCIConfigIDMismatch")
        try:
            rootfs = json.loads(config)["rootfs"]
        except (ValueError, KeyError, TypeError) as exc:
            raise ValueError("S1OCIConfigRootFSMismatch") from exc
        if rootfs.get("diff_ids") != expected_diff_ids:
            raise ValueError("S1OCIConfigRootFSMismatch")
        summaries = []
        for name, expected in zip(layers, expected_diff_ids, strict=True):
            member = _member(archive, name)
            if member.size > MAX_LAYER_BYTES:
                raise ValueError("S1OCILayerTooLarge")
            raw = archive.extractfile(member)
            if raw is None or _digest_stream(raw) != expected:
                raise ValueError("S1OCILayerDiffIDMismatch")
            nested = archive.extractfile(member)
            if nested is None:
                raise ValueError("S1OCIArchiveMemberInvalid")
            counts = {"regular": 0, "directory": 0, "link": 0, "special": 0, "whiteout": 0}
            count = 0
            with tarfile.open(fileobj=nested, mode="r|*") as layer:
                for entry in layer:
                    count += 1
                    if count > MAX_LAYER_MEMBERS:
                        raise ValueError("S1OCILayerMemberLimit")
                    path = PurePosixPath(entry.name)
                    if path.is_absolute() or ".." in path.parts:
                        raise ValueError("S1OCILayerPathInvalid")
                    if path.name.startswith(".wh."):
                        counts["whiteout"] += 1
                    elif entry.isfile():
                        counts["regular"] += 1
                    elif entry.isdir():
                        counts["directory"] += 1
                    elif entry.issym() or entry.islnk():
                        counts["link"] += 1
                    else:
                        counts["special"] += 1
            summaries.append(
                {"diff_id": expected, "bytes": member.size, "members": count, **counts}
            )
    return {
        "image_id": expected_image_id,
        "layers": summaries,
        "all_layer_bytes_and_config_hash_matched": True,
        "inventory_scope": "complete local docker-save layer bytes and member counts; not installed filesystem or OCI/OS SBOM",
        "registry_pull_verified": False,
        "vulnerability_or_license_reviewed": False,
        "install_authorized": False,
    }


def inspect_local_image(image_id, *, runner=subprocess.run):
    if IMAGE_ID.fullmatch(image_id) is None:
        raise ValueError("S1OCIImageIDRequired")
    result = runner(
        ["docker", "image", "inspect", image_id, "--format", "{{json .}}"],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    if result.returncode or len(result.stdout) > 1_048_576:
        raise ValueError("S1OCIInspectFailed")
    info = json.loads(result.stdout)
    if (
        info.get("Id") != image_id
        or info.get("Os") != "linux"
        or info.get("Architecture") not in {"amd64", "arm64"}
        or info.get("Config", {}).get("User") != "10001:10001"
        or info.get("Config", {}).get("Entrypoint") != ["/usr/local/bin/gpu-platform-nri-canary"]
        or info.get("RepoDigests") != []
    ):
        raise ValueError("S1OCIImageIdentityMismatch")
    diff_ids = info.get("RootFS", {}).get("Layers", [])
    with tempfile.TemporaryDirectory(prefix="gpu-s1-oci-", dir="/tmp") as directory:
        path = Path(directory) / "image.tar"
        saved = runner(
            ["docker", "image", "save", "--output", str(path), image_id],
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
        if saved.returncode or not path.is_file():
            raise ValueError("S1OCISaveFailed")
        report = inspect_archive(path, image_id, diff_ids)
    report["architecture"] = info["Architecture"]
    report["repo_digests_recorded"] = []
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Hash pinned local S1 OCI layers without SBOM claim"
    )
    parser.add_argument("--image-id", required=True)
    args = parser.parse_args(argv)
    print(json.dumps(inspect_local_image(args.image_id), sort_keys=True))


if __name__ == "__main__":
    main()
