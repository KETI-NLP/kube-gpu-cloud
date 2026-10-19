"""Actual API/fresh /tmp PostgreSQL/archive; all kernel authority is TEST."""

# ruff: noqa: F811
import pytest
import test_rm_history_ingest as prior
from test_observation_ingest import obs  # noqa: F401
from test_recognition_s1_transport import recognized


def test_concurrent_gap_duplicate_receipts_preserve_nonzero_credit_hold(
    h, obs, submit, monkeypatch
):
    monkeypatch.setattr(prior, "history", recognized)
    prior.test_out_of_order_chunk_head_concurrent_duplicates_immutable_receipts_no_accounting(
        h, obs, submit
    )


def test_partial_ACK_not_Raw_and_current_revocation(h, obs, monkeypatch):
    monkeypatch.setattr(prior, "history", recognized)
    prior.test_partial_chunk_ACK_does_not_close_or_supply_Raw_and_revocation_stops_next_chunk(
        h, obs
    )


@pytest.mark.parametrize("fault", ["missing", "reorder", "early-end"])
def test_outer_signature_does_not_launder_invalid_native_prefix(h, obs, monkeypatch, fault):
    monkeypatch.setattr(prior, "history", recognized)
    prior.test_valid_outer_signatures_do_not_hide_invalid_chunk_prefix_or_rewrite_old_ACK(
        h, obs, fault
    )


def test_lost_ACK_unsigned_outbox_restart_and_immutable_archive(h, obs, tmp_path, monkeypatch):
    monkeypatch.setattr(prior, "history", recognized)
    prior.test_lost_fragment_HTTP_ACK_unsigned_outbox_restart_and_archive_replay_exact_native_signature(
        h, obs, tmp_path
    )
