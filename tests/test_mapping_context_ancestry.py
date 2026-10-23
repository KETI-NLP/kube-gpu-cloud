"""SAME synthetic Raw39 ancestry; not real backing completeness or GPU/fence."""

# ruff: noqa: F811
import json
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict, fields, replace

import pytest
from gpu_platform_agent import rm_mapping_context_custody_decode as decoder
from gpu_platform_agent import runtime_rm_user_vmas as user_vmas
from test_mapping_context_user import selected
from test_rm_mapping_context_custody import raw39
from test_rm_mapping_context_decode import components as components
from test_rm_mapping_context_links import prepared
from test_rm_vma_joint_decode import material as joint_material


@pytest.fixture(scope="module")
def observed(components):
    cache = {}

    def get(case="initial"):
        if case not in cache:
            raw = raw39(components)
            vm_scope, joint, _mmaps, _source = joint_material(case)
            # Both are freshly generated TEST tables in the same namespace;
            # their VM cgroup settings are not actual capture/scope authority.
            assert vm_scope.capture_epoch == components[0].capture_epoch
            raw = dict(raw, frames=(*raw["frames"][:-6], *joint, *raw["frames"][-2:]))
            # Never adopt the legacy mmap bytes in joint_material: the original
            # context-mode entry/return tokens must survive unchanged.
            scope = components[0]
            cache[case] = decoder.decode(raw, scope, current=lambda: scope)
        return cache[case]

    return get


def test_direct_mmap_exposes_same_original_context_and_resource_link(observed):
    value = observed()
    view = selected(value)
    assert len(view.mapping_ancestry) == len(view.vma_observations) == 1
    link = view.mapping_ancestry[0]
    assert link.original_observation is view.vma_observations[0]
    assert link.original_mapping_link is value.mapping.links[0]
    context = link.original_mapping_link.original_context
    resource = next(
        r for r in view.resource_observations if r.original is context.original_resource
    )
    assert link.original_resource_observation is resource


@pytest.mark.parametrize(
    "case",
    [
        "child",
        "unopened",
        "null",
        "pending-dup",
        "pending-open",
        "pending-close",
        "pending-free",
        "grandchild",
        "reuse",
        "initial-free",
    ],
)
@pytest.mark.parametrize("count", [0, 4])
def test_children_pending_failed_and_retired_share_original_ancestry_without_authority(
    observed, case, count
):
    value = observed(case)
    view = selected(value, count)
    assert len(view.mapping_ancestry) == len(view.vma_observations)
    resource = view.mapping_ancestry[0].original_resource_observation
    for ancestry, observation in zip(view.mapping_ancestry, view.vma_observations, strict=True):
        assert ancestry.original_observation is observation
        assert ancestry.original_mapping_link is value.mapping.links[0]
        assert ancestry.original_resource_observation is resource
        assert all(getattr(ancestry, f.name) is False for f in fields(ancestry) if not f.init)
    assert view.mmap_unresolved is value.mmaps.unresolved
    assert view.joint_unresolved is value.joint.joint_unresolved
    assert view.context_unresolved is value.mapping.original_contexts.unresolved
    if count == 4:
        assert not view.invocations and not resource.backing_selected
    if case == "null":
        assert value.joint.duplications[0].outcome == "null"
    if case == "pending-free":
        assert value.joint.retirements[0].returned is None


@pytest.mark.parametrize("case", ["independent", "unknown-close"])
def test_shared_file_or_Root_never_substitutes_for_unobserved_mmap_ancestry(observed, case):
    value = observed(case)
    view = selected(value)
    assert len(view.mapping_ancestry) == 2
    unknown = view.mapping_ancestry[1]
    assert unknown.original_observation.original_file is view.vma_observations[0].original_file
    assert unknown.original_observation.root_observations
    assert unknown.original_mapping_link is unknown.original_resource_observation is None
    assert "original-mmap-ancestry-unobserved" in unknown.unresolved


@pytest.mark.parametrize("fault", ["foreign-mmap", "foreign-dup", "cycle", "foreign-open"])
def test_foreign_equal_ancestry_or_cycles_never_publish_resource_binding(observed, fault):
    value = observed("child")
    joint = value.joint
    dup = joint.duplications[0]
    if fault == "foreign-mmap":
        dup = replace(dup, original_parent=deepcopy(dup.original_parent))
        joint = replace(joint, duplications=(dup,))
    elif fault in {"foreign-dup", "foreign-open"}:
        cb = joint.callbacks[1]
        changes = (
            dict(original=deepcopy(cb.original))
            if fault == "foreign-dup"
            else dict(opened_by=deepcopy(cb.opened_by))
        )
        joint = replace(joint, callbacks=(joint.callbacks[0], replace(cb, **changes)))
    else:
        dup = replace(dup)
        object.__setattr__(dup, "original_parent", dup)
        # Every other edge targets the same new member, making the cycle itself
        # the fault rather than an unrelated missing original object.
        callbacks = tuple(replace(c, original=dup) for c in joint.callbacks)
        callbacks = (callbacks[0], replace(callbacks[1], opened_by=callbacks[0]))
        retirement = replace(joint.retirements[0], original=dup, original_close=callbacks[1])
        joint = replace(joint, callbacks=callbacks, duplications=(dup,), retirements=(retirement,))
    with pytest.raises(ValueError):
        selected(replace(value, joint=joint))


@pytest.mark.parametrize("fault", ["missing", "duplicate", "foreign-original", "order"])
def test_resource_links_must_cover_original_graph_not_equal_generation_labels(observed, fault):
    value = observed("child")
    view = selected(value)
    resources = view.resource_observations
    if fault == "missing":
        resources = resources[1:]
    elif fault == "duplicate":
        resources = (resources[0], *resources)
    elif fault == "order":
        resources = tuple(reversed(resources))
    else:
        resources = (
            replace(resources[0], original=deepcopy(resources[0].original)),
            *resources[1:],
        )
    with pytest.raises(ValueError):
        user_vmas.mapping_ancestry(value, view.vma_observations, resources)


def test_two_original_readers_share_only_input_not_derived_state(observed):
    value = observed("grandchild")
    with ThreadPoolExecutor(max_workers=2) as workers:
        views = list(workers.map(lambda _: selected(value), range(2)))
    assert views[0].mapping_ancestry is not views[1].mapping_ancestry
    for view in views:
        assert all(a.original_mapping_link is value.mapping.links[0] for a in view.mapping_ancestry)
        assert all(
            any(a.original_resource_observation is r for r in view.resource_observations)
            for a in view.mapping_ancestry
        )


def test_owned_parent_rewiring_must_match_original_joint_origin(observed):
    value = observed("child")
    opening, closing = value.joint.callbacks
    # Same enclosing inventory and file, but the original close names dup1,
    # not open1. Membership/equal ancestry alone must not authorize rewiring.
    changed_closing = replace(closing, original=opening)
    changed = replace(
        value,
        joint=replace(
            value.joint,
            callbacks=(opening, changed_closing),
            retirements=(replace(value.joint.retirements[0], original_close=changed_closing),),
        ),
    )
    with pytest.raises(ValueError):
        selected(changed)


def test_pending_mmap_keeps_original_context_but_not_installed_backing(components):
    value = decoder.decode(
        raw39(components, pending=True), components[0], current=lambda: components[0]
    )
    ancestry = selected(value).mapping_ancestry[0]
    assert ancestry.original_mapping_link is value.mapping.links[0]
    assert ancestry.original_resource_observation is not None
    assert "original-mmap-return-not-successful-or-unobserved" in ancestry.unresolved
    assert not ancestry.physical_authority and not ancestry.mapping_backing_identity_verified


def test_missing_context_does_not_join_file_or_Root_to_arbitrary_resource(components):
    raw = raw39(components)
    frames = list(raw["frames"])
    mmap_rows = bytearray(frames[-7])
    struct.pack_into("<2I", mmap_rows, 24, 0, 0)
    frames[-7], frames[-2], frames[-1] = bytes(mmap_rows), bytes(64), bytes(3072)
    value = decoder.decode(
        dict(raw, frames=tuple(frames)), components[0], current=lambda: components[0]
    )
    ancestry = selected(value).mapping_ancestry[0]
    assert ancestry.original_mapping_link is value.mapping.links[0]
    assert ancestry.original_resource_observation is None
    assert ancestry.unresolved == ("original-mapping-context-unobserved",)


def test_independent_mmap_and_joint_clocks_are_never_numerically_joined(components):
    raw = raw39(components)
    vm = prepared(components)
    vm.completed()
    for _ in range(6):
        vm.mmap()
        vm.mmap(True, status=-12)
    vm.mmap()
    vm.mmap(True)
    _, tables, _, _ = joint_material("child")
    dup_rows = bytearray(tables[2])
    struct.pack_into("<I", dup_rows, 20, 7)  # This fresh TEST dup names original mmap7.
    tables = (tables[0], tables[1], bytes(dup_rows), tables[3])
    raw = dict(
        raw,
        frames=(
            *raw["frames"][:-8],
            vm.read(vm.MAP_STATE, 32) * 2,
            vm.read(vm.MAP_ROWS, 2048),
            *tables,
            *raw["frames"][-2:],
        ),
    )
    value = decoder.decode(raw, components[0], current=lambda: components[0])
    view = selected(value)
    assert value.mmaps.attempts[6].entered == 13 > value.joint.duplications[0].entered
    assert all(a.original_mapping_link is value.mapping.links[6] for a in view.mapping_ancestry[7:])
    assert not any(a.physical_authority for a in view.mapping_ancestry)


def test_cold_readers_rebuild_only_their_own_original_ancestry(components):
    raw = raw39(components)
    _, tables, _, _ = joint_material("grandchild")
    raw = dict(raw, frames=(*raw["frames"][:-6], *tables, *raw["frames"][-2:]))
    payload = json.dumps(
        dict(scope=asdict(components[0]), raw=dict(raw, frames=[f.hex() for f in raw["frames"]]))
    )
    code = """
import json,sys
from gpu_platform_agent.rm_dispatch_completion import Scope
from gpu_platform_agent.rm_mapping_context_custody_decode import decode
from test_mapping_context_user import selected
data=json.load(sys.stdin); scope=Scope(**data['scope']); raw=data['raw']
raw['frames']=tuple(bytes.fromhex(f) for f in raw['frames'])
observed=decode(raw,scope,current=lambda:scope); view=selected(observed,4)
assert not view.invocations and not view.physical_authority
assert all(a.original_mapping_link is observed.mapping.links[0] for a in view.mapping_ancestry)
assert all(any(a.original_resource_observation is r for r in view.resource_observations)
           for a in view.mapping_ancestry)
assert not any(a.physical_authority or a.accounting_eligible for a in view.mapping_ancestry)
print(json.dumps({'ancestry':len(view.mapping_ancestry),'authority':False}))
"""
    results = [
        subprocess.run(
            [sys.executable, "-B", "-c", code],
            input=payload,
            text=True,
            capture_output=True,
            timeout=60,
        )
        for _ in range(2)
    ]
    assert all(r.returncode == 0 for r in results), [r.stderr for r in results]
    assert json.loads(results[0].stdout) == json.loads(results[1].stdout)
    assert json.loads(results[0].stdout)["ancestry"] > 1


def test_empty_original_context_does_not_invent_ancestry(components):
    value = decoder.decode(
        dict(
            raw39(components),
            frames=(
                *raw39(components)["frames"][:-8],
                bytes(64),
                bytes(2048),
                bytes(192),
                bytes(2048),
                bytes(2048),
                bytes(2048),
                bytes(64),
                bytes(3072),
            ),
        ),
        components[0],
        current=lambda: components[0],
    )
    view = selected(value)
    assert view.mapping_ancestry == view.mapping_links == view.vma_observations == ()
