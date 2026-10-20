"""Bounded public BTF only; no real kernel object inspection."""

import struct

import pytest
from gpu_platform_agent import runtime_rm_export_private as m


def material(*, size=184, offset=192, pointer=True, target=0, kindflag=0, duplicate=False):
    strings = b"\0private_data\0file\0"
    private = strings.index(b"private_data")
    file = strings.index(b"file")
    members = struct.pack("<III", private, 1, offset) * (2 if duplicate else 1)
    types = (
        struct.pack("<III", 0, (2 if pointer else 8) << 24, target)
        + struct.pack("<III", file, kindflag << 31 | 4 << 24 | (2 if duplicate else 1), size)
        + members
    )
    return (
        struct.pack("<HBBIIIII", 0xEB9F, 1, 0, 24, 0, len(types), len(types), len(strings))
        + types
        + strings
    )


def test_exact_public_file_private_data_void_pointer_layout():
    assert m._layout(material(), unix_file_identity=True) == (184, 24)


@pytest.mark.parametrize(
    "kw",
    [
        dict(size=192),
        dict(offset=200),
        dict(pointer=False),
        dict(target=2),
        dict(kindflag=1),
        dict(duplicate=True),
    ],
)
def test_nearby_BTF_does_not_qualify_new_private_read(kw):
    with pytest.raises(ValueError):
        m._layout(material(**kw), unix_file_identity=True)


@pytest.mark.parametrize(
    "kw",
    [
        dict(unix_file_identity=1),
        dict(unix_file_identity=None),
        dict(file_identity=True, unix_file_identity=True),
        dict(task_identity=True, unix_file_identity=True),
    ],
)
def test_flags_rejected_before_any_kernel_IO(monkeypatch, kw):
    monkeypatch.setattr(m.os, "open", lambda *a, **k: pytest.fail("invalid flags reached IO"))
    with pytest.raises(ValueError):
        m._public_layout(lambda: None, **kw)
