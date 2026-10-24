"""Actual LOCAL API/archive/fresh /tmp PG, synthetic native41 and source fixture."""

# ruff: noqa: F401,F811
import pytest
import test_rm_history_ingest as ingest
from client_storage_fixtures import material
from conftest import h, postgres, submit
from gpu_platform_evidence.runtime_gsp_diagnostic import CLIENT_STORAGE_MODE
from test_joint_history_transport import joint
from test_observation_ingest import obs


@pytest.fixture
def delivery(monkeypatch):
    monkeypatch.setattr(
        ingest,
        "history",
        lambda reg: joint(reg, material=material()["frames"], mode=CLIENT_STORAGE_MODE),
    )


def test_Raw_lost_HTTP_ACK_keyless_outbox_restart_archive_exact_native_signature(
    delivery, h, obs, tmp_path
):
    ingest.test_lost_fragment_HTTP_ACK_unsigned_outbox_restart_and_archive_replay_exact_native_signature(
        h, obs, tmp_path
    )


def test_out_of_order_concurrent_duplicates_immutable_receipts_preserve_nonzero_Credit(
    delivery, h, obs, submit
):
    ingest.test_out_of_order_chunk_head_concurrent_duplicates_immutable_receipts_no_accounting(
        h, obs, submit
    )


def test_partial_ACK_revocation_cannot_supply_Raw_or_continue_source(delivery, h, obs):
    ingest.test_partial_chunk_ACK_does_not_close_or_supply_Raw_and_revocation_stops_next_chunk(
        h, obs
    )


@pytest.mark.parametrize("fault", ["missing", "reorder", "early-end"])
def test_signed_outer_envelopes_cannot_rewrite_original_ACK_after_bad_prefix(
    delivery, h, obs, fault
):
    ingest.test_valid_outer_signatures_do_not_hide_invalid_chunk_prefix_or_rewrite_old_ACK(
        h, obs, fault
    )
