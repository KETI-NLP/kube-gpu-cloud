"""Bounded original signed Raw/metadata, full entropy and malformed bytes retained."""

import pytest
from gpu_platform_evidence import canonical
from gpu_platform_evidence import gsp_observation as observation
from gpu_platform_evidence import gsp_observation_chunks as chunks
from gpu_platform_evidence import runtime_gsp_diagnostic as gsp
from test_joint_history_transport import joint
from test_observation_ingest import registration
from test_rm_root_free_decode import material


@pytest.mark.parametrize("malformed", [False, True])
def test_full_declared_frames_fit_unchanged_signed_Raw_and_v3_limits_without_compression(malformed):
    _, reg = registration()
    raw = material()
    frames = (
        tuple(b"\xff" * n for n in gsp.frame_sizes(gsp.ROOT_FREE_MODE))
        if malformed
        else raw["frames"]
    )
    rows, bundle, _ = joint(reg, material=frames, mode=gsp.ROOT_FREE_MODE)
    record = bundle["records"][3]
    assert len(canonical(record)) <= chunks.LARGE_RECORD_BYTES == 524288
    assert len(rows) <= 71 and rows[0]["schema"] == observation.LINK_CHUNK_SCHEMA
    parsed = observation.prefix(rows, reg)
    assert gsp.decode_frames(gsp.ROOT_FREE_MODE, parsed["raw"]["frames"]) == frames
    assert len(parsed["raw"]["frames"]) == 31 and sum(map(len, frames)) == 347408
    assert all(parsed["raw"][n] is False for n in gsp.FALSE.split())


def test_old_opaque_Raw_cannot_be_relabelled_as_new_declared_profile():
    _, reg = registration()
    from test_rm_outer_close_decode import material as old

    with pytest.raises(ValueError):
        joint(reg, material=old()["frames"], mode=gsp.ROOT_FREE_MODE)
