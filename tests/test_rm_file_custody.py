"""CPU callback order/CAS/Raw fixtures, not actual kernel or physical proof."""

import struct
from dataclasses import fields, replace

import pytest
from gpu_platform_agent import rm_file_custody_decode as m
from gpu_platform_agent import rm_file_custody_program as p
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from test_rm_buffer_custody import BUFFER, OPS
from test_rm_buffer_custody import VM as BufferVM
from test_rm_buffer_custody import scenario as buffer_scenario

FILE = 0xFFFF000099000000
EVENTS = ("birth", "get", "release", "file-release")


class VM(BufferVM):
    def __init__(self, selected=None):
        super().__init__(selected)
        self.test_arrays.update({47: {i: 0xC0000 + i * 4 for i in range(1025)}, 60: {0: 0x910C0}})
        self.linked_tables.update({46: ({}, 8), 56: ({}, 48)})
        self.extra_atomic_states.add(0x910C0)
        self.extra_atomic_zero_rows.update(self.test_arrays[47].values())
        self.public_read_addresses.add(BUFFER + 8)
        self.put(BUFFER + 8, FILE)
        for address in self.test_arrays[47].values():
            self.write(address, bytes(4))
        self.write(0x910C0, bytes(64))

    def instructions(self, kind):
        if self.buffer_event is None:
            return super().instructions(kind)
        i = EVENTS.index(self.buffer_event)
        return p.instructions(
            60 if i == 3 else 50 + i,
            (53, 54, 55, 56)[i],
            self.scope,
            (30, 31, 32),
            (40, 43, 44, 45, 46, 47),
            18,
            41 << 32 | 42,
            OPS,
            self.buffer_event,
            kind.split("-")[-1],
        )

    def callback(self, event, kind, **kw):
        if event != "file-release":
            result = super().callback(event, kind, **kw)
        else:
            self.buffer_event = event
            try:
                result = self.event(
                    "destroy-" + kind,
                    tid=kw.get("tid", 100),
                    pid=kw.get("pid", 99),
                    group=self.scope.group_id,
                    arguments=kw.get("args") if kind == "entry" else None,
                    status=kw.get("result", 0),
                )
            finally:
                self.buffer_event = None
        self.extra_atomic_zero_rows.update(self.linked_tables[46][0].values())
        return result

    def file_release(self, pointer=FILE, result=0):
        self.callback("file-release", "entry", args=(0xBAD, pointer))
        self.callback("file-release", "return", result=result)

    def release_buffer(self, pointer=BUFFER):
        self.file_release()
        super().release_buffer(pointer)

    def errors(self, event):
        return self.get(0x91000 + EVENTS.index(event) * 64 + 48)


def scenario(selected=None):
    traces, raw = buffer_scenario(selected, _vm=VM)
    v = traces[2]
    header = b"".join(struct.pack("<Q", v.get(0x910C0 + j * 8)) for j in range(8)) * 2
    safe = b"".join(struct.pack("<I", v.get(v.test_arrays[47][i], 4)) for i in range(1025))
    return traces, dict(raw, mode=m.MODE, frames=(*raw["frames"], header, safe))


def test_file_identity_born_get_native_generation_and_two_release_callbacks():
    traces, raw = scenario()
    v = traces[2]
    assert all(not v.errors(e) for e in EVENTS)
    value = m.decode(raw, v.scope, current=lambda: v.scope)
    assert value.files[0].generation == value.buffers.imports[0].buffer_generation
    assert value.files[0].file_release_callback_returned
    assert value.buffers.buffers[0].release_callback_returned
    assert all(getattr(value, f.name) is False for f in fields(value) if not f.init)
    assert len(raw["frames"]) == 19 and sum(map(len, raw["frames"])) == 81228


@pytest.mark.parametrize("pointer", [0, 2**64 - 1, 2**64 - 4095])
def test_invalid_public_file_is_gap_not_identity(pointer):
    v = VM()
    v.put(BUFFER + 8, pointer)
    v.birth()
    assert v.errors("birth") and not v.linked_tables[46][0]


def test_same_inode_or_fd_cannot_hide_changed_file_pointer_at_original_get():
    v = VM()
    v.birth()
    v.enter(fd=7)
    v.put(BUFFER + 8, FILE + 8)
    v.get_buffer(fd=7)
    assert v.errors("get")


def test_unobserved_birth_remains_zero_without_late_file_adoption():
    v = VM()
    v.enter()
    v.get_buffer()
    v.birth()
    assert not v.errors("get") and v.get(v.test_arrays[45][2]) == 3


def test_inner_callback_cannot_replace_file_release():
    v = VM()
    v.birth()
    BufferVM.release_buffer(v)
    assert v.errors("release") and v.get(v.test_arrays[44][1], 4) == 3


@pytest.mark.parametrize("result", [-1, -22, 1])
def test_nonzero_file_callback_return_keeps_partial_generation(result):
    v = VM()
    v.birth()
    v.file_release(result=result)
    assert v.errors("file-release") and v.get(v.test_arrays[47][1], 4) == 11


def test_retired_file_pointer_reuse_preserves_original_two_generations():
    v = VM()
    v.birth()
    v.release_buffer()
    v.birth()
    assert all(not v.errors(e) for e in EVENTS)
    assert [v.get(v.test_arrays[47][i], 4) for i in (1, 2)] == [27, 3]


def test_live_file_collision_is_gap_even_if_new_buffer_pointer_is_different():
    v = VM()
    v.birth()
    v.public_read_addresses.add(BUFFER + 16)
    v.put(BUFFER + 16, FILE)
    v.birth(result=BUFFER + 8)
    assert v.errors("birth")


def test_return_after_file_generation_replacement_cannot_retire_new_generation():
    v = VM()
    v.birth()
    v.callback("file-release", "entry", args=(0xBAD, FILE))
    address = next(iter(v.linked_tables[46][0].values()))
    v.put(address, (2 << 8) | 11)
    v.callback("file-release", "return")
    assert v.errors("file-release") and v.get(v.test_arrays[47][1], 4) == 11


def test_seal_during_file_callback_cannot_complete_or_reopen():
    v = VM()
    v.birth()
    v.callback("file-release", "entry", args=(0xBAD, FILE))
    v.put(0x50000 + 8, 2)
    v.callback("file-release", "return")
    assert v.get(v.test_arrays[47][1], 4) == 11 and not v.get(0x50000 + 32)


@pytest.mark.parametrize("field", [24, 72, 80, 88])
def test_file_lookup_rechecks_original_import_frame_not_just_file(field):
    v = VM()
    v.birth()
    v.enter()
    v.callback("get", "entry", args=(5,))
    address = v.threads[(41 << 32 | 42) | (1 << 63)]
    v.put(address + field, v.get(address + field) + 1)
    v.callback("get", "return", result=BUFFER)
    assert v.errors("get")


def test_public_file_read_failure_retains_error_and_cannot_publish_identity():
    v = VM()
    v.callback("birth", "entry", args=(0x70000,))
    v.read_error = True
    v.callback("birth", "return", result=BUFFER)
    assert v.errors("birth") and not v.linked_tables[46][0]


def test_file_retired_before_exporter_callback_cannot_reuse_ordinal():
    v = VM()
    v.birth()
    v.file_release()
    v.public_read_addresses.add(BUFFER + 16)
    v.put(BUFFER + 16, FILE)
    v.birth(result=BUFFER + 8)
    assert v.errors("birth") and v.get(v.test_arrays[47][1], 4) == 27


@pytest.mark.parametrize(
    "fault", ["header", "partial", "zero", "tail", "missing", "count", "current"]
)
def test_partial_or_forged_file_raw_never_qualifies(fault):
    traces, raw = scenario()
    frames = list(raw["frames"])
    if fault in {"header", "count"}:
        b = bytearray(frames[17])
        struct.pack_into("<Q", b, 48 if fault == "header" else 16, 1 if fault == "header" else 0)
        frames[17] = bytes(b)
    elif fault != "current":
        b = bytearray(frames[18])
        struct.pack_into(
            "<I",
            b,
            {"partial": 4, "zero": 0, "tail": 8, "missing": 4}[fault],
            0 if fault == "missing" else 11,
        )
        frames[18] = bytes(b)
    raw["frames"] = tuple(frames)
    scope = traces[0].scope
    with pytest.raises(DiagnosticError):
        m.decode(
            raw,
            scope,
            current=lambda: (
                replace(scope, group_id=scope.group_id + 1) if fault == "current" else scope
            ),
        )
