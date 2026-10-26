"""Synthetic NEW41 and CPU producer output, never a real source/GPU proof."""

import struct
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import fields, replace

import pytest
from gpu_platform_agent import rm_client_storage_decode as m
from gpu_platform_agent import rm_page_guard_decode as page_guards
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from mapping_context_fixtures import material as original39
from test_rm_client_storage_program import VM
from test_rm_client_storage_reuse import again, retired
from test_rm_task_page_origins import tracescope


@pytest.fixture(scope="module")
def material():
    scope = tracescope()
    original = original39(scope)
    v = VM()
    v.born()
    retired(v)
    return scope, dict(
        mode=m.MODE,
        frames=(
            *original["frames"],
            v.read(v.STORAGE_COUNTERS, 32) * 2,
            v.read(v.STORAGE_ROWS, 2048),
        ),
        status=original["status"],
    )


def test_one_original_Root_parse_and_producer_rows_do_not_erase_original39(material, monkeypatch):
    scope, raw = material
    saved, calls = deepcopy(raw), []
    decode = m.context.root.decode

    def once(*args, **kw):
        calls.append(1)
        return decode(*args, **kw)

    monkeypatch.setattr(m.context.root, "decode", once)
    value = m.decode(raw, scope, current=lambda: scope)
    assert raw == saved and calls == [1]
    assert len(raw["frames"]) == 41 and sum(map(len, raw["frames"])) == 361104
    (storage,) = value.storage
    assert storage.original_Root is value.original.original.roots[0]
    assert (storage.ordinal, storage.born, storage.free_entered, storage.free_returned) == (
        1,
        1,
        2,
        3,
    )
    assert storage.freed_on_other_worker and storage.predecessor is None
    assert storage.unresolved and not value.unobserved_roots
    assert value.original.mapping.original_mmaps is value.original.joint.original
    for obj in (value, storage, value.original):
        assert all(getattr(obj, f.name) is False for f in fields(obj) if not f.init)


@pytest.mark.parametrize("resource", [0, 1])
@pytest.mark.parametrize("count", [1, 2])
def test_retained_guard_error_is_diagnostic_not_empty_storage_success(material, resource, count):
    # Regression shape from actual active64: zero probe misses/clean Raw do NOT
    # forgive a typed page create-entry rejection. Bytes here remain SYNTHETIC;
    # the actual private response is neither copied into fixtures nor repaired.
    scope, original = material
    frames = list(original["frames"])
    head = bytearray(frames[3 + resource][:64])
    struct.pack_into("<Q", head, 48, count)
    frames[3 + resource] = bytes(head) * 2
    table = bytearray(frames[20 + resource])
    struct.pack_into("<3Q", table, 14 * 24, count, 0, 0)
    frames[20 + resource] = bytes(table)
    raw = dict(original, frames=tuple(frames))
    saved = deepcopy(raw)
    report = page_guards.diagnose_native(
        dict(raw, mode=wire.TASK_LINEAGE_LARGE_MODE, frames=raw["frames"][:20]),
        raw["frames"][20:22],
        scope,
        current=lambda: scope,
    )
    row = report["resources"][resource]
    assert row["original_errors"] == row["errors_accounted"] == count
    assert row["sites"] == [dict(phase="create-entry", reason="unclassified_guard", count=count)]
    assert report["typed_chain_rejection_preserved"] is True
    assert report["physical_release_or_accounting_or_execution_authority"] is False
    with pytest.raises(ValueError, match="rm-native-resource-chain"):
        m.decode(raw, scope, current=lambda: scope)
    assert raw == saved


@pytest.mark.parametrize("resource", [0, 1])
def test_guard_error_without_matching_diagnostic_cannot_be_forgiven(material, resource):
    scope, original = material
    frames = list(original["frames"])
    head = bytearray(frames[3 + resource][:64])
    struct.pack_into("<Q", head, 48, 1)
    frames[3 + resource] = bytes(head) * 2
    raw = dict(original, frames=tuple(frames))
    saved = deepcopy(raw)
    with pytest.raises(ValueError):
        page_guards.diagnose_native(
            dict(raw, mode=wire.TASK_LINEAGE_LARGE_MODE, frames=raw["frames"][:20]),
            raw["frames"][20:22],
            scope,
            current=lambda: scope,
        )
    # Counter/table mismatch rejects in the earlier guard parser, before the
    # native chain parser. Do not require that later parser to run or relax it.
    with pytest.raises(ValueError, match="RMDestructorProbeRejected"):
        m.decode(raw, scope, current=lambda: scope)
    assert raw == saved


@pytest.mark.parametrize("phase", [0, 1, 3, 7])
def test_unobserved_pending_and_return_are_distinct_not_return_or_authority(material, phase):
    scope, raw = material
    v = VM()
    if phase:
        v.born()
    if phase in {3, 7}:
        v.free()
    if phase == 7:
        v.free("free-return")
    projection = dict(
        raw,
        frames=(
            *raw["frames"][:39],
            v.read(v.STORAGE_COUNTERS, 32) * 2,
            v.read(v.STORAGE_ROWS, 2048),
        ),
    )
    value = m.decode(projection, scope, current=lambda: scope)
    assert len(value.storage) == int(bool(phase))
    assert len(value.unobserved_roots) == int(not phase)
    if phase:
        row = value.storage[0]
        assert (row.free_entered is not None) == (phase in {3, 7})
        assert (row.free_returned is not None) == (phase == 7)
        assert ("storage-free-return-unobserved" in row.unresolved) == (phase != 7)
        assert not row.native_references_retired and not row.physical_authority


@pytest.mark.parametrize(
    "fault",
    [
        "mode",
        "old39",
        "old42",
        "mutable",
        "drift",
        "tail",
        "unstable",
        "original-gap",
        "missing-context",
        "phase",
        "native",
        "zero-birth",
        "entry",
        "return",
        "other",
        "reserved",
        "self-predecessor",
        "birth-count",
        "entry-count",
        "return-count",
        "clock",
    ],
)
def test_no_zero_fill_fallback_scope_join_or_partial_phase_repair(material, fault):
    scope, original = material
    raw = deepcopy(original)
    frames = list(raw["frames"])
    if fault == "mode":
        raw["mode"] = m.context.MODE
    elif fault == "old39":
        frames = frames[:39]
    elif fault == "old42":
        frames += [bytes(64)]
    elif fault == "mutable":
        frames[-1] = bytearray(frames[-1])
    elif fault == "drift":
        frames[-2] = bytes(32) + frames[-2][32:]
    elif fault == "tail":
        frames[-1] = frames[-1][:-1] + b"\x01"
    elif fault == "unstable":
        raw["status"]["stable"] = False
    elif fault == "original-gap":
        frames[0] = b"\x01" + frames[0][1:]
    elif fault == "missing-context":
        frames[37:39] = [bytes(64), bytes(3072)]
    elif fault.endswith("-count") or fault == "clock":
        at = {"birth-count": 0, "entry-count": 8, "return-count": 16, "clock": 24}[fault]
        frame = bytearray(frames[-2])
        for offset in (at, at + 32):
            struct.pack_into("<Q", frame, offset, 65 if fault != "clock" else 4)
        frames[-2] = bytes(frame)
    else:
        index, value = {
            "phase": (0, 5),
            "native": (1, 2),
            "zero-birth": (2, 0),
            "entry": (3, 1),
            "return": (4, 2),
            "other": (5, 2),
            "self-predecessor": (6, 1),
            "reserved": (7, 1),
        }[fault]
        frame = bytearray(frames[-1])
        struct.pack_into("<I", frame, index * 4, value)
        frames[-1] = bytes(frame)
    raw["frames"] = tuple(frames)
    with pytest.raises(ValueError):
        m.decode(raw, scope, current=lambda: scope)


@pytest.mark.parametrize("generations", [2, 3, 8, 64])
def test_CPU_generations_link_exact_original_ordinals_not_birth_index(material, generations):
    scope, raw = material
    original = m.context.decode(
        dict(raw, mode=m.context.MODE, frames=raw["frames"][:39]), scope, current=lambda: scope
    )
    v = VM()
    v.born()
    for index in range(generations):
        if index:
            again(v)
        retired(v)
    # Explicit synthetic Root inventory port, NOT a second independently joined capture.
    # Native ordinal3 is distinct from birth ordinal2, as with intervening non-Root calls.
    rows = bytearray(v.read(v.STORAGE_ROWS, 2048))
    ordinals = [1, *range(3, generations + 2)]
    for index, ordinal in enumerate(ordinals):
        struct.pack_into("<I", rows, index * 32 + 4, ordinal)
    template = original.original.roots[0]
    roots = tuple(replace(template, invocation=(scope.capture_epoch, n)) for n in ordinals)
    original = replace(original, original=replace(original.original, roots=roots))
    values, missing = m._tables(original, v.read(v.STORAGE_COUNTERS, 32) * 2, bytes(rows), scope)
    assert not missing and values[1].ordinal == 2 and values[1].original_Root is roots[1]
    assert roots[1].invocation[1] == 3
    assert all(r.predecessor is values[i - 1] for i, r in enumerate(values) if i)
    assert all(r.original_Root is roots[i] for i, r in enumerate(values))
    assert all(not r.physical_authority and not r.accounting_eligible for r in values)
    for failure in ("cycle", "pending-predecessor", "duplicate-native", "forked-chain", "order"):
        bad = bytearray(rows)
        if failure == "cycle":
            struct.pack_into("<I", bad, 32 + 24, 2)
        elif failure == "pending-predecessor":
            struct.pack_into("<I", bad, 0, 3)
            struct.pack_into("<I", bad, 16, 0)
        elif failure == "duplicate-native":
            struct.pack_into("<I", bad, 36, 1)
        elif failure == "forked-chain":
            if generations < 3:
                continue
            struct.pack_into("<I", bad, 64 + 24, 1)
        else:
            struct.pack_into("<I", bad, 32 + 8, 3)
        with pytest.raises(ValueError):
            m._tables(original, v.read(v.STORAGE_COUNTERS, 32) * 2, bytes(bad), scope)


@pytest.mark.parametrize("where", [1, 2])
def test_current_checks_bracket_entire_parse_and_namespace_expires(material, monkeypatch, where):
    scope, raw = material
    calls, retained = [], []
    original = m.context.decode

    def decode(*args, **kw):
        retained.append(kw["current"])
        with ThreadPoolExecutor(max_workers=1) as pool:
            with pytest.raises(ValueError):
                pool.submit(kw["current"]).result(timeout=5)
        return original(*args, **kw)

    def current():
        calls.append(1)
        return None if len(calls) == where else scope

    monkeypatch.setattr(m.context, "decode", decode)
    with pytest.raises(ValueError):
        m.decode(raw, scope, current=current)
    assert len(calls) == where
    for callback in retained:
        with pytest.raises(ValueError):
            callback()


def test_transport_contract_has_explicit_diagnostic_profile_not_authority():
    assert history.PROFILES[history.CLIENT_STORAGE_PROFILE] == m.MODE
    assert m.MODE not in history.PROFILES
    assert m.MODE == wire.CLIENT_STORAGE_MODE and wire.frame_sizes(m.MODE) == m.FRAME_SIZES
