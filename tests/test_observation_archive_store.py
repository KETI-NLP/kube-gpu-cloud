import hashlib
import os
from concurrent.futures import ThreadPoolExecutor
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
