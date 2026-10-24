"""Real signatures/chunks, synthetic41 bytes; transport is NOT source authority."""

from copy import deepcopy

import pytest
from client_storage_fixtures import material
from gpu_platform_agent import rm_client_storage_decode as decoder
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_evidence import canonical, digest, gsp_observation
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from gpu_platform_evidence.observation import MAX_BYTES, signed, verify
from test_joint_history_transport import coverage, joint
from test_observation_ingest import registration
from test_rm_task_page_origins import tracescope

MODE = wire.CLIENT_STORAGE_MODE


def test_explicit41_uses_existing_bounded_signed_chunks_and_never_activates_capture():
    scope = tracescope()
    raw = material(scope)
    assert MODE == decoder.MODE and wire.frame_sizes(MODE) == decoder.FRAME_SIZES
    assert len(raw["frames"]) == 41 and sum(map(len, raw["frames"])) == 361104
    assert wire.decode_frames(MODE, wire.encode_frames(MODE, raw["frames"])) == raw["frames"]
    assert history.PROFILES[history.CLIENT_STORAGE_PROFILE] == MODE
    assert MODE not in history.PROFILES  # Raw mode is not a profile or an authority grant.
    observer, reg = registration()
    rows, bundle, _ = joint(reg, material=raw["frames"], mode=MODE)
    assert all(
        len(canonical(signed(observer, reg, row))) <= MAX_BYTES
        and verify(signed(observer, reg, row), reg) == row
        for row in rows
    )
    value = gsp_observation.prefix(rows, reg)
    assert value["raw"] == bundle["records"][3]["body"]["payload"]
    assert all(value["raw"][key] is False for key in wire.FALSE.split())
    decoded = decoder.decode(
        dict(raw, frames=wire.decode_frames(MODE, value["raw"]["frames"])),
        scope,
        current=lambda: scope,
    )
    assert decoded.storage[0].original_Root is decoded.original.original.roots[0]
    raw_hash = digest(bundle["records"][3])
    last = max(
        i
        for i, row in enumerate(rows)
        if row["projection"][0].get("record_fragment", {}).get("record_sha256") == raw_hash
    )
    for stop in range(4, last + 1):
        assert not gsp_observation.prefix(rows[:stop], reg).keys() & {"raw", "end", "cleanup"}
    assert gsp_observation.prefix(rows[: last + 1], reg)["raw"] == value["raw"]


@pytest.mark.parametrize(
    "mode", [wire.VMA_CUSTODY_MODE, wire.VMA_JOINT_MODE, wire.VMA_CONTEXT_MODE]
)
def test_old35_37_39_do_not_adopt_new41_or_two_free_links(mode):
    with pytest.raises(ValueError):
        wire.encode_frames(mode, material()["frames"])
    with pytest.raises(ValueError):
        wire.links(coverage(MODE), mode=mode)
    with pytest.raises(ValueError):
        wire.encode_frames(MODE, tuple(bytes(n) for n in wire.frame_sizes(mode)))


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "extra",
        "order",
        "tail-instead-of-getter",
        "duplicate-link",
        "duplicate-program",
        "prior-ID",
        "prior-counter",
        "kind",
        "private-field",
    ],
)
def test_exact64_getter_position_predecessor_and_immutable_link_identity(fault):
    rows = coverage(MODE)
    before = deepcopy(rows)
    if fault == "missing":
        rows.pop(42)
    elif fault == "extra":
        rows.append(rows[42])
    elif fault == "order":
        rows[41], rows[42] = rows[42], rows[41]
    elif fault == "tail-instead-of-getter":
        rows = rows[:41] + rows[43:] + rows[41:43]
    elif fault in {"duplicate-link", "duplicate-program"}:
        key = "link_id" if fault == "duplicate-link" else "program_id"
        rows[41][key] = rows[0][key]
    elif fault == "prior-ID":
        rows[41]["link_id"] += 100
    elif fault == "prior-counter":
        before[42]["BPF_recursion_missed"] = 1
    elif fault == "kind":
        rows[41]["kind"] = "caller-selected-free"
    else:
        rows[41]["pointer"] = 1
    with pytest.raises(ValueError):
        wire.links(rows, before, mode=MODE)


def test_nonzero_miss_is_preserved_not_zeroed_into_success():
    before = coverage(MODE)
    after = deepcopy(before)
    after[41]["kernel_probe_missed"] = 3
    wire.links(after, before, mode=MODE)
    assert wire.missed(after) and after[41]["kernel_probe_missed"] == 3


def test_old_modes_and_unregistered42_stay_closed_no_fallback():
    assert [
        len(wire.frame_sizes(m))
        for m in (wire.VMA_CUSTODY_MODE, wire.VMA_JOINT_MODE, wire.VMA_CONTEXT_MODE)
    ] == [35, 37, 39]
    with pytest.raises(ValueError):
        wire.frame_sizes("rm-native-client-retirement-context-candidate-1024")
    with pytest.raises(ValueError):
        wire.encode_frames(MODE, (*material()["frames"], bytes(64)))
