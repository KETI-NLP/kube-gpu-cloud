"""Fresh /tmp PG/API/archive + synthetic signed page guards, never GPU authority."""

# ruff: noqa: F401, F811
import pytest
import test_rm_history_ingest as prior
from gpu_platform_evidence import canonical, gsp_observation
from gpu_platform_evidence import runtime_gsp_diagnostic as gsp
from test_joint_history_transport import joint
from test_observation_ingest import obs, registration
from test_page_guard_s1 import material


def history(reg):
    return joint(
        reg, material=material(errors=True)["frames"], mode=gsp.PAGE_GUARD_MODE, end_reason="Gap"
    )


def test_original_Gap_and_both_tables_fit_existing_v2_budget_and_remain_non_authoritative():
    _, reg = registration()
    rows, bundle, _ = history(reg)
    assert {r["schema"] for r in rows} == {gsp_observation.LARGE_CHUNK_SCHEMA}
    assert len(rows) <= 69 and len(canonical(bundle["records"][3])) <= 524288
    result = gsp_observation.prefix(rows, reg)
    assert (
        result["raw"] == bundle["records"][3]["body"]["payload"]
        and len(result["raw"]["frames"]) == 22
    )
    assert result["end"]["reason"] == "Gap"
    assert all(result["raw"][n] is False for n in gsp.FALSE.split())
    assert sum(gsp.frame_sizes(gsp.PAGE_GUARD_MODE)) == 255440


def test_concurrent_duplicate_ACK_never_releases_nonzero_Credit(h, obs, submit, monkeypatch):
    monkeypatch.setattr(prior, "history", history)
    prior.test_out_of_order_chunk_head_concurrent_duplicates_immutable_receipts_no_accounting(
        h, obs, submit
    )


def test_lost_ACK_keyless_restart_archive_and_original_Gap(h, obs, tmp_path, monkeypatch):
    monkeypatch.setattr(prior, "history", history)
    prior.test_lost_fragment_HTTP_ACK_unsigned_outbox_restart_and_archive_replay_exact_native_signature(
        h, obs, tmp_path
    )


def test_current_revocation_stops_partial_Raw(h, obs, monkeypatch):
    monkeypatch.setattr(prior, "history", history)
    prior.test_partial_chunk_ACK_does_not_close_or_supply_Raw_and_revocation_stops_next_chunk(
        h, obs
    )


@pytest.mark.parametrize("fault", ["missing", "reorder", "early-end"])
def test_same_immutable_receipt_and_original_Gap_no_schema_adoption(h, obs, monkeypatch, fault):
    monkeypatch.setattr(prior, "history", history)
    prior.test_valid_outer_signatures_do_not_hide_invalid_chunk_prefix_or_rewrite_old_ACK(
        h, obs, fault
    )
