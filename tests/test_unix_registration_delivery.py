"""Fresh /tmp PG/HTTP/archive/restart only, TEST registered-FD Raw bytes."""

# ruff: noqa: F401,F811

import pytest
import test_rm_history_ingest as prior
from gpu_platform_evidence import canonical, gsp_observation
from gpu_platform_evidence import runtime_gsp_diagnostic as gsp
from test_joint_history_transport import joint
from test_observation_ingest import obs, registration
from test_rm_unix_registration_decode import material


def history(reg):
    return joint(reg, material=material()["frames"], mode=gsp.UNIX_REGISTRATION_MODE)


def test_same_original_registration_Raw_33_links_no_physical_promotion():
    _, reg = registration()
    rows, bundle, _ = history(reg)
    value = gsp_observation.prefix(rows, reg)
    assert len(value["raw"]["links"]) == 33 and len(value["raw"]["frames"]) == 22
    assert value["raw"] == bundle["records"][3]["body"]["payload"]
    assert all(value["raw"][k] is False for k in gsp.FALSE.split())
    assert len(canonical(bundle["records"][3])) <= 524288


def test_registration_duplicate_receipts_nonzero_Credit_quota_unchanged(
    h, obs, submit, monkeypatch
):
    monkeypatch.setattr(prior, "history", history)
    prior.test_out_of_order_chunk_head_concurrent_duplicates_immutable_receipts_no_accounting(
        h, obs, submit
    )


def test_registration_lost_ACK_keyless_restart_same_original_archive(h, obs, tmp_path, monkeypatch):
    monkeypatch.setattr(prior, "history", history)
    prior.test_lost_fragment_HTTP_ACK_unsigned_outbox_restart_and_archive_replay_exact_native_signature(
        h, obs, tmp_path
    )


def test_registration_partial_ACK_current_revocation(h, obs, monkeypatch):
    monkeypatch.setattr(prior, "history", history)
    prior.test_partial_chunk_ACK_does_not_close_or_supply_Raw_and_revocation_stops_next_chunk(
        h, obs
    )


@pytest.mark.parametrize("fault", ["missing", "reorder", "early-end"])
def test_original_registration_Gap_receipt_is_immutable(h, obs, monkeypatch, fault):
    monkeypatch.setattr(prior, "history", history)
    prior.test_valid_outer_signatures_do_not_hide_invalid_chunk_prefix_or_rewrite_old_ACK(
        h, obs, fault
    )
