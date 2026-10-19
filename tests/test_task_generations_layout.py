"""TEST public BTF task layout and integral-field type checks only."""

import struct

import pytest
from gpu_platform_agent.runtime_rm_export_private import _layout


def declaration(
    *, pid_bits=15232, start_bits=18048, size=8704, field_type=1, duplicate=False, cycle=False
):
    names = bytearray(b"\0")

    def name(n):
        i = len(names)
        names.extend(n.encode() + b"\0")
        return i

    types = struct.pack("<III", name("int"), 1 << 24, 4) + struct.pack("<I", 32)
    types += struct.pack("<III", name("u64"), 1 << 24, 8) + struct.pack("<I", 64)
    types += struct.pack("<III", name("pid_t"), 8 << 24, 3 if cycle else field_type)
    fields = [("pid", 3, pid_bits), ("tgid", 3, 15264), ("start_boottime", 2, start_bits)]
    task = struct.pack("<III", name("task_struct"), 1 << 31 | 4 << 24 | 3, size)
    task += b"".join(struct.pack("<III", name(n), t, b) for n, t, b in fields)
    types += task * (2 if duplicate else 1)
    return (
        struct.pack("<HBBIIIII", 0xEB9F, 1, 0, 24, 0, len(types), len(types), len(names))
        + types
        + names
    )


def test_exact_public_task_pid_pair_start_ns_layout():
    assert _layout(declaration(), task_identity=True) == (8704, 1904, 2256)


@pytest.mark.parametrize(
    "kw",
    [
        {"pid_bits": 15233},
        {"start_bits": 18056},
        {"start_bits": 18048 | 8 << 24},
        {"size": 9000},
        {"field_type": 2},
        {"cycle": True},
        {"duplicate": True},
    ],
)
def test_changed_offsets_bitfields_types_cycles_or_duplicate_structs_are_not_guessed(kw):
    with pytest.raises(ValueError):
        _layout(declaration(**kw), task_identity=True)


def test_task_file_and_old_export_declarations_never_alias_profiles():
    with pytest.raises(ValueError):
        _layout(declaration())
    with pytest.raises(ValueError):
        _layout(declaration(), file_identity=True)
    with pytest.raises(ValueError):
        _layout(declaration(), file_identity=True, task_identity=True)
