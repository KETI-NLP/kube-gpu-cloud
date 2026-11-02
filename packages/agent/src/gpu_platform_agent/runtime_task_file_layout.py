"""Public Linux task_file iterator BTF only; no NVIDIA/private object reads."""

import struct
from dataclasses import dataclass


class TaskFileObservationError(ValueError):
    def __init__(self):
        super().__init__("RuntimeTaskFileObservationRejected")


def check(value):
    if not value:
        raise TaskFileObservationError()


@dataclass(frozen=True)
class TaskFileLayout:
    attach_btf_id: int
    task_pid: int
    task_tgid: int
    task_birth: int
    file_inode: int
    inode_number: int
    inode_mode: int
    inode_rdev: int
    inode_superblock: int
    superblock_device: int


@dataclass(frozen=True)
class TaskLayout:
    attach_btf_id: int
    task_pid: int
    task_tgid: int
    task_birth: int


@dataclass(frozen=True)
class TaskCoverageLayout(TaskLayout):
    task_files: int
    task_mm: int
    task_leader: int


@dataclass(frozen=True)
class TaskVMALayout(TaskFileLayout):
    vma_file: int
    vma_start: int
    vma_end: int
    vma_mm: int
    mm_count: int


def task_layout(raw):
    return task_file_layout(raw, _task=True)


def task_coverage_layout(raw):
    return task_file_layout(raw, _task=True, _coverage=True)


def task_vma_layout(raw):
    return task_file_layout(raw, _vma=True)


def task_file_layout(raw, *, _task=False, _coverage=False, _vma=False):
    """Resolve typed public fields, never version/architecture offset guesses.

    Both supported ABIs are little-endian with eight-byte pointers. Parse all
    declarations within fixed bounds; selected fields must be unique, aligned,
    not bitfields, correctly sized and have the required pointer targets.
    Anonymous context unions are resolved explicitly, not flattened by offset.
    """
    try:
        check(all(type(v) is bool for v in (_task, _coverage, _vma)))
        check(not (_task and _vma) and (not _coverage or _task))
        check(type(raw) is bytes and 24 <= len(raw) <= 64 * 1024**2)
        magic, version, flags, header, offset, size, strings, string_size = struct.unpack_from(
            "<HBBIIIII", raw
        )
        check((magic, version, flags, header, offset) == (0xEB9F, 1, 0, 24, 0))
        check(strings == size and header + strings + string_size == len(raw))
        table = raw[header + strings :]
        check(table[:1] == table[-1:] == b"\0")

        def name(index):
            check(0 <= index < len(table))
            end = table.find(b"\0", index, min(index + 257, len(table)))
            check(end >= index)
            return table[index:end]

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
        types: dict[int, tuple[int, int, bytes, int, int, bytes]] = {}
        position, end = header, header + size
        while position < end:
            check(position + 12 <= end and len(types) < 1_000_000)
            label, info, amount = struct.unpack_from("<III", raw, position)
            kind, length = (info >> 24) & 31, info & 65535
            check(kind in units and info & 0x60FF0000 == 0)
            extra = units[kind] * (length if kind in {4, 5, 6, 13, 15, 19} else 1)
            check(position + 12 + extra <= end)
            data = raw[position + 12 : position + 12 + extra]
            types[len(types) + 1] = (kind, amount, name(label), length, info >> 31, data)
            position += 12 + extra
        check(position == end)

        def unwrap(typ):
            seen: set[int] = set()
            while typ in types and types[typ][0] in {8, 9, 10, 11, 18}:
                check(typ not in seen and len(seen) < 16)
                seen.add(typ)
                typ = types[typ][1]
            check(typ in types)
            return typ

        def named(label, kind):
            matches = [i for i, row in types.items() if row[2] == label and row[0] == kind]
            check(len(matches) == 1)
            return matches[0]

        def scalar(typ, width, *, signed=False):
            row = types[unwrap(typ)]
            check(row[0] == 1 and row[1] == width and row[3] == 0 and row[4] == 0)
            encoding = struct.unpack("<I", row[5])[0]
            check(encoding == (int(signed) << 24 | width * 8))

        def pointer(typ, target):
            row = types[unwrap(typ)]
            check(row[0] == 2 and row[3] == row[4] == 0)
            check(unwrap(row[1]) == target)

        def field(typ, label, width):
            found = []

            def walk(current, base, seen):
                check(current not in seen and len(seen) < 4)
                row = types[current]
                check(row[0] in {4, 5} and 0 < row[1] <= 65536)
                for i in range(row[3]):
                    n, member, packed = struct.unpack_from("<III", row[5], i * 12)
                    bits = packed & 0xFFFFFF if row[4] else packed
                    bitfield = packed >> 24 if row[4] else 0
                    check(bits <= row[1] * 8)
                    if name(n) == label:
                        check(not bitfield and bits % (width * 8) == 0)
                        check(bits // 8 + width <= row[1])
                        found.append((member, base + bits // 8))
                    elif not name(n):
                        child = types[unwrap(member)]
                        if child[0] in {4, 5}:
                            check(not bitfield and bits % 8 == 0)
                            check(bits // 8 + child[1] <= row[1])
                            walk(unwrap(member), base + bits // 8, seen | {current})

            walk(typ, 0, set())
            check(len(found) == 1 and 0 <= found[0][1] <= 32767)
            return found[0]

        ctx, meta, task, file, inode, sb = (
            named(n, 4)
            for n in (
                b"bpf_iter__task_vma"
                if _vma
                else b"bpf_iter__task"
                if _task
                else b"bpf_iter__task_file",
                b"bpf_iter_meta",
                b"task_struct",
                b"file",
                b"inode",
                b"super_block",
            )
        )
        seq = named(b"seq_file", 4)
        context_fields = [
            (ctx, b"meta", meta, 0),
            (ctx, b"task", task, 8),
            (meta, b"seq", seq, 0),
        ]
        vma = named(b"vm_area_struct", 4) if _vma else None
        if _vma:
            context_fields.append((ctx, b"vma", vma, 16))
        elif not _task:
            context_fields.append((ctx, b"file", file, 24))
        for owner, label, target, expected in context_fields:
            typ, byte = field(owner, label, 8)
            pointer(typ, target)
            check(byte == expected)
        if not _task and not _vma:
            typ, byte = field(ctx, b"fd", 4)
            scalar(typ, 4)
            check(byte == 16)
        check(types[ctx][1] == (24 if _vma else 16 if _task else 32))
        for label, expected in ((b"session_id", 8), (b"seq_num", 16)):
            typ, byte = field(meta, label, 8)
            scalar(typ, 8)
            check(byte == expected)
        offsets = []
        for owner, label, width, signed in (
            (task, b"pid", 4, True),
            (task, b"tgid", 4, True),
            (task, b"start_boottime", 8, False),
            (inode, b"i_ino", 8, False),
            (inode, b"i_mode", 2, False),
            (inode, b"i_rdev", 4, False),
            (sb, b"s_dev", 4, False),
        ):
            typ, byte = field(owner, label, width)
            scalar(typ, width, signed=signed)
            offsets.append(byte)
        pointers = []
        for owner, label, target in ((file, b"f_inode", inode), (inode, b"i_sb", sb)):
            typ, byte = field(owner, label, 8)
            pointer(typ, target)
            pointers.append(byte)
        function = named(
            b"bpf_iter_task_vma" if _vma else b"bpf_iter_task" if _task else b"bpf_iter_task_file",
            12,
        )
        prototype = types[types[function][1]]
        arity = 3 if _vma else 2 if _task else 4
        check(prototype[0] == 13 and prototype[3] == arity)
        scalar(prototype[1], 4, signed=True)
        args = [struct.unpack_from("<II", prototype[5], i * 8)[1] for i in range(arity)]
        for typ, target in zip(args[:2], (meta, task), strict=True):
            pointer(typ, target)
        if _vma:
            pointer(args[2], vma)
        elif not _task:
            pointer(args[3], file)
            scalar(args[2], 4)
        pid, tgid, birth, number, mode, rdev, device = offsets
        if _task:
            if _coverage:
                coverage_offsets = []
                for label, target in (
                    (b"files", named(b"files_struct", 4)),
                    (b"mm", named(b"mm_struct", 4)),
                    (b"group_leader", task),
                ):
                    typ, byte = field(task, label, 8)
                    pointer(typ, target)
                    coverage_offsets.append(byte)
                return TaskCoverageLayout(
                    function,
                    pid,
                    tgid,
                    birth,
                    coverage_offsets[0],
                    coverage_offsets[1],
                    coverage_offsets[2],
                )
            return TaskLayout(function, pid, tgid, birth)
        if _vma:
            mm = named(b"mm_struct", 4)
            vma_pointers = []
            for label, target in ((b"vm_file", file), (b"vm_mm", mm)):
                typ, byte = field(vma, label, 8)
                pointer(typ, target)
                vma_pointers.append(byte)
            ranges = []
            for label in (b"vm_start", b"vm_end"):
                typ, byte = field(vma, label, 8)
                scalar(typ, 8)
                ranges.append(byte)
            typ, count = field(mm, b"map_count", 4)
            scalar(typ, 4, signed=True)
            return TaskVMALayout(
                function,
                pid,
                tgid,
                birth,
                pointers[0],
                number,
                mode,
                rdev,
                pointers[1],
                device,
                vma_pointers[0],
                ranges[0],
                ranges[1],
                vma_pointers[1],
                count,
            )
        return TaskFileLayout(
            function, pid, tgid, birth, pointers[0], number, mode, rdev, pointers[1], device
        )
    except Exception:
        raise TaskFileObservationError() from None
