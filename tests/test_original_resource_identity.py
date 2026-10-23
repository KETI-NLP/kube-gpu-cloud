"""LOCAL same-Raw object provenance, never physical allocation/fence proof."""

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict, replace

import pytest
from gpu_platform_agent import rm_native_graph_decode as graph_decoder
from gpu_platform_agent import rm_task_file_decode as files_decoder
from gpu_platform_agent import rm_task_lineage_decode as lineage_decoder
from gpu_platform_agent.runtime_rm_user_backings import _resources
from test_rm_large_task_lineage import material as large_material
from test_rm_task_file_custody import scenario as legacy_scenario
from test_user_resource_selection import selected


@pytest.fixture(scope="module")
def parsed():
    seen = []
    implementation = graph_decoder.decode

    def observe(projection, *args, **kwargs):
        result = implementation(projection, *args, **kwargs)
        seen.append((projection, result))
        return result

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(graph_decoder, "decode", observe)
        result = selected()
    # Capture the EXACT enclosing decoder input, including its existing
    # Root/client-context compatibility projection. Never hand-normalize Raw.
    matches = [p for p, g in seen if g is result[2].files.buffers.graph]
    assert len(matches) == 1
    return result, matches[0]


@pytest.fixture(scope="module")
def original(parsed):
    return parsed[0]


@pytest.fixture(scope="module")
def graph_raw(parsed):
    return parsed[1]


def test_original_task_buffer_graph_share_one_decoded_allocation(original):
    _view, roots, inventory, _raw, _scope = original
    graph = inventory.files.buffers.graph
    refined = roots.original.original.original.original.allocations
    assert graph.allocations is inventory.tasks.allocations
    assert graph.allocations.native is refined.native


@pytest.mark.parametrize("part", ["native", "allocation", "shallow-allocation", "graph"])
def test_equal_second_decode_cannot_replace_original_resource_native_lineage(original, part):
    _view, roots, inventory, _raw, _scope = original
    graph = inventory.files.buffers.graph
    if part == "native":
        other = replace(
            graph, allocations=replace(graph.allocations, native=deepcopy(graph.allocations.native))
        )
    elif part == "allocation":
        other = replace(graph, allocations=deepcopy(graph.allocations))
    elif part == "shallow-allocation":
        other = replace(graph, allocations=replace(graph.allocations))
    else:
        other = deepcopy(graph)
    assert other == graph and other is not graph
    changed = replace(
        inventory,
        original=replace(
            inventory.original,
            files=replace(inventory.files, buffers=replace(inventory.files.buffers, graph=other)),
        ),
    )
    with pytest.raises(ValueError):
        _resources(changed, roots.original.original.original.original.allocations, set(), ())


def reparse(original, projection, *, allocations=None, current=None):
    _view, _roots, inventory, raw, scope = original
    return graph_decoder.decode(
        projection,
        scope,
        current=current or (lambda: scope),
        _capacity=1024,
        _task_origins=inventory.tasks,
        _allocations=inventory.tasks.allocations if allocations is None else allocations,
    )


def test_same_prefix_validated_but_original_allocation_and_raw_remain_unchanged(
    original, graph_raw
):
    _view, _roots, inventory, raw, _scope = original
    before = deepcopy(raw)
    value = reparse(original, graph_raw)
    assert value.allocations is inventory.tasks.allocations
    assert value.resources == inventory.files.buffers.graph.resources
    assert raw == before and not value.physical_authority and not value.accounting_eligible


@pytest.mark.parametrize("part", ["calls", "descriptors", "references", "obligations", "type"])
def test_shared_component_must_still_match_entire_current_raw_prefix(original, graph_raw, part):
    _view, _roots, inventory, _raw, _scope = original
    allocation = inventory.tasks.allocations
    if part == "calls":
        changed = replace(allocation, native=replace(allocation.native, calls=()))
    elif part == "descriptors":
        changed = replace(allocation, descriptors=(None,))
    elif part == "references":
        changed = replace(allocation, references=replace(allocation.references, unresolved=()))
        assert changed != allocation
    elif part == "obligations":
        changed = replace(allocation, backing_obligations=())
        assert changed != allocation
    else:
        changed = asdict(allocation)
    with pytest.raises(ValueError):
        reparse(original, graph_raw, allocations=changed)


def test_equal_foreign_task_allocation_rejected_before_any_graph_is_published(original, graph_raw):
    _view, _roots, inventory, _raw, _scope = original
    other = deepcopy(inventory.tasks.allocations)
    assert other == inventory.tasks.allocations and other is not inventory.tasks.allocations
    with pytest.raises(ValueError):
        reparse(original, graph_raw, allocations=other)


@pytest.mark.parametrize("where", [1, 2, 3, 4])
def test_permission_loss_is_never_cached_by_shared_pure_component(original, graph_raw, where):
    _view, _roots, _inventory, _raw, scope = original
    calls = 0

    def current():
        nonlocal calls
        calls += 1
        if calls == where:
            raise ValueError("TEST current lost")
        return scope

    with pytest.raises(ValueError):
        reparse(original, graph_raw, current=current)
    assert calls == where
    # No cache/consumed allocation or prior failure makes a new read valid.
    assert reparse(original, graph_raw).allocations is original[2].tasks.allocations


@pytest.mark.parametrize("capacity", [256, 1024])
def test_original_non_task_page_modes_share_same_object_without_new_wire(capacity):
    traces, legacy = legacy_scenario()
    scope = traces[0].scope
    if capacity == 256:
        value = files_decoder.decode(legacy, scope, current=lambda: scope)
        raw = legacy
    else:
        raw = large_material(scope, count=4)
        value = lineage_decoder.decode(raw, scope, current=lambda: scope)
    assert value.files.buffers.graph.allocations is value.tasks.allocations
    assert not value.physical_authority and not value.accounting_eligible
    assert value.files.buffers.graph.allocations.native is value.tasks.allocations.native
    assert raw["mode"] == (files_decoder.MODE if capacity == 256 else lineage_decoder.LARGE_MODE)


def test_concurrent_readers_keep_original_components_not_equal_copies(original, graph_raw):
    with ThreadPoolExecutor(max_workers=4) as pool:
        values = list(pool.map(lambda _: reparse(original, graph_raw), range(4)))
    assert all(v.allocations is original[2].tasks.allocations for v in values)
    assert all(v == values[0] for v in values)
    assert all(v is not values[0] for v in values[1:])


def test_cold_process_rebuilds_internal_identity_not_adopted_parent_object(original, tmp_path):
    _view, _roots, _inventory, raw, scope = original
    code = """
import json,sys
from gpu_platform_agent.rm_dispatch_windows import Scope
from gpu_platform_agent.rm_root_free_decode import decode
v=json.load(sys.stdin);s=Scope(**v['scope'])
r=decode(dict(mode=v['mode'],frames=tuple(bytes.fromhex(f)for f in v['frames']),status=v['status']),s,current=lambda:s)
p=r.original.original.original.original;i=p.original.lineage;g=i.files.buffers.graph
assert g.allocations is i.tasks.allocations and g.allocations.native is p.allocations.native
print(json.dumps(dict(original_identity_inside_new_decode=True,physical_authority=g.physical_authority)))
"""
    payload = dict(
        scope=asdict(scope),
        mode=raw["mode"],
        frames=[f.hex() for f in raw["frames"]],
        status=raw["status"],
    )
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        cwd=tmp_path,
        env={"PATH": os.defpath},
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == dict(
        original_identity_inside_new_decode=True, physical_authority=False
    )
    assert not list(tmp_path.iterdir())
