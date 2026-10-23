"""Synthetic signed transport; not kernel or original source acceptance."""

from copy import deepcopy

import pytest
from gpu_platform_evidence import canonical, digest, gsp_observation
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from gpu_platform_evidence.observation import MAX_BYTES, signed, verify
from test_joint_history_transport import coverage, joint
from test_observation_ingest import registration


def test_explicit39_keeps_old_shapes_and_original_signature_chunk_limits():
    assert len(wire.frame_sizes(wire.VMA_CONTEXT_MODE)) == 39
    assert sum(wire.frame_sizes(wire.VMA_CONTEXT_MODE)) == 358992
    assert len(wire.frame_sizes(wire.VMA_CUSTODY_MODE)) == 35
    assert len(wire.frame_sizes(wire.VMA_JOINT_MODE)) == 37
    observer, reg = registration()
    rows, bundle, _ = joint(reg, mode=wire.VMA_CONTEXT_MODE)
    assert all(
        len(canonical(signed(observer, reg, row))) <= MAX_BYTES
        and verify(signed(observer, reg, row), reg) == row
        for row in rows
    )
    result = gsp_observation.prefix(rows, reg)
    assert result["raw"] == bundle["records"][3]["body"]["payload"]
    assert result["end"]["reason"] == "Planned"
    assert all(result["raw"][n] is False for n in wire.FALSE.split())
    raw_hash = digest(bundle["records"][3])
    final_raw_index = max(
        i
        for i, row in enumerate(rows)
        if row["projection"][0].get("record_fragment", {}).get("record_sha256") == raw_hash
    )
    for stop in range(4, final_raw_index + 1):
        partial = gsp_observation.prefix(rows[:stop], reg)
        assert not partial.keys() & {"raw", "end", "cleanup"}
    committed_raw = gsp_observation.prefix(rows[: final_raw_index + 1], reg)
    assert committed_raw["raw"] == result["raw"]
    assert not committed_raw.keys() & {"end", "cleanup"}


@pytest.mark.parametrize(
    "fault",
    ["missing", "order", "duplicate-program", "duplicate-link", "prior", "missed", "legacy"],
)
def test_closed62_links_reject_missing_or_changed_owned_coverage(fault):
    rows = coverage(wire.VMA_CONTEXT_MODE)
    prior = deepcopy(rows)
    if fault == "missing":
        rows.pop()
    elif fault == "order":
        rows[-1], rows[-2] = rows[-2], rows[-1]
    elif fault == "duplicate-program":
        rows[-1]["program_id"] = rows[0]["program_id"]
    elif fault == "duplicate-link":
        rows[-1]["link_id"] = rows[0]["link_id"]
    elif fault == "prior":
        rows[-1]["program_id"] += 10
    elif fault == "missed":
        prior[-1]["kernel_probe_missed"] = 1
    else:
        rows = coverage(wire.VMA_JOINT_MODE)
    with pytest.raises(ValueError):
        wire.links(rows, prior, mode=wire.VMA_CONTEXT_MODE)


def test_increasing_missed_counter_is_preserved_diagnostic_not_erased():
    prior = coverage(wire.VMA_CONTEXT_MODE)
    rows = deepcopy(prior)
    rows[-1]["kernel_probe_missed"] = 1
    wire.links(rows, prior, mode=wire.VMA_CONTEXT_MODE)
    assert wire.missed(rows) and rows[-1]["kernel_probe_missed"] == 1


@pytest.mark.parametrize("mode", [wire.VMA_CUSTODY_MODE, wire.VMA_JOINT_MODE])
def test_old_modes_do_not_adopt_new_frames_or_extra_hooks(mode):
    frames = tuple(bytes(n) for n in wire.frame_sizes(wire.VMA_CONTEXT_MODE))
    with pytest.raises(ValueError):
        wire.encode_frames(mode, frames)
    with pytest.raises(ValueError):
        wire.links(coverage(wire.VMA_CONTEXT_MODE), mode=mode)
