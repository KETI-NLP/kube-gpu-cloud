"""Synthetic Docker-save archives prove local byte coverage, never registry/SBOM authority."""

import io
import json
import tarfile
from hashlib import sha256

import pytest

from scripts import inspect_nri_s1_oci_layers as image


def _entry(archive, name, raw):
    info = tarfile.TarInfo(name)
    info.size = len(raw)
    archive.addfile(info, io.BytesIO(raw))


def archive_fixture(tmp_path, *, config=None, layer=None, layer_name="layer.tar"):
    if layer is None:
        stream = io.BytesIO()
        with tarfile.open(fileobj=stream, mode="w:") as output:
            _entry(output, "usr/bin/tool", b"binary")
            _entry(output, "usr/share/.wh.old", b"")
        layer = stream.getvalue()
    diff_id = "sha256:" + sha256(layer).hexdigest()
    if config is None:
        config = json.dumps({"rootfs": {"diff_ids": [diff_id]}}).encode()
    image_id = "sha256:" + sha256(config).hexdigest()
    path = tmp_path / "image.tar"
    manifest = [{"Config": "config.json", "Layers": [layer_name], "RepoTags": []}]
    with tarfile.open(path, "w:") as output:
        _entry(output, "manifest.json", json.dumps(manifest).encode())
        _entry(output, "config.json", config)
        _entry(output, layer_name, layer)
    return path, image_id, diff_id


def test_full_local_layer_bytes_match_without_sbom_or_registry_claim(tmp_path):
    path, image_id, diff_id = archive_fixture(tmp_path)
    report = image.inspect_archive(path, image_id, [diff_id])
    assert report["all_layer_bytes_and_config_hash_matched"] is True
    assert report["layers"] == [
        {
            "diff_id": diff_id,
            "bytes": 10240,
            "members": 2,
            "regular": 1,
            "directory": 0,
            "link": 0,
            "special": 0,
            "whiteout": 1,
        }
    ]
    assert report["registry_pull_verified"] is False
    assert report["vulnerability_or_license_reviewed"] is False
    assert report["install_authorized"] is False


def test_config_hash_mismatch_rejected(tmp_path):
    path, _, diff_id = archive_fixture(tmp_path)
    with pytest.raises(ValueError, match="S1OCIConfigIDMismatch"):
        image.inspect_archive(path, "sha256:" + "a" * 64, [diff_id])


def test_layer_hash_mismatch_rejected(tmp_path):
    fake = "sha256:" + "a" * 64
    config = json.dumps({"rootfs": {"diff_ids": [fake]}}).encode()
    path, image_id, _ = archive_fixture(tmp_path, config=config)
    with pytest.raises(ValueError, match="S1OCILayerDiffIDMismatch"):
        image.inspect_archive(path, image_id, [fake])


def test_config_rootfs_diffid_mismatch_rejected(tmp_path):
    config = json.dumps({"rootfs": {"diff_ids": ["sha256:" + "a" * 64]}}).encode()
    path, image_id, diff_id = archive_fixture(tmp_path, config=config)
    with pytest.raises(ValueError, match="S1OCIConfigRootFSMismatch"):
        image.inspect_archive(path, image_id, [diff_id])


@pytest.mark.parametrize("layer_name", ["../escape.tar", "/absolute.tar"])
def test_archive_path_not_extracted_or_accepted(tmp_path, layer_name):
    path, image_id, diff_id = archive_fixture(tmp_path, layer_name=layer_name)
    with pytest.raises(ValueError, match="S1OCIArchivePathInvalid"):
        image.inspect_archive(path, image_id, [diff_id])


def test_layer_count_drift_rejected(tmp_path):
    path, image_id, diff_id = archive_fixture(tmp_path)
    with pytest.raises(ValueError, match="S1OCIArchiveManifestInvalid"):
        image.inspect_archive(path, image_id, [diff_id, diff_id])


def test_duplicate_archive_member_rejected(tmp_path):
    path, image_id, diff_id = archive_fixture(tmp_path)
    with tarfile.open(path, "a:") as output:
        _entry(output, "manifest.json", b"[]")
    with pytest.raises(ValueError, match="S1OCIArchiveMemberDuplicate"):
        image.inspect_archive(path, image_id, [diff_id])
