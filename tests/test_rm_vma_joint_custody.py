"""NEW synthetic same-seal joint frames, never relabeling an actual old Raw."""

import struct
from concurrent.futures import ThreadPoolExecutor
from dataclasses import fields, replace

import pytest
from gpu_platform_agent import rm_vma_custody_capture as capture
from gpu_platform_agent import rm_vma_custody_decode as m
from gpu_platform_agent import runtime_rm_history_capture as history
from gpu_platform_agent import runtime_rm_user_tasks as users
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_joint_history_transport import coverage
from test_rm_root_free_decode import material as parent
from test_rm_task_page_origins import tracescope
from test_rm_vma_custody_capture import fake
from test_rm_vma_joint_program import CHILD, VM
from test_user_root_selection import cut


def material(scope=None, *, case="child"):
    raw = parent(scope)
    v = VM()
    v.opened()
    if case != "missing":
        v.mapped()
        if case != "initial":
            v.dup()
            if case != "pending-dup":
                v.dup(True)
                v.callbacks("open", vma=CHILD)
                v.callbacks("close", vma=CHILD)
                v.free(vma=CHILD)
                if case != "pending-free":
                    v.free(True)
    return dict(
        mode=wire.VMA_JOINT_MODE,
        frames=(
            *raw["frames"],
            v.read(v.MAP_STATE, 32) * 2,
            v.read(v.MAP_ROWS, 2048),
            v.read(v.JOINT_STATE, 96) * 2,
            v.read(v.CALLBACK_ROWS, 2048),
            v.read(v.DUP_ROWS, 2048),
            v.read(v.FREE_ROWS, 2048),
        ),
        status=raw["status"],
    )


@pytest.mark.parametrize("case", ["child", "initial", "missing", "pending-dup", "pending-free"])
def test_compound_decode_keeps_original_Root_file_mmap_joint_objects(case):
    scope = tracescope()
    raw = material(scope, case=case)
    value = m.decode_joint(raw, scope, current=lambda: scope)
    assert value.joint.original is value.mmaps
    assert value.joint.mmap_unresolved is value.mmaps.unresolved
    assert value.mmaps.files is value.original.original.original.files
    assert len(raw["frames"]) == 37 and sum(map(len, raw["frames"])) == 355856
    assert all(getattr(value, f.name) is False for f in fields(value) if not f.init)
    if case == "child":
        assert value.joint.duplications[0].original_parent is value.mmaps.attempts[0]
        assert value.joint.retirements[0].original is value.joint.duplications[0]


@pytest.mark.parametrize("fault", ["mode", "old-frames", "tail", "unstable", "current"])
def test_no_old_Raw_relabel_missing_table_guess_or_lost_current(fault):
    scope = tracescope()
    raw = material(scope)
    fs = list(raw["frames"])
    if fault == "mode":
        raw["mode"] = wire.VMA_CUSTODY_MODE
    elif fault == "old-frames":
        fs = [*fs[:-6], fs[-6], fs[-5], bytes(64), fs[-3]]
    elif fault == "tail":
        fs[-1] = fs[-1][:-1] + b"\x01"
    elif fault == "unstable":
        fs[-4] = bytes(96) + fs[-4][96:]
    raw["frames"] = tuple(fs)
    with pytest.raises(ValueError):
        m.decode_joint(raw, scope, current=lambda: None if fault == "current" else scope)


@pytest.mark.parametrize("count", [0, 4])
@pytest.mark.parametrize("case", ["child", "missing", "pending-dup", "pending-free"])
def test_joint_user_view_never_filters_original_unresolved_domains(count, case):
    scope = tracescope()
    observed = m.decode_joint(material(scope, case=case), scope, current=lambda: scope)
    roots = observed.original
    lineage = roots.original.original.original.original.original.lineage
    value = users.select(
        lineage,
        cut(count) | dict(mode=wire.VMA_JOINT_MODE),
        dict(pid=200),
        "a" * 64,
        root_inventory=roots,
        vma_inventory=observed,
    )
    assert type(value) is users.JointVMAUserView
    assert value.mmap_unresolved is observed.mmaps.unresolved
    assert value.joint_unresolved is observed.joint.joint_unresolved
    assert all(getattr(value, f.name) is False for f in fields(value) if not f.init)
    for row in value.vma_observations:
        assert row.original_file is observed.mmaps.files[0]
        assert row.root_observations[0] is roots.roots[0]
        assert len(row.selected_root_observations) == int(count == 0)
    if case == "child":
        assert [r.kind for r in value.vma_observations] == [
            "mmap",
            "callback",
            "callback",
            "dup",
            "free",
        ]


@pytest.mark.parametrize("fault", ["second-decode", "mmap-copy", "joint-copy"])
def test_equal_but_foreign_graph_cannot_replace_original_user_custody(fault):
    scope = tracescope()
    raw = material(scope)
    original = m.decode_joint(raw, scope, current=lambda: scope)
    roots = original.original
    other = (
        m.decode_joint(raw, scope, current=lambda: scope)
        if fault == "second-decode"
        else replace(original, mmaps=replace(original.mmaps))
        if fault == "mmap-copy"
        else replace(original, joint=replace(original.joint, original=replace(original.mmaps)))
    )
    with pytest.raises(ValueError):
        users.select(
            roots.original.original.original.original.original.lineage,
            cut() | dict(mode=wire.VMA_JOINT_MODE),
            dict(pid=200),
            "a" * 64,
            root_inventory=roots,
            vma_inventory=other,
        )


def test_four_readers_do_not_share_mutable_joint_decoder_state():
    scope = tracescope()
    raw = material(scope)
    with ThreadPoolExecutor(max_workers=4) as pool:
        values = tuple(
            pool.map(lambda _: m.decode_joint(raw, scope, current=lambda: scope), range(4))
        )
    assert len({id(value) for value in values}) == 4
    assert all(value.joint.original is value.mmaps for value in values)


@pytest.mark.parametrize(
    "fault", [None, "ABI", "dup", "free", "read", "native-change", "counter-change"]
)
def test_joint_capture_uses_same_Root_seal_and_owned_maps_or_cleans_partial_failure(
    monkeypatch, fault
):
    value, events, _ = fake(monkeypatch, fault, joint=True)
    assert value.MODE == wire.VMA_JOINT_MODE
    assert history.PROFILES[history.VMA_JOINT_PROFILE] == value.MODE
    h = object.__new__(history.OriginalRMHistoryCapture)
    h.MODE = value.MODE
    assert h._trace_factory() is capture._VMACapture
    if fault in {"ABI", "dup", "free"}:
        with pytest.raises(ValueError):
            value.__enter__()
        assert value.closed and value.close_result
        assert "root-enter" not in events if fault == "ABI" else events[-1] == "root-close"
        return
    value.__enter__()
    try:
        assert events[:3] == ["ABI", "root-enter", "mmap-enter"]
        assert all(trace.shared is value.traces[0] for trace in value.traces[1:])
        assert len(value.traces[0].extra) == 10
        value.arm()
        value.seal()
        if fault == "read":
            with pytest.raises(ValueError):
                value.sample()
        else:
            raw, links = value.sample()
            assert tuple(map(len, raw["frames"])) == wire.frame_sizes(wire.VMA_JOINT_MODE)
            assert raw["status"]["stable"] == (fault is None)
            assert len(links) == 58
            wire.links(links, mode=wire.VMA_JOINT_MODE)
        with pytest.raises(ValueError):
            value.sample()
    finally:
        value.close()
    assert events[-6:] == [
        "free-close",
        "dup-close",
        "open-close",
        "close-close",
        "mmap-close",
        "root-close",
    ]


def test_joint_and_old_wire_are_explicit_and_never_interchangeable():
    assert len(wire.frame_sizes(wire.VMA_CUSTODY_MODE)) == 35
    assert sum(wire.frame_sizes(wire.VMA_CUSTODY_MODE)) == 351632
    assert len(coverage(wire.VMA_CUSTODY_MODE)) == 54
    assert struct.calcsize("<24Q") == wire.frame_sizes(wire.VMA_JOINT_MODE)[-4]
    for old, new in (
        (wire.VMA_CUSTODY_MODE, wire.VMA_JOINT_MODE),
        (wire.VMA_JOINT_MODE, wire.VMA_CUSTODY_MODE),
    ):
        with pytest.raises(ValueError):
            wire.links(coverage(old), mode=new)
