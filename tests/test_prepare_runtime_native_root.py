"""Local filesystem fixtures; missing/empty roots never allocation authority."""

import hashlib
import os
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest

from scripts import prepare_runtime_native_root as root


def fixture(tmp_path, monkeypatch):
    prefix = tmp_path / "runtime-pilot-fixture"
    prefix.mkdir(mode=0o700)
    parent = prefix / "state"
    parent.mkdir(mode=0o700)
    raw = b'{"fixture_only":true}'
    (prefix / "manifest.json").write_bytes(raw)
    (prefix / "manifest.json").chmod(0o600)
    boot = tmp_path / "boot"
    boot_id = str(uuid4())
    boot.write_text(boot_id)
    monkeypatch.setattr(root, "PLATFORM", tmp_path)
    monkeypatch.setattr(root, "BOOT", boot)
    return prefix, parent, boot, boot_id, hashlib.sha256(raw).hexdigest(), root.pin(parent.stat())


def test_first_empty_root_is_private_and_has_no_runtime_or_authority(tmp_path, monkeypatch):
    prefix, parent, _, boot, sha, pin = fixture(tmp_path, monkeypatch)
    result = root.prepare(prefix, sha, pin, boot)
    leaf = parent / root.LEAF
    assert result["created"] == root.pin(leaf.stat())
    assert result["created"]["mode"] == 0o40700 and not list(leaf.iterdir())
    assert not any(
        result[k]
        for k in (
            "existing_or_partial_directory_adopted",
            "runtime_started",
            "source_key_or_epoch_changed",
            "allocation_fence_release_accounting_authority",
        )
    )


@pytest.mark.parametrize("kind", ["empty", "partial", "symlink", "file"])
def test_existing_leaf_or_lost_response_never_recreates_or_adopts(tmp_path, monkeypatch, kind):
    prefix, parent, _, boot, sha, pin = fixture(tmp_path, monkeypatch)
    leaf = parent / root.LEAF
    if kind in {"empty", "partial"}:
        leaf.mkdir(mode=0o700)
        if kind == "partial":
            (leaf / "original").write_bytes(b"preserve")
    elif kind == "symlink":
        leaf.symlink_to(tmp_path / "missing")
    else:
        leaf.write_bytes(b"preserve")
    before = leaf.lstat()
    with pytest.raises(FileExistsError):
        root.prepare(prefix, sha, pin, boot)
    assert leaf.lstat() == before


@pytest.mark.parametrize(
    "kind", ["boot", "manifest", "inode", "owner", "group", "mode", "extra", "bool", "prefix"]
)
def test_prior_input_drift_has_no_creation(tmp_path, monkeypatch, kind):
    prefix, parent, actual_boot, boot, sha, pin = fixture(tmp_path, monkeypatch)
    if kind == "boot":
        actual_boot.write_text(str(uuid4()))
    elif kind == "manifest":
        (prefix / "manifest.json").write_bytes(b"changed")
    elif kind == "extra":
        pin["extra"] = 0
    elif kind == "bool":
        pin["inode"] = True
    elif kind == "prefix":
        prefix = tmp_path
    else:
        pin[kind] += 1
    with pytest.raises(ValueError):
        root.prepare(prefix, sha, pin, boot)
    assert not list(parent.iterdir())


def test_concurrent_creation_has_exactly_one_winner(tmp_path, monkeypatch):
    prefix, parent, _, boot, sha, pin = fixture(tmp_path, monkeypatch)

    def create():
        try:
            return root.prepare(prefix, sha, pin, boot)
        except FileExistsError:
            return None

    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda _: create(), range(2)))
    assert sum(result is not None for result in results) == 1
    assert not list((parent / root.LEAF).iterdir())


@pytest.mark.parametrize("kind", ["boot", "manifest", "parent", "fsync"])
def test_post_creation_failure_preserves_original_and_refuses_restart(tmp_path, monkeypatch, kind):
    prefix, parent, actual_boot, boot, sha, pin = fixture(tmp_path, monkeypatch)
    fsync = os.fsync

    def changed(fd):
        fsync(fd)
        if kind == "boot":
            actual_boot.write_text(str(uuid4()))
        elif kind == "manifest":
            (prefix / "manifest.json").write_bytes(b"changed")
        elif kind == "parent":
            parent.chmod(0o750)
        else:
            raise OSError("response-lost-fixture")

    monkeypatch.setattr(root.os, "fsync", changed)
    with pytest.raises((ValueError, OSError)):
        root.prepare(prefix, sha, pin, boot)
    original = (parent / root.LEAF).lstat()
    monkeypatch.setattr(root.os, "fsync", fsync)
    actual_boot.write_text(boot)
    (prefix / "manifest.json").write_bytes(b'{"fixture_only":true}')
    parent.chmod(0o700)
    with pytest.raises(FileExistsError):
        root.prepare(prefix, sha, pin, boot)
    assert (parent / root.LEAF).lstat() == original


def test_symlink_parent_does_not_redirect_creation(tmp_path, monkeypatch):
    prefix, parent, _, boot, sha, pin = fixture(tmp_path, monkeypatch)
    parent.rename(prefix / "original-state")
    parent.symlink_to(prefix / "original-state", target_is_directory=True)
    with pytest.raises((ValueError, OSError)):
        root.prepare(prefix, sha, pin, boot)
    assert not list((prefix / "original-state").iterdir())
