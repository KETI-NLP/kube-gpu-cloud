"""Existing signed Raw/chunks/head rules, new declared frames, no authority."""

import pytest
from gpu_platform_evidence import canonical
from gpu_platform_evidence import gsp_observation as observation
from gpu_platform_evidence import gsp_observation_chunks as chunks
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_joint_history_transport import coverage, joint
from test_observation_ingest import registration
from test_rm_vma_custody_decode import material


@pytest.mark.parametrize("malformed", [False, True])
def test_existing_Raw_bounds_keep_all_new_frames_and_false_flags(malformed):
    _, reg = registration()
    raw = material()
    fs = (
        tuple(b"\xff" * n for n in wire.frame_sizes(wire.VMA_CUSTODY_MODE))
        if malformed
        else raw["frames"]
    )
    rows, bundle, _ = joint(reg, material=fs, mode=wire.VMA_CUSTODY_MODE)
    assert len(canonical(bundle["records"][3])) <= chunks.LARGE_RECORD_BYTES == 524288
    assert rows[0]["schema"] == observation.LINK_CHUNK_SCHEMA
    parsed = observation.prefix(rows, reg)
    assert wire.decode_frames(wire.VMA_CUSTODY_MODE, parsed["raw"]["frames"]) == fs
    assert all(parsed["raw"][name] is False for name in wire.FALSE.split())


@pytest.mark.parametrize(
    "fault", ["old-frames", "missing-link", "duplicate-link", "changed-link", "missing-frame"]
)
def test_old_or_partial_source_never_relabelled_and_link_change_rejected(fault):
    raw = material()
    fs = raw["frames"]
    links = coverage(wire.VMA_CUSTODY_MODE)
    if fault == "old-frames":
        fs = fs[:-4]
    elif fault == "missing-frame":
        fs = fs[:-1]
    elif fault == "missing-link":
        links.pop()
    elif fault == "duplicate-link":
        links[-1]["link_id"] = links[-2]["link_id"]
    else:
        links[-1]["kind"] = "vma-open:other"
    with pytest.raises(ValueError):
        wire.links(links, mode=wire.VMA_CUSTODY_MODE)
        wire.encode_frames(wire.VMA_CUSTODY_MODE, fs)
