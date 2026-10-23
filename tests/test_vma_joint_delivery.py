"""LOCAL fresh /tmp PG/API/archive, synthetic new joint Raw; no GPU proof."""

# ruff: noqa: F401,F811
import pytest
import test_rm_history_ingest as ingest
from conftest import h, postgres, query, submit
from gpu_platform_evidence.runtime_gsp_diagnostic import VMA_JOINT_MODE
from test_joint_history_transport import joint
from test_observation_ingest import obs
from test_rm_vma_joint_custody import material


def history(reg):
    raw = material()
    return joint(reg, material=raw["frames"], mode=VMA_JOINT_MODE)


@pytest.fixture
def raw_delivery(monkeypatch):
    # These tests use their own registered source/keys and actual local API,
    # outbox/archive. Separate original S1 tests cover the held-user cut.
    monkeypatch.setattr(ingest, "history", history)


def test_new_joint_Raw_lost_ACK_archive_keyless_restart_retains_exact_bytes(
    raw_delivery, h, obs, tmp_path
):
    ingest.test_lost_fragment_HTTP_ACK_unsigned_outbox_restart_and_archive_replay_exact_native_signature(
        h, obs, tmp_path
    )


def test_joint_partial_chunk_revocation_preserves_nonzero_budget(raw_delivery, h, obs, submit):
    from gpu_platform.application.scheduler import Scheduler
    from test_credit_execution import setup as credit_setup
    from test_quota_accounting import prepared as credit_prepared

    credit_setup(h)
    assert Scheduler(h.db.uow, h.runtime).admit(
        credit_prepared(h, submit, "vma-joint-partial-credit")
    )
    tables = ("ledger", "credit_holds", "reservations", "quota_buckets")
    before = {table: query(h, f"SELECT * FROM control.{table}") for table in tables}
    assert before["credit_holds"][0]["initial_microcredits"] > 0
    ingest.test_partial_chunk_ACK_does_not_close_or_supply_Raw_and_revocation_stops_next_chunk(
        h, obs
    )
    assert before == {table: query(h, f"SELECT * FROM control.{table}") for table in tables}


def test_joint_out_of_order_and_concurrent_duplicates_keep_immutable_receipts(
    raw_delivery, h, obs, submit
):
    ingest.test_out_of_order_chunk_head_concurrent_duplicates_immutable_receipts_no_accounting(
        h, obs, submit
    )
