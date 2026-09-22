"""Synthetic layer folding cannot be upgraded to registry or independent SBOM proof."""

import io
import json
import os
import tarfile
from hashlib import sha256

import pytest

from scripts import inspect_nri_s1_final_files as files


def _entry(archive, name, *, data=b"", kind="file", target=""):
    member = tarfile.TarInfo(name)
    member.type = {
        "file": tarfile.REGTYPE,
        "directory": tarfile.DIRTYPE,
        "symlink": tarfile.SYMTYPE,
        "hardlink": tarfile.LNKTYPE,
        "fifo": tarfile.FIFOTYPE,
    }[kind]
    member.linkname = target
    member.size = len(data) if kind == "file" else 0
    archive.addfile(member, io.BytesIO(data) if kind == "file" else None)


def fixture(tmp_path, layers):
    layer_bytes = []
    for entries in layers:
        stream = io.BytesIO()
        with tarfile.open(fileobj=stream, mode="w:") as archive:
            for spec in entries:
                _entry(archive, *spec[:1], **spec[1])
        layer_bytes.append(stream.getvalue())
    diff_ids = ["sha256:" + sha256(raw).hexdigest() for raw in layer_bytes]
    config = json.dumps({"rootfs": {"diff_ids": diff_ids}}).encode()
    image_id = "sha256:" + sha256(config).hexdigest()
    path = tmp_path / "image.tar"
    with tarfile.open(path, "w:") as archive:
        _entry(
            archive,
            "manifest.json",
            data=json.dumps(
                [
                    {
                        "Config": "config.json",
                        "Layers": [f"{i}/layer.tar" for i in range(len(layers))],
                    }
                ]
            ).encode(),
        )
        _entry(archive, "config.json", data=config)
        for index, raw in enumerate(layer_bytes):
            _entry(archive, f"{index}/layer.tar", data=raw)
    return path, image_id, diff_ids


def test_whiteout_and_opaque_hide_lower_only_independent_of_tar_order(tmp_path):
    path, image_id, diff_ids = fixture(
        tmp_path,
        [
            [
                ("a", {"kind": "directory"}),
                ("a/old", {"data": b"old"}),
                ("a/keep", {"data": b"keep"}),
                ("gone", {"data": b"gone"}),
            ],
            [
                ("a/new", {"data": b"new"}),
                ("a/.wh..wh..opq", {}),
                (".wh.gone", {}),
                ("same", {"data": b"same"}),
                (".wh.same", {}),
            ],
        ],
    )
    result = files.inspect_final_files(path, image_id, diff_ids)
    assert set(result["inventory"]) == {"a", "a/new", "same"}
    assert result["inventory"]["a/new"]["sha256"] == "sha256:" + sha256(b"new").hexdigest()
    assert result["independent_sbom_or_registry_pull_verified"] is False
    assert result["install_authorized"] is False


def test_hardlink_content_is_pinned_when_later_target_changes(tmp_path):
    path, image_id, diff_ids = fixture(
        tmp_path,
        [
            [
                ("target", {"data": b"old"}),
                ("alias", {"kind": "hardlink", "target": "target"}),
                ("sym", {"kind": "symlink", "target": "target"}),
            ],
            [("target", {"data": b"new"})],
        ],
    )
    inventory = files.inspect_final_files(path, image_id, diff_ids)["inventory"]
    assert inventory["alias"]["sha256"] == "sha256:" + sha256(b"old").hexdigest()
    assert inventory["target"]["sha256"] == "sha256:" + sha256(b"new").hexdigest()
    assert inventory["sym"] == {"type": "symlink", "target": "target"}


@pytest.mark.parametrize(
    "entries,reason",
    [
        ([("../escape", {"data": b"x"})], "S1OCILayerPathInvalid"),
        ([(".wh.gone", {"data": b"not-empty"})], "S1FinalWhiteoutInvalid"),
        ([(".wh.", {})], "S1FinalWhiteoutInvalid"),
        ([("dup", {"data": b"a"}), ("dup", {"data": b"b"})], "S1FinalLayerPathDuplicate"),
        (
            [("link", {"kind": "symlink", "target": "target"}), ("link/child", {"data": b"x"})],
            "S1FinalFileParentInvalid",
        ),
        ([("alias", {"kind": "hardlink", "target": "missing"})], "S1FinalHardlinkInvalid"),
        ([("device", {"kind": "fifo"})], "S1FinalFileTypeUnsupported"),
    ],
)
def test_invalid_layer_fails_closed(tmp_path, entries, reason):
    path, image_id, diff_ids = fixture(tmp_path, [entries])
    with pytest.raises(ValueError, match=reason):
        files.inspect_final_files(path, image_id, diff_ids)


def test_pinned_layer_byte_mismatch_rejected_before_folding(tmp_path):
    path, image_id, diff_ids = fixture(tmp_path, [[("file", {"data": b"content"})]])
    with pytest.raises(ValueError, match="S1OCIConfigRootFSMismatch"):
        files.inspect_final_files(path, image_id, ["sha256:" + "a" * 64])


def test_later_parent_replacement_removes_earlier_child(tmp_path):
    path, image_id, diff_ids = fixture(
        tmp_path,
        [[("link/child", {"data": b"x"}), ("link", {"kind": "symlink", "target": "target"})]],
    )
    assert files.inspect_final_files(path, image_id, diff_ids)["inventory"] == {
        "link": {"type": "symlink", "target": "target"}
    }


def test_private_inventory_output_is_canonical_and_never_overwrites(tmp_path):
    destination = tmp_path / "inventory.json"
    inventory = {"file": {"type": "file", "bytes": 1, "sha256": "sha256:test"}}
    digest = files.write_inventory(destination, inventory)
    assert sha256(destination.read_bytes()).hexdigest() == digest
    assert json.loads(destination.read_text()) == inventory
    assert os.stat(destination).st_mode & 0o777 == 0o600
    with pytest.raises(FileExistsError):
        files.write_inventory(destination, {"other": {"type": "directory"}})
    assert json.loads(destination.read_text()) == inventory


def test_inventory_output_rejects_paths_outside_tmp(tmp_path):
    with pytest.raises(ValueError, match="S1FinalInventoryOutputInvalid"):
        files.write_inventory("relative.json", {})
    with pytest.raises(ValueError, match="S1FinalInventoryOutputInvalid"):
        files.write_inventory("/var/tmp/inventory.json", {})
    public = tmp_path / "public"
    public.mkdir(mode=0o755)
    with pytest.raises(ValueError, match="S1FinalInventoryOutputInvalid"):
        files.write_inventory(public / "inventory.json", {})
