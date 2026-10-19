"""Fresh /tmp DB/API/archive/restart with synthetic signed wide native bytes."""

# ruff: noqa: F811
from copy import deepcopy

import pytest
import test_rm_history_ingest as prior
from gpu_platform_evidence import gsp_observation
from gpu_platform_evidence import gsp_observation_chunks as chunks
from gpu_platform_evidence import runtime_gsp_diagnostic as gsp
from test_gsp_observation import rechain
from test_joint_history_transport import joint
from test_observation_ingest import obs  # noqa: F401
from test_rm_large_task_lineage import material


def history(reg):
    return joint(reg, material=material()["frames"], mode=gsp.TASK_LINEAGE_LARGE_MODE)


def test_new_explicit_budget_does_not_lift_legacy_or_outer_batch_limit():
    from gpu_platform_evidence import canonical
    from gpu_platform_evidence.observation import MAX_BYTES
    from test_observation_ingest import registration

    _, reg = registration()
    rows, bundle, _ = history(reg)
    assert 29 < len(rows) <= 69 and len(rows) - 5 <= 64
    assert {r["schema"] for r in rows} == {gsp_observation.LARGE_CHUNK_SCHEMA}
    assert max(map(lambda r: len(canonical(r)), rows)) <= MAX_BYTES
    assert chunks.MAX_RECORD_BYTES == 196608 and chunks.MAX_SEQUENCE == 29
    for stop in (1, 4, 29, len(rows) - 3):
        prefix = gsp_observation.prefix(rows[:stop], reg)
        assert "raw" not in prefix
    recovered = gsp_observation.prefix(rows, reg)["raw"]
    assert recovered == bundle["records"][3]["body"]["payload"]
    assert all(recovered[f] is False for f in gsp.FALSE.split())


@pytest.mark.parametrize(
    "fault",
    [
        "old-schema",
        "projection-schema",
        "mixed-schema",
        "size",
        "offset",
        "sequence",
    ],
)
def test_no_schema_substitution_unbounded_fragment_or_alternate_sequence(fault):
    from test_observation_ingest import registration

    _, reg = registration()
    rows, *_ = history(reg)
    rows = deepcopy(rows)
    if fault in {"old-schema", "projection-schema"}:
        for r in rows:
            r["schema"] = (
                gsp_observation.CHUNK_SCHEMA if fault == "old-schema" else gsp_observation.SCHEMA
            )
        with pytest.raises(ValueError):
            gsp_observation.batch(rows[0], reg)
    elif fault == "mixed-schema":
        rows[4]["schema"] = gsp_observation.CHUNK_SCHEMA
    elif fault == "size":
        rows[3]["projection"][0]["record_fragment"]["record_bytes"] = 524289
    elif fault == "offset":
        rows[4]["projection"][0]["record_fragment"]["offset"] = 0
    else:
        rows[3]["sequence"] = 70
    if fault != "sequence":
        rechain(rows)
    with pytest.raises(ValueError):
        gsp_observation.prefix(rows, reg)


def test_concurrent_duplicate_ACK_never_releases_nonzero_Credit(h, obs, submit, monkeypatch):
    monkeypatch.setattr(prior, "history", history)
    prior.test_out_of_order_chunk_head_concurrent_duplicates_immutable_receipts_no_accounting(
        h, obs, submit
    )


def test_lost_ACK_keyless_restart_and_archive_original_signature(h, obs, tmp_path, monkeypatch):
    monkeypatch.setattr(prior, "history", history)
    prior.test_lost_fragment_HTTP_ACK_unsigned_outbox_restart_and_archive_replay_exact_native_signature(
        h, obs, tmp_path
    )


def test_current_revocation_stops_next_fragment_without_partial_Raw(h, obs, monkeypatch):
    monkeypatch.setattr(prior, "history", history)
    prior.test_partial_chunk_ACK_does_not_close_or_supply_Raw_and_revocation_stops_next_chunk(
        h, obs
    )


@pytest.mark.parametrize("fault", ["missing", "reorder", "early-end"])
def test_gaps_never_rewrite_immutable_receipt(h, obs, monkeypatch, fault):
    monkeypatch.setattr(prior, "history", history)
    prior.test_valid_outer_signatures_do_not_hide_invalid_chunk_prefix_or_rewrite_old_ACK(
        h, obs, fault
    )


@pytest.mark.parametrize("schema", [[], {}, None, True, 2])
def test_malformed_schema_is_rejected_before_fragment_allocation(schema):
    from test_observation_ingest import registration

    _, reg = registration()
    rows, *_ = history(reg)
    row = dict(rows[0], schema=schema)
    with pytest.raises(ValueError):
        gsp_observation.batch(row, reg)
    with pytest.raises(ValueError):
        chunks.prefix([row], reg)
