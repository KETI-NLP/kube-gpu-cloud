"""Real signatures/fragments; synthetic kernel frames remain opaque/no grants."""

import pytest
import test_joint_history_transport as prior
from gpu_platform_evidence import canonical
from gpu_platform_evidence import runtime_gsp_diagnostic as contract
from gpu_platform_evidence.observation import MAX_BYTES, signed
from test_joint_history_transport import joint as original_joint
from test_observation_ingest import registration


def recognized(reg, *, material=None):
    return original_joint(reg, material=material, mode=contract.RECOGNITION_MODE)


def test_closed_four_frames_five_links_and_unchanged_old_modes_and_envelope_limits():
    observer, reg = registration()
    rows, bundle, _ = recognized(reg)
    assert len(rows) == 25 and MAX_BYTES == 32768
    assert contract.frame_sizes(contract.RECOGNITION_MODE) == (208, 32768, 36864, 8256)
    assert contract.frame_sizes(contract.JOINT_MODE) == (208, 32768, 36864)
    assert contract.frame_sizes(contract.HISTORY_MODE) == (80, 65536)
    assert contract.frame_sizes("allocation-request") == (112, 112)
    assert contract.frame_sizes("free-copies") == (96, 96)
    assert all(len(canonical(signed(observer, reg, r))) <= MAX_BYTES for r in rows)
    from gpu_platform_evidence import gsp_observation, gsp_observation_chunks

    assert gsp_observation_chunks.MAX_CHUNKS == 24
    result = gsp_observation.prefix(rows, reg)
    assert result["raw"] == bundle["records"][3]["body"]["payload"]
    assert len(result["raw"]["links"]) == 5
    assert all(result["raw"][name] is False for name in contract.FALSE.split())


def test_each_partial_chunk_remains_transport_not_native_Raw_or_end():
    from gpu_platform_evidence import gsp_observation

    _, reg = registration()
    rows, *_ = recognized(reg)
    for stop in range(4, len(rows) - 2):
        entry = gsp_observation.prefix(rows[:stop], reg)
        assert "transport_pending" in entry and not entry.keys() & {"raw", "end", "cleanup"}
        assert entry["begin"]["mode"] == contract.RECOGNITION_MODE


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "duplicate",
        "reorder",
        "early-end",
        "identity",
        "cross-session",
        "data",
        "total",
        "offset",
        "hash",
    ],
)
def test_chunk_loss_reordering_mix_tamper_cannot_complete_even_when_rechained(monkeypatch, fault):
    monkeypatch.setattr(prior, "joint", recognized)
    prior.test_loss_mix_reordering_and_tamper_cannot_complete_even_with_rechained_transport(fault)


def test_whole_original_signature_cannot_be_replaced_by_valid_outer_signer(monkeypatch):
    monkeypatch.setattr(prior, "joint", recognized)
    prior.test_original_whole_signature_not_replaced_by_valid_observer_or_new_fragment_hash()


@pytest.mark.parametrize(
    "which",
    [
        "legacy-mode",
        "legacy-frames",
        "legacy-links",
        "missing-link",
        "duplicate-link",
        "reordered-link",
        "flag",
    ],
)
def test_legacy_frames_links_or_claimed_source_cannot_launder_new_mode(monkeypatch, which):
    monkeypatch.setattr(prior, "joint", recognized)
    prior.test_closed_new_shape_cannot_launder_legacy_or_attest_source(which)
