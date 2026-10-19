"""CPU original native/resource maps and compact chains, NOT physical evidence."""

import struct
from dataclasses import fields

import pytest
from gpu_platform_agent import rm_native_graph_decode as m
from gpu_platform_agent import runtime_target_driver_trace as target
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from test_rm_import_invocation import VM as ImportVM


class VM(ImportVM):
    def __init__(self, role=3, selected=None, *, compact=False):
        super().__init__(selected)
        self.compact_words = compact
        self.role = role
        self.mode = {
            1: "rm_system_pages",
            2: "rm_system_pages",
            3: "rm_dmabuf_import",
            4: "rm_imported_sgt",
            5: "rm_dma",
        }[role]
        self.extra_atomic_zero_rows = set(self.test_arrays[33].values())
        self.linked_tables[26] = ({}, 8)

    def instructions(self, kind):
        return target.instructions(
            17,
            18,
            19,
            self.scope.group_id,
            self.scope.level,
            kind,
            rm=True,
            **{self.mode: True},
            rm_resource_generation=(21, 19, 23),
            rm_page_backings=(24, 25) if self.role == 5 else None,
            rm_import_backing=24 if self.role == 4 else None,
            rm_sgt_backing=26 if self.role == 5 else None,
            rm_native_graph=(
                self.scope,
                30,
                31,
                32,
                33,
                self.role,
                *((4,) if self.compact_words else ()),
            ),
        )

    def enter(self, fd=5, **kw):
        if self.role == 3:
            return super().enter(fd=fd, **kw)
        kw.setdefault("group", self.scope.group_id)
        args = {
            1: (0x8000, 0x6000),
            2: (0x8000, 0x6000),
            4: (0x8000, 0x9000, 4, 0, 0x5000, 0xB000, 0xA000, 0),
            5: (0x8000, 4, 0x9000, 0, 0, 0x5000),
        }[self.role]
        self.put(0x5000, 0xA000)
        self.event("create-entry", tid=42, arguments=args, **kw)

    def release(self, pointer=0x6000, *, tid=100, status=0):
        if self.role != 4:
            return super().release(pointer, tid=tid, status=status)
        self.event(
            "destroy-entry", pid=99, tid=tid, group=999, arguments=(0x8000, 0x7000, 0x7008, pointer)
        )
        self.event("destroy-return", pid=99, tid=tid, group=999)

    def compact(self, index=1):
        return self.get(self.test_arrays[33][index])

    def resource_frames(self):
        header = b"".join(struct.pack("<Q", self.get(0x2000 + i * 8)) for i in range(8))
        raw = b"".join(struct.pack("<Q", self.compact(i)) for i in range(1025))
        return header * 2, raw


def scenario(selected=None, *, release=True):
    traces = [VM(i, selected) for i in range(1, 6)]
    for v in traces[:3]:
        v.enter()
        v.returned()
    sgt, dma = traces[3:]
    sgt.backing(1, 17)
    sgt.enter()
    sgt.returned()
    dma.backing(3, 17)
    dma.enter()
    dma.returned()
    if release:
        for v in reversed(traces):
            v.release()
    traces[0].finish()
    native = traces[0].native.projection()
    pairs = [v.resource_frames() for v in traces]
    projection = dict(
        mode=m.MODE,
        frames=(*native["frames"], *[p[0] for p in pairs], *[p[1] for p in pairs]),
        status=native["status"],
    )
    return traces, projection


@pytest.mark.parametrize("release", [False, True])
def test_original_import_SGT_DMA_and_page_generations_survive_safe_packed_roundtrip(release):
    traces, raw = scenario(release=release)
    scope = traces[0].scope
    value = m.decode(raw, scope, current=lambda: scope)
    assert len(value.resources) == 5 and sum(map(len, raw["frames"])) == 90904
    page, contig, imported, sgt, dma = value.resources
    assert sgt.parent_kind == "import" and sgt.parent_generation == imported.generation
    assert dma.parent_kind == "SGT" and dma.parent_generation == sgt.generation
    assert sgt.invocation == dma.invocation == imported.invocation == (scope.capture_epoch, 3)
    assert all(r.native_release_observed is release and not r.unresolved for r in value.resources)
    assert all(getattr(value, f.name) is False for f in fields(value) if not f.init)
    for v in traces:
        assert v.get(0x50000 + 32) == 0
        assert all(
            len(v.instructions(k)) // 8 < 512
            for k in ("create-entry", "create-return", "destroy-entry", "destroy-return")
        )


@pytest.mark.parametrize("role", [4, 5])
@pytest.mark.parametrize("change", ["retired-entry", "retired-return", "reuse", "missing"])
def test_same_original_parent_stamp_rechecked_not_late_pointer_match(role, change):
    v = VM(role)
    parentkind = 1 if role == 4 else 3
    v.backing(parentkind, 17)
    v.enter()
    if change == "missing":
        v.linked_tables[23 + parentkind][0].clear()
    else:
        v.backing(parentkind, {"retired-entry": 18, "retired-return": 19, "reuse": 33}[change])
    v.returned()
    assert v.counts[4] and not v.objects and v.compact() == 0


@pytest.mark.parametrize("role", [4, 5])
def test_absent_at_entry_never_adopts_later_parent(role):
    v = VM(role)
    v.enter()
    v.backing(1 if role == 4 else 3, 17)
    v.returned()
    assert v.compact() == 3 and v.history(1)[7] == 0 and not v.counts[4]


@pytest.mark.parametrize("role", [1, 2, 3, 4, 5])
def test_pointer_reuse_retains_every_original_generation_and_parent_word(role):
    v = VM(role)
    if role in {4, 5}:
        v.backing(1 if role == 4 else 3, 17)
    v.enter()
    v.returned()
    v.release()
    old = v.compact()
    v.enter()
    v.returned()
    assert v.compact() == old and (old & 255) == 27 and (v.compact(2) & 255) == 3
    assert v.history(1)[2] == 27 and v.history(2)[2] == 3


@pytest.mark.parametrize("phase", [0, 1, 11, 31])
@pytest.mark.parametrize("index", range(5))
def test_partial_or_missing_compact_row_never_becomes_chain(index, phase):
    traces, raw = scenario()
    frames = list(raw["frames"])
    data = bytearray(frames[8 + index])
    word = struct.unpack_from("<Q", data, 8)[0]
    struct.pack_into("<Q", data, 8, (word & ~255) | phase)
    frames[8 + index] = bytes(data)
    raw["frames"] = tuple(frames)
    with pytest.raises(DiagnosticError):
        m.decode(raw, traces[0].scope, current=lambda: traces[0].scope)


@pytest.mark.parametrize("parent", [0, 2, 1025])
def test_forged_or_missing_parent_generation_cannot_join_by_native_invocation(parent):
    traces, raw = scenario()
    frames = list(raw["frames"])
    data = bytearray(frames[12])
    struct.pack_into("<Q", data, 8, (parent << 12) | (3 << 8) | 27)
    frames[12] = bytes(data)
    raw["frames"] = tuple(frames)
    with pytest.raises(DiagnosticError):
        m.decode(raw, traces[0].scope, current=lambda: traces[0].scope)


@pytest.mark.parametrize("role", [1, 2, 3, 4, 5])
def test_compact_mirror_CAS_conflict_is_sticky_and_never_overwrites(role):
    v = VM(role)
    v.put(v.test_arrays[33][1], 12345)
    v.enter()
    v.returned()
    assert v.compact() == 12345 and v.counts[4] and not v.objects
