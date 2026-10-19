"""Actual local ingest/archive/recovery, TEST kernel bytes and signatures."""

# ruff: noqa: F811

import pytest
import test_rm_history_ingest as prior
from gpu_platform_evidence import gsp_observation
from gpu_platform_evidence import runtime_gsp_diagnostic as gsp
from test_joint_history_transport import joint
from test_observation_ingest import obs  # noqa: F401
from test_rm_import_invocation import VM


def material():
    v = VM()
    v.enter()
    v.returned()
    v.release(tid=88)
    return v.projection()["frames"]


def history(reg):
    return joint(reg, material=material(), mode=gsp.IMPORT_INVOCATION_MODE)


def test_new_safe_binding_frames_fit_old_chunk_budget_without_authority():
    from test_observation_ingest import registration

    _, reg = registration()
    rows, bundle, _ = history(reg)
    assert len(rows) == 26 and len(rows) - 5 == 21
    recovered = gsp_observation.prefix(rows, reg)["raw"]
    assert tuple(bytes.fromhex(f) for f in recovered["frames"]) == material()
    assert all(recovered[f] is False for f in gsp.FALSE.split())


def test_nonzero_Credit_hold_preserved_under_concurrent_duplicate_ACKs(h, obs, submit, monkeypatch):
    monkeypatch.setattr(prior, "history", history)
    prior.test_out_of_order_chunk_head_concurrent_duplicates_immutable_receipts_no_accounting(
        h, obs, submit
    )


def test_lost_HTTP_ACK_keyless_outbox_restart_and_original_archive_replay(
    h, obs, tmp_path, monkeypatch
):
    monkeypatch.setattr(prior, "history", history)
    prior.test_lost_fragment_HTTP_ACK_unsigned_outbox_restart_and_archive_replay_exact_native_signature(
        h, obs, tmp_path
    )


@pytest.mark.parametrize("fault", ["missing", "reorder", "early-end"])
def test_outer_signature_cannot_hide_binding_fragment_gap(h, obs, monkeypatch, fault):
    monkeypatch.setattr(prior, "history", history)
    prior.test_valid_outer_signatures_do_not_hide_invalid_chunk_prefix_or_rewrite_old_ACK(
        h, obs, fault
    )
