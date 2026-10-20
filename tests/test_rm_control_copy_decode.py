"""Synthetic pre-COMMIT composition; no actual Raw rewritten or GPU proof."""

import struct
from copy import deepcopy
from dataclasses import fields

import pytest
from gpu_platform_agent import rm_control_copy_decode as m
from gpu_platform_agent import rm_control_copy_program as p
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_rm_control_copy_program import prefix
from test_rm_subdevice_queries import material as prior_material
from test_rm_task_page_origins import tracescope


def material(scope=None, *, count=2, serialized=True):
    scope = tracescope() if scope is None else scope
    raw = prior_material(scope, spec=(0x2081, 0x20810108, 992, "opaque"))
    fs = list(raw["frames"])
    worker = struct.unpack_from("<Q", fs[1], 256 + 8)[0]
    old = m.context.decode(raw, scope, current=lambda: scope)
    bindings = old.original.original.original.original.lineage.tasks.invocations
    task_id = next(b.task_generation[1] for b in bindings if b.invocation[1] == 3)
    header = struct.pack("<8Q", count, count, 0, 2 * count, 0, 0, 0, 0)
    rows = bytearray(p.LIMIT * p.RECORD_BYTES)
    for i in range(count):
        data = bytearray(
            prefix(params=1008 if serialized else 992, rpc_flags=2 if serialized else 0)
        )
        data[80:92] = fs[1][256 + 48 : 256 + 60]
        struct.pack_into(
            "<4Q2I3Q",
            rows,
            i * p.RECORD_BYTES,
            i + 1,
            3,
            worker,
            task_id,
            120,
            (p.TX if i % 2 == 0 else p.RX) | p.CONTROL,
            2 * i + 1,
            2 * i + 2,
            2,
        )
        rows[i * p.RECORD_BYTES + 64 : i * p.RECORD_BYTES + 184] = data
        rows[i * p.RECORD_BYTES + 184 : (i + 1) * p.RECORD_BYTES] = data
    return dict(
        raw,
        mode=wire.CONTROL_COPY_MODE,
        frames=(*fs, header + header, bytes(rows), bytes(p.LIMIT * p.UNBOUND_BYTES)),
    )


@pytest.mark.parametrize("fault", [None, "worker", "task", "direction", "tail", "overflow"])
def test_unbound_entry_remains_an_obligation_not_a_completed_native_or_queue_pair(fault):
    scope = tracescope()
    raw = material(scope)
    fs = list(raw["frames"])
    header, entries = bytearray(fs[24]), bytearray(fs[26])
    worker, task = struct.unpack_from("<2Q", fs[25], 16)
    for at in (56, 120):
        struct.pack_into("<Q", header, at, p.LIMIT + 1 if fault == "overflow" else 1)
    struct.pack_into(
        "<Q2I",
        entries,
        0,
        worker + 1 if fault == "worker" else worker,
        999 if fault == "task" else task,
        0 if fault == "direction" else p.TX,
    )
    if fault == "tail":
        entries[-1] = 1
    fs[24], fs[26] = bytes(header), bytes(entries)
    if fault:
        with pytest.raises(ValueError):
            m.decode(dict(raw, frames=tuple(fs)), scope, current=lambda: scope)
    else:
        result = m.decode(dict(raw, frames=tuple(fs)), scope, current=lambda: scope)
        assert len(result.copies) == 2 and len(result.unbound_entries) == 1
        entry = result.unbound_entries[0]
        assert entry.native_invocation_unobserved and not entry.return_or_completion_verified
        assert not entry.physical_authority and not entry.accounting_eligible


@pytest.mark.parametrize("serialized", [False, True])
def test_full_public_header_is_original_interval_not_payload_query_queue_or_firmware_completion(
    serialized,
):
    scope = tracescope()
    raw = material(scope, serialized=serialized)
    before = deepcopy(raw)
    result = m.decode(raw, scope, current=lambda: scope)
    assert [r.direction for r in result.copies] == ["tx", "rx"]
    for r in result.copies:
        assert r.invocation == (scope.capture_epoch, 3)
        assert (
            r.task_generation
            == result.original.original.original.original.original.lineage.tasks.invocations[
                2
            ].task_generation
        )
        assert (
            r.control_header_observed and r.original_control_scalars_match and r.reserved_was_zero
        )
        assert r.control_status == 0 and r.original_params_size == 992
        assert r.wire_params_size == (1008 if serialized else 992)
        assert all(getattr(r, f.name) is False for f in fields(r) if not f.init)
        assert any("queue-incarnation" in issue for issue in r.unresolved)
    prior = result.original.original.original.original
    assert not prior.policy_history.core_controls
    assert (3, "unclassified-control") in prior.allocations.references.unresolved
    assert not result.physical_authority and not result.accounting_eligible and raw == before


@pytest.mark.parametrize(
    "fault",
    [
        "mode",
        "shape",
        "count",
        "clock",
        "open",
        "head-change",
        "sequence",
        "call",
        "worker",
        "task",
        "length",
        "flags",
        "partial",
        "changed",
        "time",
        "reserved-export",
        "tail",
        "current",
    ],
)
def test_noncanonical_partial_or_changed_original_copy_never_repaired_or_adopted(fault):
    scope = tracescope()
    raw = material(scope)
    fs = list(raw["frames"])
    header, rows = bytearray(fs[24]), bytearray(fs[25])
    if fault == "mode":
        raw["mode"] = wire.CLIENT_CONTEXT_MODE
    elif fault == "shape":
        fs = fs[:-1]
    elif fault in {"count", "clock", "open"}:
        at, value = {"count": (0, p.LIMIT + 1), "clock": (24, 99), "open": (40, 1)}[fault]
        for shift in (0, 64):
            struct.pack_into("<Q", header, shift + at, value)
    elif fault == "head-change":
        header[64] ^= 1
    elif fault in {"sequence", "call", "worker", "task", "partial", "time"}:
        at = {"sequence": 0, "call": 8, "worker": 16, "task": 24, "partial": 56, "time": 48}[fault]
        struct.pack_into("<Q", rows, at, 1 if fault == "partial" else 99)
    elif fault == "length":
        struct.pack_into("<I", rows, 32, 112)
    elif fault == "flags":
        struct.pack_into("<I", rows, 36, p.TX | p.CONTROL | p.MISMATCH)
    elif fault == "changed":
        rows[184 + 88] ^= 1
    elif fault == "reserved-export":
        for start in (64, 184):
            struct.pack_into("<Q", rows, start + 112, 0xFFFF000034000000)
    elif fault == "tail":
        rows[-1] = 1
    if fault != "shape":
        fs[24], fs[25] = bytes(header), bytes(rows)
    with pytest.raises(ValueError):
        m.decode(
            dict(raw, frames=tuple(fs)),
            scope,
            current=lambda: None if fault == "current" else scope,
        )


@pytest.mark.parametrize(
    "kind", ["opaque", "unsupported", "reserved", "body-mismatch", "inner-control"]
)
def test_unknowns_stay_explicit_and_do_not_become_central_effect_or_release_evidence(kind):
    scope = tracescope()
    raw = material(scope)
    fs, rows = list(raw["frames"]), bytearray(raw["frames"][25])
    for i in range(2):
        base = i * p.RECORD_BYTES
        flags = p.TX if i == 0 else p.RX
        length = 120
        data = bytearray(rows[base + 64 : base + 184])
        if kind == "opaque":
            length, flags = 80, flags | p.OPAQUE
            data[80:] = bytes(40)
            struct.pack_into("<I", data, 60, 10)
        elif kind == "unsupported":
            length, flags, data = 0, flags | p.UNSUPPORTED, bytearray(120)
        else:
            flags |= p.CONTROL
            if kind == "reserved":
                flags |= p.RESERVED
            if kind == "body-mismatch":
                struct.pack_into("<I", data, 56, 72)
            if kind == "inner-control":
                struct.pack_into("<I", data, 88, 0x1234)
        struct.pack_into("<2I", rows, base + 32, length, flags)
        rows[base + 64 : base + 184] = rows[base + 184 : base + 304] = data
    fs[25] = bytes(rows)
    result = m.decode(dict(raw, frames=tuple(fs)), scope, current=lambda: scope)
    assert len(result.copies) == 2 and all(not c.accounting_eligible for c in result.copies)
    if kind == "reserved":
        assert all(c.reserved_was_zero is False for c in result.copies)
    if kind == "inner-control":
        assert all(not c.original_control_scalars_match for c in result.copies)


def test_empty_table_is_no_observed_copies_not_absence_of_firmware_effects():
    scope = tracescope()
    result = m.decode(material(scope, count=0), scope, current=lambda: scope)
    assert result.copies == () and not result.physical_authority and not result.accounting_eligible
