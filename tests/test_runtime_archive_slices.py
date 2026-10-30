"""Real local FD/pipe bytes; host identity projections below are TEST only."""

import base64
import copy
import hashlib
import io
import json
import os
import stat
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from gpu_platform_agent.journal import ProtocolError
from gpu_platform_evidence import canonical, digest

from scripts import runtime_archive_slices as module


def declared(size=8):
    prefix = "/var/lib/gpu-platform/runtime-pilot-test"
    return dict(
        profile=module.PROFILE,
        prefix=prefix,
        manifest_sha256="a" * 64,
        boot_id=str(uuid4()),
        path=prefix + "/images/approved-user-arm64-89172d8ef9c4.tar",
        pin=dict(
            device=1,
            inode=2,
            owner=0,
            group=0,
            mode=stat.S_IFREG | 0o600,
            size=size,
            links=1,
            mtime_ns=3,
            ctime_ns=4,
        ),
    )


def reply(value, raw=b"contents", offset=0):
    return dict(
        profile=module.PROFILE,
        declaration_sha256=digest(value),
        operation="read",
        offset=offset,
        count=len(raw),
        data_base64=base64.b64encode(raw).decode(),
        sha256=hashlib.sha256(raw).hexdigest(),
        authority=False,
    )


def test_declaration_detaches_and_has_no_execution_authority():
    value = declared()
    result = module.declaration(value)
    value["pin"]["size"] = 9
    assert result["pin"]["size"] == 8
    assert set(result) == set("profile prefix manifest_sha256 boot_id path pin".split())


@pytest.mark.parametrize(
    "field,bad",
    [
        ("profile", "another-profile"),
        ("prefix", "/var/lib/gpu-platform/foreign"),
        ("prefix", "/var/lib/gpu-platform/runtime-pilot-" + "x" * 128),
        ("prefix", "/var/lib/gpu-platform/../runtime-pilot-test"),
        ("path", "/etc/shadow"),
        ("path", "/var/lib/gpu-platform/runtime-pilot-test/images/secret.tar"),
        (
            "path",
            "/var/lib/gpu-platform/runtime-pilot-test/images/approved-user-arm64-AAAAAAAAAAAA.tar",
        ),
        (
            "path",
            "/var/lib/gpu-platform/runtime-pilot-test/images/../approved-user-arm64-89172d8ef9c4.tar",
        ),
        ("manifest_sha256", "wrong"),
        ("boot_id", "wrong"),
        ("authority", True),
        ("extra", "rejected"),
    ],
)
def test_declaration_rejects_ambiguous_or_foreign_paths(field, bad):
    value = declared()
    value[field] = bad
    with pytest.raises(ValueError):
        module.declaration(value)


@pytest.mark.parametrize(
    "field,bad",
    [
        ("device", -1),
        ("inode", 0),
        ("inode", True),
        ("owner", 1000),
        ("group", 1000),
        ("mode", stat.S_IFREG | 0o644),
        ("mode", stat.S_IFLNK | 0o600),
        ("size", 0),
        ("size", 64 * 1024**3 + 1),
        ("links", 2),
        ("mtime_ns", 2**64),
        ("ctime_ns", "4"),
        ("extra", 0),
    ],
)
def test_declaration_requires_closed_original_root_owned_file_pin(field, bad):
    value = declared()
    value["pin"][field] = bad
    with pytest.raises(ValueError):
        module.declaration(value)


@pytest.mark.parametrize(
    "query",
    [
        {},
        {"operation": "other"},
        {"operation": "close", "count": 0},
        {"operation": "read", "offset": -1, "count": 1},
        {"operation": "read", "offset": True, "count": 1},
        {"operation": "read", "offset": 8, "count": 1},
        {"operation": "read", "offset": 0, "count": False},
        {"operation": "read", "offset": 0, "count": 0},
        {"operation": "read", "offset": 7, "count": 2},
        {"operation": "read", "offset": 0, "count": module.MAX_SLICE + 1},
        {"operation": "hash-prefix", "count": -1},
        {"operation": "hash-prefix", "count": True},
        {"operation": "hash-prefix", "count": 9},
        {"operation": "hash-prefix", "count": 8, "offset": 0},
    ],
)
def test_request_rejects_wrong_shape_or_unbounded_range(query):
    with pytest.raises(ValueError):
        module.request(query, 8)


def test_sparse_file_64_bit_offset_and_fd_cursor_are_preserved(tmp_path):
    path = tmp_path / "sparse"
    offset = 8_761_211_392
    with path.open("w+b") as file:
        file.seek(offset)
        file.write(b"tail bytes")
        file.flush()
        file.seek(17)
        assert module.read_range(file.fileno(), offset, 10) == b"tail bytes"
        assert file.tell() == 17
        assert module.request(dict(operation="read", offset=offset, count=10), offset + 10)
        with pytest.raises(ValueError):
            module.read_range(file.fileno(), offset, 11)


def test_prefix_hash_exact_and_short_pread_loop(tmp_path, monkeypatch):
    path = tmp_path / "bytes"
    raw = b"abc" * 30_000
    path.write_bytes(raw)
    real = os.pread
    monkeypatch.setattr(
        module.os, "pread", lambda fd, count, offset: real(fd, min(count, 7), offset)
    )
    with path.open("rb") as file:
        assert module.prefix_hash(file.fileno(), 0) == hashlib.sha256(b"").hexdigest()
        assert module.prefix_hash(file.fileno(), 70_001) == hashlib.sha256(raw[:70_001]).hexdigest()
        assert module.prefix_hash(file.fileno(), len(raw)) == hashlib.sha256(raw).hexdigest()
        assert file.tell() == 0
        with pytest.raises(ValueError):
            module.prefix_hash(file.fileno(), len(raw) + 1)


@pytest.mark.parametrize(
    "field,bad",
    [
        ("profile", "wrong"),
        ("declaration_sha256", "b" * 64),
        ("operation", "hash-prefix"),
        ("offset", 1),
        ("offset", False),
        ("count", 7),
        ("count", True),
        ("data_base64", "Y29udGVudHM=\n"),
        ("data_base64", "Y29udGVudHM"),
        ("sha256", "c" * 64),
        ("authority", True),
        ("authority", 0),
        ("extra", 1),
    ],
)
def test_frame_rejects_corruption_replay_wrong_binding_or_authority(field, bad):
    value = declared()
    frame = reply(value)
    frame[field] = bad
    with pytest.raises(ValueError):
        module.decode_slice(frame, digest(value), 0, 8)


@pytest.mark.parametrize("offset,count", [(True, 8), (0, True), (-1, 8), (0, 65537)])
def test_receiver_expected_range_is_strict(offset, count):
    value = declared()
    with pytest.raises(ValueError):
        module.decode_slice(reply(value), digest(value), offset, count)


@pytest.fixture
def original_file(tmp_path, monkeypatch):
    """TEST root/boot/path projection; real private files and retained FDs."""
    value = declared()
    archive, manifest, boot = (tmp_path / name for name in ("archive", "manifest", "boot"))
    archive.write_bytes(b"contents")
    archive.chmod(0o600)
    manifest.write_bytes(b"TEST manifest")
    manifest.chmod(0o600)
    boot.write_text(value["boot_id"])
    value["manifest_sha256"] = hashlib.sha256(manifest.read_bytes()).hexdigest()
    real_pin = module.pin

    def projected_pin(info):
        return dict(real_pin(info), owner=0, group=0)

    value["pin"] = projected_pin(archive.stat())
    fds = []

    @contextmanager
    def projected_open(path, *, directory):
        assert directory is False
        target = archive if path == value["path"] else manifest
        assert path in (value["path"], value["prefix"] + "/manifest.json")
        fd = os.open(target, os.O_RDONLY | os.O_NOFOLLOW)
        fds.append(fd)
        try:
            yield fd
        finally:
            os.close(fd)

    real_fstat = os.fstat

    def root_stat(fd):
        info = real_fstat(fd)
        return SimpleNamespace(
            **{
                name: getattr(info, name)
                for name in (
                    "st_dev",
                    "st_ino",
                    "st_mode",
                    "st_size",
                    "st_nlink",
                    "st_mtime_ns",
                    "st_ctime_ns",
                )
            },
            st_uid=0,
            st_gid=0,
        )

    monkeypatch.setattr(
        module,
        "Path",
        lambda path: boot if path == "/proc/sys/kernel/random/boot_id" else Path(path),
    )
    monkeypatch.setattr(module, "opened", projected_open)
    monkeypatch.setattr(module.os, "getuid", lambda: 0)
    monkeypatch.setattr(module.os, "getgid", lambda: 0)
    monkeypatch.setattr(module.os, "fstat", root_stat)
    return value, archive, manifest, boot, fds


def test_original_session_prefix_ack_replay_and_explicit_close(original_file):
    value, _, _, _, fds = original_file
    queries = [
        dict(operation="hash-prefix", count=4),
        dict(operation="read", offset=4, count=4),
        dict(operation="read", offset=4, count=4),
        dict(operation="close"),
    ]
    incoming = io.BytesIO(b"".join(canonical(query) + b"\n" for query in queries))
    outgoing = io.BytesIO()
    assert module.serve(value, incoming, outgoing) == 0
    frames = [json.loads(line) for line in outgoing.getvalue().splitlines()]
    assert len(frames) == 3
    assert frames[0]["sha256"] == hashlib.sha256(b"cont").hexdigest()
    assert frames[0]["authority"] is False
    assert frames[1] == frames[2]
    assert module.decode_slice(frames[1], digest(value), 4, 4) == b"ents"
    for fd in fds:
        with pytest.raises(OSError):
            os.fstat(fd)


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b'{"operation":"close"}',
        b"x" * 16385 + b"\n",
        b'{"operation":"read","operation":"close"}\n',
    ],
)
def test_truncation_missing_final_ack_duplicate_or_oversize_line_fails(original_file, raw):
    value, _, _, _, _ = original_file
    with pytest.raises((ValueError, ProtocolError)):
        module.serve(value, io.BytesIO(raw), io.BytesIO())


@pytest.mark.parametrize(
    "fault", ["archive-replace", "archive-write", "manifest-replace", "manifest-write", "boot"]
)
def test_held_and_named_pin_and_boot_rechecked_on_every_request(original_file, fault):
    value, archive, manifest, boot, _ = original_file
    with pytest.raises(ValueError):
        with module.original(value) as (_, current):
            if fault == "boot":
                boot.write_text(str(uuid4()))
            else:
                target = archive if fault.startswith("archive") else manifest
                if fault.endswith("replace"):
                    replacement = target.with_suffix(".next")
                    replacement.write_bytes(target.read_bytes())
                    replacement.chmod(0o600)
                    replacement.replace(target)
                else:
                    target.write_bytes(b"changed bytes")
            current()


def test_mid_read_race_does_not_publish_even_one_frame(original_file, monkeypatch):
    value, archive, _, _, _ = original_file
    real_read = module.read_range

    def racing_read(*args):
        raw = real_read(*args)
        archive.write_bytes(b"changed!")
        return raw

    monkeypatch.setattr(module, "read_range", racing_read)
    outgoing = io.BytesIO()
    with pytest.raises(ValueError):
        module.serve(
            value,
            io.BytesIO(canonical(dict(operation="read", offset=0, count=8)) + b"\n"),
            outgoing,
        )
    assert outgoing.getvalue() == b""


def test_main_failure_is_sanitized_and_not_success(monkeypatch, capsys):
    monkeypatch.setattr(
        module.sys, "stdin", SimpleNamespace(buffer=io.BytesIO(b"secret invalid input\n"))
    )
    assert module.main() == 1
    assert capsys.readouterr().out == '{"error":"OriginalInstallerArchiveReadRejected"}\n'


def test_new_session_cannot_reopen_replaced_original_pin(original_file):
    value, archive, _, _, _ = original_file
    assert module.serve(value, io.BytesIO(b'{"operation":"close"}\n'), io.BytesIO()) == 0
    archive.unlink()
    archive.write_bytes(b"contents")
    archive.chmod(0o600)
    with pytest.raises(ValueError):
        module.serve(copy.deepcopy(value), io.BytesIO(b'{"operation":"close"}\n'), io.BytesIO())
