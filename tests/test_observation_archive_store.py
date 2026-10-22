import hashlib
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from uuid import uuid4

import pytest
from gpu_platform.adapters.observation_archive_store import LocalObservationArchive


def test_store_atomic_dedup_restart_and_identity(tmp_path):
    root = tmp_path / "archive"
    ident = str(uuid4())
    s = LocalObservationArchive(root, ident)
    data = b"immutable observation archive"
    with ThreadPoolExecutor(max_workers=12) as pool:
        keys = list(pool.map(lambda _: s.put(data), range(20)))
    assert set(keys) == {hashlib.sha256(data).hexdigest()}
    assert LocalObservationArchive(root, ident).get(keys[0]) == data
    assert len(list(root.iterdir())) == 2
    assert root.stat().st_mode & 0o777 == 0o700
    assert (root / keys[0]).stat().st_mode & 0o777 == 0o600
    with pytest.raises(ValueError, match="Identity"):
        LocalObservationArchive(root, str(uuid4()))


def test_read_only_open_get_and_put_never_initialize_or_write(tmp_path, monkeypatch):
    ident = str(uuid4())
    source = LocalObservationArchive(tmp_path / "archive", ident)
    key = source.put(b"retained")
    before = {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in source.root.iterdir()}
    with monkeypatch.context() as patch:

        def no_write(*args, **kwargs):
            pytest.fail("read-only open/get must not write")

        patch.setattr(Path, "mkdir", no_write)
        patch.setattr(os, "fsync", no_write)
        reader = LocalObservationArchive(source.root, ident, read_only=True)
        assert reader.get(key) == b"retained"
        with pytest.raises(ValueError, match="ArchiveReadOnly"):
            reader.put(b"new")
    assert before == {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in source.root.iterdir()}


@pytest.mark.parametrize("kind", ["root", "marker", "identity"])
def test_read_only_open_never_creates_or_repairs_missing_identity(tmp_path, kind):
    ident = str(uuid4())
    root = tmp_path / "archive"
    if kind != "root":
        LocalObservationArchive(root, ident)
        if kind == "marker":
            (root / "store-id").unlink()
        else:
            ident = str(uuid4())
    before = sorted(p.name for p in root.iterdir()) if root.exists() else None
    with pytest.raises((OSError, ValueError)):
        LocalObservationArchive(root, ident, read_only=True)
    assert before == (sorted(p.name for p in root.iterdir()) if root.exists() else None)


@pytest.mark.parametrize("value", [None, 1, "true"])
def test_read_only_flag_is_explicit_before_any_filesystem_IO(tmp_path, value):
    with pytest.raises(ValueError, match="ArchiveReadOnlyFlagInvalid"):
        LocalObservationArchive(tmp_path / "absent", str(uuid4()), read_only=value)
    assert not (tmp_path / "absent").exists()


@pytest.mark.parametrize(
    "fault",
    [
        "root-link",
        "parent-link",
        "file-link",
        "public-root",
        "public-file",
        "digest",
        "missing",
        "traversal",
        "oversize",
        "fifo",
    ],
)
def test_store_rejects_unsafe_or_unverified_objects(tmp_path, fault):
    root = tmp_path / "archive"
    ident = str(uuid4())
    s = LocalObservationArchive(root, ident)
    key = s.put(b"original")
    path = root / key
    if fault in ("root-link", "parent-link"):
        link = tmp_path / "link"
        link.symlink_to(root, target_is_directory=True)
        with pytest.raises(ValueError, match="Symlink"):
            LocalObservationArchive(link if fault == "root-link" else link / "child", ident)
        assert not (root / "child").exists()
        return
    if fault == "public-root":
        root.chmod(0o755)
    if fault == "public-file":
        path.chmod(0o644)
    if fault == "digest":
        path.write_bytes(b"changed")
    if fault == "missing":
        path.unlink()
    if fault == "traversal":
        key = "../store-id"
    if fault == "oversize":
        path.write_bytes(b"x" * 131073)
    if fault == "file-link":
        path.unlink()
        path.symlink_to(root / "store-id")
    if fault == "fifo":
        path.unlink()
        os.mkfifo(path, 0o600)
    with pytest.raises((OSError, ValueError)):
        s.get(key)


def test_existing_bad_content_is_never_overwritten(tmp_path):
    s = LocalObservationArchive(tmp_path / "archive", str(uuid4()))
    key = s.put(b"original")
    (s.root / key).write_bytes(b"corrupt")
    with pytest.raises(ValueError):
        s.put(b"original")
    assert (s.root / key).read_bytes() == b"corrupt"
    with pytest.raises(ValueError):
        s.put(b"x" * 131073)
    assert not list(s.root.glob(".pending-*"))


@pytest.mark.parametrize("same_identity", [True, False])
def test_missing_identity_never_relabels_retained_objects(tmp_path, same_identity):
    ident = str(uuid4())
    store = LocalObservationArchive(tmp_path / "archive", ident)
    key = store.put(b"retained bytes")
    (store.root / "store-id").unlink()
    before = {p.name: p.read_bytes() for p in store.root.iterdir()}
    with pytest.raises(ValueError, match="ArchiveStoreIdentityMissing"):
        LocalObservationArchive(store.root, ident if same_identity else str(uuid4()))
    assert {p.name: p.read_bytes() for p in store.root.iterdir()} == before
    assert (store.root / key).read_bytes() == b"retained bytes"


def test_orphaned_pending_file_without_identity_is_quarantined(tmp_path):
    root = tmp_path / "archive"
    root.mkdir(mode=0o700)
    (root / ".pending-forensic").write_bytes(b"partial")
    with pytest.raises(ValueError, match="ArchiveStoreIdentityMissing"):
        LocalObservationArchive(root, str(uuid4()))
    assert sorted(p.name for p in root.iterdir()) == [".pending-forensic"]


@pytest.mark.parametrize("phase", ["file-fsync", "link", "directory-fsync"])
def test_failed_durability_step_reopens_without_overwrite_or_false_success(
    tmp_path, monkeypatch, phase
):
    ident = str(uuid4())
    root = tmp_path / "archive"
    store = LocalObservationArchive(root, ident)
    content = b"bounded immutable archive bytes"
    key = hashlib.sha256(content).hexdigest()

    def disk_full(*_args, **_kwargs):
        raise OSError(28, "synthetic ENOSPC")

    with monkeypatch.context() as patch:
        if phase == "file-fsync":
            patch.setattr(os, "fsync", disk_full)
        elif phase == "link":
            patch.setattr(os, "link", disk_full)
        else:
            patch.setattr(store, "_sync_directory", disk_full)
        with pytest.raises(OSError):
            store.put(content)
    linked = (root / key).exists()
    assert linked == (phase == "directory-fsync")
    inode = (root / key).stat().st_ino if linked else None
    assert not list(root.glob(".pending-*"))
    reopened = LocalObservationArchive(root, ident)
    assert reopened.put(content) == key
    assert reopened.get(key) == content
    if inode is not None:
        assert (root / key).stat().st_ino == inode
    assert sorted(p.name for p in root.iterdir()) == [key, "store-id"]
