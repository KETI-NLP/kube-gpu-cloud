import hashlib
import io
import os
from types import SimpleNamespace

import pytest

from scripts import probe_runtime_pre_reservation_inputs as module


@pytest.fixture
def leaf(tmp_path):
    path = tmp_path / "original"
    path.write_bytes(b"original immutable input")
    path.chmod(0o600)
    return path


def capture(path, **kw):
    return module.capture_file(path, owner=os.getuid(), **kw)


def test_complete_read_and_closed_original_FD(leaf, monkeypatch):
    close = os.close
    closed = []

    def tracked(fd):
        closed.append(fd)
        close(fd)

    monkeypatch.setattr(module.os, "close", tracked)
    row = capture(leaf)
    assert row["sha256"] == hashlib.sha256(leaf.read_bytes()).hexdigest()
    assert row["inode"] == leaf.stat().st_ino and row["bytes"] == leaf.stat().st_size
    assert len(closed) > 1
    for fd in closed:
        with pytest.raises(OSError):
            os.fstat(fd)


def test_access_time_only_change_is_not_content_change(leaf, monkeypatch):
    fstat = os.fstat
    calls = []

    def changed(fd):
        st = fstat(fd)
        values = {name: getattr(st, name) for name in dir(st) if name.startswith("st_")}
        values["st_atime_ns"] += len(calls) + 1
        values["st_atime"] += len(calls) + 1
        calls.append(values)
        return SimpleNamespace(**values)

    monkeypatch.setattr(module.os, "fstat", changed)
    assert capture(leaf)["sha256"] == hashlib.sha256(leaf.read_bytes()).hexdigest()
    assert calls[0]["st_atime_ns"] != calls[1]["st_atime_ns"]


@pytest.mark.parametrize("mutation", ["content", "metadata", "replace", "unlink", "symlink"])
def test_original_content_or_path_race_rejected(leaf, monkeypatch, mutation):
    read = os.read
    attempted = False

    def raced(fd, count):
        nonlocal attempted
        part = read(fd, count)
        if not attempted:
            attempted = True
            if mutation == "content":
                leaf.write_bytes(b"different original bytes")
            elif mutation == "metadata":
                leaf.chmod(0o640)
            elif mutation == "replace":
                other = leaf.with_name("replacement")
                other.write_bytes(leaf.read_bytes())
                other.chmod(0o600)
                os.replace(other, leaf)
            elif mutation == "unlink":
                leaf.unlink()
            else:
                old = leaf.with_name("old")
                leaf.rename(old)
                leaf.symlink_to(old)
        return part

    monkeypatch.setattr(module.os, "read", raced)
    with pytest.raises((ValueError, FileNotFoundError)):
        capture(leaf)
    assert attempted


@pytest.mark.parametrize(
    "mutation", ["empty", "oversize", "writable", "setid", "hardlink", "symlink", "owner"]
)
def test_file_policy_rejects_before_content_acceptance(leaf, mutation):
    kw = {}
    if mutation == "empty":
        leaf.write_bytes(b"")
    elif mutation == "oversize":
        kw["maximum"] = 1
    elif mutation == "writable":
        leaf.chmod(0o622)
    elif mutation == "setid":
        leaf.chmod(0o4600)
    elif mutation == "hardlink":
        os.link(leaf, leaf.with_name("alias"))
    elif mutation == "symlink":
        target = leaf.with_name("target")
        leaf.rename(target)
        leaf.symlink_to(target)
    else:
        with pytest.raises(ValueError):
            module.capture_file(leaf, owner=os.getuid() + 1)
        return
    with pytest.raises((ValueError, OSError)):
        capture(leaf, **kw)


@pytest.mark.parametrize("maximum", [True, 0, -1, 128 * 1024**2 + 1])
def test_invalid_bound_is_not_reader_policy(leaf, maximum):
    with pytest.raises(ValueError):
        capture(leaf, maximum=maximum)


def test_parent_symlink_cannot_rebase_original_read(leaf):
    alias = leaf.parent / "alias-directory"
    alias.symlink_to(leaf.parent, target_is_directory=True)
    with pytest.raises((ValueError, OSError)):
        capture(alias / leaf.name)


@pytest.mark.parametrize(
    "value",
    [
        {},
        {"credential": "must-not-appear"},
        {
            "prefix": "/tmp/pilot",
            "manifest_sha256": "a" * 64,
            "boot_id": "9758d236-4d56-4166-a689-39c9b4e8f1f4",
        },
    ],
)
def test_host_input_contract_rejected_without_authority(value):
    with pytest.raises(ValueError):
        module.capture(value)


@pytest.mark.parametrize(
    "raw", [b"", b"{" * 4097, b'{"credential":"do-not-emit"}', b'{"prefix":"one","prefix":"two"}']
)
def test_cli_failure_is_bounded_and_secret_free(raw, monkeypatch, capsys):
    monkeypatch.setattr(module.sys, "stdin", SimpleNamespace(buffer=io.BytesIO(raw)))
    assert module.main() == 1
    assert capsys.readouterr().out == '{"error": "PreReservationInputsRejected"}\n'
