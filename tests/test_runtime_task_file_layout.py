"""Synthetic public BTF only; no live kernel/GPU observation or authority."""

import struct

import pytest
from gpu_platform_agent.runtime_task_file_layout import (
    TaskFileLayout,
    TaskFileObservationError,
    task_file_layout,
)


def declarations(*, anonymous=False, change=None, task_change=None, host_change=None):
    strings, records = bytearray(b"\0"), []

    def name(value):
        offset = len(strings)
        strings.extend(value.encode() + b"\0")
        return offset

    def add(label, kind, amount, data=b"", count=0, flag=0):
        records.append([name(label), kind << 24 | flag << 31 | count, amount, data])
        return len(records)

    def integer(label, width, signed=False):
        return add(label, 1, width, struct.pack("<I", int(signed) << 24 | width * 8))

    def aggregate(label, size, fields, kind=4, flag=0):
        return add(
            label,
            kind,
            size,
            b"".join(struct.pack("<III", name(n), t, o) for n, t, o in fields),
            len(fields),
            flag,
        )

    i32, u32, u64, u16 = (
        integer(*args) for args in [("int", 4, True), ("uint", 4), ("ulong", 8), ("ushort", 2)]
    )
    sb = aggregate("super_block", 8, [("s_dev", u32, 0)])
    psb = add("", 2, sb)
    inode = aggregate(
        "inode",
        64,
        [("i_ino", u64, 192), ("i_mode", u16, 0), ("i_rdev", u32, 32), ("i_sb", psb, 64)],
    )
    pi = add("", 2, inode)
    file = aggregate("file", 64, [("f_inode", pi, 192)])
    task = aggregate(
        "task_struct",
        64,
        [("pid", i32, 128), ("tgid", i32, 160), ("start_boottime", u64, 192)],
        flag=1,
    )
    seq = aggregate("seq_file", 8, [("TEST", u64, 0)])
    pseq = add("", 2, seq)
    meta = aggregate(
        "bpf_iter_meta", 24, [("seq", pseq, 0), ("session_id", u64, 64), ("seq_num", u64, 128)]
    )
    pm, pt, pf = (add("", 2, value) for value in (meta, task, file))
    fields = [("meta", pm, 0), ("task", pt, 64), ("fd", u32, 128), ("file", pf, 192)]
    if anonymous:
        fields = [
            ("", aggregate("", 8, [(n, t, 0), ("", u64, 64 << 24)], kind=5, flag=1), offset)
            if n != "fd"
            else (n, t, offset)
            for n, t, offset in fields
        ]
    ctx = aggregate("bpf_iter__task_file", 32, fields)
    proto = add(
        "",
        13,
        i32,
        b"".join(
            struct.pack("<II", name(n), t)
            for n, t in [("meta", pm), ("task", pt), ("fd", u32), ("file", pf)]
        ),
        4,
    )
    function = add("bpf_iter_task_file", 12, proto, count=1)
    if change:
        target = {
            "task": task,
            "ctx": ctx,
            "meta": meta,
            "pointer": pi,
            "proto": proto,
            "function": function,
            "u32": u32,
            "i32": i32,
            "u64": u64,
        }
        if change == "pointer":
            records[pi - 1][2] = task
        elif change == "cycle":
            records[pi - 1][1:3] = [8 << 24, pi]
        elif change == "unknown":
            records[0][1] = 20 << 24
        elif change == "return":
            records[proto - 1][2] = u32
        elif change == "arity":
            records[proto - 1][1] = 13 << 24 | 3
            records[proto - 1][3] = records[proto - 1][3][:-8]
        elif change == "arg":
            raw = bytearray(records[proto - 1][3])
            struct.pack_into("<I", raw, 12, pf)
            records[proto - 1][3] = bytes(raw)
        elif change == "duplicate-function":
            records.append(list(records[function - 1]))
        elif change in {"width", "signed"}:
            records[i32 - 1][2:] = (
                [8, struct.pack("<I", 0x01000040)]
                if change == "width"
                else [4, struct.pack("<I", 32)]
            )
        elif change == "ctx-size":
            records[ctx - 1][2] = 24
        else:
            label, member, delta = {
                "alignment": ("task", 0, 1),
                "bitfield": ("task", 0, 8 << 24),
                "out-of-struct": ("task", 0, 512),
                "ctx-offset": ("ctx", 2, 32),
                "meta-offset": ("meta", 1, 64),
            }[change]
            row = records[target[label] - 1]
            data = bytearray(row[3])
            at = member * 12 + 8
            struct.pack_into("<I", data, at, struct.unpack_from("<I", data, at)[0] + delta)
            row[3] = bytes(data)
    task_ctx = aggregate("bpf_iter__task", 16, [("meta", pm, 0), ("task", pt, 64)])
    task_proto = add("", 13, i32, struct.pack("<IIII", name("meta"), pm, name("task"), pt), 2)
    task_function = add("bpf_iter_task", 12, task_proto, count=1)
    if task_change == "ctx-size":
        records[task_ctx - 1][2] = 24
    elif task_change == "arity":
        records[task_proto - 1][1] = 13 << 24 | 1
        records[task_proto - 1][3] = records[task_proto - 1][3][:8]
    elif task_change == "return":
        records[task_proto - 1][2] = u32
    elif task_change == "pointer":
        records[task_ctx - 1][3] = (
            struct.pack("<III", name("meta"), pf, 0) + records[task_ctx - 1][3][12:]
        )
    elif task_change == "duplicate":
        records.append(list(records[task_function - 1]))
    files = aggregate("files_struct", 8, [("TEST", u64, 0)])
    mm = aggregate("mm_struct", 64, [("map_count", i32, 192)])
    pfiles, pmm = add("", 2, files), add("", 2, mm)
    extra = [("files", pfiles, 256), ("mm", pmm, 320), ("group_leader", pt, 384)]
    records[task - 1][1] += 3
    records[task - 1][3] += b"".join(struct.pack("<III", name(n), t, o) for n, t, o in extra)
    vma = aggregate(
        "vm_area_struct",
        64,
        [("vm_start", u64, 0), ("vm_end", u64, 64), ("vm_file", pf, 256), ("vm_mm", pmm, 320)],
    )
    pvma = add("", 2, vma)
    vctx = aggregate(
        "bpf_iter__task_vma", 24, [("meta", pm, 0), ("task", pt, 64), ("vma", pvma, 128)]
    )
    vproto = add(
        "",
        13,
        i32,
        b"".join(
            struct.pack("<II", name(n), t) for n, t in [("meta", pm), ("task", pt), ("vma", pvma)]
        ),
        3,
    )
    vfunction = add("bpf_iter_task_vma", 12, vproto, count=1)
    if host_change == "files-pointer":
        records[pfiles - 1][2] = mm
    elif host_change == "mm-pointer":
        records[pmm - 1][2] = files
    elif host_change in {"leader-pointer", "files-bitfield"}:
        data = bytearray(records[task - 1][3])
        struct.pack_into(
            "<I",
            data,
            5 * 12 + 4 if host_change == "leader-pointer" else 3 * 12 + 8,
            pmm if host_change == "leader-pointer" else 256 | 8 << 24,
        )
        records[task - 1][3] = bytes(data)
    elif host_change == "map-count-signed":
        records[mm - 1][3] = struct.pack("<III", name("map_count"), u32, 192)
    elif host_change == "vma-context":
        records[vctx - 1][2] = 32
    elif host_change == "vma-file-pointer":
        data = bytearray(records[vma - 1][3])
        struct.pack_into("<I", data, 2 * 12 + 4, pmm)
        records[vma - 1][3] = bytes(data)
    elif host_change == "vma-arity":
        records[vproto - 1][1] = 13 << 24 | 2
        records[vproto - 1][3] = records[vproto - 1][3][:16]
    elif host_change == "vma-return":
        records[vproto - 1][2] = u32
    elif host_change == "vma-duplicate":
        records.append(list(records[vfunction - 1]))
    raw_types = b"".join(struct.pack("<III", *r[:3]) + r[3] for r in records)
    raw = (
        struct.pack("<HBBIIIII", 0xEB9F, 1, 0, 24, 0, len(raw_types), len(raw_types), len(strings))
        + raw_types
        + strings
    )
    expected = TaskFileLayout(function, 16, 20, 24, 24, 24, 0, 4, 8, 0)
    return raw, expected


@pytest.mark.parametrize("anonymous", [False, True])
def test_typed_direct_or_anonymous_public_context_has_no_version_offsets(anonymous):
    raw, expected = declarations(anonymous=anonymous)
    assert task_file_layout(raw) == expected


@pytest.mark.parametrize(
    "change",
    [
        "pointer",
        "cycle",
        "unknown",
        "return",
        "arity",
        "arg",
        "duplicate-function",
        "width",
        "signed",
        "ctx-size",
        "alignment",
        "bitfield",
        "out-of-struct",
        "ctx-offset",
        "meta-offset",
    ],
)
def test_wrong_or_ambiguous_public_ABI_never_guessed(change):
    with pytest.raises(TaskFileObservationError, match="^RuntimeTaskFileObservationRejected$"):
        task_file_layout(declarations(change=change)[0])


@pytest.mark.parametrize(
    "damage",
    ["magic", "version", "flags", "header", "offset", "tail", "truncated", "empty", "not-bytes"],
)
def test_bounded_complete_BTF_header_and_sections(damage):
    raw = bytearray(declarations()[0])
    if damage in {"magic", "version", "flags", "header", "offset"}:
        raw[{"magic": 0, "version": 2, "flags": 3, "header": 4, "offset": 8}[damage]] ^= 1
    value = bytes(raw)
    if damage == "tail":
        value += b"TEST"
    if damage == "truncated":
        value = value[:-1]
    if damage == "empty":
        value = b""
    if damage == "not-bytes":
        value = raw
    with pytest.raises(TaskFileObservationError):
        task_file_layout(value)
