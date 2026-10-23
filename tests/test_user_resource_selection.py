"""Synthetic NEW original callback Raw. No physical/FD-VMA closure authority."""

import json
import os
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict, fields, replace

import pytest
from gpu_platform_agent.runtime_rm_user_backings import _resources
from test_user_backing_selection import decode, view
from test_user_backing_selection import material as backing_material
from test_user_root_selection import cut, tracescope


def material(
    scope=None,
    *,
    imported=True,
    released=False,
    parent_only_released=False,
    missing=False,
    **options,
):
    """Compose original graph/getter records BEFORE decode/COMMIT, never saved Raw."""
    scope = scope or tracescope()
    raw = backing_material(scope, klass=0x71 if imported else 0x3E, **options)
    if missing:
        # No new callback is NOT evidence of backing absence or release.
        return raw
    fs = [bytearray(f) for f in raw["frames"]]
    origin = 7 if options.get("policy") else 6
    alias = 9 if options.get("policy") else 8
    phase = 27 if released else 3
    page_phase = 27 if parent_only_released else phase
    # Original table1 is task-only; table2's original call3 is unclassified.
    additions = [
        [origin << 12 | page_phase, origin << 12 | phase, alias << 12 | phase],
        [origin << 12 | phase, 2 << 12 | phase],
        [origin << 12 | phase] if imported else [],
        [(1 << 12 | 3 << 8 if imported else 0) | phase],
        [
            2 << 12 | 1 << 8 | phase,
            2 << 12 | 2 << 8 | phase,
            1 << 12 | 3 << 8 | phase,
            phase,
            1 << 12 | 1 << 8 | phase,
            4 << 12 | 1 << 8 | phase,
        ],
    ]
    for index, extra in enumerate(additions):
        old_count = struct.unpack_from("<Q", fs[3 + index], 8)[0]
        words = list(struct.unpack_from("<" + "I" * old_count, fs[8 + index], 4)) + extra
        freed = sum(word & 255 == 27 for word in words)
        fs[3 + index] = bytearray(
            struct.pack("<8Q", 0, len(words), len(words), len(words), freed, freed, 0, 0) * 2
        )
        fs[8 + index] = bytearray(
            struct.pack("<" + "I" * (len(words) + 1), 0, *words) + bytes(4 * (1024 - len(words)))
        )
    if imported:
        # Original lookup was observed but external DMA-BUF birth was not.
        struct.pack_into("<Q", fs[15], (origin - 1) * 8, 3)
        header = list(struct.unpack_from("<8Q", fs[13], 128))
        header[2] += 1
        header[3] += 1
        for off in (128, 192):
            struct.pack_into("<8Q", fs[13], off, *header)
    return dict(raw, frames=tuple(bytes(f) for f in fs))


def selected(raw=None, scope=None, count=0):
    roots, inventory, raw, scope = decode(raw or material(scope), scope)
    return view(roots, inventory, count), roots, inventory, raw, scope


@pytest.mark.parametrize("released", [False, True])
@pytest.mark.parametrize("foreign_origin", [False, True])
def test_all_original_callback_kinds_and_foreign_alias_resources_follow_same_reference_origin(
    released, foreign_origin
):
    v, r, i, raw, s = selected(material(released=released, foreign_origin=foreign_origin))
    before = deepcopy(raw)
    graph = i.files.buffers.graph
    (b,) = v.backing_observations
    assert b.obligation is r.original.original.original.original.allocations.backing_obligations[0]
    assert {row.kind for row in b.resources} == {
        "system-pages",
        "contiguous-pages",
        "import",
        "SGT",
        "DMA",
    }
    links = v.resource_observations
    assert len(links) == len(graph.resources)
    assert all(link.original is row for link, row in zip(links, graph.resources, strict=True))
    assert tuple(link.original for link in links if link.backing_selected) == b.resources
    assert all(
        link.backing_origin == (s.capture_epoch, 6) for link in links if link.backing_selected
    )
    assert any(link.native_invocation_selected is False for link in links if link.backing_selected)
    assert all(row.native_release_observed == released for row in b.resources)
    assert all(getattr(link, f.name) is False for link in links for f in fields(link) if not f.init)
    assert not b.backing_identity_verified and not v.accounting_eligible and raw == before
    # External import lookup is NOT external birth, file/exporter closure or identity.
    assert i.files.buffers.imports[0].buffer_generation is None
    if foreign_origin:
        assert not v.import_lifetimes
        imported = next(link for link in links if link.original.kind == "import")
        assert imported.native_invocation_selected is False and imported.backing_selected
    else:
        assert v.import_lifetimes[-1].buffer_generation is None
        assert v.import_lifetimes[-1].file_release_callback_returned is None


@pytest.mark.parametrize("count", [0, 5, 6, 8, 11])
def test_unbound_task_only_and_unclassified_resources_never_disappear_or_gain_native_edge(count):
    v, r, i, raw, s = selected(count=count)
    first = v.resource_observations[0]
    assert first.original.invocation is first.native_invocation_selected is None
    assert first.invoking_task_generation == (s.capture_epoch, 2)
    assert first.backing_origin is None and not first.backing_selected
    assert "resource-has-no-original-native-invocation" in first.unresolved
    other = [
        link
        for link in v.resource_observations
        if link.original.kind == "DMA" and link.original.generation[1] in {4, 5}
    ]
    assert len(other) == 2 and all(link.backing_origin is None for link in other)
    assert all(link.original.invocation is None for link in other)
    assert any(
        "native-reference-has-no-classified-backing-obligation" in link.unresolved
        for link in v.resource_observations
    )
    assert len(v.resource_observations) == len(i.files.buffers.graph.resources)
    if count == 11:
        assert not v.backing_observations
        assert any(
            link.backing_origin is not None and not link.backing_selected
            for link in v.resource_observations
        )


def test_parent_callback_return_does_not_retire_still_observed_DMA_child():
    v, _, _, _, _ = selected(material(parent_only_released=True))
    b = v.backing_observations[0]
    page = next(r for r in b.resources if r.kind == "system-pages" and r.generation[1] == 2)
    dma = next(r for r in b.resources if r.kind == "DMA" and r.generation[1] == 1)
    assert page.native_release_observed and not dma.native_release_observed
    assert dma.parent_generation == page.generation and dma.parent_kind == page.kind
    assert not b.complete_alias_history and b.obligation.unresolved


def test_failed_allocation_callbacks_remain_without_manufactured_backing():
    v, _, i, _, _ = selected(material(failed=True))
    assert not v.backing_observations
    assert any("native-call-failed" in link.original.unresolved for link in v.resource_observations)
    assert any(
        link.original.invocation
        and link.original.invocation[1] == 6
        and link.backing_origin is None
        for link in v.resource_observations
    )
    assert len(v.resource_observations) == len(i.files.buffers.graph.resources)
    assert v.native_unresolved and not v.physical_authority


def test_missing_callback_does_not_discharge_original_backing_obligation():
    v, _, _, _, _ = selected(material(imported=False, missing=True))
    assert len(v.backing_observations) == 1
    assert (
        not v.backing_observations[0].resources and v.backing_observations[0].obligation.unresolved
    )
    assert v.resource_observations and not v.accounting_eligible


def test_copied_policy_refined_reference_not_legacy_graph_replay_selects_resources():
    v, r, i, _, s = selected(material(imported=False, policy=True))
    assert not i.files.buffers.graph.allocations.backing_obligations
    (b,) = v.backing_observations
    assert b.obligation.origin_generation == (s.capture_epoch, 7)
    assert b.resources and all(row.invocation[1] in {7, 9} for row in b.resources)
    assert (6, "share-recipient-unresolved") in v.native_unresolved


@pytest.mark.parametrize(
    "fault", ["missing-parent", "late-parent", "native-ordinal", "phase", "return", "getter"]
)
def test_malformed_original_callback_graph_is_rejected_before_user_filter(fault):
    raw = material()
    fs = [bytearray(frame) for frame in raw["frames"]]
    if fault == "missing-parent":
        struct.pack_into("<I", fs[12], 4, 999 << 12 | 1 << 8 | 3)
    elif fault == "late-parent":
        struct.pack_into("<I", fs[11], 4, 2 << 12 | 3 << 8 | 3)
    elif fault == "native-ordinal":
        struct.pack_into("<I", fs[8], 8, 1024 << 12 | 3)
    elif fault == "phase":
        struct.pack_into("<I", fs[8], 8, 6 << 12 | 7)
    elif fault == "return":
        for offset in (24, 88):
            struct.pack_into("<Q", fs[3], offset, 0)
    else:
        struct.pack_into("<Q", fs[15], 5 * 8, 0)
    with pytest.raises(ValueError):
        selected(dict(raw, frames=tuple(bytes(frame) for frame in fs)), count=11)


@pytest.mark.parametrize(
    "fault", ["duplicate", "epoch", "parent", "kind", "task", "invocation", "release"]
)
def test_changed_typed_graph_cannot_be_filtered_into_validity_even_without_user_selection(fault):
    v, r, i, _, s = selected()
    original = i.files.buffers.graph
    rows = list(original.resources)
    if fault == "duplicate":
        rows.append(rows[0])
    elif fault == "epoch":
        rows[0] = replace(rows[0], generation=("00000000-0000-4000-8000-000000000009", 1))
    elif fault == "parent":
        rows[-1] = replace(rows[-1], parent_generation=(s.capture_epoch, 999))
    elif fault == "kind":
        rows[-1] = replace(rows[-1], parent_kind="DMA")
    elif fault == "task":
        rows[-1] = replace(rows[-1], task_generation=(s.capture_epoch, 1))
    elif fault == "invocation":
        rows[-1] = replace(rows[-1], invocation=(s.capture_epoch, 6))
    else:
        rows[0] = replace(rows[0], native_release_observed=1)
    buffers = replace(i.files.buffers, graph=replace(original, resources=tuple(rows)))
    changed = replace(i, original=replace(i.original, files=replace(i.files, buffers=buffers)))
    with pytest.raises(ValueError):
        _resources(changed, r.original.original.original.original.allocations, set(), ())


def test_concurrent_readers_share_original_callbacks_without_release_state_mutation():
    roots, i, raw, _ = decode(material())
    before = deepcopy(raw)
    with ThreadPoolExecutor(max_workers=4) as pool:
        values = list(pool.map(lambda _: view(roots, i), range(4)))
    assert all(v == values[0] for v in values)
    assert all(
        v.backing_observations[0].resources[0] is values[0].backing_observations[0].resources[0]
        for v in values
    )
    assert raw == before


def test_new_process_rebuilds_same_original_resource_graph_without_late_checkpoint(tmp_path):
    v, _, _, raw, s = selected()
    expected = json.loads(json.dumps(asdict(v)))
    code = """
import json,sys
from dataclasses import asdict
from gpu_platform_agent.rm_dispatch_windows import Scope
from gpu_platform_agent.rm_root_free_decode import decode
from gpu_platform_agent.runtime_rm_user_tasks import select
v=json.load(sys.stdin);s=Scope(**v['scope'])
r=decode(dict(mode=v['mode'],frames=tuple(bytes.fromhex(f) for f in v['frames']),status=v['status']),s,current=lambda:s)
i=r.original.original.original.original.original.lineage
print(json.dumps(asdict(select(i,v['cut'],dict(pid=200),'a'*64,root_inventory=r))),flush=True)
"""
    payload = dict(
        scope=asdict(s),
        mode=raw["mode"],
        status=raw["status"],
        frames=[f.hex() for f in raw["frames"]],
        cut=cut(),
    )
    p = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        cwd=tmp_path,
        env={"PATH": os.defpath},
    )
    assert p.returncode == 0, p.stderr
    assert json.loads(p.stdout) == expected and not list(tmp_path.iterdir())
