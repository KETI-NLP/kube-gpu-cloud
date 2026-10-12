"""LOCAL filesystem fixtures only; never host or runtime authority."""

import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest

from scripts import prepare_nri_s1_journal_root as root


def fixture(tmp_path, monkeypatch):
    parent = tmp_path / "parent"
    parent.mkdir(mode=0o755)
    parent.chmod(0o755)
    boot = tmp_path / "boot"
    value = str(uuid4())
    boot.write_text(value + "\n")
    monkeypatch.setattr(root, "PARENT", parent)
    monkeypatch.setattr(root, "BOOT", boot)
    return parent, boot, value, root.pin(parent.stat())


def test_exact_missing_parent_is_created_without_source_socket_or_authority(tmp_path, monkeypatch):
    parent, _, boot, pin = fixture(tmp_path, monkeypatch)
    result = root.prepare(pin, boot)
    assert result["created"] == root.pin((parent / root.LEAF).stat())
    assert result["created"]["mode"] == 0o40755 and list((parent / root.LEAF).iterdir()) == []
    assert not any(
        result[k]
        for k in (
            "existing_directory_adopted",
            "source_created",
            "socket_connected_or_leased",
            "allocation_fence_release_or_accounting_authority",
        )
    )


@pytest.mark.parametrize("kind", ["directory", "symlink", "file"])
def test_existing_or_partial_leaf_is_never_adopted_repaired_or_deleted(tmp_path, monkeypatch, kind):
    parent, _, boot, pin = fixture(tmp_path, monkeypatch)
    leaf = parent / root.LEAF
    if kind == "directory":
        leaf.mkdir(mode=0o700)
    elif kind == "symlink":
        leaf.symlink_to(tmp_path / "missing")
    else:
        leaf.write_bytes(b"partial")
    before = leaf.lstat()
    with pytest.raises(FileExistsError):
        root.prepare(pin, boot)
    assert leaf.lstat() == before


@pytest.mark.parametrize("kind", ["boot", "inode", "owner", "mode", "extra", "bool"])
def test_prior_boot_parent_pin_or_shape_drift_refuses_before_creation(tmp_path, monkeypatch, kind):
    parent, actual_boot, boot, pin = fixture(tmp_path, monkeypatch)
    if kind == "boot":
        actual_boot.write_text(str(uuid4()))
    elif kind == "extra":
        pin["extra"] = 0
    elif kind == "bool":
        pin["device"] = True
    else:
        pin[kind] += 1
    with pytest.raises(ValueError):
        root.prepare(pin, boot)
    assert list(parent.iterdir()) == []


def test_concurrent_creators_have_one_winner_and_no_adoption(tmp_path, monkeypatch):
    parent, _, boot, pin = fixture(tmp_path, monkeypatch)

    def create():
        try:
            return root.prepare(pin, boot)
        except FileExistsError:
            return None

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: create(), range(2)))
    assert len([v for v in results if v]) == 1
    assert root.pin((parent / root.LEAF).stat())["mode"] == 0o40755


def test_post_creation_boot_loss_preserves_uncertain_bytes_and_refuses_restart(
    tmp_path, monkeypatch
):
    parent, actual_boot, boot, pin = fixture(tmp_path, monkeypatch)
    original = os.fsync

    def fsync(fd):
        original(fd)
        actual_boot.write_text(str(uuid4()))

    monkeypatch.setattr(root.os, "fsync", fsync)
    with pytest.raises(ValueError):
        root.prepare(pin, boot)
    leaf = parent / root.LEAF
    assert leaf.is_dir()
    monkeypatch.setattr(root.os, "fsync", original)
    actual_boot.write_text(boot)
    with pytest.raises(FileExistsError):
        root.prepare(pin, boot)
    assert leaf.is_dir()
