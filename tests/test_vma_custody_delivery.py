"""LOCAL API/TestClient/archive/ACK over new signed Raw; not TLS/GPU."""

# ruff: noqa: F401,F811
import pytest
import test_rm_history_ingest as ingest
from conftest import h, postgres, query, submit
from gpu_platform_evidence.runtime_gsp_diagnostic import VMA_CUSTODY_MODE
from test_joint_history_transport import joint
from test_observation_ingest import obs
from test_rm_vma_custody_decode import material
from test_user_task_window_delivery import (
    elf,
    gpu_setup,
    handler_setup,
    head,
    image_native,
    inputs,
    installed,
    linked,
    native_os,
    native_setup,
    prepared,
    setup,
    target,
    window,
)

pytestmark = pytest.mark.parametrize("window", [VMA_CUSTODY_MODE], indirect=True)


def history(reg):
    raw = material()
    return joint(reg, material=raw["frames"], mode=VMA_CUSTODY_MODE)


@pytest.fixture
def raw_delivery(monkeypatch, window):
    monkeypatch.setattr(ingest, "history", history)


def test_new_Raw_lost_ACK_archive_keyless_restart_retains_exact_bytes(
    raw_delivery, h, obs, tmp_path
):
    ingest.test_lost_fragment_HTTP_ACK_unsigned_outbox_restart_and_archive_replay_exact_native_signature(
        h, obs, tmp_path
    )


def test_new_Raw_partial_chunk_revocation_keeps_nonzero_budget_and_no_authority(
    raw_delivery, h, obs, submit
):
    from gpu_platform.application.scheduler import Scheduler
    from test_credit_execution import setup as credit_setup
    from test_quota_accounting import prepared as credit_prepared

    credit_setup(h)
    assert Scheduler(h.db.uow, h.runtime).admit(credit_prepared(h, submit, "vma-partial-credit"))
    tables = ("ledger", "credit_holds", "reservations", "quota_buckets")
    before = {table: query(h, f"SELECT * FROM control.{table}") for table in tables}
    assert before["credit_holds"][0]["initial_microcredits"] > 0
    ingest.test_partial_chunk_ACK_does_not_close_or_supply_Raw_and_revocation_stops_next_chunk(
        h, obs
    )
    assert before == {table: query(h, f"SELECT * FROM control.{table}") for table in tables}
