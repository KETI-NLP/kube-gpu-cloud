"""A live temporary PostgreSQL tree can remove entries after enumeration."""

import errno
from pathlib import Path

import pytest

from scripts.isolated_restore_drill import _tree_bytes


def test_live_pg_unlink_after_walk_keeps_remaining_size_and_budget_signal(tmp_path, monkeypatch):
    volatile = tmp_path / "pg_internal.init.123"
    volatile.write_bytes(b"temporary")
    stable = tmp_path / "relation"
    stable.write_bytes(b"persistent relation larger than the test budget")
    original = Path.stat

    def unlink_before_stat(path, *args, **kwargs):
        if path == volatile:
            volatile.unlink()
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "stat", unlink_before_stat)
    measured = _tree_bytes(tmp_path)
    assert measured == len(stable.read_bytes()) and measured > 8


@pytest.mark.parametrize(
    "error", [PermissionError(errno.EACCES, "TEST"), OSError(errno.EIO, "TEST")]
)
def test_unreadable_entry_is_not_accepted_as_zero(tmp_path, monkeypatch, error):
    target = tmp_path / "relation"
    target.write_bytes(b"data")
    original = Path.stat

    def refused(path, *args, **kwargs):
        if path == target:
            raise error
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "stat", refused)
    with pytest.raises(type(error)) as raised:
        _tree_bytes(tmp_path)
    assert raised.value.errno == error.errno


def test_nested_stable_files_are_all_counted(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    (data / "relation").write_bytes(b"relation")
    (tmp_path / "postgres.log").write_bytes(b"log")
    assert _tree_bytes(tmp_path) == len(b"relationlog")
