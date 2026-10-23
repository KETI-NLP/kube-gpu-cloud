"""LOCAL API/archive/headACK on fresh /tmp PG, never actual GPU proof."""

# ruff: noqa: F401,F811
import pytest
import test_rm_history_ingest as ingest
from conftest import h, postgres, query, submit
from gpu_platform_evidence.runtime_gsp_diagnostic import VMA_CONTEXT_MODE
from mapping_context_fixtures import material
from test_joint_history_transport import joint
from test_observation_ingest import obs


@pytest.fixture
def delivery(monkeypatch):
    def history(reg):
        return joint(reg, material=material()["frames"], mode=VMA_CONTEXT_MODE)

    monkeypatch.setattr(ingest, "history", history)


def test_exact_new_Raw_lost_ACK_keyless_outbox_restart_and_archive_replay(
    delivery, h, obs, tmp_path
):
    ingest.test_lost_fragment_HTTP_ACK_unsigned_outbox_restart_and_archive_replay_exact_native_signature(
        h, obs, tmp_path
    )


def test_partial_ACK_revocation_never_releases_nonzero_credit_hold(delivery, h, obs, submit):
    from gpu_platform.application.scheduler import Scheduler
    from test_credit_execution import setup
    from test_quota_accounting import prepared

    setup(h)
    assert Scheduler(h.db.uow, h.runtime).admit(prepared(h, submit, "mapping-context-credit"))
    tables = ("ledger", "credit_holds", "reservations", "quota_buckets")
    before = {t: query(h, f"SELECT * FROM control.{t}") for t in tables}
    assert before["credit_holds"][0]["initial_microcredits"] > 0
    ingest.test_partial_chunk_ACK_does_not_close_or_supply_Raw_and_revocation_stops_next_chunk(
        h, obs
    )
    assert before == {t: query(h, f"SELECT * FROM control.{t}") for t in tables}


def test_out_of_order_concurrent_duplicates_preserve_immutable_receipts(delivery, h, obs, submit):
    ingest.test_out_of_order_chunk_head_concurrent_duplicates_immutable_receipts_no_accounting(
        h, obs, submit
    )
