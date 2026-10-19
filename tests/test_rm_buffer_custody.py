"""CPU public event ABI/original maps; NOT actual or physical proof."""

import struct
from dataclasses import fields

import pytest
from gpu_platform_agent import rm_buffer_custody_decode as m
from gpu_platform_agent import rm_buffer_custody_program as p
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from test_rm_native_graph import VM as GraphVM

OPS, BUFFER = 0xFFFF000012340000, 0xFFFF000088000000


class VM(GraphVM):
    def __init__(self, selected=None):
        super().__init__(3, selected, compact=True)
        self.buffer_event = None
        self.test_arrays.update(
            {
                40: {0: 0x90000},
                44: {i: 0xA0000 + i * 4 for i in range(1025)},
                45: {i: 0xB0000 + i * 8 for i in range(256)},
            }
        )
        self.test_arrays.update({50 + i: {0: 0x91000 + i * 64} for i in range(3)})
        self.linked_tables.update({43: ({}, 8), **{53 + i: ({}, 48) for i in range(3)}})
        self.extra_atomic_fetch_states = {0x90000}
        self.extra_atomic_states.update(0x91000 + i * 64 for i in range(3))
        self.extra_atomic_zero_rows.update(
            [*self.test_arrays[44].values(), *self.test_arrays[45].values()]
        )
        self.public_read_addresses = {0x70010}
        for fd in (40, 44, 45, 50, 51, 52):
            for address in self.test_arrays[fd].values():
                self.write(address, bytes(64 if fd in (50, 51, 52) else 8))

    def instructions(self, kind):
        if self.buffer_event is None:
            return super().instructions(kind)
        i = ("birth", "get", "release").index(self.buffer_event)
        return p.instructions(
            50 + i,
            53 + i,
            self.scope,
            (30, 31, 32),
            (40, 43, 44, 45),
            18,
            41 << 32 | 42,
            OPS,
            self.buffer_event,
            kind.split("-")[-1],
        )

    def callback(self, event, kind, *, result=0, args=(), tid=42, pid=41, ops=OPS):
        self.buffer_event = event
        self.put(0x70010, ops)
        prefix = "destroy" if event == "release" else "create"
        try:
            self.event(
                prefix + "-" + kind,
                tid=tid,
                pid=pid,
                group=self.scope.group_id,
                arguments=args if kind == "entry" else None,
                status=result,
            )
        finally:
            self.buffer_event = None
        self.extra_atomic_zero_rows.update(self.linked_tables[43][0].values())

    def birth(self, result=BUFFER):
        self.callback("birth", "entry", args=(0x70000,))
        self.callback("birth", "return", result=result)

    def get_buffer(self, fd=5, result=BUFFER):
        self.callback("get", "entry", args=(fd,))
        self.callback("get", "return", result=result)

    def release_buffer(self, pointer=BUFFER):
        self.callback("release", "entry", args=(pointer,), tid=100, pid=99)
        self.callback("release", "return", tid=100, pid=99)

    def errors(self, event):
        return self.get(0x91000 + ("birth", "get", "release").index(event) * 64 + 48)


def test_observed_buffer_birth_and_original_native_import_get_same_object():
    v = VM()
    v.birth()
    v.enter()
    v.get_buffer()
    v.returned()
    v.release()
    v.release_buffer()
    assert v.get(0x90000) == 1 and v.get(v.test_arrays[44][1], 4) == 27
    assert v.get(v.test_arrays[45][2]) == 259 and v.compact() & 255 == 27
    assert all(not v.errors(e) for e in ("birth", "get", "release"))
    assert v.get(0x50000 + 32) == 0
    for e in ("birth", "get", "release"):
        v.buffer_event = e
        assert all(len(v.instructions(k)) // 8 < 512 for k in ("create-entry", "create-return"))


def test_unobserved_birth_stays_zero_and_never_adopts_later_export():
    v = VM()
    v.enter()
    v.get_buffer()
    v.birth()
    v.returned()
    assert v.get(v.test_arrays[45][2]) == 3 and not v.errors("get")


def test_retired_pointer_reuse_keeps_both_generations():
    v = VM()
    v.birth()
    v.release_buffer()
    v.birth()
    assert [v.get(v.test_arrays[44][i], 4) for i in (1, 2)] == [27, 3]
    assert v.get(next(iter(v.linked_tables[43][0].values()))) == (2 << 8 | 3)


@pytest.mark.parametrize("result", [0, 2**64 - 1, 2**64 - 4095])
@pytest.mark.parametrize("event", ["birth", "get"])
def test_null_or_ERR_return_is_gap_not_new_object(event, result):
    v = VM()
    if event == "get":
        v.enter()
    v.callback(event, "entry", args=(5,) if event == "get" else (0x70000,))
    v.callback(event, "return", result=result)
    assert v.errors(event) and not v.get(0x90000)
    assert v.get(0x50000 + 32) == 0


@pytest.mark.parametrize("field", [24, 72, 80, 88])
def test_original_import_entry_mutation_cannot_be_adopted_at_get_return(field):
    v = VM()
    v.birth()
    v.enter()
    v.callback("get", "entry", args=(5,))
    frame = v.threads[(41 << 32 | 42) | (1 << 63)]
    v.put(frame + field, v.get(frame + field) + 1)
    v.callback("get", "return", result=BUFFER)
    assert v.errors("get") and not v.get(v.test_arrays[45][2])


def test_duplicate_lookup_same_native_slot_is_one_shot_and_preserves_first():
    v = VM()
    v.birth()
    v.enter()
    v.get_buffer()
    first = v.get(v.test_arrays[45][2])
    v.get_buffer()
    assert v.errors("get") and first == v.get(v.test_arrays[45][2]) == 259


def test_live_pointer_collision_never_overwrites_original_generation():
    v = VM()
    v.birth()
    address = next(iter(v.linked_tables[43][0].values()))
    old = v.get(address)
    v.birth()
    assert v.errors("birth") and v.get(address) == old and v.get(0x90000) == 2


def test_get_wrong_FD_in_same_process_is_gap():
    v = VM()
    v.birth()
    v.enter(fd=5)
    v.get_buffer(fd=6)
    assert v.errors("get") and not v.get(v.test_arrays[45][2])


def test_old_process_or_foreign_ops_cannot_create_birth():
    v = VM()
    for options in ({"pid": 42}, {"ops": OPS + 8}):
        v.callback("birth", "entry", args=(0x70000,), **options)
        v.callback("birth", "return", result=BUFFER, **options)
    assert not v.get(0x90000) and not v.errors("birth")


def test_duplicate_FD_lookup_is_actual_object_not_original_number_join():
    v = VM()
    v.birth()
    v.enter(fd=7)
    v.get_buffer(fd=7)
    v.returned()
    assert v.get(v.test_arrays[45][2]) == 259 and not v.errors("get")


def test_partial_release_or_replaced_object_stamp_cannot_retire_another_generation():
    v = VM()
    v.birth()
    v.callback("release", "entry", args=(BUFFER,), tid=100, pid=99)
    address = next(iter(v.linked_tables[43][0].values()))
    v.put(address, (2 << 8) | 11)
    v.callback("release", "return", tid=100, pid=99)
    assert v.errors("release") and v.get(v.test_arrays[44][1], 4) == 11
    assert v.get(address) == (2 << 8) | 11


def test_retired_pointer_at_get_is_gap_not_late_rebirth():
    v = VM()
    v.birth()
    v.release_buffer()
    v.enter()
    v.get_buffer()
    assert v.errors("get") and not v.get(v.test_arrays[45][2])


def test_full_capture_never_reuses_old_ordinal():
    v = VM()
    v.put(0x90000, 1024)
    v.birth()
    assert v.errors("birth") and v.get(0x90000) == 1025 and not v.linked_tables[43][0]


def test_nested_export_cannot_share_or_replace_original_entry_frame():
    v = VM()
    v.callback("birth", "entry", args=(0x70000,))
    v.callback("birth", "entry", args=(0x70000,))
    assert v.errors("birth") and len(v.linked_tables[53][0]) == 1


def test_seal_race_preserves_partial_get_instead_of_reopening_admission():
    v = VM()
    v.birth()
    v.enter()
    v.callback("get", "entry", args=(5,))
    v.put(0x50000 + 8, 2)
    v.callback("get", "return", result=BUFFER)
    assert v.get(0x50000 + 32) == 0 and not v.get(v.test_arrays[45][2])
    assert v.get(0x91040 + 16) == 1 and v.get(0x91040 + 24) == 0


def scenario(selected=None, *, _vm=VM):
    traces = [GraphVM(i, selected, compact=True) if i != 3 else _vm(selected) for i in range(1, 6)]
    imported = traces[2]
    imported.birth()
    for v in traces[:3]:
        v.enter()
        if v is imported:
            v.get_buffer()
        v.returned()
    for v, parent in ((traces[3], 1), (traces[4], 3)):
        v.backing(parent, 17)
        v.enter()
        v.returned()
    for v in reversed(traces):
        v.release()
    imported.release_buffer()
    traces[0].finish()
    native = traces[0].native.projection()
    pairs = [v.resource_frames() for v in traces]
    headers = b"".join(
        b"".join(struct.pack("<Q", imported.get(0x91000 + i * 64 + j * 8)) for j in range(8)) * 2
        for i in range(3)
    )
    safe = b"".join(
        struct.pack("<I", imported.get(imported.test_arrays[44][i], 4)) for i in range(1025)
    )
    gets = b"".join(
        struct.pack("<Q", imported.get(imported.test_arrays[45][i])) for i in range(256)
    )
    process = struct.pack("<7Q", 41 << 32 | 42, 1, 0, 0, 100, 200, traces[0].scope.group_id)
    raw = dict(
        mode=m.MODE,
        frames=(
            *native["frames"],
            *[pair[0] for pair in pairs],
            *[
                b"".join(struct.pack("<I", v) for (v,) in struct.iter_unpack("<Q", pair[1]))
                for pair in pairs
            ],
            headers + struct.pack("<Q", 1),
            safe,
            gets,
            process,
        ),
        status=native["status"],
    )
    return traces, raw


def test_committed_birth_get_graph_roundtrip_no_physical_or_source_promotion():
    traces, raw = scenario()
    scope = traces[0].scope
    result = m.decode(raw, scope, current=lambda: scope)
    assert sum(map(len, raw["frames"])) == 77000
    assert len(result.buffers) == len(result.imports) == 1 and len(result.graph.resources) == 5
    assert result.buffers[0].generation == result.imports[0].buffer_generation
    assert result.buffers[0].release_callback_returned and not result.imports[0].unresolved
    assert all(getattr(result, f.name) is False for f in fields(result) if not f.init)


@pytest.mark.parametrize(
    "fault",
    [
        "header",
        "counter",
        "partial",
        "tail",
        "zero-row",
        "get-phase",
        "get-missing",
        "get-overflow",
        "worker",
        "birth",
        "group",
    ],
)
def test_malformed_or_missing_original_custody_never_becomes_valid(fault):
    traces, raw = scenario()
    frames = list(raw["frames"])
    if fault in {"header", "counter"}:
        b = bytearray(frames[13])
        struct.pack_into("<Q", b, 0 if fault == "header" else 384, 1025)
        frames[13] = bytes(b)
    elif fault in {"partial", "tail", "zero-row"}:
        b = bytearray(frames[14])
        struct.pack_into("<I", b, {"partial": 4, "tail": 8, "zero-row": 0}[fault], 11)
        frames[14] = bytes(b)
    elif fault in {"get-phase", "get-missing", "get-overflow"}:
        b = bytearray(frames[15])
        struct.pack_into(
            "<Q",
            b,
            16,
            {"get-phase": 257, "get-missing": 0, "get-overflow": (1025 << 8) | 3}[fault],
        )
        frames[15] = bytes(b)
    else:
        b = bytearray(frames[16])
        struct.pack_into("<Q", b, {"worker": 0, "birth": 8, "group": 48}[fault], 0)
        frames[16] = bytes(b)
    raw["frames"] = tuple(frames)
    with pytest.raises(DiagnosticError):
        m.decode(raw, traces[0].scope, current=lambda: traces[0].scope)
