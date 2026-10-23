"""Synthetic NEW original Root Raw; aliases/Free are never physical proof."""

import json
import os
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict, fields, replace

import pytest
from gpu_platform_agent import rm_root_free_decode as decoder
from gpu_platform_agent.runtime_rm_user_tasks import select
from test_rm_resource_ownership import Scenario
from test_rm_root_free_decode import material as original_material
from test_user_root_selection import cut, tracescope


def material(
    scope=None,
    *,
    foreign_origin=False,
    closed=False,
    descriptor=False,
    failed=False,
    klass=0x3E,
    reuse=False,
    policy=False,
):
    """Compose BEFORE decode/COMMIT; never edit actual saved S1 or its cut."""
    scope = scope or tracescope()
    raw = original_material(scope)
    fs = [bytearray(f) for f in raw["frames"]]
    s = Scenario()
    source_pid = 400 if foreign_origin else 300
    s.root(202, pid=source_pid)  # original slot5
    if policy:
        s.add(6, 202, 202, 0xD04, 0, 12, pid=source_pid)
    s.add(
        4 if descriptor else 1,
        202,
        202,
        2001,
        klass,
        0x40001010 if descriptor else 0,
        pid=source_pid,
        status=int(failed),
    )  # 6
    s.root(303, pid=300 if foreign_origin else 400)  # 7
    s.dup(303, 3001, 202, 2001, pid=300 if foreign_origin else 400)  # 8
    s.free(202, pid=source_pid)  # 9: must NOT retire the recipient.
    s.root(404, pid=300)  # 10
    s.dup(404, 4001, 303, 3001, pid=300)  # 11: transitive alias.
    if closed:
        s.free(303, pid=300 if foreign_origin else 400)
        s.free(404, pid=300)
    if reuse:
        s.root(202, pid=source_pid)
        s.add(1, 202, 202, 2001, klass, pid=source_pid)
    count = 4 + len(s.calls)
    fs[0] = bytearray(struct.pack("<7Q", 2, count, count, 0, count * 2, 0, 0) * 2)
    for j, call in enumerate(s.calls, 4):
        seq, off = j + 1, j * 128
        command, size = {1: (0x2B, 32), 3: (0x29, 16), 4: (0x27, 56), 6: (0x2A, 32), 7: (0x34, 28)}[
            call.kind
        ]
        struct.pack_into(
            "<4Q4I", fs[1], off, seq, call.worker, seq * 2 - 1, seq * 2, command, size, call.kind, 0
        )
        struct.pack_into("<8I", fs[1], off + 48, *call.before)
        struct.pack_into("<8I", fs[1], off + 80, *call.after)
        struct.pack_into("<Q", fs[1], off + 112, 2)
        is_root = call.before[0] == call.before[1] == 0
        packed = 0xC1000001 | ((31 << 16) | (1 << 8) if is_root else 0)
        struct.pack_into("<2I", fs[1], off + 120, packed, call.worker >> 32 if is_root else 0)
        row = (8191, 1, 1, 8191, 1, 1, 1, 2) if call.kind == 4 else (*([0] * 7), 2)
        if call.kind == 6:
            row = (999 | (1 << 32), 4, 0, 0, 0, 15, 3, 2)
        struct.pack_into("<8Q", fs[2], j * 64, *row)
        struct.pack_into("<I", fs[19], 6272 + j * 4, 2 if call.worker >> 32 == 300 else 3)
    for off in (8, 16, 72, 80):
        struct.pack_into("<Q", fs[19], off, 3)
    struct.pack_into("<3Q", fs[19], 128 + 2 * 24, 400 << 32 | 400, 110, 0)
    return dict(raw, frames=tuple(bytes(f) for f in fs))


def decode(raw=None, scope=None):
    scope = scope or tracescope()
    raw = raw or material(scope)
    roots = decoder.decode(raw, scope, current=lambda: scope)
    return roots, roots.original.original.original.original.original.lineage, raw, scope


def view(roots, inventory, count=0):
    return select(inventory, cut(count), dict(pid=200), "a" * 64, root_inventory=roots)


@pytest.mark.parametrize("foreign_origin", [False, True])
@pytest.mark.parametrize("closed", [False, True])
def test_same_original_obligation_keeps_foreign_and_transitive_aliases_after_exporter_Free(
    foreign_origin, closed
):
    roots, inventory, raw, scope = decode(material(foreign_origin=foreign_origin, closed=closed))
    before = deepcopy(raw)
    selected = view(roots, inventory)
    (linked,) = selected.backing_observations
    policy = roots.original.original.original.original
    assert linked.obligation is policy.allocations.backing_obligations[0]
    assert linked.obligation.origin_generation == (scope.capture_epoch, 6)
    assert tuple(r.original[0] for r in linked.references) == (6, 8, 11)
    assert [r.invocation_selected for r in linked.references] == (
        [False, True, True] if foreign_origin else [True, False, True]
    )
    original_aliases = tuple(r for r in policy.allocations.references.references if r[3] == 6)
    assert all(
        r.original is original
        for r, original in zip(linked.references, original_aliases, strict=True)
    )
    assert all(
        r.client_Root is next(root for root in roots.roots if root.invocation[1] == r.original[1])
        for r in linked.references
    )
    assert linked.obligation.observed_references_at(18) == ((scope.capture_epoch, 8),)
    assert linked.obligation.observed_references_at(linked.obligation.observed_through) == (
        () if closed else ((scope.capture_epoch, 8), (scope.capture_epoch, 11))
    )
    assert "external-FD-VMA-and-deferred-completion-unresolved" in linked.obligation.unresolved
    assert all(getattr(linked, f.name) is False for f in fields(linked) if not f.init)
    assert raw == before and not selected.physical_authority


@pytest.mark.parametrize("count", [1, 4, 5, 6, 7, 8, 9, 10, 11])
def test_cut_never_discards_preexisting_origin_or_foreign_alias(count):
    roots, inventory, _, _ = decode()
    selected = view(roots, inventory, count)
    if count == 11:
        assert not selected.backing_observations
        return
    (linked,) = selected.backing_observations
    assert tuple(r.original[0] for r in linked.references) == (6, 8, 11)
    assert [r.created_before_cut for r in linked.references] == [n <= count for n in (6, 8, 11)]
    assert [r.client_created_before_cut for r in linked.references] == [
        n <= count for n in (5, 7, 10)
    ]
    if count >= 6:
        assert linked.references[0].created_before_cut
        assert not linked.references[0].invocation_selected
        assert linked.references[0].client_Root not in selected.root_observations


def test_ordinary_memory_constructor_keeps_missing_descriptor_obligation():
    roots, inventory, _, _ = decode(material(klass=0x3E))
    selected = view(roots, inventory)
    assert not selected.allocation_attempts
    assert (
        "allocation-descriptor-not-observed"
        in selected.backing_observations[0].obligation.unresolved
    )
    assert (
        selected.native_unresolved
        is roots.original.original.original.original.allocations.references.unresolved
    )


def test_class0071_without_required_original_import_callback_stays_Gap():
    with pytest.raises(ValueError):
        decode(material(klass=0x71))


def test_explicit_NVOS02_virtual_registration_route_preserves_external_backing_uncertainty():
    roots, inventory, _, _ = decode(material(klass=0x71, descriptor=True))
    selected = view(roots, inventory)
    assert selected.backing_observations[0].obligation.class_id == 0x71
    assert (
        "external-backing-identity-unresolved"
        in selected.backing_observations[0].obligation.unresolved
    )
    assert selected.allocation_attempts[0].after.pointer_present
    assert not selected.backing_observations[0].backing_identity_verified


@pytest.mark.parametrize("failed", [False, True])
def test_original_descriptor_attempt_not_erased_when_failed_reference_not_established(failed):
    roots, inventory, _, _ = decode(material(descriptor=True, failed=failed))
    selected = view(roots, inventory)
    (attempt,) = selected.allocation_attempts
    assert attempt is roots.original.original.original.original.allocations.descriptors[0]
    assert attempt.after.pointer_present and attempt.after.fd_state == "present-identity-unresolved"
    if failed:
        assert attempt.reference_generation is None and not selected.backing_observations
        assert "native-call-failed" in attempt.unresolved
        assert (6, "failed-or-opaque-call") in selected.native_unresolved
    else:
        assert attempt.reference_generation == attempt.invocation
        assert (
            "pointer-backing-identity-unresolved"
            in selected.backing_observations[0].obligation.unresolved
        )
    assert not selected.accounting_eligible


def test_same_PID_Root_object_handle_reuse_never_merges_distinct_backing_origins():
    roots, inventory, _, _ = decode(material(reuse=True))
    a, b = view(roots, inventory).backing_observations
    assert a.obligation.origin_generation != b.obligation.origin_generation
    assert len(a.references) == 3 and len(b.references) == 1
    assert a.references[0].client_Root is not b.references[0].client_Root


def test_selected_Root_keeps_backing_even_when_every_reference_invoker_is_unselected():
    raw = material()
    fs = [bytearray(f) for f in raw["frames"]]
    helper = 300 << 32 | 301  # same TGID, different originally observed task.
    struct.pack_into("<3Q", fs[19], 128 + 2 * 24, helper, 110, 0)
    for ordinal in (6, 7, 8, 11):
        struct.pack_into("<Q", fs[1], (ordinal - 1) * 128 + 8, helper)
        struct.pack_into("<I", fs[19], 6272 + (ordinal - 1) * 4, 3)
        if ordinal == 7:
            struct.pack_into("<I", fs[1], (ordinal - 1) * 128 + 124, 300)
    roots, inventory, _, _ = decode(dict(raw, frames=tuple(bytes(f) for f in fs)))
    selected = view(roots, inventory)
    (linked,) = selected.backing_observations
    assert not any(r.invocation_selected for r in linked.references)
    assert linked.references[0].client_Root in selected.root_observations
    assert len(linked.references) == 3 and not linked.complete_alias_history


def test_copied_policy_refinement_is_not_replaced_by_legacy_replay():
    roots, inventory, _, _ = decode()
    from gpu_platform_agent.runtime_rm_user_backings import derive

    refined = roots.original.original.original.original.allocations
    other = replace(refined, native=deepcopy(refined.native))
    with pytest.raises(ValueError):
        derive(inventory, other, roots.roots, set(view(roots, inventory).invocations), 0)


@pytest.mark.parametrize("descriptor", [False, True])
def test_real_copied_policy_lane_keeps_refined_obligations_missing_in_legacy_view(descriptor):
    roots, inventory, _, scope = decode(material(policy=True, descriptor=descriptor))
    refined = roots.original.original.original.original.allocations
    assert not inventory.tasks.allocations.backing_obligations
    selected = view(roots, inventory)
    assert len(refined.backing_obligations) == len(selected.backing_observations) == 1
    linked = selected.backing_observations[0]
    assert linked.obligation is refined.backing_obligations[0]
    assert linked.obligation.origin_generation == (scope.capture_epoch, 7)
    assert tuple(r.original[0] for r in linked.references) == (7, 9, 12)
    if descriptor:
        assert selected.allocation_attempts[0] is refined.descriptors[0]
        assert selected.allocation_attempts[0].reference_generation == (scope.capture_epoch, 7)
        assert inventory.tasks.allocations.descriptors[0].reference_generation is None
    assert (6, "share-recipient-unresolved") in selected.native_unresolved
    assert not linked.complete_alias_history and not selected.accounting_eligible


@pytest.mark.parametrize("fault", ["duplicate-origin", "interval", "class", "epoch"])
def test_inconsistent_backing_projection_is_not_filtered_into_validity(fault):
    roots, inventory, _, _ = decode()
    from gpu_platform_agent.runtime_rm_user_backings import derive

    allocation = roots.original.original.original.original.allocations
    b = allocation.backing_obligations[0]
    changed = (
        (b, b)
        if fault == "duplicate-origin"
        else (
            replace(b, reference_intervals=())
            if fault == "interval"
            else replace(b, class_id=0x71)
            if fault == "class"
            else replace(b, origin_generation=("00000000-0000-4000-8000-000000000009", 6)),
        )
    )
    with pytest.raises(ValueError):
        derive(inventory, replace(allocation, backing_obligations=changed), roots.roots, set(), 11)


def test_concurrent_readers_share_original_backing_without_filtered_alias_replay():
    roots, inventory, _, _ = decode()
    with ThreadPoolExecutor(max_workers=4) as pool:
        values = list(pool.map(lambda _: view(roots, inventory), range(4)))
    assert all(v == values[0] for v in values)
    assert all(
        v.backing_observations[0].obligation is values[0].backing_observations[0].obligation
        for v in values
    )


def test_new_process_rebuilds_only_its_same_Raw_graph_without_backing_checkpoint(tmp_path):
    roots, inventory, raw, scope = decode()
    expected = json.loads(json.dumps(asdict(view(roots, inventory))))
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
        scope=asdict(scope),
        mode=raw["mode"],
        status=raw["status"],
        frames=[f.hex() for f in raw["frames"]],
        cut=cut(),
    )
    p = subprocess.run(
        [sys.executable, "-I", "-B", "-c", code],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        cwd=tmp_path,
        env={"PATH": os.defpath},
    )
    assert p.returncode == 0, p.stderr
    assert json.loads(p.stdout) == expected and not list(tmp_path.iterdir())
