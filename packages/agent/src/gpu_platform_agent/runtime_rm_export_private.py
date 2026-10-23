"""Fixed-build prospective NVIDIA export-private observation, no authority.

Opaque public dma_buf_export_info ops/priv identity only; never a private
structure dereference. Uses original owned generation maps/CAS/history and
core-kernel dma_buf_export/kfree hooks. This diagnostic is deliberately not
installed as a physical fact provider, S1 profile, actor or pin recovery mode.
"""

import os
import stat
import struct

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_os_block_callers import _symbols, _text_base
from gpu_platform_agent.runtime_rm_resource_graph import _Export
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _compiled_profile


def _layout(
    raw,
    *,
    file_identity=False,
    task_identity=False,
    unix_file_identity=False,
    vma_identity=False,
    vma_joint=False,
):
    """Bounded public BTF declaration, not object/private-memory introspection."""
    check(
        type(file_identity)
        is type(task_identity)
        is type(unix_file_identity)
        is type(vma_identity)
        is bool
        and sum((file_identity, task_identity, unix_file_identity, vma_identity)) <= 1
    )
    check(type(vma_joint) is bool and (not vma_joint or vma_identity))
    check(type(raw) is bytes and 24 <= len(raw) <= 64 * 1024**2)
    magic, version, flags, header, offset, size, strings, string_size = struct.unpack_from(
        "<HBBIIIII", raw
    )
    check((magic, version, flags) == (0xEB9F, 1, 0) and header == 24)
    check(offset == 0 and strings == size and header + strings + string_size == len(raw))
    table = raw[header + strings :]
    check(table[:1] == table[-1:] == b"\0")

    def name(index):
        check(0 <= index < len(table))
        end = table.find(b"\0", index, min(index + 257, len(table)))
        check(end >= index)
        return table[index:end]

    position, end, count = header, header + size, 0
    found: list[tuple[int, ...]] = []
    types = {}
    file_type = None
    task_types: list[tuple[int, int]] = []
    vma_records = {}
    prototypes = {}
    # Fixed Linux BTF kinds; no unknown-kind skip or type-layout guess.
    units = {
        1: 4,
        2: 0,
        3: 12,
        4: 12,
        5: 12,
        6: 8,
        7: 0,
        8: 0,
        9: 0,
        10: 0,
        11: 0,
        12: 0,
        13: 8,
        14: 4,
        15: 12,
        16: 0,
        17: 4,
        18: 0,
        19: 12,
    }
    while position < end:
        check(position + 12 <= end and count < 1_000_000)
        label, info, amount = struct.unpack_from("<III", raw, position)
        kind, length = (info >> 24) & 31, info & 65535
        check(kind in units)
        extra = units[kind] * (length if kind in {4, 5, 6, 13, 15, 19} else 1)
        check(position + 12 + extra <= end)
        if file_identity or task_identity or unix_file_identity or vma_identity:
            types[count + 1] = (kind, amount, name(label))
        if vma_identity:
            if kind == 13:
                prototypes[count + 1] = tuple(
                    struct.unpack_from("<II", raw, position + 12 + i * 8)[1] for i in range(length)
                )
            if kind == 4 and name(label) in {
                b"vm_area_struct",
                b"vm_operations_struct",
                b"file",
                b"mm_struct",
            }:
                label_name = name(label)
                check(info >> 31 == 0 and label_name not in vma_records)
                members = [
                    struct.unpack_from("<III", raw, position + 12 + i * 12) for i in range(length)
                ]
                vma_records[label_name] = (
                    count + 1,
                    amount,
                    tuple((name(n), typ, bits) for n, typ, bits in members),
                )
            position += 12 + extra
            count += 1
            continue
        if unix_file_identity:
            if kind == 4 and name(label) == b"file":
                check(info >> 31 == 0 and amount == 184)
                file_members = [
                    struct.unpack_from("<III", raw, position + 12 + i * 12) for i in range(length)
                ]
                private_members = [
                    (typ, bits) for n, typ, bits in file_members if name(n) == b"private_data"
                ]
                check(len(private_members) == 1 and private_members[0][1] == 192)
                file_type = private_members[0][0]
                found.append((184, 24))
            position += 12 + extra
            count += 1
            continue
        if task_identity and kind == 4 and name(label) == b"task_struct":
            check(info >> 31 == 1 and amount == 8704)
            members = [
                struct.unpack_from("<III", raw, position + 12 + i * 12) for i in range(length)
            ]
            selected = [
                (name(n), typ, bits)
                for n, typ, bits in members
                if name(n) in {b"pid", b"tgid", b"start_boottime"}
            ]
            check(
                [(n, bits) for n, _, bits in selected]
                == [(b"pid", 15232), (b"tgid", 15264), (b"start_boottime", 18048)]
            )
            task_types.extend((typ, 8 if n == b"start_boottime" else 4) for n, typ, _ in selected)
            found.append((8704, 1904, 2256))
        if task_identity:
            position += 12 + extra
            count += 1
            continue
        if kind == 4 and name(label) == (b"dma_buf" if file_identity else b"dma_buf_export_info"):
            if file_identity:
                check(info >> 31 == 0 and amount == 232 and length == 16)
                members = [
                    struct.unpack_from("<III", raw, position + 12 + i * 12) for i in range(length)
                ]
                check(
                    [(name(n), bits) for n, _, bits in members]
                    == [
                        (b"size", 0),
                        (b"file", 64),
                        (b"attachments", 128),
                        (b"ops", 256),
                        (b"vmapping_counter", 320),
                        (b"vmap_ptr", 384),
                        (b"exp_name", 512),
                        (b"name", 576),
                        (b"name_lock", 640),
                        (b"owner", 704),
                        (b"list_node", 768),
                        (b"priv", 896),
                        (b"resv", 960),
                        (b"poll", 1024),
                        (b"cb_in", 1216),
                        (b"cb_out", 1536),
                    ]
                )
                file_type = members[1][1]
                found.append((232, 8, 184))
                position += 12 + extra
                count += 1
                continue
            check(info >> 31 == 0 and amount == 56 and length == 7)
            fields = []
            for index in range(length):
                field, type_id, bits = struct.unpack_from("<III", raw, position + 12 + index * 12)
                check(type_id > 0)
                fields.append((name(field), bits))
            check(
                fields
                == [
                    (b"exp_name", 0),
                    (b"owner", 64),
                    (b"ops", 128),
                    (b"size", 192),
                    (b"flags", 256),
                    (b"resv", 320),
                    (b"priv", 384),
                ]
            )
            found.append((56, 16, 48))
        position += 12 + extra
        count += 1
    if vma_identity:
        from gpu_platform_agent.runtime_rm_vma_layout import _declarations

        check(position == end)
        return _declarations(vma_records, types, prototypes, joint=vma_joint)
    check(position == end and len(found) == 1)
    if unix_file_identity:
        check(file_type in types and types[file_type][:2] == (2, 0))
    if file_identity:
        check(type(file_type) is int)
        assert isinstance(file_type, int)
        check(file_type in types and types[file_type][0] == 2)
        target = types[file_type][1]
        check(target in types and types[target] == (4, 184, b"file"))
    if task_identity:
        check(len(task_types) == 3)
        for typ, width in task_types:
            seen: set[int] = set()
            while typ in types and types[typ][0] in {8, 9, 10, 11}:
                check(typ not in seen and len(seen) < 16)
                seen.add(typ)
                typ = types[typ][1]
            check(typ in types and types[typ][:2] == (1, width))
    return found[0]


def _public_layout(
    current,
    *,
    file_identity=False,
    task_identity=False,
    unix_file_identity=False,
    vma_identity=False,
    vma_joint=False,
):
    check(
        type(file_identity)
        is type(task_identity)
        is type(unix_file_identity)
        is type(vma_identity)
        is bool
        and sum((file_identity, task_identity, unix_file_identity, vma_identity)) <= 1
    )
    check(type(vma_joint) is bool and (not vma_joint or vma_identity))
    check(current() is None)
    fd = os.open("/sys/kernel/btf/vmlinux", os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        before = os.fstat(fd)
        check(stat.S_ISREG(before.st_mode) and before.st_uid == 0 and not before.st_mode & 0o022)
        data = bytearray()
        while len(data) <= 64 * 1024**2:
            block = os.read(fd, min(65536, 64 * 1024**2 + 1 - len(data)))
            if not block:
                break
            data.extend(block)
        after = os.fstat(fd)
        check(
            (before.st_dev, before.st_ino, before.st_mode)
            == (after.st_dev, after.st_ino, after.st_mode)
        )
        kwargs = dict(file_identity=file_identity, task_identity=task_identity)
        if unix_file_identity:
            kwargs["unix_file_identity"] = True
        if vma_identity:
            kwargs["vma_identity"] = True
        if vma_joint:
            kwargs["vma_joint"] = True
        value = _layout(bytes(data), **kwargs)
    finally:
        os.close(fd)
    check(current() is None)
    return value


def _ops(current):
    compiled = _compiled_profile(current)
    check(_public_layout(current) == (56, 16, 48))
    base = _text_base(current)
    rows = [
        (address, symbols)
        for address, symbols in _symbols(current)
        if any(name == "nv_dma_buf_ops" for _, name in symbols)
    ]
    check(len(rows) == 1 and ("r", "nv_dma_buf_ops") in rows[0][1])
    check(
        all(
            kind == "r" and (name == "nv_dma_buf_ops" or name == "$d" or name.startswith("$d."))
            for kind, name in rows[0][1]
        )
    )
    check(_text_base(current) == base)
    return compiled, base, rows[0][0]


def report(snapshot):
    """Counts from an already verified private history; never export identities."""
    from gpu_platform_evidence import runtime_rm_export_private as wire

    check(type(snapshot) is tuple and len(snapshot) == 3)
    before, rows, latest = snapshot
    value = dict(
        profile=wire.PROFILE,
        **{key: before[key] for key in wire.COUNTS.split()},
        retained_generations=len(rows),
        reused_generations=len(rows) - len(latest),
        pending_private_generations=len(rows) - before["destroy_returns"],
        positive_same_generation_private_free_returns=before["destroy_returns"],
        **{key: False for key in wire.FALSE.split()},
    )
    wire.validate(value)
    return value


def trace(current, group_id, level, *, thread_bound=False):
    """No caller-selected address/build/provider and no fallback on missing ops."""
    compiled, base, ops = _ops(current)

    def original():
        check(current() is None and _text_base(current) == base)

    value = _Export(
        original,
        group_id,
        level,
        thread_bound=thread_bound,
        export_ops=ops,
        source_current=current,
    )
    value.compiled = compiled
    return value
