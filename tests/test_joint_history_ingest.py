"""Fresh /tmp PostgreSQL/API/archive, TEST native bytes; not live GPU authority."""

# ruff: noqa: F811
import pytest
import test_rm_history_ingest as prior
from test_joint_history_transport import joint
from test_observation_ingest import obs  # noqa: F401


def test_joint_concurrent_gap_duplicate_receipts_with_nonzero_credit_hold_unchanged(
    h, obs, submit, monkeypatch
):
    monkeypatch.setattr(prior, "history", joint)
    prior.test_out_of_order_chunk_head_concurrent_duplicates_immutable_receipts_no_accounting(
        h, obs, submit
    )


def test_joint_partial_ACK_not_Raw_and_current_revocation(h, obs, monkeypatch):
    monkeypatch.setattr(prior, "history", joint)
    prior.test_partial_chunk_ACK_does_not_close_or_supply_Raw_and_revocation_stops_next_chunk(
        h, obs
    )


@pytest.mark.parametrize("fault", ["missing", "reorder", "early-end"])
def test_joint_outer_signature_does_not_launder_invalid_native_prefix(h, obs, monkeypatch, fault):
    monkeypatch.setattr(prior, "history", joint)
    prior.test_valid_outer_signatures_do_not_hide_invalid_chunk_prefix_or_rewrite_old_ACK(
        h, obs, fault
    )


def test_joint_lost_ACK_unsigned_outbox_restart_and_immutable_archive_replay(
    h, obs, tmp_path, monkeypatch
):
    monkeypatch.setattr(prior, "history", joint)
    prior.test_lost_fragment_HTTP_ACK_unsigned_outbox_restart_and_archive_replay_exact_native_signature(
        h, obs, tmp_path
    )
