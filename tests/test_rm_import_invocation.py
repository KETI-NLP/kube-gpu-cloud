"""CPU same original native slot/import maps, NOT actual GPU or source proof."""

import hashlib
import struct
from dataclasses import fields, replace

import pytest
from gpu_platform_agent import rm_import_invocation_decode as m
from gpu_platform_agent import runtime_target_driver_trace as target
from gpu_platform_agent.gsp_free_diagnostic import DiagnosticError
from test_rm_allocation_inventory import ROOT
from test_rm_allocation_inventory import VM as NativeVM
from test_rm_dispatch_completion import alloc, scope
from test_runtime_rm_resource_graph import VM as ImportVM


class VM(ImportVM):
    def __init__(self, selected=None):
        super().__init__("rm_dmabuf_import")
        self.scope = selected or replace(scope(), group_id=77, level=4)
        self.cgroup_level = self.scope.level
        self.native = NativeVM(self.scope)
        self.native.parents()
        self.native.begin(alloc(root=ROOT, parent=1001, obj=1003, klass=0x71))
        self.linked_tables[18] = (self.threads, 96)
        self.test_arrays.update(
            {30: {0: 0x50000}, 31: {2: 0x51000}, 33: {i: 0x60000 + i * 32 for i in range(1025)}}
        )
        self.linked_tables[32] = ({41 << 32 | 42: 0x52000}, 32)
        self.extra_atomic_states = {0x50000}
        self.extra_atomic_rows = set(self.test_arrays[33].values())
        self.write(0x50000, self.native.state)
        self.write(0x51000, self.native.read(self.native.RECORDS + 2 * 128, 128))
        self.write(0x52000, self.native.read(next(iter(self.native.hash.values())), 32))
        for a in self.extra_atomic_rows:
            self.write(a, bytes(32))

    def write(self, address, data):
        for i, byte in enumerate(data):
            self.put(address + i, byte, 1)

    def instructions(self, kind):
        return target.instructions(
            17,
            18,
            19,
            self.scope.group_id,
            self.scope.level,
            kind,
            rm=True,
            rm_dmabuf_import=True,
            rm_resource_generation=(21, 19, 23),
            rm_native_invocation=(self.scope, 30, 31, 32, 33),
        )

    def enter(self, fd=5, **kw):
        kw.setdefault("group", self.scope.group_id)
        self.event("create-entry", tid=42, arguments=(0x8000, fd, 0, 0, 0, 0x5000), **kw)

    def returned(self, pointer=0x6000, **kw):
        self.put(0x5000, pointer)
        self.event("create-return", tid=42, **kw)

    def bridge(self, index=1):
        return tuple(self.get(self.test_arrays[33][index] + i * 8) for i in range(4))

    def finish(self):
        self.native.end(alloc(root=ROOT, parent=1001, obj=1003, klass=0x71))
        self.native.close_root()
        assert self.native.seal() == 1

    def projection(self):
        self.finish()
        header = b"".join(struct.pack("<Q", self.get(0x2000 + i * 8)) for i in range(8))
        raw = b"".join(struct.pack("<4Q", *self.bridge(i)) for i in range(1025))
        native = self.native.projection()
        return dict(
            mode=m.MODE, frames=(*native["frames"], header * 2, raw), status=native["status"]
        )


def test_original_native_slot_not_FD_value_binds_import_and_positive_release():
    v = VM()
    v.enter()
    v.returned()
    assert v.bridge() == (3, 41 << 32 | 42, 3, 0)
    assert v.get(0x50000 + 32) == 0
    v.release(tid=88)
    assert v.bridge() == (3, 41 << 32 | 42, 27, 0)
    raw = v.projection()
    result = m.decode(raw, v.scope, current=lambda: v.scope)
    assert len(result.imports) == 1 and result.imports[0].invocation == (v.scope.capture_epoch, 3)
    assert result.imports[0].native_import_released
    assert result.allocations.backing_obligations[0].unresolved
    assert all(getattr(result, f.name) is False for f in fields(result) if not f.init)


@pytest.mark.parametrize(
    "change", ["slot", "arg-copy", "worker", "phase", "class", "source", "sealed"]
)
def test_entry_to_return_change_is_sticky_error_never_late_join(change):
    v = VM()
    v.enter()
    if change in {"slot", "arg-copy"}:
        v.put(0x52000 + ({"slot": 0, "arg-copy": 8}[change]), 100)
    elif change == "worker":
        v.put(0x51000 + 8, 1)
    elif change == "phase":
        v.put(0x51000 + 112, 2)
    elif change == "class":
        v.put(0x51000 + 60, 0x3E, 4)
    elif change == "source":
        v.put(0x50000, 999)
    else:
        v.put(0x50000 + 8, 2)
    v.returned()
    assert v.counts[4] or change in {"source", "sealed"}
    assert v.bridge() == (0, 0, 0, 0) and not v.objects
    assert v.get(0x50000 + 32) == 0


@pytest.mark.parametrize("missing", [32, 31])
def test_import_without_original_active_invocation_or_native_row_rejected(missing):
    v = VM()
    if missing == 32:
        v.linked_tables[32][0].clear()
    else:
        v.test_arrays[31].clear()
    v.enter()
    v.returned()
    assert v.counts[4] and not v.objects and v.bridge() == (0, 0, 0, 0)


def test_reused_import_address_keeps_old_binding_generation():
    v = VM()
    v.enter()
    v.returned()
    v.release(tid=88)
    first = v.bridge()
    v.enter()
    v.returned()
    assert v.bridge() == first and v.bridge(2) == (3, 41 << 32 | 42, 3, 0)
    assert v.history(1)[2] == 27 and v.history(2)[2] == 3


@pytest.mark.parametrize("phase", [0, 1, 11, 31])
def test_missing_partial_or_incompatible_binding_cannot_be_decoded(phase):
    v = VM()
    v.enter()
    v.returned()
    raw = v.projection()
    data = bytearray(raw["frames"][4])
    struct.pack_into("<Q", data, 32 + 16, phase)
    raw["frames"] = (*raw["frames"][:4], bytes(data))
    with pytest.raises(DiagnosticError):
        m.decode(raw, v.scope, current=lambda: v.scope)


@pytest.mark.parametrize(
    "bad",
    [(), (True, 30, 31, 32, 33), (scope(), 17, 31, 32, 33), (scope(), 30, 31, 32, True)],
)
def test_only_closed_original_distinct_map_binding_accepted(bad):
    with pytest.raises((ValueError, TypeError)):
        target.instructions(
            17,
            18,
            19,
            77,
            4,
            "create-entry",
            rm=True,
            rm_dmabuf_import=True,
            rm_resource_generation=(21, 19, 23),
            rm_native_invocation=bad,
        )


def test_input_FD_reuse_or_value_does_not_change_safe_original_binding_lane():
    values = []
    for fd in (0, 5, 779):
        v = VM()
        v.enter(fd=fd)
        v.returned()
        values.append(v.projection())
    assert values[0] == values[1] == values[2]


@pytest.mark.parametrize("fault", ["helper", "capacity", "binding-CAS", "native-seal-race"])
def test_failed_publication_consumed_and_native_callback_admission_balances(fault):
    v = VM()
    if fault == "helper":
        v.read_error = True
    if fault == "capacity":
        v.put(0xF000, 1024)
    if fault == "binding-CAS":
        v.put(v.test_arrays[33][1] + 16, 3)
    if fault == "native-seal-race":

        def race(fd):
            if fd == 32:
                assert v.get(0x50000 + 32) == 1
                v.put(0x50000 + 8, 2)

        v.before_linked_lookup = race
    v.enter()
    v.returned()
    assert v.counts[4] and not v.objects
    assert v.get(0x50000 + 32) == 0


@pytest.mark.parametrize(
    "change", ["header", "error", "count", "worker", "slot", "tail", "zero-row", "release-count"]
)
def test_original_safe_Raw_semantic_corruption_rejects_after_copy(change):
    v = VM()
    v.enter()
    v.returned()
    raw = v.projection()
    frames = list(raw["frames"])
    if change in {"header", "error", "count", "release-count"}:
        data = bytearray(frames[3])
        offset = {"header": 0, "error": 48, "count": 8, "release-count": 40}[change]
        struct.pack_into("<Q", data, offset, 99)
        if change != "header":
            data[64:] = data[:64]
        frames[3] = bytes(data)
    else:
        data = bytearray(frames[4])
        offset = {"worker": 40, "slot": 32, "tail": 56, "zero-row": 0}[change]
        struct.pack_into("<Q", data, offset, 99)
        frames[4] = bytes(data)
    raw["frames"] = tuple(frames)
    with pytest.raises(DiagnosticError):
        m.decode(raw, v.scope, current=lambda: v.scope)


def test_final_current_loss_after_native_and_import_decode_rejects():
    v = VM()
    v.enter()
    v.returned()
    raw = v.projection()
    calls = []

    def current():
        calls.append(1)
        return (
            v.scope
            if len(calls) < 4
            else replace(v.scope, source_revision=v.scope.source_revision + 1)
        )

    with pytest.raises(DiagnosticError):
        m.decode(raw, v.scope, current=current)


def test_successful_import_constructor_without_original_callback_is_not_empty_success():
    v = VM()
    raw = v.projection()
    with pytest.raises(DiagnosticError):
        m.decode(raw, v.scope, current=lambda: v.scope)


@pytest.mark.parametrize(
    "kind,expected",
    [
        ("destroy-return", "bd8f9c5736a4f99d0d3b331be7adfd347cfcf1dee5a0aa330ecec177c260ed08"),
        ("destroy-entry", "04b5a3ac3fb57d02245e7e0b2ece61b68f232c60816cedb437ef8ff7b4dd56a4"),
        ("create-return", "285d2aea671e68025af208d87de9662b1fc1294ac3a594dc0b83ad584565035d"),
        ("create-entry", "a2ef28d196d5ee19d1c7a01066014b36a1039aa6db746055c5f36e0083924319"),
    ],
)
def test_optional_binding_keeps_default_import_program_bytes_from_bcfef74(kind, expected):
    raw = target.instructions(
        17, 18, 19, 77, 4, kind, rm=True, rm_dmabuf_import=True, rm_resource_generation=(21, 19, 23)
    )
    assert hashlib.sha256(raw).hexdigest() == expected
    assert len(VM().instructions(kind)) // 8 < 512
