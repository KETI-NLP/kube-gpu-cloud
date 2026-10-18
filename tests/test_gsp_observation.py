"""Signed diagnostic transport MODELS; native key/history/authority unattested."""

from copy import deepcopy
from uuid import uuid4

import pytest
from gpu_platform_agent.runtime_gsp_observation import projection_rows
from gpu_platform_evidence import digest, generate
from gpu_platform_evidence import gsp_observation as c
from gpu_platform_evidence import runtime_dispatch as native
from gpu_platform_evidence import runtime_gsp_diagnostic as gsp
from gpu_platform_evidence.boundary_events import signed as native_signed
from gpu_platform_evidence.observation import signed, verify
from test_observation_ingest import registration
from test_runtime_gsp_diagnostic import context, links, raw, status


def diagnostics(reg, mode="allocation-request", reason="Planned"):
    key, public = generate()
    scope = dict(
        profile=native.PROFILE,
        target_sha256="a" * 64,
        custody_sha256="b" * 64,
        **reg["registration"]["scope"],
    )
    _, _, begin = context()
    begin["mode"] = mode
    base = {k: begin[k] for k in ("profile", "mode", "capture_epoch", *gsp.FALSE.split())}
    base["begin_sha256"] = digest(begin)
    value = raw(base)
    if mode == "free-copies":
        import hashlib

        value.update(
            frames=[bytes(96).hex()] * 2,
            raw_sha256=hashlib.sha256(bytes(192)).hexdigest(),
            status=status(mode),
        )
    payloads = [
        ("GSPDiagnosticBegin", begin),
        ("GSPDiagnosticReady", base | dict(links=links())),
        ("GSPDiagnosticRead", base),
        ("GSPDiagnosticRaw", value),
        ("GSPDiagnosticEnd", base | dict(reason=reason, resources_closed=True, links=links())),
        ("GSPDiagnosticCleanup", base | dict(resources_closed=True)),
    ]
    records, previous = [], "0" * 64
    for seq, (kind, payload) in enumerate(payloads, 1):
        body = dict(
            sequence=seq,
            previous_hash=previous,
            scope_hash=digest(scope),
            observed_ns=seq,
            kind=kind,
            operation_id=gsp.record_id(scope, kind, payload),
            payload=payload,
            payload_sha256=digest(payload),
            accounting_eligible=False,
            release_verified=False,
            execution_enabled=False,
        )
        record = native_signed(key, native.JOURNAL, body)
        records.append(record)
        previous = digest(record)
    bundle = dict(schema_version=1, scope=scope, journal_key=public, records=records)
    (rows,) = projection_rows(bundle, reg["pod_uids"][0], reg).values()
    return rows, bundle, key


def rechain(rows):
    head = "0" * 64
    for seq, row in enumerate(rows, 1):
        row.update(sequence=seq, previous_hash=head)
        head = digest(row)
    return rows


def resign(item, key):
    projection = item["projection"][0]
    body = projection["record"]["body"]
    body["payload_sha256"] = digest(body["payload"])
    body["operation_id"] = gsp.record_id(projection["scope"], body["kind"], body["payload"])
    projection["record"] = native_signed(key, native.JOURNAL, body)


@pytest.mark.parametrize("mode", list(gsp.MODES))
@pytest.mark.parametrize("reason", ["Planned", "ScopeLost", "ReadFailed", "OwnerLost", "Gap"])
def test_bounded_diagnostic_roundtrip_uses_same_source_signature_but_grants_nothing(mode, reason):
    observer, reg = registration()
    rows, bundle, _ = diagnostics(reg, mode, reason)
    for row, record in zip(rows, bundle["records"], strict=True):
        assert verify(signed(observer, reg, row), reg) == row
        assert row["projection"][0]["record"] == record
        assert all(row["projection"][0][name] is False for name in c.FALSE.split())
    entry = c.prefix(rows, reg)
    assert entry["end"]["reason"] == reason and entry["cleanup"]["resources_closed"]
    assert all(entry["raw"][name] is False for name in gsp.FALSE.split())


@pytest.mark.parametrize("flag", c.FALSE.split())
@pytest.mark.parametrize("value", [True, 0, None])
def test_observer_cannot_attest_supplied_native_key_or_history_or_physical_fact(flag, value):
    observer, reg = registration()
    rows, *_ = diagnostics(reg)
    rows[0]["projection"][0][flag] = value
    with pytest.raises(ValueError):
        signed(observer, reg, rows[0])


@pytest.mark.parametrize("flag", gsp.FALSE.split())
@pytest.mark.parametrize("stage", range(6))
def test_even_both_valid_signatures_cannot_elevate_native_authority(flag, stage):
    observer, reg = registration()
    rows, _, key = diagnostics(reg)
    rows[stage]["projection"][0]["record"]["body"]["payload"][flag] = True
    resign(rows[stage], key)
    with pytest.raises(ValueError):
        signed(observer, reg, rows[stage])


@pytest.mark.parametrize("positions", [[1], [0, 2], [0, 1, 3], [0, 1, 2, 4], [0, 1, 5], [0, 0]])
def test_valid_individual_records_do_not_hide_missing_or_reordered_diagnostic_steps(positions):
    _, reg = registration()
    rows, *_ = diagnostics(reg)
    with pytest.raises(ValueError):
        c.prefix(rechain([deepcopy(rows[i]) for i in positions]), reg)


@pytest.mark.parametrize("field", ["scope", "journal_key", "pod_uid", "session_id"])
def test_session_identity_cannot_change_mid_prefix(field):
    _, reg = registration()
    rows, *_ = diagnostics(reg)
    if field == "session_id":
        rows[1][field] = str(uuid4())
    else:
        rows[1]["projection"][0][field] = "a" * 64 if field == "journal_key" else str(uuid4())
    with pytest.raises((ValueError, TypeError)):
        c.prefix(rechain(rows), reg)


@pytest.mark.parametrize(
    "fault", ["signature", "scope", "pod", "hash", "params", "native-chain", "backward"]
)
def test_tamper_extra_payload_scope_and_native_chain_fail_closed(fault):
    observer, reg = registration()
    rows, _, key = diagnostics(reg)
    item = rows[3]["projection"][0]
    body = item["record"]["body"]
    if fault == "signature":
        item["record"]["signature"] = "0" * 128
    elif fault == "scope":
        item["scope"]["boot_id"] = str(uuid4())
    elif fault == "pod":
        item["pod_uid"] = str(uuid4())
    elif fault == "hash":
        body["payload"]["raw_sha256"] = "a" * 64
        resign(rows[3], key)
    elif fault == "params":
        body["payload"]["params"] = "must not export"
        resign(rows[3], key)
    elif fault == "native-chain":
        body["previous_hash"] = "a" * 64
        resign(rows[3], key)
    else:
        body["sequence"] = 1
        resign(rows[3], key)
    with pytest.raises((ValueError, TypeError)):
        for row in rows:
            signed(observer, reg, row)
        c.prefix(rechain(rows), reg)


def test_interleaved_native_records_explicitly_leave_omitted_S1_history_unattested():
    _, reg = registration()
    rows, _, key = diagnostics(reg)
    for i, row in enumerate(rows):
        body = row["projection"][0]["record"]["body"]
        body.update(sequence=2 * i + 10, previous_hash="c" * 64)
        resign(row, key)
    c.prefix(rechain(rows), reg)
    assert all(not row["projection"][0]["native_history_complete"] for row in rows)
