"""Pinned public VMA ABI precondition, not a sensor or closure authority.

Reuses the bounded public BTF reader and loaded/on-disk NVIDIA build pin.
No private nv_alloc_t read, callback attachment, kernel object dereference,
FD/PID adoption, persisted source change or accounting decision occurs here.
"""

from pathlib import Path

from gpu_platform_agent.runtime_rm_cleanup_probe import check
from gpu_platform_agent.runtime_rm_export_private import _public_layout
from gpu_platform_agent.runtime_rm_root_lifecycle_probe import _compiled_profile

# Exact public fields consumed by the prospective initial-map/open/close lane.
# vm_start/end are anonymous aggregates in this build: do NOT guess offsets.
LAYOUT = (192, 16, 72, 88, 96, 128, 0, 8, 184, 24)
SYMBOLS = ("nvidia_mmap", "nvidia_vma_open", "nvidia_vma_release")


def _declarations(records, types, prototypes):
    check(set(records) == {b"vm_area_struct", b"vm_operations_struct", b"file", b"mm_struct"})
    vma, ops, file, mm = (
        records[n] for n in (b"vm_area_struct", b"vm_operations_struct", b"file", b"mm_struct")
    )
    check((vma[1], ops[1], file[1], mm[1]) == (192, 128, 184, 1536))

    def field(row, label, offset):
        found = [(t, b) for n, t, b in row[2] if n == label]
        check(len(found) == 1 and found[0][1] == offset * 8)
        return found[0][0]

    def pointer(typ, target):
        check(typ in types and types[typ] == (2, target, b""))

    pointer(field(vma, b"vm_mm", 16), mm[0])
    pointer(field(vma, b"vm_file", 88), file[0])
    pointer(field(vma, b"vm_private_data", 96), 0)
    pointer(field(file, b"private_data", 24), 0)
    typ = field(vma, b"vm_ops", 72)
    check(typ in types and types[typ][0] == 2)
    const = types[typ][1]
    pointer(typ, const)
    check(const in types and types[const] == (10, ops[0], b""))
    for label, offset in ((b"open", 0), (b"close", 8)):
        typ = field(ops, label, offset)
        check(typ in types and types[typ][0] == 2)
        proto = types[typ][1]
        pointer(typ, proto)
        check(proto in types and types[proto] == (13, 0, b""))
        check(proto in prototypes and len(prototypes[proto]) == 1)
        pointer(prototypes[proto][0], vma[0])
    return LAYOUT


def public_layout(current):
    """Validate BEFORE a caller allocates maps/attaches; never cache/fallback.

    The module has no BTF on the qualified build. Its callback signatures are
    bound by the existing compiled/loaded build pin, not guessed nv_alloc_t.
    This does NOT make the public callbacks a complete VMA/backing inventory.
    """
    compiled = _compiled_profile(current)
    check(_public_layout(current, vma_identity=True) == LAYOUT)
    found: dict[str, list[list[str]]] = {name: [] for name in SYMBOLS}
    with Path("/sys/kernel/tracing/available_filter_functions").open() as stream:
        for i, line in enumerate(stream):
            check(i < 2_000_000 and len(line) < 4096)
            fields = line.split()
            if fields and fields[0] in found:
                found[fields[0]].append(fields[1:])
    check(all(rows == [["[nvidia]"]] for rows in found.values()))
    check(current() is None and _compiled_profile(current) == compiled)
    return LAYOUT
