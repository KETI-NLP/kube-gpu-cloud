"""Prospective synthetic41 graph only; never a physical/source qualification."""

import json
import os
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import asdict, fields, replace

import pytest
from client_storage_fixtures import material as base41
from gpu_platform_agent import rm_client_storage_decode as storage
from gpu_platform_agent import runtime_rm_user_backings as backings
from test_client_storage_user import selected
from test_rm_task_page_origins import tracescope
from test_user_backing_selection import material as aliases31


def material(*, foreign_phase=7, foreign_origin=False, closed=False, reuse=False):
    scope = tracescope()
    base = base41(scope)
    native = aliases31(scope, foreign_origin=foreign_origin, closed=closed, reuse=reuse)
    # A NEW prospective fixture before decode/COMMIT, not an altered saved Raw
    # or a graph transplant. Keep native1..4/context39 and append native aliases.
    frames = list(base["frames"])
    frames[:31] = native["frames"]
    rows, clock, entries, returns = bytearray(2048), 0, 0, 0
    count = 0
    phases = (
        (1, 7),
        (5, foreign_phase if foreign_origin else 7),
        (7, 7 if foreign_origin else foreign_phase),
        (10, 7),
    )
    for invocation, phase in phases:
        if not phase:
            continue
        clock += 1
        birth = clock
        entry = returned = 0
        if phase in {3, 7}:
            clock += 1
            entry = clock
            entries += 1
        if phase == 7:
            clock += 1
            returned = clock
            returns += 1
        struct.pack_into(
            "<8I",
            rows,
            count * 32,
            phase,
            invocation,
            birth,
            entry,
            returned,
            int(phase in {3, 7}),
            0,
            0,
        )
        count += 1
    frames[-2:] = [struct.pack("<4Q", count, entries, returns, clock) * 2, bytes(rows)]
    return scope, dict(base, frames=tuple(frames))


def decoded(**options):
    scope, raw = material(**options)
    observed = storage.decode(raw, scope, current=lambda: scope)
    return observed, raw, scope


@pytest.mark.parametrize("phase", [0, 1, 3, 7])
@pytest.mark.parametrize("closed", [False, True])
@pytest.mark.parametrize("foreign_origin", [False, True])
def test_all_original_alias_storage_survives_user_selection_and_native_Free(
    phase, closed, foreign_origin
):
    observed, raw, _ = decoded(foreign_phase=phase, closed=closed, foreign_origin=foreign_origin)
    before = deepcopy(raw)
    view = selected(observed)
    (linked,) = view.backing_storage
    assert linked.backing is view.backing_observations[0]
    assert tuple(r.reference.original[0] for r in linked.references) == (6, 8, 11)
    for alias, ref in zip(linked.references, linked.backing.references, strict=True):
        assert alias.reference is ref
        expected = next((r for r in observed.storage if r.original_Root is ref.client_Root), None)
        assert alias.storage is expected
        if expected is None:
            assert alias.unresolved == ("client-storage-birth-unobserved",)
        else:
            assert alias.unresolved is expected.unresolved
            assert alias.storage.original_Root is ref.client_Root
        assert all(getattr(alias, f.name) is False for f in fields(alias) if not f.init)
    # A foreign source or recipient alias is not silently removed.
    foreign = next(r for r in linked.references if not r.reference.invocation_selected)
    assert foreign.reference.client_Root not in view.root_observations
    assert foreign.storage is None or all(foreign.storage is not r for r in view.client_storage)
    assert not linked.physical_authority and not linked.accounting_eligible
    assert not view.physical_authority and not view.accounting_eligible
    assert linked.backing.obligation.unresolved and view.native_unresolved
    assert raw == before


@pytest.mark.parametrize("count", [0, 4, 11])
def test_pre_cut_aliases_keep_original_coverage_instead_of_user_only_Roots(count):
    observed, _, _ = decoded()
    view = selected(observed, count)
    assert len(view.backing_storage) == len(view.backing_observations)
    for linked in view.backing_storage:
        assert len(linked.references) == len(linked.backing.references) == 3
    if count == 11:
        assert not view.backing_storage


@pytest.mark.parametrize(
    "fault",
    [
        "second-decode",
        "duplicate-storage",
        "duplicate-missing",
        "overlap",
        "unaccounted-root",
        "copied-root",
        "duplicate-backing",
        "duplicate-reference",
    ],
)
def test_missing_or_forged_full_alias_graph_never_becomes_filtered_validity(fault):
    observed, _, _ = decoded(foreign_phase=0)
    view = selected(observed)
    root = observed.original.original
    values = view.backing_observations
    if fault == "second-decode":
        observed = decoded(foreign_phase=0)[0]
    elif fault == "duplicate-storage":
        observed = replace(observed, storage=(*observed.storage, observed.storage[0]))
    elif fault == "duplicate-missing":
        observed = replace(observed, unobserved_roots=observed.unobserved_roots * 2)
    elif fault == "overlap":
        observed = replace(observed, unobserved_roots=(*observed.unobserved_roots, root.roots[0]))
    elif fault == "unaccounted-root":
        observed = replace(observed, unobserved_roots=())
    elif fault == "copied-root":
        row = observed.storage[0]
        observed = replace(
            observed,
            storage=(
                replace(row, original_Root=deepcopy(row.original_Root)),
                *observed.storage[1:],
            ),
        )
    elif fault == "duplicate-backing":
        values = values * 2
    else:
        values = (replace(values[0], references=values[0].references * 2),)
    with pytest.raises(ValueError):
        backings.storage_lifetimes(observed, root, values)


def test_missing_native_Root_stays_unknown_not_joined_by_client_label():
    observed, _, _ = decoded()
    view = selected(observed)
    original = view.backing_observations[0]
    refs = (replace(original.references[0], client_Root=None), *original.references[1:])
    (result,) = backings.storage_lifetimes(
        observed, observed.original.original, (replace(original, references=refs),)
    )
    assert result.references[0].reference is refs[0]
    assert result.references[0].storage is None
    assert result.references[0].unresolved == ("native-client-root-unobserved",)
    assert not result.physical_authority


def test_reused_client_handle_cannot_adopt_old_Root_storage_for_new_backing():
    observed, _, _ = decoded(reuse=True)
    view = selected(observed)
    old, new = view.backing_storage
    assert old.backing.obligation.origin_generation[1] == 6
    assert new.backing.obligation.origin_generation[1] == 13
    assert old.references[0].storage is not None
    assert new.references[0].storage is None
    assert old.references[0].reference.client_Root is not new.references[0].reference.client_Root
    assert new.references[0].unresolved == ("client-storage-birth-unobserved",)


def test_concurrent_readers_keep_original_backing_and_storage_not_new_custody():
    observed, _, _ = decoded()
    with ThreadPoolExecutor(max_workers=4) as pool:
        values = list(pool.map(lambda _: selected(observed), range(8)))
    first = values[0].backing_storage[0]
    for view in values:
        linked = view.backing_storage[0]
        assert linked.backing.obligation is first.backing.obligation
        assert all(
            a.storage is b.storage for a, b in zip(linked.references, first.references, strict=True)
        )
        assert not linked.physical_authority


def test_cold_interpreter_rebuilds_same_Raw_links_without_live_custody_checkpoint():
    observed, raw, scope = decoded(foreign_phase=3, foreign_origin=True)
    view = selected(observed)

    def summary(value):
        return [
            [
                r.reference.original[0],
                r.storage.ordinal if r.storage else None,
                r.storage.free_returned if r.storage else None,
                list(r.unresolved),
            ]
            for b in value.backing_storage
            for r in b.references
        ]

    code = """
import json,sys
from gpu_platform_agent.rm_dispatch_windows import Scope
from gpu_platform_agent.rm_client_storage_decode import decode
from test_client_storage_user import selected
v=json.load(sys.stdin);scope=Scope(**v['scope'])
raw=dict(mode=v['mode'],frames=tuple(bytes.fromhex(f) for f in v['frames']),status=v['status'])
observed=decode(raw,scope,current=lambda:scope);view=selected(observed)
rows=[[r.reference.original[0],r.storage.ordinal if r.storage else None,
       r.storage.free_returned if r.storage else None,list(r.unresolved)]
      for b in view.backing_storage for r in b.references]
assert not view.physical_authority and not view.accounting_eligible
assert all(not b.physical_authority for b in view.backing_storage)
print(json.dumps(rows))
"""
    value = dict(
        scope=asdict(scope),
        mode=raw["mode"],
        status=raw["status"],
        frames=[f.hex() for f in raw["frames"]],
    )
    result = subprocess.run(
        [sys.executable, "-B", "-c", code],
        input=json.dumps(value),
        text=True,
        capture_output=True,
        timeout=30,
        env=dict(os.environ, PYTHONPATH=os.pathsep.join(sys.path)),
    )
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == summary(view)
