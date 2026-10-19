"""Actual API/fresh /tmp PostgreSQL/archive, TEST-only queue frames/signatures."""

# ruff: noqa: F811
import pytest
import test_rm_history_ingest as prior
from gpu_platform_evidence import gsp_observation
from gpu_platform_evidence import runtime_gsp_diagnostic as contract
from test_joint_history_transport import joint
from test_observation_ingest import obs, registration  # noqa: F401


def queue_records(reg, *, material=None):
    return joint(reg, material=material, mode=contract.QUEUE_INCARNATION_MODE)


def test_closed_five_frames_same_original_signature_and_partial_transport_only():
    _, reg = registration()
    rows, bundle, _ = queue_records(reg)
    assert len(rows) == 28 and contract.frame_sizes(contract.QUEUE_INCARNATION_MODE) == (
        208,
        32768,
        36864,
        8256,
        1040,
        1024,
        4160,
        4096,
        2048,
    )
    assert gsp_observation.prefix(rows, reg)["raw"] == bundle["records"][3]["body"]["payload"]
    for stop in range(4, len(rows) - 2):
        assert not gsp_observation.prefix(rows[:stop], reg).keys() & {"raw", "end", "cleanup"}


def test_concurrent_gap_duplicates_preserve_nonzero_Credit_hold(h, obs, submit, monkeypatch):
    monkeypatch.setattr(prior, "history", queue_records)
    prior.test_out_of_order_chunk_head_concurrent_duplicates_immutable_receipts_no_accounting(
        h, obs, submit
    )


def test_partial_ACK_and_current_revocation(h, obs, monkeypatch):
    monkeypatch.setattr(prior, "history", queue_records)
    prior.test_partial_chunk_ACK_does_not_close_or_supply_Raw_and_revocation_stops_next_chunk(
        h, obs
    )


@pytest.mark.parametrize("fault", ["missing", "reorder", "early-end"])
def test_outer_signature_not_native_Raw_integrity(h, obs, monkeypatch, fault):
    monkeypatch.setattr(prior, "history", queue_records)
    prior.test_valid_outer_signatures_do_not_hide_invalid_chunk_prefix_or_rewrite_old_ACK(
        h, obs, fault
    )


def test_lost_ACK_keyless_outbox_restart_and_archive_replay(h, obs, tmp_path, monkeypatch):
    monkeypatch.setattr(prior, "history", queue_records)
    prior.test_lost_fragment_HTTP_ACK_unsigned_outbox_restart_and_archive_replay_exact_native_signature(
        h, obs, tmp_path
    )
