"""Synthetic native scalars; real signatures and bounded protocol replay."""

import hashlib
from copy import deepcopy

import pytest
from gpu_platform_agent.runtime_gsp_observation import projection_rows
from gpu_platform_evidence import canonical, digest, generate
from gpu_platform_evidence import gsp_observation as original
from gpu_platform_evidence import gsp_observation_chunks as chunks
from gpu_platform_evidence import runtime_dispatch as native
from gpu_platform_evidence import runtime_gsp_diagnostic as gsp
from gpu_platform_evidence.boundary_events import signed as native_signed
from gpu_platform_evidence.observation import MAX_BYTES, signed, verify
from test_gsp_observation import diagnostics, rechain
from test_observation_ingest import registration


def history(reg, *, material=None):
    _, old, key = diagnostics(reg)
    frames = material or (bytes(80), bytes(65536))  # intentionally NOT semantic GPU proof
    records, previous = [], "0" * 64
    for record in old["records"]:
        body = deepcopy(record["body"])
        value = body["payload"]
        value["mode"] = gsp.HISTORY_MODE
        if "links" in value:
            value["links"] = [value["links"][0] | dict(kind="completion")]
        if body["kind"] == "GSPDiagnosticBegin":
            begin = value
        else:
            value["begin_sha256"] = digest(begin)
        if body["kind"] == "GSPDiagnosticRaw":
            value.update(
                frames=[f.hex() for f in frames],
                raw_sha256=hashlib.sha256(b"".join(frames)).hexdigest(),
                status=dict(scope_matches=True, stable=True, sealed=True),
            )
        body.update(
            previous_hash=previous,
            payload_sha256=digest(value),
            operation_id=gsp.record_id(old["scope"], body["kind"], value),
        )
        copied = native_signed(key, native.JOURNAL, body)
        records.append(copied)
        previous = digest(copied)
    bundle = old | dict(records=records)
    (rows,) = projection_rows(bundle, reg["pod_uids"][0], reg).values()
    return rows, bundle, key


def test_complete_original_signature_reassembly_fits_unchanged_outer_limit_and_preserves_raw():
    observer, reg = registration()
    rows, bundle, _ = history(reg)
    assert 6 < len(rows) <= chunks.MAX_SEQUENCE
    assert all(len(canonical(signed(observer, reg, row))) <= MAX_BYTES == 32768 for row in rows)
    assert all(verify(signed(observer, reg, row), reg) == row for row in rows)
    pieces = [
        row["projection"][0]["record_fragment"]
        for row in rows
        if "record_fragment" in row["projection"][0]
    ]
    joined = b"".join(bytes.fromhex(part["data"]) for part in pieces)
    assert joined == canonical(bundle["records"][3])
    entry = original.prefix(rows, reg)
    assert entry["raw"] == bundle["records"][3]["body"]["payload"]
    assert entry["end"]["reason"] == "Planned" and entry["cleanup"]["resources_closed"]
    assert "transport_pending" not in entry
    assert all(entry["raw"][name] is False for name in gsp.FALSE.split())


def test_every_partial_fragment_prefix_has_no_native_raw_end_or_history_attestation():
    _, reg = registration()
    rows, *_ = history(reg)
    count = len(rows) - 5
    for stop in range(4, 3 + count):
        entry = original.prefix(rows[:stop], reg)
        assert "transport_pending" in entry and not entry.keys() & {"raw", "end", "cleanup"}
        assert all(
            row["projection"][0][name] is False
            for row in rows[:stop]
            for name in original.FALSE.split()
        )


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "reorder",
        "duplicate",
        "early-end",
        "identity",
        "cross-session",
        "data",
        "total",
        "offset",
        "hash",
    ],
)
def test_fragment_loss_reorder_mix_and_tamper_never_complete_original_record(fault):
    _, reg = registration()
    rows, *_ = history(reg)
    rows = deepcopy(rows)
    if fault == "missing":
        del rows[4]
    elif fault == "reorder":
        rows[3], rows[4] = rows[4], rows[3]
    elif fault == "duplicate":
        rows.insert(4, deepcopy(rows[3]))
    elif fault == "early-end":
        rows[4] = deepcopy(rows[-2])
    elif fault == "identity":
        rows[4]["projection"][0]["journal_key"] = generate()[1]
    elif fault == "cross-session":
        rows[4]["session_id"] = "00000000-0000-0000-0000-000000000099"
    else:
        fragment = rows[4]["projection"][0]["record_fragment"]
        if fault == "data":
            fragment["data"] = ("00" if fragment["data"][:2] != "00" else "01") + fragment["data"][
                2:
            ]
        elif fault == "total":
            fragment["record_bytes"] += 1
        elif fault == "offset":
            fragment["offset"] = 0
        else:
            fragment["record_sha256"] = "a" * 64
    with pytest.raises(ValueError):
        original.prefix(rechain(rows), reg)


def test_observer_cannot_replace_native_signature_even_with_a_new_full_record_hash():
    _, reg = registration()
    rows, bundle, _ = history(reg)
    raw = deepcopy(bundle["records"][3])
    raw["signature"] = "0" * 128
    encoded = canonical(raw)
    offset = 0
    for row in rows:
        part = row["projection"][0].get("record_fragment")
        if part:
            count = len(bytes.fromhex(part["data"]))
            part.update(
                record_sha256=hashlib.sha256(encoded).hexdigest(),
                data=encoded[offset : offset + count].hex(),
            )
            offset += count
    assert offset == len(encoded)
    # Partial fragments have no native verification claim; full verification fails.
    original.prefix(rechain(rows[:4]), reg)
    with pytest.raises(ValueError, match="InvalidNativeDiagnosticSignature"):
        original.prefix(rechain(rows), reg)


@pytest.mark.parametrize(
    "field,value",
    [
        ("data", "a" * 16386),
        ("record_bytes", 196609),
        ("record_bytes", True),
        ("offset", -1),
        ("offset", True),
        ("offset", 1),
    ],
)
def test_fixed_piece_memory_and_integer_bounds_not_global_limit_lifting(field, value):
    observer, reg = registration()
    rows, *_ = history(reg)
    rows[3]["projection"][0]["record_fragment"][field] = value
    with pytest.raises(ValueError):
        signed(observer, reg, rows[3])


@pytest.mark.parametrize("flag", original.FALSE.split())
def test_fragment_identity_cannot_attest_native_key_history_or_physical_authority(flag):
    observer, reg = registration()
    rows, *_ = history(reg)
    rows[3]["projection"][0][flag] = True
    with pytest.raises(ValueError):
        signed(observer, reg, rows[3])


def test_projection_copy_is_incremental_deterministic_not_a_new_record_signature_or_timestamp():
    _, reg = registration()
    rows, bundle, _ = history(reg)
    for stop in range(1, 7):
        (partial,) = projection_rows(
            bundle | dict(records=bundle["records"][:stop]), reg["pod_uids"][0], reg
        ).values()
        assert rows[: len(partial)] == partial
    assert all(row["schema"] == original.CHUNK_SCHEMA for row in rows)
    with pytest.raises(ValueError):
        original.prefix(rechain([rows[0] | dict(schema=original.SCHEMA), *rows[1:]]), reg)
