"""Actual LOCAL HTTP/API/PG and fresh keyless CLI processes; native41 is TEST."""

# ruff: noqa: F401,F811
import pytest
import test_mapping_context_raw_recovery as recovery
from client_storage_fixtures import material
from conftest import h, postgres, submit
from gpu_platform_evidence.runtime_gsp_diagnostic import CLIENT_STORAGE_MODE
from test_observation_ingest import obs


@pytest.fixture
def relay(h, obs, submit, tmp_path, monkeypatch):
    # Reuse the SAME established relay/HTTP/outbox fixtures, no parallel relay code.
    monkeypatch.setattr(recovery, "VMA_CONTEXT_MODE", CLIENT_STORAGE_MODE)
    monkeypatch.setattr(recovery, "material", material)
    yield from recovery.relay.__wrapped__(h, obs, submit, tmp_path)


def test_middle_Raw_HTTP_COMMIT_lost_reply_two_cold_keyless_CLIs_race_receipt_lookup(h, obs, relay):
    recovery.test_exact_raw_fragment_lost_reply_cold_cli_and_concurrent_receipt_recovery(
        h, obs, relay, "middle", 2
    )


@pytest.mark.parametrize("position", ["first", "last"])
@pytest.mark.parametrize("fault", ["revoked", "archive-unavailable"])
def test_cold_CLI_current_permission_or_archive_loss_preserves_Raw_ACK_and_nonzero_hold(
    h, obs, relay, tmp_path, position, fault
):
    recovery.test_lost_raw_cold_cli_current_authorization_and_archive_failure_retain_hold(
        h, obs, relay, tmp_path, position, fault
    )
