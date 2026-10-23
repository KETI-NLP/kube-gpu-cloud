"""TEST newly declared SAME Root/file/VMA frames, not existing Raw relabels."""

import json
import os
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, fields, replace

import pytest
from gpu_platform_agent import rm_vma_custody_decode as m
from gpu_platform_agent import runtime_rm_user_tasks as users
from gpu_platform_evidence import runtime_gsp_diagnostic as wire
from test_rm_root_free_decode import material as parent
from test_rm_task_page_origins import tracescope
from test_rm_vma_callback_program import VM, VMA
from test_user_root_selection import cut


def material(scope=None, *, pending=False, missing=False, failed=False):
    raw = parent(scope)
    v = VM()
    v.opened()
    if not missing:
        v.mmap()
        v.mmap(True, status=-12 if failed else 0)
        if not failed:
            v.prepare(VMA + 8192)
            v.callbacks("open", vma=VMA + 8192)
            v.callback("close")
            if not pending:
                v.callback("close", True)
    return dict(
        mode=wire.VMA_CUSTODY_MODE,
        frames=(
            *raw["frames"],
            v.read(v.MAP_STATE, 32) * 2,
            v.read(v.MAP_ROWS, 2048),
            v.read(v.CALLBACK_STATE, 32) * 2,
            v.read(v.CALLBACK_ROWS, 2048),
        ),
        status=raw["status"],
    )


@pytest.mark.parametrize("options", [{}, dict(pending=True), dict(missing=True), dict(failed=True)])
def test_single_decode_preserves_original_objects_and_never_authority(options):
    s = tracescope()
    raw = material(s, **options)
    value = m.decode(raw, s, current=lambda: s)
    assert value.callbacks.original is value.mmaps
    assert value.mmaps.files is value.original.original.original.files
    assert all(getattr(value, f.name) is False for f in fields(value) if not f.init)
    assert len(raw["frames"]) == 35 and sum(map(len, raw["frames"])) == 351632
    if not options:
        assert value.callbacks.callbacks[1].original_mmap is value.mmaps.attempts[0]
        assert value.mmaps.attempts[0].original_file is value.original.original.original.files[0]


@pytest.mark.parametrize(
    "fault", ["mode", "missing", "tail", "unstable", "clock", "wrong-file", "current"]
)
def test_no_old_Raw_projection_fill_or_foreign_tables(fault):
    s = tracescope()
    raw = material(s)
    fs = list(raw["frames"])
    if fault == "mode":
        raw["mode"] = wire.ROOT_FREE_MODE
    elif fault == "missing":
        fs.pop()
    elif fault == "tail":
        fs[-1] = fs[-1][:-1] + b"\x01"
    elif fault == "unstable":
        fs[-4] = bytes(32) + b"\x01" + bytes(31)
    elif fault == "clock":
        fs[-4] = struct.pack("<4Q", 1, 4, 0, 1) * 2
    elif fault == "wrong-file":
        r = bytearray(fs[-1])
        struct.pack_into("<I", r, 32, 2)
        fs[-1] = bytes(r)
    raw["frames"] = tuple(fs)
    with pytest.raises(ValueError):
        m.decode(raw, s, current=lambda: None if fault == "current" else s)


@pytest.mark.parametrize("count", [0, 1, 4])
def test_VMA_observations_link_only_exact_Root_file_lineage_not_DMA_or_backing(count):
    s = tracescope()
    observed = m.decode(material(s), s, current=lambda: s)
    roots = observed.original
    lineage = roots.original.original.original.original.original.lineage
    view = users.select(
        lineage,
        cut(count) | dict(mode=wire.VMA_CUSTODY_MODE),
        dict(pid=200),
        "a" * 64,
        root_inventory=roots,
        vma_inventory=observed,
    )
    assert type(view) is users.VMAUserView and len(view.vma_observations) == 3
    assert view.vma_observations[0].original is observed.mmaps.attempts[0]
    for link in view.vma_observations:
        assert link.original_file is observed.mmaps.files[0]
        assert link.root_observations[0] is roots.roots[0]
        assert len(link.selected_root_observations) == int(count == 0)
        assert all(getattr(link, f.name) is False for f in fields(link) if not f.init)
    assert all(getattr(view, f.name) is False for f in fields(view) if not f.init)


@pytest.mark.parametrize("fault", ["missing", "second-decode", "mmap-copy", "callback-copy"])
def test_equal_or_missing_parent_objects_cannot_be_adopted_into_user_view(fault):
    s = tracescope()
    raw = material(s)
    observed = m.decode(raw, s, current=lambda: s)
    roots = observed.original
    lineage = roots.original.original.original.original.original.lineage
    other = (
        None
        if fault == "missing"
        else m.decode(raw, s, current=lambda: s)
        if fault == "second-decode"
        else replace(observed, mmaps=replace(observed.mmaps))
        if fault == "mmap-copy"
        else replace(
            observed, callbacks=replace(observed.callbacks, original=replace(observed.mmaps))
        )
    )
    with pytest.raises(ValueError):
        users.select(
            lineage,
            cut() | dict(mode=wire.VMA_CUSTODY_MODE),
            dict(pid=200),
            "a" * 64,
            root_inventory=roots,
            vma_inventory=other,
        )


def user_view(observed, count=0):
    roots = observed.original
    lineage = roots.original.original.original.original.original.lineage
    return users.select(
        lineage,
        cut(count) | dict(mode=wire.VMA_CUSTODY_MODE),
        dict(pid=200),
        "a" * 64,
        root_inventory=roots,
        vma_inventory=observed,
    )


@pytest.mark.parametrize("options", [{}, dict(pending=True), dict(missing=True), dict(failed=True)])
@pytest.mark.parametrize("count", [0, 4])
def test_user_view_preserves_both_original_uncertainty_domains_without_filtering(options, count):
    s = tracescope()
    observed = m.decode(material(s, **options), s, current=lambda: s)
    view = user_view(observed, count)
    assert view.vma_mmap_unresolved is observed.mmaps.unresolved
    assert view.vma_callback_unresolved is observed.callbacks.unresolved
    assert all(getattr(view, f.name) is False for f in fields(view) if not f.init)
    if options.get("pending"):
        assert any(
            reason == "callback-return-unobserved" for _, reason in view.vma_callback_unresolved
        )
    if options.get("missing"):
        assert not view.vma_observations
        assert any(
            reason == "original-mmap-entry-unobserved" for _, reason in view.vma_mmap_unresolved
        )


def test_concurrent_user_views_keep_same_original_pending_evidence():
    s = tracescope()
    observed = m.decode(material(s, pending=True), s, current=lambda: s)
    with ThreadPoolExecutor(max_workers=4) as pool:
        views = list(pool.map(lambda _: user_view(observed, 4), range(4)))
    assert all(v == views[0] for v in views)
    assert all(v.vma_mmap_unresolved is observed.mmaps.unresolved for v in views)
    assert all(v.vma_callback_unresolved is observed.callbacks.unresolved for v in views)


@pytest.mark.parametrize("options", [dict(pending=True), dict(missing=True)])
def test_new_decoder_process_keeps_uncertainties_without_checkpoint(tmp_path, options):
    s = tracescope()
    raw = material(s, **options)
    view = user_view(m.decode(raw, s, current=lambda: s), 4)
    expected = json.loads(json.dumps([view.vma_mmap_unresolved, view.vma_callback_unresolved]))
    code = """
import json,sys
from gpu_platform_agent.rm_dispatch_windows import Scope
from gpu_platform_agent.rm_vma_custody_decode import decode
from gpu_platform_agent.runtime_rm_user_tasks import select
v=json.load(sys.stdin);s=Scope(**v['scope'])
r=decode(dict(mode=v['mode'],frames=tuple(bytes.fromhex(f) for f in v['frames']),status=v['status']),s,current=lambda:s)
root=r.original;i=root.original.original.original.original.original.lineage
view=select(i,v['cut'],dict(pid=200),'a'*64,root_inventory=root,vma_inventory=r)
assert not view.physical_authority and not view.accounting_eligible
print(json.dumps([view.vma_mmap_unresolved,view.vma_callback_unresolved]),flush=True)
"""
    payload = dict(
        scope=asdict(s),
        mode=raw["mode"],
        status=raw["status"],
        frames=[f.hex() for f in raw["frames"]],
        cut=cut(4) | dict(mode=wire.VMA_CUSTODY_MODE),
    )
    child = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        cwd=tmp_path,
        env={"PATH": os.defpath},
    )
    assert child.returncode == 0, child.stderr
    assert json.loads(child.stdout) == expected and not list(tmp_path.iterdir())
