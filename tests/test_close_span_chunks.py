"""LOCAL v3 metadata fragmentation; legacy bounds/signatures stay closed."""

import hashlib
from copy import deepcopy

import pytest
from gpu_platform_evidence import canonical, digest
from gpu_platform_evidence import gsp_observation as original
from gpu_platform_evidence import gsp_observation_chunks as m
from gpu_platform_evidence import runtime_gsp_diagnostic as gsp
from test_gsp_observation import rechain
from test_joint_history_transport import joint
from test_observation_ingest import registration
from test_rm_close_span_decode import material
from test_rm_outer_close_decode import material as outer_material


@pytest.fixture(scope="module", params=sorted(gsp.CLOSE_SPAN_MODES))
def packet(request):
    _, reg = registration()
    raw = outer_material() if request.param == gsp.OUTER_CLOSE_MODE else material()
    rows, bundle, key = joint(reg, material=raw["frames"], mode=request.param)
    return rows, bundle, key, reg


def test_new_metadata_schema_keeps_legacy_Record_chunk_and_sequence_limits(packet):
    rows, bundle, _, reg = packet
    assert {r["schema"] for r in rows} == {original.LINK_CHUNK_SCHEMA}
    assert m.CHUNK_BYTES == 8192 and m.LINK_RECORD_BYTES == 16384
    assert m._limits(original.CHUNK_SCHEMA) == (196608, 29)
    assert m._limits(original.LARGE_CHUNK_SCHEMA) == (524288, 69)
    assert m._limits(original.LINK_CHUNK_SCHEMA) == (524288, 71)
    assert len(rows) <= 71
    view = m.prefix(rows, reg)
    assert view["raw"] == bundle["records"][3]["body"]["payload"]
    assert view["end"]["reason"] == "Planned" and view["cleanup"]["resources_closed"]
    assert all(not view["raw"][n] for n in gsp.FALSE.split())


@pytest.mark.parametrize(
    "kind,state", [("GSPDiagnosticReady", "ready"), ("GSPDiagnosticEnd", "end")]
)
def test_partial_metadata_advances_transport_only_whole_signature_before_state(packet, kind, state):
    rows, bundle, _, reg = packet
    record = next(r for r in bundle["records"] if r["body"]["kind"] == kind)
    assert 8192 < len(canonical(record)) <= 16384
    hashed = digest(record)
    indices = [
        i
        for i, r in enumerate(rows)
        if r["projection"][0].get("record_fragment", {}).get("record_sha256") == hashed
    ]
    assert len(indices) == 2
    first = m.prefix(rows[: indices[0] + 1], reg)
    assert "transport_pending" in first and state not in first
    completed = m.prefix(rows[: indices[1] + 1], reg)
    assert "transport_pending" not in completed and state in completed


@pytest.mark.parametrize("phase", ["ready", "end"])
@pytest.mark.parametrize(
    "fault", ["missing", "reorder", "duplicate", "data", "signature", "oversized", "wrong-schema"]
)
def test_metadata_loss_tamper_reordering_and_legacy_relabel_never_complete(packet, phase, fault):
    source, bundle, _, reg = packet
    rows = deepcopy(source)
    kind = "GSPDiagnosticReady" if phase == "ready" else "GSPDiagnosticEnd"
    record = next(r for r in bundle["records"] if r["body"]["kind"] == kind)
    hashed = digest(record)
    indices = [
        i
        for i, r in enumerate(rows)
        if r["projection"][0].get("record_fragment", {}).get("record_sha256") == hashed
    ]
    first, second = indices
    if fault == "missing":
        del rows[first]
    elif fault == "reorder":
        rows[first], rows[second] = rows[second], rows[first]
    elif fault == "duplicate":
        rows[second] = deepcopy(rows[first])
    elif fault == "data":
        f = rows[first]["projection"][0]["record_fragment"]
        f["data"] = ("00" if f["data"][:2] != "00" else "01") + f["data"][2:]
    elif fault == "signature":
        # Canonical bytes and fragment SHA agree, but the ORIGINAL native signature does not.
        bad = deepcopy(record)
        bad["body"]["observed_ns"] += 1
        raw = canonical(bad)
        assert len(raw) == len(canonical(record))
        for index, offset in zip(indices, (0, 8192), strict=True):
            rows[index]["projection"][0]["record_fragment"] = dict(
                record_sha256=hashlib.sha256(raw).hexdigest(),
                record_bytes=len(raw),
                offset=offset,
                data=raw[offset : offset + 8192].hex(),
            )
    elif fault == "oversized":
        rows[first]["projection"][0]["record_fragment"]["record_bytes"] = 16385
    else:
        for row in rows:
            row["schema"] = original.LARGE_CHUNK_SCHEMA
    rechain(rows)
    with pytest.raises(ValueError):
        m.prefix(rows, reg)


@pytest.mark.parametrize(
    "entry,expected",
    [
        (None, set()),
        ({"begin": {}}, {"GSPDiagnosticReady", "GSPDiagnosticEnd"}),
        ({"ready": {}}, {"GSPDiagnosticEnd"}),
        ({"ready": {}, "read": {}}, {"GSPDiagnosticRaw", "GSPDiagnosticEnd"}),
        ({"ready": {}, "read": {}, "raw": {}}, {"GSPDiagnosticEnd"}),
        ({"end": {}}, set()),
    ],
)
def test_fragment_admission_is_native_FSM_specific_not_any_kind(entry, expected):
    assert m._fragment_kinds(gsp.CLOSE_SPAN_MODE, entry) == expected
    legacy = (
        {"GSPDiagnosticRaw"}
        if entry is not None and "read" in entry and not entry.keys() & {"raw", "end"}
        else set()
    )
    assert m._fragment_kinds(gsp.CONTROL_QUEUE_COMPACT_MODE, entry) == legacy


def test_interleaved_Read_cannot_bypass_partial_Ready(packet):
    source, bundle, _, reg = packet
    rows = deepcopy(source)
    ready = next(r for r in bundle["records"] if r["body"]["kind"] == "GSPDiagnosticReady")
    first = next(
        i
        for i, r in enumerate(rows)
        if r["projection"][0].get("record_fragment", {}).get("record_sha256") == digest(ready)
    )
    read = next(
        r
        for r in rows
        if r["projection"][0].get("record", {}).get("body", {}).get("kind") == "GSPDiagnosticRead"
    )
    rows.insert(first + 1, deepcopy(read))
    rechain(rows)
    with pytest.raises(ValueError):
        m.prefix(rows, reg)


def test_v3_sequence72_is_not_accepted_as_an_unbounded_transport(packet):
    rows, _, _, reg = packet
    value = deepcopy(rows[-1])
    value["sequence"] = 72
    with pytest.raises(ValueError):
        m.batch(value, reg)
