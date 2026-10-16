"""Synthetic public BTF declarations and real local file FDs, not kernel proof."""

import os
import struct
from types import SimpleNamespace

import pytest
from gpu_platform_agent import runtime_rm_export_private as m


def declaration(
    *, duplicate=False, missing=False, fields=None, kind=4, size=56, info_flag=0, prefix=b""
):
    table = bytearray(b"\0")

    def name(value):
        offset = len(table)
        table.extend(value + b"\0")
        return offset

    label = name(b"other" if missing else b"dma_buf_export_info")
    if fields is None:
        fields = [
            (b"exp_name", 0),
            (b"owner", 64),
            (b"ops", 128),
            (b"size", 192),
            (b"flags", 256),
            (b"resv", 320),
            (b"priv", 384),
        ]
    members = b"".join(struct.pack("<III", name(field), 1, bits) for field, bits in fields)
    record = struct.pack("<III", label, (kind << 24) | len(fields) | info_flag, size) + members
    body = prefix + record * (2 if duplicate else 1)
    header = struct.pack("<HBBIIIII", 0xEB9F, 1, 0, 24, 0, len(body), len(body), len(table))
    return header + body + table


def test_positive_exact_public_ABI_is_not_a_private_memory_layout():
    assert m._layout(declaration()) == (56, 16, 48)


@pytest.mark.parametrize(
    "kind,unit",
    [
        (1, 4),
        (2, 0),
        (3, 12),
        (5, 12),
        (6, 8),
        (7, 0),
        (8, 0),
        (9, 0),
        (10, 0),
        (11, 0),
        (12, 0),
        (13, 8),
        (14, 4),
        (15, 12),
        (16, 0),
        (17, 4),
        (18, 0),
        (19, 12),
    ],
)
def test_all_known_BTF_kinds_are_skipped_by_declared_size_only(kind, unit):
    length = 1 if kind in {5, 6, 13, 15, 19} else 0
    prefix = struct.pack("<III", 0, (kind << 24) | length, 0) + b"\0" * unit
    assert m._layout(declaration(prefix=prefix)) == (56, 16, 48)


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "duplicate",
        "size",
        "bitfield",
        "field-offset",
        "field-name",
        "field-count",
        "unknown-kind",
        "short-header",
        "short-body",
        "string-end",
        "string-start",
        "string-index",
        "member-type",
        "version",
        "magic",
        "flags",
        "header-offset",
        "type-gap",
        "table-gap",
        "length",
    ],
)
def test_unknown_truncated_or_changed_public_layout_has_no_guessed_offsets(fault):
    raw = bytearray(
        declaration(
            missing=fault == "missing",
            duplicate=fault == "duplicate",
            size=64 if fault == "size" else 56,
            info_flag=1 << 31 if fault == "bitfield" else 0,
            prefix=struct.pack("<III", 0, 31 << 24, 0) if fault == "unknown-kind" else b"",
        )
    )
    if fault == "field-offset":
        struct.pack_into("<I", raw, 24 + 12 + 2 * 12 + 8, 136)
    elif fault == "field-name":
        raw[raw.find(b"ops\0") : raw.find(b"ops\0") + 3] = b"bad"
    elif fault == "field-count":
        struct.pack_into("<I", raw, 28, (4 << 24) | 6)
    elif fault == "short-header":
        raw = raw[:23]
    elif fault == "short-body":
        raw = raw[:30]
    elif fault == "string-end":
        raw[-1] = 65
    elif fault == "string-start":
        raw[24 + 12 + 7 * 12] = 65
    elif fault == "string-index":
        struct.pack_into("<I", raw, 24, 2**32 - 1)
    elif fault == "member-type":
        struct.pack_into("<I", raw, 24 + 12 + 4, 0)
    elif fault == "version":
        raw[2] = 2
    elif fault == "magic":
        raw[0] = 0
    elif fault == "flags":
        raw[3] = 1
    elif fault == "header-offset":
        struct.pack_into("<I", raw, 4, 28)
    elif fault == "type-gap":
        struct.pack_into("<I", raw, 8, 4)
    elif fault == "table-gap":
        struct.pack_into("<I", raw, 16, 1)
    elif fault == "length":
        raw += b"\0"
    with pytest.raises((ValueError, struct.error)):
        m._layout(bytes(raw))


def test_read_only_kernel_BTF_port_closes_own_fd_and_rechecks_current(tmp_path, monkeypatch):
    path = tmp_path / "TEST-public-BTF"
    path.write_bytes(declaration())
    path.chmod(0o600)
    real_open, real_stat = os.open, os.fstat
    opened, calls = [], []

    def source(name, flags):
        assert name == "/sys/kernel/btf/vmlinux" and flags & os.O_NOFOLLOW
        fd = real_open(path, flags)
        opened.append(fd)
        return fd

    def identity(fd):
        value = real_stat(fd)
        return SimpleNamespace(
            st_dev=value.st_dev, st_ino=value.st_ino, st_uid=0, st_mode=value.st_mode
        )

    monkeypatch.setattr(m.os, "open", source)
    monkeypatch.setattr(m.os, "fstat", identity)
    assert m._public_layout(lambda: calls.append(True)) == (56, 16, 48)
    assert len(calls) == 2
    for fd in opened:
        with pytest.raises(OSError):
            real_stat(fd)


@pytest.mark.parametrize(
    "fault", ["current-before", "current-after", "changed-identity", "writable", "malformed"]
)
def test_failed_BTF_read_cannot_be_cached_and_closes_owned_FD(tmp_path, monkeypatch, fault):
    path = tmp_path / "TEST-public-BTF"
    path.write_bytes(b"bad" if fault == "malformed" else declaration())
    path.chmod(0o600)
    real_open, real_stat = os.open, os.fstat
    opened, checks, stats = [], [], []

    def source(name, flags):
        fd = real_open(path, flags)
        opened.append(fd)
        return fd

    def identity(fd):
        value = real_stat(fd)
        stats.append(True)
        return SimpleNamespace(
            st_dev=value.st_dev,
            st_ino=value.st_ino + (fault == "changed-identity" and len(stats) == 2),
            st_uid=0,
            st_mode=value.st_mode | (0o020 if fault == "writable" else 0),
        )

    def current():
        checks.append(True)
        if fault == "current-before" or fault == "current-after" and len(checks) == 2:
            raise ValueError("TEST current lost")

    monkeypatch.setattr(m.os, "open", source)
    monkeypatch.setattr(m.os, "fstat", identity)
    with pytest.raises(ValueError):
        m._public_layout(current)
    assert len(opened) == (0 if fault == "current-before" else 1)
    for fd in opened:
        with pytest.raises(OSError):
            real_stat(fd)
