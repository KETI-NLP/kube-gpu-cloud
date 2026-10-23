"""Synthetic committed Raw/cut. Selected Root observations never grant authority."""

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
from gpu_platform_agent.runtime_rm_user_tasks import RootUserView, select
from gpu_platform_evidence import runtime_task_process_window as contract
from test_rm_root_free_decode import material, tracescope


def decoded(raw=None, scope=None):
    scope = scope or tracescope()
    raw = raw or material(scope)
    roots = decoder.decode(raw, scope, current=lambda: scope)
    inventory = roots.original.original.original.original.original.lineage
    return roots, inventory, raw, scope


def cut(count=0):
    return dict(
        profile=contract.DERIVED_LINEAGE_PROFILE,
        mode=contract.ROOT_FREE_MODE,
        begin_sha256="1" * 64,
        ready_sha256="2" * 64,
        native_calls=count,
        native_clock=count * 2,
        task_count=2,
        observer_worker=41 << 32 | 42,
        observer_start_ticks=1,
        origin_task=dict(ordinal=1, worker=200 << 32 | 200, start_boottime_ns=90),
    )


def selected(roots, inventory, boundary=None):
    return select(inventory, boundary or cut(), dict(pid=200), "a" * 64, root_inventory=roots)


def test_after_cut_child_Root_keeps_exact_original_observation_not_init_PID_match():
    roots, inventory, raw, _ = decoded()
    before = deepcopy(raw)
    view = selected(roots, inventory)
    assert type(view) is RootUserView and view.root_observations == roots.roots
    assert view.root_observations[0] is roots.roots[0]
    assert roots.original.roots[0].cached_ProcID == 300  # held init's PID is 200.
    assert view.root_observations[0].lineage.invoking_task_generation in view.task_generations
    assert view.root_observations[0].successful_consumed_response_observed
    assert all(getattr(view, f.name) is False for f in fields(view) if not f.init)
    assert raw == before


@pytest.mark.parametrize("count", [1, 2, 4])
def test_pre_cut_Root_remains_in_whole_Raw_but_never_in_user_Root_view(count):
    roots, inventory, raw, _ = decoded()
    before = deepcopy(raw)
    view = selected(roots, inventory, cut(count))
    assert view.root_observations == () and roots.roots
    assert all(inv[1] > count for inv in view.invocations)
    assert raw == before


@pytest.mark.parametrize("same_PID", [False, True])
def test_source_file_or_matching_PID_cannot_adopt_unrelated_helper_Root(same_PID):
    _, _, raw, scope = decoded()
    fs = [bytearray(f) for f in raw["frames"]]
    struct.pack_into("<Q", fs[19], 128 + 24 + 16, 0)  # No original wake edge.
    if same_PID:
        worker = 200 << 32 | 201
        struct.pack_into("<Q", fs[19], 128 + 24, worker)
        for i in range(4):
            struct.pack_into("<Q", fs[1], i * 128 + 8, worker)
        struct.pack_into("<I", fs[1], 124, 200)
    roots, inventory, _, _ = decoded(dict(raw, frames=tuple(bytes(f) for f in fs)), scope)
    assert roots.roots[0].lineage.source.birth_task_generation == (scope.capture_epoch, 1)
    view = selected(roots, inventory)
    assert view.root_observations == view.invocations == ()
    assert len(roots.roots) == 1 and not view.physical_authority


@pytest.mark.parametrize("foreign", ["same-bytes-second-decode", "deepcopy", "new-epoch"])
def test_equal_or_foreign_decode_never_joins_by_epoch_ordinal_PID_or_content(foreign):
    roots, inventory, raw, scope = decoded()
    if foreign == "deepcopy":
        other = deepcopy(roots)
    elif foreign == "new-epoch":
        from uuid import uuid4

        other, _, _, _ = decoded(scope=replace(scope, capture_epoch=str(uuid4())))
    else:
        other, _, _, _ = decoded(raw, scope)
        assert other == roots
    with pytest.raises(ValueError):
        selected(other, inventory)
    # The independent decode is usable with ITS original lineage, not ours.
    own = other.original.original.original.original.original.lineage
    assert selected(other, own).root_observations[0] is other.roots[0]


@pytest.mark.parametrize("bad", [None, {}, (), True])
def test_declared_Root_mode_cannot_omit_or_replace_original_provenance(bad):
    _, inventory, _, _ = decoded()
    with pytest.raises(ValueError):
        select(inventory, cut(), dict(pid=200), "a" * 64, root_inventory=bad)


@pytest.mark.parametrize(
    "fault",
    ["missing", "duplicate", "other-invocation", "no-lineage", "task", "source", "stored", "start"],
)
def test_missing_duplicate_or_changed_Root_projection_is_not_filtered_into_validity(fault):
    roots, inventory, _, scope = decoded()
    root = roots.roots[0]
    changed = (
        ()
        if fault == "missing"
        else (root, root)
        if fault == "duplicate"
        else (replace(root, invocation=(scope.capture_epoch, 2)),)
        if fault == "other-invocation"
        else (replace(root, lineage=None),)
        if fault == "no-lineage"
        else (
            replace(
                root,
                lineage=replace(root.lineage, invoking_task_generation=(scope.capture_epoch, 1)),
            ),
        )
    )
    if fault in {"source", "stored"}:
        field = "source_private_generation" if fault == "source" else "client_private_generation"
        changed = (replace(root, **{field: (scope.capture_epoch, 2)}),)
    elif fault == "start":
        changed = (
            replace(root, lineage=replace(root.lineage, invoking_task_start_boottime_ns=101)),
        )
    with pytest.raises(ValueError):
        selected(replace(roots, roots=changed), inventory, cut(2))


def test_Root_projection_is_not_an_optional_extra_for_another_declared_mode():
    roots, inventory, _, _ = decoded()
    wrong = cut() | dict(mode=contract.CONTROL_COPY_MODE)
    with pytest.raises(ValueError):
        selected(roots, inventory, wrong)


def test_legacy_user_view_keeps_its_exact_type_and_fields_without_Root_extra():
    from gpu_platform_agent.runtime_rm_user_tasks import UserView
    from test_user_import_lifetimes import material as legacy
    from test_user_task_window_contract import cut as legacy_cut

    inventory, _ = legacy()
    view = select(inventory, legacy_cut(), dict(pid=41), "a" * 64)
    assert type(view) is UserView and not hasattr(view, "root_observations")
    assert view.import_lifetimes and not view.physical_authority


def test_concurrent_readers_share_original_immutable_Root_without_new_observation():
    roots, inventory, raw, _ = decoded()
    before = deepcopy(raw)
    with ThreadPoolExecutor(max_workers=4) as pool:
        values = list(pool.map(lambda _: selected(roots, inventory), range(4)))
    assert all(v.root_observations[0] is roots.roots[0] for v in values)
    assert all(v == values[0] for v in values) and raw == before


def test_new_process_redecodes_one_Raw_then_selects_its_own_original_graph(tmp_path):
    roots, inventory, raw, scope = decoded()
    expected = json.loads(json.dumps(asdict(selected(roots, inventory))))
    code = """
import json,sys
from dataclasses import asdict
from gpu_platform_agent.rm_dispatch_windows import Scope
from gpu_platform_agent.rm_root_free_decode import decode
from gpu_platform_agent.runtime_rm_user_tasks import select
v=json.load(sys.stdin); s=Scope(**v['scope'])
raw=dict(mode=v['mode'],status=v['status'],frames=tuple(bytes.fromhex(f) for f in v['frames']))
r=decode(raw,s,current=lambda:s)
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
