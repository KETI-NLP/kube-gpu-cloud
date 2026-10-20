"""New /tmp PG/API/archive, synthetic tagged pages; no GPU/physical authority."""

# ruff: noqa: F401,F811
import pytest
import test_rm_history_ingest as prior
from gpu_platform_evidence import canonical, gsp_observation
from gpu_platform_evidence import runtime_gsp_diagnostic as gsp
from test_joint_history_transport import joint
from test_observation_ingest import obs, registration
from test_rm_task_page_origins import material


def history(reg):
    return joint(reg, material=material()["frames"], mode=gsp.TASK_PAGE_MODE)


def test_tagged_task_and_native_share_one_original_bounded_Raw_without_promotion():
    _, reg = registration()
    rows, bundle, _ = history(reg)
    result = gsp_observation.prefix(rows, reg)
    assert {r["schema"] for r in rows} == {gsp_observation.LARGE_CHUNK_SCHEMA}
    assert (
        result["raw"] == bundle["records"][3]["body"]["payload"]
        and len(result["raw"]["frames"]) == 22
    )
    assert len(canonical(bundle["records"][3])) <= 524288 and len(rows) <= 69
    assert all(result["raw"][n] is False for n in gsp.FALSE.split())
    assert sum(gsp.frame_sizes(gsp.TASK_PAGE_MODE)) == 255440


def test_current_duplicate_receipts_do_not_release_nonzero_Credit(h, obs, submit, monkeypatch):
    monkeypatch.setattr(prior, "history", history)
    prior.test_out_of_order_chunk_head_concurrent_duplicates_immutable_receipts_no_accounting(
        h, obs, submit
    )


def test_lost_ACK_keyless_restart_and_exact_original_archive(h, obs, tmp_path, monkeypatch):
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
def test_gap_receipt_is_immutable_even_when_later_task_frames_arrive(h, obs, monkeypatch, fault):
    monkeypatch.setattr(prior, "history", history)
    prior.test_valid_outer_signatures_do_not_hide_invalid_chunk_prefix_or_rewrite_old_ACK(
        h, obs, fault
    )
